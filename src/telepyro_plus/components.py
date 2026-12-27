"""Premium composable UI building blocks built on top of TelePyro+ primitives."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from pyrogram import enums, types

from .builders import (
    RichTextArg,
    Style,
    attach_markup,
    blockquote,
    bold,
    btn,
    button_grid,
    buttons,
    code,
    details,
    divider,
    expandable_quote,
    footer,
    get_attached_markup,
    heading,
    italic,
    message,
    para,
    table,
    table_cell,
    to_inline_keyboard,
    to_inline_keyboard_button,
)

_CALLOUT_ICONS = {
    "info": "ℹ️",
    "tip": "💡",
    "warn": "⚠️",
    "warning": "⚠️",
    "danger": "🚨",
    "error": "❌",
    "success": "✅",
    "pin": "📌",
}


def _to_blocks(content: Any) -> list[types.InputRichBlock]:
    if isinstance(content, types.InputRichBlock):
        return [content]
    if isinstance(content, (list, tuple)) and content and all(isinstance(x, types.InputRichBlock) for x in content):
        return list(content)
    if isinstance(content, (list, tuple)):
        return [para(*content)]
    return [para(content)]


def callout(
    body: Any,
    *,
    title: RichTextArg | None = None,
    kind: str = "info",
    icon: str | None = None,
    credit: RichTextArg | None = None,
    expandable: bool = False,
) -> types.InputRichBlockBlockQuotation | types.InputRichBlockExpandableBlockQuotation:
    """Styled callout card (`blockquote` or `expandable_quote`) with semantic icon."""
    badge = icon if icon is not None else _CALLOUT_ICONS.get(kind.lower(), "📌")
    if expandable and isinstance(body, str):
        prefix = f"{badge} {title}\n" if isinstance(title, str) else f"{badge} "
        return expandable_quote(f"{prefix}{body}", credit=credit)

    blocks: list[types.InputRichBlock] = []
    if title is not None:
        blocks.append(para(f"{badge} ", bold(title)))
        blocks.extend(_to_blocks(body))
    else:
        body_blocks = _to_blocks(body)
        if isinstance(body_blocks[0], types.InputRichBlockParagraph) and badge:
            first_text = body_blocks[0].text
            parts = [f"{badge} ", *(first_text if isinstance(first_text, list) else [first_text])]
            body_blocks[0] = para(*parts)
        blocks.extend(body_blocks)
    return blockquote(*blocks, credit=credit)


def kv_table(
    items: Mapping[str, Any] | Sequence[tuple[RichTextArg, RichTextArg]],
    *,
    key_header: RichTextArg | None = None,
    val_header: RichTextArg | None = None,
    bordered: bool = False,
    striped: bool = True,
    compact: bool = True,
    bold_keys: bool = True,
    code_values: bool = False,
    cap: RichTextArg | None = None,
) -> types.InputRichBlockTable:
    """Clean 2-column key-value metrics/summary table."""
    pairs = list(items.items()) if isinstance(items, Mapping) else list(items)
    rows: list[list[types.RichBlockTableCell]] = []
    if key_header is not None or val_header is not None:
        rows.append([
            table_cell(key_header or "", is_header=True),
            table_cell(val_header or "", is_header=True, align="right"),
        ])

    for k, v in pairs:
        k_node = bold(k) if bold_keys and isinstance(k, str) else k
        if code_values and isinstance(v, str):
            v_node: Any = code(v)
        else:
            v_node = v if isinstance(v, (str, list, types.RichText)) else str(v)
        rows.append([
            table_cell(k_node),
            table_cell(v_node, align="right"),
        ])

    return table(rows, bordered=bordered, striped=striped, compact=compact, cap=cap)


def accordion(
    sections: Sequence[tuple[RichTextArg, Any]],
    *,
    open_first: bool = False,
    open_indices: set[int] | None = None,
) -> list[types.InputRichBlockDetails]:
    """Build stacked collapsible `<details>` accordion blocks."""
    opened = set(open_indices or ())
    if open_first and sections:
        opened.add(0)
    return [
        details(summary, *_to_blocks(content), is_open=(idx in opened))
        for idx, (summary, content) in enumerate(sections)
    ]


def card(
    title: RichTextArg,
    *,
    subtitle: RichTextArg | None = None,
    blocks: Sequence[types.InputRichBlock] = (),
    buttons_rows: Sequence[Any] = (),
    footer_text: RichTextArg | None = None,
    heading_size: int = 2,
    show_divider: bool = True,
    rtl: bool | None = None,
    reply_markup=None,
) -> types.InputRichMessage:
    """High-level structured card builder with consistent header/body/actions/footer.

    `buttons_rows` supports `tp.buttons(...)` rich rows as well as native
    `InlineKeyboardButton` lists or `InlineKeyboardMarkup` (automatically attached
    as `reply_markup` for seamless delivery via `tp.send()`).
    """
    out: list[types.InputRichBlock] = [heading(title, size=heading_size)]
    if subtitle is not None:
        out.append(para(italic(subtitle) if isinstance(subtitle, str) else subtitle))
    if show_divider:
        out.append(divider())
    out.extend(blocks)

    rich_btn_rows: list[types.InputRichBlockButtons] = []
    inline_rows: list[list[types.InlineKeyboardButton]] = []
    extra_markup = None

    if isinstance(buttons_rows, types.InlineKeyboardMarkup):
        inline_rows.extend(
            [to_inline_keyboard_button(b) for b in row]
            for row in buttons_rows.inline_keyboard
            if row
        )
    elif isinstance(buttons_rows, types.InputRichBlockButtons):
        rich_btn_rows.append(buttons_rows)
    else:
        for row_item in buttons_rows:
            if isinstance(row_item, types.InputRichBlockButtons):
                rich_btn_rows.append(row_item)
            elif isinstance(row_item, types.InlineKeyboardMarkup):
                inline_rows.extend(
                    [to_inline_keyboard_button(b) for b in row]
                    for row in row_item.inline_keyboard
                    if row
                )
            elif isinstance(row_item, (types.ReplyKeyboardMarkup, types.ReplyKeyboardRemove, types.ForceReply)):
                extra_markup = row_item
            elif isinstance(row_item, types.InlineKeyboardButton):
                inline_rows.append([to_inline_keyboard_button(row_item)])
            elif isinstance(row_item, types.RichMessageButton):
                rich_btn_rows.append(buttons(row_item))
            elif isinstance(row_item, (list, tuple)) and row_item:
                if all(isinstance(x, types.RichMessageButton) for x in row_item):
                    rich_btn_rows.extend(button_grid(row_item, cols=8))
                elif any(isinstance(x, (types.InlineKeyboardButton, types.RichMessageButton)) for x in row_item):
                    inline_rows.append([to_inline_keyboard_button(x) for x in row_item])
                else:
                    raise TypeError(f"Unsupported button row item in card(): {type(row_item[0]).__name__}")
            elif row_item is not None:
                raise TypeError(f"Unsupported entry in card(buttons_rows=...): {type(row_item).__name__}")

    out.extend(rich_btn_rows)
    if footer_text is not None:
        out.append(footer(italic(footer_text) if isinstance(footer_text, str) else footer_text))

    final_markup = reply_markup
    if final_markup is None:
        if inline_rows:
            final_markup = types.InlineKeyboardMarkup(inline_rows)
        elif extra_markup is not None:
            final_markup = extra_markup
    return message(*out, rtl=rtl, reply_markup=final_markup)


def confirm_card(
    title: RichTextArg,
    body: Any,
    *,
    confirm_data: str | bytes,
    cancel_data: str | bytes = "cancel",
    confirm_label: RichTextArg = "Confirm",
    cancel_label: RichTextArg = "Cancel",
    danger: bool = True,
    warning: RichTextArg | None = None,
    footer_text: RichTextArg | None = None,
) -> types.InputRichMessage:
    """Polished confirmation prompt with semantic confirm + neutral cancel row."""
    blocks: list[types.InputRichBlock] = list(_to_blocks(body))
    if warning is not None:
        blocks.append(callout(warning, kind="warn"))
    confirm_style = Style.DANGER if danger else Style.SUCCESS
    action_row = buttons(
        btn(confirm_label, confirm_data, style=confirm_style),
        btn(cancel_label, cancel_data, style=Style.DEFAULT),
        align="center",
    )
    return card(title, blocks=blocks, buttons_rows=[action_row], footer_text=footer_text)


@dataclass(frozen=True)
class ToggleOption:
    key: str
    label: str
    icon: str = ""
    on_text: str = "ON"
    off_text: str = "OFF"


def toggle_rows(
    options: Sequence[ToggleOption | tuple[str, str]],
    state: Mapping[str, bool],
    *,
    prefix: str = "tog:",
    columns: int = 2,
    on_emoji: str = "🟢",
    off_emoji: str = "🔴",
    on_style: enums.ButtonStyle = Style.SUCCESS,
    off_style: enums.ButtonStyle = Style.DANGER,
) -> list[types.InputRichBlockButtons]:
    """Render a grid of stateful toggle buttons (`SUCCESS`/`DANGER`)."""
    if not 1 <= columns <= 8:
        raise ValueError("columns must be between 1 and 8")

    normalized: list[ToggleOption] = [
        opt if isinstance(opt, ToggleOption) else ToggleOption(key=opt[0], label=opt[1])
        for opt in options
    ]

    built: list[types.RichMessageButton] = []
    for opt in normalized:
        active = bool(state.get(opt.key, False))
        badge = on_emoji if active else off_emoji
        status = opt.on_text if active else opt.off_text
        prefix_icon = f"{opt.icon} " if opt.icon else ""
        label = f"{prefix_icon}{opt.label}: {badge} {status}"
        built.append(
            btn(
                label,
                f"{prefix}{opt.key}",
                style=on_style if active else off_style,
            )
        )

    return button_grid(built, cols=columns)


@dataclass(frozen=True)
class TabItem:
    id: str
    label: str
    icon: str = ""


def tab_bar(
    tabs: Sequence[TabItem | tuple[str, str]],
    active_id: str,
    *,
    prefix: str = "tab:",
    active_style: enums.ButtonStyle = Style.PRIMARY,
    inactive_style: enums.ButtonStyle = Style.DEFAULT,
    align: str = "center",
) -> types.InputRichBlockButtons:
    """Render a tabbed navigation row highlighting the active tab."""
    normalized: list[TabItem] = [
        t if isinstance(t, TabItem) else TabItem(id=t[0], label=t[1])
        for t in tabs
    ]
    btns: list[types.RichMessageButton] = []
    for tab in normalized:
        is_active = tab.id == active_id
        icon_part = f"{tab.icon} " if tab.icon else ""
        label = f"• {icon_part}{tab.label} •" if is_active else f"{icon_part}{tab.label}"
        btns.append(
            btn(
                label,
                f"{prefix}{tab.id}",
                style=active_style if is_active else inactive_style,
            )
        )
    return buttons(*btns, align=align)


def bento_grid(
    hero: tuple[RichTextArg, RichTextArg] | None = None,
    tiles: Sequence[tuple[RichTextArg, RichTextArg]] = (),
    *,
    columns: int = 2,
    bordered: bool = True,
    striped: bool = False,
    compact: bool = True,
    cap: RichTextArg | None = None,
) -> types.InputRichBlockTable:
    """Rich-only Bento grid layout using `colspan` + multi-column metric cells."""
    rows: list[list[types.RichBlockTableCell]] = []
    if hero is not None:
        hero_title, hero_val = hero
        rows.append([
            table_cell([bold(hero_title), "\n", hero_val], is_header=True, colspan=columns, align="center")
        ])

    for i in range(0, len(tiles), columns):
        chunk = tiles[i : i + columns]
        row_cells: list[types.RichBlockTableCell] = []
        for idx, (label, val) in enumerate(chunk):
            span = (columns - len(chunk) + 1) if (idx == len(chunk) - 1 and len(chunk) < columns) else 1
            row_cells.append(
                table_cell(
                    [bold(label), "\n", val],
                    colspan=span if span > 1 else None,
                    align="center",
                )
            )
        rows.append(row_cells)

    return table(rows, bordered=bordered, striped=striped, compact=compact, cap=cap)


def comparison_table(
    headers: Sequence[RichTextArg],
    rows_data: Sequence[Sequence[RichTextArg]],
    *,
    bordered: bool = True,
    striped: bool = True,
    compact: bool = True,
    cap: RichTextArg | None = None,
) -> types.InputRichBlockTable:
    """Feature/plan comparison table (left-aligned labels, centered columns)."""
    header_row = [
        table_cell(h, is_header=True, align=("left" if idx == 0 else "center"))
        for idx, h in enumerate(headers)
    ]
    body_rows = [
        [
            table_cell(cell, align=("left" if idx == 0 else "center"))
            for idx, cell in enumerate(row)
        ]
        for row in rows_data
    ]
    return table([header_row, *body_rows], bordered=bordered, striped=striped, compact=compact, cap=cap)


_UNSET_PATCH = object()


def patch_message(
    msg: "types.InputRichMessage",
    *,
    prepend: Sequence[types.InputRichBlock] = (),
    append: Sequence[types.InputRichBlock] = (),
    replace_buttons: Sequence[types.InputRichBlockButtons] | None = None,
    footer_text: RichTextArg | None = None,
    reply_markup: Any = _UNSET_PATCH,
) -> types.InputRichMessage:
    """Return a modified copy of a block-based `InputRichMessage`."""
    if not msg.blocks:
        raise ValueError("patch_message() requires a block-based InputRichMessage")

    blocks = list(msg.blocks)
    if replace_buttons is not None:
        blocks = [b for b in blocks if not isinstance(b, types.InputRichBlockButtons)]
    if footer_text is not None:
        blocks = [b for b in blocks if not isinstance(b, types.InputRichBlockFooter)]

    updated = [*prepend, *blocks, *append]
    if replace_buttons is not None:
        updated.extend(replace_buttons)
    if footer_text is not None:
        updated.append(footer(italic(footer_text) if isinstance(footer_text, str) else footer_text))

    final_markup = get_attached_markup(msg) if reply_markup is _UNSET_PATCH else reply_markup
    return message(
        *updated,
        media=msg.media,
        rtl=msg.is_rtl,
        skip_entity_detection=msg.skip_entity_detection,
        reply_markup=final_markup,
    )
