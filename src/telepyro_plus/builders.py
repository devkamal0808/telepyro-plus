"""Builder helpers for RichText nodes, buttons, media, blocks, and InputRichMessage."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Iterable, Sequence, Union

from pyrogram import enums, types

# A "rich text" argument anywhere in TelePyro+ accepts: a plain str, a list
# mixing str/RichText parts (auto-concatenated), or a single RichText node.
RichTextArg = Union[str, list, "types.RichText"]

_ORDERED_LIST_TYPES = {"1", "a", "A", "i", "I"}
_ALLOWED_BUTTON_ALIGNS = {"left", "center", "right"}


# ════════════════════════════════════════════════════════════════════
#  TEXT FORMATTING  (wraps every RichText* input type)
# ════════════════════════════════════════════════════════════════════
def bold(text: RichTextArg) -> types.RichTextBold:
    return types.RichTextBold(text=text)


def italic(text: RichTextArg) -> types.RichTextItalic:
    return types.RichTextItalic(text=text)


def underline(text: RichTextArg) -> types.RichTextUnderline:
    return types.RichTextUnderline(text=text)


def strike(text: RichTextArg) -> types.RichTextStrikethrough:
    return types.RichTextStrikethrough(text=text)


def spoiler(text: RichTextArg) -> types.RichTextSpoiler:
    return types.RichTextSpoiler(text=text)


def code(text: RichTextArg) -> types.RichTextCode:
    """Inline monospace code (for a full code block use `preformatted()`)."""
    return types.RichTextCode(text=text)


def link(text: RichTextArg, url: str) -> types.RichTextUrl:
    """A clickable text hyperlink: link("Docs", "https://docs.pyrogram.org")."""
    return types.RichTextUrl(text=text, url=url)


def user_mention(text: RichTextArg, user: "types.User") -> types.RichTextTextMention:
    """Mention a user by their User object — works even without a @username."""
    return types.RichTextTextMention(text=text, user=user)


def mention(text: RichTextArg, username: str) -> types.RichTextMention:
    """Mention a user/channel by @username string."""
    return types.RichTextMention(text=text, username=username)


def custom_emoji(custom_emoji_id: str, alternative_text: str) -> types.RichTextCustomEmoji:
    """A premium custom emoji. `alternative_text` renders when custom emojis
    are unavailable (e.g. plain-text fallback)."""
    return types.RichTextCustomEmoji(
        custom_emoji_id=str(custom_emoji_id),
        alternative_text=alternative_text,
    )


def hashtag(text: RichTextArg, tag: str) -> types.RichTextHashtag:
    return types.RichTextHashtag(text=text, hashtag=tag)


def bot_command(text: RichTextArg, command: str) -> types.RichTextBotCommand:
    return types.RichTextBotCommand(text=text, bot_command=command)


def phone_number(text: RichTextArg, number: str) -> types.RichTextPhoneNumber:
    return types.RichTextPhoneNumber(text=text, phone_number=number)


def email(text: RichTextArg, address: str) -> types.RichTextEmailAddress:
    return types.RichTextEmailAddress(text=text, email_address=address)


def cashtag(text: RichTextArg, tag: str) -> types.RichTextCashtag:
    return types.RichTextCashtag(text=text, cashtag=tag)


def bank_card(text: RichTextArg, number: str) -> types.RichTextBankCardNumber:
    return types.RichTextBankCardNumber(text=text, bank_card_number=number)


def ton_address(text: RichTextArg, address: str | None = None) -> types.RichTextTonAddress:
    """An address on the TON blockchain (must be a valid 48-char TON address)."""
    addr = address if address is not None else (text if isinstance(text, str) else "")
    return types.RichTextTonAddress(text=text, address=addr)


def date_time(
    text: RichTextArg,
    date: datetime | timedelta,
    fmt: str | None = None,
) -> types.RichTextDateTime:
    """Formatted date/time entity.

    `date` may be a `datetime` or a `timedelta` (counted from now).
    `fmt` uses Telegram Bot API date-time format flags: `"r"` (relative),
    or combinations of `"w"` (weekday), `"d"`/`"D"` (short/long date),
    and `"t"`/`"T"` (short/long time), e.g. `"wDt"`.
    """
    return types.RichTextDateTime(text=text, date=date, date_time_format=fmt)


def subscript(text: RichTextArg) -> types.RichTextSubscript:
    return types.RichTextSubscript(text=text)


def superscript(text: RichTextArg) -> types.RichTextSuperscript:
    return types.RichTextSuperscript(text=text)


def anchor_target(text: RichTextArg, name: str) -> types.RichTextAnchor:
    """Marks `text` as a named jump-target (`name`) for `anchor_link()`."""
    return types.RichTextAnchor(text=text, name=name)


def anchor_link(text: RichTextArg, anchor_name: str) -> types.RichTextAnchorLink:
    """Clickable link jumping to an `anchor_target()` or `anchor_block()`."""
    return types.RichTextAnchorLink(text=text, anchor_name=anchor_name)


def footnote_ref(text: RichTextArg, name: str) -> types.RichTextReference:
    """Superscript footnote marker paired with `footnote_link()`."""
    return types.RichTextReference(text=text, name=name)


def footnote_link(text: RichTextArg, reference_name: str) -> types.RichTextReferenceLink:
    return types.RichTextReferenceLink(text=text, reference_name=reference_name)


def marked(text: RichTextArg) -> types.RichTextMarked:
    """Highlighter-style marked/highlighted text."""
    return types.RichTextMarked(text=text)


def math_inline(expression: str) -> types.RichTextMathematicalExpression:
    """Inline LaTeX-style math, e.g. math_inline(r"x^2 + y^2 = z^2")."""
    return types.RichTextMathematicalExpression(expression=expression)


def inline_button(button: "types.RichMessageButton") -> types.RichTextButton:
    """Embeds a button inline within running text instead of a button row."""
    return types.RichTextButton(button=button)


# ════════════════════════════════════════════════════════════════════
#  BUTTONS
# ════════════════════════════════════════════════════════════════════
Style = enums.ButtonStyle  # DEFAULT / PRIMARY / DANGER / SUCCESS / LINK


def _flatten_plain_str(node) -> str:
    if node is None:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, (list, tuple)):
        return "".join(_flatten_plain_str(item) for item in node)
    if isinstance(node, types.RichTextCustomEmoji):
        return node.alternative_text or ""
    if isinstance(node, types.RichTextMathematicalExpression):
        return node.expression or ""
    if isinstance(node, types.RichTextButton):
        return _flatten_plain_str(node.button.text)
    if hasattr(node, "text"):
        return _flatten_plain_str(node.text)
    return str(node)


def _sanitize_button_parts(node) -> list:
    if node is None:
        return []
    if isinstance(node, str):
        return [node] if node != "" else []
    if isinstance(node, types.RichTextCustomEmoji):
        return [node]
    if isinstance(node, types.RichTextDateTime):
        plain = _flatten_plain_str(node.text)
        if plain == node.text or (node.text is None and plain == ""):
            return [node]
        return [
            types.RichTextDateTime(
                text=plain,
                date=node.date,
                date_time_format=node.date_time_format,
            )
        ]
    if isinstance(node, types.RichTextMathematicalExpression):
        return [node.expression] if node.expression else []
    if isinstance(node, types.RichTextButton):
        return _sanitize_button_parts(node.button.text)
    if isinstance(node, (list, tuple)):
        out: list = []
        for item in node:
            out.extend(_sanitize_button_parts(item))
        return out
    if hasattr(node, "text"):
        return _sanitize_button_parts(node.text)
    return [str(node)]


def sanitize_button_text(text: RichTextArg) -> str | list | types.RichTextCustomEmoji | types.RichTextDateTime:
    """Strip unsupported button label formatting (`bold`, `italic`, `code`, etc.).

    Telegram's `RichMessageButton` allows only plain text, `RichTextCustomEmoji`,
    and `RichTextDateTime` entities. Any other `RichText` wrapper is unwrapped
    to plain text while preserving custom emojis and date-time entities.
    """
    if isinstance(text, str):
        return text

    parts = _sanitize_button_parts(text)
    merged: list = []
    for part in parts:
        if isinstance(part, str):
            if not part:
                continue
            if merged and isinstance(merged[-1], str):
                merged[-1] += part
            else:
                merged.append(part)
        else:
            merged.append(part)

    if not merged:
        return ""
    if len(merged) == 1:
        return merged[0]
    return merged


_sanitize_button_text = sanitize_button_text


def _button_plain_text(btn_obj: "types.RichMessageButton | RichTextArg") -> str:
    node = btn_obj.text if isinstance(btn_obj, types.RichMessageButton) else btn_obj
    return _flatten_plain_str(node)


def _extract_button_icon(node) -> str | None:
    if isinstance(node, types.RichTextCustomEmoji):
        return str(node.custom_emoji_id)
    if isinstance(node, (list, tuple)):
        for item in node:
            if isinstance(item, types.RichTextCustomEmoji):
                return str(item.custom_emoji_id)
    return None


def _safe_keyboard_style(
    style: enums.ButtonStyle | None,
    *,
    link_style: enums.ButtonStyle = Style.DEFAULT,
) -> enums.ButtonStyle:
    if style is None:
        return Style.DEFAULT
    if style == Style.LINK:
        if link_style == Style.LINK:
            raise ValueError("InlineKeyboardButton and KeyboardButton do not support Style.LINK")
        return link_style
    return style


def _coerce_rich_buttons(items: Iterable) -> list[types.RichMessageButton]:
    flat: list = []
    for item in items:
        if isinstance(item, (list, tuple)):
            flat.extend(item)
        else:
            flat.append(item)

    result: list[types.RichMessageButton] = []
    for idx, item in enumerate(flat):
        if isinstance(item, types.InlineKeyboardButton):
            raise TypeError(
                f"button[{idx}]: got InlineKeyboardButton inside rich buttons(); "
                "use tp.inline_markup() for classic keyboards or tp.btn()/tp.url_btn() for rich messages"
            )
        if not isinstance(item, types.RichMessageButton):
            raise TypeError(f"button[{idx}]: expected RichMessageButton, got {type(item).__name__}")
        result.append(item)
    return result


def btn(
    text: RichTextArg,
    callback_data: str | bytes,
    style: enums.ButtonStyle = Style.DEFAULT,
) -> types.RichMessageButton:
    """Standard callback button handled by `@app.on_callback_query`."""
    return types.RichMessageButton(text=sanitize_button_text(text), callback_data=callback_data, style=style)


def link_btn(text: RichTextArg, callback_data: str | bytes) -> types.RichMessageButton:
    """Borderless link-styled callback button (`Style.LINK`)."""
    return types.RichMessageButton(text=sanitize_button_text(text), callback_data=callback_data, style=Style.LINK)


def url_btn(
    text: RichTextArg,
    url: str,
    style: enums.ButtonStyle = Style.DEFAULT,
) -> types.RichMessageButton:
    """External or `tg://` URL button. Defaults to `Style.DEFAULT` because
    Telegram restricts `Style.LINK` to callback buttons only."""
    return types.RichMessageButton(text=sanitize_button_text(text), url=url, style=style)


def webapp_btn(
    text: RichTextArg,
    url: str,
    style: enums.ButtonStyle = Style.DEFAULT,
) -> types.RichMessageButton:
    """Opens a Telegram Mini App / Web App."""
    return types.RichMessageButton(text=sanitize_button_text(text), web_app=types.WebAppInfo(url=url), style=style)


def login_btn(
    text: RichTextArg,
    url: str,
    *,
    forward_text: str | None = None,
    bot_username: str | None = None,
    request_write_access: bool | None = None,
    style: enums.ButtonStyle = Style.DEFAULT,
) -> types.RichMessageButton:
    """Telegram Login Widget button."""
    return types.RichMessageButton(
        text=sanitize_button_text(text),
        style=style,
        login_url=types.LoginUrl(
            url=url,
            forward_text=forward_text,
            bot_username=bot_username,
            request_write_access=request_write_access,
        ),
    )


def switch_inline_btn(
    text: RichTextArg,
    query: str = "",
    style: enums.ButtonStyle = Style.DEFAULT,
) -> types.RichMessageButton:
    """Prompts the user to pick another chat and inserts inline mode `query`."""
    return types.RichMessageButton(text=sanitize_button_text(text), switch_inline_query=query, style=style)


def switch_inline_here_btn(
    text: RichTextArg,
    query: str = "",
    style: enums.ButtonStyle = Style.DEFAULT,
) -> types.RichMessageButton:
    """Opens inline mode in the current chat with `query` pre-filled."""
    return types.RichMessageButton(
        text=sanitize_button_text(text),
        switch_inline_query_current_chat=query,
        style=style,
    )


def switch_inline_chosen_btn(
    text: RichTextArg,
    *,
    query: str | None = None,
    allow_user_chats: bool | None = None,
    allow_bot_chats: bool | None = None,
    allow_group_chats: bool | None = None,
    allow_channel_chats: bool | None = None,
    style: enums.ButtonStyle = Style.DEFAULT,
) -> types.RichMessageButton:
    """Like `switch_inline_btn()` but restricts selectable chat types."""
    return types.RichMessageButton(
        text=sanitize_button_text(text),
        style=style,
        switch_inline_query_chosen_chat=types.SwitchInlineQueryChosenChat(
            query=query,
            allow_user_chats=allow_user_chats,
            allow_bot_chats=allow_bot_chats,
            allow_group_chats=allow_group_chats,
            allow_channel_chats=allow_channel_chats,
        ),
    )


def copy_btn(
    text: RichTextArg,
    copy_text: str,
    style: enums.ButtonStyle = Style.DEFAULT,
) -> types.RichMessageButton:
    """Tapping copies `copy_text` (up to 256 chars) to clipboard."""
    return types.RichMessageButton(
        text=sanitize_button_text(text),
        copy_text=types.CopyTextButton(text=copy_text),
        style=style,
    )


def disabled_btn(
    text: RichTextArg,
    style: enums.ButtonStyle = Style.DEFAULT,
) -> types.RichMessageButton:
    """Visually present, non-interactive button (e.g. page counter or lock)."""
    return types.RichMessageButton(text=sanitize_button_text(text), disabled=types.DisabledButton(), style=style)


def buttons(
    *btns: "types.RichMessageButton",
    align: str | None = None,
) -> types.InputRichBlockButtons:
    """One row of 1-8 buttons. `align` may be `'left'`, `'center'`, or `'right'`."""
    items = _coerce_rich_buttons(btns)
    if not 1 <= len(items) <= 8:
        raise ValueError(
            f"a button row holds 1-8 buttons, got {len(items)} "
            "(use tp.button_grid() to split across multiple rows)"
        )
    if align is not None and align not in _ALLOWED_BUTTON_ALIGNS:
        raise ValueError(f"align must be one of {sorted(_ALLOWED_BUTTON_ALIGNS)}, got {align!r}")
    return types.InputRichBlockButtons(buttons=items, align=align)


def button_grid(
    btns: Iterable["types.RichMessageButton"],
    cols: int = 2,
    *,
    align: str | None = None,
    pattern: Sequence[int] | None = None,
) -> list[types.InputRichBlockButtons]:
    """Split buttons cleanly into rows (1-8 buttons per row) for `tp.message(*rows)`."""
    if not 1 <= cols <= 8:
        raise ValueError(f"cols must be between 1 and 8, got {cols!r}")
    if align is not None and align not in _ALLOWED_BUTTON_ALIGNS:
        raise ValueError(f"align must be one of {sorted(_ALLOWED_BUTTON_ALIGNS)}, got {align!r}")

    items = _coerce_rich_buttons(btns)
    if not items:
        return []

    if pattern is not None:
        sizes = list(pattern)
        if not sizes or any(not 1 <= c <= 8 for c in sizes):
            raise ValueError("each pattern row size must be between 1 and 8")
        rows: list[types.InputRichBlockButtons] = []
        idx = 0
        step = 0
        while idx < len(items):
            width = sizes[min(step, len(sizes) - 1)]
            rows.append(types.InputRichBlockButtons(buttons=items[idx : idx + width], align=align))
            idx += width
            step += 1
        return rows

    return [
        types.InputRichBlockButtons(buttons=items[i : i + cols], align=align)
        for i in range(0, len(items), cols)
    ]


buttons_grid = button_grid


def inline_btn(
    text: RichTextArg,
    callback_data: str | bytes | None = None,
    *,
    style: enums.ButtonStyle = Style.DEFAULT,
    link_style: enums.ButtonStyle = Style.DEFAULT,
    icon_custom_emoji_id: str | int | None = None,
    url: str | None = None,
    user_id: int | str | None = None,
    pay: bool | None = None,
    callback_game: "types.CallbackGame | bool | None" = None,
    requires_password: bool | None = None,
    web_app: "types.WebAppInfo | str | None" = None,
    login_url: "types.LoginUrl | str | None" = None,
    switch_inline_query: str | None = None,
    switch_inline_query_current_chat: str | None = None,
    switch_inline_query_chosen_chat: "types.SwitchInlineQueryChosenChat | None" = None,
    copy_text: "types.CopyTextButton | str | None" = None,
    disabled: "types.DisabledButton | bool | None" = None,
) -> types.InlineKeyboardButton:
    """Build a styled native `InlineKeyboardButton` supporting every Telegram action
    including `user_id`, `pay`, `callback_game`, `requires_password`, and `icon_custom_emoji_id`.

    Automatically converts `Style.LINK` -> `link_style` (`Style.DEFAULT` by default)
    so `InlineKeyboardButton.write()` never crashes.
    """
    sanitized = sanitize_button_text(text)
    extracted_icon = _extract_button_icon(sanitized)
    icon_id = str(icon_custom_emoji_id) if icon_custom_emoji_id is not None else extracted_icon
    plain_label = _flatten_plain_str(sanitized)
    if not plain_label and isinstance(text, str):
        plain_label = text
    if not plain_label and icon_id is not None:
        plain_label = "Button"

    copy_obj = types.CopyTextButton(text=copy_text) if isinstance(copy_text, str) else copy_text
    web_app_obj = types.WebAppInfo(url=web_app) if isinstance(web_app, str) else web_app
    login_obj = types.LoginUrl(url=login_url) if isinstance(login_url, str) else login_url
    game_obj = types.CallbackGame() if callback_game is True else (None if callback_game is False else callback_game)
    disabled_obj = types.DisabledButton() if disabled is True else (None if disabled is False else disabled)
    pay_val = None if pay is False else pay

    actions = [
        name
        for name, val in (
            ("callback_data", callback_data),
            ("url", url),
            ("user_id", user_id),
            ("pay", pay_val),
            ("callback_game", game_obj),
            ("web_app", web_app_obj),
            ("login_url", login_obj),
            ("switch_inline_query", switch_inline_query),
            ("switch_inline_query_current_chat", switch_inline_query_current_chat),
            ("switch_inline_query_chosen_chat", switch_inline_query_chosen_chat),
            ("copy_text", copy_obj),
            ("disabled", disabled_obj),
        )
        if val is not None
    ]
    if len(actions) != 1:
        raise ValueError(
            "inline_btn() requires exactly one action (callback_data, url, user_id, pay, "
            f"callback_game, web_app, login_url, switch_inline_*, copy_text, or disabled), got {actions or 'none'}"
        )
    if requires_password and callback_data is None:
        raise ValueError("requires_password=True can only be used with callback_data")

    return types.InlineKeyboardButton(
        text=plain_label,
        icon_custom_emoji_id=icon_id,
        style=_safe_keyboard_style(style, link_style=link_style),
        url=url,
        callback_data=callback_data,
        requires_password=requires_password,
        web_app=web_app_obj,
        login_url=login_obj,
        user_id=user_id,
        switch_inline_query=switch_inline_query,
        switch_inline_query_current_chat=switch_inline_query_current_chat,
        switch_inline_query_chosen_chat=switch_inline_query_chosen_chat,
        copy_text=copy_obj,
        callback_game=game_obj,
        pay=pay_val,
        disabled=disabled_obj,
    )


def user_profile_btn(
    text: RichTextArg,
    user_id: int | str,
    *,
    style: enums.ButtonStyle = Style.DEFAULT,
    icon_custom_emoji_id: str | int | None = None,
) -> types.InlineKeyboardButton:
    """Native `InlineKeyboardButton` opening a user's Telegram profile (`user_id=`)."""
    return inline_btn(text, user_id=user_id, style=style, icon_custom_emoji_id=icon_custom_emoji_id)


def pay_btn(
    text: RichTextArg = "Pay",
    *,
    style: enums.ButtonStyle = Style.SUCCESS,
    icon_custom_emoji_id: str | int | None = None,
) -> types.InlineKeyboardButton:
    """Native `InlineKeyboardButton` for Telegram Stars / checkout invoices (`pay=True`)."""
    return inline_btn(text, pay=True, style=style, icon_custom_emoji_id=icon_custom_emoji_id)


def game_btn(
    text: RichTextArg = "Play",
    *,
    style: enums.ButtonStyle = Style.PRIMARY,
    icon_custom_emoji_id: str | int | None = None,
) -> types.InlineKeyboardButton:
    """Native `InlineKeyboardButton` launching a Telegram HTML5 game (`callback_game`)."""
    return inline_btn(text, callback_game=True, style=style, icon_custom_emoji_id=icon_custom_emoji_id)


def to_inline_keyboard_button(
    btn_obj: "types.RichMessageButton | types.InlineKeyboardButton",
    *,
    link_style: enums.ButtonStyle = Style.DEFAULT,
) -> types.InlineKeyboardButton:
    """Convert a `RichMessageButton` or sanitize an `InlineKeyboardButton`.

    Maps `Style.LINK` -> `link_style` (`Style.DEFAULT` by default) and moves a
    leading/embedded `RichTextCustomEmoji` into `icon_custom_emoji_id`.
    """
    if isinstance(btn_obj, types.InlineKeyboardButton):
        safe_style = _safe_keyboard_style(btn_obj.style, link_style=link_style)
        if safe_style == btn_obj.style:
            return btn_obj
        return types.InlineKeyboardButton(
            text=btn_obj.text,
            icon_custom_emoji_id=btn_obj.icon_custom_emoji_id,
            style=safe_style,
            url=btn_obj.url,
            callback_data=btn_obj.callback_data,
            requires_password=btn_obj.requires_password,
            web_app=btn_obj.web_app,
            login_url=btn_obj.login_url,
            user_id=btn_obj.user_id,
            switch_inline_query=btn_obj.switch_inline_query,
            switch_inline_query_current_chat=btn_obj.switch_inline_query_current_chat,
            switch_inline_query_chosen_chat=btn_obj.switch_inline_query_chosen_chat,
            copy_text=btn_obj.copy_text,
            callback_game=btn_obj.callback_game,
            pay=btn_obj.pay,
            disabled=btn_obj.disabled,
        )

    if not isinstance(btn_obj, types.RichMessageButton):
        raise TypeError(f"Expected RichMessageButton or InlineKeyboardButton, got {type(btn_obj).__name__}")

    return types.InlineKeyboardButton(
        text=_button_plain_text(btn_obj) or "Button",
        icon_custom_emoji_id=_extract_button_icon(btn_obj.text),
        style=_safe_keyboard_style(btn_obj.style, link_style=link_style),
        url=btn_obj.url,
        callback_data=btn_obj.callback_data,
        web_app=btn_obj.web_app,
        login_url=btn_obj.login_url,
        switch_inline_query=btn_obj.switch_inline_query,
        switch_inline_query_current_chat=btn_obj.switch_inline_query_current_chat,
        switch_inline_query_chosen_chat=btn_obj.switch_inline_query_chosen_chat,
        copy_text=btn_obj.copy_text,
        disabled=btn_obj.disabled,
    )


def _extract_button_rows_from_blocks(blocks: Iterable) -> list[types.InputRichBlockButtons]:
    rows: list[types.InputRichBlockButtons] = []
    for block in blocks:
        if isinstance(block, types.InputRichBlockButtons):
            rows.append(block)
        elif isinstance(block, types.InputRichBlockDetails):
            rows.extend(_extract_button_rows_from_blocks(block.blocks))
        elif isinstance(block, types.InputRichBlockList):
            for item in block.items:
                rows.extend(_extract_button_rows_from_blocks(item.blocks))
    return rows


def to_inline_keyboard(
    source,
    *,
    link_style: enums.ButtonStyle = Style.DEFAULT,
    cols: int | None = None,
) -> types.InlineKeyboardMarkup | None:
    """Convert `InputRichMessage`, `tp.buttons(...)`, `InlineKeyboardMarkup`, or
    button rows into a safe classic `InlineKeyboardMarkup` (`Style.LINK -> link_style`).

    Returns `None` if `source` contains no buttons.
    """
    if source is None:
        return None
    if cols is not None and not 1 <= cols <= 8:
        raise ValueError(f"cols must be between 1 and 8, got {cols!r}")

    if isinstance(source, types.InputRichMessage):
        extracted = _extract_button_rows_from_blocks(source.blocks or [])
        if not extracted:
            return None
        source = extracted

    if isinstance(source, types.InlineKeyboardMarkup):
        rows = [
            [to_inline_keyboard_button(b, link_style=link_style) for b in row]
            for row in source.inline_keyboard
            if row
        ]
        if cols is not None:
            flat = [b for row in rows for b in row]
            rows = [flat[i : i + cols] for i in range(0, len(flat), cols)]
        return types.InlineKeyboardMarkup(rows) if rows else None

    if isinstance(source, types.InputRichBlockButtons):
        converted = [to_inline_keyboard_button(b, link_style=link_style) for b in source.buttons]
        if not converted:
            return None
        step = cols or 8
        rows = [converted[i : i + step] for i in range(0, len(converted), step)]
        return types.InlineKeyboardMarkup(rows)

    if isinstance(source, (types.RichMessageButton, types.InlineKeyboardButton)):
        return types.InlineKeyboardMarkup([[to_inline_keyboard_button(source, link_style=link_style)]])

    if isinstance(source, (str, bytes)) or not isinstance(source, Iterable):
        raise TypeError(f"Cannot convert {type(source).__name__} into InlineKeyboardMarkup")

    rows: list[list[types.InlineKeyboardButton]] = []
    flat_buffer: list[types.InlineKeyboardButton] = []

    def _flush_flat() -> None:
        if not flat_buffer:
            return
        step = cols or 8
        for i in range(0, len(flat_buffer), step):
            rows.append(flat_buffer[i : i + step])
        flat_buffer.clear()

    for item in source:
        if isinstance(item, types.InputRichBlockButtons):
            _flush_flat()
            converted_row = [to_inline_keyboard_button(b, link_style=link_style) for b in item.buttons]
            if converted_row:
                rows.append(converted_row)
        elif isinstance(item, (types.RichMessageButton, types.InlineKeyboardButton)):
            flat_buffer.append(to_inline_keyboard_button(item, link_style=link_style))
        elif isinstance(item, (list, tuple)):
            _flush_flat()
            row_btns = [to_inline_keyboard_button(b, link_style=link_style) for b in item]
            if row_btns:
                rows.append(row_btns)
        else:
            raise TypeError(
                f"Expected button or row in to_inline_keyboard(), got {type(item).__name__}"
            )
    _flush_flat()

    if cols is not None and rows:
        all_btns = [b for r in rows for b in r]
        rows = [all_btns[i : i + cols] for i in range(0, len(all_btns), cols)]

    return types.InlineKeyboardMarkup(rows) if rows else None


def inline_markup(
    *rows,
    cols: int | None = None,
    link_style: enums.ButtonStyle = Style.DEFAULT,
) -> types.InlineKeyboardMarkup:
    """Build a styled `InlineKeyboardMarkup` from mixed `tp.buttons(...)` rows,
    `tp.inline_btn(...)` lists, `InputRichMessage`, or flat buttons.
    """
    target = rows[0] if len(rows) == 1 and isinstance(rows[0], (types.InputRichMessage, types.InlineKeyboardMarkup)) else list(rows)
    markup = to_inline_keyboard(target, cols=cols, link_style=link_style)
    if markup is None:
        raise ValueError("inline_markup requires at least one button")
    return markup


def reply_btn(
    text: RichTextArg,
    *,
    style: enums.ButtonStyle = Style.DEFAULT,
    link_style: enums.ButtonStyle = Style.DEFAULT,
    icon_custom_emoji_id: str | int | None = None,
    request_contact: bool | None = None,
    request_location: bool | None = None,
    request_poll: "types.KeyboardButtonPollType | None" = None,
    request_users: "types.KeyboardButtonRequestUsers | None" = None,
    request_chat: "types.KeyboardButtonRequestChat | None" = None,
    request_managed_bot: "types.KeyboardButtonRequestManagedBot | None" = None,
    web_app: "types.WebAppInfo | str | None" = None,
) -> types.KeyboardButton:
    """Build a styled Reply Keyboard `KeyboardButton` with optional request actions."""
    sanitized = sanitize_button_text(text)
    extracted_icon = _extract_button_icon(sanitized)
    icon_id = str(icon_custom_emoji_id) if icon_custom_emoji_id is not None else extracted_icon
    plain_label = _flatten_plain_str(sanitized)
    if not plain_label and isinstance(text, str):
        plain_label = text
    web_app_obj = types.WebAppInfo(url=web_app) if isinstance(web_app, str) else web_app
    return types.KeyboardButton(
        text=plain_label,
        icon_custom_emoji_id=icon_id,
        style=_safe_keyboard_style(style, link_style=link_style),
        request_contact=request_contact,
        request_location=request_location,
        request_poll=request_poll,
        request_users=request_users,
        request_chat=request_chat,
        request_managed_bot=request_managed_bot,
        web_app=web_app_obj,
    )


def _sanitize_reply_btn(
    item: "types.KeyboardButton | str",
    *,
    link_style: enums.ButtonStyle = Style.DEFAULT,
) -> types.KeyboardButton | str:
    if isinstance(item, str):
        return item
    if not isinstance(item, types.KeyboardButton):
        raise TypeError(f"Expected KeyboardButton or str, got {type(item).__name__}")
    safe_style = _safe_keyboard_style(item.style, link_style=link_style)
    if safe_style == item.style:
        return item
    return types.KeyboardButton(
        text=item.text,
        icon_custom_emoji_id=item.icon_custom_emoji_id,
        style=safe_style,
        request_contact=item.request_contact,
        request_location=item.request_location,
        request_poll=item.request_poll,
        request_users=item.request_users,
        request_chat=item.request_chat,
        request_managed_bot=item.request_managed_bot,
        web_app=item.web_app,
    )


def reply_keyboard(
    *rows,
    resize_keyboard: bool = True,
    is_persistent: bool | None = None,
    one_time_keyboard: bool | None = None,
    selective: bool | None = None,
    placeholder: str | None = None,
    force_reply: bool | None = None,
    cols: int | None = None,
    link_style: enums.ButtonStyle = Style.DEFAULT,
) -> types.ReplyKeyboardMarkup:
    """Build a styled `ReplyKeyboardMarkup` from rows or flat `reply_btn(...)` items."""
    if cols is not None and not 1 <= cols <= 8:
        raise ValueError(f"cols must be between 1 and 8, got {cols!r}")

    kb_rows: list[list[types.KeyboardButton | str]] = []
    flat_buf: list[types.KeyboardButton | str] = []

    def _flush() -> None:
        if not flat_buf:
            return
        step = cols or len(flat_buf)
        for i in range(0, len(flat_buf), step):
            kb_rows.append(flat_buf[i : i + step])
        flat_buf.clear()

    for item in rows:
        if isinstance(item, (list, tuple)):
            _flush()
            row = [_sanitize_reply_btn(cell, link_style=link_style) for cell in item]
            if row:
                kb_rows.append(row)
        else:
            flat_buf.append(_sanitize_reply_btn(item, link_style=link_style))
    _flush()

    if not kb_rows:
        raise ValueError("reply_keyboard requires at least one button")

    return types.ReplyKeyboardMarkup(
        keyboard=kb_rows,
        resize_keyboard=resize_keyboard,
        is_persistent=is_persistent,
        one_time_keyboard=one_time_keyboard,
        selective=selective,
        placeholder=placeholder,
        force_reply=force_reply,
    )


# ════════════════════════════════════════════════════════════════════
#  MEDIA
# ════════════════════════════════════════════════════════════════════
def photo_media(media, *, caption: str = "", has_spoiler: bool | None = None, **kw) -> types.InputMediaPhoto:
    return types.InputMediaPhoto(media=media, caption=caption, has_spoiler=has_spoiler, **kw)


def video_media(
    media,
    *,
    caption: str = "",
    thumb=None,
    width: int = 0,
    height: int = 0,
    duration: int = 0,
    supports_streaming: bool = True,
    has_spoiler: bool | None = None,
    **kw,
) -> types.InputMediaVideo:
    return types.InputMediaVideo(
        media=media,
        caption=caption,
        thumb=thumb,
        width=width,
        height=height,
        duration=duration,
        supports_streaming=supports_streaming,
        has_spoiler=has_spoiler,
        **kw,
    )


def animation_media(
    media,
    *,
    caption: str = "",
    thumb=None,
    width: int = 0,
    height: int = 0,
    duration: int = 0,
    has_spoiler: bool | None = None,
    **kw,
) -> types.InputMediaAnimation:
    return types.InputMediaAnimation(
        media=media,
        caption=caption,
        thumb=thumb,
        width=width,
        height=height,
        duration=duration,
        has_spoiler=has_spoiler,
        **kw,
    )


def audio_media(
    media,
    *,
    caption: str = "",
    thumb=None,
    duration: int = 0,
    performer: str = "",
    title: str = "",
    **kw,
) -> types.InputMediaAudio:
    return types.InputMediaAudio(
        media=media,
        caption=caption,
        thumb=thumb,
        duration=duration,
        performer=performer,
        title=title,
        **kw,
    )


def document_media(media, *, caption: str = "", thumb=None, **kw) -> types.InputMediaDocument:
    return types.InputMediaDocument(media=media, caption=caption, thumb=thumb, **kw)


def voice_media(media, *, caption: str = "", duration: int = 0, **kw) -> types.InputMediaVoiceNote:
    return types.InputMediaVoiceNote(media=media, caption=caption, duration=duration, **kw)


def caption(text: RichTextArg, credit: RichTextArg | None = None) -> types.RichBlockCaption:
    """Rich caption for media/map blocks with optional `credit` attribution."""
    return types.RichBlockCaption(text=text, credit=credit)


def named_media(id: str, media) -> types.InputRichMessageMedia:
    """Named media attachment for `html_message(..., media=[...])` or
    `markdown_message(..., media=[...])`. Reference it inline using
    `tg://photo?id={id}`, `tg://video?id={id}`, `tg://document?id={id}`,
    or `tg://audio?id={id}`. `id` must be 1-64 chars `[A-Za-z0-9_-]`.
    """
    return types.InputRichMessageMedia(id=id, media=media)


# ════════════════════════════════════════════════════════════════════
#  BLOCKS
# ════════════════════════════════════════════════════════════════════
def para(*parts: RichTextArg) -> types.InputRichBlockParagraph:
    """Paragraph block. Accepts one string/RichText or multiple parts."""
    content = parts[0] if len(parts) == 1 else list(parts)
    return types.InputRichBlockParagraph(text=content)


def heading(text: RichTextArg, size: int = 2) -> types.InputRichBlockSectionHeading:
    """Section heading. `size` is 1 (largest) through 6 (smallest)."""
    if not 1 <= size <= 6:
        raise ValueError(f"heading size must be between 1 and 6, got {size!r}")
    return types.InputRichBlockSectionHeading(text=text, size=size)


def divider() -> types.InputRichBlockDivider:
    return types.InputRichBlockDivider()


def footer(text: RichTextArg) -> types.InputRichBlockFooter:
    """Small muted footer line."""
    return types.InputRichBlockFooter(text=text)


def anchor_block(name: str) -> types.InputRichBlockAnchor:
    """Invisible jump-target block paired with `anchor_link()`."""
    return types.InputRichBlockAnchor(name=name)


def photo_block(media: "types.InputMediaPhoto", cap: "types.RichBlockCaption | None" = None) -> types.InputRichBlockPhoto:
    return types.InputRichBlockPhoto(photo=media, caption=cap)


def video_block(media: "types.InputMediaVideo", cap: "types.RichBlockCaption | None" = None) -> types.InputRichBlockVideo:
    return types.InputRichBlockVideo(video=media, caption=cap)


def animation_block(media: "types.InputMediaAnimation", cap: "types.RichBlockCaption | None" = None) -> types.InputRichBlockAnimation:
    return types.InputRichBlockAnimation(animation=media, caption=cap)


def audio_block(media: "types.InputMediaAudio", cap: "types.RichBlockCaption | None" = None) -> types.InputRichBlockAudio:
    return types.InputRichBlockAudio(audio=media, caption=cap)


def document_block(media: "types.InputMediaDocument", cap: "types.RichBlockCaption | None" = None) -> types.InputRichBlockDocument:
    return types.InputRichBlockDocument(document=media, caption=cap)


def voice_block(media: "types.InputMediaVoiceNote", cap: "types.RichBlockCaption | None" = None) -> types.InputRichBlockVoiceNote:
    return types.InputRichBlockVoiceNote(voice_note=media, caption=cap)


def collage(*blocks, cap: "types.RichBlockCaption | None" = None) -> types.InputRichBlockCollage:
    """Grid of media blocks sharing one optional caption."""
    return types.InputRichBlockCollage(blocks=list(blocks), caption=cap)


def slideshow(*blocks, cap: "types.RichBlockCaption | None" = None) -> types.InputRichBlockSlideshow:
    """Swipeable media blocks sharing one optional caption."""
    return types.InputRichBlockSlideshow(blocks=list(blocks), caption=cap)


def list_item(
    *blocks,
    has_checkbox: bool | None = None,
    is_checked: bool | None = None,
    value: int | None = None,
    type: str | None = None,
) -> types.InputRichBlockListItem:
    """One item of `bullet_list()` or `ordered_list()`.

    For checklists pass `has_checkbox=True, is_checked=...`.
    For ordered lists set `type` to one of `'1'`, `'a'`, `'A'`, `'i'`, `'I'`
    (or use `ordered_list(...)` which fills `value` and `type` automatically).
    """
    return types.InputRichBlockListItem(
        blocks=list(blocks),
        has_checkbox=has_checkbox,
        is_checked=is_checked,
        value=value,
        type=type,
    )


def bullet_list(*items: "types.InputRichBlockListItem") -> types.InputRichBlockList:
    """Bulleted list (or checklist) of `list_item(...)` items."""
    return types.InputRichBlockList(items=list(items))


def ordered_list(
    *items: "types.InputRichBlockListItem | types.InputRichBlock | str",
    style: str = "1",
    start: int = 1,
) -> types.InputRichBlockList:
    """Ordered (numbered/lettered) list.

    `style` must be `'1'` (decimal), `'a'` (lowercase), `'A'` (uppercase),
    `'i'` (lowercase Roman), or `'I'` (uppercase Roman). Each item may be a
    `list_item(...)`, another block like `para(...)`, or a plain string.
    """
    if style not in _ORDERED_LIST_TYPES:
        raise ValueError(f"ordered_list style must be one of {sorted(_ORDERED_LIST_TYPES)}, got {style!r}")

    normalized: list[types.InputRichBlockListItem] = []
    for idx, item in enumerate(items, start=start):
        if isinstance(item, types.InputRichBlockListItem):
            normalized.append(
                types.InputRichBlockListItem(
                    blocks=item.blocks,
                    has_checkbox=item.has_checkbox,
                    is_checked=item.is_checked,
                    value=idx if item.value is None else item.value,
                    type=style if item.type is None else item.type,
                )
            )
        elif isinstance(item, str):
            normalized.append(list_item(para(item), value=idx, type=style))
        else:
            normalized.append(list_item(item, value=idx, type=style))
    return types.InputRichBlockList(items=normalized)


def table_cell(
    text: RichTextArg | None = None,
    *,
    is_header: bool | None = None,
    colspan: int | None = None,
    rowspan: int | None = None,
    align: str | None = None,
    valign: str | None = None,
) -> types.RichBlockTableCell:
    return types.RichBlockTableCell(
        text=text,
        is_header=is_header,
        colspan=colspan,
        rowspan=rowspan,
        align=align,
        valign=valign,
    )


def table(
    rows: list[list["types.RichBlockTableCell"]],
    *,
    bordered: bool | None = None,
    striped: bool | None = None,
    compact: bool | None = None,
    cap: RichTextArg | None = None,
) -> types.InputRichBlockTable:
    """Table block built from rows of `table_cell(...)`."""
    return types.InputRichBlockTable(
        cells=rows,
        is_bordered=bordered,
        is_striped=striped,
        is_compact=compact,
        caption=cap,
    )


def details(summary: RichTextArg, *blocks, is_open: bool | None = None) -> types.InputRichBlockDetails:
    """Collapsible `<details>`-style section revealing nested `blocks`."""
    return types.InputRichBlockDetails(summary=summary, blocks=list(blocks), is_open=is_open)


def blockquote(*blocks, credit: RichTextArg | None = None) -> types.InputRichBlockBlockQuotation:
    """Block-level quotation wrapping nested blocks."""
    return types.InputRichBlockBlockQuotation(blocks=list(blocks), credit=credit)


def expandable_quote(text: RichTextArg, credit: RichTextArg | None = None) -> types.InputRichBlockExpandableBlockQuotation:
    """Collapsed quote block with a 'Show more' toggle."""
    return types.InputRichBlockExpandableBlockQuotation(text=text, credit=credit)


def pull_quote(text: RichTextArg, credit: RichTextArg | None = None) -> types.InputRichBlockPullQuotation:
    """Visually emphasized standalone pull-quote."""
    return types.InputRichBlockPullQuotation(text=text, credit=credit)


def preformatted(text: RichTextArg, language: str | None = None) -> types.InputRichBlockPreformatted:
    """Code block with optional syntax-highlighting `language`."""
    return types.InputRichBlockPreformatted(text=text, language=language)


def map_block(
    latitude: float,
    longitude: float,
    *,
    zoom: int | None = None,
    width: int | None = None,
    height: int | None = None,
    cap: "types.RichBlockCaption | None" = None,
) -> types.InputRichBlockMap:
    return types.InputRichBlockMap(
        location=types.Location(latitude=latitude, longitude=longitude),
        zoom=zoom,
        width=width,
        height=height,
        caption=cap,
    )


def math_block(expression: str) -> types.InputRichBlockMathematicalExpression:
    """Standalone centered LaTeX-style math block."""
    return types.InputRichBlockMathematicalExpression(expression=expression)


def thinking(text: RichTextArg) -> types.InputRichBlockThinking:
    """Collapsed 'thought process' block (ideal for AI reasoning / drafts)."""
    return types.InputRichBlockThinking(text=text)


# ════════════════════════════════════════════════════════════════════
#  MESSAGE & INLINE CONTENT BUILDERS
# ════════════════════════════════════════════════════════════════════
def _normalize_message_blocks(blocks: Iterable) -> list[types.InputRichBlock]:
    out: list[types.InputRichBlock] = []
    for idx, item in enumerate(blocks):
        if isinstance(item, types.InputRichBlockListItem):
            raise TypeError(
                f"blocks[{idx}]: wrap list_item() with bullet_list() or ordered_list() before passing to message()"
            )
        if isinstance(item, types.InputRichBlock):
            out.append(item)
            continue
        if isinstance(item, types.InputRichMessage):
            if item.blocks:
                out.extend(_normalize_message_blocks(item.blocks))
                continue
            raise TypeError(
                f"blocks[{idx}]: cannot nest html_message()/markdown_message() or empty InputRichMessage inside message(*blocks)"
            )
        if isinstance(item, (str, types.RichText)):
            out.append(para(item))
            continue
        if isinstance(item, types.RichMessageButton):
            raise TypeError(
                f"blocks[{idx}]: wrap button objects with tp.buttons(...) before passing to message()"
            )
        if isinstance(item, (types.InlineKeyboardButton, types.InlineKeyboardMarkup, types.ReplyKeyboardMarkup)):
            raise TypeError(
                f"blocks[{idx}]: {type(item).__name__} cannot be placed inside message(*blocks); "
                "use tp.buttons(...) for rich blocks or pass reply_markup= to tp.send()/tp.send_photo()"
            )
        if isinstance(item, (list, tuple)):
            if not item:
                continue
            if all(isinstance(part, (str, types.RichText)) for part in item):
                out.append(para(*item))
            else:
                out.extend(_normalize_message_blocks(item))
            continue
        raise TypeError(
            f"blocks[{idx}]: expected InputRichBlock, got {type(item).__name__}"
        )
    return out


def message(
    *blocks,
    media: list | None = None,
    rtl: bool | None = None,
    skip_entity_detection: bool | None = None,
) -> types.InputRichMessage:
    """Main rich message constructor: `message(para(...), divider(), buttons(...))`.

    Safely guards against non-block arguments: nested block-based
    `InputRichMessage`s are unwrapped, bare `str`/`RichText` are wrapped in
    `para()`, and lists of blocks (such as `tp.button_grid(...)`) are flattened.
    """
    return types.InputRichMessage(
        blocks=_normalize_message_blocks(blocks),
        media=media,
        is_rtl=rtl,
        skip_entity_detection=skip_entity_detection,
    )


blocks_message = message


def html_message(
    html: str,
    *,
    media: list["types.InputRichMessageMedia"] | None = None,
    rtl: bool | None = None,
    skip_entity_detection: bool | None = None,
) -> types.InputRichMessage:
    """Build a rich message from HTML with optional `named_media(...)` attachments."""
    return types.InputRichMessage(
        html=html,
        media=media,
        is_rtl=rtl,
        skip_entity_detection=skip_entity_detection,
    )


def markdown_message(
    md: str,
    *,
    media: list["types.InputRichMessageMedia"] | None = None,
    rtl: bool | None = None,
    skip_entity_detection: bool | None = None,
) -> types.InputRichMessage:
    """Build a rich message from Markdown with optional `named_media(...)` attachments."""
    return types.InputRichMessage(
        markdown=md,
        media=media,
        is_rtl=rtl,
        skip_entity_detection=skip_entity_detection,
    )


def text(content: RichTextArg) -> types.InputRichMessage:
    """Single-paragraph rich message shortcut."""
    return types.InputRichMessage(blocks=[types.InputRichBlockParagraph(text=content)])


text_message = text


def inline_rich_content(msg: "types.InputRichMessage") -> types.InputRichMessageContent:
    """Wrap an `InputRichMessage` as inline query message content."""
    return types.InputRichMessageContent(rich_message=msg)


def inline_rich_article(
    title: str,
    msg: "types.InputRichMessage",
    *,
    id: str | None = None,
    description: str | None = None,
    url: str | None = None,
    reply_markup: "types.InlineKeyboardMarkup | None" = None,
    thumb_url: str | None = None,
    thumb_width: int = 0,
    thumb_height: int = 0,
) -> types.InlineQueryResultArticle:
    """Create an `InlineQueryResultArticle` that sends a Rich Message."""
    return types.InlineQueryResultArticle(
        title=title,
        input_message_content=types.InputRichMessageContent(rich_message=msg),
        id=id,
        description=description,
        url=url,
        reply_markup=reply_markup,
        thumb_url=thumb_url,
        thumb_width=thumb_width,
        thumb_height=thumb_height,
    )
