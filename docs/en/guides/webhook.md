# Webhook

Long polling makes the bot ask Zalo. A webhook does the opposite: Zalo calls your server
whenever a message arrives. This is faster, but it needs a public `https://` URL.

## When to use a webhook

| | Long polling | Webhook |
| --- | --- | --- |
| Who starts | The bot asks Zalo | Zalo calls your server |
| Needs an `https://` domain | No | Yes |
| Runs locally | Works right away | Needs a tunnel |
| Best for | Small bots, learning | Production |

Both paths call the same handlers you wrote. Switching the delivery method does not mean
rewriting your reply logic.

## Install the extra

```bash
pip install "zalo-py[webhook]"
```

`run_webhook()` needs `starlette` and `uvicorn`. Without them you get `ImportError`.

## Step 1. Register the URL

```python
result = await bot.set_webhook(
    "https://example.com/webhook",
    "a-secret-token",
)
print(result.url, result.verification)
```

zalo.py validates before making a network call:

- `url` must start with `https://`.
- `secret_token` must be 8 to 256 characters.

A bad value raises `ValueError` without spending an API call.

On success, the secret is stored on `bot.webhook_secret`, so incoming requests are
verified right away.

## Step 2. Run the server

```python
await bot.run_webhook(host="0.0.0.0", port=8080, path="/webhook")
```

| Parameter | Default | Meaning |
| --- | --- | --- |
| `host` | `127.0.0.1` | Bind address |
| `port` | `8080` | Port |
| `path` | `/webhook` | Path that receives messages; must match the registered URL |

This runs until the server stops. Run it as the main program, or in its own task.

## The secret header

Every request from Zalo includes:

```
X-Bot-Api-Secret-Token: a-secret-token
```

zalo.py compares this header with the secret using `hmac.compare_digest`, which is safer
than a normal string comparison.

| Situation | Status |
| --- | --- |
| Correct secret | `200` |
| Wrong or missing secret | `403` |
| Body is not valid JSON | `400` |
| Handler raises | `200`, error is printed |

Returning `200` when a handler fails is intentional. If you returned an error, Zalo would
resend repeatedly. `200` means "received"; the error is in your logs to fix.

## Running locally

Zalo rejects `localhost` and private IPs. The fastest path is a tunnel:

```bash
cloudflared tunnel --url http://localhost:8080
```

Cloudflared prints a URL like `https://abc.trycloudflare.com`. Register it:

```python
await bot.set_webhook(
    "https://abc.trycloudflare.com/webhook",
    "local-dev-secret",
)
```

Then run the server on port 8080.

If you don't want to register with Zalo yet, you can still test locally. Set the secret by
hand:

```python
bot.webhook_secret = "local-dev-secret"
await bot.run_webhook(host="0.0.0.0", port=8080)
```

Send a test request:

```bash
curl -i -X POST http://localhost:8080/webhook \
  -H 'X-Bot-Api-Secret-Token: local-dev-secret' \
  -H 'Content-Type: application/json' \
  -d '{"event_name":"message.text.received","message":{"message_id":"1","date":0,"from":{"id":"u1","display_name":"Tester","is_bot":false},"chat":{"id":"c1","chat_type":"PRIVATE"},"text":"ping"}}'
```

## Using FastAPI

Many projects already have FastAPI. You don't need zalo.py's built-in server. Just call
`handle_webhook_request()`; it takes headers and a body and returns a `WebhookResponse`
with `status` and `body`.

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from zalo_py.core import Bot

app = FastAPI()
bot = Bot("your-bot-token", webhook_secret="a-secret-token")


@bot.on_message(contains="ping")
async def ping(message, session):
    await message.send("pong")


@app.post("/webhook")
async def webhook(request: Request):
    result = await bot.handle_webhook_request(
        request.headers,
        await request.body(),
    )
    return JSONResponse(result.body, status_code=result.status)
```

FastAPI handles the request. zalo.py verifies it and calls the right handler.

`handle_webhook_request()` does not depend on Starlette. It takes `headers` as any
mapping and `body` as bytes, str, or dict. That means you can plug it into Flask,
Django, Litestar, or any other framework.

## Inspecting and removing the webhook

```python
info = await bot.get_webhook_info()
print(info.url)  # empty means no webhook is set

check = await bot.test_webhook()
print(check.ok, check.outcome, check.hint)
```

`get_webhook_info()` shows where Zalo delivers messages. `test_webhook()` asks Zalo to
call your webhook once. On failure, `hint` usually explains why.

Remove the webhook to go back to polling:

```python
await bot.delete_webhook()
```

## Summary

- A webhook needs a public `https://` URL.
- `set_webhook()` validates the URL and secret before making a network call.
- The secret is checked via the `X-Bot-Api-Secret-Token` header.
- `run_webhook()` is convenient for demos. `handle_webhook_request()` plugs into other
  frameworks.
- A failing handler still returns `200` to stop Zalo from resending forever.

Next: [Deployment](deployment.md) for a production checklist.
