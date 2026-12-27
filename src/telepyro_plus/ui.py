"""Higher-level stateful UI components, persistent CallbackStore, PollView, preview, and cloning."""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
import secrets
import sqlite3
import time
from typing import Any, Callable, Sequence

from pyrogram import enums, types

from .builders import (
    Style,
    anchor_block,
    animation_block,
    animation_media,
    audio_block,
    audio_media,
    blockquote,
    bold,
    btn,
    bullet_list,
    button_grid,
    buttons,
    code,
    collage,
    details,
    disabled_btn,
    divider,
    document_block,
    document_media,
    expandable_quote,
    footer,
    heading,
    list_item,
    map_block,
    math_block,
    message,
    para,
    photo_block,
    photo_media,
    preformatted,
    pull_quote,
    slideshow,
    table,
    table_cell,
    thinking,
    video_block,
    video_media,
    voice_block,
    voice_media,
)
from .components import callout, card
from .delivery import safe_edit, send
from .fallback import flatten_message


@dataclass
class CallbackEntry:
    action: str
    data: Any
    owner_id: int | None
    expires_at: float | None


class CallbackStore:
    """Short-token store overcoming Telegram's 64-byte `callback_data` limit.

    Pass `db_path=...` to persist tokens in SQLite across bot restarts.
    """

    def __init__(
        self,
        *,
        prefix: str = "tp:",
        default_ttl: float | None = 3600.0,
        db_path: str | Path | None = None,
    ) -> None:
        self.prefix = prefix
        self.default_ttl = default_ttl
        self.db_path = str(db_path) if db_path is not None else None
        self._items: dict[str, CallbackEntry] = {}
        if self.db_path is not None:
            self._init_db()

    def _connect(self) -> sqlite3.Connection:
        assert self.db_path is not None
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        assert self.db_path is not None
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS telepyro_callbacks (
                    token TEXT PRIMARY KEY,
                    action TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    owner_id INTEGER,
                    expires_at REAL
                )
                """
            )
            conn.commit()

    def _prune(self) -> None:
        now = time.time()
        expired = [k for k, v in self._items.items() if v.expires_at is not None and v.expires_at <= now]
        for key in expired:
            del self._items[key]
        if self.db_path is not None:
            with self._connect() as conn:
                conn.execute("DELETE FROM telepyro_callbacks WHERE expires_at IS NOT NULL AND expires_at <= ?", (now,))
                conn.commit()

    def put(
        self,
        action: str,
        data: Any = None,
        *,
        owner_id: int | None = None,
        ttl: float | None = None,
    ) -> str:
        """Store `data` and return a compact `< 64-byte` `callback_data` token."""
        self._prune()
        token = f"{self.prefix}{secrets.token_urlsafe(8)}"
        effective_ttl = self.default_ttl if ttl is None else ttl
        expires_at = (time.time() + effective_ttl) if effective_ttl is not None else None
        entry = CallbackEntry(
            action=action,
            data=data,
            owner_id=owner_id,
            expires_at=expires_at,
        )
        if self.db_path is not None:
            with self._connect() as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO telepyro_callbacks (token, action, data_json, owner_id, expires_at) VALUES (?, ?, ?, ?, ?)",
                    (token, action, json.dumps(data), owner_id, expires_at),
                )
                conn.commit()
        else:
            self._items[token] = entry
        return token

    def button(
        self,
        label,
        action: str,
        data: Any = None,
        *,
        owner_id: int | None = None,
        ttl: float | None = None,
        style: enums.ButtonStyle = Style.DEFAULT,
    ) -> types.RichMessageButton:
        """Create a `RichMessageButton` backed by a short token in this store."""
        token = self.put(action, data, owner_id=owner_id, ttl=ttl)
        return btn(label, token, style=style)

    def _extract_token(self, token_or_cq: Any, user_id: int | None) -> tuple[str, int | None]:
        if isinstance(token_or_cq, str):
            return token_or_cq, user_id
        if hasattr(token_or_cq, "data"):
            token = token_or_cq.data if isinstance(token_or_cq.data, str) else ""
            if user_id is None and getattr(token_or_cq, "from_user", None) is not None:
                user_id = token_or_cq.from_user.id
            return token, user_id
        return str(token_or_cq), user_id

    def resolve(self, token_or_cq: str | "types.CallbackQuery", *, user_id: int | None = None) -> CallbackEntry | None:
        """Look up a token or `CallbackQuery` without removing it."""
        self._prune()
        token, user_id = self._extract_token(token_or_cq, user_id)

        entry: CallbackEntry | None = None
        if self.db_path is not None:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT action, data_json, owner_id, expires_at FROM telepyro_callbacks WHERE token = ?",
                    (token,),
                ).fetchone()
                if row is not None:
                    entry = CallbackEntry(
                        action=row[0],
                        data=json.loads(row[1]),
                        owner_id=row[2],
                        expires_at=row[3],
                    )
        else:
            entry = self._items.get(token)

        if entry is None:
            return None
        if entry.owner_id is not None and user_id != entry.owner_id:
            raise PermissionError("This button belongs to another user")
        return entry

    def pop(self, token_or_cq: str | "types.CallbackQuery", *, user_id: int | None = None) -> CallbackEntry | None:
        entry = self.resolve(token_or_cq, user_id=user_id)
        if entry is not None:
            token, _ = self._extract_token(token_or_cq, user_id)
            if self.db_path is not None:
                with self._connect() as conn:
                    conn.execute("DELETE FROM telepyro_callbacks WHERE token = ?", (token,))
                    conn.commit()
            else:
                self._items.pop(token, None)
        return entry


class Paginator:
    """Renders paginated tables or lists with `◀ Prev | 1/N | Next ▶` buttons."""

    def __init__(
        self,
        items: Sequence[Any],
        *,
        per_page: int = 5,
        prefix: str = "page:",
        title: str | None = None,
        headers: Sequence[str] | None = None,
        row_mapper: Callable[[Any], list[Any]] | None = None,
        bordered: bool = True,
        striped: bool = True,
        extra_rows: list[types.InputRichBlockButtons] | None = None,
    ) -> None:
        if per_page < 1:
            raise ValueError("per_page must be >= 1")
        self.items = list(items)
        self.per_page = per_page
        self.prefix = prefix
        self.title = title
        self.headers = list(headers) if headers is not None else None
        self.row_mapper = row_mapper
        self.bordered = bordered
        self.striped = striped
        self.extra_rows = list(extra_rows or [])

    @property
    def total_pages(self) -> int:
        return max(1, math.ceil(len(self.items) / self.per_page))

    def clamp(self, page: int) -> int:
        return max(1, min(page, self.total_pages))

    def parse_page(self, callback_data: str | bytes) -> int | None:
        data = callback_data.decode("utf-8", "ignore") if isinstance(callback_data, bytes) else callback_data
        if not data.startswith(self.prefix):
            return None
        raw_num = data[len(self.prefix) :]
        if raw_num.lstrip("-").isdigit():
            return self.clamp(int(raw_num))
        return None

    def render(self, page: int = 1) -> types.InputRichMessage:
        current = self.clamp(page)
        start = (current - 1) * self.per_page
        chunk = self.items[start : start + self.per_page]

        blocks: list[Any] = []
        if self.title:
            blocks.append(heading(self.title, size=2))
            blocks.append(divider())

        if not chunk:
            blocks.append(para("No items to display."))
        elif self.headers is not None:
            table_rows: list[list[types.RichBlockTableCell]] = [
                [table_cell(h, is_header=True) for h in self.headers]
            ]
            for entry in chunk:
                values = self.row_mapper(entry) if self.row_mapper else list(entry)
                table_rows.append([table_cell(v) for v in values])
            blocks.append(table(table_rows, bordered=self.bordered, striped=self.striped))
        else:
            list_items = [
                list_item(para(self.row_mapper(entry)[0] if self.row_mapper else str(entry)))
                for entry in chunk
            ]
            blocks.append(bullet_list(*list_items))

        if self.total_pages > 1:
            nav_btns = [
                btn("◀ Prev", f"{self.prefix}{current - 1}")
                if current > 1
                else disabled_btn("◀ Prev"),
                disabled_btn(f"{current} / {self.total_pages}"),
                btn("Next ▶", f"{self.prefix}{current + 1}")
                if current < self.total_pages
                else disabled_btn("Next ▶"),
            ]
            blocks.append(buttons(*nav_btns, align="center"))

        blocks.extend(self.extra_rows)
        blocks.append(footer(f"Showing {len(chunk)} of {len(self.items)} items"))
        return message(*blocks)


class ProgressCard:
    """Throttled live progress card with bar + optional step checklist."""

    def __init__(
        self,
        title: str,
        *,
        steps: Sequence[str] | None = None,
        bar_width: int = 12,
        min_interval: float = 1.0,
    ) -> None:
        self.title = title
        self.steps = list(steps or [])
        self.bar_width = bar_width
        self.min_interval = min_interval
        self.percent = 0
        self.status = "Starting..."
        self.completed_steps = 0
        self.client = None
        self.chat_id: int | str | None = None
        self.message_id: int | None = None
        self._is_bot: bool | None = None
        self._last_edit_at = 0.0

    def _bar(self, pct: int) -> str:
        clamped = max(0, min(100, pct))
        filled = round((clamped / 100) * self.bar_width)
        return "█" * filled + "░" * (self.bar_width - filled)

    def render(self, *, buttons_row: types.InputRichBlockButtons | None = None) -> types.InputRichMessage:
        blocks: list[Any] = [
            heading(self.title, size=2),
            divider(),
            para(f"[{self._bar(self.percent)}] ", f"{self.percent}% — {self.status}"),
        ]
        if self.steps:
            items = [
                list_item(para(step), has_checkbox=True, is_checked=(idx < self.completed_steps))
                for idx, step in enumerate(self.steps)
            ]
            blocks.append(bullet_list(*items))
        if buttons_row is not None:
            blocks.append(buttons_row)
        return message(*blocks)

    async def start(self, client, chat_id: int | str, *, status: str = "Starting...", is_bot: bool | None = None, **send_kw):
        self.client = client
        self.chat_id = chat_id
        self._is_bot = is_bot
        self.status = status
        sent = await send(client, chat_id, self.render(), is_bot=is_bot, **send_kw)
        if sent is not None:
            self.message_id = sent.id
        self._last_edit_at = time.monotonic()
        return sent

    async def update(
        self,
        percent: int,
        status: str,
        *,
        completed_steps: int | None = None,
        buttons_row: types.InputRichBlockButtons | None = None,
        force: bool = False,
    ) -> None:
        self.percent = max(0, min(100, percent))
        self.status = status
        if completed_steps is not None:
            self.completed_steps = completed_steps
        now = time.monotonic()
        if not force and (now - self._last_edit_at) < self.min_interval:
            return
        if self.client is None or self.chat_id is None or self.message_id is None:
            return
        self._last_edit_at = now
        await safe_edit(
            self.client,
            self.chat_id,
            self.message_id,
            self.render(buttons_row=buttons_row),
            is_bot=self._is_bot,
        )

    async def finish(self, status: str = "Completed!", *, buttons_row: types.InputRichBlockButtons | None = None) -> None:
        await self.update(100, status, completed_steps=len(self.steps), buttons_row=buttons_row, force=True)


class PollView:
    """Interactive rich voting card with live percentage bars."""

    def __init__(
        self,
        question: str,
        options: Sequence[str],
        *,
        prefix: str = "poll:",
        title: str = "📊 Live Poll",
        multi_select: bool = False,
        allow_change: bool = True,
        bar_width: int = 10,
    ) -> None:
        if not 2 <= len(options) <= 12:
            raise ValueError("PollView supports 2-12 options")
        self.question = question
        self.options = list(options)
        self.prefix = prefix
        self.title = title
        self.multi_select = multi_select
        self.allow_change = allow_change
        self.bar_width = bar_width
        self.closed = False
        self._votes: dict[int, set[int]] = {}

    def vote(self, user_id: int, option_idx: int) -> str:
        """Record or toggle a user's vote; returns a short toast description."""
        if self.closed:
            return "Poll is closed."
        if not 0 <= option_idx < len(self.options):
            return "Invalid option."
        current = self._votes.setdefault(user_id, set())
        if not self.allow_change and current and option_idx not in current and not self.multi_select:
            return "Vote already locked."
        if self.multi_select:
            if option_idx in current:
                current.remove(option_idx)
                return f"Removed vote for {self.options[option_idx]}"
            current.add(option_idx)
            return f"Voted for {self.options[option_idx]}"
        if option_idx in current:
            if self.allow_change:
                current.clear()
                return "Vote removed"
            return "Already selected"
        self._votes[user_id] = {option_idx}
        return f"Voted: {self.options[option_idx]}"

    def parse_option(self, callback_data: str | bytes) -> int | None:
        data = callback_data.decode("utf-8", "ignore") if isinstance(callback_data, bytes) else callback_data
        if not data.startswith(self.prefix):
            return None
        raw_idx = data[len(self.prefix) :]
        if raw_idx.isdigit():
            idx = int(raw_idx)
            return idx if 0 <= idx < len(self.options) else None
        return None

    def results(self) -> list[tuple[str, int, float]]:
        counts = [0] * len(self.options)
        for picks in self._votes.values():
            for idx in picks:
                if 0 <= idx < len(counts):
                    counts[idx] += 1
        total_votes = sum(counts)
        return [
            (label, count, (count / total_votes * 100.0) if total_votes else 0.0)
            for label, count in zip(self.options, counts)
        ]

    @property
    def total_voters(self) -> int:
        return sum(1 for picks in self._votes.values() if picks)

    def render(
        self,
        *,
        extra_rows: Sequence[types.InputRichBlockButtons] = (),
        footer_text: str | None = None,
    ) -> types.InputRichMessage:
        blocks: list[types.InputRichBlock] = [
            callout(self.question, title=("🔒 Closed Poll" if self.closed else "Vote Below"), kind=("warn" if self.closed else "pin")),
        ]
        for label, count, pct in self.results():
            filled = round((pct / 100.0) * self.bar_width)
            bar = "█" * filled + "░" * (self.bar_width - filled)
            blocks.append(para(bold(label), "\n", code(f"[{bar}]"), f" {pct:.0f}% ({count})"))

        rows: list[types.InputRichBlockButtons] = []
        if not self.closed:
            vote_btns = [
                btn(f"{idx + 1}. {opt}", f"{self.prefix}{idx}", style=Style.DEFAULT)
                for idx, opt in enumerate(self.options)
            ]
            rows.extend(button_grid(vote_btns, cols=2))
        rows.extend(extra_rows)
        mode_note = "Multi-select" if self.multi_select else "Single-choice"
        default_footer = f"{self.total_voters} voter(s) • {mode_note}"
        return card(
            self.title,
            blocks=blocks,
            buttons_rows=rows,
            footer_text=footer_text or default_footer,
        )


def preview(msg: "types.InputRichMessage", *, width: int = 56) -> str:
    """Render an ASCII box preview of an `InputRichMessage` for terminal/logs."""
    body = flatten_message(msg)
    lines = body.splitlines() or [""]
    inner_width = max(width, max(len(line) for line in lines))
    top = "┌" + "─" * (inner_width + 2) + "┐"
    bottom = "└" + "─" * (inner_width + 2) + "┘"
    framed = [f"│ {line.ljust(inner_width)} │" for line in lines]
    return "\n".join([top, *framed, bottom])


def _convert_block(block: "types.RichBlock") -> types.InputRichBlock | None:
    if isinstance(block, types.RichBlockParagraph):
        return para(block.text)
    if isinstance(block, types.RichBlockSectionHeading):
        return heading(block.text, size=block.size)
    if isinstance(block, types.RichBlockDivider):
        return divider()
    if isinstance(block, types.RichBlockFooter):
        return footer(block.text)
    if isinstance(block, types.RichBlockAnchor):
        return anchor_block(block.name)
    if isinstance(block, types.RichBlockPreformatted):
        return preformatted(block.text, language=block.language)
    if isinstance(block, types.RichBlockThinking):
        return thinking(block.text)
    if isinstance(block, types.RichBlockMathematicalExpression):
        return math_block(block.expression)
    if isinstance(block, types.RichBlockPullQuotation):
        return pull_quote(block.text, credit=block.credit)
    if isinstance(block, types.RichBlockExpandableBlockQuotation):
        return expandable_quote(block.text, credit=block.credit)
    if isinstance(block, types.RichBlockBlockQuotation):
        nested = [b for b in (_convert_block(x) for x in block.blocks) if b is not None]
        return blockquote(*nested, credit=block.credit)
    if isinstance(block, types.RichBlockDetails):
        nested = [b for b in (_convert_block(x) for x in block.blocks) if b is not None]
        return details(block.summary, *nested, is_open=block.is_open)
    if isinstance(block, types.RichBlockButtons):
        return buttons(*block.buttons, align=block.align) if block.buttons else None
    if isinstance(block, types.RichBlockTable):
        return table(block.cells, bordered=block.is_bordered, striped=block.is_striped, compact=block.is_compact, cap=block.caption)
    if isinstance(block, types.RichBlockList):
        converted_items = [
            list_item(
                *(b for b in (_convert_block(x) for x in item.blocks) if b is not None),
                has_checkbox=item.has_checkbox,
                is_checked=item.is_checked,
                value=item.value,
                type=item.type,
            )
            for item in block.items
        ]
        return bullet_list(*converted_items)
    if isinstance(block, types.RichBlockPhoto):
        return photo_block(photo_media(block.photo.file_id, has_spoiler=block.has_spoiler), cap=block.caption)
    if isinstance(block, types.RichBlockVideo):
        return video_block(video_media(block.video.file_id), cap=block.caption)
    if isinstance(block, types.RichBlockAnimation):
        return animation_block(animation_media(block.animation.file_id), cap=block.caption)
    if isinstance(block, types.RichBlockAudio):
        return audio_block(audio_media(block.audio.file_id), cap=block.caption)
    if isinstance(block, types.RichBlockDocument):
        return document_block(document_media(block.document.file_id), cap=block.caption)
    if isinstance(block, types.RichBlockVoiceNote):
        return voice_block(voice_media(block.voice_note.file_id), cap=block.caption)
    if isinstance(block, types.RichBlockCollage):
        nested = [b for b in (_convert_block(x) for x in block.blocks) if b is not None]
        return collage(*nested, cap=block.caption)
    if isinstance(block, types.RichBlockSlideshow):
        nested = [b for b in (_convert_block(x) for x in block.blocks) if b is not None]
        return slideshow(*nested, cap=block.caption)
    if isinstance(block, types.RichBlockMap):
        return map_block(
            block.location.latitude,
            block.location.longitude,
            zoom=block.zoom,
            width=block.width,
            height=block.height,
            cap=block.caption,
        )
    return None


def from_rich_message(rich_msg: "types.RichMessage") -> types.InputRichMessage:
    """Convert a received `types.RichMessage` into an editable `InputRichMessage`."""
    blocks = [b for b in (_convert_block(raw_b) for raw_b in rich_msg.blocks) if b is not None]
    if not blocks:
        blocks = [para("")]
    return message(*blocks, rtl=rich_msg.is_rtl)
