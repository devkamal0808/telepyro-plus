"""Migration, HTML-to-blocks, Bot API JSON bridge, and semantic button styling helpers."""
from __future__ import annotations

from datetime import datetime
from html.parser import HTMLParser
import re
from typing import Any, Callable, Iterable, Mapping, Sequence

from pyrogram import enums, types

from .builders import (
    _ALLOWED_BUTTON_ALIGNS,
    _DEFAULT_DANGER_WORDS,
    _DEFAULT_PRIMARY_WORDS,
    _DEFAULT_SUCCESS_WORDS,
    RichTextArg,
    Style,
    _flatten_plain_str,
    _safe_keyboard_style,
    attach_markup,
    blockquote,
    bold,
    btn,
    button_grid,
    buttons,
    code,
    copy_btn,
    custom_emoji,
    date_time,
    details,
    disabled_btn,
    divider,
    expandable_quote,
    footer,
    get_attached_markup,
    heading,
    inline_btn,
    italic,
    link,
    link_btn,
    marked,
    message,
    para,
    preformatted,
    sanitize_button_text,
    spoiler,
    strike,
    style_keyboard,
    subscript,
    superscript,
    switch_inline_btn,
    switch_inline_here_btn,
    to_inline_keyboard_button,
    to_rich_button,
    underline,
    url_btn,
    webapp_btn,
)


def _normalize_richtext_arg(parts: list[Any]) -> RichTextArg:
    cleaned: list[Any] = []
    for part in parts:
        if part is None or part == "":
            continue
        if isinstance(part, str):
            if cleaned and isinstance(cleaned[-1], str):
                cleaned[-1] += part
            else:
                cleaned.append(part)
        else:
            cleaned.append(part)
    if not cleaned:
        return ""
    if len(cleaned) == 1:
        return cleaned[0]
    return cleaned


def infer_button_style(
    text: RichTextArg,
    callback_data: str | bytes | None = None,
    *,
    primary_keywords: Sequence[str] | None = None,
    success_keywords: Sequence[str] | None = None,
    danger_keywords: Sequence[str] | None = None,
) -> enums.ButtonStyle:
    """Infer a semantic `ButtonStyle` (`DANGER` / `SUCCESS` / `PRIMARY` / `DEFAULT`) from label/data."""
    dan_kw = tuple(w.lower() for w in (danger_keywords if danger_keywords is not None else _DEFAULT_DANGER_WORDS))
    suc_kw = tuple(w.lower() for w in (success_keywords if success_keywords is not None else _DEFAULT_SUCCESS_WORDS))
    pri_kw = tuple(w.lower() for w in (primary_keywords if primary_keywords is not None else _DEFAULT_PRIMARY_WORDS))

    plain = _flatten_plain_str(text)
    cb = callback_data.decode("utf-8", "ignore") if isinstance(callback_data, bytes) else (callback_data or "")
    haystack = f"{plain} {cb}".lower()
    if any(w in haystack for w in dan_kw):
        return Style.DANGER
    if any(w in haystack for w in suc_kw):
        return Style.SUCCESS
    if any(w in haystack for w in pri_kw):
        return Style.PRIMARY
    return Style.DEFAULT


def _style_rich_button_row(
    row: types.InputRichBlockButtons,
    *,
    mapper: Callable[[types.RichMessageButton], Any] | None,
    semantic: bool,
    primary_keywords: Sequence[str] | None,
    success_keywords: Sequence[str] | None,
    danger_keywords: Sequence[str] | None,
    single_primary: bool,
    overwrite: bool,
    primary_used: list[bool],
) -> types.InputRichBlockButtons:
    styled_btns: list[types.RichMessageButton] = []
    for b in row.buttons:
        chosen = b.style if b.style is not None else Style.DEFAULT
        if mapper is not None:
            mapped = mapper(b)
            if mapped is not None:
                chosen = mapped
        elif semantic and (chosen == Style.DEFAULT or overwrite):
            inferred = infer_button_style(
                b.text,
                b.callback_data,
                primary_keywords=primary_keywords,
                success_keywords=success_keywords,
                danger_keywords=danger_keywords,
            )
            if inferred != Style.DEFAULT or overwrite:
                chosen = Style.LINK if (b.style == Style.LINK and b.callback_data is not None and not overwrite) else inferred

        if chosen == Style.LINK and b.callback_data is None:
            chosen = Style.DEFAULT

        if single_primary and chosen == Style.PRIMARY:
            if primary_used[0]:
                chosen = Style.DEFAULT
            else:
                primary_used[0] = True

        styled_btns.append(
            types.RichMessageButton(
                text=b.text,
                style=chosen,
                url=b.url,
                callback_data=b.callback_data,
                web_app=b.web_app,
                login_url=b.login_url,
                switch_inline_query=b.switch_inline_query,
                switch_inline_query_current_chat=b.switch_inline_query_current_chat,
                switch_inline_query_chosen_chat=b.switch_inline_query_chosen_chat,
                copy_text=b.copy_text,
                disabled=b.disabled,
            )
        )
    return types.InputRichBlockButtons(buttons=styled_btns, align=row.align)


def _style_block_recursive(block: types.InputRichBlock, **opts) -> types.InputRichBlock:
    if isinstance(block, types.InputRichBlockButtons):
        return _style_rich_button_row(block, **opts)
    if isinstance(block, types.InputRichBlockDetails):
        return types.InputRichBlockDetails(
            summary=block.summary,
            blocks=[_style_block_recursive(b, **opts) for b in block.blocks],
            is_open=block.is_open,
        )
    return block


def auto_style(
    target,
    *,
    mapper: Callable[[Any], Any] | None = None,
    semantic: bool = True,
    primary_keywords: Sequence[str] | None = None,
    success_keywords: Sequence[str] | None = None,
    danger_keywords: Sequence[str] | None = None,
    single_primary: bool = False,
    overwrite: bool = False,
    link_style: enums.ButtonStyle = Style.DEFAULT,
):
    """Apply consistent semantic styling across `InputRichMessage`, `tp.buttons(...)`,
    `RichMessageButton`, `InlineKeyboardMarkup`, `InlineKeyboardButton`, or button lists.
    """
    if target is None:
        return None

    if isinstance(target, types.RichMessageButton):
        res = _style_rich_button_row(
            buttons(target),
            mapper=mapper,
            semantic=semantic,
            primary_keywords=primary_keywords,
            success_keywords=success_keywords,
            danger_keywords=danger_keywords,
            single_primary=single_primary,
            overwrite=overwrite,
            primary_used=[False],
        )
        return res.buttons[0]

    if isinstance(target, types.InputRichBlockButtons):
        return _style_rich_button_row(
            target,
            mapper=mapper,
            semantic=semantic,
            primary_keywords=primary_keywords,
            success_keywords=success_keywords,
            danger_keywords=danger_keywords,
            single_primary=single_primary,
            overwrite=overwrite,
            primary_used=[False],
        )

    if isinstance(target, types.InputRichMessage):
        primary_used = [False]
        new_blocks = None
        if target.blocks:
            new_blocks = [
                _style_block_recursive(
                    blk,
                    mapper=mapper,
                    semantic=semantic,
                    primary_keywords=primary_keywords,
                    success_keywords=success_keywords,
                    danger_keywords=danger_keywords,
                    single_primary=single_primary,
                    overwrite=overwrite,
                    primary_used=primary_used,
                )
                for blk in target.blocks
            ]
        out = types.InputRichMessage(
            blocks=new_blocks,
            html=target.html,
            markdown=target.markdown,
            media=target.media,
            is_rtl=target.is_rtl,
            skip_entity_detection=target.skip_entity_detection,
        )
        attached = get_attached_markup(target)
        if attached is not None and isinstance(attached, types.InlineKeyboardMarkup):
            styled_kb = style_keyboard(
                attached,
                mapper=mapper,
                semantic=semantic,
                primary_keywords=primary_keywords,
                success_keywords=success_keywords,
                danger_keywords=danger_keywords,
                single_primary=single_primary and not primary_used[0],
                overwrite=overwrite,
                link_style=link_style,
            )
            if styled_kb is not None:
                attach_markup(out, styled_kb)
        elif attached is not None:
            attach_markup(out, attached)
        return out

    if isinstance(target, types.InlineKeyboardButton):
        kb = style_keyboard(
            types.InlineKeyboardMarkup([[target]]),
            mapper=mapper,
            semantic=semantic,
            primary_keywords=primary_keywords,
            success_keywords=success_keywords,
            danger_keywords=danger_keywords,
            single_primary=single_primary,
            overwrite=overwrite,
            link_style=link_style,
        )
        assert kb is not None
        return kb.inline_keyboard[0][0]

    if isinstance(target, types.InlineKeyboardMarkup):
        return style_keyboard(
            target,
            mapper=mapper,
            semantic=semantic,
            primary_keywords=primary_keywords,
            success_keywords=success_keywords,
            danger_keywords=danger_keywords,
            single_primary=single_primary,
            overwrite=overwrite,
            link_style=link_style,
        )

    if isinstance(target, Iterable) and not isinstance(target, (str, bytes)):
        items = list(target)
        if all(isinstance(x, types.InputRichBlockButtons) for x in items):
            primary_used = [False]
            return [
                _style_rich_button_row(
                    row,
                    mapper=mapper,
                    semantic=semantic,
                    primary_keywords=primary_keywords,
                    success_keywords=success_keywords,
                    danger_keywords=danger_keywords,
                    single_primary=single_primary,
                    overwrite=overwrite,
                    primary_used=primary_used,
                )
                for row in items
            ]
        return style_keyboard(
            items,
            mapper=mapper,
            semantic=semantic,
            primary_keywords=primary_keywords,
            success_keywords=success_keywords,
            danger_keywords=danger_keywords,
            single_primary=single_primary,
            overwrite=overwrite,
            link_style=link_style,
        )

    raise TypeError(f"auto_style() does not support {type(target).__name__}")


def split_inline_keyboard(
    source,
    *,
    user_id_as_url: bool = False,
    align: str | None = None,
) -> tuple[list[types.InputRichBlockButtons], Any]:
    """Partition buttons into `(rich_rows, residual_reply_markup)`.

    - Rows where every button is supported in `RichMessageButton` become
      `tp.buttons(...)` rows cleanly.
    - Rows containing native-only features (`user_id` when `user_id_as_url=False`,
      `pay=True`, `callback_game`, `requires_password=True`) are preserved in a
      residual `InlineKeyboardMarkup`.
    - `ReplyKeyboardMarkup` / `ReplyKeyboardRemove` / `ForceReply` pass through
      as `([], source)`.
    """
    if source is None:
        return [], None
    if align is not None and align not in _ALLOWED_BUTTON_ALIGNS:
        raise ValueError(f"align must be one of {sorted(_ALLOWED_BUTTON_ALIGNS)}, got {align!r}")
    if isinstance(source, (types.ReplyKeyboardMarkup, types.ReplyKeyboardRemove, types.ForceReply)):
        return [], source
    if isinstance(source, types.InputRichBlockButtons):
        return ([source] if align is None else [buttons(*source.buttons, align=align)]), None

    if isinstance(source, types.InlineKeyboardMarkup):
        raw_rows = source.inline_keyboard
    elif isinstance(source, (types.InlineKeyboardButton, types.RichMessageButton)):
        raw_rows = [[source]]
    elif isinstance(source, Iterable) and not isinstance(source, (str, bytes)):
        items = list(source)
        if not items:
            return [], None
        if all(isinstance(x, types.InputRichBlockButtons) for x in items):
            return ([x if align is None else buttons(*x.buttons, align=align) for x in items]), None
        if all(isinstance(x, (types.InlineKeyboardButton, types.RichMessageButton)) for x in items):
            raw_rows = [items]
        else:
            raw_rows = [list(r) if isinstance(r, (list, tuple)) else [r] for r in items]
    else:
        raise TypeError(f"Unsupported markup type for split_inline_keyboard(): {type(source).__name__}")

    rich_rows: list[types.InputRichBlockButtons] = []
    residual_rows: list[list[types.InlineKeyboardButton]] = []

    for row in raw_rows:
        if isinstance(row, types.InputRichBlockButtons):
            rich_rows.append(row if align is None else buttons(*row.buttons, align=align))
            continue
        if not row:
            continue
        converted_row: list[types.RichMessageButton] = []
        compatible = True
        for b in row:
            try:
                converted_row.append(to_rich_button(b, user_id_as_url=user_id_as_url))
            except ValueError:
                compatible = False
                break
        if compatible:
            rich_rows.extend(button_grid(converted_row, cols=8, align=align))
        else:
            residual_rows.append([to_inline_keyboard_button(b) for b in row])

    residual_kb = types.InlineKeyboardMarkup(residual_rows) if residual_rows else None
    return rich_rows, residual_kb


def _parse_bot_api_style(raw_style: Any) -> enums.ButtonStyle:
    if isinstance(raw_style, enums.ButtonStyle):
        return raw_style
    if not raw_style:
        return Style.DEFAULT
    key = str(raw_style).strip().upper()
    if key.startswith("BG_"):
        key = key[3:]
    return getattr(Style, key, Style.DEFAULT)


def from_bot_api_button(
    spec: Mapping[str, Any] | types.InlineKeyboardButton | types.RichMessageButton,
    *,
    as_rich: bool | None = None,
    user_id_as_url: bool = False,
) -> types.InlineKeyboardButton | types.RichMessageButton:
    """Convert a Bot API button JSON dict (`{"text": ..., "style": "primary", ...}`)
    into an `InlineKeyboardButton` (default) or `RichMessageButton` (`as_rich=True`).
    """
    if isinstance(spec, types.RichMessageButton):
        return spec if as_rich is not False else to_inline_keyboard_button(spec)
    if isinstance(spec, types.InlineKeyboardButton):
        return to_rich_button(spec, user_id_as_url=user_id_as_url) if as_rich is True else spec
    if not isinstance(spec, Mapping):
        raise TypeError(f"Expected dict/Mapping button spec, got {type(spec).__name__}")

    label = str(spec.get("text", "Button")) or "Button"
    style = _parse_bot_api_style(spec.get("style"))
    icon_id = spec.get("icon_custom_emoji_id")
    if icon_id is None and isinstance(spec.get("custom_emoji_id"), (str, int)):
        icon_id = spec.get("custom_emoji_id")

    copy_raw = spec.get("copy_text")
    copy_val = copy_raw.get("text") if isinstance(copy_raw, Mapping) else copy_raw

    web_raw = spec.get("web_app")
    web_val = web_raw.get("url") if isinstance(web_raw, Mapping) else web_raw

    login_raw = spec.get("login_url")
    login_val: types.LoginUrl | str | None = None
    if isinstance(login_raw, Mapping):
        login_val = types.LoginUrl(
            url=str(login_raw["url"]),
            forward_text=login_raw.get("forward_text"),
            bot_username=login_raw.get("bot_username"),
            request_write_access=login_raw.get("request_write_access"),
        )
    elif login_raw is not None:
        login_val = str(login_raw)

    chosen_raw = spec.get("switch_inline_query_chosen_chat")
    chosen_val = None
    if isinstance(chosen_raw, Mapping):
        chosen_val = types.SwitchInlineQueryChosenChat(
            query=chosen_raw.get("query"),
            allow_user_chats=chosen_raw.get("allow_user_chats"),
            allow_bot_chats=chosen_raw.get("allow_bot_chats"),
            allow_group_chats=chosen_raw.get("allow_group_chats"),
            allow_channel_chats=chosen_raw.get("allow_channel_chats"),
        )

    if isinstance(spec, Mapping) and str(spec.get("style", "")).strip().upper() == "LINK" and spec.get("callback_data") is not None:
        if as_rich is True:
            return link_btn(label, spec["callback_data"])

    inline_btn_obj = inline_btn(
        label,
        callback_data=spec.get("callback_data"),
        style=style,
        icon_custom_emoji_id=icon_id,
        url=spec.get("url"),
        user_id=spec.get("user_id"),
        pay=spec.get("pay"),
        callback_game=spec.get("callback_game"),
        requires_password=spec.get("requires_password"),
        web_app=web_val,
        login_url=login_val,
        switch_inline_query=spec.get("switch_inline_query"),
        switch_inline_query_current_chat=spec.get("switch_inline_query_current_chat"),
        switch_inline_query_chosen_chat=chosen_val,
        copy_text=copy_val,
        disabled=spec.get("disabled"),
    )

    if as_rich is True:
        return to_rich_button(inline_btn_obj, user_id_as_url=user_id_as_url)
    return inline_btn_obj


def from_bot_api_dict(
    payload: Mapping[str, Any] | Sequence[Sequence[Mapping[str, Any]]],
    *,
    as_rich: bool = False,
    user_id_as_url: bool = False,
    align: str | None = None,
    semantic: bool = False,
    single_primary: bool = False,
    overwrite: bool = False,
):
    """Parse a raw Bot API keyboard dict (`{"inline_keyboard": [...]}` or `{"keyboard": [...]}`).

    - `as_rich=False` (default): returns `InlineKeyboardMarkup` (or `ReplyKeyboardMarkup`).
    - `as_rich=True`: returns `(rich_rows, residual_inline_markup)` cleanly split via
      `split_inline_keyboard()`.
    """
    if isinstance(payload, Mapping) and "keyboard" in payload:
        raw_kb = payload["keyboard"] or []
        kb_rows: list[list[types.KeyboardButton]] = []
        for row in raw_kb:
            cells: list[types.KeyboardButton] = []
            for cell in row:
                if isinstance(cell, str):
                    cells.append(types.KeyboardButton(text=cell))
                elif isinstance(cell, Mapping):
                    web_raw = cell.get("web_app")
                    web_val = web_raw.get("url") if isinstance(web_raw, Mapping) else web_raw
                    poll_raw = cell.get("request_poll")
                    poll_obj = None
                    if isinstance(poll_raw, Mapping):
                        poll_obj = types.KeyboardButtonPollType(is_quiz=(poll_raw.get("type") == "quiz"))
                    cells.append(
                        types.KeyboardButton(
                            text=str(cell.get("text", "Button")),
                            icon_custom_emoji_id=str(cell["icon_custom_emoji_id"]) if cell.get("icon_custom_emoji_id") is not None else None,
                            style=_safe_keyboard_style(_parse_bot_api_style(cell.get("style"))),
                            request_contact=cell.get("request_contact"),
                            request_location=cell.get("request_location"),
                            request_poll=poll_obj,
                            web_app=types.WebAppInfo(url=str(web_val)) if web_val is not None else None,
                        )
                    )
            if cells:
                kb_rows.append(cells)
        rk = types.ReplyKeyboardMarkup(
            keyboard=kb_rows,
            resize_keyboard=bool(payload.get("resize_keyboard", True)),
            is_persistent=payload.get("is_persistent"),
            one_time_keyboard=payload.get("one_time_keyboard"),
            selective=payload.get("selective"),
            placeholder=payload.get("input_field_placeholder"),
        )
        return ([], rk) if as_rich else rk

    raw_rows = payload.get("inline_keyboard", ()) if isinstance(payload, Mapping) else payload
    if as_rich:
        parsed_rows: list[list[Any]] = []
        for row in raw_rows:
            if not row:
                continue
            rich_candidates: list[Any] = []
            for cell in row:
                if isinstance(cell, Mapping) and str(cell.get("style", "")).strip().upper() == "LINK" and "callback_data" in cell:
                    rich_candidates.append(link_btn(str(cell.get("text", "Button")), cell["callback_data"]))
                else:
                    rich_candidates.append(from_bot_api_button(cell, as_rich=False, user_id_as_url=user_id_as_url))
            parsed_rows.append(rich_candidates)
        rich_rows, residual_kb = split_inline_keyboard(parsed_rows, user_id_as_url=user_id_as_url, align=align)
        if semantic:
            rich_rows = auto_style(rich_rows, semantic=True, single_primary=single_primary, overwrite=overwrite)
            if residual_kb is not None:
                residual_kb = style_keyboard(residual_kb, semantic=True, single_primary=single_primary and not any(b.style == Style.PRIMARY for r in rich_rows for b in r), overwrite=overwrite)
        return rich_rows, residual_kb

    ik_rows = [
        [from_bot_api_button(cell, as_rich=False, user_id_as_url=user_id_as_url) for cell in row]
        for row in raw_rows
        if row
    ]
    markup = types.InlineKeyboardMarkup(ik_rows) if ik_rows else None
    if markup is not None and semantic:
        markup = style_keyboard(markup, semantic=True, single_primary=single_primary, overwrite=overwrite)
    return markup


def from_bot_api_buttons(
    payload: Mapping[str, Any] | Sequence[Sequence[Mapping[str, Any]]],
    *,
    user_id_as_url: bool = True,
    align: str | None = None,
    semantic: bool = False,
    single_primary: bool = False,
    overwrite: bool = False,
) -> list[types.InputRichBlockButtons]:
    """Convert a Bot API `{"inline_keyboard": [...]}` dict strictly into `tp.buttons(...)` rows."""
    rich_rows, residual = from_bot_api_dict(
        payload,
        as_rich=True,
        user_id_as_url=user_id_as_url,
        align=align,
        semantic=semantic,
        single_primary=single_primary,
        overwrite=overwrite,
    )
    if residual is not None:
        raise ValueError(
            "Bot API keyboard contains native-only buttons (pay/callback_game/requires_password/user_id); "
            "use from_bot_api_dict(..., as_rich=True) to keep residual InlineKeyboardMarkup."
        )
    return rich_rows


class _HTMLToBlocksParser(HTMLParser):
    """Parse Telegram Bot API HTML subset into InputRichBlock nodes."""

    _TAG_BUILDERS: dict[str, Callable[[RichTextArg], types.RichText]] = {
        "b": bold,
        "strong": bold,
        "i": italic,
        "em": italic,
        "u": underline,
        "ins": underline,
        "s": strike,
        "strike": strike,
        "del": strike,
        "code": code,
        "mark": marked,
        "sub": subscript,
        "sup": superscript,
        "tg-spoiler": spoiler,
    }

    def __init__(self, *, split_paragraphs: bool = True) -> None:
        super().__init__(convert_charrefs=True)
        self.split_paragraphs = split_paragraphs
        self.blocks: list[types.InputRichBlock] = []
        self._inline_stack: list[tuple[str, dict[str, Any], list[Any]]] = [("root", {}, [])]
        self._pre_lang: str | None = None
        self._in_pre = False
        self._pre_parts: list[str] = []
        self._quote_mode: str | None = None  # None | "blockquote" | "expandable"
        self._quote_parts: list[Any] = []
        self._in_details = False
        self._in_summary = False
        self._summary_parts: list[Any] = []
        self._details_blocks: list[types.InputRichBlock] = []
        self._details_open: bool | None = None
        self._heading_size: int | None = None
        self._in_footer = False

    def _target_blocks(self) -> list[types.InputRichBlock]:
        return self._details_blocks if self._in_details else self.blocks

    def _emit_paragraph_from_parts(self, parts: list[Any]) -> None:
        node = _normalize_richtext_arg(parts)
        if node == "" or (isinstance(node, str) and not node.strip()):
            return
        if isinstance(node, str):
            node = node.strip("\n")
            if not node.strip():
                return
        self._target_blocks().append(para(node))

    def _flush_inline_root(self) -> None:
        while len(self._inline_stack) > 1:
            self._close_top_inline()
        root_parts = self._inline_stack[0][2]
        if not root_parts:
            return
        self._inline_stack[0] = ("root", {}, [])
        self._emit_paragraph_from_parts(root_parts)

    def _append_inline(self, item: Any) -> None:
        if item is None or item == "":
            return
        if self._in_pre:
            self._pre_parts.append(_flatten_plain_str(item))
            return
        if self._in_summary:
            self._summary_parts.append(item)
            return
        if self._quote_mode is not None:
            if len(self._inline_stack) > 1:
                self._inline_stack[-1][2].append(item)
            else:
                self._quote_parts.append(item)
            return

        if len(self._inline_stack) == 1 and isinstance(item, str) and self.split_paragraphs and "\n\n" in item:
            chunks = re.split(r"\n{2,}", item)
            for idx, chunk in enumerate(chunks):
                if idx > 0:
                    self._flush_inline_root()
                if chunk:
                    self._inline_stack[0][2].append(chunk)
            return

        self._inline_stack[-1][2].append(item)

    def _close_top_inline(self) -> None:
        if len(self._inline_stack) <= 1:
            return
        tag, attrs, parts = self._inline_stack.pop()
        inner = _normalize_richtext_arg(parts)
        if inner == "":
            return
        built: Any = None
        if tag in self._TAG_BUILDERS:
            built = self._TAG_BUILDERS[tag](inner)
        elif tag == "span" and "tg-spoiler" in str(attrs.get("class", "")):
            built = spoiler(inner)
        elif tag == "a":
            href = attrs.get("href")
            built = link(inner, str(href)) if href else inner
        elif tag == "tg-emoji":
            eid = attrs.get("emoji-id")
            if eid and str(eid).isdigit():
                built = custom_emoji(str(eid), _flatten_plain_str(inner) or "🔹")
            else:
                built = inner
        elif tag == "tg-time":
            unix_raw = attrs.get("unix")
            fmt = attrs.get("format")
            if unix_raw is not None and str(unix_raw).lstrip("-").isdigit():
                built = date_time(inner, datetime.fromtimestamp(int(unix_raw)), fmt=fmt)
            else:
                built = inner
        else:
            built = inner
        self._append_inline(built)

    def handle_starttag(self, tag: str, attrs_list: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attrs = {k.lower(): (v if v is not None else "") for k, v in attrs_list}

        if t == "br":
            self._append_inline("\n")
            return
        if t == "hr":
            self._flush_inline_root()
            self._target_blocks().append(divider())
            return
        if t == "pre":
            self._flush_inline_root()
            self._in_pre = True
            self._pre_lang = None
            self._pre_parts = []
            return
        if t == "code" and self._in_pre:
            cls = attrs.get("class", "")
            if cls.startswith("language-"):
                self._pre_lang = cls[len("language-") :]
            return
        if t == "blockquote":
            self._flush_inline_root()
            self._quote_mode = "expandable" if "expandable" in attrs else "blockquote"
            self._quote_parts = []
            return
        if t == "details":
            self._flush_inline_root()
            self._in_details = True
            self._details_open = True if "open" in attrs else False
            self._summary_parts = []
            self._details_blocks = []
            return
        if t == "summary" and self._in_details:
            self._in_summary = True
            self._summary_parts = []
            return
        if t in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._flush_inline_root()
            self._heading_size = int(t[1])
            self._inline_stack.append((t, attrs, []))
            return
        if t == "footer":
            self._flush_inline_root()
            self._in_footer = True
            self._inline_stack.append((t, attrs, []))
            return
        if t == "p":
            self._flush_inline_root()
            return

        self._inline_stack.append((t, attrs, []))

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "pre" and self._in_pre:
            body = "".join(self._pre_parts).strip("\n")
            self._in_pre = False
            self._pre_parts = []
            if body:
                self._target_blocks().append(preformatted(body, language=self._pre_lang))
            self._pre_lang = None
            return
        if t == "code" and self._in_pre:
            return
        if t == "blockquote" and self._quote_mode is not None:
            while len(self._inline_stack) > 1:
                self._close_top_inline()
            q_node = _normalize_richtext_arg(self._quote_parts)
            mode = self._quote_mode
            self._quote_mode = None
            self._quote_parts = []
            if q_node != "" and not (isinstance(q_node, str) and not q_node.strip()):
                if mode == "expandable":
                    self._target_blocks().append(expandable_quote(q_node))
                else:
                    self._target_blocks().append(blockquote(para(q_node)))
            return
        if t == "summary" and self._in_summary:
            self._in_summary = False
            return
        if t == "details" and self._in_details:
            self._flush_inline_root()
            summary_node = _normalize_richtext_arg(self._summary_parts) or "Details"
            inner_blocks = self._details_blocks or [para("")]
            self._in_details = False
            self._summary_parts = []
            self._details_blocks = []
            self.blocks.append(details(summary_node, *inner_blocks, is_open=self._details_open))
            return
        if t in {"h1", "h2", "h3", "h4", "h5", "h6"} and self._heading_size is not None:
            for idx in range(len(self._inline_stack) - 1, 0, -1):
                if self._inline_stack[idx][0] == t:
                    while len(self._inline_stack) - 1 > idx:
                        self._close_top_inline()
                    _, _, parts = self._inline_stack.pop()
                    content = _normalize_richtext_arg(parts)
                    if content != "":
                        self._target_blocks().append(heading(content, size=self._heading_size))
                    break
            self._heading_size = None
            return
        if t == "footer" and self._in_footer:
            for idx in range(len(self._inline_stack) - 1, 0, -1):
                if self._inline_stack[idx][0] == "footer":
                    while len(self._inline_stack) - 1 > idx:
                        self._close_top_inline()
                    _, _, parts = self._inline_stack.pop()
                    content = _normalize_richtext_arg(parts)
                    if content != "":
                        self._target_blocks().append(footer(content))
                    break
            self._in_footer = False
            return
        if t == "p":
            self._flush_inline_root()
            return

        for idx in range(len(self._inline_stack) - 1, 0, -1):
            if self._inline_stack[idx][0] == t:
                while len(self._inline_stack) - 1 >= idx:
                    self._close_top_inline()
                break

    def handle_data(self, data: str) -> None:
        self._append_inline(data)

    def finalize(self) -> list[types.InputRichBlock]:
        if self._in_pre and self._pre_parts:
            self.handle_endtag("pre")
        if self._quote_mode is not None:
            self.handle_endtag("blockquote")
        self._flush_inline_root()
        if self._in_details:
            self.handle_endtag("details")
        return self.blocks


def html_to_blocks(html_text: str, *, split_paragraphs: bool = True) -> list[types.InputRichBlock]:
    """Parse Telegram HTML markup into a list of `InputRichBlock` objects."""
    if not isinstance(html_text, str):
        raise TypeError(f"Expected str HTML input, got {type(html_text).__name__}")
    parser = _HTMLToBlocksParser(split_paragraphs=split_paragraphs)
    parser.feed(html_text)
    parser.close()
    blocks = parser.finalize()
    if not blocks:
        stripped = html_text.strip()
        if stripped:
            blocks = [para(stripped)]
    return blocks


def from_html(
    html_text: str,
    *,
    title: RichTextArg | None = None,
    subtitle: RichTextArg | None = None,
    reply_markup=None,
    bot_api_keyboard: Mapping[str, Any] | None = None,
    auto_style_buttons: bool = False,
    single_primary: bool = False,
    align: str | None = None,
    footer_text: RichTextArg | None = None,
    user_id_as_url: bool = False,
    rtl: bool | None = None,
    skip_entity_detection: bool | None = None,
    split_paragraphs: bool = True,
) -> types.InputRichMessage:
    """Upgrade a Telegram HTML message + `InlineKeyboardMarkup` / Bot API dict
    into a block-based `InputRichMessage` with rich `tp.buttons()` rows.

    Native-only buttons (`user_id` when `user_id_as_url=False`, `pay=True`,
    `callback_game`, `requires_password=True`, `ReplyKeyboardMarkup`) stay
    attached via `attach_markup()` so `tp.send()` delivers everything together.
    """
    blocks = html_to_blocks(html_text, split_paragraphs=split_paragraphs)
    header_blocks: list[types.InputRichBlock] = []
    if title is not None:
        header_blocks.append(heading(title, size=2))
        if subtitle is not None:
            header_blocks.append(para(italic(subtitle) if isinstance(subtitle, str) else subtitle))
        header_blocks.append(divider())

    rich_rows: list[types.InputRichBlockButtons] = []
    residual_markup = None

    if bot_api_keyboard is not None:
        b_rich, b_res = from_bot_api_dict(
            bot_api_keyboard,
            as_rich=True,
            user_id_as_url=user_id_as_url,
            align=align,
        )
        rich_rows.extend(b_rich)
        residual_markup = b_res

    if reply_markup is not None:
        if isinstance(reply_markup, Mapping) and "inline_keyboard" in reply_markup:
            r_rich, r_res = from_bot_api_dict(
                reply_markup,
                as_rich=True,
                user_id_as_url=user_id_as_url,
                align=align,
            )
        else:
            r_rich, r_res = split_inline_keyboard(
                reply_markup,
                user_id_as_url=user_id_as_url,
                align=align,
            )
        rich_rows.extend(r_rich)
        if r_res is not None:
            if isinstance(residual_markup, types.InlineKeyboardMarkup) and isinstance(r_res, types.InlineKeyboardMarkup):
                residual_markup = types.InlineKeyboardMarkup([*residual_markup.inline_keyboard, *r_res.inline_keyboard])
            else:
                residual_markup = r_res

    all_blocks: list[types.InputRichBlock] = [*header_blocks, *blocks, *rich_rows]
    if footer_text is not None:
        all_blocks.append(footer(italic(footer_text) if isinstance(footer_text, str) else footer_text))
    if not all_blocks:
        all_blocks = [para("Choose an option:" if rich_rows or residual_markup else "")]

    built = message(
        *all_blocks,
        rtl=rtl,
        skip_entity_detection=skip_entity_detection,
        reply_markup=residual_markup,
    )
    if auto_style_buttons:
        built = auto_style(built, semantic=True, single_primary=single_primary)
    return built


def upgrade_message(
    content: "str | types.InputRichMessage",
    *,
    parse_mode: enums.ParseMode | None = None,
    reply_markup=None,
    bot_api_keyboard: Mapping[str, Any] | None = None,
    auto_style_buttons: bool = False,
    single_primary: bool = False,
    align: str | None = None,
    title: RichTextArg | None = None,
    subtitle: RichTextArg | None = None,
    footer_text: RichTextArg | None = None,
    user_id_as_url: bool = False,
    rtl: bool | None = None,
) -> types.InputRichMessage:
    """Upgrade an existing `InputRichMessage`, HTML `str`, or plain `str` (plus
    optional `InlineKeyboardMarkup` or Bot API dict) into a normalized Rich Message.
    """
    if isinstance(content, types.InputRichMessage):
        existing_markup = get_attached_markup(content)
        if reply_markup is not None or bot_api_keyboard is not None:
            rich_rows, residual = split_inline_keyboard(reply_markup, user_id_as_url=user_id_as_url, align=align)
            if bot_api_keyboard is not None:
                b_rich, b_res = from_bot_api_dict(bot_api_keyboard, as_rich=True, user_id_as_url=user_id_as_url, align=align)
                rich_rows.extend(b_rich)
                residual = b_res if residual is None else residual
            out = types.InputRichMessage(
                blocks=[*(content.blocks or []), *rich_rows] if content.blocks else None,
                html=content.html if not content.blocks else None,
                markdown=content.markdown if not content.blocks else None,
                media=content.media,
                is_rtl=content.is_rtl if rtl is None else rtl,
                skip_entity_detection=content.skip_entity_detection,
            )
            final_res = residual if residual is not None else existing_markup
            if final_res is not None:
                attach_markup(out, final_res)
        else:
            out = content
        return auto_style(out, semantic=True, single_primary=single_primary) if auto_style_buttons else out

    if parse_mode == enums.ParseMode.MARKDOWN:
        from .builders import markdown_message, to_inline_keyboard

        built = markdown_message(content, rtl=rtl)
        kb_source = bot_api_keyboard if bot_api_keyboard is not None else reply_markup
        if kb_source is not None:
            parsed_kb = (
                from_bot_api_dict(kb_source, as_rich=False, user_id_as_url=user_id_as_url, semantic=auto_style_buttons, single_primary=single_primary)
                if isinstance(kb_source, Mapping) and "inline_keyboard" in kb_source
                else to_inline_keyboard(kb_source)
            )
            if parsed_kb is not None:
                if auto_style_buttons and not (isinstance(kb_source, Mapping) and "inline_keyboard" in kb_source):
                    parsed_kb = style_keyboard(parsed_kb, semantic=True, single_primary=single_primary)
                attach_markup(built, parsed_kb)
        return built

    if parse_mode == enums.ParseMode.DISABLED:
        blocks = [para(p) for p in re.split(r"\n{2,}", content) if p] or [para(content)]
        rich_rows: list[types.InputRichBlockButtons] = []
        residual = None
        if bot_api_keyboard is not None:
            b_rich, residual = from_bot_api_dict(bot_api_keyboard, as_rich=True, user_id_as_url=user_id_as_url, align=align)
            rich_rows.extend(b_rich)
        if reply_markup is not None:
            r_rich, r_res = split_inline_keyboard(reply_markup, user_id_as_url=user_id_as_url, align=align)
            rich_rows.extend(r_rich)
            residual = r_res if residual is None else residual
        head = [heading(title, size=2), divider()] if title is not None else []
        tail = [footer(italic(footer_text) if isinstance(footer_text, str) else footer_text)] if footer_text is not None else []
        built = message(*head, *blocks, *rich_rows, *tail, rtl=rtl, reply_markup=residual)
        return auto_style(built, semantic=True, single_primary=single_primary) if auto_style_buttons else built

    return from_html(
        content,
        title=title,
        subtitle=subtitle,
        reply_markup=reply_markup,
        bot_api_keyboard=bot_api_keyboard,
        auto_style_buttons=auto_style_buttons,
        single_primary=single_primary,
        align=align,
        footer_text=footer_text,
        user_id_as_url=user_id_as_url,
        rtl=rtl,
    )
