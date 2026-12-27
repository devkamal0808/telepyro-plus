# Text formatting

Every function here builds a `RichText` node. You use these **inside**
blocks — most commonly inside `tp.para(...)` — never on their own.

## The `RichTextArg` rule

Anywhere a function below takes "text", you can pass:

1. **A plain string** — `"hello"`
2. **A list mixing strings and other formatting calls** — `["Hello ", tp.bold("World"), "!"]`
3. **A single nested formatting call** — `tp.bold(tp.italic("both"))`

`tp.para()` itself follows this same rule and additionally accepts each
part as a separate positional argument instead of one list, which is the
form you'll use most:

```python
tp.para("Hello ", tp.bold("World"), "! ", tp.italic("Nice to meet you."))
```

is equivalent to:

```python
tp.para(["Hello ", tp.bold("World"), "! ", tp.italic("Nice to meet you.")])
```

Nesting works everywhere: `tp.bold(tp.link("click", "https://x.com"))` gives
you bold, clickable text.

## Basic styles

| Function | Renders as |
|---|---|
| `tp.bold(text)` | **bold** |
| `tp.italic(text)` | *italic* |
| `tp.underline(text)` | underline |
| `tp.strike(text)` | ~~strikethrough~~ |
| `tp.spoiler(text)` | blurred "tap to reveal" spoiler |
| `tp.code(text)` | `inline monospace` |
| `tp.subscript(text)` | subscript |
| `tp.superscript(text)` | superscript |
| `tp.marked(text)` | highlighter-style marked text |

```python
tp.para(tp.bold("Total: "), tp.code("₹499"), " ", tp.strike("₹999"))
```

## Links and mentions

```python
tp.link("Docs", "https://docs.pyrogram.org")                 # clickable hyperlink
tp.mention("the admin", "channel_username")                  # by @username
tp.user_mention("Ramu", some_user_object)                    # by User object — works even without a username
tp.custom_emoji(custom_emoji_id="5xxxxxxxxx", alternative_text="🔥")  # premium custom emoji
```

`user_mention` needs an actual `types.User` object (e.g.
`message.from_user`), not just an id — that's the only way Telegram can
render a name for someone without a public `@username`.

## Structured inline data

These aren't just styling — Telegram recognizes them as specific data types
and may offer extra behavior (copy-to-clipboard, click-to-call, etc.)
depending on the client:

```python
tp.hashtag("#deals", "deals")
tp.bot_command("/start", "start")
tp.phone_number("+91 90000 00000", "+919000000000")
tp.email("support@example.com", "support@example.com")
tp.cashtag("$AAPL", "AAPL")
tp.bank_card("**** 4242", "4242424242424242")
tp.ton_address("EQD...", "EQD...")
```

## Dates

`date_time()` accepts either a `datetime` or a `timedelta` (offset from now).
`fmt` uses Telegram Bot API format flags (`"r"` for relative, or combinations
of `"w"` weekday, `"d"`/`"D"` short/long date, `"t"`/`"T"` short/long time):

```python
from datetime import datetime, timedelta
tp.date_time("tomorrow at 5pm", datetime(2026, 9, 19, 17, 0))
tp.date_time("launch time", datetime(2026, 9, 19, 17, 0), fmt="wDt")
tp.date_time("in 2 hours", timedelta(hours=2), fmt="r")
```

## Math

Inline, in the middle of a sentence:

```python
tp.para("The formula is ", tp.math_inline(r"x^2 + y^2 = z^2"), ".")
```

For a standalone, centered expression as its own block, use
`tp.math_block(...)` instead — see [05-blocks.md](05-blocks.md).

## Anchors and footnotes (jump links within one message)

```python
tp.para(tp.anchor_target("Section 1", name="s1"), " — intro text here.")
...
tp.para("See ", tp.anchor_link("Section 1", anchor_name="s1"), " above.")
```

```python
tp.para("Rates vary by region", tp.footnote_ref("¹", name="note1"), ".")
...
tp.para(tp.footnote_link("¹", reference_name="note1"), " Prices shown in INR.")
```

## An inline button, mid-sentence

Most buttons belong in their own row (see
[04-buttons-and-callbacks.md](04-buttons-and-callbacks.md)), but you can
also drop one directly into running text:

```python
tp.para("Need help? ", tp.inline_button(tp.btn("Contact support", "help")))
```

## Smart typography & formatting helpers

Built-in higher-level formatting helpers compose native `RichText` and block primitives:

```python
tp.para(*tp.badge("LIVE", "live"), " ", *tp.price(199, 499))
tp.para(*tp.kbd("Ctrl", "Shift", "P"), " | ", *tp.secret("sk-123", label="Key"))
tp.para(*tp.rating(4.5), " | ", tp.mention_id("User", 123456789))
tp.para(*tp.countdown(timedelta(hours=2), prefix="Expires "))
tp.breadcrumbs("Home", "Settings", tp.small_caps("Security"))
tp.meter("CPU", 68)
tp.timeline([("done", "Built", "v1.1"), ("active", "Testing", "Live")])
tp.tree({"src": ["__init__.py", "formatting.py"]}, root="telepyro_plus/")
tp.diff_block("old = 1", "old = 2")
```
