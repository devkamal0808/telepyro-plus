# Message builders & validation

All Rich Messages in `TelePyro+` evaluate to a Kurigram `types.InputRichMessage`.

## 1. Block-based messages (`tp.message` / `tp.blocks_message`)

```python
card = tp.message(
    tp.heading("Daily Report", size=2),
    tp.divider(),
    tp.para("All systems ", tp.bold("operational"), "."),
    tp.buttons(tp.btn("Refresh", "refresh")),
    rtl=False,
    skip_entity_detection=False,
)
```

- `rtl=True` renders the card right-to-left.
- `skip_entity_detection=True` disables Telegram's automatic link/hashtag/mention detection.

## 2. Single-paragraph shortcut (`tp.text` / `tp.text_message`)

```python
msg = tp.text("Processing your request...")
```

## 3. HTML & Markdown messages with `named_media()`

```python
media = [
    tp.named_media("banner", tp.photo_media("banner.jpg")),
    tp.named_media("clip", tp.video_media("demo.mp4")),
]

msg = tp.html_message(
    '<h2>Release Notes</h2><p>Preview: <a href="tg://photo?id=banner">Banner</a></p>',
    media=media,
)
```

```python
msg = tp.markdown_message(
    "## Release Notes\n[Banner](tg://photo?id=banner)",
    media=[tp.named_media("banner", tp.photo_media("banner.jpg"))],
)
```

Supported inline URI schemes for `named_media(id, ...)` are `tg://photo?id=`, `tg://video?id=`, `tg://document?id=`, and `tg://audio?id=`. Note that `media=` only applies to `html_message()` and `markdown_message()` — when using `tp.message(*blocks)`, attach media with `photo_block()`, `video_block()`, etc.

## 4. Inline Query Results (`tp.inline_rich_article`)

```python
result = tp.inline_rich_article(
    title="Send Status Card",
    msg=card,
    description="Share current system status",
)
```

## 5. Pre-flight Validation (`tp.validate` / `tp.check`)

Catch Telegram/Kurigram errors locally before sending:

```python
tp.validate(card)       # raises RichValidationError if invalid, else returns card
issues = tp.check(card) # returns list[str] without raising
```

## 6. JSON / Dict Template Engine (`tp.render_template` / `tp.from_dict` / `tp.to_dict`)

Store cards as JSON/dicts (with `{{variable}}` interpolation) and compile them dynamically:

```python
msg = tp.render_template(
    {
        "title": "Welcome {{name}}",
        "blocks": [{"type": "callout", "kind": "tip", "body": "Plan: {{plan}}"}],
        "buttons": [[{"text": "Open", "callback_data": "open:{{plan}}"}]],
    },
    {"name": "Dev", "plan": "Pro"},
)
serialized = tp.to_dict(msg)  # JSON-safe dict
```
