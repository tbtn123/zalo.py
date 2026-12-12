# Multi-step conversations

The bot does not remember anything between messages. Each message is a separate event.
If you ask "What is your name?" and the next message is "Nam", the bot needs to know that
"Nam" answers that question.

A conversation session, called `session` in code, solves that. It remembers which step
you are on and what has been collected.

## When is a session created?

zalo.py creates a session right before handling a message, when none exists:

```python
session_id = f"{message.chat.id}:{message.sender.id}"
session = self._upsert_session(session_id)
```

You don't create it. Handlers just use it.

## Parts of a session

```python
session.id          # "c1:u1"
session.step        # "name" or None
session.data        # dict, may be None when newly created
session.expires_at  # epoch seconds
```

A new session has `data = None`. Don't assign `session.data["x"] = ...` on the first use.
Initialize it first:

```python
session.data = session.data or {}
session.data["name"] = message.text
```

## `set_step()`

```python
session.set_step("name", seconds=60)
```

It sets `step` to `"name"` and sets a new deadline to now plus `seconds`.

If you pass `None` for `step`, the current step is kept and only the deadline is extended.
To clear the step entirely, use `session.clear()`.

If `seconds=None`, the internal default is 15 seconds.

## `clear()`

```python
session.clear()
```

Resets `step = None`, `data = {}`, and `expires_at = 0`. Use it when a conversation flow
ends.

## Expiry

Sessions have a deadline. Once expired, a session is treated as gone. The next message
creates a new session, and the old `step` and `data` are lost.

With the default storage, zalo.py sweeps expired sessions at most once every 60 seconds so
memory does not grow forever. Custom storage handles expiry itself, for example with a
Redis TTL.

The deadline is set when the session is created and does not slide on every message. To
extend it on each message, call `session.set_step(session.step, seconds=...)` inside the
handler.

## Example: an order flow

```python
@bot.on_message(text="/order")
async def order_start(message, session):
    session.set_step("item", seconds=120)
    await message.send("What would you like to order?")


@bot.on_message(step="item")
async def order_item(message, session):
    session.data = session.data or {}
    session.data["item"] = message.text
    session.set_step("address", seconds=120)
    await message.send("Where should we deliver?")


@bot.on_message(step="address")
async def order_address(message, session):
    session.data = session.data or {}
    session.data["address"] = message.text

    await message.send(
        f"Got it: {session.data['item']}, deliver to {session.data['address']}"
    )
    session.clear()
```

The flow:

1. The user types `/order`. The session moves to step `item`.
2. The next message from that user matches `step="item"`. The item is saved and the
   session moves to `address`.
3. The next message matches `step="address"`. The order is confirmed, then `clear()`.

Someone else sending `hello` during this flow is not pulled in, because their session is
different.

## Shared by polling and webhooks

State lives on `Bot`, independent of how messages arrive. Switch from polling to webhook
and sessions keep working, as long as it is the same `Bot` process.

If you run multiple processes, each process keeps its own copy of the state. Users can
"lose their memory" when a message lands on another process. For important multi-step
flows, run one process or pass a shared `session_storage` (see below).

## Custom storage { #custom-storage }

By default `Bot` keeps sessions in memory with `MemorySessionStorage`. To use Redis, a
database, or anything else, write a class that follows `SessionStorage` and pass it to
`Bot`:

```python
import json
import time

from zalo_py.core import Bot
from zalo_py.models import Session


class RedisSessionStorage:
    def __init__(self, redis):
        self.redis = redis

    async def get(self, session_id):
        raw = await self.redis.get(f"session:{session_id}")
        if raw is None:
            return None
        session = Session.from_dict(json.loads(raw))
        return None if session.is_expired else session

    async def save(self, session):
        ttl = max(1, (session.expires_at or 0) - int(time.time()))
        await self.redis.set(
            f"session:{session.id}",
            json.dumps(session.to_dict()),
            ex=ttl,
        )

    async def delete(self, session_id):
        await self.redis.delete(f"session:{session_id}")

    async def close(self):
        await self.redis.aclose()


bot = Bot("token", session_storage=RedisSessionStorage(redis))
```

The storage contract:

- `get()` returns `None` when the session is missing or expired.
- `save()` replaces the session by `session.id`.
- `Bot` calls `save()` after a matching handler finishes, so you don't save by hand. If
  the handler calls `session.clear()`, `Bot` calls `delete()` instead of `save()`.
- `Bot` only closes the default storage. Storage you pass in is yours to manage.
- `session.data` must be convertible to your backend's format (for example JSON).

If one Redis instance is shared by several bots, add a per-bot prefix to the keys so
sessions do not mix.

`bot.sessions` only works with the default storage. With custom storage, read through
your backend instead.

## Summary

- Sessions are created automatically per chat and sender.
- `set_step()` changes the step and sets a deadline. `clear()` resets.
- `data` may be `None`, so initialize it before use.
- The deadline counts from creation and does not slide.
- State is in memory by default; pass `session_storage` to use Redis or a database.

Next: [Sending messages](messages.md) to build richer replies.
