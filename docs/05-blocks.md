# Blocks

A rich message is a list of **blocks**, passed to `tp.message(*blocks)`
(see [06-message-builders.md](06-message-builders.md)). This page catalogues
every block type TelePyro+ supports.

## Text blocks

```python
tp.para("Plain text, or ", tp.bold("formatted"), " parts")   # the workhorse — one paragraph
tp.heading("Section title", size=2)                           # size 1 (largest) .. 6 (smallest)
tp.footer(tp.italic("Powered by TelePyro+"))                   # small, muted line
tp.divider()                                                   # a horizontal rule, no arguments
tp.preformatted("print('hi')", language="python")              # a full code block
tp.pull_quote("A short standout quote", credit="- Someone")
tp.expandable_quote("Long text that starts collapsed...", credit="- Someone")
tp.thinking("Reasoning shown as a collapsed thought block")  # draft-only (use inside tp.stream())
tp.math_block(r"\int_0^1 x^2 dx = \frac{1}{3}")                # standalone centered math
```

## Media blocks

Each media block wraps an `InputMedia*` object built with the matching
`*_media()` helper — same `media` argument you already pass to
`send_photo`/`send_video`/etc. (a file path, a `BinaryIO`, or a `file_id`
string):

```python
tp.photo_block(tp.photo_media("photo.jpg", caption="", has_spoiler=False))
tp.video_block(tp.video_media("video.mp4", duration=30, width=1280, height=720))
tp.animation_block(tp.animation_media("clip.gif"))
tp.audio_block(tp.audio_media("song.mp3", performer="Artist", title="Song"))
tp.document_block(tp.document_media("report.pdf"))
tp.voice_block(tp.voice_media("note.ogg", duration=5))
```

Add a rich (formattable) caption with `tp.caption(...)`:

```python
tp.photo_block(
    tp.photo_media("photo.jpg"),
    tp.caption(tp.bold("Before"), credit="Photo: Ramu"),
)
```

### Multiple media in one block

```python
tp.collage(                                       # grid layout
    tp.photo_block(tp.photo_media("a.jpg")),
    tp.photo_block(tp.photo_media("b.jpg")),
    cap=tp.caption("Two photos"),
)
tp.slideshow(...)                                  # same idea, swipeable instead of a grid
```

### A location

```python
tp.map_block(latitude=28.6139, longitude=77.2090, zoom=14, width=400, height=300)
```

## Lists

```python
tp.bullet_list(
    tp.list_item(tp.para("First item")),
    tp.list_item(tp.para("Second item")),
)

# a checklist:
tp.bullet_list(
    tp.list_item(tp.para("Done task"), has_checkbox=True, is_checked=True),
    tp.list_item(tp.para("Pending task"), has_checkbox=True, is_checked=False),
)

# ordered / numbered:
tp.ordered_list("Step one", "Step two", style="1")        # style: "1", "a", "A", "i", or "I"
# or manually with list_item:
tp.bullet_list(
    tp.list_item(tp.para("Step one"), value=1, type="1"),
    tp.list_item(tp.para("Step two"), value=2, type="1"),
)
```

Each `list_item(*blocks, ...)` can hold more than one block, not just a
single paragraph.

## Tables

```python
tp.table(
    rows=[
        [tp.table_cell("Plan", is_header=True), tp.table_cell("Price", is_header=True)],
        [tp.table_cell("Day"), tp.table_cell("₹20")],
        [tp.table_cell("Week"), tp.table_cell("₹100")],
    ],
    bordered=True,
    striped=True,
)
```

## Collapsible section

```python
tp.details(
    "Tap to see full terms",              # summary — always visible
    tp.para("The full terms text goes here..."),
    is_open=False,
)
```

## Block-level quote wrapping other blocks

```python
tp.blockquote(
    tp.para("This whole block is quoted,"),
    tp.para("including multiple paragraphs."),
    credit="- Someone",
)
```
(For a single-paragraph quote, `tp.pull_quote(...)` or
`tp.expandable_quote(...)` above are simpler.)

## Jump targets

```python
tp.anchor_block("section2")   # invisible marker; combine with tp.anchor_link() text elsewhere (see 03-text-formatting.md)
```

## Buttons

Covered in full in [04-buttons-and-callbacks.md](04-buttons-and-callbacks.md):

```python
tp.buttons(tp.btn("Yes", "confirm_yes"), tp.url_btn("Docs", "https://example.com"))
```

## Premium composable components

Build full app-like panels cleanly with high-level helpers:

```python
msg = tp.card(
    "Dashboard",
    subtitle="Live telemetry",
    blocks=[
        tp.callout("All workers operational.", title="Status", kind="success"),
        tp.kv_table({"Uptime": "99.98%", "Latency": "34ms"}, code_values=True),
        *tp.accordion([("How does it work?", "Uses <details> blocks.")], open_first=True),
    ],
    buttons_rows=[
        tp.tab_bar([tp.TabItem("overview", "Overview"), tp.TabItem("logs", "Logs")], active_id="overview"),
        *tp.toggle_rows([tp.ToggleOption("alerts", "Alerts", icon="🔔")], {"alerts": True}),
    ],
    footer_text="Powered by TelePyro+",
)
```

Also available: `tp.confirm_card(...)` for danger/success confirmation dialogs.

## Everything at once

```python
card = tp.message(
    tp.heading("Order #1234"),
    tp.divider(),
    tp.para("Status: ", tp.bold("Shipped")),
    tp.photo_block(tp.photo_media("package.jpg")),
    tp.table(rows=[[tp.table_cell("Item"), tp.table_cell("Qty")],
                   [tp.table_cell("Widget"), tp.table_cell("2")]]),
    tp.footer(tp.italic("Thanks for your order!")),
    tp.buttons(tp.btn("Track package", "track_1234")),
)
```
