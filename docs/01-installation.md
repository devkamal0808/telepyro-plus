# Installation

```bash
pip install telepyro-plus
# or directly from GitHub:
pip install git+https://github.com/devkamal0808/telepyro-plus.git
```

## Requirements

- Python 3.10+
- [Kurigram](https://pypi.org/project/Kurigram/) 2.2.26+ — the actively
  maintained Pyrogram fork (still `import pyrogram`) that added Rich
  Messages support (Bot API 10.1+). Plain upstream Pyrogram does **not**
  have `Client.send_rich_message` / `types.InputRichMessage` / etc., so
  TelePyro+ needs Kurigram specifically, not just "any Pyrogram-like library."

If you already depend on `pyrogram` in your project and it's actually
Kurigram under the hood, you're fine — `pip install telepyro-plus` pulls in
`Kurigram>=2.2.26` as a dependency automatically if it's missing.

## Importing

```python
import telepyro_plus as tp
```

Everything in this documentation assumes that import alias (`tp`). There is
no submodule structure to worry about — every builder, every send/edit
function, everything is a flat top-level name on the package:

```python
tp.bold(...)
tp.btn(...)
tp.para(...)
tp.message(...)
tp.send(...)
```

You can also import individual names directly if you prefer:

```python
from telepyro_plus import message, para, bold, btn, buttons, send
```

## Do you need a bot token?

TelePyro+ works with **both** a bot client (`bot_token="..."`) and a user
client (a logged-in session via `Client("name", api_id=..., api_hash=...)`
+ phone login, no bot token). You don't have to choose ahead of time —
`send()`/`edit()`/`reply()` detect which kind of client you passed at call
time and behave correctly either way. See
[07-sending-editing-replying.md](07-sending-editing-replying.md) for exactly
what "behave correctly either way" means.
