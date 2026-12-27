# Buttons and callbacks

This is the page to read if you're asking "where do I pass the callback
data, how do I catch the tap, how do I edit the message afterwards."

Buttons attached to a Rich Message work exactly like buttons attached to
any other Telegram message — a tap always produces the same
`CallbackQuery` update, handled the same way, regardless of whether the
message under the button was sent as plain text, classic
`InlineKeyboardMarkup`, or a Rich Message block. TelePyro+ doesn't invent a
new callback mechanism; it just builds the button objects for you.

## Step 1 — build the button, choose its `callback_data`

```python
tp.btn("Confirm", "confirm_yes")
```

- First argument: the label shown on the button (any `RichTextArg` — see
  [03-text-formatting.md](03-text-formatting.md), though plain buttons
  almost always just use a plain string label).
- Second argument: `callback_data` — an arbitrary string (or bytes) **you
  choose**, up to **64 bytes**. This is the payload Telegram hands back to
  your bot the moment someone taps the button. It is never shown to the
  user. Encode whatever you need to identify the action — an id, a short
  command, JSON if it fits in 64 bytes, etc.

```python
tp.btn("Delete item #42", f"del_{item_id}")
tp.btn("Page 2", f"page_{chat_id}_2")
```

## Button styles (`tp.Style`)

Telegram supports five built-in `Style` values (`enums.ButtonStyle`) — note that Telegram's client apps control the exact colors and opacity (custom hex/RGB colors cannot be sent by bots):

| Style | Visual appearance in Telegram | Notes |
|---|---|---|
| `Style.DEFAULT` | Soft light-neutral pill | Best for toggles, navigation, and secondary buttons |
| `Style.PRIMARY` | Solid bright/dark blue fill + white text | Designed for a single main Call-To-Action (CTA) button |
| `Style.SUCCESS` | Soft pastel green pill + green text | Positive/enabled status |
| `Style.DANGER` | Soft pastel red pill + red text | Destructive/locked/off status |
| `Style.LINK` | Borderless link text on supporting clients; renders identically to `Style.DEFAULT` on current Telegram Android Rich Message rows | **Callback buttons only** (`tp.link_btn(...)` or `tp.btn(..., style=tp.Style.LINK)`) |

`tp.url_btn()` defaults to `Style.DEFAULT` because Telegram restricts `Style.LINK` to callback buttons.

If you need `callback_data` larger than 64 bytes, use `tp.CallbackStore`:

```python
store = tp.CallbackStore(db_path="callbacks.db")  # optional SQLite persistence
router = tp.Router(store=store)

@router.action("delete", owner_only=True, cooldown=1.0, auto_answer=True)
async def on_delete(ctx: tp.CallbackContext):
    await tp.edit(ctx.query, tp.text(f"Deleted item #{ctx.data['id']}"))

router.attach(app)
button = router.btn("Delete #42", "delete", {"id": 42}, owner_id=user.id)
```

## Step 2 — lay the button(s) out in a row

```python
tp.buttons(tp.btn("Yes", "confirm_yes"), tp.btn("No", "confirm_no"))
```

`tp.buttons(*btns, align=None)` is **one row**, holding 1–8 buttons (raises `ValueError` outside 1–8). For a
multi-row keyboard, call `tp.buttons(...)` multiple times or split automatically with `tp.button_grid(btns, cols=2)`:

```python
card = tp.message(
    tp.para("Choose a plan:"),
    tp.buttons(tp.btn("Day ₹20", "pay_day"), tp.btn("Week ₹100", "pay_week")),
    tp.buttons(tp.btn("Month ₹300", "pay_month")),   # second row
)

# Or auto-chunk any list of buttons across rows (up to 8 cols per row):
grid_card = tp.message(
    tp.para("All options:"),
    *tp.button_grid([tp.btn(f"#{i}", f"opt_{i}") for i in range(1, 7)], cols=3),
)
```

Button labels automatically strip unsupported rich formatting (`bold`, `italic`, `code`, etc.) while keeping plain text, `tp.custom_emoji()`, and `tp.date_time()`.

## Classic Inline & Reply Keyboards (`user_id`, `pay`, media messages, Hybrid Cards)

Telegram's `RichMessageButton` protocol does not include `user_id` profile links, `pay=True`, `callback_game`, `requires_password`, or ReplyKeyboard requests — and `send_photo` / `send_document` / `send_video` / `copy_message` only take `InlineKeyboardMarkup`. `TelePyro+` solves all of these cleanly (and auto-patches Kurigram's `InlineKeyboardButton.write()` via `patch_kurigram()` so `requires_password=True`, string `user_id`s, and unseen user fallbacks work reliably):

```python
# Hybrid Rich Card + Native InlineKeyboardButton row attached seamlessly:
hybrid_card = tp.card(
    "Student Profile",
    blocks=[tp.kv_table({"Tier": "Pro"}, code_values=True)],
    buttons_rows=[
        tp.buttons(tp.btn("Refresh", "refresh")),
        [
            tp.user_profile_btn("👤 Open Profile", target_uid, style=tp.Style.PRIMARY),
            tp.inline_btn("🔒 Confirm", "del", requires_password=True, style=tp.Style.DANGER),
        ],
    ],
)
await tp.send(client, chat_id, hybrid_card)

# Or use tp.hybrid_message(), tp.from_inline_keyboard(), and tp.style_keyboard():
rich_rows = tp.from_inline_keyboard(existing_kb)  # converts InlineKeyboardMarkup -> tp.buttons(...)
soft_kb = tp.style_keyboard(existing_kb, semantic=True, single_primary=True)

# Note: pay_btn() (pay=True) must ONLY be first button in row 0 of Client.send_invoice():
invoice_kb = tp.inline_markup([tp.pay_btn("⭐ Pay 50 Stars")])
tp.validate_inline_keyboard(invoice_kb, is_invoice=True)

# Update only buttons on any existing message:
await tp.edit_markup(callback_query, tp.buttons(tp.btn("Done", "ok", style=tp.Style.SUCCESS)))
```

## Step 3 — send it

```python
await tp.reply(message, card)
# or: await tp.send(client, chat_id, card)
```

The button is now live on the sent message. Nothing else to do on the
sending side — the *handling* side is a separate handler function.

## Step 4 — catch the tap with `@app.on_callback_query`

```python
from pyrogram import filters

@app.on_callback_query(filters.regex("^confirm_"))
async def on_confirm(client, callback_query):
    data = callback_query.data              # "confirm_yes" or "confirm_no" — exactly what you set in btn()
    await callback_query.answer()           # REQUIRED — see below
    ...
```

This is plain kurigram, not TelePyro+ — TelePyro+ builds the button, kurigram
delivers the tap. Your handler receives:

- `client` — the same `Client` instance the bot is running as. This is the
  `client` argument you pass into `tp.send()`/`tp.edit()` for anything you
  do in response to the tap.
- `callback_query` — a `CallbackQuery` object with:
  - `.data` — your `callback_data` string, back again.
  - `.message` — the `Message` the button was attached to (its `.chat.id`
    and `.id` are exactly what you need for `tp.edit()`).
  - `.from_user` — who tapped it.
  - `.answer(text=None, show_alert=False)` — see next section.

### Routing multiple button actions

Use `filters.regex(...)` (as above) to route different `callback_data`
prefixes to different handlers, or use one handler and branch on `.data`
yourself:

```python
@app.on_callback_query()
async def on_any_callback(client, callback_query):
    if callback_query.data.startswith("pay_"):
        plan = callback_query.data.removeprefix("pay_")
        ...
    elif callback_query.data.startswith("del_"):
        item_id = callback_query.data.removeprefix("del_")
        ...
```

## Step 5 — always call `.answer()`

Telegram shows a small loading spinner on a tapped button until your bot
calls `callback_query.answer(...)`. If you never call it, the spinner
eventually times out and the user sees nothing happened — every callback
handler should call `.answer()` near the start, even with no arguments:

```python
await callback_query.answer()                              # just stops the spinner
await callback_query.answer("Saved!")                        # small transient toast
await callback_query.answer("You must be an admin.", show_alert=True)  # blocking popup dialog
```

## Step 6 — update the message (usually: edit it)

The overwhelmingly common pattern is editing the same message the button
was attached to, using the chat/message id off `callback_query.message`:

```python
await tp.edit(callback_query, tp.text(f"You picked: {data}"))
# or explicitly:
await tp.edit(
    client,
    callback_query.message.chat.id,
    callback_query.message.id,
    tp.text(f"You picked: {data}"),
)
```

This works identically to any other `tp.edit()` call — same client/bot
detection, same numeric-chat-id safety — see
[07-sending-editing-replying.md](07-sending-editing-replying.md).

You are not limited to editing — from a callback handler you can just as
well `tp.send()` a brand new message, delete the old one
(`await callback_query.message.delete()`), or both.

## Buttons that DON'T need a callback handler at all

Not every button in `tp.buttons(...)` goes through `on_callback_query`.
Three kinds are handled entirely client-side by Telegram and never reach
your bot:

```python
tp.url_btn("Visit site", "https://example.com")        # just opens the URL
tp.copy_btn("Copy code", "PROMO2026")                    # copies text to clipboard
tp.switch_inline_btn("Search", "query text")             # opens inline mode elsewhere
```

`webapp_btn(...)` is a middle case: tapping it opens your Mini App in an
overlay; if that app calls Telegram's `sendData()`, your bot receives it as
a **message update** (`message.web_app_data`), not a callback query — that
part is standard kurigram, outside TelePyro+'s scope.

`login_btn(...)` triggers Telegram's Login Widget flow (no callback query
either — the result reaches you via the URL Telegram redirects to, per
your `login_url` configuration).

`disabled_btn(...)` is inert by design — a visual-only label, never
tappable, never dispatched anywhere.

## Upgrading Existing Keyboards & Bot API Dicts (`compat.py`)

If you are migrating an existing bot that still builds classic `InlineKeyboardMarkup` objects or raw `{"inline_keyboard": ...}` dicts, you do not need to rewrite every button manually:

- `tp.auto_style(target, semantic=True, single_primary=True)` automatically applies `Style.PRIMARY`, `Style.SUCCESS`, `Style.DANGER`, or `Style.DEFAULT` from button labels/`callback_data` across rich blocks, classic keyboards, and entire `InputRichMessage` cards.
- `tp.split_inline_keyboard(kb)` converts every compatible row into `tp.buttons(...)` rich rows while preserving `user_id`, `pay=True`, `callback_game`, `requires_password=True`, and `ReplyKeyboardMarkup` in a residual native markup.
- `tp.from_bot_api_dict(payload, as_rich=True, semantic=True, single_primary=True)` and `tp.from_bot_api_buttons(payload, ...)` parse raw Bot API JSON/dict payloads directly.

## Full working example

See [09-full-example.md](09-full-example.md) for a complete, runnable bot
file putting all of this together: send → tap → answer → edit.
