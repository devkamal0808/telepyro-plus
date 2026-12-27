# `TelePyro+` v1.1.0 — Complete Documentation & Engineering Reference

> **Package:** `TelePyro+` `1.1.0` (`src/telepyro_plus/`, `172` public exports in `__all__`)  
> **Tested Stack:** Python `3.12.10`, `Kurigram 2.2.28` (supports `Kurigram >= 2.2.26`), `pytest 9.2.0` (`33 passed`)  
> **Scope:** Complete reference of every completed feature, bug fix, button/keyboard engine, media/broadcast/streaming helper, and protocol boundary across the repository.

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Completed Fixes & Engineering Enhancements](#2-completed-fixes--engineering-enhancements)
3. [Text Formatting Helpers (`27` builders)](#3-text-formatting-helpers-27-builders)
4. [Buttons, Grids & Native Keyboards (All 3 Telegram Types)](#4-buttons-grids--native-keyboards-all-3-telegram-types)
5. [Blocks, Media & Message Builders](#5-blocks-media--message-builders)
6. [Typography & Layout Helpers (`16` helpers)](#6-typography--layout-helpers-16-helpers)
7. [Composable UI Components](#7-composable-ui-components)
8. [Stateful UI, Persistent Callbacks & Router](#8-stateful-ui-persistent-callbacks--router)
9. [Delivery, Media, Scheduling & Streaming Drafts](#9-delivery-media-scheduling--streaming-drafts)
10. [Broadcast Cards, Effects & Batch Runner](#10-broadcast-cards-effects--batch-runner)
11. [Validation, Fallback Compilation & HTML/JSON Templates](#11-validation-fallback-compilation--htmljson-templates)
12. [Protocol Limits That Remain Outside Python](#12-protocol-limits-that-remain-outside-python)
13. [Installation, Usage Recipes & Project File Map](#13-installation-usage-recipes--project-file-map)

---

## 1. Architecture Overview

`TelePyro+` wraps Telegram **Bot API 10.1+ Rich Messages** (`InputRichMessage` / `InputRichBlock*` / `RichText*`) alongside native **colored Inline & Reply Keyboards** (`KeyboardButtonStyle`), automatic **bot vs user-account degradation**, pre-flight validation, persistent SQLite callbacks, live AI/draft streaming, and batch broadcasting.

### Package Modules (`src/telepyro_plus/`)

| Module | Responsibility | Key Exports |
| :--- | :--- | :--- |
| `__init__.py` | Public API surface (`v1.1.0`) | All `172` symbols in `__all__` (`_sanitize_button_text` also importable) |
| `builders.py` | Formatting, rich/inline/reply buttons, grids, media, blocks, message guards | `btn`, `button_grid`, `inline_btn`, `inline_markup`, `to_inline_keyboard`, `reply_btn`, `reply_keyboard`, `message`, `sanitize_button_text` |
| `components.py` | High-level cards, callouts, tabs, toggles, tables, patching | `card`, `callout`, `kv_table`, `accordion`, `confirm_card`, `tab_bar`, `toggle_rows`, `bento_grid`, `comparison_table`, `patch_message` |
| `formatting.py` | Micro-typography & structured text layouts | `small_caps`, `badge`, `pill`, `price`, `kbd`, `secret`, `countdown`, `timestamp`, `mention_id`, `msg_link`, `breadcrumbs`, `rating`, `meter`, `timeline`, `tree`, `diff_block` |
| `ui.py` | Persistent callbacks, paginator, progress tracker, live polls, inspector | `CallbackStore`, `CallbackEntry`, `Paginator`, `ProgressCard`, `PollView`, `preview`, `from_rich_message` |
| `router.py` | Decorator callback router with owner lock, cooldown & `auto_answer` | `Router`, `CallbackContext` |
| `delivery.py` | Safe bot/user delivery, scheduling, markup editing, media wrappers, streaming & TTL messages | `send`, `edit`, `safe_edit`, `edit_markup`, `reply`, `answer`, `quick`, `quick_edit`, `send_photo`, `send_document`, `send_video`, `copy_message`, `send_temp`, `stream`, `DraftStream`, `is_bot_client`, `get_effects` |
| `fallback.py` | UTF-16 `MessageEntity` compiler, caption compiler, plain text splitter, HTML exporter | `flatten_message`, `flatten_to_entities`, `to_caption`, `split_fallback_text`, `to_html`, `FallbackResult`, `TELEGRAM_MAX_TEXT_LENGTH`, `TELEGRAM_MAX_CAPTION_LENGTH` |
| `broadcast.py` | Promotional/release/incident/digest cards, free/premium effect picker, resilient batch sender | `promo_card`, `release_card`, `alert_card`, `digest_card`, `pick_effect`, `Broadcaster`, `BroadcastReport`, `broadcast` |
| `validate.py` | Pre-flight constraint & schema checker | `validate`, `check`, `RichValidationError`, `MAX_RICH_MESSAGE_CHARS` |
| `templates.py` | JSON/`dict` `{{var}}` template interpolation and serialization roundtrip | `render_template`, `from_dict`, `to_dict` |

---

## 2. Completed Fixes & Engineering Enhancements

Core bugs, guards, button builders, and delivery wrappers completed in `TelePyro+ v1.1.0`:

| Doc Reference | Issue Summary | Status | Implementation in `TelePyro+ v1.1.0` |
| :--- | :--- | :--- | :--- |
| **Bug 1 / Roadmap #3** | `tp.message(*blocks)` crashes at runtime with `TypeError: InputRichMessage.write() got an unexpected keyword argument 'photos'` when nested `InputRichMessage` / `str` / `RichText` is passed | **FIXED** | `builders.py`: `_normalize_message_blocks()` unwraps nested block `InputRichMessage`, wraps `str`/`RichText` in `para()`, flattens `button_grid()` lists, and raises clear `TypeError` for `html_message()`, `markdown_message()`, `list_item()`, buttons, or invalid items. `validate.py` also catches raw non-block items if `tp.message()` is bypassed. |
| **Bug 2 / Problem A & B** | Fallback destroys interactive buttons into `[Btn1] | [Btn2]` text; `Style.LINK` crashes `InlineKeyboardButton`; `RichTextCustomEmoji` icon mapping missing | **FIXED** | `fallback.py` + `builders.py`: `flatten_to_entities()` & `to_inline_keyboard()` automatically convert `tp.buttons(...)` -> `InlineKeyboardMarkup`, map `Style.LINK -> Style.DEFAULT`, and map `RichTextCustomEmoji` -> `icon_custom_emoji_id`. Plain text `[Label]` still applies only when explicitly rendering text-only (`flatten_message` or userbot media). |
| **Bug 3 / Roadmap #1** | `tp.send()` / `tp.edit()` drop `message_thread_id`, `direct_messages_topic_id`, `ephemeral_message_parameters`, `protect_content`, `allow_paid_broadcast`, `suggested_post_parameters`, `link_preview_options`, `business_connection_id`, `schedule_date`, `MessageNotModified` | **FIXED** | `delivery.py`: All kwargs added & forwarded via `_filter_supported_kwargs()`. `edit()` supports `schedule_date` and `suppress_not_modified`; `safe_edit()` suppresses `MessageNotModified` + retries `FloodWait`/`FloodPremiumWait`. When `schedule_date` is passed to `send()`, it auto-routes to `client.send_message()` (preserving UTF-16 `entities`, `schedule_date`, and styled `InlineKeyboardMarkup`, since Kurigram's `send_rich_message` has no `schedule_date`). |
| **Bug 4 / Problem D** | Media methods (`send_photo`, `send_document`, `send_video`, `copy_message`) & `edit_message_reply_markup` unsupported; no caption + `InlineKeyboardMarkup` export | **FIXED** | `fallback.py`: `to_caption()` (`1024`-char cap + UTF-16 entities + `InlineKeyboardMarkup`). `delivery.py`: `send_photo()`, `send_document()`, `send_video()`, `copy_message()`, and `edit_markup()` accept `InputRichMessage`, `tp.buttons(...)`, or `InlineKeyboardMarkup`. |
| **Bug 5 / Roadmap #2** | No unified native colored `InlineKeyboardButton` / `KeyboardButton` builder (`user_id`, `pay`, `callback_game`, `requires_password`, `icon_custom_emoji_id`, Reply requests) | **FIXED** | `builders.py`: `inline_btn()`, `user_profile_btn()`, `pay_btn()`, `game_btn()`, `to_inline_keyboard_button()`, `to_inline_keyboard()`, `inline_markup()`, `reply_btn()`, `reply_keyboard()`. |
| **Bug 6 / Problem A** | `tp.url_btn()` defaulted `style=Style.LINK`, violating Rich Button spec & breaking conversions | **FIXED** | `builders.py`: `url_btn()` defaults to `Style.DEFAULT`. `validate.py`: `_check_button()` flags `Style.LINK` on non-callback buttons. |
| **Bug 7 / Problem C & D / Roadmap #4 & #5** | `tp.buttons()` uses raw `assert`; no `button_grid()` auto-chunking; button labels allow `bold`/`italic`/`code` and crash at server | **FIXED** | `builders.py`: `sanitize_button_text()` (`_sanitize_button_text`) strips `bold`/`italic`/`code`/etc. while keeping `custom_emoji` & `date_time`; `buttons()` raises `ValueError` (accepts 1D lists too); `button_grid()` (`buttons_grid`) auto-chunks by `cols` or `pattern`. `validate.py` also flags disallowed button formatting & empty labels. |

---

## 3. Text Formatting Helpers (`27` builders)

Every text helper accepts `RichTextArg` (`str | list | types.RichText`) so styles can be composed freely:

- **Basic Styling:** `bold(text)`, `italic(text)`, `underline(text)`, `strike(text)`, `spoiler(text)`, `code(text)`, `marked(text)` (highlight), `subscript(text)`, `superscript(text)`
- **Links & Mentions:**
  - `link(text, url)`
  - `user_mention(text, user)` (`types.User`)
  - `mention(text, username)` (`@username`)
  - *(Note: use `tp.mention_id(name, user_id)` in `formatting.py` for numeric `tg://user?id=...` mentions without a `User` object)*
- **Entities & Special Types:**
  - `custom_emoji(custom_emoji_id, alternative_text)`
  - `date_time(text, date, fmt=None)` (`date` as `datetime` or `timedelta`; `fmt` supports Telegram date-time flags like `"r"`, `"wDt"`, `"D"`, `"t"`)
  - `hashtag(text, tag)`
  - `bot_command(text, command)`
  - `phone_number(text, number)`
  - `email(text, address)`
  - `cashtag(text, tag)`
  - `bank_card(text, number)`
  - `ton_address(text, address=None)`
- **Document Navigation & Math:**
  - `anchor_target(text, name)` / `anchor_link(text, anchor_name)`
  - `footnote_ref(text, name)` / `footnote_link(text, reference_name)`
  - `math_inline(expression)`
- **Inline Paragraph Button:**
  - `inline_button(rich_message_button)` (embeds a `RichMessageButton` inline inside running text)

---

## 4. Buttons, Grids & Native Keyboards (All 3 Telegram Types)

### 4.1 Rich Message Styles (`tp.Style`)

`Style = enums.ButtonStyle`:
- `Style.DEFAULT` — neutral translucent pill
- `Style.PRIMARY` — solid accent blue CTA fill
- `Style.SUCCESS` — soft pastel green
- `Style.DANGER` — soft pastel red
- `Style.LINK` — **callback buttons only** on `RichMessageButton` (`link_btn()`). Automatically converted to `Style.DEFAULT` when targeting `InlineKeyboardButton` or `KeyboardButton` so `ValueError` never occurs.

### 4.2 Label Sanitization (`sanitize_button_text`)

Telegram's `RichMessageButton` allows **only** plain text, `RichTextCustomEmoji`, and `RichTextDateTime` in button labels. All button builders automatically run `sanitize_button_text(text)` (also exported as `_sanitize_button_text`):

- `tp.btn(["Hot ", tp.bold("Deal"), " ", tp.custom_emoji("5368324170671202286", "🔥")], "deal")` -> unwraps `RichTextBold` into `["Hot Deal ", RichTextCustomEmoji(...)]`.
- Preserves `RichTextDateTime` while flattening any inner formatting inside `.text`.
- Manual raw `types.RichMessageButton(text=tp.bold("Bad"), ...)` is still caught during `tp.check()` / `tp.validate()`.

### 4.3 Rich Message Button Builders & Grids

| Helper | Purpose |
| :--- | :--- |
| `btn(text, callback_data, style=Style.DEFAULT)` | Callback query button (1–64 UTF-8 bytes) |
| `link_btn(text, callback_data)` | Callback button with `Style.LINK` |
| `url_btn(text, url, style=Style.DEFAULT)` | External `http://`, `https://`, or `tg://` URL button |
| `webapp_btn(text, url, style=Style.DEFAULT)` | Opens Telegram Mini App |
| `login_btn(text, url, *, forward_text=None, bot_username=None, request_write_access=None, style=Style.DEFAULT)` | Telegram Login Widget |
| `switch_inline_btn(text, query="", style=Style.DEFAULT)` | Switch inline query across chats |
| `switch_inline_here_btn(text, query="", style=Style.DEFAULT)` | Inline query in current chat |
| `switch_inline_chosen_btn(text, *, query=None, allow_user_chats=None, allow_bot_chats=None, allow_group_chats=None, allow_channel_chats=None, style=Style.DEFAULT)` | Inline query restricted by chat type |
| `copy_btn(text, copy_text, style=Style.DEFAULT)` | Copy text (`<= 256` chars) to clipboard |
| `disabled_btn(text, style=Style.DEFAULT)` | Non-interactive display button |
| `buttons(*btns, align=None)` | One row of `1–8` buttons (`align`: `'left' \| 'center' \| 'right'`). Also accepts a single list/tuple `[b1, b2]`. Raises `ValueError` outside `1–8` or invalid `align`, and `TypeError` on `InlineKeyboardButton`. |
| `button_grid(btns, cols=2, *, align=None, pattern=None)` | Alias: `buttons_grid`. Splits any sequence of rich buttons into rows of `1–8` (empty input -> `[]`). Supports variable row patterns like `pattern=(1, 2)`. |

### 4.4 Classic Inline Keyboard Helpers (`InlineKeyboardButton` / `InlineKeyboardMarkup`)

Used for `user_id` profile links, `pay=True` Telegram Stars payments, `callback_game`, `requires_password`, `edit_markup()`, and media captions (`send_photo`, `send_document`, `send_video`, `copy_message`):

| Helper | Details |
| :--- | :--- |
| `inline_btn(text, callback_data=None, *, style=Style.DEFAULT, link_style=Style.DEFAULT, icon_custom_emoji_id=None, url=None, user_id=None, pay=None, callback_game=None, requires_password=None, web_app=None, login_url=None, switch_inline_query=None, switch_inline_query_current_chat=None, switch_inline_query_chosen_chat=None, copy_text=None, disabled=None)` | Supports every Kurigram `InlineKeyboardButton` action + color `style`, converts `Style.LINK -> link_style`, extracts `custom_emoji` ID into `icon_custom_emoji_id`, auto-wraps `str` for `copy_text`/`web_app`/`login_url` and `bool` for `callback_game`/`disabled`, and validates exactly one action (plus `requires_password` requires `callback_data`). |
| `user_profile_btn(text, user_id, *, style=Style.DEFAULT, icon_custom_emoji_id=None)` | Opens user profile without requiring `@username` |
| `pay_btn(text="Pay", *, style=Style.SUCCESS, icon_custom_emoji_id=None)` | Telegram Stars / invoice buy button |
| `game_btn(text="Play", *, style=Style.PRIMARY, icon_custom_emoji_id=None)` | HTML5 game launch button |
| `to_inline_keyboard_button(btn_obj, *, link_style=Style.DEFAULT)` | Converts a `RichMessageButton` or sanitizes an `InlineKeyboardButton` (`Style.LINK -> link_style`, `RichTextCustomEmoji -> icon_custom_emoji_id`). |
| `to_inline_keyboard(source, *, link_style=Style.DEFAULT, cols=None)` | Accepts `InputRichMessage`, `InputRichBlockButtons`, `InlineKeyboardMarkup`, single button, or mixed list of rows/buttons. Returns `None` if no buttons exist. |
| `inline_markup(*rows, cols=None, link_style=Style.DEFAULT)` | Strict `InlineKeyboardMarkup` builder accepting mixed `tp.buttons(...)` rows, `tp.inline_btn(...)` lists, `InputRichMessage`, or flat buttons; raises `ValueError` if empty. |

### 4.5 Reply Keyboard Helpers (`KeyboardButton` / `ReplyKeyboardMarkup`)

| Helper | Details |
| :--- | :--- |
| `reply_btn(text, *, style=Style.DEFAULT, link_style=Style.DEFAULT, icon_custom_emoji_id=None, request_contact=None, request_location=None, request_poll=None, request_users=None, request_chat=None, request_managed_bot=None, web_app=None)` | Styled `KeyboardButton` with safe `Style.LINK` protection and `custom_emoji` icon extraction |
| `reply_keyboard(*rows, resize_keyboard=True, is_persistent=None, one_time_keyboard=None, selective=None, placeholder=None, force_reply=None, cols=None, link_style=Style.DEFAULT)` | Builds `ReplyKeyboardMarkup` from rows or flat `reply_btn(...)` / `str` items |

---

## 5. Blocks, Media & Message Builders

### Media Wrappers (`builders.py`)
- `photo_media(media, *, caption="", has_spoiler=None, **kw)`
- `video_media(media, *, caption="", thumb=None, width=0, height=0, duration=0, supports_streaming=True, has_spoiler=None, **kw)`
- `animation_media(media, *, caption="", thumb=None, width=0, height=0, duration=0, has_spoiler=None, **kw)`
- `audio_media(media, *, caption="", thumb=None, duration=0, performer="", title="", **kw)`
- `document_media(media, *, caption="", thumb=None, **kw)`
- `voice_media(media, *, caption="", duration=0, **kw)`
- `caption(text, credit=None)` -> `types.RichBlockCaption`
- `named_media(id, media)` -> `types.InputRichMessageMedia` (`id` matching `^[A-Za-z0-9_-]{1,64}$` for `tg://photo?id=...` etc. inside `html_message`/`markdown_message`)

### Rich Blocks (`26` builders)
- **Text & Layout:** `para(*parts)`, `heading(text, size=2)` (`1–6`), `divider()`, `footer(text)`, `anchor_block(name)`
- **Media Blocks:** `photo_block(media, cap=None)`, `video_block(...)`, `animation_block(...)`, `audio_block(...)`, `document_block(...)`, `voice_block(...)`, `collage(*blocks, cap=None)`, `slideshow(*blocks, cap=None)`
- **Lists:** `list_item(*blocks, has_checkbox=None, is_checked=None, value=None, type=None)`, `bullet_list(*items)`, `ordered_list(*items, style="1", start=1)` (`style` in `'1'|'a'|'A'|'i'|'I'`; auto-wraps strings & `para`s)
- **Tables:** `table_cell(text=None, *, is_header=None, colspan=None, rowspan=None, align=None, valign=None)`, `table(rows, *, bordered=None, striped=None, compact=None, cap=None)`
- **Quotes, Code, Math, Map & Thinking:** `blockquote(*blocks, credit=None)`, `expandable_quote(text, credit=None)`, `pull_quote(text, credit=None)`, `details(summary, *blocks, is_open=None)`, `preformatted(text, language=None)`, `map_block(latitude, longitude, *, zoom=None, width=None, height=None, cap=None)`, `math_block(expression)`, `thinking(text)` *(draft-only on Telegram)*

### Message & Inline Query Builders
- `message(*blocks, media=None, rtl=None, skip_entity_detection=None)` (alias: `blocks_message`) — safe normalized constructor
- `html_message(html, *, media=None, rtl=None, skip_entity_detection=None)`
- `markdown_message(md, *, media=None, rtl=None, skip_entity_detection=None)`
- `text(content)` (alias: `text_message`) — single-paragraph shortcut
- `inline_rich_content(msg)` -> `types.InputRichMessageContent`
- `inline_rich_article(title, msg, *, id=None, description=None, url=None, reply_markup=None, thumb_url=None, thumb_width=0, thumb_height=0)` -> `types.InlineQueryResultArticle`

---

## 6. Typography & Layout Helpers (`16` helpers)

Implemented in [formatting.py](src/telepyro_plus/formatting.py):

- `small_caps(text)` — aesthetic Unicode small caps
- `badge(label, kind="info", *, icon=None, style="bold")` — semantic pill chip (`ok`, `live`, `warn`, `pending`, `beta`, `err`, `danger`, `locked`, `info`, `pro`)
- `pill(text, *, icon="", style="marked")` — `"marked" | "code" | "bold" | "italic"`
- `price(amount, old_amount=None, *, currency="₹")` — bold price + strikethrough comparison
- `kbd(*keys, sep=" + ")` — inline keycaps (`Ctrl` + `K`)
- `secret(value, *, label=None)` — spoiler-masked secret
- `countdown(dt, *, prefix="", fallback_text=None)` — relative live-updating `RichTextDateTime(..., fmt="r")`
- `timestamp(dt, *, fmt="wDt", fallback_text=None)` — formatted localized date/time
- `mention_id(name, user_id)` — clickable `tg://user?id=...` mention link
- `msg_link(label, chat_id, message_id=None)` — `https://t.me/...` / `https://t.me/c/...` deep link
- `breadcrumbs(*items, sep=" › ")` — highlighted navigation bar paragraph
- `rating(score, *, max_score=5, filled="★", empty="☆", show_score=True)` — star meter
- `meter(label, percent, *, width=10, filled_char="█", empty_char="░")` — inline bar meter
- `timeline(steps)` — vertical milestone timeline (`(title, detail)` or `(status, title, detail)`)
- `tree(data, *, root=None)` — ASCII hierarchy inside `preformatted`
- `diff_block(before, after, *, fromfile="before", tofile="after")` — `language="diff"` block

---

## 7. Composable UI Components

Implemented in [components.py](src/telepyro_plus/components.py):

- `callout(body, *, title=None, kind="info", icon=None, credit=None, expandable=False)` — semantic quote box (`info`, `tip`, `warn`, `danger`, `error`, `success`, `pin`)
- `kv_table(items, *, key_header=None, val_header=None, bordered=False, striped=True, compact=True, bold_keys=True, code_values=False, cap=None)` — crisp 2-column metric/info table
- `accordion(sections, *, open_first=False, open_indices=None)` — stacked `<details>` sections
- `card(title, *, subtitle=None, blocks=(), buttons_rows=(), footer_text=None, heading_size=2, show_divider=True, rtl=None)` — full structured message card
- `confirm_card(title, body, *, confirm_data, cancel_data="cancel", confirm_label="Confirm", cancel_label="Cancel", danger=True, warning=None, footer_text=None)` — centered destructive/positive confirmation prompt
- `ToggleOption` & `toggle_rows(options, state, *, prefix="tog:", columns=2, on_emoji="🟢", off_emoji="🔴", on_style=Style.SUCCESS, off_style=Style.DANGER)` — stateful multi-column ON/OFF grids powered by `button_grid()`
- `TabItem` & `tab_bar(tabs, active_id, *, prefix="tab:", active_style=Style.PRIMARY, inactive_style=Style.DEFAULT, align="center")` — active-tab indicator bar
- `bento_grid(hero=None, tiles=(), *, columns=2, bordered=True, striped=False, compact=True, cap=None)` — rich-only `colspan` KPI bento layout
- `comparison_table(headers, rows_data, *, ...)` — aligned multi-column plan/feature table
- `patch_message(msg, *, prepend=(), append=(), replace_buttons=None, footer_text=None)` — non-mutating updater for existing block `InputRichMessage`s

---

## 8. Stateful UI, Persistent Callbacks & Router

Implemented in [ui.py](src/telepyro_plus/ui.py) & [router.py](src/telepyro_plus/router.py):

- **`CallbackStore` / `CallbackEntry`:** Maps arbitrary JSON payloads to short `<= 64`-byte tokens with optional `owner_id`, `ttl` expiration, and optional SQLite persistence (`db_path=...`) that survives bot restarts (`put`, `button`, `resolve`, `pop`).
- **`Router` & `CallbackContext`:** Decorator `@router.action(name, owner_only=..., cooldown=..., auto_answer=...)` with automatic owner validation, per-user cooldown throttling, expired-token alerts, and `.attach(app)` Kurigram handler registration.
- **`Paginator`:** Renders tables or lists with clamped `◀ Prev | page / total | Next ▶` buttons (`total_pages`, `clamp`, `parse_page`, `render`).
- **`ProgressCard`:** Throttled live updater (`start`, `update`, `finish`) with progress bar + step checkboxes.
- **`PollView`:** Single or multi-choice rich poll (`2–12` options) with live ASCII percentage bars and auto-chunked 2-column vote buttons via `button_grid()`.
- **Inspection & Cloning:**
  - `preview(msg, width=56)` — framed ASCII terminal box preview.
  - `from_rich_message(rich_msg)` — clones a received `types.RichMessage` back into an editable `types.InputRichMessage`.

---

## 9. Delivery, Media, Scheduling & Streaming Drafts

Implemented in [delivery.py](src/telepyro_plus/delivery.py):

- **Peer & Account Safety:** `is_bot_client(client)` (cached lookup via `client.me`/`get_me()`), numeric chat ID string auto-casting (`"-100123..."` -> `int` so Kurigram never mistakes channel IDs for phone numbers), `get_effects(client)`.
- **`send(client, chat_id, msg, *, fallback_text=None, is_bot=None, reply_markup=None, ..., schedule_date=None, split_on_fallback=False)`:**
  - For bots (`schedule_date is None`): calls `client.send_rich_message()` forwarding all Pyrogram options (`message_thread_id`, `direct_messages_topic_id`, `ephemeral_message_parameters`, `protect_content`, `business_connection_id`, `allow_paid_broadcast`, `suggested_post_parameters`, `effect_id`, `reply_parameters`, `disable_notification`, `reply_markup`).
  - For scheduled bot sends (`schedule_date` set) or userbots: compiles UTF-16 `entities` + styled `InlineKeyboardMarkup` (with optional `split_on_fallback=True` for `> 4096` chars) via `client.send_message()`.
- **`edit(...)` & `safe_edit(...)`:** Accepts `(client, chat_id, message_id, msg)` OR `(CallbackQuery | Message, msg)`. Supports `link_preview_options`, `schedule_date`, `business_connection_id`, `show_caption_above_media`, `disable_web_page_preview`, `reply_markup` (auto-coercing `tp.buttons(...)` / `Style.LINK`), `suppress_not_modified`, and `FloodWait`/`FloodPremiumWait` retries (`safe_edit`).
- **`edit_markup(...)`:** Updates only `reply_markup` via `edit_message_reply_markup`, converting `tp.buttons(...)` / `InputRichMessage` -> `InlineKeyboardMarkup` (`Style.LINK -> DEFAULT`), supporting `None` to clear keyboards and `suppress_not_modified=True`.
- **`reply()`, `answer()`, `quick()`, `quick_edit()`:** Clean one-line handlers directly off `types.Message` / `CallbackQuery`.
- **Media & Copy Wrappers:**
  - `send_photo(client, chat_id, photo, caption_or_msg=None, ...)`
  - `send_document(client, chat_id, document, caption_or_msg=None, ...)`
  - `send_video(client, chat_id, video, caption_or_msg=None, ...)`
  - `copy_message(client, chat_id, from_chat_id, message_id, caption_or_msg=None, ...)` *(preserves original markup when `reply_markup` is omitted, removes on explicit `reply_markup=None`, attaches converted rich buttons when supplied)*
- **TTL Auto-Expiring Messages:** `send_temp(..., ttl=30.0, on_expire="edit" | "delete", expired_msg=None)` -> `TempMessageHandle` (`cancel()`, `wait()`).
- **Live Streaming Drafts:** `stream(client, chat_id, ...)` -> `DraftStream` async context manager (`think()`, `set_text()`, `append()`, `update()`, `finalize()`). Uses `send_rich_message_draft` with animated chain-of-thought (`keep_thinking="quote" | "details"`) on bots and falls back to throttled `send()` + `safe_edit()` on userbots.

---

## 10. Broadcast Cards, Effects & Batch Runner

Implemented in [broadcast.py](src/telepyro_plus/broadcast.py):

- **Effect Helper:** `pick_effect(client, emoji=None, *, include_premium=False)` selects free Telegram message effects first.
- **Broadcast Presets:** `promo_card()`, `release_card()`, `alert_card()`, `digest_card()` (using `button_grid(..., cols=8)` for CTA rows).
- **Batch Engine (`Broadcaster` & `broadcast()`):**
  - Rate limiting (`rate_limit`), automatic `FloodWait` / `FloodPremiumWait` backoff, automatic fallback retry when `EffectChatInvalid` occurs for a chat, `dry_run=True`, live admin progress card updates with optional cancel button (`cancel_event`), `on_progress` callback, and `BroadcastReport` classification (`sent`, `blocked`, `deactivated`, `invalid`, `failed`, `dead_ids`, `to_dict`, `to_json`, `to_csv`, `to_document`, `to_card`).

---

## 11. Validation, Fallback Compilation & HTML/JSON Templates

### Pre-Flight Validation (`validate.py`)
- `MAX_RICH_MESSAGE_CHARS = 32768`, `RichValidationError`, `check(msg, for_draft=False)`, `validate(msg, for_draft=False)`
- Validates:
  - Exactly one of `blocks`, `html`, `markdown`; `media` only with `html`/`markdown`; valid `[A-Za-z0-9_-]{1,64}` media IDs.
  - Block type safety (rejects raw non-`InputRichBlock` / unwrapped `InputRichBlockListItem`).
  - `InputRichBlockThinking` disallowed unless `for_draft=True`.
  - Button rules: `1–8` per row, valid `align`, exact single action, `1–64`-byte `callback_data`, `copy_text <= 256`, valid URL scheme (`http://`, `https://`, `tg://`), `Style.LINK` only on callbacks, **no unsupported `RichText` formatting inside button labels**, and **non-empty button text**.
  - Map rules (`zoom 0–24`, `0–10000` dims, `w+h <= 10000`, aspect ratio `<= 20`), non-empty tables/lists/collages/slideshows, heading `1–6`, ordered list style `'1'|'a'|'A'|'i'|'I'`, custom emoji digits-only ID, total length `<= 32768`.

### Fallback & Exporters (`fallback.py`)
- `TELEGRAM_MAX_TEXT_LENGTH = 4096`, `TELEGRAM_MAX_CAPTION_LENGTH = 1024`, `FallbackResult(text, entities, reply_markup)`
- `flatten_to_entities(rich_message, *, include_buttons=True, max_length=4096)` — UTF-16 accurate entities + extracted `InlineKeyboardMarkup`
- `to_caption(rich_message, *, include_buttons=True, max_length=1024)` — media caption compiler
- `flatten_message(rich_message)` — readable Markdown/plain text string
- `split_fallback_text(text, *, max_length=4096)` — clean newline/word splitter
- `to_html(rich_message)` — exports block trees into Bot API 10.1+ Rich HTML tags (`<mark>`, `<tg-math>`, `<tg-time>`, `<details>`, `<tg-button-row>`, etc.)

### JSON / Dict Template Engine (`templates.py`)
- `render_template(spec, context=None, *, validate_msg=True)` — interpolates `{{var}}` / nested `{{user.name}}` keys (preserving non-string types on exact `{{var}}` matches)
- `from_dict(spec, *, validate_msg=True)` & `to_dict(rich_msg)` — roundtrip JSON serialization for cards, blocks, rich text, buttons, lists, maps, tables, and media blocks.

---

## 12. Protocol Limits That Remain Outside Python

These are upstream Telegram MTProto / Kurigram `2.2.28` protocol boundaries (no Python library can change server schemas):

1. **`RichMessageButton` vs `InlineKeyboardButton`:** `RichMessageButton` (`InputRichBlockButtons`) does not carry `user_id` (`InputInlineButtonTypeUserProfile`), `pay=True` (`InlineButtonTypeBuy`), `callback_game` (`InlineButtonTypeGame`), or `requires_password` (`InlineButtonTypeCallback.requires_password` in `write()`). Use `tp.inline_btn` / `tp.user_profile_btn` / `tp.pay_btn` / `tp.game_btn` + `tp.inline_markup()` for those.
2. **Reply Keyboard Requests:** `request_contact`, `request_location`, `request_poll`, `request_users`, `request_chat`, `request_managed_bot` belong only to `ReplyKeyboardMarkup` (`tp.reply_btn()` + `tp.reply_keyboard()`).
3. **`Client.send_rich_message` Scheduling:** Kurigram's `send_rich_message` has no `schedule_date` parameter (`tp.send(..., schedule_date=...)` automatically falls back to `send_message` with UTF-16 entities + `InlineKeyboardMarkup`).
4. **Userbot / Non-Bot Accounts:** Telegram drops or rejects `InputRichMessage` and interactive `InlineKeyboardMarkup` on non-bot accounts (`tp.send` and media helpers automatically degrade to plain text + entities).
5. **Client-Side Visual Themes:** Exact button tint/opacity (e.g. `PRIMARY` solid fill vs `SUCCESS`/`DANGER` pastel tint, `LINK` borderless look) is controlled by each Telegram client app.

---

## 13. Installation, Usage Recipes & Project File Map

### Install Into Any Bot Project's `.venv`
```powershell
.\.venv\Scripts\pip.exe install git+https://github.com/devkamal0808/telepyro-plus.git
```

### Quick Production Recipe (Rich Card + Profile Button + Photo + Safe Edit)
```python
from datetime import timedelta
import telepyro_plus as tp

# 1. Rich card with safe auto-chunked grid & sanitized button labels
grid_card = tp.card(
    "User Panel",
    subtitle="Live telemetry",
    blocks=[
        tp.callout("All systems online", title="Health", kind="success"),
        tp.kv_table({"Uptime": "99.9%", "Tier": "Pro"}, code_values=True),
    ],
    buttons_rows=tp.button_grid(
        [
            tp.btn(tp.bold("Refresh"), "refresh", style=tp.Style.PRIMARY),
            tp.btn("Status", "status", style=tp.Style.SUCCESS),
            tp.link_btn("Details", "details"),
        ],
        cols=2,
        align="center",
    ),
)
tp.validate(grid_card)
await tp.send(client, chat_id, grid_card, message_thread_id=12)

# 2. Native colored inline keyboard with user_id profile + payment + media caption
kb = tp.inline_markup(
    [tp.user_profile_btn("👤 Open Student Profile", 123456789, style=tp.Style.PRIMARY)],
    [tp.pay_btn("⭐ Checkout"), tp.game_btn("🎮 Play")],
)
await tp.send_photo(client, "-1001234567890", "banner.jpg", tp.text("Ready!"), reply_markup=kb)

# 3. Edit only buttons cleanly (Style.LINK -> DEFAULT automatically)
await tp.edit_markup(callback_query, tp.buttons(tp.btn("Done", "done", style=tp.Style.SUCCESS)))

# 4. Scheduled broadcast (works via auto-entities + colored InlineKeyboardMarkup)
await tp.send(client, chat_id, grid_card, schedule_date=timedelta(minutes=10))
```

### Key Repository Files
- Package source: [src/telepyro_plus/](src/telepyro_plus)
- Full developer manual: [TELEPYRO_PLUS_FULL_MANUAL.md](TELEPYRO_PLUS_FULL_MANUAL.md)
- Test suite (`33 passed`): [tests/test_telepyro_plus.py](tests/test_telepyro_plus.py)
- Guide series: [docs/README.md](docs/README.md) (`01` through `11`)
