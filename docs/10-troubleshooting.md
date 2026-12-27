# Troubleshooting

Real errors, with the real cause and the real fix — most of this library
exists specifically because these bugs happened in a live production bot.

## `[400 BOT_METHOD_INVALID] - The specified method cannot be used by bots`

**Cause:** somewhere, a `chat_id` reached kurigram as a **numeric string**
(e.g. `"-1001234567890"` or `"123456789"`) instead of an `int`, sent
through a **bot** client. kurigram's `Client.resolve_peer()` strips
`+()-` and whitespace from any string `chat_id`; if what's left is all
digits, it assumes the string is a phone number and calls
`contacts.ResolvePhone` — a raw Telegram method bot accounts cannot call
at all.

This is an extremely easy mistake to make without noticing, because chat
ids get stringified constantly for other purposes (dict keys, database
columns, `str(message.chat.id)` for logging) and then get reused as-is for
an actual API call.

**Fix, if you're calling TelePyro+ directly:** you don't need to do
anything — `send()`/`edit()`/`reply()` already auto-convert a numeric
`chat_id` string to `int` before it reaches kurigram. If you're still
seeing this error, check whether you're calling a *raw* kurigram method
(`client.send_message(...)`, `client.copy_message(...)`, etc.) somewhere
with a stringified chat id instead of going through TelePyro+ — that call
site is unprotected.

```python
# risky — resolve_peer will misread this as a phone number:
await client.send_message(str(chat.id), "hi")

# safe:
await tp.quick(client, chat.id, "hi")            # int, or TelePyro+ fixes a string too
await tp.quick(client, str(chat.id), "hi")        # also safe — TelePyro+ auto-int-ifies it
```

**Also watch for this same bug in `copy_message`.** `Client.copy_message()`
internally re-fetches the source message via `get_messages(chat_id=from_chat_id, ...)`
and separately resolves the *destination* `chat_id` — both ends are
vulnerable to the same string-vs-int issue independently. Pass real `int`
chat ids (or route through TelePyro+) on both sides.

## `[400 PHONE_NOT_OCCUPIED] - No user is associated to the specified phone number`

**Cause:** the same numeric-string misdetection as above, but hit from a
**user account** client instead of a bot. A user account *can* call
`contacts.ResolvePhone` (that's what it's for), so instead of
`BOT_METHOD_INVALID` you get a "phone number not found" error — because
the digits kurigram extracted from your chat id string aren't actually
anyone's registered phone number.

**Fix:** identical to above — pass an `int` chat id, or let TelePyro+'s
`send()`/`edit()`/`reply()` auto-convert a string one.

## My rich card sent fine but the recipient says they saw nothing / saw plain text

**Cause:** the client you sent with is a **user account**, not a bot.
Telegram only renders Rich Messages for bots — see
[08-plain-text-fallback.md](08-plain-text-fallback.md). This isn't a bug,
it's TelePyro+'s automatic degrade doing its job (a plain-text message
should have arrived instead) — if literally *nothing* arrived, check for
an exception being swallowed somewhere in your own error handling, since
`send()`'s fallback path always sends *something*.

**Fix:** if you specifically need Rich Message rendering (blocks, tables,
photos-in-cards, etc.), it has to go out through a bot client. Use a user
account only for things a bot can't do (joining chats it wasn't invited
to, reading full chat history, etc.) and hand off to a bot client for the
actual rich sending.

## My button doesn't do anything when tapped

Checklist, in order:

1. **Is there an `@app.on_callback_query(...)` handler registered at all?**
   A button with `callback_data` set does nothing on its own — you need a
   handler. See [04-buttons-and-callbacks.md](04-buttons-and-callbacks.md).
2. **Does your `filters.regex(...)` actually match the `callback_data` you
   set in `tp.btn(...)`?** A common typo is a mismatched prefix between
   `tp.btn("X", "confirm_yes")` and `filters.regex("^confirm_no")`.
3. **Is `callback_data` under 64 bytes?** Telegram silently rejects
   buttons whose `callback_data` is too long at send time in some clients,
   or truncates unpredictably — keep it short and look up longer state
   server-side by a short id instead.
4. **Did you forget `await callback_query.answer()`?** The tap likely
   *did* reach your handler — check your handler isn't raising an
   exception before reaching your logic (which would also leave the
   button's loading spinner stuck).

## `ValueError` from `tp.buttons(...)`

```
ValueError: a button row holds 1-8 buttons, got 9 (use tp.button_grid() to split across multiple rows)
```

**Cause:** you called `tp.buttons()` with zero buttons, more than 8 buttons,
or an invalid `align=` value. Telegram limits a single row to 1–8 buttons —
split longer button lists automatically with `tp.button_grid(btns, cols=2)`:

```python
rows = tp.button_grid([tp.btn(f"#{i}", f"opt_{i}") for i in range(1, 10)], cols=3)
```

## `ButtonStyle.LINK` crashes `InlineKeyboardButton` or `KeyboardButton`

**Cause:** Telegram only supports `Style.LINK` on `RichMessageButton` callback
buttons (`tp.link_btn(...)`). Passing `Style.LINK` directly to raw kurigram
`InlineKeyboardButton` / `KeyboardButton` raises `ValueError`.

**Fix:** use `tp.url_btn()` (defaults to `Style.DEFAULT`), `tp.inline_btn()`,
`tp.inline_markup()`, `tp.to_inline_keyboard()`, or `tp.reply_keyboard()` —
TelePyro+ automatically converts `Style.LINK` to `Style.DEFAULT` when building
or converting classic inline/reply keyboards.

## `TypeError: InputRichMessage.write() got an unexpected keyword argument 'photos'`

**Cause:** an `InputRichMessage` (such as `tp.text(...)` or `tp.html_message(...)`)
was placed raw inside `types.InputRichMessage(blocks=[...])`.

**Fix:** always construct cards via `tp.message(...)` (which automatically unwraps
nested block messages, wraps bare text in `tp.para()`, and catches invalid inputs),
and run `tp.validate(msg)` before sending.

## `ValueError: You must provide either blocks, markdown or html in the rich message`

**Cause:** you constructed `tp.message()`/`tp.blocks_message()` with no
blocks at all, or built `tp.html_message()`/`tp.markdown_message()` with an
empty string. A rich message needs at least one form of content.

## `[400 RICH_MESSAGE_BLOCK_UNSUPPORTED]`

**Cause:** you sent a draft-only block — specifically `tp.thinking(...)`
(`InputRichBlockThinking`) — inside `tp.send()` or `tp.edit()`. Telegram
only permits `InputRichBlockThinking` in streamed drafts (`send_rich_message_draft`),
not permanent sent/edited messages.

**Fix:** use `tp.stream(client, chat_id, keep_thinking="details")` (or
`keep_thinking=False`) so `thinking(...)` streams live during generation
and is omitted or converted into a collapsible `<details>` block on finalize.
Run `tp.validate(msg)` before sending to catch this locally.

## `[400 RICH_MESSAGE_RICH_TEXT_INVALID]`

**Cause:** Telegram's server rejected an inline `RichText` node — for example,
an invalid/truncated TON address inside `tp.ton_address(...)` (must be a valid
48-character TON address) or unsupported anchor/reference combinations.

## `Style.PRIMARY` looks solid blue, or `Style.LINK` matches `Style.DEFAULT`

**Cause:** Telegram's client app controls button colors and opacity — bots
only send 1-bit flags (`bg_primary`, `bg_success`, `bg_danger`, `link`).
`Style.PRIMARY` is styled as a solid CTA blue pill, while `Style.SUCCESS` and
`Style.DANGER` are soft pastel pills. On Telegram Android Rich Message button
rows, `Style.LINK` renders identically to `Style.DEFAULT`.

**Fix:** use `Style.DEFAULT` (with a blue emoji/custom emoji like `🔹`)
for calm non-CTA buttons alongside green and red toggles.

## `[400 EffectChatInvalid]` during broadcast

**Cause:** Telegram message effects (`effect_id=...`) are only supported in
private chats (`chat_id > 0`), not groups or channels. `tp.broadcast(...)`
automatically catches `EffectChatInvalid` and retries that target without
`effect_id`.

## Still stuck?

Open an issue: https://github.com/devkamal0808/telepyro-plus/issues
