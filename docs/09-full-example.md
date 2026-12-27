# Full example

A complete, runnable bot showing the whole flow end to end: a card with
buttons, both button-tap handling patterns, editing in place, and a plain
`/start` command. Save as `bot.py`, fill in your credentials, run it.

```python
from pyrogram import Client, filters
import telepyro_plus as tp

app = Client(
    "mybot",
    api_id=YOUR_API_ID,
    api_hash="YOUR_API_HASH",
    bot_token="YOUR_BOT_TOKEN",
)


# ── /start — a structured card with two rows of buttons ──────────────
@app.on_message(filters.command("start"))
async def start(client, message):
    card = tp.message(
        tp.para("Hello ", tp.bold(message.from_user.first_name), "!"),
        tp.divider(),
        tp.para("Choose a plan:"),
        tp.buttons(
            tp.btn("Day — ₹20", "plan_day"),
            tp.btn("Week — ₹100", "plan_week"),
        ),
        tp.buttons(
            tp.url_btn("Terms", "https://example.com/terms"),
        ),
        tp.footer(tp.italic("Powered by TelePyro+")),
    )
    await tp.reply(message, card)


# ── button taps for "plan_*" — edit the same card into a confirmation ─
@app.on_callback_query(filters.regex("^plan_"))
async def on_plan_chosen(client, callback_query):
    plan = callback_query.data.removeprefix("plan_")   # "day" or "week"

    # Always answer first — stops the button's loading spinner.
    await callback_query.answer(f"{plan.title()} plan selected")

    confirm_card = tp.message(
        tp.para("✓ ", tp.bold(f"{plan.title()} plan"), " selected."),
        tp.divider(),
        tp.para("Tap below to pay."),
        tp.buttons(tp.btn("Pay now", f"pay_{plan}")),
    )
    await tp.edit(
        client,
        callback_query.message.chat.id,
        callback_query.message.id,
        confirm_card,
    )


# ── button taps for "pay_*" — a second edit, simulating a payment step ─
@app.on_callback_query(filters.regex("^pay_"))
async def on_pay(client, callback_query):
    plan = callback_query.data.removeprefix("pay_")
    await callback_query.answer("Processing...", show_alert=False)

    # ... call your real payment provider here ...

    await tp.edit(
        client,
        callback_query.message.chat.id,
        callback_query.message.id,
        tp.text(f"✓ Payment received for the {plan} plan. Thanks!"),
    )


# ── a plain one-off status message, no card needed ────────────────────
@app.on_message(filters.command("ping"))
async def ping(client, message):
    await tp.reply(message, tp.text("pong"))


app.run()
```

## What to notice

- `start()` never touches `chat_id` directly — `tp.reply(message, card)`
  works it out from the incoming `Message`.
- `on_plan_chosen()` and `on_pay()` both get `client` as their first
  handler argument (standard kurigram) and reuse it for `tp.edit()` — you
  never construct a second `Client` or look one up.
- Both callback handlers call `.answer()` **before** doing any slow work
  (or immediately, with a message) — never after, and never skipped.
- `callback_query.message.chat.id` / `callback_query.message.id` are
  always the right pair to hand `tp.edit()` when you want to update the
  exact message the button lives on.
- This bot only ever runs as a bot account, so the plain-text fallback
  described in [08-plain-text-fallback.md](08-plain-text-fallback.md) never
  triggers here — but every `tp.send`/`tp.edit`/`tp.reply` call above would
  behave correctly unmodified even if `app` were a user-account `Client`
  instead of a bot.
