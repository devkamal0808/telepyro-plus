"""Broadcast card presets, message effect picker, and resilient batch broadcaster."""
from __future__ import annotations

import asyncio
import csv
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import io
import json
import time
from typing import Any, Awaitable, Callable, Iterable, Mapping, Sequence

from pyrogram import errors, types

from .builders import (
    RichTextArg,
    Style,
    bold,
    btn,
    bullet_list,
    button_grid,
    buttons,
    copy_btn,
    divider,
    heading,
    italic,
    list_item,
    para,
)
from .components import accordion, callout, card, kv_table
from .delivery import _safe_chat_id, get_effects, is_bot_client, send
from .formatting import badge, countdown, diff_block, price, secret, small_caps, timeline
from .ui import ProgressCard
from .validate import validate

_BLOCKED_ERRORS = tuple(
    cls
    for cls in (
        getattr(errors, "UserIsBlocked", None),
        getattr(errors, "UserBlocked", None),
        getattr(errors, "BotGroupsBlocked", None),
        getattr(errors, "YouBlockedUser", None),
    )
    if cls is not None
)

_DEACTIVATED_ERRORS = tuple(
    cls
    for cls in (
        getattr(errors, "InputUserDeactivated", None),
        getattr(errors, "UserDeactivated", None),
        getattr(errors, "UserDeactivatedBan", None),
        getattr(errors, "UserDeleted", None),
    )
    if cls is not None
)

_INVALID_PEER_ERRORS = tuple(
    cls
    for cls in (
        getattr(errors, "PeerIdInvalid", None),
        getattr(errors, "ChatWriteForbidden", None),
        getattr(errors, "ChatForbidden", None),
        getattr(errors, "UserIdInvalid", None),
        getattr(errors, "UsernameInvalid", None),
        getattr(errors, "UsernameNotOccupied", None),
        getattr(errors, "ChatIdInvalid", None),
    )
    if cls is not None
)

_FLOOD_ERRORS = tuple(
    cls
    for cls in (
        getattr(errors, "FloodWait", None),
        getattr(errors, "FloodPremiumWait", None),
    )
    if cls is not None
)

_EFFECT_CHAT_INVALID = getattr(errors, "EffectChatInvalid", None)


async def pick_effect(
    client,
    emoji: str | None = None,
    *,
    include_premium: bool = False,
) -> types.AvailableEffect | None:
    """Pick an available Telegram message effect (preferring free effects)."""
    effects = await get_effects(client)
    if not effects:
        return None
    pool = effects if include_premium else [e for e in effects if not getattr(e, "is_premium", False)]
    candidates = pool or effects
    if emoji:
        for eff in candidates:
            if getattr(eff, "emoji", None) == emoji:
                return eff
    return candidates[0]


def promo_card(
    title: RichTextArg,
    description: Any,
    *,
    badge_text: str = "LIMITED OFFER",
    badge_kind: str = "pro",
    new_price: int | float | str | None = None,
    old_price: int | float | str | None = None,
    currency: str = "₹",
    ends_at: datetime | timedelta | None = None,
    coupon: str | None = None,
    media_block: types.InputRichBlock | None = None,
    cta_buttons: Sequence[types.RichMessageButton] = (),
    footer_text: RichTextArg | None = None,
) -> types.InputRichMessage:
    """Build an eye-catching promotional broadcast card."""
    blocks: list[types.InputRichBlock] = []
    if media_block is not None:
        blocks.append(media_block)
    if badge_text:
        blocks.append(para(*badge(badge_text, badge_kind, style="marked")))
    blocks.append(para(description) if isinstance(description, (str, list, types.RichText)) else description)
    if new_price is not None:
        blocks.append(para("Offer Price: ", *price(new_price, old_price, currency=currency)))
    if ends_at is not None:
        blocks.append(para(*countdown(ends_at, prefix="⏳ Offer ends ")))
    if coupon is not None:
        blocks.append(para(*secret(coupon, label="🎟 Promo Code")))

    rows: list[types.InputRichBlockButtons] = []
    action_row = list(cta_buttons)
    if coupon is not None:
        action_row.append(copy_btn(f"📋 Copy {coupon}", coupon))
    if action_row:
        rows.extend(button_grid(action_row, cols=8))

    return card(
        title,
        blocks=blocks,
        buttons_rows=rows,
        footer_text=footer_text,
    )


def release_card(
    version: str,
    highlights: Any,
    *,
    title: RichTextArg = "New Release Available",
    changes: Sequence[tuple[RichTextArg, Any]] | Sequence[str] = (),
    before: str | None = None,
    after: str | None = None,
    cta_buttons: Sequence[types.RichMessageButton] = (),
    footer_text: RichTextArg | None = None,
) -> types.InputRichMessage:
    """Build a polished changelog / update announcement broadcast card."""
    blocks: list[types.InputRichBlock] = [
        para(*badge(version, "live", style="code"), "  ", small_caps("Release Notes")),
        callout(highlights, title="What's New", kind="tip"),
    ]
    if changes:
        if isinstance(changes[0], tuple):
            blocks.extend(accordion(changes, open_first=True))  # type: ignore[arg-type]
        else:
            blocks.append(bullet_list(*(list_item(para(item)) for item in changes)))
    if before is not None and after is not None:
        blocks.append(diff_block(before, after, fromfile="prev", tofile=version))

    rows = button_grid(cta_buttons, cols=8)
    return card(title, blocks=blocks, buttons_rows=rows, footer_text=footer_text)


def alert_card(
    title: RichTextArg,
    message_text: Any,
    *,
    level: str = "warn",
    eta_steps: Sequence[tuple[str, str] | tuple[str, str, str]] = (),
    ends_at: datetime | timedelta | None = None,
    cta_buttons: Sequence[types.RichMessageButton] = (),
    footer_text: RichTextArg | None = None,
) -> types.InputRichMessage:
    """Build an incident / maintenance / urgent broadcast card."""
    blocks: list[types.InputRichBlock] = [
        callout(message_text, title="Notice", kind=level),
    ]
    if ends_at is not None:
        blocks.append(para(*countdown(ends_at, prefix="⏳ Expected update ")))
    if eta_steps:
        blocks.append(timeline(eta_steps))

    rows = button_grid(cta_buttons, cols=8)
    return card(title, blocks=blocks, buttons_rows=rows, footer_text=footer_text)


def digest_card(
    title: RichTextArg,
    sections: Sequence[tuple[RichTextArg, Any]],
    *,
    subtitle: RichTextArg | None = None,
    summary_stats: Mapping[str, Any] | Sequence[tuple[RichTextArg, RichTextArg]] | None = None,
    cta_buttons: Sequence[types.RichMessageButton] = (),
    footer_text: RichTextArg | None = None,
) -> types.InputRichMessage:
    """Build a structured multi-section newsletter / digest broadcast card."""
    blocks: list[types.InputRichBlock] = []
    if summary_stats:
        blocks.append(kv_table(summary_stats, code_values=True))
    for idx, (sec_title, sec_body) in enumerate(sections, start=1):
        if idx > 1 or summary_stats:
            blocks.append(divider())
        blocks.append(heading(f"{idx}. {sec_title}" if isinstance(sec_title, str) else sec_title, size=4))
        if isinstance(sec_body, types.InputRichBlock):
            blocks.append(sec_body)
        elif isinstance(sec_body, (list, tuple)) and sec_body and all(isinstance(x, types.InputRichBlock) for x in sec_body):
            blocks.extend(sec_body)
        else:
            blocks.append(para(sec_body))

    rows = button_grid(cta_buttons, cols=8)
    return card(
        title,
        subtitle=subtitle,
        blocks=blocks,
        buttons_rows=rows,
        footer_text=footer_text,
    )


@dataclass
class BroadcastReport:
    """Summary of a completed or cancelled broadcast run."""

    total: int = 0
    sent: list[int | str] = field(default_factory=list)
    blocked: list[int | str] = field(default_factory=list)
    deactivated: list[int | str] = field(default_factory=list)
    invalid: list[int | str] = field(default_factory=list)
    failed: dict[int | str, str] = field(default_factory=dict)
    flood_waits: int = 0
    cancelled: bool = False
    dry_run: bool = False
    elapsed_seconds: float = 0.0

    @property
    def processed(self) -> int:
        return len(self.sent) + len(self.blocked) + len(self.deactivated) + len(self.invalid) + len(self.failed)

    @property
    def dead_ids(self) -> list[int | str]:
        """IDs that blocked the bot, deactivated, or are invalid (safe to prune)."""
        return [*self.blocked, *self.deactivated, *self.invalid]

    def to_dict(self) -> dict[str, Any]:
        return {
            "total": self.total,
            "processed": self.processed,
            "sent": list(self.sent),
            "blocked": list(self.blocked),
            "deactivated": list(self.deactivated),
            "invalid": list(self.invalid),
            "failed": {str(k): v for k, v in self.failed.items()},
            "flood_waits": self.flood_waits,
            "cancelled": self.cancelled,
            "dry_run": self.dry_run,
            "elapsed_seconds": round(self.elapsed_seconds, 3),
        }

    def to_json(self, *, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    def to_csv(self) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["chat_id", "status", "error"])
        for cid in self.sent:
            writer.writerow([cid, "dry_run_ok" if self.dry_run else "sent", ""])
        for cid in self.blocked:
            writer.writerow([cid, "blocked", ""])
        for cid in self.deactivated:
            writer.writerow([cid, "deactivated", ""])
        for cid in self.invalid:
            writer.writerow([cid, "invalid", ""])
        for cid, err in self.failed.items():
            writer.writerow([cid, "failed", err])
        return buf.getvalue()

    def to_document(self, filename: str = "broadcast_report.csv", *, caption: str = "") -> types.InputMediaDocument:
        """Pack the CSV report as a Kurigram `InputMediaDocument` ready to send."""
        data = io.BytesIO(self.to_csv().encode("utf-8"))
        data.name = filename
        return types.InputMediaDocument(media=data, caption=caption)

    def to_card(self, *, title: str = "📣 Broadcast Report", footer_text: str | None = None) -> types.InputRichMessage:
        status_kind = "warn" if self.cancelled else ("success" if not self.failed else "info")
        status_label = "Cancelled early" if self.cancelled else ("Dry-run completed" if self.dry_run else "Completed")
        return card(
            title,
            blocks=[
                callout(
                    f"{status_label} in {self.elapsed_seconds:.1f}s ({self.processed}/{self.total} processed).",
                    title="Summary",
                    kind=status_kind,
                ),
                kv_table(
                    [
                        ("Delivered", str(len(self.sent))),
                        ("Blocked Bot", str(len(self.blocked))),
                        ("Deactivated", str(len(self.deactivated))),
                        ("Invalid Peers", str(len(self.invalid))),
                        ("Other Errors", str(len(self.failed))),
                        ("FloodWait Retries", str(self.flood_waits)),
                    ],
                    key_header="Metric",
                    val_header="Count",
                    code_values=True,
                ),
            ],
            footer_text=footer_text,
        )


class Broadcaster:
    """Rate-limited, FloodWait-aware rich broadcast runner with live admin progress."""

    def __init__(
        self,
        client,
        *,
        rate_limit: float = 25.0,
        max_flood_wait: float = 60.0,
        max_retries: int = 3,
        is_bot: bool | None = None,
    ) -> None:
        self.client = client
        self.rate_limit = max(0.0, rate_limit)
        self.max_flood_wait = max_flood_wait
        self.max_retries = max_retries
        self._is_bot = is_bot

    async def _send_one(
        self,
        cid: int | str,
        msg: types.InputRichMessage,
        *,
        is_bot: bool,
        report: BroadcastReport,
        send_kw: dict[str, Any],
    ) -> None:
        kwargs = dict(send_kw)
        for attempt in range(self.max_retries + 1):
            try:
                await send(self.client, cid, msg, is_bot=is_bot, **kwargs)
                report.sent.append(cid)
                return
            except Exception as exc:
                if _EFFECT_CHAT_INVALID and isinstance(exc, _EFFECT_CHAT_INVALID) and kwargs.get("effect_id") is not None:
                    kwargs["effect_id"] = None
                    continue
                if _FLOOD_ERRORS and isinstance(exc, _FLOOD_ERRORS) and attempt < self.max_retries:
                    wait_s = float(getattr(exc, "value", 1) or 1)
                    if wait_s <= self.max_flood_wait:
                        report.flood_waits += 1
                        await asyncio.sleep(wait_s + 0.1)
                        continue
                if _BLOCKED_ERRORS and isinstance(exc, _BLOCKED_ERRORS):
                    report.blocked.append(cid)
                    return
                if _DEACTIVATED_ERRORS and isinstance(exc, _DEACTIVATED_ERRORS):
                    report.deactivated.append(cid)
                    return
                if _INVALID_PEER_ERRORS and isinstance(exc, _INVALID_PEER_ERRORS):
                    report.invalid.append(cid)
                    return
                report.failed[cid] = f"{type(exc).__name__}: {exc}"
                return

    async def run(
        self,
        targets: Iterable[int | str],
        msg_or_builder: types.InputRichMessage | Callable[[int | str], types.InputRichMessage],
        *,
        dry_run: bool = False,
        admin_chat_id: int | str | None = None,
        progress_interval: float = 2.0,
        cancel_event: asyncio.Event | None = None,
        cancel_callback_data: str | None = None,
        on_progress: Callable[[BroadcastReport], Awaitable[None]] | None = None,
        **send_kw,
    ) -> BroadcastReport:
        target_list = [_safe_chat_id(t) for t in targets]
        report = BroadcastReport(total=len(target_list), dry_run=dry_run)
        started = time.monotonic()

        is_bot = self._is_bot if self._is_bot is not None else await is_bot_client(self.client)
        min_gap = (1.0 / self.rate_limit) if (self.rate_limit > 0 and not dry_run) else 0.0

        progress_card: ProgressCard | None = None
        cancel_row = (
            buttons(btn("🛑 Cancel Broadcast", cancel_callback_data, style=Style.DANGER), align="center")
            if cancel_callback_data
            else None
        )
        if admin_chat_id is not None and not dry_run:
            progress_card = ProgressCard(
                "📣 Broadcasting...",
                steps=["Prepare audience", "Deliver messages", "Compile report"],
                min_interval=progress_interval,
            )
            await progress_card.start(
                self.client,
                admin_chat_id,
                status=f"0/{report.total} sent...",
                is_bot=is_bot,
            )

        last_send_t = 0.0
        for idx, cid in enumerate(target_list, start=1):
            if cancel_event is not None and cancel_event.is_set():
                report.cancelled = True
                break

            if min_gap > 0 and idx > 1:
                elapsed_since = time.monotonic() - last_send_t
                if elapsed_since < min_gap:
                    await asyncio.sleep(min_gap - elapsed_since)

            last_send_t = time.monotonic()
            msg = msg_or_builder(cid) if callable(msg_or_builder) else msg_or_builder
            if dry_run:
                try:
                    validate(msg)
                    report.sent.append(cid)
                except Exception as exc:
                    report.failed[cid] = f"{type(exc).__name__}: {exc}"
            else:
                await self._send_one(cid, msg, is_bot=is_bot, report=report, send_kw=send_kw)

            if progress_card is not None and report.total > 0:
                pct = int((idx / report.total) * 100)
                await progress_card.update(
                    pct,
                    f"{len(report.sent)} sent • {len(report.dead_ids)} skipped",
                    completed_steps=1 if pct < 100 else 2,
                    buttons_row=cancel_row,
                )
            if on_progress is not None:
                await on_progress(report)

        report.elapsed_seconds = time.monotonic() - started
        if progress_card is not None:
            done_text = (
                f"Cancelled at {report.processed}/{report.total}"
                if report.cancelled
                else f"Done: {len(report.sent)}/{report.total} delivered!"
            )
            await progress_card.finish(done_text)

        return report


async def broadcast(
    client,
    targets: Iterable[int | str],
    msg_or_builder: types.InputRichMessage | Callable[[int | str], types.InputRichMessage],
    *,
    dry_run: bool = False,
    rate_limit: float = 25.0,
    max_flood_wait: float = 60.0,
    is_bot: bool | None = None,
    admin_chat_id: int | str | None = None,
    progress_interval: float = 2.0,
    cancel_event: asyncio.Event | None = None,
    cancel_callback_data: str | None = None,
    on_progress: Callable[[BroadcastReport], Awaitable[None]] | None = None,
    **send_kw,
) -> BroadcastReport:
    """Broadcast a rich message (or per-user builder) safely to `targets`."""
    runner = Broadcaster(
        client,
        rate_limit=rate_limit,
        max_flood_wait=max_flood_wait,
        is_bot=is_bot,
    )
    return await runner.run(
        targets,
        msg_or_builder,
        dry_run=dry_run,
        admin_chat_id=admin_chat_id,
        progress_interval=progress_interval,
        cancel_event=cancel_event,
        cancel_callback_data=cancel_callback_data,
        on_progress=on_progress,
        **send_kw,
    )
