# API Reference

This page collects the methods and models for quick lookup. Every public method is async
unless noted otherwise.

## `Bot`

```python
from zalo_py.core import Bot

bot = Bot(
    token,
    webhook_secret=None,
    session_ttl=3600,
    max_retries=3,
    session_storage=None,  # defaults to MemorySessionStorage
)
```

### Attributes

| Attribute | Type | Notes |
| --- | --- | --- |
| `token` | `str` | Bot token |
| `info` | `BotInfo \| None` | Result of `get_me()` |
| `is_running` | `bool` | `True` while polling runs |
| `handlers` | `list[dict]` | Handlers, in registration order |
| `sessions` | `dict[str, Session]` | In-memory sessions; only with the default storage |
| `session_storage` | `SessionStorage` | Where sessions are loaded and saved |
| `webhook_secret` | `str \| None` | Secret used to verify webhooks |
| `session_ttl` | `int` | Session lifetime, in seconds |

### Lifecycle

| Method | Description |
| --- | --- |
| `await bot.close()` | Closes the HTTP connection. Safe to call more than once |
| `async with Bot(...) as bot` | Closes automatically when the block ends |

### Registering and calling handlers

| Method | Description |
| --- | --- |
| `bot.on_message(text=None, regex=None, step=None, contains=None)` | Decorator that registers a handler |
| `await bot.handle_update(message)` | Runs the first matching handler and returns its result |

`on_message` is not async. It returns a decorator.

### Bot info

| Method | Returns | Notes |
| --- | --- | --- |
| `await bot.get_me()` | `BotInfo` | Also stores the result on `bot.info` |
| `bot.get_chat(chat_id, type)` | `Chat` | Does not call the API |

### Sending messages

| Method | Returns | Notes |
| --- | --- | --- |
| `await bot.send_message(chat_id, text, parse_mode=None, text_styles=None)` | `Message` | Text is 1 to 2000 characters |
| `await bot.send_photo(chat_id, photo_url, caption=None)` | `Message` | Photo via public URL |
| `await bot.send_sticker(chat_id, sticker_id)` | `Message` | |
| `await bot.send_voice(chat_id, voice_url)` | `Message` | URL must end with `.aac` |
| `await bot.send_action(chat_id, action=ChatAction.TYPING)` | `bool` | Returns `True` when the API accepts |

### Receiving messages

| Method | Returns | Notes |
| --- | --- | --- |
| `await bot.get_update(timeout=None)` | `Update \| None` | `None` on timeout, code 408 |
| `await bot.start_polling(timeout=None, delete_webhook=True)` | `None` | Runs until stopped |
| `bot.stop_polling()` | `None` | Soft stop, not async |

### Webhooks

| Method | Returns | Notes |
| --- | --- | --- |
| `await bot.set_webhook(url, secret_token)` | `WebhookSetResult` | URL must be `https://`, secret 8 to 256 characters |
| `await bot.delete_webhook()` | `WebhookInfo` | |
| `await bot.get_webhook_info()` | `WebhookInfo` | An empty `url` means no webhook is set |
| `await bot.test_webhook()` | `WebhookVerification` | Calls the webhook once |
| `await bot.handle_webhook_request(headers, body)` | `WebhookResponse` | Works with any framework |
| `await bot.run_webhook(host="127.0.0.1", port=8080, path="/webhook")` | `None` | Requires the `webhook` extra |

## Models

```python
from zalo_py.models import (
    BotInfo, Chat, Message, Session, Update,
    User, WebhookInfo, WebhookResponse,
    WebhookSetResult, WebhookVerification,
)
```

### `Message`

| Field | Type |
| --- | --- |
| `message_id` | `str` |
| `date` | `int` |
| `message_type` | `str \| None` |
| `sender` | `User \| None` |
| `chat` | `Chat \| None` |
| `text` | `str \| None` |
| `photo_url` | `str \| None` |
| `caption` | `str \| None` |
| `sticker_code` | `str \| None` |
| `sticker_url` | `str \| None` |
| `voice_url` | `str \| None` |

Properties: `is_text`, `is_photo`, `has_caption`, `is_sticker`, `is_voice`.

Methods: `send`, `send_photo`, `send_sticker`, `send_voice`, `typing`.

### `Chat`

| Field | Type |
| --- | --- |
| `id` | `str` |
| `chat_type` | `str` |

Methods: `send_message`, `send_photo`, `send_sticker`, `send_voice`, `typing`.

### `User`

| Field | Type |
| --- | --- |
| `id` | `str` |
| `display_name` | `str` |
| `is_bot` | `bool` |

### `Session`

| Field or method | Type | Notes |
| --- | --- | --- |
| `id` | `str` | `"<chat_id>:<sender_id>"` |
| `step` | `str \| None` | Current step |
| `data` | `dict \| None` | May be `None` for a new session |
| `expires_at` | `int \| None` | Epoch seconds |
| `set_step(step, seconds)` | | Changes the step and sets the deadline |
| `clear()` | | Resets step, data, and deadline |
| `is_expired` | `bool` | Property |
| `to_dict()` | `dict` | For storage backends |
| `from_dict(data)` | `Session` | Classmethod, for storage backends |

### `Update`

| Field | Type |
| --- | --- |
| `event_name` | `str` |
| `message` | `Message \| None` |

### `BotInfo`

| Field | Type |
| --- | --- |
| `id` | `str` |
| `account_name` | `str` |
| `account_type` | `str` |
| `can_join_groups` | `bool` |

### Webhook models

| Model | Fields |
| --- | --- |
| `WebhookInfo` | `url`, `updated_at` |
| `WebhookVerification` | `ok`, `url`, `outcome`, `hint` |
| `WebhookSetResult` | `url`, `updated_at`, `verification` |
| `WebhookResponse` | `status`, `body` |

## Storage

```python
from zalo_py.storage import MemorySessionStorage, SessionStorage
```

| Method | Description |
| --- | --- |
| `await storage.get(session_id)` | Returns a `Session`, or `None` when missing or expired |
| `await storage.save(session)` | Replaces the session by `session.id` |
| `await storage.delete(session_id)` | Removes the session |
| `await storage.close()` | Releases resources |

`MemorySessionStorage` is the default. Write a class that follows `SessionStorage` and pass
it via `Bot(session_storage=...)` to use Redis or a database.

## Enums

```python
from zalo_py.enum import ChatAction, MessageType, ParseMode
```

| Enum | Values |
| --- | --- |
| `ParseMode` | `HTML="html"`, `MARKDOWN="markdown"` |
| `ChatAction` | `TYPING="typing"`, `UPLOAD_PHOTO="upload_photo"` |
| `MessageType` | `TEXT="CHAT_TEXT"`, `PHOTO="CHAT_PHOTO"`, `STICKER="CHAT_STICKER"` |

## Exceptions

```python
from zalo_py.exceptions import ZaloAPIError
```

| Attribute or method | Type |
| --- | --- |
| `error_code` | `int \| str` |
| `description` | `str` |
| `to_dict()` | `dict` |

## Constants

```python
from zalo_py.core import (
    DEFAULT_POLLING_TIMEOUT,  # 35
    DEFAULT_SESSION_TTL,      # 3600
    MAX_MESSAGE_LENGTH,       # 2000
    WEBHOOK_SECRET_HEADER,    # "X-Bot-Api-Secret-Token"
)
```
