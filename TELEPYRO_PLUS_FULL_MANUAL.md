# `TelePyro+` v1.2.0 — Complete Developer Documentation & Full API Manual

> **Version:** `1.2.0` (`__author__ = "Kamal Kumar"`)  
> **Tested Stack:** Python `3.12.10`, `Kurigram 2.2.28` (`Kurigram >= 2.2.26`, `requires-python >= 3.10`)  
> **Public Exports:** All `195` symbols in `telepyro_plus.__all__` (plus `_sanitize_button_text` alias)  
> **Test Suite:** `tests/test_telepyro_plus.py` (`37 passed`)

This document is the **complete, end-to-end manual** for the updated `TelePyro+` library — covering every module, every function signature, defaults, constraints, JSON template schema, button/keyboard engine, delivery/media/broadcast/streaming wrappers, error prevention rules, and working production recipes.

---

## Table of Contents

1. [Installation & Project Setup](#1-installation--project-setup)
2. [How `TelePyro+` Fits Telegram & Kurigram](#2-how-TelePyro+-fits-telegram--kurigram)
3. [Text Formatting (`27` Inline Builders)](#3-text-formatting-27-inline-builders)
4. [Buttons, Sanitization, Grids & All 3 Telegram Keyboard Types](#4-buttons-sanitization-grids--all-3-telegram-keyboard-types)
5. [Media Wrappers & Rich Blocks (`26` Blocks)](#5-media-wrappers--rich-blocks-26-blocks)
6. [Message & Inline Query Builders (`tp.message()` Guards)](#6-message--inline-query-builders-rpmessage-guards)
7. [Typography & Smart Micro-Layouts (`16` Helpers)](#7-typography--smart-micro-layouts-16-helpers)
8. [Premium Composable UI Components (`10` Components)](#8-premium-composable-ui-components-10-components)
9. [Stateful UI, SQLite CallbackStore, Router & Inspection](#9-stateful-ui-sqlite-callbackstore-router--inspection)
10. [Delivery, Media Wrappers, Markup Editing, Scheduling & Streaming](#10-delivery-media-wrappers-markup-editing-scheduling--streaming)
11. [Broadcast Studio Cards, Effects & Batch Runner](#11-broadcast-studio-cards-effects--batch-runner)
12. [Pre-Flight Validation (`validate` / `check`)](#12-pre-flight-validation-validate--check)
13. [Fallback Compilation, HTML Exporter & JSON Template Engine](#13-fallback-compilation-html-exporter--json-template-engine)
14. [Protocol Constraints & Common Pitfalls](#14-protocol-constraints--common-pitfalls)
15. [Full Production Bot Template](#15-full-production-bot-template)
16. [Complete Alphabetical Export Index (`195` Exports)](#16-complete-alphabetical-export-index-195-exports)

---

## 1. Installation & Project Setup

### Install in This Repository or Another Bot Project
Using a virtual environment (`venv`):

```powershell
# Install directly from GitHub
.\.venv\Scripts\pip.exe install git+https://github.com/devkamal0808/telepyro-plus.git

# Or editable install when developing locally inside this repo
.\.venv\Scripts\pip.exe install -e ".[dev]"
```

### Standard Import Convention
```python
import telepyro_plus as tp
```

### Verify Installation & Exports
```powershell
.\.venv\Scripts\python.exe -c "import telepyro_plus as tp; print(tp.__version__, len(tp.__all__))"
.\.venv\Scripts\python.exe -m pytest -v
```

---

## 2. How `TelePyro+` Fits Telegram & Kurigram

Telegram's Bot API 10.1+ Rich Messages (`InputRichMessage`) run alongside Telegram's classic `InlineKeyboardMarkup` and `ReplyKeyboardMarkup` protocols. `TelePyro+ v1.1.0` unifies all three cleanly:

1. **Rich Messages (`InputRichMessage`)** — Sections, headings, collages, slideshows, styled tables (`colspan`, `rowspan`, `striped`, `bordered`), collapsible `<details>` accordions, pull quotes, LaTeX math, maps, checklists, inline mid-text buttons, animated `thinking()` streaming drafts, and `InputRichBlockButtons` rows (`DEFAULT`, `PRIMARY`, `SUCCESS`, `DANGER`, `LINK`).
2. **Classic Colored Inline Keyboards (`InlineKeyboardMarkup`)** — Supports colored `KeyboardButtonStyle` (`PRIMARY`, `SUCCESS`, `DANGER`, `DEFAULT`) + `icon_custom_emoji_id`, plus actions **only** available in classic inline keyboards (`user_id` profile links, `pay=True` Telegram Stars, `callback_game`, `requires_password=True`), and works on **media methods** (`send_photo`, `send_document`, `send_video`, `copy_message`, `edit_markup`) and scheduled sends (`schedule_date`).
3. **Classic Colored Reply Keyboards (`ReplyKeyboardMarkup`)** — Supports colored `KeyboardButtonStyle`, `icon_custom_emoji_id`, and user request actions (`request_contact`, `request_location`, `request_poll`, `request_users`, `request_chat`, `request_managed_bot`, `web_app`).
4. **Automatic Bot vs User-Account Degradation** — Every delivery wrapper checks `is_bot_client(client)` and handles `int`/`str` numeric chat IDs (`"-100123..."` -> `int`) automatically, converting rich blocks to accurate **UTF-16 `MessageEntity`** payloads + `InlineKeyboardMarkup` when needed.

---

## 3. Text Formatting (`27` Inline Builders)

All inline text formatters live in [src/telepyro_plus/builders.py](src/telepyro_plus/builders.py) and accept `RichTextArg = Union[str, list, types.RichText]` so any node can be nested or concatenated in lists (or passed directly as multiple arguments to `tp.para(...)`).

### Core Formatting & Links

| Signature | Kurigram Type | Notes / Example |
| :--- | :--- | :--- |
| `bold(text)` | `RichTextBold` | `tp.bold("Important")` |
| `italic(text)` | `RichTextItalic` | `tp.italic("Subtitle")` |
| `underline(text)` | `RichTextUnderline` | `tp.underline("Note")` |
| `strike(text)` | `RichTextStrikethrough` | `tp.strike("₹499")` |
| `spoiler(text)` | `RichTextSpoiler` | `tp.spoiler("Secret value")` |
| `code(text)` | `RichTextCode` | Inline monospace (`tp.preformatted()` for multi-line code blocks) |
| `marked(text)` | `RichTextMarked` | Highlighter / marker tint |
| `subscript(text)` | `RichTextSubscript` | `tp.para("H", tp.subscript("2"), "O")` |
| `superscript(text)` | `RichTextSuperscript` | `tp.para("2", tp.superscript("10"))` |
| `link(text, url)` | `RichTextUrl` | `url` must start with `http://`, `https://`, `tg://`, or `#` (validated) |
| `user_mention(text, user)` | `RichTextTextMention` | Mention by `types.User` object |
| `mention(text, username)` | `RichTextMention` | Mention by `@username` string |

### Special Entities, Custom Emoji, DateTime & Math

| Signature | Kurigram Type | Details |
| :--- | :--- | :--- |
| `custom_emoji(custom_emoji_id, alternative_text)` | `RichTextCustomEmoji` | `custom_emoji_id` must be numeric digits (coerced to `str`); `alternative_text` renders in plain-text fallback |
| `date_time(text, date, fmt=None)` | `RichTextDateTime` | `date`: `datetime` or `timedelta` (from now). `fmt`: `"r"` (relative timer) or Telegram date/time flags like `"w"`, `"d"`, `"D"`, `"t"`, `"T"` (e.g. `"wDt"`) |
| `hashtag(text, tag)` | `RichTextHashtag` | Clickable `#tag` |
| `bot_command(text, command)` | `RichTextBotCommand` | Clickable `/command` |
| `phone_number(text, number)` | `RichTextPhoneNumber` | Formatted clickable phone link |
| `email(text, address)` | `RichTextEmailAddress` | Clickable `mailto:` address |
| `cashtag(text, tag)` | `RichTextCashtag` | `$TON`, `$BTC` |
| `bank_card(text, number)` | `RichTextBankCardNumber` | Bank card number formatting |
| `ton_address(text, address=None)` | `RichTextTonAddress` | Defaults `address=text` when `text` is a `str` (expects valid 48-char TON address) |
| `anchor_target(text, name)` | `RichTextAnchor` | Named in-message jump target |
| `anchor_link(text, anchor_name)` | `RichTextAnchorLink` | Clickable jump link to `anchor_target()` or `anchor_block()` |
| `footnote_ref(text, name)` | `RichTextReference` | Superscript footnote marker `[1]` |
| `footnote_link(text, reference_name)` | `RichTextReferenceLink` | Clickable reference back-link |
| `math_inline(expression)` | `RichTextMathematicalExpression` | Inline LaTeX math, e.g. `tp.math_inline(r"E = mc^2")` |
| `inline_button(button)` | `RichTextButton` | Embeds a `RichMessageButton` inline inside `tp.para(...)` |

```python
msg = tp.message(
    tp.para(
        tp.bold("Release "),
        tp.marked("v1.1"),
        " drops ",
        tp.date_time("soon", timedelta(hours=2), fmt="r"),
        " — see ",
        tp.anchor_link("changelog", "changes"),
        " or run ",
        tp.inline_button(tp.link_btn("Inspect", "inspect")),
    ),
    tp.anchor_block("changes"),
    tp.para(tp.math_inline(r"x^2 + y^2 = z^2")),
)
```

---

## 4. Buttons, Sanitization, Grids & All 3 Telegram Keyboard Types

### 4.1 Button Styles (`tp.Style`)

`tp.Style` aliases `pyrogram.enums.ButtonStyle`:

| Style | Rich Message Button (`RichButtonStyle`) | Inline / Reply Keyboard (`KeyboardButtonStyle`) |
| :--- | :--- | :--- |
| `tp.Style.DEFAULT` | Neutral translucent pill | Default neutral button |
| `tp.Style.PRIMARY` | Solid accent blue fill | Blue primary CTA fill |
| `tp.Style.SUCCESS` | Soft pastel green | Soft pastel green |
| `tp.Style.DANGER` | Soft pastel red | Soft pastel red |
| `tp.Style.LINK` | Borderless link style (**callback buttons only**) | Not supported in Telegram `KeyboardButtonStyle`; **auto-converted** by `TelePyro+` to `Style.DEFAULT` (or `link_style=...`) to prevent `ValueError` |

---

### 4.2 Button Label Sanitization (`sanitize_button_text`)

Telegram's `RichMessageButton` spec permits **only plain text, `RichTextCustomEmoji`, and `RichTextDateTime`** in button labels (passing `bold()`, `italic()`, `code()`, etc. triggers Telegram API errors).

`sanitize_button_text(text)` (and internal alias `_sanitize_button_text`):
- Runs **automatically** inside all 10 rich button builders plus `inline_btn()` and `reply_btn()`.
- Unwraps unsupported `RichText*` nodes (`bold`, `italic`, `underline`, `strike`, `spoiler`, `code`, `link`, `marked`, `subscript`, `superscript`, etc.) into merged plain strings.
- Preserves `RichTextCustomEmoji` and `RichTextDateTime` (flattening any nested bold/italic inside `date_time.text` too).
- When targeting `InlineKeyboardButton` or `KeyboardButton`, the first `RichTextCustomEmoji.custom_emoji_id` is also auto-promoted into `icon_custom_emoji_id` if you did not pass `icon_custom_emoji_id=` manually.

```python
# Bold & italic are safely stripped; custom_emoji stays intact!
b = tp.btn(
    ["Hot ", tp.bold([tp.italic("Deal"), " "]), tp.custom_emoji("5368324170671202286", "🔥")],
    "deal_1",
    style=tp.Style.PRIMARY,
)
# b.text == ["Hot Deal ", RichTextCustomEmoji(...)]
```

---

### 4.3 Rich Message Button Builders (`InputRichBlockButtons`)

All signatures default to `style=Style.DEFAULT` (including `url_btn()` so non-callback buttons never accidentally carry `Style.LINK`):

- `btn(text, callback_data, style=Style.DEFAULT)` — callback (`1–64` UTF-8 bytes)
- `link_btn(text, callback_data)` — callback with `Style.LINK`
- `url_btn(text, url, style=Style.DEFAULT)` — `http://`, `https://`, or `tg://` link
- `webapp_btn(text, url, style=Style.DEFAULT)` — Telegram Mini App (`types.WebAppInfo`)
- `login_btn(text, url, *, forward_text=None, bot_username=None, request_write_access=None, style=Style.DEFAULT)` — Login Widget (`types.LoginUrl`)
- `switch_inline_btn(text, query="", style=Style.DEFAULT)` — pick another chat for inline query
- `switch_inline_here_btn(text, query="", style=Style.DEFAULT)` — open inline query in current chat
- `switch_inline_chosen_btn(text, *, query=None, allow_user_chats=None, allow_bot_chats=None, allow_group_chats=None, allow_channel_chats=None, style=Style.DEFAULT)` — inline picker restricted by peer type
- `copy_btn(text, copy_text, style=Style.DEFAULT)` — clipboard copy (`<= 256` chars)
- `disabled_btn(text, style=Style.DEFAULT)` — visual-only inert label

#### Row & Auto-Grid Builders
- **`buttons(*btns, align=None) -> types.InputRichBlockButtons`**
  - Accepts `1–8` `RichMessageButton` arguments **or** a single list/tuple `[b1, b2, ...]`.
  - `align` may be `None`, `'left'`, `'center'`, or `'right'`.
  - Raises clear **`ValueError`** on `0` or `> 8` buttons or invalid `align` (instead of raw `AssertionError`), and **`TypeError`** if passed `InlineKeyboardButton` instead of `RichMessageButton`.
- **`button_grid(btns, cols=2, *, align=None, pattern=None) -> list[types.InputRichBlockButtons]`** *(alias: `buttons_grid`)*
  - Splits any iterable of `RichMessageButton` into valid rows (`1 <= cols <= 8`). Returns `[]` if `btns` is empty.
  - Supports custom row patterns such as `pattern=(1, 2)` (1 button on row 1, then 2 per row afterward).

```python
items = [tp.btn(f"Option {i}", f"opt_{i}") for i in range(1, 8)]

card = tp.message(
    tp.para("Pick an option:"),
    tp.button_grid(items, pattern=(1, 2), align="center"),  # Row sizes: 1, 2, 2, 2
)
```

---

### 4.4 Classic Inline Keyboard Builders & Converters (`InlineKeyboardButton` / `InlineKeyboardMarkup`)

Use these whenever you need `user_id` profile links, `pay=True` Stars checkout, `callback_game`, `requires_password=True`, `icon_custom_emoji_id`, media captions, or `edit_message_reply_markup`:

- **`inline_btn(text, callback_data=None, *, style=Style.DEFAULT, link_style=Style.DEFAULT, icon_custom_emoji_id=None, url=None, user_id=None, pay=None, callback_game=None, requires_password=None, web_app=None, login_url=None, switch_inline_query=None, switch_inline_query_current_chat=None, switch_inline_query_chosen_chat=None, copy_text=None, disabled=None) -> types.InlineKeyboardButton`**
  - Accepts plain `str`, formatted `RichTextArg` (auto-sanitized), or `[tp.custom_emoji(id, alt), " Label"]` (auto-sets `icon_custom_emoji_id`).
  - Convenient shorthands: accepts `str` for `copy_text`, `web_app`, `login_url`, and `bool` for `callback_game` / `disabled`.
  - Safely maps `Style.LINK -> link_style` (`Style.DEFAULT`).
  - Enforces **exactly one action** (`ValueError` otherwise) and requires `callback_data` when `requires_password=True`.
- **Semantic Shortcuts:**
  - `user_profile_btn(text, user_id, *, style=Style.DEFAULT, icon_custom_emoji_id=None)`
  - `pay_btn(text="Pay", *, style=Style.SUCCESS, icon_custom_emoji_id=None)`
  - `game_btn(text="Play", *, style=Style.PRIMARY, icon_custom_emoji_id=None)`
- **Converters & Markup Builders:**
  - `to_inline_keyboard_button(btn_obj, *, link_style=Style.DEFAULT) -> types.InlineKeyboardButton` — converts `RichMessageButton` or sanitizes `InlineKeyboardButton`.
  - `to_inline_keyboard(source, *, link_style=Style.DEFAULT, cols=None) -> types.InlineKeyboardMarkup | None` — accepts `InputRichMessage`, `InputRichBlockButtons`, `InlineKeyboardMarkup`, single button, or mixed sequences of rows/buttons. Returns `None` if no buttons exist.
  - `inline_markup(*rows, cols=None, link_style=Style.DEFAULT) -> types.InlineKeyboardMarkup` — accepts mixed `tp.buttons(...)`, `tp.inline_btn(...)` lists, flat buttons, `InputRichMessage`, or `InlineKeyboardMarkup`; raises `ValueError` if empty.
  - `to_rich_button(btn_obj, *, user_id_as_url=True)` & `from_inline_keyboard(source, *, align=None, user_id_as_url=True, cols=None)` *(alias: `to_rich_buttons`)* — bidirectional conversion from `InlineKeyboardMarkup` / `InlineKeyboardButton` into `tp.buttons(...)` rows.
  - `style_keyboard(source, *, mapper=None, semantic=False, primary_keywords=None, success_keywords=None, danger_keywords=None, single_primary=False, overwrite=False, link_style=Style.DEFAULT)` — restyles an existing keyboard cleanly with `Style.LINK -> DEFAULT` and optional single-CTA softening.
  - `attach_markup(msg, reply_markup)`, `get_attached_markup(msg)`, `hybrid_message(*items, reply_markup=None, prefer_rich_buttons=False)`, and `patch_kurigram()` — seamless Rich + Native `InlineKeyboardMarkup` composition plus automatic Kurigram `InlineKeyboardButton.write()` fixes (`requires_password`, numeric-string `user_id`, unseen `PeerIdInvalid` `tg://user?id=` fallback).
  - `check_inline_keyboard(markup, *, is_invoice=False, is_game=False)` & `validate_inline_keyboard(...)` — pre-flight validation of native `InlineKeyboardMarkup` constraints (`pay=True`, `callback_game`, `Style.LINK`, `requires_password`).

```python
kb = tp.inline_markup(
    [tp.user_profile_btn("👤 Open Student Profile", 123456789, style=tp.Style.PRIMARY)],
    [
        tp.pay_btn("⭐ Pay 50 Stars"),
        tp.inline_btn("🔒 Reset", "reset_all", requires_password=True, style=tp.Style.DANGER),
    ],
    tp.buttons(tp.link_btn("Auto Safe", "a1"), tp.copy_btn("Copy ID", "12345")),
)
```

---

### 4.5 Reply Keyboard Builders (`KeyboardButton` / `ReplyKeyboardMarkup`)

- **`reply_btn(text, *, style=Style.DEFAULT, link_style=Style.DEFAULT, icon_custom_emoji_id=None, request_contact=None, request_location=None, request_poll=None, request_users=None, request_chat=None, request_managed_bot=None, web_app=None) -> types.KeyboardButton`**
- **`reply_keyboard(*rows, resize_keyboard=True, is_persistent=None, one_time_keyboard=None, selective=None, placeholder=None, force_reply=None, cols=None, link_style=Style.DEFAULT) -> types.ReplyKeyboardMarkup`**

```python
kb = tp.reply_keyboard(
    tp.reply_btn("📍 Share Location", request_location=True, style=tp.Style.PRIMARY),
    tp.reply_btn("📞 Share Phone", request_contact=True, style=tp.Style.SUCCESS),
    cols=2,
    placeholder="Choose an action...",
)
```

---

## 5. Media Wrappers & Rich Blocks (`26` Blocks)

### Media Constructors (for Rich Blocks & `html_message`/`markdown_message`)
- `photo_media(media, *, caption="", has_spoiler=None, **kw)` -> `InputMediaPhoto`
- `video_media(media, *, caption="", thumb=None, width=0, height=0, duration=0, supports_streaming=True, has_spoiler=None, **kw)` -> `InputMediaVideo`
- `animation_media(media, *, caption="", thumb=None, width=0, height=0, duration=0, has_spoiler=None, **kw)` -> `InputMediaAnimation`
- `audio_media(media, *, caption="", thumb=None, duration=0, performer="", title="", **kw)` -> `InputMediaAudio`
- `document_media(media, *, caption="", thumb=None, **kw)` -> `InputMediaDocument`
- `voice_media(media, *, caption="", duration=0, **kw)` -> `InputMediaVoiceNote`
- `caption(text, credit=None)` -> `RichBlockCaption`
- `named_media(id, media)` -> `InputRichMessageMedia` (`id` matches `^[A-Za-z0-9_-]{1,64}$`; reference via `tg://photo?id=...`, `tg://video?id=...`, `tg://document?id=...`, `tg://audio?id=...`)

### Rich Blocks (`26` Builders)

| Block Helper | Kurigram Type | Notes |
| :--- | :--- | :--- |
| `para(*parts)` | `InputRichBlockParagraph` | Accepts `str`, `RichText`, or multiple mixed arguments |
| `heading(text, size=2)` | `InputRichBlockSectionHeading` | `size` must be `1–6` (`ValueError` otherwise) |
| `divider()` | `InputRichBlockDivider` | Horizontal rule |
| `footer(text)` | `InputRichBlockFooter` | Small muted footer |
| `anchor_block(name)` | `InputRichBlockAnchor` | Invisible target for `anchor_link()` |
| `photo_block(media, cap=None)` | `InputRichBlockPhoto` | Wraps `photo_media(...)` + optional `caption(...)` |
| `video_block(media, cap=None)` | `InputRichBlockVideo` | Wraps `video_media(...)` |
| `animation_block(media, cap=None)` | `InputRichBlockAnimation` | Wraps `animation_media(...)` |
| `audio_block(media, cap=None)` | `InputRichBlockAudio` | Wraps `audio_media(...)` |
| `document_block(media, cap=None)` | `InputRichBlockDocument` | Wraps `document_media(...)` |
| `voice_block(media, cap=None)` | `InputRichBlockVoiceNote` | Wraps `voice_media(...)` |
| `collage(*blocks, cap=None)` | `InputRichBlockCollage` | Media grid (cannot be empty) |
| `slideshow(*blocks, cap=None)` | `InputRichBlockSlideshow` | Swipeable carousel (cannot be empty) |
| `list_item(*blocks, has_checkbox=None, is_checked=None, value=None, type=None)` | `InputRichBlockListItem` | Item for `bullet_list()` / `ordered_list()` |
| `bullet_list(*items)` | `InputRichBlockList` | Bulleted list or interactive checklist |
| `ordered_list(*items, style="1", start=1)` | `InputRichBlockList` | `style` in `{'1', 'a', 'A', 'i', 'I'}`; accepts `list_item`, blocks, or plain strings |
| `table_cell(text=None, *, is_header=None, colspan=None, rowspan=None, align=None, valign=None)` | `RichBlockTableCell` | Supports cell merging (`colspan`, `rowspan`) & alignment |
| `table(rows, *, bordered=None, striped=None, compact=None, cap=None)` | `InputRichBlockTable` | Rich table |
| `details(summary, *blocks, is_open=None)` | `InputRichBlockDetails` | Collapsible accordion section |
| `blockquote(*blocks, credit=None)` | `InputRichBlockBlockQuotation` | Multi-block quote with attribution |
| `expandable_quote(text, credit=None)` | `InputRichBlockExpandableBlockQuotation` | Collapsed quote with "Show more" |
| `pull_quote(text, credit=None)` | `InputRichBlockPullQuotation` | Prominent editorial quote |
| `preformatted(text, language=None)` | `InputRichBlockPreformatted` | Syntax-highlighted code block |
| `map_block(latitude, longitude, *, zoom=None, width=None, height=None, cap=None)` | `InputRichBlockMap` | Map preview (`zoom 0–24`, `w/h 0–10000`, `w+h <= 10000`, ratio `<= 20`) |
| `math_block(expression)` | `InputRichBlockMathematicalExpression` | Centered LaTeX math block |
| `thinking(text)` | `InputRichBlockThinking` | Animated chain-of-thought block (**drafts only** via `tp.stream()`) |

---

## 6. Message & Inline Query Builders (`tp.message()` Guards)

- **`message(*blocks, media=None, rtl=None, skip_entity_detection=None) -> types.InputRichMessage`** *(alias: `blocks_message`)*
  - **Built-in `_normalize_message_blocks()` protection:**
    1. `InputRichBlock` items pass directly.
    2. Nested block-based `InputRichMessage`s (e.g., `tp.text("...")`, `tp.card(...)`) are **unwrapped automatically** into their child blocks — preventing `InputRichMessage.write() got an unexpected keyword argument 'photos'`.
    3. Bare `str` or `RichText` items (or a sequence of only `str`/`RichText`) are **auto-wrapped in `para(...)`**.
    4. Lists/tuples of blocks (such as `tp.button_grid(...)` without `*` unpacking) are **flattened cleanly**; empty sequences (`[]`) are ignored.
    5. `html_message()`, `markdown_message()`, unwrapped `list_item()`, bare `RichMessageButton`, `InlineKeyboardButton`, `InlineKeyboardMarkup`, `ReplyKeyboardMarkup`, or arbitrary wrong types raise an immediate, explicit **`TypeError`**.
- **`html_message(html, *, media=None, rtl=None, skip_entity_detection=None)`**
- **`markdown_message(md, *, media=None, rtl=None, skip_entity_detection=None)`**
- **`text(content)`** *(alias: `text_message`)* — single-paragraph shortcut `InputRichMessage(blocks=[para(content)])`
- **`inline_rich_content(msg)`** -> `types.InputRichMessageContent`
- **`inline_rich_article(title, msg, *, id=None, description=None, url=None, reply_markup=None, thumb_url=None, thumb_width=0, thumb_height=0)`** -> `types.InlineQueryResultArticle`

---

## 7. Typography & Smart Micro-Layouts (`16` Helpers)

Implemented in [src/telepyro_plus/formatting.py](src/telepyro_plus/formatting.py):

| Helper | Signature & Behavior |
| :--- | :--- |
| `small_caps(text)` | Converts ASCII letters to Unicode small caps (`"Panel"` -> `"ᴘᴀɴᴇʟ"`). Returns `str`. |
| `badge(label, kind="info", *, icon=None, style="bold")` | Status chip list `[emoji, pill]` supporting `kind` in `'ok'`, `'success'`, `'live'`, `'warn'`, `'pending'`, `'beta'`, `'err'`, `'danger'`, `'locked'`, `'info'`, `'pro'`. |
| `pill(text, *, icon="", style="marked")` | Inline styled chip (`style`: `'marked'`, `'code'`, `'bold'`, `'italic'`). |
| `price(amount, old_amount=None, *, currency="₹")` | `[bold(currency+amount), " ", strike(currency+old_amount)]`. |
| `kbd(*keys, sep=" + ")` | Inline code shortcut chips: `[code("Ctrl"), " + ", code("K")]`. |
| `secret(value, *, label=None)` | `[bold(f"{label}: "), spoiler(value)]` (or `[spoiler(value)]`). |
| `countdown(dt, *, prefix="", fallback_text=None)` | Live relative Telegram timer (`fmt="r"`). `dt` accepts `datetime` or `timedelta`. |
| `timestamp(dt, *, fmt="wDt", fallback_text=None)` | Returns `RichTextDateTime` with localized format (`wDt`, `D`, `t`, etc.). |
| `mention_id(name, user_id)` | Returns `RichTextUrl` linking to `tg://user?id={int(user_id)}`. |
| `msg_link(label, chat_id, message_id=None)` | Handles `@username`, numeric `-100...` supergroups (`https://t.me/c/...`), or group IDs. |
| `breadcrumbs(*items, sep=" › ")` | Returns `InputRichBlockParagraph` bolding the active/last item. |
| `rating(score, *, max_score=5, filled="★", empty="☆", show_score=True)` | Returns visual rating `[stars, " ", code("4.5/5")]`. |
| `meter(label, percent, *, width=10, filled_char="█", empty_char="░")` | Returns `InputRichBlockParagraph` (`CPU [██████░░░░] 60%`). |
| `timeline(steps)` | Vertical milestone connector paragraph. Each entry is `(title, detail)` or `(status, title, detail)` (`'done'`, `'active'`, `'pending'`, `'error'`, or custom emoji). |
| `tree(data, *, root=None)` | Renders nested `dict`/`list` hierarchy inside `preformatted(..., language="text")`. |
| `diff_block(before, after, *, fromfile="before", tofile="after")` | Unified diff inside `preformatted(..., language="diff")`. |

---

## 8. Premium Composable UI Components (`10` Components)

Implemented in [src/telepyro_plus/components.py](src/telepyro_plus/components.py):

- **`callout(body, *, title=None, kind="info", icon=None, credit=None, expandable=False)`** — Styled quote box (`blockquote` or `expandable_quote`) with icons for `info`, `tip`, `warn`, `warning`, `danger`, `error`, `success`, `pin`.
- **`kv_table(items, *, key_header=None, val_header=None, bordered=False, striped=True, compact=True, bold_keys=True, code_values=False, cap=None)`** — 2-column summary table (right-aligned values).
- **`accordion(sections, *, open_first=False, open_indices=None)`** — List of `InputRichBlockDetails` from `[(summary, body), ...]`.
- **`card(title, *, subtitle=None, blocks=(), buttons_rows=(), footer_text=None, heading_size=2, show_divider=True, rtl=None)`** — Complete structured card message.
- **`confirm_card(title, body, *, confirm_data, cancel_data="cancel", confirm_label="Confirm", cancel_label="Cancel", danger=True, warning=None, footer_text=None)`** — Confirmation card with `Style.DANGER`/`SUCCESS` + centered `Style.DEFAULT` Cancel button.
- **`ToggleOption(key, label, icon="", on_text="ON", off_text="OFF")` & `toggle_rows(options, state, *, prefix="tog:", columns=2, on_emoji="🟢", off_emoji="🔴", on_style=Style.SUCCESS, off_style=Style.DANGER)`** — Stateful ON/OFF button grid (`1–8` columns).
- **`TabItem(id, label, icon="")` & `tab_bar(tabs, active_id, *, prefix="tab:", active_style=Style.PRIMARY, inactive_style=Style.DEFAULT, align="center")`** — Active-tab navigation row highlighting active tab (`• Label •`).
- **`bento_grid(hero=None, tiles=(), *, columns=2, bordered=True, striped=False, compact=True, cap=None)`** — Multi-column KPI grid table with `colspan` header and odd-row spanning.
- **`comparison_table(headers, rows_data, *, bordered=True, striped=True, compact=True, cap=None)`** — Feature comparison table (left-aligned column 0, centered remaining columns).
- **`patch_message(msg, *, prepend=(), append=(), replace_buttons=None, footer_text=None)`** — Clones a block-based `InputRichMessage` while prepending/appending blocks or replacing buttons/footer cleanly.

---

## 9. Stateful UI, SQLite CallbackStore, Router & Inspection

Implemented in [src/telepyro_plus/ui.py](src/telepyro_plus/ui.py) & [src/telepyro_plus/router.py](src/telepyro_plus/router.py):

### `CallbackStore` & `CallbackEntry(action, data, owner_id, expires_at)`
Bypass Telegram's 64-byte `callback_data` ceiling safely:
- `CallbackStore(*, prefix="tp:", default_ttl=3600.0, db_path=None)` — Set `db_path="callbacks.db"` to store tokens in SQLite table `telepyro_callbacks` across bot restarts.
- `put(action, data=None, *, owner_id=None, ttl=None) -> str` — Generates compact `< 64`-byte token.
- `button(label, action, data=None, *, owner_id=None, ttl=None, style=Style.DEFAULT) -> RichMessageButton`
- `resolve(token_or_cq, *, user_id=None) -> CallbackEntry | None` — Raises `PermissionError` if `owner_id` mismatches `user_id`.
- `pop(token_or_cq, *, user_id=None) -> CallbackEntry | None` — Resolves and deletes token atomically.

### `Router` & `CallbackContext`
- `Router(*, store=None, prefix="rt:", default_ttl=3600.0, default_cooldown=0.0, default_owner_only=False)`
- `@router.action(name, *, owner_only=None, cooldown=None, auto_answer=False)` — Supports both 1-arg `async def fn(ctx: CallbackContext)` and 3-arg `async def fn(client, cq, data)`.
- `router.btn(label, action_name, data=None, *, owner_id=None, ttl=None, style=Style.DEFAULT)`
- `await router.dispatch(client, cq) -> bool` — Enforces `owner_only`, per-user `cooldown`, expired/unknown token alerts, and `auto_answer`.
- `router.attach(app, *, group=0)` — Registers `CallbackQueryHandler` on Kurigram `Client`.

### `Paginator`
- `Paginator(items, *, per_page=5, prefix="page:", title=None, headers=None, row_mapper=None, bordered=True, striped=True, extra_rows=None)`
- Properties & methods: `.total_pages`, `.clamp(page)`, `.parse_page(callback_data) -> int | None`, `.render(page=1) -> InputRichMessage`.

### `ProgressCard`
- `ProgressCard(title, *, steps=None, bar_width=12, min_interval=1.0)`
- `await card.start(client, chat_id, *, status="Starting...", is_bot=None, **send_kw)`
- `await card.update(percent, status, *, completed_steps=None, buttons_row=None, force=False)`
- `await card.finish(status="Completed!", *, buttons_row=None)`

### `PollView`
- `PollView(question, options, *, prefix="poll:", title="📊 Live Poll", multi_select=False, allow_change=True, bar_width=10)` (`2–12` options)
- `.vote(user_id, option_idx) -> str`, `.parse_option(callback_data) -> int | None`, `.results() -> list[tuple[str, int, float]]`, `.total_voters`, `.render(*, extra_rows=(), footer_text=None)`.

### Inspection & Editing Clone
- `preview(msg, *, width=56) -> str` — Box-framed ASCII preview of any `InputRichMessage`.
- `from_rich_message(rich_msg) -> types.InputRichMessage` — Converts a received `types.RichMessage` (including nested media/blocks/buttons) back into an editable `InputRichMessage`.

---

## 10. Delivery, Media Wrappers, Markup Editing, Scheduling & Streaming

Implemented in [src/telepyro_plus/delivery.py](src/telepyro_plus/delivery.py):

### Client & Effect Utilities
- Numeric-string chat ID safety: `"-1001234567890"` is auto-converted to `int` everywhere; `@username` passes untouched.
- `await is_bot_client(client) -> bool`
- `await get_effects(client) -> list[types.AvailableEffect]`

### Sending, Editing, Replying & Answering
- **`await send(client, chat_id, msg, *, fallback_text=None, is_bot=None, reply_markup=None, disable_notification=None, reply_parameters=None, effect_id=None, message_thread_id=None, direct_messages_topic_id=None, ephemeral_message_parameters=None, protect_content=None, business_connection_id=None, allow_paid_broadcast=None, suggested_post_parameters=None, schedule_date=None, split_on_fallback=False)`**
  - Bots (`schedule_date is None`): sends via `client.send_rich_message()`.
  - Bots with `schedule_date` set, or user accounts: compiles UTF-16 `entities` + styled `InlineKeyboardMarkup` (coercing `Style.LINK -> DEFAULT`) via `client.send_message()`. Supports `split_on_fallback=True` for splitting `> 4096`-char fallback messages on newline/word boundaries with buttons on the final chunk.
- **`await edit(client_or_target, chat_id_or_msg=None, message_id=None, msg=None, *, fallback_text=None, is_bot=None, reply_markup=None, link_preview_options=None, schedule_date=None, business_connection_id=None, show_caption_above_media=None, disable_web_page_preview=None, suppress_not_modified=False)`**
  - Accepts `edit(client, chat_id, msg_id, msg)`, `edit(callback_query, msg)`, or `edit(sent_message, msg)`.
- **`await safe_edit(..., max_flood_wait=10.0, **kw)`** — Defaults `suppress_not_modified=True` and sleeps + retries on short `FloodWait` / `FloodPremiumWait`.
- **`await edit_markup(client_or_target, chat_id_or_markup=_UNSET, message_id=None, markup=_UNSET, *, schedule_date=None, suppress_not_modified=True)`**
  - Calls `client.edit_message_reply_markup()` accepting `InlineKeyboardMarkup`, `tp.buttons(...)`, `tp.button_grid(...)`, `InputRichMessage`, or `None` (to remove keyboard). Sanitizes `Style.LINK -> DEFAULT` automatically.
- **`await reply(message_obj, msg, ...)`** / **`await answer(message_obj, msg, ...)`** (`answer` avoids quoting and preserves `message_thread_id`, `direct_messages_topic_id`, `business_connection_id`).
- **`await quick(client, chat_id, plain_text, **kw)`** / **`await quick_edit(...)`**.

### Media & Copy Wrappers
All four accept either a `str` caption **or** a full `InputRichMessage` as `caption_or_msg` (automatically extracting `<= 1024`-char caption, UTF-16 `caption_entities`, and colored `InlineKeyboardMarkup` on bots — or degrading buttons cleanly to `[Label]` caption text without `reply_markup` on user accounts):

- **`await send_photo(client, chat_id, photo, caption_or_msg=None, *, caption=None, parse_mode=None, caption_entities=None, reply_markup=None, is_bot=None, has_spoiler=None, ttl_seconds=None, disable_notification=None, message_thread_id=None, direct_messages_topic_id=None, ephemeral_message_parameters=None, effect_id=None, show_caption_above_media=None, reply_parameters=None, schedule_date=None, protect_content=None, view_once=None, business_connection_id=None, allow_paid_broadcast=None, suggested_post_parameters=None, **extra_kw)`**
- **`await send_document(client, chat_id, document, caption_or_msg=None, *, ..., thumb=None, file_name=None, force_document=None, ...)`**
- **`await send_video(client, chat_id, video, caption_or_msg=None, *, ..., has_spoiler=None, ttl_seconds=None, view_once=None, duration=0, width=0, height=0, thumb=None, file_name=None, supports_streaming=True, show_caption_above_media=None, ...)`**
- **`await copy_message(client, chat_id, from_chat_id, message_id, caption_or_msg=None, *, ..., reply_markup=_UNSET, ...)`** — Safecasts both `chat_id` and `from_chat_id`; omits `reply_markup` when unset so original buttons are preserved, clears when explicit `reply_markup=None`, or replaces with converted/sanitized `InlineKeyboardMarkup`.

### Auto-Expiring & Streaming Drafts
- **`await send_temp(client, chat_id, msg, *, ttl=30.0, on_expire="edit", expired_msg=None, is_bot=None, **send_kw) -> TempMessageHandle`** — Wait with `await handle.wait()` or abort with `handle.cancel()`.
- **`tp.stream(client, chat_id, *, draft_id=None, message_thread_id=None, can_stop=None, keep_on_stop=None, min_interval=0.35, is_bot=None, auto_finalize=True, keep_thinking=False, final_blocks=None, **final_send_kwargs) -> DraftStream`**
  - Context-manager methods: `await s.think(text, append=False, force=False)`, `await s.set_text(text, force=False)`, `await s.append(chunk, force=False)`, `await s.update(rich_msg, force=False)`, `await s.finalize(msg=None, extra_blocks=None, **send_kw)`.
  - Automatically omits raw `InputRichBlockThinking` on permanent finalize (converted optionally via `keep_thinking="details"` or `"quote"`).

### Drop-In Legacy Upgrade Wrappers (`rich_send`, `rich_edit`, `rich_reply`, `rich_answer`)
Accept either an `InputRichMessage` **or** legacy HTML/Markdown/plain text paired with `reply_markup=` (`InlineKeyboardMarkup`, `ReplyKeyboardMarkup`, `tp.buttons(...)`) and/or `bot_api_keyboard=` (`{"inline_keyboard": ...}` or `{"keyboard": ...}`):
- **`await rich_send(client, chat_id, content, *, parse_mode=None, reply_markup=None, bot_api_keyboard=None, auto_style=False, single_primary=False, align=None, title=None, subtitle=None, footer_text=None, user_id_as_url=False, **send_kw)`**
- **`await rich_edit(client_or_target, chat_id_or_content=None, message_id=None, content=None, *, parse_mode=None, reply_markup=None, bot_api_keyboard=None, auto_style=False, single_primary=False, align=None, title=None, subtitle=None, footer_text=None, user_id_as_url=False, suppress_not_modified=True, max_flood_wait=10.0, **edit_kw)`**
- **`await rich_reply(message_obj, content, *, parse_mode=None, reply_markup=None, bot_api_keyboard=None, auto_style=False, single_primary=False, align=None, title=None, subtitle=None, footer_text=None, user_id_as_url=False, **reply_kw)`**
- **`await rich_answer(message_obj, content, *, parse_mode=None, reply_markup=None, bot_api_keyboard=None, auto_style=False, single_primary=False, align=None, title=None, subtitle=None, footer_text=None, user_id_as_url=False, **answer_kw)`**

---

## 11. Broadcast Studio Cards, Effects & Batch Runner

Implemented in [src/telepyro_plus/broadcast.py](src/telepyro_plus/broadcast.py):

- **`await pick_effect(client, emoji=None, *, include_premium=False) -> types.AvailableEffect | None`** — Prefers non-premium effects when `include_premium=False`.
- **Presets:**
  - `promo_card(title, description, *, badge_text="LIMITED OFFER", badge_kind="pro", new_price=None, old_price=None, currency="₹", ends_at=None, coupon=None, media_block=None, cta_buttons=(), footer_text=None)`
  - `release_card(version, *, title="New Release Available", highlights=..., changes=(), before=None, after=None, cta_buttons=(), footer_text=None)`
  - `alert_card(title, message_text, *, level="warn", eta_steps=(), ends_at=None, cta_buttons=(), footer_text=None)`
  - `digest_card(title, sections, *, subtitle=None, summary_stats=None, cta_buttons=(), footer_text=None)`
- **Batch Engine (`Broadcaster` & `broadcast()`):**
  - `await broadcast(client, targets, msg_or_builder, *, dry_run=False, rate_limit=25.0, max_flood_wait=60.0, is_bot=None, admin_chat_id=None, progress_interval=2.0, cancel_event=None, cancel_callback_data=None, on_progress=None, **send_kw) -> BroadcastReport`
  - Handles `EffectChatInvalid` (auto-retries without `effect_id`), `FloodWait`/`FloodPremiumWait` retries, dead peer categorization (`.blocked`, `.deactivated`, `.invalid`, `.dead_ids`, `.failed`), cooperative cancellation, `dry_run=True` schema validation without sending, live admin `ProgressCard`, and reporting methods: `report.to_dict()`, `report.to_json()`, `report.to_csv()`, `report.to_document()`, `report.to_card()`.

---

## 12. Pre-Flight Validation (`validate` / `check`)

Implemented in [src/telepyro_plus/validate.py](src/telepyro_plus/validate.py):

- Constants & Exceptions: `MAX_RICH_MESSAGE_CHARS = 32768`, `RichValidationError(errors)` (`.errors` list)
- `check(msg, *, for_draft=False) -> list[str]` — non-raising diagnostics
- `validate(msg, *, for_draft=False) -> InputRichMessage` — raises `RichValidationError` if any checks fail

Checks enforced:
1. Valid `InputRichMessage` with **exactly one** of `blocks`, `html`, or `markdown`.
2. `media` forbidden with `blocks`; `media[i].id` must match `^[A-Za-z0-9_-]{1,64}$`.
3. Top-level & nested block types must be valid `InputRichBlock` subclasses (and not bare `InputRichBlockListItem`).
4. `InputRichBlockThinking` allowed **only** when `for_draft=True`.
5. Button rules: `1–8` per row; valid `align` (`left|center|right`); single action per button; `Style.LINK` only when `callback_data` is set; `callback_data` `1–64` UTF-8 bytes; `copy_text <= 256` chars; URL starts with `http://`, `https://`, or `tg://`; button label contains **no disallowed `RichText` formatting** and is non-empty.
6. Heading size `1–6`; ordered list style `'1'|'a'|'A'|'i'|'I'`; non-empty lists, collages, slideshows, and tables; map `zoom 0–24`, width/height `0–10000`, `w + h <= 10000`, aspect ratio `<= 20`.
7. `custom_emoji_id` numeric digits; inline `link` URL starts with `http://`, `https://`, `tg://`, or `#`; total text length `<= 32768`.

---

## 13. Fallback Compilation, HTML Exporter & JSON Template Engine

### Fallback Compilers ([src/telepyro_plus/fallback.py](src/telepyro_plus/fallback.py))
- `TELEGRAM_MAX_TEXT_LENGTH = 4096` / `TELEGRAM_MAX_CAPTION_LENGTH = 1024`
- `FallbackResult(text, entities, reply_markup)`
- `flatten_to_entities(rich_message, *, include_buttons=True, max_length=4096)` — Computes accurate UTF-16 code-unit offsets/lengths (`BOLD`, `ITALIC`, `UNDERLINE`, `STRIKETHROUGH`, `SPOILER`, `CODE`, `PRE`, `BLOCKQUOTE` + `expandable=True`, `TEXT_LINK`, `MENTION`, `TEXT_MENTION`, `CUSTOM_EMOJI`, `DATE_TIME`, `TON_ADDRESS`, `HASHTAG`, `BOT_COMMAND`, `PHONE_NUMBER`, `EMAIL`, `CASHTAG`, `BANK_CARD`), truncates safely inside `max_length`, and extracts `InlineKeyboardMarkup`.
- `to_caption(rich_message, *, include_buttons=True, max_length=1024)` — Media caption wrapper over `flatten_to_entities()`.
- `flatten_message(rich_message) -> str` — Markdown-readable plain string.
- `split_fallback_text(text, *, max_length=4096) -> list[str]` — Line/word boundary chunker.
- `to_html(rich_message) -> str` — Exports block trees into Bot API 10.1+ Rich HTML tags (`<p>`, `<h1..h6>`, `<hr/>`, `<footer>`, `<mark>`, `<tg-emoji>`, `<tg-math>`, `<tg-math-block>`, `<tg-thinking>`, `<tg-time>`, `<aside>`, `<blockquote expandable>`, `<details>`, `<table>`, `<tg-button-row>`).

### JSON / Dict Template Engine ([src/telepyro_plus/templates.py](src/telepyro_plus/templates.py))
- **`render_template(spec, context=None, *, validate_msg=True) -> types.InputRichMessage`** (accepts JSON `str` or `dict`, supports `{{var}}` and nested `{{user.plan}}`)
- **`from_dict(spec, *, validate_msg=True)`** & **`to_dict(msg) -> dict[str, Any]`**

Supported Template Schema Keys:
- **Top-level:** `"html"` | `"markdown"` | `"title"` (auto-card mode: `"subtitle"`, `"blocks"`, `"buttons"`, `"footer"`, `"heading_size"`, `"show_divider"`) | `"blocks"`, plus `"rtl"` and `"skip_entity_detection"`.
- **RichText `"type"` values:** `"bold"`, `"italic"`, `"underline"`, `"strike"`, `"spoiler"`, `"code"`, `"marked"`, `"subscript"`, `"superscript"`, `"link"` (`url`), `"mention"` (`username`), `"mention_id"` (`user_id`), `"custom_emoji"` (`custom_emoji_id`, `alternative_text`), `"hashtag"`, `"bot_command"`, `"phone_number"`, `"email"`, `"cashtag"`, `"bank_card"`, `"ton_address"`, `"date_time"` (`date`, `fmt`), `"anchor_target"`, `"anchor_link"`, `"footnote_ref"`, `"footnote_link"`, `"math_inline"` (`expression`), `"inline_button"` (`button`), `"badge"` (`label`, `kind`, `icon`), `"price"` (`amount`, `old_amount`, `currency`).
- **Block `"type"` values:** `"para"`, `"heading"`, `"divider"`, `"footer"`, `"anchor"`, `"preformatted"`, `"math_block"`, `"pull_quote"`, `"expandable_quote"`, `"blockquote"`, `"callout"`, `"details"`, `"accordion"`, `"kv_table"`, `"table"`, `"bullet_list"`, `"ordered_list"`, `"map"`, `"photo"`, `"buttons"`.
- **Button keys:** `"text"`, `"style"` (`"default"|"primary"|"success"|"danger"|"link"`), and one of `"callback_data"`, `"url"`, `"web_app"`, `"switch_inline_query"`, `"switch_inline_query_current_chat"`, `"copy_text"`, `"disabled"`.

### Legacy HTML, Semantic Auto-Styling & Bot API Bridge ([src/telepyro_plus/compat.py](src/telepyro_plus/compat.py))
- **`infer_button_style(text, callback_data=None, *, primary_keywords=None, success_keywords=None, danger_keywords=None) -> Style`** — Predictably assigns `PRIMARY`, `SUCCESS`, `DANGER`, or `DEFAULT` from label/callback keywords.
- **`auto_style(target, *, mapper=None, semantic=True, primary_keywords=None, success_keywords=None, danger_keywords=None, single_primary=False, overwrite=False, link_style=Style.DEFAULT)`** — Works in place or returns restyled buttons/markups/`InputRichMessage` (including attached native markup).
- **`split_inline_keyboard(source, *, user_id_as_url=False, align=None) -> tuple[list[InputRichBlockButtons], InlineKeyboardMarkup | ReplyKeyboardMarkup | None]`** — Separates rows convertible into `tp.buttons()` from native-only rows (`user_id` when `user_id_as_url=False`, `pay=True`, `callback_game`, `requires_password=True`, `ReplyKeyboardMarkup`).
- **`from_bot_api_button(spec, *, as_rich=None, user_id_as_url=False)`**, **`from_bot_api_dict(payload, *, as_rich=False, user_id_as_url=False, align=None, semantic=False, single_primary=False, overwrite=False)`**, **`from_bot_api_buttons(payload, *, user_id_as_url=True, align=None, semantic=False, single_primary=False, overwrite=False) -> list[InputRichBlockButtons]`** — Converts raw Bot API `{"inline_keyboard": [...]}` or `{"keyboard": [...]}` dicts directly into `InlineKeyboardMarkup`, `ReplyKeyboardMarkup`, rich button rows, or hybrid rich + residual native markup.
- **`html_to_blocks(html_text, *, split_paragraphs=True)`**, **`from_html(html_text, *, title=None, subtitle=None, reply_markup=None, bot_api_keyboard=None, auto_style_buttons=False, single_primary=False, align=None, footer_text=None, user_id_as_url=False, rtl=None, skip_entity_detection=None, split_paragraphs=True)`**, and **`upgrade_message(content, *, parse_mode=None, reply_markup=None, bot_api_keyboard=None, auto_style_buttons=False, single_primary=False, align=None, title=None, subtitle=None, footer_text=None, user_id_as_url=False, rtl=None)`** — Compiles Telegram HTML tags (`<b>`, `<i>`, `<u>`, `<s>`, `<code>`, `<pre>`, `<a href>`, `<tg-spoiler>`, `<tg-emoji>`, `<tg-time>`, `<blockquote>`) + mixed keyboards into hybrid Rich `InputRichMessage` cards.

---

## 14. Protocol Constraints & Common Pitfalls

Even with every Python-level bug solved, Telegram's MTProto / Kurigram `2.2.28` schema enforces these server-side rules:

1. **`RichMessageButton` cannot carry `user_id`, `pay=True`, `callback_game`, or `requires_password`** — Always use `tp.inline_btn` / `tp.user_profile_btn` / `tp.pay_btn` / `tp.game_btn` + `tp.inline_markup()` for those.
2. **Reply Keyboard `request_*` options** (`request_contact`, `request_location`, `request_poll`, `request_users`, `request_chat`, `request_managed_bot`) only work on `ReplyKeyboardMarkup` (`tp.reply_btn()` + `tp.reply_keyboard()`).
3. **`send_rich_message` lacks `schedule_date`** — Passing `schedule_date=` to `tp.send()` works cleanly because `TelePyro+` detects it and sends scheduled messages via `client.send_message()` with compiled UTF-16 entities + `InlineKeyboardMarkup`.
4. **Userbots (`is_bot=False`)** — Telegram silently drops or rejects `InputRichMessage` and interactive inline buttons on user accounts; `TelePyro+` degrades them cleanly into formatted plain text + entity formatting.
5. **Visual Tint/Opacity** — Exact background tint and text contrast for `DEFAULT` / `PRIMARY` / `SUCCESS` / `DANGER` / `LINK` are rendered client-side by each Telegram app.

---

## 15. Full Production Bot Template

### Complete Minimal Bot Pattern
```python
from datetime import timedelta
from pyrogram import Client, filters
import telepyro_plus as tp

app = Client("bot", api_id=..., api_hash="...", bot_token="...")
router = tp.Router(store=tp.CallbackStore(db_path="callbacks.db"))

@app.on_message(filters.command("start"))
async def start(client, message):
    msg = tp.card(
        "Control Hub",
        subtitle="Powered by TelePyro+ v1.2.0",
        blocks=[
            tp.callout("Everything validated before send.", title="Ready", kind="success"),
            tp.kv_table({"Mode": "Production", "Buttons": "Grid + Native"}, code_values=True),
        ],
        buttons_rows=tp.button_grid(
            [
                router.btn("⚡ Details", "show_details", {"uid": message.from_user.id}, style=tp.Style.PRIMARY),
                tp.btn("⏳ Refresh", "refresh", style=tp.Style.SUCCESS),
                tp.link_btn("Docs link", "docs"),
            ],
            cols=2,
            align="center",
        ),
        footer_text="v1.2.0",
    )
    tp.validate(msg)
    await tp.reply(message, msg)

@app.on_message(filters.command("profile"))
async def profile(client, message):
    kb = tp.inline_markup(
        [tp.user_profile_btn("👤 Open Profile", message.from_user.id, style=tp.Style.PRIMARY)],
        [tp.pay_btn("⭐ Support Bot")],
    )
    await tp.send_photo(client, message.chat.id, "banner.png", tp.text("User card:"), reply_markup=kb)

@router.action("show_details", owner_only=True, auto_answer=True)
async def on_details(ctx: tp.CallbackContext):
    await tp.safe_edit(ctx.query, tp.text(f"User ID: {ctx.data['uid']}"))

router.attach(app)
app.run()
```

---

## 16. Complete Alphabetical Export Index (`195` Exports)

Verified from [src/telepyro_plus/__init__.py](src/telepyro_plus/__init__.py):

- **A:** `BroadcastReport`, `Broadcaster`, `CallbackContext`, `CallbackEntry`, `CallbackStore`, `DraftStream`, `FallbackResult`, `MAX_RICH_MESSAGE_CHARS`, `Paginator`, `PollView`, `ProgressCard`, `RichTextArg`, `RichValidationError`, `Router`, `Style`, `TELEGRAM_MAX_CAPTION_LENGTH`, `TELEGRAM_MAX_TEXT_LENGTH`, `TabItem`, `TempMessageHandle`, `ToggleOption`, `accordion`, `alert_card`, `anchor_block`, `anchor_link`, `anchor_target`, `animation_block`, `animation_media`, `answer`, `attach_markup`, `audio_block`, `audio_media`, `auto_style`
- **B–C:** `badge`, `bank_card`, `bento_grid`, `blockquote`, `blocks_message`, `bold`, `bot_command`, `breadcrumbs`, `broadcast`, `btn`, `bullet_list`, `button_grid`, `buttons`, `buttons_grid`, `callout`, `caption`, `card`, `cashtag`, `check`, `check_inline_keyboard`, `code`, `collage`, `comparison_table`, `confirm_card`, `copy_btn`, `copy_message`, `countdown`, `custom_emoji`
- **D–F:** `date_time`, `details`, `diff_block`, `digest_card`, `disabled_btn`, `divider`, `document_block`, `document_media`, `edit`, `edit_markup`, `email`, `expandable_quote`, `flatten_message`, `flatten_to_entities`, `footer`, `footnote_link`, `footnote_ref`, `from_bot_api_button`, `from_bot_api_buttons`, `from_bot_api_dict`, `from_dict`, `from_html`, `from_inline_keyboard`, `from_rich_message`
- **G–M:** `game_btn`, `get_attached_markup`, `get_effects`, `hashtag`, `heading`, `html_message`, `html_to_blocks`, `hybrid_message`, `infer_button_style`, `inline_btn`, `inline_button`, `inline_markup`, `inline_rich_article`, `inline_rich_content`, `is_bot_client`, `italic`, `kbd`, `kv_table`, `link`, `link_btn`, `list_item`, `login_btn`, `map_block`, `markdown_message`, `marked`, `math_block`, `math_inline`, `mention`, `mention_id`, `message`, `meter`, `msg_link`
- **N–R:** `named_media`, `ordered_list`, `para`, `patch_kurigram`, `patch_message`, `pay_btn`, `phone_number`, `photo_block`, `photo_media`, `pick_effect`, `pill`, `preformatted`, `preview`, `price`, `promo_card`, `pull_quote`, `quick`, `quick_edit`, `rating`, `release_card`, `render_template`, `reply`, `reply_btn`, `reply_keyboard`, `rich_answer`, `rich_edit`, `rich_reply`, `rich_send`
- **S–Z:** `safe_edit`, `sanitize_button_text`, `secret`, `send`, `send_document`, `send_photo`, `send_temp`, `send_video`, `slideshow`, `small_caps`, `split_fallback_text`, `split_inline_keyboard`, `spoiler`, `stream`, `strike`, `style_keyboard`, `subscript`, `superscript`, `switch_inline_btn`, `switch_inline_chosen_btn`, `switch_inline_here_btn`, `tab_bar`, `table`, `table_cell`, `text`, `text_message`, `thinking`, `timeline`, `timestamp`, `to_caption`, `to_dict`, `to_html`, `to_inline_keyboard`, `to_inline_keyboard_button`, `to_rich_button`, `to_rich_buttons`, `toggle_rows`, `ton_address`, `tree`, `underline`, `upgrade_message`, `url_btn`, `user_mention`, `user_profile_btn`, `validate`, `validate_inline_keyboard`, `video_block`, `video_media`, `voice_block`, `voice_media`, `webapp_btn`

> *(Note: `_sanitize_button_text` is also exported as a module attribute on `telepyro_plus` for internal/compatibility use.)*

---

### Related Documentation in Repository
- [README.md](README.md) — Project overview, quick start, and architecture
- [docs/README.md](docs/README.md) — Step-by-step topic guides (`01` through `11`)
- [tests/test_telepyro_plus.py](tests/test_telepyro_plus.py) — Verified unit test suite (`37 passed`)
