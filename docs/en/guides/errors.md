# Error handling

You will meet three kinds of errors:

| Kind | When | Catch with |
| --- | --- | --- |
| `ValueError` | Bad input, before any network call | `except ValueError` |
| `ZaloAPIError` | Zalo returns `ok: false` | `except ZaloAPIError` |
| `httpx.TransportError` | Network failure after retries | `except httpx.TransportError` |

## `ValueError`: your input is wrong

zalo.py validates input before sending a request. A bad value is reported immediately and
costs no API call.

Common cases:

| Situation | Message |
| --- | --- |
| Empty or whitespace-only text | `text must not be empty` |
| Text longer than 2000 characters | `text must be at most 2000 characters` |
| Invalid `parse_mode` | `... is not a valid ParseMode` |
| Voice is not `.aac` | `voice_url must point to a .aac file` |
| Webhook URL is not `https://` | `webhook url must be https://` |
| Webhook secret has the wrong length | `secret_token must be 8-256 characters` |

```python
try:
    await bot.send_voice("chat-id", "https://example.com/a.mp3")
except ValueError as exc:
    print(f"Bad input: {exc}")
```

Because this happens before the network call, you can validate at the application layer
and reply to the user right away.

## `ZaloAPIError`: errors from Zalo

When Zalo returns `{"ok": false, ...}`, zalo.py raises `ZaloAPIError` with two attributes:

```python
from zalo_py.exceptions import ZaloAPIError

try:
    await bot.send_message("chat-id", "hi")
except ZaloAPIError as exc:
    print(exc.error_code)    # for example 404
    print(exc.description)   # "Not Found"
    print(exc.to_dict())     # {"error_code": 404, "description": "Not Found"}
```

Common codes:

| Code | Usual meaning |
| --- | --- |
| `400` | Bad request |
| `401` | Wrong token or no permission |
| `403` | Forbidden |
| `404` | Not found |
| `408` | Timeout. Polling treats it as no messages |
| `429` | Quota exceeded |

If `error_code` is a string of digits, zalo.py converts it to `int`. That means you can
compare `exc.error_code == 404` without worrying about types.

## Automatic retries

`Requester` handles two cases:

- `httpx.TransportError`: retry with increasing backoff.
- Quota `429`: retry with increasing backoff.

`max_retries` sets the maximum attempts. The default is 3:

```python
bot = Bot("token", max_retries=5)
```

Backoff is 1 second, 2 seconds, 4 seconds, and so on. If all attempts fail, the last error
is raised.

## Polling does not die on errors

`start_polling()` catches every `Exception` in the loop, prints it, and retries after one
second:

```python
except Exception as e:
    print(f"[polling] {e}")
    await asyncio.sleep(1)
```

A brief network problem does not stop the bot. But the error is still in the log, so watch
for `[polling] ...` lines to see what is going wrong.

## Webhooks and handler errors

In a webhook, if a handler raises, the error and traceback are printed, but the response is
still `200`.

The reason is that an error response would make Zalo resend forever. `200` means
"received"; the error is yours to fix.

## A compact pattern

```python
import httpx

from zalo_py.exceptions import ZaloAPIError


async def safe_send(message, text):
    try:
        await message.send(text)
    except ValueError as exc:
        print(f"Bad input: {exc}")
    except ZaloAPIError as exc:
        print(f"Zalo error {exc.error_code}: {exc.description}")
    except httpx.TransportError as exc:
        print(f"Network error: {exc}")
```

## Summary

- `ValueError`: bad input, raised before the network call.
- `ZaloAPIError`: Zalo returned an error, with `error_code` and `description`.
- `httpx.TransportError`: network failure after retries.
- `max_retries` covers network errors and quota `429`.
- Polling retries automatically. Webhooks always return `200`.

Next: [Deployment](deployment.md) for a production checklist.
