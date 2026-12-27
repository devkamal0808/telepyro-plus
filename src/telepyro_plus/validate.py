"""Pre-flight validation for InputRichMessage payloads against Telegram/Kurigram constraints."""
from __future__ import annotations

import re
from typing import Any

from pyrogram import enums, types

_VALID_MEDIA_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_VALID_BUTTON_ALIGNS = {"left", "center", "right"}
_VALID_ORDERED_TYPES = {"1", "a", "A", "i", "I"}
_VALID_URL_SCHEMES = ("http://", "https://", "tg://")
MAX_RICH_MESSAGE_CHARS = 32768


class RichValidationError(ValueError):
    """Raised when an InputRichMessage violates Telegram/Kurigram constraints."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        joined = "\n  - ".join(errors)
        super().__init__(f"Invalid rich message ({len(errors)} issue(s)):\n  - {joined}")


def _find_disallowed_button_richtext(node: Any) -> str | None:
    if node is None or isinstance(node, str):
        return None
    if isinstance(node, types.RichTextCustomEmoji):
        return None
    if isinstance(node, types.RichTextDateTime):
        if node.text is None or isinstance(node.text, str):
            return None
        if isinstance(node.text, (list, tuple)) and all(isinstance(x, str) for x in node.text):
            return None
        return _find_disallowed_button_richtext(node.text) or type(node.text).__name__
    if isinstance(node, (list, tuple)):
        for item in node:
            bad = _find_disallowed_button_richtext(item)
            if bad is not None:
                return bad
        return None
    return type(node).__name__


def _button_has_text(node: Any) -> bool:
    if node is None:
        return False
    if isinstance(node, str):
        return bool(node)
    if isinstance(node, (types.RichTextCustomEmoji, types.RichTextDateTime)):
        return True
    if isinstance(node, (list, tuple)):
        return any(_button_has_text(item) for item in node)
    return bool(_richtext_char_len(node))


def _check_button(btn: Any, path: str, errors: list[str]) -> None:
    if not isinstance(btn, types.RichMessageButton):
        errors.append(f"{path}: expected RichMessageButton, got {type(btn).__name__}")
        return

    disallowed = _find_disallowed_button_richtext(btn.text)
    if disallowed is not None:
        errors.append(
            f"{path}.text: RichMessageButton label only allows plain text, custom_emoji(), "
            f"and date_time(); got {disallowed}"
        )
    if not _button_has_text(btn.text):
        errors.append(f"{path}.text: button label cannot be empty")
    _check_richtext(btn.text, f"{path}.text", errors)

    set_fields = [
        name
        for name, val in (
            ("url", btn.url),
            ("callback_data", btn.callback_data),
            ("web_app", btn.web_app),
            ("login_url", btn.login_url),
            ("switch_inline_query", btn.switch_inline_query),
            ("switch_inline_query_current_chat", btn.switch_inline_query_current_chat),
            ("switch_inline_query_chosen_chat", btn.switch_inline_query_chosen_chat),
            ("copy_text", btn.copy_text),
            ("disabled", btn.disabled),
        )
        if val is not None
    ]
    if len(set_fields) != 1:
        errors.append(f"{path}: exactly one button action must be set, got {set_fields or 'none'}")

    if btn.style == enums.ButtonStyle.LINK and btn.callback_data is None:
        errors.append(f"{path}: Style.LINK is only allowed on callback buttons")

    if btn.callback_data is not None:
        raw = btn.callback_data.encode("utf-8") if isinstance(btn.callback_data, str) else btn.callback_data
        if not (1 <= len(raw) <= 64):
            errors.append(f"{path}: callback_data must be 1-64 UTF-8 bytes, got {len(raw)}")

    if btn.copy_text is not None and len(btn.copy_text.text) > 256:
        errors.append(f"{path}: copy_text exceeds 256 characters ({len(btn.copy_text.text)})")

    if btn.url is not None and not str(btn.url).startswith(_VALID_URL_SCHEMES):
        errors.append(f"{path}: url must start with http://, https://, or tg://, got {btn.url!r}")


def _richtext_char_len(node: Any) -> int:
    if node is None:
        return 0
    if isinstance(node, str):
        return len(node)
    if isinstance(node, (list, tuple)):
        return sum(_richtext_char_len(x) for x in node)
    if hasattr(node, "text"):
        return _richtext_char_len(node.text)
    if hasattr(node, "expression"):
        return len(node.expression)
    if hasattr(node, "alternative_text"):
        return len(node.alternative_text)
    return 0


def _check_richtext(node: Any, path: str, errors: list[str]) -> None:
    if node is None or isinstance(node, str):
        return
    if isinstance(node, (list, tuple)):
        for idx, item in enumerate(node):
            _check_richtext(item, f"{path}[{idx}]", errors)
        return
    if isinstance(node, types.RichTextCustomEmoji):
        if not str(node.custom_emoji_id).isdigit():
            errors.append(f"{path}: custom_emoji_id must be numeric digits, got {node.custom_emoji_id!r}")
        return
    if isinstance(node, types.RichTextUrl):
        url = str(node.url)
        if not (url.startswith(_VALID_URL_SCHEMES) or url.startswith("#")):
            errors.append(f"{path}: link url must start with http://, https://, tg://, or #, got {url!r}")
    if isinstance(node, types.RichTextButton):
        _check_button(node.button, f"{path}.button", errors)
        return
    if hasattr(node, "text"):
        _check_richtext(node.text, f"{path}.text", errors)


def _check_block(block: Any, path: str, errors: list[str], *, for_draft: bool = False) -> None:
    if isinstance(block, types.InputRichBlockListItem):
        errors.append(f"{path}: InputRichBlockListItem must be wrapped in bullet_list() or ordered_list()")
        return
    if not isinstance(block, types.InputRichBlock):
        errors.append(f"{path}: expected InputRichBlock, got {type(block).__name__}")
        return
    if isinstance(block, types.InputRichBlockThinking) and not for_draft:
        errors.append(
            f"{path}: InputRichBlockThinking is only supported in streamed drafts (tp.stream()), not send()/edit()"
        )
    if isinstance(block, types.InputRichBlockButtons):
        if not (1 <= len(block.buttons) <= 8):
            errors.append(f"{path}: button row must have 1-8 buttons, got {len(block.buttons)}")
        if block.align is not None and block.align not in _VALID_BUTTON_ALIGNS:
            errors.append(f"{path}: align must be one of {sorted(_VALID_BUTTON_ALIGNS)}, got {block.align!r}")
        for idx, btn in enumerate(block.buttons):
            _check_button(btn, f"{path}.buttons[{idx}]", errors)
        return

    if isinstance(block, types.InputRichBlockSectionHeading):
        if not (1 <= block.size <= 6):
            errors.append(f"{path}: heading size must be 1-6, got {block.size!r}")
        _check_richtext(block.text, f"{path}.text", errors)
        return

    if isinstance(block, types.InputRichBlockMap):
        if block.zoom is not None and not (0 <= block.zoom <= 24):
            errors.append(f"{path}: map zoom must be 0-24, got {block.zoom!r}")
        w = block.width or 0
        h = block.height or 0
        if not (0 <= w <= 10000) or not (0 <= h <= 10000):
            errors.append(f"{path}: map width/height must be 0-10000, got {w}x{h}")
        if w + h > 10000:
            errors.append(f"{path}: map width + height must not exceed 10000 (got {w + h})")
        if w > 0 and h > 0 and max(w / h, h / w) > 20:
            errors.append(f"{path}: map width/height ratio must be at most 20 (got {w}x{h})")
        return

    if isinstance(block, types.InputRichBlockList):
        if not block.items:
            errors.append(f"{path}: list cannot be empty")
        for idx, item in enumerate(block.items):
            if not item.blocks:
                errors.append(f"{path}.items[{idx}]: list_item must contain at least one block")
            if item.type is not None and item.type not in _VALID_ORDERED_TYPES:
                errors.append(
                    f"{path}.items[{idx}]: list_item type must be one of {sorted(_VALID_ORDERED_TYPES)}, got {item.type!r}"
                )
            for b_idx, nested in enumerate(item.blocks):
                _check_block(nested, f"{path}.items[{idx}].blocks[{b_idx}]", errors, for_draft=for_draft)
        return

    if isinstance(block, (types.InputRichBlockDetails, types.InputRichBlockBlockQuotation,
                          types.InputRichBlockCollage, types.InputRichBlockSlideshow)):
        if isinstance(block, (types.InputRichBlockCollage, types.InputRichBlockSlideshow)) and not block.blocks:
            errors.append(f"{path}: {type(block).__name__} cannot be empty")
        if hasattr(block, "summary"):
            _check_richtext(block.summary, f"{path}.summary", errors)
        for b_idx, nested in enumerate(block.blocks):
            _check_block(nested, f"{path}.blocks[{b_idx}]", errors, for_draft=for_draft)
        return

    if isinstance(block, types.InputRichBlockTable):
        if not block.cells or any(not row for row in block.cells):
            errors.append(f"{path}: table rows and cells cannot be empty")
        for r_idx, row in enumerate(block.cells):
            for c_idx, cell in enumerate(row):
                _check_richtext(cell.text, f"{path}.cells[{r_idx}][{c_idx}]", errors)
        return

    if hasattr(block, "text"):
        _check_richtext(block.text, f"{path}.text", errors)


def check(msg: "types.InputRichMessage", *, for_draft: bool = False) -> list[str]:
    """Return a list of validation issues for `msg` without raising."""
    errors: list[str] = []
    if not isinstance(msg, types.InputRichMessage):
        return [f"expected InputRichMessage, got {type(msg).__name__}"]

    modes = sum(bool(x) for x in (msg.blocks, msg.html, msg.markdown))
    if modes == 0:
        errors.append("InputRichMessage must provide one of blocks, html, or markdown")
    elif modes > 1:
        errors.append("InputRichMessage must provide only one of blocks, html, or markdown")

    if msg.blocks and msg.media:
        errors.append("InputRichMessage.media is only used with html or markdown (ignored for blocks)")

    if msg.media:
        for idx, item in enumerate(msg.media):
            if not _VALID_MEDIA_ID_RE.match(item.id):
                errors.append(f"media[{idx}].id must be 1-64 chars [A-Za-z0-9_-], got {item.id!r}")

    for idx, block in enumerate(msg.blocks or []):
        _check_block(block, f"blocks[{idx}]", errors, for_draft=for_draft)

    total_chars = 0
    if msg.html:
        total_chars = len(msg.html)
    elif msg.markdown:
        total_chars = len(msg.markdown)
    elif msg.blocks:
        def _count_block(b: Any) -> int:
            n = _richtext_char_len(getattr(b, "text", None)) + _richtext_char_len(getattr(b, "summary", None))
            if hasattr(b, "expression"):
                n += len(b.expression)
            if hasattr(b, "blocks"):
                n += sum(_count_block(x) for x in b.blocks)
            if hasattr(b, "items"):
                n += sum(_count_block(x) for x in b.items)
            if hasattr(b, "cells"):
                n += sum(_richtext_char_len(c.text) for row in b.cells for c in row)
            return n
        total_chars = sum(_count_block(b) for b in msg.blocks)

    if total_chars > MAX_RICH_MESSAGE_CHARS:
        errors.append(f"rich message text exceeds {MAX_RICH_MESSAGE_CHARS} characters ({total_chars})")

    return errors


def validate(msg: "types.InputRichMessage", *, for_draft: bool = False) -> "types.InputRichMessage":
    """Validate `msg` and return it; raises `RichValidationError` on issues."""
    errors = check(msg, for_draft=for_draft)
    if errors:
        raise RichValidationError(errors)
    return msg


def check_inline_keyboard(
    markup: "types.InlineKeyboardMarkup",
    *,
    is_invoice: bool = False,
    is_game: bool = False,
) -> list[str]:
    """Return validation errors for a classic `InlineKeyboardMarkup`."""
    errors: list[str] = []
    if not isinstance(markup, types.InlineKeyboardMarkup):
        return [f"expected InlineKeyboardMarkup, got {type(markup).__name__}"]

    rows = getattr(markup, "inline_keyboard", None) or []
    if not rows:
        errors.append("InlineKeyboardMarkup cannot be empty")
        return errors

    for r_idx, row in enumerate(rows):
        if not row:
            errors.append(f"inline_keyboard[{r_idx}]: button row cannot be empty")
            continue
        if len(row) > 8:
            errors.append(f"inline_keyboard[{r_idx}]: button row holds 1-8 buttons, got {len(row)}")
        for c_idx, b in enumerate(row):
            path = f"inline_keyboard[{r_idx}][{c_idx}]"
            if not isinstance(b, types.InlineKeyboardButton):
                errors.append(f"{path}: expected InlineKeyboardButton, got {type(b).__name__}")
                continue
            if not (isinstance(b.text, str) and b.text):
                errors.append(f"{path}.text: button label cannot be empty")
            if b.style == enums.ButtonStyle.LINK:
                errors.append(f"{path}: ButtonStyle.LINK is not supported on InlineKeyboardButton")
            if b.icon_custom_emoji_id is not None and not str(b.icon_custom_emoji_id).isdigit():
                errors.append(
                    f"{path}.icon_custom_emoji_id: must be numeric digits, got {b.icon_custom_emoji_id!r}"
                )

            actions = [
                name
                for name, val in (
                    ("url", b.url),
                    ("callback_data", b.callback_data),
                    ("web_app", b.web_app),
                    ("login_url", b.login_url),
                    ("user_id", b.user_id),
                    ("switch_inline_query", b.switch_inline_query),
                    ("switch_inline_query_current_chat", b.switch_inline_query_current_chat),
                    ("switch_inline_query_chosen_chat", b.switch_inline_query_chosen_chat),
                    ("copy_text", b.copy_text),
                    ("callback_game", b.callback_game),
                    ("pay", True if b.pay else None),
                    ("disabled", b.disabled),
                )
                if val is not None
            ]
            if len(actions) != 1:
                errors.append(f"{path}: exactly one button action must be set, got {actions or 'none'}")

            if b.requires_password and b.callback_data is None:
                errors.append(f"{path}: requires_password=True requires callback_data")

            if b.callback_data is not None:
                raw = b.callback_data.encode("utf-8") if isinstance(b.callback_data, str) else b.callback_data
                if not (1 <= len(raw) <= 64):
                    errors.append(f"{path}: callback_data must be 1-64 UTF-8 bytes, got {len(raw)}")

            if b.copy_text is not None:
                ctext = b.copy_text.text if hasattr(b.copy_text, "text") else str(b.copy_text)
                if len(ctext) > 256:
                    errors.append(f"{path}: copy_text exceeds 256 characters ({len(ctext)})")

            if b.url is not None and not str(b.url).startswith(_VALID_URL_SCHEMES):
                errors.append(f"{path}: url must start with http://, https://, or tg://, got {b.url!r}")

            if b.pay:
                if not is_invoice:
                    errors.append(f"{path}: pay=True can only be used in Client.send_invoice()")
                if (r_idx, c_idx) != (0, 0):
                    errors.append(f"{path}: pay=True button must be the first button in the first row")

            if b.callback_game is not None:
                if not is_game:
                    errors.append(f"{path}: callback_game can only be used in Client.send_game()")
                if (r_idx, c_idx) != (0, 0):
                    errors.append(f"{path}: callback_game button must be the first button in the first row")

    return errors


def validate_inline_keyboard(
    markup: "types.InlineKeyboardMarkup",
    *,
    is_invoice: bool = False,
    is_game: bool = False,
) -> "types.InlineKeyboardMarkup":
    """Validate `markup` and return it; raises `RichValidationError` on issues."""
    errors = check_inline_keyboard(markup, is_invoice=is_invoice, is_game=is_game)
    if errors:
        raise RichValidationError(errors)
    return markup
