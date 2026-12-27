"""Declarative JSON/dict template loader and serializer for InputRichMessage."""
from __future__ import annotations

from datetime import datetime, timedelta
import json
import re
from typing import Any, Mapping

from pyrogram import enums, types

from .builders import (
    Style,
    anchor_block,
    anchor_link,
    anchor_target,
    bank_card,
    blockquote,
    bold,
    bot_command,
    btn,
    bullet_list,
    buttons,
    caption,
    cashtag,
    code,
    copy_btn,
    custom_emoji,
    date_time,
    details,
    disabled_btn,
    divider,
    email,
    expandable_quote,
    footer,
    footnote_link,
    footnote_ref,
    hashtag,
    heading,
    html_message,
    inline_button,
    italic,
    link,
    link_btn,
    list_item,
    map_block,
    markdown_message,
    marked,
    math_block,
    math_inline,
    mention,
    message,
    ordered_list,
    para,
    phone_number,
    photo_block,
    photo_media,
    preformatted,
    pull_quote,
    spoiler,
    strike,
    subscript,
    superscript,
    switch_inline_btn,
    switch_inline_here_btn,
    table,
    table_cell,
    ton_address,
    underline,
    url_btn,
    webapp_btn,
)
from .components import accordion, callout, card, kv_table
from .formatting import badge, mention_id, price
from .validate import validate

_TEMPLATE_VAR_RE = re.compile(r"\{\{\s*([a-zA-Z_][a-zA-Z0-9_.-]*)\s*\}\}")


def _lookup_var(context: Mapping[str, Any], path: str) -> Any:
    current: Any = context
    for part in path.split("."):
        if isinstance(current, Mapping) and part in current:
            current = current[part]
        else:
            return None
    return current


def _interpolate_value(value: Any, context: Mapping[str, Any]) -> Any:
    if isinstance(value, str):
        # Preserve exact type when entire string is `{{key}}`
        stripped = value.strip()
        full_match = _TEMPLATE_VAR_RE.fullmatch(stripped)
        if full_match:
            resolved = _lookup_var(context, full_match.group(1))
            if resolved is not None:
                return resolved

        def _repl(match: re.Match[str]) -> str:
            resolved = _lookup_var(context, match.group(1))
            return match.group(0) if resolved is None else str(resolved)

        return _TEMPLATE_VAR_RE.sub(_repl, value)

    if isinstance(value, list):
        return [_interpolate_value(item, context) for item in value]
    if isinstance(value, dict):
        return {k: _interpolate_value(v, context) for k, v in value.items()}
    return value


def _parse_style(name: str | enums.ButtonStyle | None, default: enums.ButtonStyle = Style.DEFAULT) -> enums.ButtonStyle:
    if isinstance(name, enums.ButtonStyle):
        return name
    if not name:
        return default
    return getattr(Style, str(name).upper(), default)


def _parse_richtext(node: Any) -> Any:
    if node is None or isinstance(node, (str, types.RichText)):
        return node
    if isinstance(node, list):
        return [_parse_richtext(item) for item in node]
    if not isinstance(node, Mapping):
        return str(node)

    kind = str(node.get("type", "")).lower()
    inner = _parse_richtext(node.get("text"))
    if kind == "bold":
        return bold(inner)
    if kind == "italic":
        return italic(inner)
    if kind == "underline":
        return underline(inner)
    if kind == "strike":
        return strike(inner)
    if kind == "spoiler":
        return spoiler(inner)
    if kind == "code":
        return code(inner)
    if kind == "marked":
        return marked(inner)
    if kind == "subscript":
        return subscript(inner)
    if kind == "superscript":
        return superscript(inner)
    if kind == "link":
        return link(inner, str(node["url"]))
    if kind == "mention":
        return mention(inner, str(node["username"]))
    if kind == "mention_id":
        return mention_id(inner, int(node["user_id"]))
    if kind == "custom_emoji":
        return custom_emoji(str(node["custom_emoji_id"]), str(node.get("alternative_text", "")))
    if kind == "hashtag":
        return hashtag(inner, str(node.get("hashtag", "")))
    if kind == "bot_command":
        return bot_command(inner, str(node.get("bot_command", "")))
    if kind == "phone_number":
        return phone_number(inner, str(node.get("phone_number", "")))
    if kind == "email":
        return email(inner, str(node.get("email_address", "")))
    if kind == "cashtag":
        return cashtag(inner, str(node.get("cashtag", "")))
    if kind == "bank_card":
        return bank_card(inner, str(node.get("bank_card_number", "")))
    if kind == "ton_address":
        return ton_address(inner, node.get("address"))
    if kind == "date_time":
        raw_dt = node["date"]
        dt_val = datetime.fromisoformat(raw_dt) if isinstance(raw_dt, str) else datetime.fromtimestamp(float(raw_dt))
        return date_time(inner, dt_val, fmt=node.get("fmt"))
    if kind == "anchor_target":
        return anchor_target(inner, str(node["name"]))
    if kind == "anchor_link":
        return anchor_link(inner, str(node["anchor_name"]))
    if kind == "footnote_ref":
        return footnote_ref(inner, str(node["name"]))
    if kind == "footnote_link":
        return footnote_link(inner, str(node["reference_name"]))
    if kind == "math_inline":
        return math_inline(str(node["expression"]))
    if kind == "inline_button":
        return inline_button(_parse_button(node["button"]))
    if kind == "badge":
        return badge(str(node["label"]), str(node.get("kind", "info")), icon=node.get("icon"))
    if kind == "price":
        return price(node["amount"], node.get("old_amount"), currency=str(node.get("currency", "₹")))
    raise ValueError(f"Unsupported template RichText type: {kind!r}")


def _parse_button(spec: Mapping[str, Any] | types.RichMessageButton) -> types.RichMessageButton:
    if isinstance(spec, types.RichMessageButton):
        return spec
    text_val = _parse_richtext(spec.get("text", "Button"))
    style = _parse_style(spec.get("style"))
    if "callback_data" in spec:
        return link_btn(text_val, spec["callback_data"]) if style == Style.LINK else btn(text_val, spec["callback_data"], style=style)
    if "url" in spec:
        return url_btn(text_val, str(spec["url"]), style=style)
    if "web_app" in spec:
        return webapp_btn(text_val, str(spec["web_app"]), style=style)
    if "switch_inline_query" in spec:
        return switch_inline_btn(text_val, str(spec["switch_inline_query"]), style=style)
    if "switch_inline_query_current_chat" in spec:
        return switch_inline_here_btn(text_val, str(spec["switch_inline_query_current_chat"]), style=style)
    if "copy_text" in spec:
        return copy_btn(text_val, str(spec["copy_text"]), style=style)
    if spec.get("disabled"):
        return disabled_btn(text_val, style=style)
    raise ValueError(f"Button spec missing action (callback_data/url/web_app/switch_inline/copy_text/disabled): {spec!r}")


def _parse_block(spec: Any) -> types.InputRichBlock | list[types.InputRichBlock]:
    if isinstance(spec, types.InputRichBlock):
        return spec
    if isinstance(spec, str):
        return para(spec)
    if not isinstance(spec, Mapping):
        raise ValueError(f"Expected block mapping or string, got {type(spec).__name__}")

    kind = str(spec.get("type", "para")).lower()
    if kind == "para":
        content = _parse_richtext(spec.get("text", ""))
        return para(*content) if isinstance(content, list) else para(content)
    if kind == "heading":
        return heading(_parse_richtext(spec.get("text", "")), size=int(spec.get("size", 2)))
    if kind == "divider":
        return divider()
    if kind == "footer":
        return footer(_parse_richtext(spec.get("text", "")))
    if kind == "anchor":
        return anchor_block(str(spec["name"]))
    if kind == "preformatted":
        return preformatted(_parse_richtext(spec.get("text", "")), language=spec.get("language"))
    if kind == "math_block":
        return math_block(str(spec["expression"]))
    if kind == "pull_quote":
        return pull_quote(_parse_richtext(spec.get("text", "")), credit=_parse_richtext(spec.get("credit")))
    if kind == "expandable_quote":
        return expandable_quote(_parse_richtext(spec.get("text", "")), credit=_parse_richtext(spec.get("credit")))
    if kind == "blockquote":
        nested = [_parse_block(b) for b in spec.get("blocks", ())]
        flat = [x for item in nested for x in (item if isinstance(item, list) else [item])]
        return blockquote(*flat, credit=_parse_richtext(spec.get("credit")))
    if kind == "callout":
        return callout(
            _parse_richtext(spec.get("body", spec.get("text", ""))),
            title=_parse_richtext(spec.get("title")),
            kind=str(spec.get("kind", "info")),
            icon=spec.get("icon"),
            expandable=bool(spec.get("expandable", False)),
        )
    if kind == "details":
        nested = [_parse_block(b) for b in spec.get("blocks", ())]
        flat = [x for item in nested for x in (item if isinstance(item, list) else [item])]
        return details(_parse_richtext(spec.get("summary", "Details")), *flat, is_open=spec.get("is_open"))
    if kind == "accordion":
        sections = [(_parse_richtext(s["summary"]), _parse_richtext(s["body"])) for s in spec.get("sections", ())]
        return accordion(sections, open_first=bool(spec.get("open_first", False)))
    if kind == "kv_table":
        return kv_table(
            spec.get("items", {}),
            key_header=_parse_richtext(spec.get("key_header")),
            val_header=_parse_richtext(spec.get("val_header")),
            bordered=bool(spec.get("bordered", False)),
            striped=bool(spec.get("striped", True)),
            compact=bool(spec.get("compact", True)),
            code_values=bool(spec.get("code_values", False)),
        )
    if kind == "table":
        rows = [
            [
                table_cell(
                    _parse_richtext(c.get("text") if isinstance(c, Mapping) else c),
                    is_header=c.get("is_header") if isinstance(c, Mapping) else None,
                    colspan=c.get("colspan") if isinstance(c, Mapping) else None,
                    rowspan=c.get("rowspan") if isinstance(c, Mapping) else None,
                    align=c.get("align") if isinstance(c, Mapping) else None,
                )
                for c in row
            ]
            for row in spec.get("rows", ())
        ]
        return table(
            rows,
            bordered=spec.get("bordered"),
            striped=spec.get("striped"),
            compact=spec.get("compact"),
            cap=_parse_richtext(spec.get("caption")),
        )
    if kind == "bullet_list":
        items = []
        for item in spec.get("items", ()):
            if isinstance(item, Mapping):
                items.append(
                    list_item(
                        para(_parse_richtext(item.get("text", ""))),
                        has_checkbox=item.get("has_checkbox"),
                        is_checked=item.get("is_checked"),
                    )
                )
            else:
                items.append(list_item(para(_parse_richtext(item))))
        return bullet_list(*items)
    if kind == "ordered_list":
        return ordered_list(
            *[_parse_richtext(i) for i in spec.get("items", ())],
            style=str(spec.get("style", "1")),
            start=int(spec.get("start", 1)),
        )
    if kind == "map":
        cap_obj = caption(_parse_richtext(spec["caption"])) if spec.get("caption") else None
        return map_block(
            float(spec["latitude"]),
            float(spec["longitude"]),
            zoom=spec.get("zoom"),
            width=spec.get("width"),
            height=spec.get("height"),
            cap=cap_obj,
        )
    if kind == "photo":
        cap_obj = caption(_parse_richtext(spec["caption"])) if spec.get("caption") else None
        return photo_block(photo_media(spec["media"], has_spoiler=spec.get("has_spoiler")), cap=cap_obj)
    if kind == "buttons":
        btns = [_parse_button(b) for b in spec.get("buttons", ())]
        return buttons(*btns, align=spec.get("align"))
    raise ValueError(f"Unsupported template block type: {kind!r}")


def from_dict(spec: Mapping[str, Any], *, validate_msg: bool = True) -> types.InputRichMessage:
    """Construct an `InputRichMessage` from a JSON-serializable dict specification."""
    if "html" in spec:
        msg = html_message(str(spec["html"]), rtl=spec.get("rtl"), skip_entity_detection=spec.get("skip_entity_detection"))
    elif "markdown" in spec:
        msg = markdown_message(str(spec["markdown"]), rtl=spec.get("rtl"), skip_entity_detection=spec.get("skip_entity_detection"))
    elif "title" in spec:
        parsed_blocks: list[types.InputRichBlock] = []
        for b in spec.get("blocks", ()):
            res = _parse_block(b)
            parsed_blocks.extend(res if isinstance(res, list) else [res])
        btn_rows = [
            buttons(*[_parse_button(b) for b in row], align=None) if isinstance(row, list) else _parse_block(row)
            for row in spec.get("buttons", ())
        ]
        msg = card(
            _parse_richtext(spec["title"]),
            subtitle=_parse_richtext(spec.get("subtitle")),
            blocks=parsed_blocks,
            buttons_rows=btn_rows,  # type: ignore[arg-type]
            footer_text=_parse_richtext(spec.get("footer")),
            heading_size=int(spec.get("heading_size", 2)),
            show_divider=bool(spec.get("show_divider", True)),
            rtl=spec.get("rtl"),
        )
    else:
        parsed_blocks = []
        for b in spec.get("blocks", ()):
            res = _parse_block(b)
            parsed_blocks.extend(res if isinstance(res, list) else [res])
        msg = message(*parsed_blocks, rtl=spec.get("rtl"), skip_entity_detection=spec.get("skip_entity_detection"))

    return validate(msg) if validate_msg else msg


def render_template(
    spec: Mapping[str, Any] | str,
    context: Mapping[str, Any] | None = None,
    *,
    validate_msg: bool = True,
) -> types.InputRichMessage:
    """Interpolate `{{var}}` placeholders in a dict/JSON template and build an `InputRichMessage`."""
    raw_spec = json.loads(spec) if isinstance(spec, str) else spec
    hydrated = _interpolate_value(raw_spec, context or {})
    return from_dict(hydrated, validate_msg=validate_msg)


def _richtext_to_dict(node: Any) -> Any:
    if node is None or isinstance(node, str):
        return node
    if isinstance(node, list):
        return [_richtext_to_dict(item) for item in node]
    if isinstance(node, types.RichTextBold):
        return {"type": "bold", "text": _richtext_to_dict(node.text)}
    if isinstance(node, types.RichTextItalic):
        return {"type": "italic", "text": _richtext_to_dict(node.text)}
    if isinstance(node, types.RichTextUnderline):
        return {"type": "underline", "text": _richtext_to_dict(node.text)}
    if isinstance(node, types.RichTextStrikethrough):
        return {"type": "strike", "text": _richtext_to_dict(node.text)}
    if isinstance(node, types.RichTextSpoiler):
        return {"type": "spoiler", "text": _richtext_to_dict(node.text)}
    if isinstance(node, types.RichTextCode):
        return {"type": "code", "text": _richtext_to_dict(node.text)}
    if isinstance(node, types.RichTextMarked):
        return {"type": "marked", "text": _richtext_to_dict(node.text)}
    if isinstance(node, types.RichTextSubscript):
        return {"type": "subscript", "text": _richtext_to_dict(node.text)}
    if isinstance(node, types.RichTextSuperscript):
        return {"type": "superscript", "text": _richtext_to_dict(node.text)}
    if isinstance(node, types.RichTextUrl):
        return {"type": "link", "text": _richtext_to_dict(node.text), "url": node.url}
    if isinstance(node, types.RichTextMention):
        return {"type": "mention", "text": _richtext_to_dict(node.text), "username": node.username}
    if isinstance(node, types.RichTextCustomEmoji):
        return {"type": "custom_emoji", "custom_emoji_id": str(node.custom_emoji_id), "alternative_text": node.alternative_text}
    if isinstance(node, types.RichTextHashtag):
        return {"type": "hashtag", "text": _richtext_to_dict(node.text), "hashtag": node.hashtag}
    if isinstance(node, types.RichTextBotCommand):
        return {"type": "bot_command", "text": _richtext_to_dict(node.text), "bot_command": node.bot_command}
    if isinstance(node, types.RichTextPhoneNumber):
        return {"type": "phone_number", "text": _richtext_to_dict(node.text), "phone_number": node.phone_number}
    if isinstance(node, types.RichTextEmailAddress):
        return {"type": "email", "text": _richtext_to_dict(node.text), "email_address": node.email_address}
    if isinstance(node, types.RichTextCashtag):
        return {"type": "cashtag", "text": _richtext_to_dict(node.text), "cashtag": node.cashtag}
    if isinstance(node, types.RichTextBankCardNumber):
        return {"type": "bank_card", "text": _richtext_to_dict(node.text), "bank_card_number": node.bank_card_number}
    if isinstance(node, types.RichTextTonAddress):
        return {"type": "ton_address", "text": _richtext_to_dict(node.text), "address": node.address}
    if isinstance(node, types.RichTextDateTime):
        dt = datetime.now() + node.date if isinstance(node.date, timedelta) else node.date
        return {"type": "date_time", "text": _richtext_to_dict(node.text), "date": dt.isoformat(), "fmt": node.date_time_format}
    if isinstance(node, types.RichTextAnchor):
        return {"type": "anchor_target", "text": _richtext_to_dict(node.text), "name": node.name}
    if isinstance(node, types.RichTextAnchorLink):
        return {"type": "anchor_link", "text": _richtext_to_dict(node.text), "anchor_name": node.anchor_name}
    if isinstance(node, types.RichTextReference):
        return {"type": "footnote_ref", "text": _richtext_to_dict(node.text), "name": node.name}
    if isinstance(node, types.RichTextReferenceLink):
        return {"type": "footnote_link", "text": _richtext_to_dict(node.text), "reference_name": node.reference_name}
    if isinstance(node, types.RichTextButton):
        return {"type": "inline_button", "button": _button_to_dict(node.button)}
    if isinstance(node, types.RichTextMathematicalExpression):
        return {"type": "math_inline", "expression": node.expression}
    return str(node)


def _button_to_dict(b: types.RichMessageButton) -> dict[str, Any]:
    out: dict[str, Any] = {
        "text": _richtext_to_dict(b.text),
        "style": b.style.name.lower() if b.style else "default",
    }
    if b.callback_data is not None:
        out["callback_data"] = b.callback_data.decode("utf-8", "ignore") if isinstance(b.callback_data, bytes) else b.callback_data
    elif b.url is not None:
        out["url"] = b.url
    elif b.web_app is not None:
        out["web_app"] = b.web_app.url
    elif b.switch_inline_query is not None:
        out["switch_inline_query"] = b.switch_inline_query
    elif b.switch_inline_query_current_chat is not None:
        out["switch_inline_query_current_chat"] = b.switch_inline_query_current_chat
    elif b.copy_text is not None:
        out["copy_text"] = b.copy_text.text
    elif b.disabled is not None:
        out["disabled"] = True
    return out


def _block_to_dict(blk: types.InputRichBlock) -> dict[str, Any]:
    if isinstance(blk, types.InputRichBlockParagraph):
        return {"type": "para", "text": _richtext_to_dict(blk.text)}
    if isinstance(blk, types.InputRichBlockSectionHeading):
        return {"type": "heading", "text": _richtext_to_dict(blk.text), "size": blk.size}
    if isinstance(blk, types.InputRichBlockDivider):
        return {"type": "divider"}
    if isinstance(blk, types.InputRichBlockFooter):
        return {"type": "footer", "text": _richtext_to_dict(blk.text)}
    if isinstance(blk, types.InputRichBlockAnchor):
        return {"type": "anchor", "name": blk.name}
    if isinstance(blk, types.InputRichBlockPreformatted):
        return {"type": "preformatted", "text": _richtext_to_dict(blk.text), "language": blk.language}
    if isinstance(blk, types.InputRichBlockMathematicalExpression):
        return {"type": "math_block", "expression": blk.expression}
    if isinstance(blk, types.InputRichBlockPullQuotation):
        return {"type": "pull_quote", "text": _richtext_to_dict(blk.text), "credit": _richtext_to_dict(blk.credit)}
    if isinstance(blk, types.InputRichBlockExpandableBlockQuotation):
        return {"type": "expandable_quote", "text": _richtext_to_dict(blk.text), "credit": _richtext_to_dict(blk.credit)}
    if isinstance(blk, types.InputRichBlockBlockQuotation):
        return {"type": "blockquote", "blocks": [_block_to_dict(b) for b in blk.blocks], "credit": _richtext_to_dict(blk.credit)}
    if isinstance(blk, types.InputRichBlockDetails):
        return {"type": "details", "summary": _richtext_to_dict(blk.summary), "blocks": [_block_to_dict(b) for b in blk.blocks], "is_open": blk.is_open}
    if isinstance(blk, types.InputRichBlockTable):
        return {
            "type": "table",
            "rows": [
                [{"text": _richtext_to_dict(c.text), "is_header": c.is_header, "colspan": c.colspan, "align": c.align} for c in row]
                for row in blk.cells
            ],
            "bordered": blk.is_bordered,
            "striped": blk.is_striped,
            "compact": blk.is_compact,
            "caption": _richtext_to_dict(blk.caption),
        }
    if isinstance(blk, types.InputRichBlockButtons):
        return {"type": "buttons", "buttons": [_button_to_dict(b) for b in blk.buttons], "align": blk.align}
    if isinstance(blk, types.InputRichBlockList):
        ordered_item = next((i for i in blk.items if i.type is not None or i.value is not None), None)
        if ordered_item is not None:
            return {
                "type": "ordered_list",
                "style": ordered_item.type or "1",
                "start": ordered_item.value if ordered_item.value is not None else 1,
                "items": [_richtext_to_dict(getattr(item.blocks[0], "text", "") if item.blocks else "") for item in blk.items],
            }
        return {
            "type": "bullet_list",
            "items": [
                {"text": _richtext_to_dict(getattr(item.blocks[0], "text", "") if item.blocks else ""), "has_checkbox": item.has_checkbox, "is_checked": item.is_checked}
                for item in blk.items
            ],
        }
    if isinstance(blk, types.InputRichBlockMap):
        return {
            "type": "map",
            "latitude": blk.location.latitude,
            "longitude": blk.location.longitude,
            "zoom": blk.zoom,
            "width": blk.width,
            "height": blk.height,
            "caption": _richtext_to_dict(blk.caption.text) if blk.caption else None,
        }
    return {"type": "para", "text": ""}


def to_dict(msg: types.InputRichMessage) -> dict[str, Any]:
    """Serialize an `InputRichMessage` into a JSON-safe dict for DB/file storage."""
    if msg.html:
        return {"html": msg.html, "rtl": msg.is_rtl, "skip_entity_detection": msg.skip_entity_detection}
    if msg.markdown:
        return {"markdown": msg.markdown, "rtl": msg.is_rtl, "skip_entity_detection": msg.skip_entity_detection}
    return {
        "blocks": [_block_to_dict(b) for b in (msg.blocks or ())],
        "rtl": msg.is_rtl,
        "skip_entity_detection": msg.skip_entity_detection,
    }
