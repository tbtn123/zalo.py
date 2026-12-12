# Message filters

`@bot.on_message(...)` accepts four filters:

| Filter | Matches when |
| --- | --- |
| `text` | The content equals this exact string |
| `contains` | The content contains this substring |
| `regex` | `re.match` succeeds on the content |
| `step` | The sender's session is on this step |

Filters are ANDed:

```python
@bot.on_message(contains="order", step="confirm")
async def confirm_order(message, session):
    ...
```

This handler runs only when the text contains `order` **and** the session is on the
`confirm` step.

## What if you don't use filters?

You end up stuffing everything into one function:

```python
@bot.on_message()
async def everything(message, session):
    if message.text == "/start":
        ...
    elif message.text and "hello" in message.text:
        ...
    elif message.text and message.text.startswith("/"):
        ...
```

Adding a new behavior means editing an old function. Easy to miss a case.

With filters, each behavior lives in one place:

```python
@bot.on_message(text="/start")
async def start(message, session):
    ...

@bot.on_message(contains="hello")
async def hello(message, session):
    ...

@bot.on_message(regex=r"^/")
async def command(message, session):
    ...
```

## `text`: exact match

```python
@bot.on_message(text="ping")
async def ping(message, session):
    await message.send("pong")
```

Matches only when `message.text == "ping"`. `"ping me"` does not match.

## `contains`: substring match

```python
@bot.on_message(contains="hello")
async def hello(message, session):
    await message.send("hi!")
```

Matches `hello`, `hello there`, and `say hello`. This is the most flexible filter for
simple bots.

`contains` compares the literal text, so `"Hello"` does not match `"hello"`. For a
case-insensitive match, use `regex` with `(?i)`.

## `regex`: regular expressions

```python
@bot.on_message(regex=r"^/start")
async def start(message, session):
    await message.send("bot is alive")
```

zalo.py uses `re.match`, which anchors at the start of the string. The `^` is redundant
but makes the intent clear.

```python
@bot.on_message(regex=r"(?i)^/echo\s+(.+)")
async def echo(message, session):
    text = message.text or ""
    ...
```

If you combine `step` with `regex`, both conditions must pass.

## `step`: conversation state

```python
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

The next message from the same person in the same chat matches `step="name"`. Other
people are unaffected because each person has their own session.

## Registration order matters

zalo.py checks handlers in registration order and stops at the first match.

```python
@bot.on_message()
async def catch_all(message, session):
    print("I catch everything!")

@bot.on_message(contains="hello")
async def hello(message, session):
    await message.send("hi!")
```

Here `hello` never runs because `catch_all` comes first and matches everything.

Rule of thumb: specific handlers first, catch-all last.

```python
@bot.on_message(text="/start")
async def start(message, session): ...

@bot.on_message(contains="hello")
async def hello(message, session): ...

@bot.on_message()          # last
async def log(message, session):
    print(message.text)
```

## Calling handlers directly

Both `start_polling()` and the webhook path call `handle_update()`. You can call it
directly, which is useful for tests:

```python
from zalo_py.models import Message

message = Message.from_dict(
    {
        "message_id": "1",
        "date": 0,
        "from": {"id": "u1", "display_name": "Tester"},
        "chat": {"id": "c1", "chat_type": "PRIVATE"},
        "text": "hello",
    },
    bot=bot,
)

await bot.handle_update(message)
```

`handle_update()` returns whatever the handler returns. If nothing matches, or if
`message.chat` or `message.sender` is `None`, it returns `None`.

## Summary

- Four filters: `text`, `contains`, `regex`, `step`.
- Multiple filters must all pass.
- The first matching handler wins.
- Put specific handlers first, catch-all last.
- `handle_update()` lets you test without the network.

Next: [Multi-step conversations](sessions.md) to use `step` in a real flow.
