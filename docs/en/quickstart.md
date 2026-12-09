# First bot

Follow these steps in order and you get a working bot:

1. Create a `Bot` with your token.
2. Write a message handler.
3. Reply with `message.send`.
4. Run `start_polling`.

No webhook and no server yet.

## Prepare the token

Get a token from Zalo Bot Platform. Don't paste it into your code; keep it in an
environment variable:

```bash
export ZALO_BOT_TOKEN="your-bot-token"
```

```python
import os

token = os.environ["ZALO_BOT_TOKEN"]
```

If you use a `.env` file, add it to `.gitignore`.

## Step 1. Create the bot

```python
from zalo_py.core import Bot

bot = Bot(os.environ["ZALO_BOT_TOKEN"])
```

`Bot(...)` does not make any network calls. It only prepares the client. That means
you can create the bot at module level without slowing down imports or risking a
network error at import time.

## Step 2. Write a message handler

```python
@bot.on_message(contains="hello")
async def say_hello(message, session):
    await message.send("hi!")
```

Part by part:

- `@bot.on_message(contains="hello")` registers this function for messages that
  contain the word `hello`.
- `async def say_hello(message, session)` is the function that runs. It receives two
  arguments:
  - `message`: the incoming message, with `text`, `sender`, and `chat`.
  - `session`: state for this sender in this chat.
- `await message.send("hi!")` replies to the same chat. You don't need the chat id.

While answering a message, `message.send` is the short path. To send proactively to a
different chat, use `bot.send_message(chat_id, text)`.

## Step 3. Run the bot

```python
import asyncio

asyncio.run(bot.start_polling())
```

`start_polling()` runs until stopped. It does three things:

1. Deletes any existing webhook, because Zalo delivers messages to only one place.
2. Asks Zalo for new messages.
3. Finds the matching handler and runs it.

If polling is still unclear, read [Long polling](polling.md) later. For now, try it.

## Full example

```python title="bot.py"
import asyncio
import os

from zalo_py.core import Bot

bot = Bot(os.environ["ZALO_BOT_TOKEN"])


@bot.on_message(contains="hello")
async def say_hello(message, session):
    await message.send(f"Hello {message.sender.display_name}!")


async def main():
    try:
        me = await bot.get_me()
        print(f"Running: {me.account_name} ({me.id})")
        await bot.start_polling()
    finally:
        bot.stop_polling()
        await bot.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
```

Run it:

```bash
python bot.py
```

Then send `hello` to the bot on Zalo.

## Why `finally`?

`start_polling()` runs forever. When you press `Ctrl+C`, the program gets
`KeyboardInterrupt`. The `finally` block makes sure the HTTP connection is closed even
when you exit halfway.

For long-running bots, keep this habit.

## The first matching handler wins

Suppose two handlers have the same filter:

```python
@bot.on_message(contains="hello")
async def first(message, session):
    ...

@bot.on_message(contains="hello")
async def second(message, session):
    ...
```

Only `first` runs. zalo.py checks handlers in registration order and stops at the
first match.

That is why a catch-all handler, `@bot.on_message()` with no filters, must be
registered last. Otherwise it takes every message.

## If the bot doesn't reply

Quick checks:

- Is the token correct? Try `await bot.get_me()`.
- Does the message match the filter? `contains` is case-sensitive.
- Is a catch-all handler registered before it?
- Does the message have `chat` and `sender`?

## Summary

- Create `Bot(token)` once.
- Register handlers with `@bot.on_message(...)`.
- Reply with `message.send(...)`.
- Run with `asyncio.run(bot.start_polling())`.
- Close the bot in `finally`.

Next: [Concepts](concepts.md).
