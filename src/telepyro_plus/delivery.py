"""Safe send, edit, reply, answer, and streaming draft wrappers for Kurigram."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
import inspect
import secrets
import time
from typing import Any, Literal

from pyrogram import enums, errors, types

from .builders import (
    details,
    divider,
    expandable_quote,
    get_attached_markup,
    heading,
    message as build_message,
    para,
    patch_kurigram,
    reply_keyboard,
    text as build_text,
    thinking,
    to_inline_keyboard,
)
from .fallback import flatten_message, flatten_to_entities, split_fallback_text, to_caption


def _safe_chat_id(chat_id: int | str) -> int | str:
    """Convert numeric chat_id strings (e.g. `'-1001234567890'`) to `int` so
    Kurigram's `resolve_peer()` doesn't mistake them for phone numbers."""
    if isinstance(chat_id, str):
        stripped = chat_id.strip()
        digits = stripped[1:] if stripped.startswith("-") else stripped
        if digits.isdigit():
            return int(stripped)
    return chat_id


async def is_bot_client(client) -> bool:
    """Return True if `client` is logged in as a bot account."""
    try:
        if getattr(client, "me", None) is None:
            await client.get_me()
        return bool(client.me and client.me.is_bot)
    except Exception:
        return False


async def get_effects(client) -> list[types.AvailableEffect]:
    """Safely fetch available Telegram message effects (`effect_id` for `send()`)."""
    try:
        if hasattr(client, "get_available_effects"):
            return list(await client.get_available_effects())
    except Exception:
        return []
    return []


def _merge_inline_markups(primary, secondary):
    if primary is None:
        return secondary
    if secondary is None:
        return primary
    if isinstance(primary, types.InlineKeyboardMarkup) and isinstance(secondary, types.InlineKeyboardMarkup):
        return types.InlineKeyboardMarkup([*primary.inline_keyboard, *secondary.inline_keyboard])
    return secondary


def _resolve_msg_markup(msg: "types.InputRichMessage", explicit_markup):
    return explicit_markup if explicit_markup is not None else get_attached_markup(msg)


def _assert_no_invoice_only_buttons(reply_markup) -> None:
    if isinstance(reply_markup, types.InlineKeyboardMarkup):
        for row in reply_markup.inline_keyboard:
            for b in row:
                if getattr(b, "pay", None):
                    raise ValueError(
                        "InlineKeyboardButton(pay=True) can only be used as the first button "
                        "in the first row of Client.send_invoice(), not regular send/edit/media methods."
                    )


def _build_fallback_kwargs(
    msg: "types.InputRichMessage",
    *,
    fallback_text: str | None,
    reply_markup,
) -> tuple[str, dict[str, Any]]:
    """Prepare `(text, extra_kwargs)` for non-rich `send_message`/`edit_message_text`."""
    resolved_markup = _resolve_msg_markup(msg, reply_markup)
    if fallback_text is not None:
        return fallback_text, {"reply_markup": resolved_markup}

    if msg.markdown:
        return msg.markdown[:4096], {
            "parse_mode": enums.ParseMode.MARKDOWN,
            "reply_markup": resolved_markup,
        }

    if resolved_markup is None or isinstance(resolved_markup, types.InlineKeyboardMarkup):
        compiled = flatten_to_entities(msg, include_buttons=True)
        final_markup = _merge_inline_markups(compiled.reply_markup, resolved_markup)
    else:
        compiled = flatten_to_entities(msg, include_buttons=False)
        final_markup = resolved_markup

    extra: dict[str, Any] = {
        "reply_markup": final_markup,
    }
    if compiled.entities:
        extra["entities"] = compiled.entities
    else:
        extra["parse_mode"] = enums.ParseMode.DISABLED
    return compiled.text, extra


def _coerce_reply_markup(reply_markup):
    """Normalize TelePyro+ button blocks or keyboards into a safe Telegram reply_markup."""
    if reply_markup is None:
        return None
    if isinstance(
        reply_markup,
        (
            types.InlineKeyboardMarkup,
            types.InputRichMessage,
            types.InputRichBlockButtons,
            types.RichMessageButton,
            types.InlineKeyboardButton,
            list,
            tuple,
        ),
    ):
        coerced = to_inline_keyboard(reply_markup)
        _assert_no_invoice_only_buttons(coerced)
        return coerced
    if isinstance(reply_markup, types.ReplyKeyboardMarkup):
        has_link = any(
            isinstance(cell, types.KeyboardButton) and cell.style == enums.ButtonStyle.LINK
            for row in reply_markup.keyboard
            for cell in row
        )
        if not has_link:
            return reply_markup
        return reply_keyboard(
            *reply_markup.keyboard,
            resize_keyboard=bool(reply_markup.resize_keyboard) if reply_markup.resize_keyboard is not None else True,
            is_persistent=reply_markup.is_persistent,
            one_time_keyboard=reply_markup.one_time_keyboard,
            selective=reply_markup.selective,
            placeholder=reply_markup.placeholder,
            force_reply=reply_markup.force_reply,
        )
    return reply_markup


def _filter_supported_kwargs(fn, kwargs: dict[str, Any]) -> dict[str, Any]:
    """Pass optional arguments only when the target method accepts them (supports fakes/mocks)."""
    clean = {k: v for k, v in kwargs.items() if v is not None}
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return clean
    if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()):
        return clean
    return {k: v for k, v in clean.items() if k in sig.parameters}


async def send(
    client,
    chat_id: int | str,
    msg: "types.InputRichMessage",
    *,
    fallback_text: str | None = None,
    is_bot: bool | None = None,
    reply_markup=None,
    disable_notification: bool | None = None,
    reply_parameters=None,
    effect_id: int | None = None,
    message_thread_id: int | None = None,
    direct_messages_topic_id: int | None = None,
    ephemeral_message_parameters=None,
    protect_content: bool | None = None,
    business_connection_id: str | None = None,
    allow_paid_broadcast: bool | None = None,
    suggested_post_parameters=None,
    schedule_date=None,
    split_on_fallback: bool = False,
    **extra_kw,
):
    """Send a rich message, degrading cleanly to entity-formatted text + inline
    buttons when `client` is a user account (or when `schedule_date` is set, since
    Kurigram's `send_rich_message` does not support scheduled sends), and fixing
    numeric-string `chat_id`.
    """
    patch_kurigram()
    cid = _safe_chat_id(chat_id)
    bot = is_bot if is_bot is not None else await is_bot_client(client)
    safe_markup = _coerce_reply_markup(_resolve_msg_markup(msg, reply_markup))
    if bot and schedule_date is None:
        opts = _filter_supported_kwargs(
            client.send_rich_message,
            {
                **extra_kw,
                "reply_markup": safe_markup,
                "disable_notification": disable_notification,
                "reply_parameters": reply_parameters,
                "effect_id": effect_id,
                "message_thread_id": message_thread_id,
                "direct_messages_topic_id": direct_messages_topic_id,
                "ephemeral_message_parameters": ephemeral_message_parameters,
                "protect_content": protect_content,
                "business_connection_id": business_connection_id,
                "allow_paid_broadcast": allow_paid_broadcast,
                "suggested_post_parameters": suggested_post_parameters,
            },
        )
        return await client.send_rich_message(cid, rich_message=msg, **opts)

    if split_on_fallback and fallback_text is None:
        raw_text = flatten_message(msg)
        chunks = split_fallback_text(raw_text)
        if len(chunks) > 1:
            last_sent = None
            compiled_markup = flatten_to_entities(
                msg,
                include_buttons=(safe_markup is None or isinstance(safe_markup, types.InlineKeyboardMarkup)),
            ).reply_markup
            final_markup = _merge_inline_markups(compiled_markup, safe_markup)
            for idx, chunk in enumerate(chunks):
                chunk_kw = _filter_supported_kwargs(
                    client.send_message,
                    {
                        **extra_kw,
                        "parse_mode": enums.ParseMode.MARKDOWN if msg.markdown else enums.ParseMode.DISABLED,
                        "reply_markup": final_markup if idx == len(chunks) - 1 else None,
                        "disable_notification": disable_notification,
                        "reply_parameters": reply_parameters if idx == 0 else None,
                        "effect_id": effect_id if idx == len(chunks) - 1 else None,
                        "message_thread_id": message_thread_id,
                        "direct_messages_topic_id": direct_messages_topic_id,
                        "ephemeral_message_parameters": ephemeral_message_parameters,
                        "protect_content": protect_content,
                        "business_connection_id": business_connection_id,
                        "allow_paid_broadcast": allow_paid_broadcast,
                        "suggested_post_parameters": suggested_post_parameters,
                        "schedule_date": schedule_date,
                    },
                )
                last_sent = await client.send_message(cid, chunk, **chunk_kw)
            return last_sent

    text_out, fb_extra = _build_fallback_kwargs(msg, fallback_text=fallback_text, reply_markup=safe_markup)
    opts = _filter_supported_kwargs(
        client.send_message,
        {
            **extra_kw,
            **fb_extra,
            "disable_notification": disable_notification,
            "reply_parameters": reply_parameters,
            "effect_id": effect_id,
            "message_thread_id": message_thread_id,
            "direct_messages_topic_id": direct_messages_topic_id,
            "ephemeral_message_parameters": ephemeral_message_parameters,
            "protect_content": protect_content,
            "business_connection_id": business_connection_id,
            "allow_paid_broadcast": allow_paid_broadcast,
            "suggested_post_parameters": suggested_post_parameters,
            "schedule_date": schedule_date,
        },
    )
    return await client.send_message(cid, text_out, **opts)


def _resolve_edit_target(
    client_or_target,
    chat_id_or_msg=None,
    message_id: int | None = None,
    msg: "types.InputRichMessage | None" = None,
) -> tuple[Any, int | str, int, types.InputRichMessage]:
    """Allow both `edit(client, chat_id, msg_id, rich_msg)` and `edit(cq_or_msg, rich_msg)`."""
    if isinstance(client_or_target, types.CallbackQuery):
        if client_or_target.message is None:
            raise ValueError("CallbackQuery has no attached message to edit")
        if not isinstance(chat_id_or_msg, types.InputRichMessage):
            raise TypeError("Expected InputRichMessage as second argument when editing a CallbackQuery")
        target_msg = client_or_target.message
        return target_msg._client, target_msg.chat.id, target_msg.id, chat_id_or_msg

    if isinstance(client_or_target, types.Message):
        if not isinstance(chat_id_or_msg, types.InputRichMessage):
            raise TypeError("Expected InputRichMessage as second argument when editing a Message")
        return client_or_target._client, client_or_target.chat.id, client_or_target.id, chat_id_or_msg

    if chat_id_or_msg is None or message_id is None or msg is None:
        raise TypeError("edit() requires (client, chat_id, message_id, msg) or (CallbackQuery|Message, msg)")
    return client_or_target, _safe_chat_id(chat_id_or_msg), message_id, msg


async def edit(
    client_or_target,
    chat_id_or_msg=None,
    message_id: int | None = None,
    msg: "types.InputRichMessage | None" = None,
    *,
    fallback_text: str | None = None,
    is_bot: bool | None = None,
    reply_markup=None,
    link_preview_options=None,
    schedule_date=None,
    business_connection_id: str | None = None,
    show_caption_above_media: bool | None = None,
    disable_web_page_preview: bool | None = None,
    suppress_not_modified: bool = False,
    **extra_kw,
):
    """Edit an existing message in place.

    Supports both `edit(client, chat_id, message_id, msg)` and shorthand
    `edit(callback_query, msg)` / `edit(sent_message, msg)`.
    """
    patch_kurigram()
    client, cid, mid, rich_msg = _resolve_edit_target(client_or_target, chat_id_or_msg, message_id, msg)
    bot = is_bot if is_bot is not None else await is_bot_client(client)
    safe_markup = _coerce_reply_markup(_resolve_msg_markup(rich_msg, reply_markup))

    try:
        if bot:
            opts = _filter_supported_kwargs(
                client.edit_message_text,
                {
                    **extra_kw,
                    "reply_markup": safe_markup,
                    "link_preview_options": link_preview_options,
                    "schedule_date": schedule_date,
                    "business_connection_id": business_connection_id,
                    "show_caption_above_media": show_caption_above_media,
                    "disable_web_page_preview": disable_web_page_preview,
                },
            )
            return await client.edit_message_text(cid, mid, rich_message=rich_msg, **opts)

        text_out, fb_extra = _build_fallback_kwargs(rich_msg, fallback_text=fallback_text, reply_markup=safe_markup)
        opts = _filter_supported_kwargs(
            client.edit_message_text,
            {
                **extra_kw,
                **fb_extra,
                "link_preview_options": link_preview_options,
                "schedule_date": schedule_date,
                "business_connection_id": business_connection_id,
                "show_caption_above_media": show_caption_above_media,
                "disable_web_page_preview": disable_web_page_preview,
            },
        )
        return await client.edit_message_text(cid, mid, text_out, **opts)
    except errors.MessageNotModified:
        if suppress_not_modified:
            return None
        raise


async def safe_edit(
    client_or_target,
    chat_id_or_msg=None,
    message_id: int | None = None,
    msg: "types.InputRichMessage | None" = None,
    *,
    max_flood_wait: float = 10.0,
    **kw,
):
    """Edit safely: ignores `MessageNotModified` and retries short `FloodWait`s."""
    kw.setdefault("suppress_not_modified", True)
    flood_types = tuple(
        cls for cls in (getattr(errors, "FloodWait", None), getattr(errors, "FloodPremiumWait", None)) if cls is not None
    )
    try:
        return await edit(client_or_target, chat_id_or_msg, message_id, msg, **kw)
    except flood_types as exc:
        delay = float(getattr(exc, "value", 0) or 0)
        if 0 < delay <= max_flood_wait:
            await asyncio.sleep(delay)
            return await edit(client_or_target, chat_id_or_msg, message_id, msg, **kw)
        raise


async def reply(
    message_obj: "types.Message",
    msg: "types.InputRichMessage",
    *,
    fallback_text: str | None = None,
    is_bot: bool | None = None,
    reply_markup=None,
    disable_notification: bool | None = None,
    protect_content: bool | None = None,
    allow_paid_broadcast: bool | None = None,
    effect_id: int | None = None,
    suggested_post_parameters=None,
    **extra_kw,
):
    """Reply to an incoming `Message`, using its own client automatically."""
    patch_kurigram()
    client = message_obj._client
    bot = is_bot if is_bot is not None else await is_bot_client(client)
    safe_markup = _coerce_reply_markup(_resolve_msg_markup(msg, reply_markup))
    if bot:
        opts = _filter_supported_kwargs(
            message_obj.reply_rich,
            {
                **extra_kw,
                "reply_markup": safe_markup,
                "disable_notification": disable_notification,
                "protect_content": protect_content,
                "allow_paid_broadcast": allow_paid_broadcast,
                "effect_id": effect_id,
                "suggested_post_parameters": suggested_post_parameters,
            },
        )
        return await message_obj.reply_rich(rich_message=msg, **opts)

    text_out, fb_extra = _build_fallback_kwargs(msg, fallback_text=fallback_text, reply_markup=safe_markup)
    opts = _filter_supported_kwargs(
        message_obj.reply_text,
        {
            **extra_kw,
            **fb_extra,
            "disable_notification": disable_notification,
            "protect_content": protect_content,
            "allow_paid_broadcast": allow_paid_broadcast,
            "effect_id": effect_id,
            "suggested_post_parameters": suggested_post_parameters,
        },
    )
    return await message_obj.reply_text(text_out, **opts)


async def answer(
    message_obj: "types.Message",
    msg: "types.InputRichMessage",
    *,
    fallback_text: str | None = None,
    is_bot: bool | None = None,
    reply_markup=None,
    disable_notification: bool | None = None,
    protect_content: bool | None = None,
    allow_paid_broadcast: bool | None = None,
    effect_id: int | None = None,
    reply_parameters=None,
    suggested_post_parameters=None,
    **extra_kw,
):
    """Send in the same chat/topic/business connection without quoting `message_obj`."""
    patch_kurigram()
    client = message_obj._client
    bot = is_bot if is_bot is not None else await is_bot_client(client)
    safe_markup = _coerce_reply_markup(_resolve_msg_markup(msg, reply_markup))
    if bot and hasattr(message_obj, "answer_rich"):
        opts = _filter_supported_kwargs(
            message_obj.answer_rich,
            {
                **extra_kw,
                "reply_markup": safe_markup,
                "disable_notification": disable_notification,
                "protect_content": protect_content,
                "allow_paid_broadcast": allow_paid_broadcast,
                "effect_id": effect_id,
                "reply_parameters": reply_parameters,
                "suggested_post_parameters": suggested_post_parameters,
            },
        )
        return await message_obj.answer_rich(rich_message=msg, **opts)

    fallback_opts = {
        "message_thread_id": getattr(message_obj, "message_thread_id", None),
        "direct_messages_topic_id": getattr(message_obj, "direct_messages_topic_id", None),
        "business_connection_id": getattr(message_obj, "business_connection_id", None),
        **extra_kw,
    }
    return await send(
        client,
        message_obj.chat.id,
        msg,
        fallback_text=fallback_text,
        is_bot=bot,
        reply_markup=safe_markup,
        disable_notification=disable_notification,
        reply_parameters=reply_parameters,
        effect_id=effect_id,
        protect_content=protect_content,
        allow_paid_broadcast=allow_paid_broadcast,
        suggested_post_parameters=suggested_post_parameters,
        **fallback_opts,
    )


async def quick(client, chat_id: int | str, plain_text: str, **kw):
    """One-line shortcut for a single-paragraph message."""
    return await send(client, chat_id, build_text(plain_text), fallback_text=plain_text, **kw)


async def quick_edit(client_or_target, chat_id_or_text=None, message_id: int | None = None, plain_text: str | None = None, **kw):
    """One-line shortcut for editing a message with plain text."""
    if isinstance(client_or_target, (types.CallbackQuery, types.Message)):
        if not isinstance(chat_id_or_text, str):
            raise TypeError("quick_edit(CallbackQuery|Message, plain_text) expects a string as second argument")
        return await edit(
            client_or_target,
            build_text(chat_id_or_text),
            fallback_text=chat_id_or_text,
            **kw,
        )
    if plain_text is None or message_id is None:
        raise TypeError("quick_edit() requires (client, chat_id, message_id, plain_text) or (CallbackQuery|Message, plain_text)")
    return await edit(client_or_target, chat_id_or_text, message_id, build_text(plain_text), fallback_text=plain_text, **kw)


_UNSET = object()


def _resolve_markup_target(
    client_or_target,
    chat_id_or_markup=_UNSET,
    message_id: int | None = None,
    markup=_UNSET,
) -> tuple[Any, int | str, int, Any]:
    if isinstance(client_or_target, types.CallbackQuery):
        if client_or_target.message is None:
            raise ValueError("CallbackQuery has no attached message")
        target_msg = client_or_target.message
        payload = None if chat_id_or_markup is _UNSET else chat_id_or_markup
        return target_msg._client, target_msg.chat.id, target_msg.id, payload

    if isinstance(client_or_target, types.Message):
        payload = None if chat_id_or_markup is _UNSET else chat_id_or_markup
        return client_or_target._client, client_or_target.chat.id, client_or_target.id, payload

    if chat_id_or_markup is _UNSET or message_id is None:
        raise TypeError(
            "edit_markup() requires (client, chat_id, message_id, markup) or (CallbackQuery|Message, markup)"
        )
    payload = None if markup is _UNSET else markup
    return client_or_target, _safe_chat_id(chat_id_or_markup), message_id, payload


async def edit_markup(
    client_or_target,
    chat_id_or_markup=_UNSET,
    message_id: int | None = None,
    markup=_UNSET,
    *,
    schedule_date=None,
    suppress_not_modified: bool = True,
    **extra_kw,
):
    """Update only a message's inline keyboard (`edit_message_reply_markup`).

    Accepts `InlineKeyboardMarkup`, `tp.buttons(...)`, `tp.button_grid(...)`,
    an `InputRichMessage` (extracting its buttons), or `None` to remove buttons,
    and automatically converts `Style.LINK` -> `Style.DEFAULT`.
    """
    patch_kurigram()
    client, cid, mid, payload = _resolve_markup_target(client_or_target, chat_id_or_markup, message_id, markup)
    inline_kb = to_inline_keyboard(payload) if payload is not None else None
    _assert_no_invoice_only_buttons(inline_kb)
    kw: dict[str, Any] = {k: v for k, v in extra_kw.items() if v is not None}
    kw["reply_markup"] = inline_kb
    if schedule_date is not None:
        kw["schedule_date"] = schedule_date

    # Note Kurigram omits None inside _filter_supported_kwargs; pass reply_markup=None explicitly to clear keyboards.
    try:
        sig = inspect.signature(client.edit_message_reply_markup)
    except (TypeError, ValueError):
        sig = None
    if sig is not None and not any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()):
        kw = {k: v for k, v in kw.items() if k in sig.parameters}

    try:
        return await client.edit_message_reply_markup(cid, mid, **kw)
    except errors.MessageNotModified:
        if suppress_not_modified:
            return None
        raise


def _prepare_media_call_kwargs(
    target_method,
    *,
    caption_or_msg=None,
    caption: str | None = None,
    parse_mode: enums.ParseMode | None = None,
    caption_entities: list[types.MessageEntity] | None = None,
    reply_markup: Any = _UNSET,
    include_rich_buttons: bool = True,
    preserve_unset_markup: bool = False,
    common_kwargs: dict[str, Any],
    extra_kw: dict[str, Any],
) -> dict[str, Any]:
    raw_kwargs: dict[str, Any] = {**extra_kw, **common_kwargs}

    if isinstance(caption_or_msg, types.InputRichMessage):
        attached = get_attached_markup(caption_or_msg)
        explicit_markup_passed = reply_markup is not _UNSET and reply_markup is not None
        compiled = to_caption(
            caption_or_msg,
            include_buttons=(include_rich_buttons and not explicit_markup_passed),
        )
        if caption is None and compiled.text:
            raw_kwargs["caption"] = compiled.text
            if caption_entities is None:
                if compiled.entities:
                    raw_kwargs["caption_entities"] = compiled.entities
                elif parse_mode is None:
                    raw_kwargs["parse_mode"] = enums.ParseMode.DISABLED
        merged = (
            _merge_inline_markups(compiled.reply_markup, attached)
            if (include_rich_buttons and not explicit_markup_passed)
            else None
        )
        if (reply_markup is _UNSET or reply_markup is None) and merged is not None:
            raw_kwargs["reply_markup"] = merged
    elif caption_or_msg is not None and caption is None:
        raw_kwargs["caption"] = caption_or_msg

    if caption is not None:
        raw_kwargs["caption"] = caption
    if parse_mode is not None:
        raw_kwargs["parse_mode"] = parse_mode
    if caption_entities is not None:
        raw_kwargs["caption_entities"] = caption_entities

    filtered = _filter_supported_kwargs(target_method, raw_kwargs)

    if reply_markup is _UNSET:
        if not preserve_unset_markup and "reply_markup" in filtered:
            filtered["reply_markup"] = _coerce_reply_markup(filtered["reply_markup"])
    elif reply_markup is None:
        if preserve_unset_markup:
            filtered["reply_markup"] = None
    else:
        filtered["reply_markup"] = _coerce_reply_markup(reply_markup)

    return filtered


async def _send_media_common(
    client,
    method_name: str,
    chat_id: int | str,
    media_kwarg_name: str,
    media_value,
    caption_or_msg=None,
    *,
    caption: str | None = None,
    parse_mode: enums.ParseMode | None = None,
    caption_entities: list[types.MessageEntity] | None = None,
    reply_markup=None,
    is_bot: bool | None = None,
    common_kwargs: dict[str, Any],
    extra_kw: dict[str, Any],
):
    patch_kurigram()
    cid = _safe_chat_id(chat_id)
    bot = is_bot if is_bot is not None else await is_bot_client(client)
    target_method = getattr(client, method_name)
    kw = _prepare_media_call_kwargs(
        target_method,
        caption_or_msg=caption_or_msg,
        caption=caption,
        parse_mode=parse_mode,
        caption_entities=caption_entities,
        reply_markup=reply_markup if reply_markup is not None else _UNSET,
        include_rich_buttons=bot,
        preserve_unset_markup=False,
        common_kwargs=common_kwargs,
        extra_kw=extra_kw,
    )
    return await target_method(cid, **{media_kwarg_name: media_value}, **kw)


async def send_photo(
    client,
    chat_id: int | str,
    photo,
    caption_or_msg=None,
    *,
    caption: str | None = None,
    parse_mode: enums.ParseMode | None = None,
    caption_entities: list[types.MessageEntity] | None = None,
    reply_markup=None,
    is_bot: bool | None = None,
    has_spoiler: bool | None = None,
    ttl_seconds: int | None = None,
    disable_notification: bool | None = None,
    message_thread_id: int | None = None,
    direct_messages_topic_id: int | None = None,
    ephemeral_message_parameters=None,
    effect_id: int | None = None,
    show_caption_above_media: bool | None = None,
    reply_parameters=None,
    schedule_date=None,
    protect_content: bool | None = None,
    view_once: bool | None = None,
    business_connection_id: str | None = None,
    allow_paid_broadcast: bool | None = None,
    suggested_post_parameters=None,
    **extra_kw,
):
    """Send a photo accepting an `InputRichMessage` as caption + colored inline buttons."""
    return await _send_media_common(
        client,
        "send_photo",
        chat_id,
        "photo",
        photo,
        caption_or_msg,
        caption=caption,
        parse_mode=parse_mode,
        caption_entities=caption_entities,
        reply_markup=reply_markup,
        is_bot=is_bot,
        common_kwargs={
            "has_spoiler": has_spoiler,
            "ttl_seconds": ttl_seconds,
            "disable_notification": disable_notification,
            "message_thread_id": message_thread_id,
            "direct_messages_topic_id": direct_messages_topic_id,
            "ephemeral_message_parameters": ephemeral_message_parameters,
            "effect_id": effect_id,
            "show_caption_above_media": show_caption_above_media,
            "reply_parameters": reply_parameters,
            "schedule_date": schedule_date,
            "protect_content": protect_content,
            "view_once": view_once,
            "business_connection_id": business_connection_id,
            "allow_paid_broadcast": allow_paid_broadcast,
            "suggested_post_parameters": suggested_post_parameters,
        },
        extra_kw=extra_kw,
    )


async def send_document(
    client,
    chat_id: int | str,
    document,
    caption_or_msg=None,
    *,
    caption: str | None = None,
    parse_mode: enums.ParseMode | None = None,
    caption_entities: list[types.MessageEntity] | None = None,
    reply_markup=None,
    is_bot: bool | None = None,
    thumb=None,
    file_name: str | None = None,
    force_document: bool | None = None,
    disable_notification: bool | None = None,
    message_thread_id: int | None = None,
    direct_messages_topic_id: int | None = None,
    ephemeral_message_parameters=None,
    effect_id: int | None = None,
    reply_parameters=None,
    schedule_date=None,
    protect_content: bool | None = None,
    business_connection_id: str | None = None,
    allow_paid_broadcast: bool | None = None,
    suggested_post_parameters=None,
    **extra_kw,
):
    """Send a document accepting an `InputRichMessage` as caption + colored inline buttons."""
    return await _send_media_common(
        client,
        "send_document",
        chat_id,
        "document",
        document,
        caption_or_msg,
        caption=caption,
        parse_mode=parse_mode,
        caption_entities=caption_entities,
        reply_markup=reply_markup,
        is_bot=is_bot,
        common_kwargs={
            "thumb": thumb,
            "file_name": file_name,
            "force_document": force_document,
            "disable_notification": disable_notification,
            "message_thread_id": message_thread_id,
            "direct_messages_topic_id": direct_messages_topic_id,
            "ephemeral_message_parameters": ephemeral_message_parameters,
            "effect_id": effect_id,
            "reply_parameters": reply_parameters,
            "schedule_date": schedule_date,
            "protect_content": protect_content,
            "business_connection_id": business_connection_id,
            "allow_paid_broadcast": allow_paid_broadcast,
            "suggested_post_parameters": suggested_post_parameters,
        },
        extra_kw=extra_kw,
    )


async def send_video(
    client,
    chat_id: int | str,
    video,
    caption_or_msg=None,
    *,
    caption: str | None = None,
    parse_mode: enums.ParseMode | None = None,
    caption_entities: list[types.MessageEntity] | None = None,
    reply_markup=None,
    is_bot: bool | None = None,
    has_spoiler: bool | None = None,
    ttl_seconds: int | None = None,
    view_once: bool | None = None,
    duration: int = 0,
    width: int = 0,
    height: int = 0,
    thumb=None,
    file_name: str | None = None,
    supports_streaming: bool = True,
    disable_notification: bool | None = None,
    message_thread_id: int | None = None,
    direct_messages_topic_id: int | None = None,
    ephemeral_message_parameters=None,
    effect_id: int | None = None,
    show_caption_above_media: bool | None = None,
    reply_parameters=None,
    schedule_date=None,
    protect_content: bool | None = None,
    business_connection_id: str | None = None,
    allow_paid_broadcast: bool | None = None,
    suggested_post_parameters=None,
    **extra_kw,
):
    """Send a video accepting an `InputRichMessage` as caption + colored inline buttons."""
    return await _send_media_common(
        client,
        "send_video",
        chat_id,
        "video",
        video,
        caption_or_msg,
        caption=caption,
        parse_mode=parse_mode,
        caption_entities=caption_entities,
        reply_markup=reply_markup,
        is_bot=is_bot,
        common_kwargs={
            "has_spoiler": has_spoiler,
            "ttl_seconds": ttl_seconds,
            "view_once": view_once,
            "duration": duration,
            "width": width,
            "height": height,
            "thumb": thumb,
            "file_name": file_name,
            "supports_streaming": supports_streaming,
            "disable_notification": disable_notification,
            "message_thread_id": message_thread_id,
            "direct_messages_topic_id": direct_messages_topic_id,
            "ephemeral_message_parameters": ephemeral_message_parameters,
            "effect_id": effect_id,
            "show_caption_above_media": show_caption_above_media,
            "reply_parameters": reply_parameters,
            "schedule_date": schedule_date,
            "protect_content": protect_content,
            "business_connection_id": business_connection_id,
            "allow_paid_broadcast": allow_paid_broadcast,
            "suggested_post_parameters": suggested_post_parameters,
        },
        extra_kw=extra_kw,
    )


async def copy_message(
    client,
    chat_id: int | str,
    from_chat_id: int | str,
    message_id: int,
    caption_or_msg=None,
    *,
    caption: str | None = None,
    parse_mode: enums.ParseMode | None = None,
    caption_entities: list[types.MessageEntity] | None = None,
    reply_markup=_UNSET,
    is_bot: bool | None = None,
    disable_notification: bool | None = None,
    message_thread_id: int | None = None,
    reply_parameters=None,
    schedule_date=None,
    protect_content: bool | None = None,
    has_spoiler: bool | None = None,
    show_caption_above_media: bool | None = None,
    business_connection_id: str | None = None,
    allow_paid_broadcast: bool | None = None,
    **extra_kw,
):
    """Copy a message with numeric-string peer safety and optional TelePyro+ caption/buttons."""
    patch_kurigram()
    cid = _safe_chat_id(chat_id)
    src_cid = _safe_chat_id(from_chat_id)
    bot = is_bot if is_bot is not None else await is_bot_client(client)
    kw = _prepare_media_call_kwargs(
        client.copy_message,
        caption_or_msg=caption_or_msg,
        caption=caption,
        parse_mode=parse_mode,
        caption_entities=caption_entities,
        reply_markup=reply_markup,
        include_rich_buttons=bot,
        preserve_unset_markup=True,
        common_kwargs={
            "disable_notification": disable_notification,
            "message_thread_id": message_thread_id,
            "reply_parameters": reply_parameters,
            "schedule_date": schedule_date,
            "protect_content": protect_content,
            "has_spoiler": has_spoiler,
            "show_caption_above_media": show_caption_above_media,
            "business_connection_id": business_connection_id,
            "allow_paid_broadcast": allow_paid_broadcast,
        },
        extra_kw=extra_kw,
    )
    return await client.copy_message(cid, src_cid, message_id, **kw)


_TEMP_TASKS: set[asyncio.Task] = set()


@dataclass
class TempMessageHandle:
    """Handle returned by `send_temp()` to wait on or cancel auto-expiration."""

    message: Any
    task: asyncio.Task

    def cancel(self) -> bool:
        return self.task.cancel()

    async def wait(self) -> None:
        await self.task


async def send_temp(
    client,
    chat_id: int | str,
    msg: "types.InputRichMessage",
    *,
    ttl: float = 30.0,
    on_expire: Literal["edit", "delete"] = "edit",
    expired_msg: "types.InputRichMessage | None" = None,
    is_bot: bool | None = None,
    **send_kw,
) -> TempMessageHandle:
    """Send a rich message that automatically edits or deletes after `ttl` seconds."""
    cid = _safe_chat_id(chat_id)
    bot = is_bot if is_bot is not None else await is_bot_client(client)
    sent = await send(client, cid, msg, is_bot=bot, **send_kw)

    async def _expire_later() -> None:
        await asyncio.sleep(max(0.0, ttl))
        if sent is None or getattr(sent, "id", None) is None:
            return
        try:
            if on_expire == "delete":
                await client.delete_messages(cid, sent.id)
            else:
                replacement = expired_msg or build_message(
                    heading("⏱ Expired", size=3),
                    divider(),
                    para("This temporary message has expired."),
                )
                await safe_edit(client, cid, sent.id, replacement, is_bot=bot)
        except Exception:
            return

    task = asyncio.create_task(_expire_later())
    _TEMP_TASKS.add(task)
    task.add_done_callback(_TEMP_TASKS.discard)
    return TempMessageHandle(message=sent, task=task)


class DraftStream:
    """Async streaming rich-message draft session (`send_rich_message_draft` + finalize).

    Uses Kurigram's animated ephemeral drafts for bot clients (with optional
    `thinking(...)` chain-of-thought block) and degrades gracefully to a
    throttled `send()` + `safe_edit()` flow for user accounts.
    """

    def __init__(
        self,
        client,
        chat_id: int | str,
        *,
        draft_id: int | None = None,
        message_thread_id: int | None = None,
        can_stop: bool | None = None,
        keep_on_stop: bool | None = None,
        min_interval: float = 0.35,
        is_bot: bool | None = None,
        auto_finalize: bool = True,
        keep_thinking: str | bool = False,
        final_blocks: list | None = None,
        final_send_kwargs: dict[str, Any] | None = None,
    ) -> None:
        self.client = client
        self.chat_id = _safe_chat_id(chat_id)
        self.draft_id = draft_id or (secrets.randbits(31) or 1)
        self.message_thread_id = message_thread_id
        self.can_stop = can_stop
        self.keep_on_stop = keep_on_stop
        self.min_interval = min_interval
        self._is_bot = is_bot
        self.auto_finalize = auto_finalize
        self.keep_thinking = keep_thinking
        self.final_blocks = list(final_blocks or [])
        self.final_send_kwargs = dict(final_send_kwargs or {})

        self._thought_text = ""
        self._body_text = ""
        self._last_draft: types.InputRichMessage | None = None
        self._last_sent_at = 0.0
        self._fallback_msg = None
        self.final_message = None
        self._finalized = False

    async def __aenter__(self) -> "DraftStream":
        if self._is_bot is None:
            self._is_bot = await is_bot_client(self.client)
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if exc_type is None and self.auto_finalize and not self._finalized:
            if self._thought_text or self._body_text or self._last_draft is not None:
                await self.finalize()

    def _compose_current(self) -> types.InputRichMessage | None:
        if self._last_draft is not None and not self._thought_text and not self._body_text:
            return self._last_draft
        blocks: list[Any] = []
        if self._thought_text:
            blocks.append(thinking(self._thought_text))
        if self._body_text:
            blocks.append(para(self._body_text))
        if not blocks:
            return None
        return build_message(*blocks)

    async def _push(self, rich_msg: types.InputRichMessage, *, force: bool = False) -> None:
        now = time.monotonic()
        if not force and (now - self._last_sent_at) < self.min_interval:
            return
        self._last_sent_at = now
        if self._is_bot is None:
            self._is_bot = await is_bot_client(self.client)

        if self._is_bot and hasattr(self.client, "send_rich_message_draft"):
            await self.client.send_rich_message_draft(
                self.chat_id,
                draft_id=self.draft_id,
                rich_message=rich_msg,
                message_thread_id=self.message_thread_id,
                can_stop=self.can_stop,
                keep_on_stop=self.keep_on_stop,
            )
            return

        if self._fallback_msg is None:
            self._fallback_msg = await send(
                self.client,
                self.chat_id,
                rich_msg,
                is_bot=False,
                message_thread_id=self.message_thread_id,
            )
        else:
            await safe_edit(
                self.client,
                self.chat_id,
                self._fallback_msg.id,
                rich_msg,
                is_bot=False,
            )

    async def think(self, text_value: str, *, append: bool = False, force: bool = False) -> None:
        self._thought_text = (self._thought_text + text_value) if append else text_value
        composed = self._compose_current()
        if composed is not None:
            self._last_draft = composed
            await self._push(composed, force=force)

    async def set_text(self, text_value: str, *, force: bool = False) -> None:
        self._body_text = text_value
        composed = self._compose_current()
        if composed is not None:
            self._last_draft = composed
            await self._push(composed, force=force)

    async def append(self, chunk: str, *, force: bool = False) -> None:
        await self.set_text(self._body_text + chunk, force=force)

    async def update(self, rich_msg: "types.InputRichMessage", *, force: bool = False) -> None:
        self._thought_text = ""
        self._body_text = ""
        self._last_draft = rich_msg
        await self._push(rich_msg, force=force)

    async def finalize(
        self,
        msg: "types.InputRichMessage | None" = None,
        *,
        extra_blocks: list | None = None,
        **send_kw,
    ):
        """Send the permanent final message (or edit the fallback message)."""
        self._finalized = True
        final_msg = msg
        if final_msg is None:
            blocks: list[Any] = []
            # Telegram only allows InputRichBlockThinking in drafts, not sent messages.
            if self._thought_text and self.keep_thinking:
                if self.keep_thinking == "quote":
                    blocks.append(expandable_quote(self._thought_text, credit="Thought process"))
                else:
                    blocks.append(details("💭 Thought process", para(self._thought_text), is_open=False))
            if self._body_text:
                blocks.append(para(self._body_text))
            blocks.extend(self.final_blocks)
            if extra_blocks:
                blocks.extend(extra_blocks)
            if not blocks and self._last_draft is not None:
                final_msg = self._last_draft
            elif blocks:
                final_msg = build_message(*blocks)
            else:
                return None

        merged_kw = {**self.final_send_kwargs, **send_kw}
        if self.message_thread_id is not None:
            merged_kw.setdefault("message_thread_id", self.message_thread_id)

        if self._fallback_msg is not None and not self._is_bot:
            await safe_edit(
                self.client,
                self.chat_id,
                self._fallback_msg.id,
                final_msg,
                is_bot=False,
                reply_markup=merged_kw.get("reply_markup"),
            )
            self.final_message = self._fallback_msg
            return self.final_message

        self.final_message = await send(
            self.client,
            self.chat_id,
            final_msg,
            is_bot=self._is_bot,
            **merged_kw,
        )
        return self.final_message


def stream(
    client,
    chat_id: int | str,
    *,
    draft_id: int | None = None,
    message_thread_id: int | None = None,
    can_stop: bool | None = None,
    keep_on_stop: bool | None = None,
    min_interval: float = 0.35,
    is_bot: bool | None = None,
    auto_finalize: bool = True,
    keep_thinking: str | bool = False,
    final_blocks: list | None = None,
    **final_send_kwargs,
) -> DraftStream:
    """Create a `DraftStream` async context manager for live-streamed rich drafts."""
    return DraftStream(
        client,
        chat_id,
        draft_id=draft_id,
        message_thread_id=message_thread_id,
        can_stop=can_stop,
        keep_on_stop=keep_on_stop,
        min_interval=min_interval,
        is_bot=is_bot,
        auto_finalize=auto_finalize,
        keep_thinking=keep_thinking,
        final_blocks=final_blocks,
        final_send_kwargs=final_send_kwargs,
    )


def _upgrade_content(
    content: "str | types.InputRichMessage",
    *,
    parse_mode: enums.ParseMode | None,
    reply_markup,
    bot_api_keyboard,
    auto_style: bool,
    single_primary: bool,
    align: str | None,
    title,
    subtitle,
    footer_text,
    user_id_as_url: bool,
) -> "types.InputRichMessage":
    from .compat import upgrade_message

    return upgrade_message(
        content,
        parse_mode=parse_mode,
        reply_markup=reply_markup,
        bot_api_keyboard=bot_api_keyboard,
        auto_style_buttons=auto_style,
        single_primary=single_primary,
        align=align,
        title=title,
        subtitle=subtitle,
        footer_text=footer_text,
        user_id_as_url=user_id_as_url,
    )


async def rich_send(
    client,
    chat_id: int | str,
    content: "str | types.InputRichMessage",
    *,
    parse_mode: enums.ParseMode | None = None,
    reply_markup=None,
    bot_api_keyboard=None,
    auto_style: bool = False,
    single_primary: bool = False,
    align: str | None = None,
    title=None,
    subtitle=None,
    footer_text=None,
    user_id_as_url: bool = False,
    **send_kw,
):
    """Drop-in replacement for `client.send_message(chat_id, html, reply_markup=...)`.

    Automatically parses HTML -> `InputRichBlock`s, converts compatible inline
    buttons (or Bot API `{"inline_keyboard": ...}` dicts) into `tp.buttons()`,
    keeps `user_id`/`requires_password` buttons attached cleanly, and sends via `tp.send()`.
    """
    upgraded = _upgrade_content(
        content,
        parse_mode=parse_mode,
        reply_markup=reply_markup,
        bot_api_keyboard=bot_api_keyboard,
        auto_style=auto_style,
        single_primary=single_primary,
        align=align,
        title=title,
        subtitle=subtitle,
        footer_text=footer_text,
        user_id_as_url=user_id_as_url,
    )
    return await send(client, chat_id, upgraded, **send_kw)


async def rich_edit(
    client_or_target,
    chat_id_or_content=None,
    message_id: int | None = None,
    content: "str | types.InputRichMessage | None" = None,
    *,
    parse_mode: enums.ParseMode | None = None,
    reply_markup=None,
    bot_api_keyboard=None,
    auto_style: bool = False,
    single_primary: bool = False,
    align: str | None = None,
    title=None,
    subtitle=None,
    footer_text=None,
    user_id_as_url: bool = False,
    suppress_not_modified: bool = True,
    max_flood_wait: float = 10.0,
    **edit_kw,
):
    """Drop-in replacement for `q.edit_message_text(...)` / `client.edit_message_text(...)`.

    Upgrades HTML + `InlineKeyboardMarkup` / Bot API dicts into a Rich Card with
    `tp.buttons()` and calls `tp.safe_edit()` cleanly.
    """
    is_target = isinstance(client_or_target, (types.CallbackQuery, types.Message))
    raw_content = chat_id_or_content if is_target else content
    if raw_content is None or (not is_target and (chat_id_or_content is None or message_id is None)):
        raise TypeError("rich_edit() requires (client, chat_id, message_id, content) or (CallbackQuery|Message, content)")

    upgraded = _upgrade_content(
        raw_content,
        parse_mode=parse_mode,
        reply_markup=reply_markup,
        bot_api_keyboard=bot_api_keyboard,
        auto_style=auto_style,
        single_primary=single_primary,
        align=align,
        title=title,
        subtitle=subtitle,
        footer_text=footer_text,
        user_id_as_url=user_id_as_url,
    )
    if is_target:
        return await safe_edit(
            client_or_target,
            upgraded,
            suppress_not_modified=suppress_not_modified,
            max_flood_wait=max_flood_wait,
            **edit_kw,
        )
    return await safe_edit(
        client_or_target,
        chat_id_or_content,
        message_id,
        upgraded,
        suppress_not_modified=suppress_not_modified,
        max_flood_wait=max_flood_wait,
        **edit_kw,
    )


async def rich_reply(
    message_obj: "types.Message",
    content: "str | types.InputRichMessage",
    *,
    parse_mode: enums.ParseMode | None = None,
    reply_markup=None,
    bot_api_keyboard=None,
    auto_style: bool = False,
    single_primary: bool = False,
    align: str | None = None,
    title=None,
    subtitle=None,
    footer_text=None,
    user_id_as_url: bool = False,
    **reply_kw,
):
    """Drop-in replacement for `message.reply_text(html, reply_markup=...)`."""
    upgraded = _upgrade_content(
        content,
        parse_mode=parse_mode,
        reply_markup=reply_markup,
        bot_api_keyboard=bot_api_keyboard,
        auto_style=auto_style,
        single_primary=single_primary,
        align=align,
        title=title,
        subtitle=subtitle,
        footer_text=footer_text,
        user_id_as_url=user_id_as_url,
    )
    return await reply(message_obj, upgraded, **reply_kw)


async def rich_answer(
    message_obj: "types.Message",
    content: "str | types.InputRichMessage",
    *,
    parse_mode: enums.ParseMode | None = None,
    reply_markup=None,
    bot_api_keyboard=None,
    auto_style: bool = False,
    single_primary: bool = False,
    align: str | None = None,
    title=None,
    subtitle=None,
    footer_text=None,
    user_id_as_url: bool = False,
    **answer_kw,
):
    """Drop-in replacement for `message.answer(...)` that upgrades HTML + keyboards to Rich Cards."""
    upgraded = _upgrade_content(
        content,
        parse_mode=parse_mode,
        reply_markup=reply_markup,
        bot_api_keyboard=bot_api_keyboard,
        auto_style=auto_style,
        single_primary=single_primary,
        align=align,
        title=title,
        subtitle=subtitle,
        footer_text=footer_text,
        user_id_as_url=user_id_as_url,
    )
    return await answer(message_obj, upgraded, **answer_kw)
