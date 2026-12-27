# TelePyro+

A complete, easy-to-call wrapper around [kurigram](https://github.com/kurimuzon/kurigram)'s
**Rich Messages** (Telegram Bot API 10.1+ `InputRichMessage` / `InputRichBlock*` /
`RichText*`, plus `Client.send_rich_message`, `Client.send_rich_message_draft`,
`Message.edit_text(rich_message=...)`, `Message.reply_rich`, and `Message.answer_rich`).

Every block type, every text style, every button type — one flat, documented
function per thing, plus a safe `send()` / `edit()` / `safe_edit()` /
`reply()` / `answer()` / `stream()` call surface that handles real
Telegram/kurigram footguns automatically.

```bash
pip install telepyro-plus
# or directly from GitHub:
pip install git+https://github.com/devkamal0808/telepyro-plus.git
```

📖 **Full documentation: [docs/README.md](docs/README.md)** — installation,
every text style, every block type, a complete buttons-and-callbacks guide
(where to pass `callback_data`, how to catch a tap, how to edit the message
afterwards), the full `send()`/`edit()`/`reply()`/`stream()` reference, a runnable
full bot example, the [complete developer manual](TELEPYRO_PLUS_FULL_MANUAL.md),
and a troubleshooting page for real errors.

## Why

Rich Messages are powerful but the raw API is deep (~50 constructor types)
and has two sharp edges that fail silently in production:

1. **Rich Messages only render for bot accounts.** Send `rich_message=...`
   from a real user/userbot client (a logged-in session, not a bot token)
   and Telegram silently drops or rejects it — no visible error, your
   progress bar / status card just stops updating.
2. **A numeric-string `chat_id` looks like a phone number to kurigram.**
   `Client.resolve_peer()` strips `+()-` and whitespace from any string
   `chat_id`; if what's left is all digits, it assumes it's a phone number
   and calls `contacts.ResolvePhone` — a method **bot accounts cannot call
   at all** (`[400 BOT_METHOD_INVALID]`), and which fails with
   `PHONE_NOT_OCCUPIED` for user accounts too unless that string happens to
   be someone's real registered phone number.

`telepyro_plus.send()` / `.edit()` / `.reply()` / `.answer()` check `client.me.is_bot`
and auto-degrade to entity-native `MessageEntity` formatting + classic
`InlineKeyboardMarkup` for user-account senders, and auto-int-ify any
numeric-string `chat_id` before it reaches kurigram (`@usernames` pass through
untouched).

## Quick start

```python
import telepyro_plus as tp

# simplest possible call — one line, works from a bot OR a user client:
await tp.quick(client, chat_id, "Processing your request...")

# a structured card with formatting + buttons:
card = tp.message(
    tp.para("Hello ", tp.bold(name), "! Choose a plan:"),
    tp.divider(),
    tp.para("● ", tp.bold("Day Plan"), " — ₹20 (24 hours)"),
    tp.buttons(
        tp.btn("Day Plan ₹20", "pay_day"),
        tp.url_btn("Learn more", "https://example.com"),
    ),
)
sent = await tp.send(client, chat_id, card)
...
await tp.edit(client, chat_id, sent.id, tp.text("Payment confirmed."))

# replying directly to an incoming message (uses its own client):
await tp.reply(message, card)
```

Every builder returns a plain kurigram object — you can always drop down to
raw `types.InputRichMessage(...)` etc. for anything this library doesn't
wrap yet. TelePyro+ objects and raw kurigram objects mix freely; nothing here
subclasses kurigram, it only constructs.

## What's covered

**Text formatting** — `bold`, `italic`, `underline`, `strike`, `spoiler`,
`code`, `link`, `user_mention`, `mention`, `custom_emoji`, `hashtag`,
`bot_command`, `phone_number`, `email`, `cashtag`, `bank_card`, `ton_address`,
`date_time`, `subscript`, `superscript`, `anchor_target`, `anchor_link`,
`footnote_ref`, `footnote_link`, `marked`, `math_inline`, `inline_button`.

**Buttons** — `btn` (callback), `link_btn` (`Style.LINK` callback), `url_btn`,
`webapp_btn`, `login_btn`, `switch_inline_btn`, `switch_inline_here_btn`,
`switch_inline_chosen_btn`, `copy_btn`, `disabled_btn`, plus `buttons(...)`
to lay out a row and `Style` (`DEFAULT` / `PRIMARY` / `DANGER` / `SUCCESS` / `LINK`).

**Blocks** — `para`, `heading`, `divider`, `footer`, `anchor_block`,
`photo_block`, `video_block`, `animation_block`, `audio_block`,
`document_block`, `voice_block` (with matching `*_media` input helpers and
`caption(...)`), `collage`, `slideshow`, `list_item` / `bullet_list` /
`ordered_list`, `table_cell` / `table`, `details`, `blockquote`,
`expandable_quote`, `pull_quote`, `preformatted`, `map_block`,
`math_block`, `thinking`.

**Message assembly & inline results** — `message(*blocks)` (the main entry
point), `html_message`, `markdown_message` (both supporting
`media=[named_media(...)]`), `text(...)`, `inline_rich_content`,
`inline_rich_article`.

**Safe send, streaming, ephemeral & validation** — `send` (with `split_on_fallback=True`),
`send_temp` (auto-expiring cards), `edit` (accepts `(client, chat_id, msg_id, msg)`
or `(callback_query, msg)`), `safe_edit`, `reply`, `answer`, `quick`,
`quick_edit`, `stream` (`DraftStream`), `is_bot_client`, `validate` / `check`,
`MAX_RICH_MESSAGE_CHARS`, `flatten_message`, `flatten_to_entities`,
`split_fallback_text`, and `to_html`.

**Stateful UI, routing & templates** — `CallbackStore` (in-memory or SQLite),
`Router` (`@router.action` with owner lock & cooldown), `Paginator`,
`PollView`, `ProgressCard`, `preview`, `from_rich_message`, `patch_message`,
`get_effects`, `from_dict`, `to_dict`, `render_template`, plus composable UI
helpers `card`, `callout`, `kv_table`, `bento_grid`, `comparison_table`,
`accordion`, `confirm_card`, `toggle_rows` (`ToggleOption`), and `tab_bar`
(`TabItem`).

**Typography & smart formatting** — `small_caps`, `badge`, `pill`, `price`,
`kbd`, `secret`, `countdown`, `timestamp`, `mention_id`, `msg_link`,
`breadcrumbs`, `rating`, `meter`, `timeline`, `tree`, and `diff_block`.

**Broadcasting & effects** — `broadcast`, `Broadcaster`, `BroadcastReport`
(`.to_csv()`, `.to_json()`, `.to_document()`, `dry_run=True`),
`pick_effect` (🎉 celebration animations), `promo_card`, `release_card`,
`alert_card`, and `digest_card`.

## Requirements

- Python 3.9+
- [Kurigram](https://pypi.org/project/Kurigram/) 2.2.26+ (the actively
  maintained Pyrogram fork with Rich Messages support — still `import pyrogram`)

## License

MIT — see [LICENSE](LICENSE).

## Author

coded by **Kamal Kumar** — [github.com/devkamal0808](https://github.com/devkamal0808)
