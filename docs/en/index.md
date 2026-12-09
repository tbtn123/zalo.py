# Introduction

[Tiếng Việt](../vi/index.md){ .md-button }

zalo.py lets you write Zalo bots in Python without building the API calls, response
parsing, and conversation state yourself.

You only write the functions that answer messages. The library handles the rest.

## What it can do

- Receive messages with long polling or webhooks.
- Reply with text, photos, stickers, voice, and the "typing" indicator.
- Pick which messages to handle with simple filters: exact text, substring, or a
  regular expression.
- Remember state for each person in each chat, so you can build multi-step flows.
- Retry automatically when the network fails or Zalo reports a quota error.

## Install

```bash
pip install zalo-py
```

Add webhook support when you need it:

```bash
pip install "zalo-py[webhook]"
```

## First bot

Create a file named `bot.py`:

```python
import asyncio

from zalo_py.core import Bot

bot = Bot("your-bot-token")


@bot.on_message(contains="hello")
async def hello(message, session):
    await message.send("hi!")


asyncio.run(bot.start_polling())
```

Replace `your-bot-token` with a token from Zalo Bot Platform, then run:

```bash
python bot.py
```

Send `hello` to the bot and you get `hi!` back.

In this example you only need to care about `message.send`. The `session` argument is
for multi-step conversations and is explained later.

## Keep reading

- [Installation](installation.md): core or webhook install.
- [First bot](quickstart.md): step by step, line by line.
- [Concepts](concepts.md): the objects you meet while writing a bot.
- [Long polling](polling.md) and [Webhook](webhook.md): two ways to receive messages.
- [Message filters](handlers.md): choose which messages to handle.
- [Multi-step conversations](sessions.md): remember state between messages.
- [Sending messages](messages.md): text, photos, stickers, voice.
- [Error handling](errors.md): when Zalo or the network fails.
- [API reference](api.md): look up methods and models.
- [FAQ](faq.md): common questions.

## Notes

zalo.py is still experimental, so the API may change. Python 3.11 or newer is required.
