# Sending, editing, replying — the full reference

This page explains `send()`, `edit()`, `safe_edit()`, `edit_markup()`, `reply()`,
`answer()`, `send_photo()`, `send_document()`, `send_video()`, `copy_message()`,
`quick()`, and `quick_edit()` — what `client` needs to be, what `chat_id`
can be, and exactly what happens for a bot vs. a user account.

## `send()`

```python
async def send(
    client, chat_id, msg,
    *,
    fallback_text=None,
    is_bot=None,
    reply_markup=None,
    disable_notification=None,
    reply_parameters=None,
    effect_id=None,
    message_thread_id=None,
    direct_messages_topic_id=None,
    ephemeral_message_parameters=None,
    protect_content=None,
    business_connection_id=None,
    allow_paid_broadcast=None,
    suggested_post_parameters=None,
    schedule_date=None,
    split_on_fallback=False,
)
```

| Argument | What to pass |
|---|---|
| `client` | A **connected, started** `pyrogram.Client` — either a bot (`Client(..., bot_token="...")`) or a logged-in user session. This is always the client whose identity the message will be sent *as*. In a message handler it's the first argument your handler receives (`async def handler(client, message)`); outside a handler, it's whatever `Client` object you `.start()`ed yourself. |
| `chat_id` | Where to send it. Any of: an `int` chat id (`-1001234567890`, `123456789`), a `str` chat id (`"-1001234567890"` — see the note below), or a `"@username"` string. |
| `msg` | An `InputRichMessage` — the output of `tp.message(...)`, `tp.text(...)`, `tp.html_message(...)`, or `tp.markdown_message(...)`. |
| `fallback_text` | Optional. The plain-text version to send if `client` turns out to be a user account (see [08-plain-text-fallback.md](08-plain-text-fallback.md)). If you don't pass this, TelePyro+ generates one automatically from `msg`'s blocks. Pass your own whenever the auto-generated version wouldn't read well (e.g. a card with a table or a photo — plain-text can't really represent those). |
| `is_bot` | Optional `True`/`False`. Skip this unless you already know whether `client` is a bot and want to avoid the (cheap, cached) check TelePyro+ does internally — useful in a tight loop sending hundreds of messages back to back. |
| `reply_markup` | Optional — pass a classic `InlineKeyboardMarkup`/`ReplyKeyboardMarkup`/etc. if you want a *non-rich* keyboard alongside/instead of button blocks inside `msg` itself. Most of the time you don't need this — put buttons inside the message with `tp.buttons(...)` instead (see [04-buttons-and-callbacks.md](04-buttons-and-callbacks.md)). |
| `disable_notification` | `True` to send silently (no notification sound for the recipient). |
| `reply_parameters` | Optional `types.ReplyParameters` if you're manually constructing a reply-to-message-id relationship outside of using `tp.reply()`. |
| `effect_id` | Optional message effect id (private chats only) — same as kurigram's own `send_rich_message`. |

Returns the sent `Message` object (whether it actually went out as
`send_rich_message` or degraded to `send_message` — see below — the return
type is the same `Message` either way, so your calling code doesn't need
to branch on it).

### What actually happens inside `send()`

1. `chat_id` is passed through `_safe_chat_id()` — if it's a numeric
   string (with or without a leading `-`), it's converted to `int`.
   `"@username"` strings are left untouched. **Why:** kurigram's
   `resolve_peer()` treats any all-digit string as a phone number and
   calls a Telegram method (`contacts.ResolvePhone`) that bot accounts
   cannot call at all — a numeric-string `chat_id` reliably breaks bot
   sends with `[400 BOT_METHOD_INVALID]`, and breaks user-account sends
   too unless that exact string happens to be someone's real phone
   number. See [10-troubleshooting.md](10-troubleshooting.md) for the full
   story — this is a real bug this library exists specifically to prevent.
2. TelePyro+ checks whether `client` is a bot account (`client.me.is_bot`,
   or your `is_bot=` override).
3. **If it's a bot (`schedule_date is None`):** calls `client.send_rich_message(chat_id, rich_message=msg, ...)` —
   your card renders exactly as built, with all its blocks and buttons.
4. **If `schedule_date` is set or `client` is a user account:** kurigram's
   `send_rich_message` does not support `schedule_date`, and Telegram drops
   Rich Messages for user accounts — so TelePyro+ compiles `msg` via
   `flatten_to_entities(msg)` into UTF-16 `MessageEntity` formatting + classic
   `InlineKeyboardMarkup` (coercing `Style.LINK -> Style.DEFAULT`) and sends via
   `client.send_message(...)` (honoring `schedule_date`, `message_thread_id`,
   and optional `split_on_fallback=True` for `> 4096` character texts).

## `edit()`, `safe_edit()`, and `edit_markup()`

```python
# Standard 4-arg form (also supports schedule_date= and reply_markup=tp.buttons(...)):
await tp.edit(client, chat_id, message_id, msg)

# Shorthand — pass a CallbackQuery or Message directly:
await tp.edit(callback_query, msg)
await tp.edit(sent_message, msg)

# Safe edit — suppresses MessageNotModified and retries short FloodWaits:
await tp.safe_edit(callback_query, msg)

# Update only inline buttons (converts tp.buttons / button_grid / Style.LINK safely):
await tp.edit_markup(callback_query, tp.buttons(tp.btn("Done", "done", style=tp.Style.SUCCESS)))
await tp.edit_markup(callback_query, None)  # removes inline keyboard
```

## Media & Copy Wrappers (`send_photo`, `send_document`, `send_video`, `copy_message`)

Pass an `InputRichMessage` directly as caption (`<= 1024` chars via `to_caption()`),
mixing in rich buttons or classic `tp.inline_markup(...)` safely:

```python
await tp.send_photo(client, chat_id, "banner.jpg", tp.card("Order #42", buttons_rows=[tp.buttons(tp.btn("Track", "trk"))]))
await tp.send_document(client, chat_id, "report.pdf", tp.text("Monthly report"))
await tp.send_video(client, chat_id, "clip.mp4", tp.text("Demo clip"), reply_markup=kb)
await tp.copy_message(client, dest_chat_id, src_chat_id, msg_id)  # safe string/int chat_ids + preserves markup when unset
```

## `reply()` and `answer()`

```python
await tp.reply(message, msg)   # quotes/replies to message
await tp.answer(message, msg)  # sends in same chat/topic without quoting
```

## `stream()` — Live Streaming Drafts

Stream ephemeral animated updates (including `thinking(...)`) before finalizing as a permanent message:

```python
async with tp.stream(client, chat_id, can_stop=True) as s:
    await s.think("Analyzing request...")
    await s.append("Here is your answer:\n")
    await s.append("Done!")
```

## `broadcast()` — Rate-Limited Rich Broadcasting

Deliver rich cards (with optional `effect_id` celebration animations and live admin `ProgressCard` updates) while automatically handling `FloodWait` and classifying blocked/deactivated users:

```python
eff = await tp.pick_effect(client, "🎉")
report = await tp.broadcast(
    client,
    user_ids,
    tp.promo_card("Weekend Offer", "50% off today!", new_price=199, old_price=499, coupon="VIP50"),
    admin_chat_id=admin_id,
    effect_id=eff.id if eff else None,
)
await tp.send(client, admin_id, report.to_card())
```

## `quick()` / `quick_edit()`

```python
async def quick(client, chat_id, plain_text, **kw)
async def quick_edit(client, chat_id, message_id, plain_text, **kw)
```

The single-line shortcuts from [02-quickstart.md](02-quickstart.md).
Exactly `send(client, chat_id, tp.text(plain_text), fallback_text=plain_text, **kw)`
(and the `edit()` equivalent) — same `client`/`chat_id` rules as above,
same `**kw` passthrough for `reply_markup`/`disable_notification`/etc.

## `rich_send()`, `rich_edit()`, `rich_reply()`, and `rich_answer()`

Drop-in migration wrappers that accept either an `InputRichMessage` or
legacy Telegram HTML/Markdown text alongside a classic `InlineKeyboardMarkup`
or raw `bot_api_keyboard={"inline_keyboard": ...}` dict, automatically
upgrading them into a structured Rich Card (with optional `auto_style=True`,
`single_primary=True`, `title=`, `subtitle=`, `footer_text=`):

```python
await tp.rich_reply(
    message,
    "<b>Control Panel</b>\n<blockquote>Choose an action</blockquote>",
    reply_markup=legacy_kb,
    auto_style=True,
    single_primary=True,
)
```

## `is_bot_client()`

```python
bot = await tp.is_bot_client(client)   # True / False
```

The check `send()`/`edit()`/`reply()` run internally, exposed standalone in
case you want to branch on it yourself for something TelePyro+ doesn't
cover. Uses `client.me` (cached after `Client.start()`), fetching it once
via `client.get_me()` if it isn't cached yet.
