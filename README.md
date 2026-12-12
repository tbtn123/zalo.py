# zalo.py

Async Python wrapper for the [Zalo Bot API](https://docs.zaloplatforms.com/docs/BOT/apis/).

It uses `asyncio` and `httpx`. You write small handlers, then run the bot with long
polling or a webhook. Python 3.11+.

## Features

- Async client with no blocking calls.
- Handler filters: `text`, `contains`, `regex`, and `step`.
- One session per user per chat, with a TTL and pluggable storage.
- Long polling and webhooks share the same handlers.
- Retries on network errors and 429 quota errors.
- Typed models: `Message`, `Chat`, `User`, `Session`, `BotInfo`, `Update`.
- One error type, `ZaloAPIError`, with `error_code` and `description`.

## Install

Core install (long polling only):

```bash
pip install zalo-py
```

Webhook support:

```bash
pip install "zalo-py[webhook]"
```

## Documentation

Full documentation, in two languages:

- [Tiếng Việt](https://tbtn123.github.io/zalo.py/)
- [English](https://tbtn123.github.io/zalo.py/en/)

The source lives in [`docs/`](docs/), with parallel Vietnamese pages in
[`docs/vi/`](docs/vi/) and English pages in [`docs/en/`](docs/en/).

## Quick start

```python
import asyncio

from zalo_py.core import Bot

bot = Bot("your-bot-token")


@bot.on_message(contains="hello")
async def hello(message, session):
    await message.send("hi!")


asyncio.run(bot.start_polling())
```

## Handlers

Decorators register a function. Filters are ANDed, and the first match wins.

```python
@bot.on_message(text="ping")
async def ping(message, session):
    await message.typing()
    await message.send("pong")


@bot.on_message(regex=r"^/start")
async def start(message, session):
    session.set_step("name", seconds=60)
    await message.send("What is your name?")


@bot.on_message(step="name")
async def save_name(message, session):
    session.data = session.data or {}
    session.data["name"] = message.text
    await message.send(f"Hello {session.data['name']}!")
    session.clear()
```

## Sessions

A session is stored under `"<chat_id>:<sender_id>"`. Use it for multi-step
conversations. Set the step with `session.set_step(...)`, then match it with
`@bot.on_message(step=...)`. Sessions expire after `session_ttl` seconds.

Sessions live in memory by default. To share them across processes, write a class
following `zalo_py.storage.SessionStorage` and pass it to the bot:

```python
from zalo_py.core import Bot

bot = Bot("your-bot-token", session_storage=MyRedisStorage(redis))
```

`SessionStorage` has async `get`, `save`, `delete`, and `close` methods. The bot
calls `save` after each matching handler finishes, so handler changes persist
automatically.

## Webhook

Webhooks use the same handlers. Set the public URL first:

```python
await bot.set_webhook("https://example.com/webhook", "a-secret-token")
await bot.run_webhook(host="0.0.0.0", port=8080)
```

Zalo sends the secret in the `X-Bot-Api-Secret-Token` header. Requests with a wrong
or missing secret get `403`.

## Examples

- [`local_testing/bot.py`](local_testing/bot.py) - polling bot with a few handlers
- [`local_testing/webhook_bot.py`](local_testing/webhook_bot.py) - same bot behind a webhook

## API

The main class is [`Bot`](src/zalo_py/core.py). It has methods for messages,
stickers, photos, voice, chat actions, updates, and webhook management. Every public
method has a docstring with arguments and errors.

Models live in [`src/zalo_py/models.py`](src/zalo_py/models.py). `Message` and `Chat`
also have shortcut methods such as `send()`, `send_photo()`, and `typing()`.

## Notes

- Text is limited to 2000 characters per message.
- Media is sent by URL. `send_voice` only accepts `.aac` files.
- Webhook URLs must use `https://`.
- `get_update()` returns `None` when a poll times out.

## Project layout

```
src/zalo_py/core.py        Bot class, polling and dispatch
src/zalo_py/models.py      dataclass models
src/zalo_py/storage.py     session storage protocol and in-memory default
src/zalo_py/http.py        httpx client with retries
src/zalo_py/webhook.py     Starlette webhook server
src/zalo_py/enum.py        ParseMode, ChatAction, MessageType
src/zalo_py/exceptions.py  ZaloAPIError
```

## For LLMs and coding agents

- [`llms.txt`](llms.txt) - short project context and links
- [`AGENTS.md`](AGENTS.md) - repo map and development commands

## License

MIT
