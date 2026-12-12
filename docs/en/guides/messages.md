# Sending messages

There are three ways to send, all with the same result:

```python
await message.send("text")                    # reply to the incoming message
await chat.send_message("text")               # send through a Chat handle
await bot.send_message("chat-id", "text")     # send by chat id
```

Besides text there are photos, stickers, voice, and the "typing" indicator.

## Use `message.send` while replying

When handling a message, the shortest path is to use `message` itself:

```python
@bot.on_message(contains="ping")
async def ping(message, session):
    await message.typing()
    await message.send("pong")
```

`message.send()` takes the chat id from the message. You don't have to remember the id.

The send methods return a new `Message`, also bound to the bot. You can keep replying:

```python
sent = await message.send("line 1")
await sent.send("line 2")
```

## Text

```python
await bot.send_message("chat-id", "Hello")
```

Text must be 1 to 2000 characters:

```python
from zalo_py.core import MAX_MESSAGE_LENGTH

print(MAX_MESSAGE_LENGTH)  # 2000
```

If the text is empty, only whitespace, or longer than 2000 characters, zalo.py raises
`ValueError` before making a network call.

```python
try:
    await bot.send_message("chat-id", "x" * 2001)
except ValueError as exc:
    print(exc)  # text must be at most 2000 characters
```

For longer content, split it and send multiple messages.

## Formatting

```python
from zalo_py.enum import ParseMode

await message.send("<b>Bold</b>", parse_mode=ParseMode.HTML)
await message.send("**Bold**", parse_mode=ParseMode.MARKDOWN)
```

`ParseMode` has two values: `HTML` (`"html"`) and `MARKDOWN` (`"markdown"`). Passing the
string also works:

```python
await message.send("<i>Italic</i>", parse_mode="html")
```

`text_styles` is forwarded to the Zalo API as-is, with no processing:

```python
await message.send("A paragraph", text_styles=[...])
```

The structure of `text_styles` follows the Zalo Bot API docs. zalo.py does not validate or
transform it.

## Photos

```python
await bot.send_photo(
    "chat-id",
    "https://example.com/photo.jpg",
    caption="A sample photo",
)
```

Photos are sent by public URL. Zalo downloads the image, so the URL must be reachable from
the internet.

```python
await message.send_photo("https://example.com/photo.jpg", caption="caption")
```

`caption` is optional.

## Stickers

```python
await bot.send_sticker("chat-id", "0e078a2fb66a5f34067b")
await message.send_sticker("0e078a2fb66a5f34067b")
```

`sticker_id` is Zalo's sticker code. A wrong code raises `ZaloAPIError`.

## Voice

```python
await bot.send_voice("chat-id", "https://example.com/audio.aac")
await message.send_voice("https://example.com/audio.aac")
```

zalo.py only accepts `.aac` files. Other URLs raise `ValueError` before the network call.
The query string is ignored during the check, so `audio.aac?v=2` is valid.

## The "typing" indicator

```python
from zalo_py.enum import ChatAction

await bot.send_action("chat-id", ChatAction.TYPING)
await message.typing()          # shortcut
await chat.typing()             # through a Chat handle
```

The indicator disappears on its own. You don't need to turn it off.

`ChatAction` has two values: `TYPING` (`"typing"`) and `UPLOAD_PHOTO` (`"upload_photo"`).

## Using a `Chat` handle

If you already have a chat id and want shorter calls:

```python
chat = bot.get_chat("chat-id", "PRIVATE")
await chat.send_message("hello")
await chat.send_photo("https://example.com/a.jpg")
await chat.send_sticker("sticker-id")
await chat.send_voice("https://example.com/a.aac")
await chat.typing()
```

`get_chat()` only creates a handle. It does not check that the chat exists.

## Three ways to send: which one?

| Way | What you need | Best when |
| --- | --- | --- |
| `message.send(...)` | Nothing extra | Handling an incoming message |
| `chat.send_message(...)` | `chat_id`, `chat_type` | You already have a chat handle |
| `bot.send_message(...)` | `chat_id` | Sending proactively, outside a handler |

## Summary

- `message.send()` is the shortest path while replying.
- Text is at most 2000 characters and must not be empty.
- Photos and voice are sent by public URL. Voice must be `.aac`.
- `parse_mode` accepts an enum or a string.
- `text_styles` is forwarded to the API unchanged.

Next: [Error handling](errors.md) to deal with failures.
