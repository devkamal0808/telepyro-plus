# Advanced Toolkit (Templates, Router, Polls, Broadcasts & Exports)

Beyond low-level blocks and safe `send()`/`edit()` wrappers, `TelePyro+` ships a complete high-level toolkit for production Telegram bots.

## 1. Composable Components & Immutable Patching

- `tp.card(title, subtitle=..., blocks=..., buttons_rows=..., footer_text=...)`
- `tp.callout(body, title=..., kind="info"|"tip"|"warn"|"danger"|"success"|"pin")`
- `tp.kv_table(items, code_values=True)`
- `tp.bento_grid(hero=..., tiles=...)` and `tp.comparison_table(headers, rows)`
- `tp.accordion(sections, open_first=True)`
- `tp.confirm_card(title, body, confirm_data=..., cancel_data=...)`
- `tp.tab_bar(tabs, active_id)` and `tp.toggle_rows(options, state)`
- `tp.patch_message(msg, prepend=..., append=..., replace_buttons=..., footer_text=...)`

## 2. Smart Typography Helpers

`small_caps`, `badge`, `pill`, `price`, `kbd`, `secret`, `countdown`,
`timestamp`, `mention_id`, `msg_link`, `breadcrumbs`, `rating`, `meter`,
`timeline`, `tree`, and `diff_block`.

## 3. Declarative JSON / Dict Templates & Rich HTML Export

```python
msg = tp.render_template(
    {
        "title": "Welcome {{name}}",
        "blocks": [{"type": "callout", "kind": "tip", "body": "Plan: {{plan}}"}],
        "buttons": [[{"text": "Continue", "callback_data": "go:{{plan}}"}]],
    },
    {"name": "Dev", "plan": "Pro"},
)

as_dict = tp.to_dict(msg)   # JSON-serializable for DB storage
as_html = tp.to_html(msg)   # Bot API 10.1+ Rich HTML export
```

## 4. Persistent `CallbackStore` & `tp.Router`

```python
store = tp.CallbackStore(db_path="callbacks.db")  # persists across restarts
router = tp.Router(store=store)

@router.action("delete", owner_only=True, cooldown=1.0, auto_answer=True)
async def on_delete(ctx: tp.CallbackContext):
    await tp.edit(ctx.query, tp.text(f"Deleted #{ctx.data['id']}"))

router.attach(app)
button = router.btn("Delete", "delete", {"id": 42}, owner_id=user_id)
```

## 5. Interactive `PollView` & Ephemeral `send_temp()`

```python
poll = tp.PollView("Pick a layout:", ["Bento", "Accordion", "Cards"])
await tp.send(client, chat_id, poll.render())

# Auto-edits to "⏱ Expired" (or deletes with on_expire="delete") after 30s
await tp.send_temp(client, chat_id, tp.text("OTP: 482910"), ttl=30.0)
```

## 6. Broadcasting Suite (`tp.broadcast`)

- Card presets: `tp.promo_card`, `tp.release_card`, `tp.alert_card`, `tp.digest_card`
- Effects: `eff = await tp.pick_effect(client, "🎉")`
- Runner: `report = await tp.broadcast(client, user_ids, card, admin_chat_id=admin_id, dry_run=False)`
- Exports: `report.dead_ids`, `report.to_card()`, `report.to_csv()`, `report.to_json()`, `report.to_document()`
