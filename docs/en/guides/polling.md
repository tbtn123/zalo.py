# Long polling

The bot needs to know when a message arrives. There are two ways: the bot asks Zalo
repeatedly, or Zalo calls your server. Long polling is the first way, and the easiest to
run.

## How long polling works

Regular polling asks over and over: "Anything? Anything?" It wastes API calls and still
adds latency.

Long polling asks once, and Zalo keeps the connection open until a message arrives or the
wait times out. The bot does not have to ask continuously and still receives messages
almost immediately.

## Run it

```python
import asyncio

from zalo_py.core import Bot

bot = Bot("your-bot-token")


@bot.on_message(contains="ping")
async def ping(message, session):
    await message.send("pong")


if __name__ == "__main__":
    asyncio.run(bot.start_polling())
```

`start_polling()` runs until stopped. It stops when you call `bot.stop_polling()`, when
the task is cancelled, or when the process exits.

## Parameters

```python
await bot.start_polling(
    timeout=35,             # seconds to wait per poll
    delete_webhook=True,    # delete an existing webhook first
)
```

| Parameter | Default | Meaning |
| --- | --- | --- |
| `timeout` | `35` | Seconds to wait per poll. `None` uses the default |
| `delete_webhook` | `True` | Delete the webhook first, since Zalo delivers to only one place |

Zalo does not send to webhooks and polling at the same time. If a webhook is still
registered, messages go there and polling sees nothing. `start_polling()` deletes it for
you.

Errors `400` and `404` are ignored during deletion, usually because no webhook exists.
Other errors are still raised.

## Stop the bot

Soft stop:

```python
bot.stop_polling()
```

This only sets `is_running = False`. The loop stops after the current poll finishes, so
it can take up to `timeout` seconds.

Hard stop:

```python
task = asyncio.create_task(bot.start_polling())
...
task.cancel()
```

`cancel()` makes the loop exit immediately. Remember to `await` the task to clean up:

```python
task.cancel()
try:
    await task
except asyncio.CancelledError:
    pass
```

## Clean shutdown

```python
async def main():
    try:
        await bot.start_polling()
    finally:
        bot.stop_polling()
        await bot.close()
```

`await bot.close()` closes the HTTP connection. For long-running bots, keep this step.

## When a poll fails

`start_polling()` prints the error and retries after one second. A brief network problem
does not stop the bot.

When a poll times out, Zalo returns code `408`. zalo.py treats that as "no new messages"
and returns `None` instead of raising.

To control the loop yourself, use `get_update()`:

```python
while True:
    update = await bot.get_update(timeout=35)
    if update and update.message:
        await bot.handle_update(update.message)
```

## Polling or webhook?

| | Long polling | Webhook |
| --- | --- | --- |
| Public domain needed | No | Yes, must be `https://` |
| Latency | Low | Slightly lower |
| Reliability | Depends on your network | Depends on your server |
| Runs locally | Very easy | Needs a tunnel |
| Best for | Learning, experiments, small bots | Production, many users |

For a basic bot, switching from polling to webhook does not require changing the handlers
you wrote. Both paths call `handle_update()`.

## Summary

- `start_polling()` is the fastest way to run a bot.
- It deletes the webhook first.
- `timeout` defaults to 35 seconds. Code `408` means no messages.
- `stop_polling()` stops softly. `task.cancel()` stops immediately.
- Remember `await bot.close()` on exit.

Next: [Webhook](webhook.md) when you need a public endpoint.
