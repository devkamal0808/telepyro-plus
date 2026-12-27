<div align="center">

# TelePyro+

**Modern, ergonomic Telegram Bot API 10.1+ Rich Messages, colored Keyboards, streaming drafts, stateful routing, and broadcast engine for Kurigram / Pyrogram.**

[![Version](https://img.shields.io/badge/version-1.2.0-blue.svg)](https://github.com/devkamal0808/telepyro-plus)
[![Tests](https://github.com/devkamal0808/telepyro-plus/actions/workflows/tests.yml/badge.svg)](https://github.com/devkamal0808/telepyro-plus/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Kurigram](https://img.shields.io/badge/Kurigram-2.2.26%2B-2CA5E0.svg)](https://github.com/kurigram-org/kurigram)
[![Bot API](https://img.shields.io/badge/Telegram%20Bot%20API-10.1%2B-26A5E4.svg)](https://core.telegram.org/bots/api)
[![Exports](https://img.shields.io/badge/public%20exports-195-success.svg)](TELEPYRO_PLUS_FULL_MANUAL.md#16-complete-alphabetical-export-index-195-exports)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

[Installation](#installation) • [Why TelePyro+](#why-telepyro) • [Quick Start](#quick-start) • [Key Capabilities](#key-capabilities) • [Architecture](#module-architecture) • [Documentation](#documentation)

</div>

---

**TelePyro+** (`telepyro-plus`, imported as `telepyro_plus`) turns Telegram's deeply nested `InputRichMessage`, `InputRichBlock*`, `RichText*`, and `KeyboardButtonStyle` constructors into a flat, strongly typed Python API — complete with automatic **bot vs. user-account fallback**, **UTF-16 entity compilation**, **media & schedule-safe delivery**, **SQLite callback routing**, **live AI draft streaming**, and **rate-limited broadcasting**.

---

## Why TelePyro+

Raw Kurigram Rich Messages and colored keyboards come with subtle production traps that fail silently or crash at runtime. TelePyro+ handles every one of them automatically:

| Production Footgun | How TelePyro+ Fixes It |
| :--- | :--- |
| **Kurigram `InlineKeyboardButton` quirks (`requires_password`, `user_id` str, `pay`)** | `patch_kurigram()` auto-fixes `requires_password` + unseen/string `user_id` fallback, `from_inline_keyboard()` converts bidirectionally, and `validate_inline_keyboard()` catches `pay=True` misuse before Telegram rejects it. |
| **User accounts silently drop `InputRichMessage`** | Detects `is_bot_client()` and auto-compiles blocks into UTF-16 `MessageEntity` + classic `InlineKeyboardMarkup` (with optional `split_on_fallback=True`). |
| **String `chat_id` (`"-100..."`) triggers `BOT_METHOD_INVALID`** | Auto-converts numeric chat ID strings to `int` everywhere while leaving `@usernames` untouched. |
| **Bold/italic inside button labels crashes on Telegram** | `sanitize_button_text()` strips unsupported formatting automatically while preserving `custom_emoji()` and `date_time()`. |
| **`Style.LINK` crashes `InlineKeyboardButton` / `KeyboardButton`** | `url_btn()` defaults to `Style.DEFAULT`, and `inline_markup()` / `to_inline_keyboard()` / `reply_keyboard()` coerce `Style.LINK` safely. |
| **Nested `InputRichMessage` inside `message(*blocks)` fails `.write()`** | `message()` unwraps nested block messages, wraps bare `str`/`RichText` in `para()`, flattens `button_grid()`, and raises clear `TypeError`s. |
| **`send_rich_message` lacks `schedule_date` & media methods** | `send(..., schedule_date=...)` auto-routes with compiled entities + styled markup; `send_photo()`, `send_document()`, `send_video()`, `copy_message()`, and `edit_markup()` support rich cards natively. |
| **Legacy HTML handlers & raw Bot API `inline_keyboard` dicts** | `rich_send()`, `rich_reply()`, `rich_edit()`, `rich_answer()`, `from_html()`, `from_bot_api_dict()`, `split_inline_keyboard()`, and `auto_style()` upgrade legacy bots into Rich Cards in one line. |

---

## Installation

Install directly from GitHub:

```bash
pip install git+https://github.com/devkamal0808/telepyro-plus.git
```

Or via `pip` (when published) / editable local development install:

```bash
pip install telepyro-plus

# Local editable install with pytest
pip install -e ".[dev]"
```

**Requirements:**
- Python `3.10+`
- [Kurigram](https://github.com/kurigram-org/kurigram) `2.2.26+` *(the actively maintained Pyrogram fork with Rich Messages and `KeyboardButtonStyle` support)*

---

## Quick Start

### 1. Rich Cards, Tables & Auto-Chunked Button Grids

```python
import telepyro_plus as tp

card = tp.card(
    "Server Telemetry",
    subtitle="Production Cluster • v1.2.0",
    blocks=[
        tp.callout("All workers and queues are healthy.", title="Status", kind="success"),
        tp.kv_table({"Uptime": "99.98%", "Latency": "32ms", "Workers": "16"}, code_values=True),
        *tp.accordion([("Deployment Notes", "Zero-downtime rollout enabled.")], open_first=True),
    ],
    buttons_rows=tp.button_grid(
        [
            tp.btn("Refresh", "refresh", style=tp.Style.PRIMARY),
            tp.btn("Metrics", "metrics", style=tp.Style.SUCCESS),
            tp.link_btn("Logs", "logs"),
            tp.url_btn("Docs", "https://github.com/devkamal0808/telepyro-plus"),
        ],
        cols=2,
        align="center",
    ),
    footer_text="Powered by TelePyro+",
)

tp.validate(card)  # catches Telegram limits & constraints before network I/O
await tp.send(client, chat_id, card, message_thread_id=12)
```

### 2. Hybrid Rich Card + Native `InlineKeyboardButton` (`user_id`, `2FA`, `style_keyboard`)

Mix Rich Message cards (`callout`, `kv_table`, rich buttons) with classic `InlineKeyboardButton` rows (`user_id`, `requires_password=True`, `pay=True`, `icon_custom_emoji_id`) seamlessly — `patch_kurigram()` also fixes Kurigram's missing `requires_password` serialization and unseen/string `user_id` lookups automatically:

```python
# Seamless Hybrid Card: rich rows live inside the card, native rows attach below via reply_markup!
profile_card = tp.card(
    "Student Account",
    blocks=[tp.kv_table({"Name": "Aarav", "Plan": "Pro"}, code_values=True)],
    buttons_rows=[
        tp.buttons(tp.btn("Refresh", "refresh", style=tp.Style.DEFAULT)),
        [
            tp.user_profile_btn("👤 Open Student Profile", target_user_id, style=tp.Style.PRIMARY),
            tp.inline_btn("🔐 Confirm 2FA", "confirm_2fa", requires_password=True, style=tp.Style.DANGER),
        ],
    ],
)
await tp.send(client, chat_id, profile_card)

# Pass an InputRichMessage directly as a photo/document/video caption (1024-char safe)
await tp.send_photo(client, "-1001234567890", "banner.jpg", tp.text("Order summary:"), reply_markup=profile_card)

# Update only buttons cleanly (Style.LINK -> Style.DEFAULT automatically)
await tp.edit_markup(callback_query, tp.style_keyboard(existing_kb, semantic=True, single_primary=True))
```

### 3. Stateful `Router` & SQLite `CallbackStore` (Bypass 64-Byte Limit)

```python
from pyrogram import filters
import telepyro_plus as tp

store = tp.CallbackStore(db_path="callbacks.db")  # persists across restarts
router = tp.Router(store=store)

@router.action("delete_item", owner_only=True, cooldown=1.5, auto_answer=True)
async def on_delete(ctx: tp.CallbackContext):
    await tp.safe_edit(ctx.query, tp.text(f"Deleted item #{ctx.data['item_id']}"))

@app.on_message(filters.command("item"))
async def show_item(client, message):
    msg = tp.message(
        tp.para("Manage item ", tp.code("#42")),
        tp.buttons(router.btn("🗑 Delete", "delete_item", {"item_id": 42}, owner_id=message.from_user.id, style=tp.Style.DANGER)),
    )
    await tp.reply(message, msg)

router.attach(app)
```

### 4. Live AI Streaming Drafts & Batch Broadcasting

```python
from datetime import timedelta

# Stream reasoning + response tokens live, collapsing thinking on finalize
async with tp.stream(client, chat_id, can_stop=True, keep_thinking="details") as s:
    await s.think("Inspecting logs and telemetry...")
    await s.append("Root cause identified. ")
    await s.append("Patch deployed cleanly.")

# Rate-limited broadcast with message effects, FloodWait retries, & CSV export
effect = await tp.pick_effect(client, "🎉")
promo = tp.promo_card("Pro Upgrade", "50% off today", new_price=199, old_price=399, ends_at=timedelta(hours=6), coupon="PRO50")
report = await tp.broadcast(client, user_ids, promo, admin_chat_id=admin_id, effect_id=effect.id if effect else None)
await tp.send(client, admin_id, report.to_card())
```

### 5. Drop-In Legacy Bot Upgrade (HTML & Raw Bot API Dicts -> Rich Cards)

```python
# Upgrade existing HTML/Markdown text + classic InlineKeyboardMarkup (or Bot API dict) in 1 line:
await tp.rich_reply(
    message,
    "<b>Admin Panel</b>\n<blockquote>Select an action below</blockquote>",
    reply_markup=legacy_kb,
    auto_style=True,       # Infers PRIMARY / SUCCESS / DANGER / DEFAULT automatically
    single_primary=True,   # Keeps at most 1 blue CTA per keyboard
    title="Admin Console",
)

# Convert a raw Bot API {"inline_keyboard": [...]} dict directly into Rich buttons or hybrid markup:
rich_rows = tp.from_bot_api_buttons(raw_widget_dict, semantic=True, align="center")
```

---

## Key Capabilities

- **All `27` Inline Rich Text Builders** — `bold`, `italic`, `underline`, `strike`, `spoiler`, `code`, `marked`, `subscript`, `superscript`, `link`, `user_mention`, `mention`, `custom_emoji`, `date_time`, `hashtag`, `bot_command`, `phone_number`, `email`, `cashtag`, `bank_card`, `ton_address`, `anchor_target`/`anchor_link`, `footnote_ref`/`footnote_link`, `math_inline`, `inline_button`.
- **All `3` Telegram Button Systems + Hybrid Mode** — Rich button rows (`btn`, `link_btn`, `url_btn`, `webapp_btn`, `login_btn`, `switch_inline*`, `copy_btn`, `disabled_btn`, `button_grid`), native colored `InlineKeyboardButton` (`user_profile_btn`, `pay_btn`, `game_btn`, `inline_markup`, `to_inline_keyboard`, `from_inline_keyboard`, `style_keyboard`, `attach_markup`, `hybrid_message`, `patch_kurigram`, `validate_inline_keyboard`), and colored `ReplyKeyboardMarkup` (`reply_btn`, `reply_keyboard`).
- **All `26` Rich Block Builders** — Paragraphs, headings (`1–6`), dividers, footers, photo/video/animation/audio/document/voice blocks, `collage`, `slideshow`, bullet/ordered/checklist lists, `table` (`colspan`/`rowspan`/striped/bordered), `details`, `blockquote`, `expandable_quote`, `pull_quote`, `preformatted`, `map_block`, `math_block`, and draft `thinking`.
- **High-Level Components & `16` Typography Helpers** — `card`, `callout`, `kv_table`, `accordion`, `confirm_card`, `tab_bar`, `toggle_rows`, `bento_grid`, `comparison_table`, `patch_message`, plus `small_caps`, `badge`, `pill`, `price`, `kbd`, `secret`, `countdown`, `timestamp`, `mention_id`, `msg_link`, `breadcrumbs`, `rating`, `meter`, `timeline`, `tree`, `diff_block`.
- **Stateful UI, Templates & Exporters** — `Paginator`, `ProgressCard`, `PollView`, `from_rich_message`, `preview`, JSON/dict `render_template()` / `from_dict()` / `to_dict()`, Bot API 10.1+ Rich HTML exporter `to_html()`, `to_caption()` (1024-char limit), and TTL self-destructing `send_temp()`.
- **Drop-In Legacy Compatibility (`compat.py`)** — `rich_send()`, `rich_edit()`, `rich_reply()`, `rich_answer()`, `from_html()`, `html_to_blocks()`, `upgrade_message()`, `split_inline_keyboard()`, `auto_style()`, `infer_button_style()`, `from_bot_api_button()`, `from_bot_api_dict()`, and `from_bot_api_buttons()`.

---

## Module Architecture

```text
src/telepyro_plus/
├── __init__.py     # 195 curated top-level exports + automatic patch_kurigram()
├── builders.py     # Rich text, button sanitizers, grids, keyboards, media, blocks & message guards
├── compat.py       # HTML -> Rich parser, Bot API dict bridges, split_inline_keyboard & auto_style()
├── components.py   # High-level cards, callouts, tabs, toggles, bento grids & patch_message()
├── formatting.py   # 16 micro-typography & layout helpers (badges, timelines, trees, diffs)
├── ui.py           # CallbackStore (SQLite), Paginator, ProgressCard, PollView & cloning
├── router.py       # Decorator CallbackQuery router with owner lock & cooldown throttling
├── delivery.py     # send/edit/reply/answer, rich_* wrappers, media wrappers, edit_markup & stream()
├── fallback.py     # UTF-16 MessageEntity compiler, 1024-char to_caption(), splitter & to_html()
├── broadcast.py    # promo/release/alert/digest presets, pick_effect(), Broadcaster & reports
├── validate.py     # Pre-flight validation catching Telegram API & schema errors locally
└── templates.py    # {{variable}} JSON/dict template engine & lossless dict roundtrip
```

---

## Documentation

- **[Complete Full Reference Manual](TELEPYRO_PLUS_FULL_MANUAL.md)** — Exhaustive API manual covering all `195` exports, signatures, template schemas, protocol rules, and patterns.
- **[Topic Guides (`docs/`)](docs/README.md):**
  - [01 — Installation](docs/01-installation.md) &bull; [02 — Quickstart](docs/02-quickstart.md) &bull; [03 — Text Formatting](docs/03-text-formatting.md)
  - [04 — Buttons & Callbacks](docs/04-buttons-and-callbacks.md) &bull; [05 — Blocks](docs/05-blocks.md) &bull; [06 — Message Builders](docs/06-message-builders.md)
  - [07 — Sending, Editing & Streaming](docs/07-sending-editing-replying.md) &bull; [08 — Plain-Text Fallback](docs/08-plain-text-fallback.md) &bull; [09 — Full Bot Example](docs/09-full-example.md)
  - [10 — Troubleshooting](docs/10-troubleshooting.md) &bull; [11 — Advanced Toolkit](docs/11-advanced-toolkit.md)

---

## Running Tests

```bash
pytest -v
```

All `37` unit and Kurigram serialization tests live in [tests/test_telepyro_plus.py](tests/test_telepyro_plus.py).

---

## License & Author

Licensed under the [MIT License](LICENSE).  
Maintained by **Kamal Kumar** — [@devkamal0808](https://github.com/devkamal0808)
