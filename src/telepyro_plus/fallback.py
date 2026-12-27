"""Plain-text and Telegram MessageEntity fallback compilers for InputRichMessage."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from html import escape as _html_escape
from html.parser import HTMLParser
import re
from typing import Any

from pyrogram import enums, types

from .builders import (
    _button_plain_text,
    _extract_button_icon,
    to_inline_keyboard_button as _to_inline_keyboard_button,
)

TELEGRAM_MAX_TEXT_LENGTH = 4096
TELEGRAM_MAX_CAPTION_LENGTH = 1024


@dataclass
class FallbackResult:
    """Compiled plain-text + MessageEntity + optional InlineKeyboardMarkup payload."""

    text: str
    entities: list[types.MessageEntity]
    reply_markup: types.InlineKeyboardMarkup | None = None


def _utf16_len(value: str) -> int:
    return len(value.encode("utf-16-le")) // 2


def _to_roman(num: int, *, upper: bool = False) -> str:
    if num <= 0:
        return str(num)
    numerals = (
        (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
        (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
        (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
    )
    out: list[str] = []
    rem = num
    for val, sym in numerals:
        while rem >= val:
            out.append(sym)
            rem -= val
    res = "".join(out)
    return res if upper else res.lower()


def _to_alpha(num: int, *, upper: bool = False) -> str:
    if num <= 0:
        return str(num)
    out: list[str] = []
    n = num
    base = ord("A" if upper else "a")
    while n > 0:
        n -= 1
        out.append(chr(base + (n % 26)))
        n //= 26
    return "".join(reversed(out))


def _format_list_marker(item: types.InputRichBlockListItem, index: int) -> str:
    if item.has_checkbox:
        return "☑" if item.is_checked else "☐"
    if item.type is None and item.value is None:
        return "•"
    num = item.value if item.value is not None else index
    kind = item.type or "1"
    if kind == "a":
        return f"{_to_alpha(num, upper=False)}."
    if kind == "A":
        return f"{_to_alpha(num, upper=True)}."
    if kind == "i":
        return f"{_to_roman(num, upper=False)}."
    if kind == "I":
        return f"{_to_roman(num, upper=True)}."
    return f"{num}."


class _PlainHTMLStripper(HTMLParser):
    """Best-effort HTML -> readable plain text converter for html_message fallback."""

    _BLOCK_BREAK_TAGS = {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr", "blockquote", "pre", "details", "summary", "tg-button-row"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        t = tag.lower()
        if t == "br":
            self._parts.append("\n")
        elif t == "hr":
            self._parts.append("\n───────────\n")
        elif t == "li":
            self._parts.append("\n• ")
        elif t == "td" or t == "th":
            if self._parts and not self._parts[-1].endswith(("\n", " | ")):
                self._parts.append(" | ")

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self._BLOCK_BREAK_TAGS:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        self._parts.append(data)

    def get_text(self) -> str:
        raw = "".join(self._parts)
        return re.sub(r"\n{3,}", "\n\n", raw).strip()


def _strip_rich_html(html_str: str) -> str:
    stripper = _PlainHTMLStripper()
    stripper.feed(html_str)
    stripper.close()
    return stripper.get_text() or html_str


# ── Markdown-string flatten (human-readable preview + legacy helper) ──
def _flatten_richtext(node: Any) -> str:
    if node is None:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, (list, tuple)):
        return "".join(_flatten_richtext(n) for n in node)

    inner = _flatten_richtext(getattr(node, "text", None))
    if isinstance(node, types.RichTextBold):
        return f"**{inner}**"
    if isinstance(node, types.RichTextItalic):
        return f"__{inner}__"
    if isinstance(node, types.RichTextUnderline):
        return f"--{inner}--"
    if isinstance(node, types.RichTextStrikethrough):
        return f"~~{inner}~~"
    if isinstance(node, types.RichTextSpoiler):
        return f"||{inner}||"
    if isinstance(node, types.RichTextCode):
        return f"`{inner}`"
    if isinstance(node, types.RichTextUrl):
        return f"[{inner}]({node.url})"
    if isinstance(node, types.RichTextTextMention):
        return f"[{inner}](tg://user?id={node.user.id})"
    if isinstance(node, types.RichTextMention):
        return f"{inner} (@{node.username})" if inner and inner != node.username else f"@{node.username}"
    if isinstance(node, types.RichTextCustomEmoji):
        return node.alternative_text or ""
    if isinstance(node, types.RichTextTonAddress):
        return inner or node.address
    if isinstance(
        node,
        (
            types.RichTextHashtag,
            types.RichTextBotCommand,
            types.RichTextPhoneNumber,
            types.RichTextEmailAddress,
            types.RichTextCashtag,
            types.RichTextBankCardNumber,
            types.RichTextSubscript,
            types.RichTextSuperscript,
            types.RichTextMarked,
            types.RichTextAnchor,
            types.RichTextAnchorLink,
            types.RichTextReference,
            types.RichTextReferenceLink,
            types.RichTextDateTime,
        ),
    ):
        return inner
    if isinstance(node, types.RichTextMathematicalExpression):
        return node.expression
    if isinstance(node, types.RichTextButton):
        return f"[{_flatten_richtext(getattr(node.button, 'text', ''))}]"
    return inner or str(node)


def _flatten_block(block: Any) -> str:
    if isinstance(block, types.InputRichBlockParagraph):
        return _flatten_richtext(block.text)
    if isinstance(block, types.InputRichBlockFooter):
        return _flatten_richtext(block.text)
    if isinstance(block, types.InputRichBlockSectionHeading):
        return _flatten_richtext(block.text).upper()
    if isinstance(block, types.InputRichBlockDivider):
        return "───────────"
    if isinstance(block, types.InputRichBlockPreformatted):
        return f"```{block.language or ''}\n{_flatten_richtext(block.text)}\n```"
    if isinstance(block, (types.InputRichBlockPullQuotation, types.InputRichBlockExpandableBlockQuotation)):
        quote = f"> {_flatten_richtext(block.text)}"
        credit = getattr(block, "credit", None)
        return f"{quote}\n— {_flatten_richtext(credit)}" if credit else quote
    if isinstance(block, types.InputRichBlockBlockQuotation):
        body = "\n".join(f"> {line}" for line in "\n".join(_flatten_block(b) for b in block.blocks).splitlines())
        return f"{body}\n— {_flatten_richtext(block.credit)}" if block.credit else body
    if isinstance(block, types.InputRichBlockDetails):
        inner = "\n".join(_flatten_block(b) for b in block.blocks)
        return f"{_flatten_richtext(block.summary)}\n{inner}"
    if isinstance(block, types.InputRichBlockList):
        lines = []
        for idx, item in enumerate(block.items, start=1):
            mark = _format_list_marker(item, idx)
            lines.append(f"{mark} " + " ".join(_flatten_block(b) for b in item.blocks))
        return "\n".join(lines)
    if isinstance(block, types.InputRichBlockButtons):
        return " | ".join(f"[{_flatten_richtext(b.text)}]" for b in block.buttons)
    if isinstance(block, types.InputRichBlockAnchor):
        return ""
    if isinstance(block, types.InputRichBlockMathematicalExpression):
        return block.expression
    if isinstance(
        block,
        (
            types.InputRichBlockPhoto,
            types.InputRichBlockVideo,
            types.InputRichBlockAnimation,
            types.InputRichBlockAudio,
            types.InputRichBlockDocument,
            types.InputRichBlockVoiceNote,
            types.InputRichBlockCollage,
            types.InputRichBlockSlideshow,
            types.InputRichBlockMap,
        ),
    ):
        label = type(block).__name__.replace("InputRichBlock", "")
        cap = getattr(block, "caption", None)
        cap_text = f": {_flatten_richtext(cap.text)}" if cap else ""
        credit_text = f" ({_flatten_richtext(cap.credit)})" if cap and cap.credit else ""
        return f"[{label}{cap_text}{credit_text}]"
    if isinstance(block, types.InputRichBlockThinking):
        return f"[Thinking] {_flatten_richtext(block.text)}"
    if isinstance(block, types.InputRichBlockTable):
        rows = [" | ".join(_flatten_richtext(c.text) for c in row) for row in block.cells]
        if block.caption:
            rows.insert(0, _flatten_richtext(block.caption))
        return "\n".join(rows)
    return ""


def flatten_message(rich_message: "types.InputRichMessage") -> str:
    """Best-effort plain-text/Markdown rendering of an `InputRichMessage`."""
    if rich_message.markdown:
        return rich_message.markdown
    if rich_message.html:
        return _strip_rich_html(rich_message.html)
    lines = [_flatten_block(b) for b in (rich_message.blocks or [])]
    return "\n".join(line for line in lines if line)


# ── Entity-native compiler (parse_mode-independent fallback) ───────────
class _EntityBuilder:
    def __init__(self) -> None:
        self.chunks: list[str] = []
        self.utf16_offset: int = 0
        self.entities: list[types.MessageEntity] = []
        self.keyboard_rows: list[list[types.InlineKeyboardButton]] = []

    def append_str(self, s: str) -> None:
        if not s:
            return
        self.chunks.append(s)
        self.utf16_offset += _utf16_len(s)

    def add_entity(self, entity_type: enums.MessageEntityType, start: int, end: int, **kw) -> None:
        length = end - start
        if length > 0:
            self.entities.append(types.MessageEntity(type=entity_type, offset=start, length=length, **kw))

    def emit_richtext(self, node: Any) -> None:
        if node is None:
            return
        if isinstance(node, str):
            self.append_str(node)
            return
        if isinstance(node, (list, tuple)):
            for item in node:
                self.emit_richtext(item)
            return

        if isinstance(node, types.RichTextMathematicalExpression):
            start = self.utf16_offset
            self.append_str(node.expression)
            self.add_entity(enums.MessageEntityType.CODE, start, self.utf16_offset)
            return

        if isinstance(node, types.RichTextCustomEmoji):
            start = self.utf16_offset
            self.append_str(node.alternative_text or "✨")
            self.add_entity(
                enums.MessageEntityType.CUSTOM_EMOJI,
                start,
                self.utf16_offset,
                custom_emoji_id=str(node.custom_emoji_id),
            )
            return

        if isinstance(node, types.RichTextButton):
            label = _button_plain_text(node.button)
            self.append_str(f"[{label}]")
            return

        start = self.utf16_offset
        if isinstance(node, types.RichTextMention):
            inner = getattr(node, "text", None)
            if inner:
                self.emit_richtext(inner)
                if inner != node.username:
                    self.append_str(f" (@{node.username})")
            else:
                self.append_str(f"@{node.username}")
            return

        self.emit_richtext(getattr(node, "text", None))
        end = self.utf16_offset

        if isinstance(node, types.RichTextBold):
            self.add_entity(enums.MessageEntityType.BOLD, start, end)
        elif isinstance(node, types.RichTextItalic):
            self.add_entity(enums.MessageEntityType.ITALIC, start, end)
        elif isinstance(node, types.RichTextUnderline):
            self.add_entity(enums.MessageEntityType.UNDERLINE, start, end)
        elif isinstance(node, types.RichTextStrikethrough):
            self.add_entity(enums.MessageEntityType.STRIKETHROUGH, start, end)
        elif isinstance(node, types.RichTextSpoiler):
            self.add_entity(enums.MessageEntityType.SPOILER, start, end)
        elif isinstance(node, types.RichTextCode):
            self.add_entity(enums.MessageEntityType.CODE, start, end)
        elif isinstance(node, types.RichTextUrl):
            self.add_entity(enums.MessageEntityType.TEXT_LINK, start, end, url=node.url)
        elif isinstance(node, types.RichTextTextMention):
            self.add_entity(enums.MessageEntityType.TEXT_MENTION, start, end, user=node.user)
        elif isinstance(node, types.RichTextDateTime):
            dt = datetime.now() + node.date if isinstance(node.date, timedelta) else node.date
            self.add_entity(
                enums.MessageEntityType.DATE_TIME,
                start,
                end,
                unix_time=int(dt.timestamp()),
                date_time_format=node.date_time_format,
            )
        elif isinstance(node, types.RichTextTonAddress):
            self.add_entity(enums.MessageEntityType.TON_ADDRESS, start, end)

    def emit_block(self, block: Any, *, include_buttons: bool) -> bool:
        if isinstance(block, types.InputRichBlockAnchor):
            return False

        if isinstance(block, types.InputRichBlockButtons):
            if include_buttons:
                row = [_to_inline_keyboard_button(b) for b in block.buttons]
                if row:
                    self.keyboard_rows.append(row)
                return False
            self.append_str(" | ".join(f"[{_button_plain_text(b)}]" for b in block.buttons))
            return True

        if isinstance(block, types.InputRichBlockParagraph):
            self.emit_richtext(block.text)
            return True

        if isinstance(block, types.InputRichBlockFooter):
            start = self.utf16_offset
            self.emit_richtext(block.text)
            self.add_entity(enums.MessageEntityType.ITALIC, start, self.utf16_offset)
            return True

        if isinstance(block, types.InputRichBlockSectionHeading):
            start = self.utf16_offset
            self.emit_richtext(block.text)
            self.add_entity(enums.MessageEntityType.BOLD, start, self.utf16_offset)
            return True

        if isinstance(block, types.InputRichBlockDivider):
            self.append_str("───────────")
            return True

        if isinstance(block, types.InputRichBlockPreformatted):
            start = self.utf16_offset
            self.emit_richtext(block.text)
            self.add_entity(enums.MessageEntityType.PRE, start, self.utf16_offset, language=block.language or "")
            return True

        if isinstance(block, types.InputRichBlockPullQuotation):
            start = self.utf16_offset
            self.emit_richtext(block.text)
            if block.credit:
                self.append_str("\n— ")
                self.emit_richtext(block.credit)
            self.add_entity(enums.MessageEntityType.BLOCKQUOTE, start, self.utf16_offset)
            return True

        if isinstance(block, types.InputRichBlockExpandableBlockQuotation):
            start = self.utf16_offset
            self.emit_richtext(block.text)
            if block.credit:
                self.append_str("\n— ")
                self.emit_richtext(block.credit)
            self.add_entity(enums.MessageEntityType.BLOCKQUOTE, start, self.utf16_offset, expandable=True)
            return True

        if isinstance(block, types.InputRichBlockBlockQuotation):
            start = self.utf16_offset
            wrote_any = False
            for nested in block.blocks:
                if wrote_any:
                    self.append_str("\n")
                if self.emit_block(nested, include_buttons=False):
                    wrote_any = True
            if block.credit:
                if wrote_any:
                    self.append_str("\n")
                self.append_str("— ")
                self.emit_richtext(block.credit)
            self.add_entity(enums.MessageEntityType.BLOCKQUOTE, start, self.utf16_offset)
            return True

        if isinstance(block, types.InputRichBlockDetails):
            start = self.utf16_offset
            self.emit_richtext(block.summary)
            self.add_entity(enums.MessageEntityType.BOLD, start, self.utf16_offset)
            body_start = self.utf16_offset + _utf16_len("\n")
            wrote = False
            for nested in block.blocks:
                self.append_str("\n")
                if self.emit_block(nested, include_buttons=include_buttons):
                    wrote = True
            if wrote and not block.is_open:
                self.add_entity(enums.MessageEntityType.BLOCKQUOTE, body_start, self.utf16_offset, expandable=True)
            return True

        if isinstance(block, types.InputRichBlockList):
            for idx, item in enumerate(block.items, start=1):
                if idx > 1:
                    self.append_str("\n")
                self.append_str(_format_list_marker(item, idx) + " ")
                for b_idx, nested in enumerate(item.blocks):
                    if b_idx > 0:
                        self.append_str(" ")
                    self.emit_block(nested, include_buttons=include_buttons)
            return bool(block.items)

        if isinstance(block, types.InputRichBlockThinking):
            start = self.utf16_offset
            self.append_str("Thinking:\n")
            self.emit_richtext(block.text)
            self.add_entity(enums.MessageEntityType.BLOCKQUOTE, start, self.utf16_offset, expandable=True)
            return True

        if isinstance(block, types.InputRichBlockMathematicalExpression):
            start = self.utf16_offset
            self.append_str(block.expression)
            self.add_entity(enums.MessageEntityType.PRE, start, self.utf16_offset, language="latex")
            return True

        if isinstance(block, types.InputRichBlockTable):
            if block.caption:
                start = self.utf16_offset
                self.emit_richtext(block.caption)
                self.add_entity(enums.MessageEntityType.BOLD, start, self.utf16_offset)
                if block.cells:
                    self.append_str("\n")
            for r_idx, row in enumerate(block.cells):
                if r_idx > 0:
                    self.append_str("\n")
                for c_idx, cell in enumerate(row):
                    if c_idx > 0:
                        self.append_str(" | ")
                    c_start = self.utf16_offset
                    self.emit_richtext(cell.text)
                    if cell.is_header:
                        self.add_entity(enums.MessageEntityType.BOLD, c_start, self.utf16_offset)
            return bool(block.cells or block.caption)

        if isinstance(
            block,
            (
                types.InputRichBlockPhoto,
                types.InputRichBlockVideo,
                types.InputRichBlockAnimation,
                types.InputRichBlockAudio,
                types.InputRichBlockDocument,
                types.InputRichBlockVoiceNote,
                types.InputRichBlockCollage,
                types.InputRichBlockSlideshow,
                types.InputRichBlockMap,
            ),
        ):
            label = type(block).__name__.replace("InputRichBlock", "")
            self.append_str(f"[{label}")
            cap = getattr(block, "caption", None)
            if cap:
                self.append_str(": ")
                self.emit_richtext(cap.text)
                if cap.credit:
                    self.append_str(" — ")
                    self.emit_richtext(cap.credit)
            self.append_str("]")
            return True

        return False


def _truncate_fallback(text: str, entities: list[types.MessageEntity], max_length: int) -> tuple[str, list[types.MessageEntity]]:
    if len(text) <= max_length:
        return text, entities
    suffix = "…"
    cut = max(0, max_length - len(suffix))
    truncated = text[:cut] + suffix
    limit_u16 = _utf16_len(text[:cut])
    kept: list[types.MessageEntity] = []
    for ent in entities:
        if ent.offset >= limit_u16:
            continue
        new_end = min(ent.offset + ent.length, limit_u16)
        if new_end > ent.offset:
            kept.append(
                types.MessageEntity(
                    type=ent.type,
                    offset=ent.offset,
                    length=new_end - ent.offset,
                    url=ent.url,
                    user=ent.user,
                    language=ent.language,
                    custom_emoji_id=ent.custom_emoji_id,
                    expandable=ent.expandable,
                    unix_time=ent.unix_time,
                    date_time_format=ent.date_time_format,
                )
            )
    return truncated, kept


def flatten_to_entities(
    rich_message: "types.InputRichMessage",
    *,
    include_buttons: bool = True,
    max_length: int = TELEGRAM_MAX_TEXT_LENGTH,
) -> FallbackResult:
    """Compile an `InputRichMessage` to `(text, entities, reply_markup)`.

    Uses native `MessageEntity` objects with UTF-16 offsets so formatting
    survives regardless of `Client.parse_mode`, and extracts `tp.buttons(...)`
    into a classic `InlineKeyboardMarkup` when `include_buttons=True`.
    """
    if rich_message.markdown:
        text = rich_message.markdown[:max_length]
        return FallbackResult(text=text, entities=[], reply_markup=None)
    if rich_message.html:
        text = _strip_rich_html(rich_message.html)[:max_length]
        return FallbackResult(text=text, entities=[], reply_markup=None)

    builder = _EntityBuilder()
    wrote_line = False
    for block in rich_message.blocks or []:
        if isinstance(block, types.InputRichBlockButtons) and include_buttons:
            builder.emit_block(block, include_buttons=True)
            continue
        if wrote_line:
            builder.append_str("\n")
        if builder.emit_block(block, include_buttons=include_buttons):
            wrote_line = True

    text = "".join(builder.chunks).rstrip("\n")
    entities = builder.entities
    if not text and builder.keyboard_rows:
        text = "Choose an option:"

    text, entities = _truncate_fallback(text, entities, max_length)
    markup = types.InlineKeyboardMarkup(builder.keyboard_rows) if builder.keyboard_rows else None
    return FallbackResult(text=text, entities=entities, reply_markup=markup)


def to_caption(
    rich_message: "types.InputRichMessage",
    *,
    include_buttons: bool = True,
    max_length: int = TELEGRAM_MAX_CAPTION_LENGTH,
) -> FallbackResult:
    """Compile an `InputRichMessage` to media `(caption, caption_entities, reply_markup)`.

    Enforces Telegram's 1024-character media caption limit and automatically
    converts `tp.buttons(...)` rows into colored `InlineKeyboardMarkup`.
    """
    return flatten_to_entities(
        rich_message,
        include_buttons=include_buttons,
        max_length=max_length,
    )


def split_fallback_text(text: str, *, max_length: int = TELEGRAM_MAX_TEXT_LENGTH) -> list[str]:
    """Split long plain text cleanly on newline/word boundaries within `max_length`."""
    if len(text) <= max_length:
        return [text]
    chunks: list[str] = []
    remaining = text
    while len(remaining) > max_length:
        cut = remaining.rfind("\n", 0, max_length)
        if cut <= 0:
            cut = remaining.rfind(" ", 0, max_length)
        if cut <= 0:
            cut = max_length
        chunks.append(remaining[:cut].rstrip())
        remaining = remaining[cut:].lstrip("\n ")
    if remaining:
        chunks.append(remaining)
    return chunks


# ── Rich-to-HTML exporter ───────────────────────────────────────────────
def _richtext_to_html(node: Any) -> str:
    if node is None:
        return ""
    if isinstance(node, str):
        return _html_escape(node, quote=False)
    if isinstance(node, (list, tuple)):
        return "".join(_richtext_to_html(n) for n in node)

    inner = _richtext_to_html(getattr(node, "text", None))
    if isinstance(node, types.RichTextBold):
        return f"<b>{inner}</b>"
    if isinstance(node, types.RichTextItalic):
        return f"<i>{inner}</i>"
    if isinstance(node, types.RichTextUnderline):
        return f"<u>{inner}</u>"
    if isinstance(node, types.RichTextStrikethrough):
        return f"<s>{inner}</s>"
    if isinstance(node, types.RichTextSpoiler):
        return f"<tg-spoiler>{inner}</tg-spoiler>"
    if isinstance(node, types.RichTextCode):
        return f"<code>{inner}</code>"
    if isinstance(node, types.RichTextMarked):
        return f"<mark>{inner}</mark>"
    if isinstance(node, types.RichTextSubscript):
        return f"<sub>{inner}</sub>"
    if isinstance(node, types.RichTextSuperscript):
        return f"<sup>{inner}</sup>"
    if isinstance(node, types.RichTextUrl):
        return f'<a href="{_html_escape(node.url, quote=True)}">{inner}</a>'
    if isinstance(node, types.RichTextTextMention):
        return f'<a href="tg://user?id={node.user.id}">{inner}</a>'
    if isinstance(node, types.RichTextCustomEmoji):
        return f'<tg-emoji emoji-id="{_html_escape(str(node.custom_emoji_id), quote=True)}">{_html_escape(node.alternative_text or "")}</tg-emoji>'
    if isinstance(node, types.RichTextMathematicalExpression):
        return f"<tg-math>{_html_escape(node.expression)}</tg-math>"
    if isinstance(node, types.RichTextDateTime):
        dt = datetime.now() + node.date if isinstance(node.date, timedelta) else node.date
        fmt_attr = f' format="{_html_escape(node.date_time_format, quote=True)}"' if node.date_time_format else ""
        return f'<tg-time unix="{int(dt.timestamp())}"{fmt_attr}>{inner}</tg-time>'
    if isinstance(node, types.RichTextButton):
        return _button_to_html(node.button)
    return inner


def _button_to_html(btn: "types.RichMessageButton") -> str:
    attrs: list[str] = []
    if btn.style and btn.style != enums.ButtonStyle.DEFAULT:
        attrs.append(f'style="{btn.style.value}"')
    if btn.callback_data is not None:
        cb = btn.callback_data.decode("utf-8", "ignore") if isinstance(btn.callback_data, bytes) else btn.callback_data
        attrs.append(f'callback-data="{_html_escape(cb, quote=True)}"')
    elif btn.url is not None:
        attrs.append(f'url="{_html_escape(btn.url, quote=True)}"')
    elif btn.copy_text is not None:
        attrs.append(f'copy-text="{_html_escape(btn.copy_text.text, quote=True)}"')
    elif btn.disabled is not None:
        attrs.append("disabled")
    attr_str = (" " + " ".join(attrs)) if attrs else ""
    return f"<button{attr_str}>{_richtext_to_html(btn.text)}</button>"


def _block_to_html(block: Any) -> str:
    if isinstance(block, types.InputRichBlockParagraph):
        return f"<p>{_richtext_to_html(block.text)}</p>"
    if isinstance(block, types.InputRichBlockSectionHeading):
        lvl = max(1, min(6, int(block.size)))
        return f"<h{lvl}>{_richtext_to_html(block.text)}</h{lvl}>"
    if isinstance(block, types.InputRichBlockDivider):
        return "<hr/>"
    if isinstance(block, types.InputRichBlockFooter):
        return f"<footer>{_richtext_to_html(block.text)}</footer>"
    if isinstance(block, types.InputRichBlockAnchor):
        return f'<a name="{_html_escape(block.name, quote=True)}"></a>'
    if isinstance(block, types.InputRichBlockPreformatted):
        lang = f' class="language-{_html_escape(block.language, quote=True)}"' if block.language else ""
        return f"<pre><code{lang}>{_richtext_to_html(block.text)}</code></pre>"
    if isinstance(block, types.InputRichBlockMathematicalExpression):
        return f"<tg-math-block>{_html_escape(block.expression)}</tg-math-block>"
    if isinstance(block, types.InputRichBlockThinking):
        return f"<tg-thinking>{_richtext_to_html(block.text)}</tg-thinking>"
    if isinstance(block, types.InputRichBlockPullQuotation):
        return f"<aside>{_richtext_to_html(block.text)}</aside>"
    if isinstance(block, types.InputRichBlockExpandableBlockQuotation):
        return f"<blockquote expandable>{_richtext_to_html(block.text)}</blockquote>"
    if isinstance(block, types.InputRichBlockBlockQuotation):
        inner = "".join(_block_to_html(b) for b in block.blocks)
        return f"<blockquote>{inner}</blockquote>"
    if isinstance(block, types.InputRichBlockDetails):
        open_attr = " open" if block.is_open else ""
        inner = "".join(_block_to_html(b) for b in block.blocks)
        return f"<details{open_attr}><summary>{_richtext_to_html(block.summary)}</summary>{inner}</details>"
    if isinstance(block, types.InputRichBlockList):
        ordered = any(i.value is not None or i.type is not None for i in block.items)
        tag = "ol" if ordered else "ul"
        items_html = "".join(f"<li>{''.join(_block_to_html(b) for b in item.blocks)}</li>" for item in block.items)
        return f"<{tag}>{items_html}</{tag}>"
    if isinstance(block, types.InputRichBlockTable):
        rows_html = []
        for row in block.cells:
            cells_html = []
            for cell in row:
                ctag = "th" if cell.is_header else "td"
                cs = f' colspan="{cell.colspan}"' if cell.colspan else ""
                rs = f' rowspan="{cell.rowspan}"' if cell.rowspan else ""
                cells_html.append(f"<{ctag}{cs}{rs}>{_richtext_to_html(cell.text)}</{ctag}>")
            rows_html.append(f"<tr>{''.join(cells_html)}</tr>")
        return f"<table>{''.join(rows_html)}</table>"
    if isinstance(block, types.InputRichBlockButtons):
        align_attr = f' align="{_html_escape(block.align, quote=True)}"' if block.align else ""
        return f"<tg-button-row{align_attr}>{''.join(_button_to_html(b) for b in block.buttons)}</tg-button-row>"
    return f"<p>{_html_escape(_flatten_block(block))}</p>"


def to_html(rich_message: "types.InputRichMessage") -> str:
    """Export an `InputRichMessage` into Bot API 10.1+ Rich HTML markup."""
    if rich_message.html:
        return rich_message.html
    if rich_message.markdown:
        return _html_escape(rich_message.markdown)
    return "\n".join(_block_to_html(b) for b in (rich_message.blocks or []))
