# Concepts

zalo.py has five objects you will use every day, plus a few helpers for webhooks.

## How the objects fit together

| Object | Represents |
| --- | --- |
| `Bot` | The Zalo API connection, handlers, and conversation state |
| `Message` | An incoming or sent message |
| `Chat` | A conversation |
| `User` | The sender |
| `Session` | Conversation state for one person in one chat |

A `Bot` owns handlers and sessions. A `Message` arrives with a `Chat` and a `User`, and
gives you a `Session` while a handler runs.

## `Bot`

One token, one `Bot`.

```python
from zalo_py.core import Bot

bot = Bot(
    "token",
    session_ttl=3600,   # how long a session lives, in seconds
    max_retries=3,      # attempts per API call
    # session_storage=...  # optional: Redis, database, ...
)
```

Common attributes:

| Attribute | Meaning |
| --- | --- |
| `info` | Result of `get_me()`, or `None` before it is called |
| `is_running` | `True` while polling runs |
| `handlers` | Registered handlers, in registration order |
| `sessions` | In-memory sessions; only available with the default storage |
| `session_storage` | Where sessions are loaded and saved |

`Bot` works as a context manager:

```python
async with Bot("token") as bot:
    await bot.start_polling()
```

Leaving the block closes the HTTP connection.

## `Message`

This is the object you handle most. Common fields:

| Field | Type | Notes |
| --- | --- | --- |
| `message_id` | `str` | Message id |
| `date` | `int` | Zalo timestamp |
| `message_type` | `str \| None` | Message type |
| `sender` | `User \| None` | Sender |
| `chat` | `Chat \| None` | Conversation |
| `text` | `str \| None` | Text content |
| `photo_url` | `str \| None` | Photo URL |
| `caption` | `str \| None` | Photo caption |
| `sticker_code` | `str \| None` | Sticker code |
| `sticker_url` | `str \| None` | Sticker URL |
| `voice_url` | `str \| None` | Voice URL |

The Zalo API uses `from`, `sticker`, and `url`. zalo.py renames them to `sender`,
`sticker_code`, and `sticker_url` so they read better. You don't have to remember the
original names.

Some quick checks:

```python
message.is_text
message.is_photo
message.is_sticker
message.is_voice
message.has_caption
```

And reply helpers:

```python
await message.send("text")
await message.send_photo("https://example.com/a.jpg", caption="a photo")
await message.send_sticker("sticker-id")
await message.send_voice("https://example.com/a.aac")
await message.typing()
```

## `Chat`

`Chat` also has send methods, but the chat id is implied:

```python
chat = bot.get_chat("chat-id", "PRIVATE")
await chat.send_message("hello")
await chat.send_sticker("sticker-id")
await chat.typing()
```

`bot.get_chat(...)` only creates a handle. It does not check that the chat exists.

## `User`

```python
message.sender.id
message.sender.display_name
message.sender.is_bot
```

`display_name` comes from the API's `display_name` or `name`.

## `Session`

A session remembers state between messages. Its key:

```
<chat_id>:<sender_id>
```

The same person in two different chats has two different sessions.

```python
session.step
session.data
session.expires_at
session.set_step("name", seconds=60)
session.clear()
```

See [Multi-step conversations](../guides/sessions.md) for details.

## `Update`

`Update` is the wrapper Zalo returns when you ask for new messages:

```python
update.event_name
update.message
```

`start_polling()` takes `update.message` and passes it to the matching handler. You
only touch `Update` when you call `get_update()` yourself.

## Enums

```python
from zalo_py.enum import ChatAction, MessageType, ParseMode

ParseMode.HTML
ParseMode.MARKDOWN

ChatAction.TYPING
ChatAction.UPLOAD_PHOTO

MessageType.TEXT
MessageType.PHOTO
MessageType.STICKER
```

Methods accept either the enum or its string value, so `parse_mode="html"` also works.

## Summary

- `Bot` holds everything. One token, one `Bot`.
- `Message` is what you handle most. It knows where to reply.
- `Chat` and `User` live inside `Message`.
- `Session` remembers conversation state per chat and sender.
- You rarely need to touch `Update`.

Next: [Long polling](../guides/polling.md) or [Webhook](../guides/webhook.md).
