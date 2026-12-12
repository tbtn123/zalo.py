# FAQ

## The bot runs but doesn't reply

Check in order:

1. Is the token correct? Call `await bot.get_me()` and see whether it errors.
2. Does the message match the filter? `text` must match exactly, `contains` only needs the
   substring, and `regex` matches from the start of the string.
3. Is there a catch-all handler registered earlier? zalo.py only runs the first matching
   handler.
4. Is the conversation on a different step? If the handler uses `step=...`, the session
   must be on that exact step.
5. Does the message include both sender and chat info? Messages missing either are skipped.

## Should I use polling or webhooks?

- For a quick test without a domain: use polling.
- If you already have a server and want stable delivery: use a webhook.
- You don't rewrite the bot when you switch. Reply logic stays the same, because the two
  paths only differ in where messages come from.

See [Long polling](../guides/polling.md) and [Webhook](../guides/webhook.md).

## Why does `start_polling()` delete my webhook?

Because Zalo delivers messages to only one place. If a webhook is still registered, polling
receives nothing. If you are sure you don't want it deleted, use
`start_polling(delete_webhook=False)`.

## How do I know the bot is connected?

```python
me = await bot.get_me()
print(me.account_name, me.id)
```

If it errors, the token is usually wrong.

## Why doesn't my handler receive `step`?

- `session.set_step("name", seconds=60)` must run before the next message.
- `set_step(None, seconds=...)` does not clear the current step; it only extends the
  deadline. Use `session.clear()` to clear it.
- When the session expires, `step` is lost. By default a session lives 3600 seconds and
  does not slide on every message.

## Why is `session.data` `None`?

A new session has `data = None`. Initialize it before writing:

```python
session.data = session.data or {}
session.data["key"] = value
```

## Sending a photo fails?

- The URL must be public, because Zalo downloads the image from the internet.
- Try opening the URL in a private browser window.
- `caption` is optional.

## `send_voice` raises `ValueError`?

`send_voice` only accepts `.aac` files. Other extensions such as `.mp3`, `.wav`, and `.ogg`
are rejected before the network call. The query string is ignored, so `audio.aac?v=2` is
valid.

## How long can text be?

At most 2000 characters (`MAX_MESSAGE_LENGTH`). Empty or whitespace-only text is also
rejected. For longer content, split it and send multiple messages.

## The webhook returns `403`?

The `X-Bot-Api-Secret-Token` header is wrong or missing. Check:

- The registered secret matches the secret in use.
- A proxy or tunnel is not dropping the header.
- The secret is 8 to 256 characters long.

## The webhook returns `400`?

The body is not valid JSON. Check `Content-Type: application/json` and the payload.

## Why does a failing handler still return `200`?

To stop Zalo from resending forever. The error is printed to `stderr`; check the logs.

## Can I use Flask or Django for webhooks?

Yes. Call `handle_webhook_request()`, which only needs headers and a body:

```python
result = await bot.handle_webhook_request(headers, body)
return result.status, result.body
```

It does not depend on Starlette, so it works with any framework.

## Running several bots at once?

One token, one `Bot`:

```python
bot_a = Bot(token_a)
bot_b = Bot(token_b)

await asyncio.gather(
    bot_a.start_polling(),
    bot_b.start_polling(),
)
```

Each bot has its own handlers and conversation state.

## Is conversation state shared across processes?

No. By default state lives in each process's memory. With multiple processes, each one
keeps a separate copy, so users can "lose their memory" when a message lands on another
process.

For important multi-step flows, run one process or pass a shared `session_storage` such as
Redis or a database. See [Custom storage](../guides/sessions.md#custom-storage).

## Do I need to change handlers when switching from polling to webhooks?

No. Both paths call the same handlers you wrote. You only change how messages arrive and
register the webhook URL.

## How do I remove the webhook and go back to polling?

```python
await bot.delete_webhook()
await bot.start_polling()
```

`start_polling()` also deletes the webhook first and ignores errors 400 and 404.
