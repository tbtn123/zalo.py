# zalo.py

Write Zalo bots in Python without building the API calls, response parsing, and
conversation state yourself.

[First bot](getting-started/quickstart.md){ .md-button .md-button--primary }
[Installation](getting-started/installation.md){ .md-button }
[GitHub](https://github.com/tbtn123/zalo.py){ .md-button }

The Vietnamese edition is available in the language menu at the top right.

## Why zalo.py?

<div class="grid cards" markdown>

- :material-rocket-launch-outline: **Running in minutes**

    ---

    Create a `Bot`, register one handler, call `start_polling()`. No server and no
    complicated setup.

- :material-filter-variant: **Readable filters**

    ---

    Pick messages with `text`, `contains`, `regex`, or `step`. The first matching
    handler wins, so the control flow stays obvious.

- :material-message-processing-outline: **Remembers context**

    ---

    Each person in each chat gets its own `Session`. Build multi-step flows without
    managing global variables.

- :material-swap-horizontal: **Polling or webhooks**

    ---

    Change how messages arrive without rewriting your handlers. Both paths call the
    same `handle_update()`.

</div>

## Install

```bash
pip install zalo-py
```

With webhook support:

```bash
pip install "zalo-py[webhook]"
```

See [Installation](getting-started/installation.md) for requirements and how to work
inside the repository.

## Example

```python title="bot.py"
import asyncio

from zalo_py.core import Bot

bot = Bot("your-bot-token")


@bot.on_message(contains="hello")
async def hello(message, session):
    await message.send("hi!")


asyncio.run(bot.start_polling())
```

Replace `your-bot-token` with a token from Zalo Bot Platform, run `python bot.py`, then
send `hello` to the bot.

## Where to go next

<div class="grid cards" markdown>

- :material-book-open-variant: **[First bot](getting-started/quickstart.md)**

    Step by step, line by line, with a full example you can run right away.

- :material-shape-outline: **[Concepts](getting-started/concepts.md)**

    `Bot`, `Message`, `Chat`, `User`, `Session`, and how they fit together.

- :material-send-outline: **[Sending messages](guides/messages.md)**

    Text, photos, stickers, voice, and the "typing" indicator.

- :material-code-json: **[API Reference](reference/api.md)**

    Look up methods, attributes, and models quickly.

</div>

## Notes

zalo.py is still experimental, so the API may change. Python 3.11 or newer is required.
