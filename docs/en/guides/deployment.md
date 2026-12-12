# Deployment

This page is a checklist for running a bot outside your laptop. The library stays the
same; what changes is how you keep secrets, run the process, and watch it.

## Checklist

| Topic | Recommendation |
| --- | --- |
| Secrets | Read the token from the environment, never from source code |
| Process | Run one long-lived process per bot token |
| Sessions | One process, or a shared `session_storage` |
| Delivery | Polling or webhook, never both for the same token |
| Restart | Let the process manager restart on failure |
| Shutdown | Call `bot.stop_polling()` and `await bot.close()` |
| Logs | Keep `[polling] ...` errors and handler tracebacks |

## Keep secrets in the environment

```python
import os

from zalo_py.core import Bot

bot = Bot(os.environ["ZALO_BOT_TOKEN"])
```

Set `ZALO_BOT_TOKEN` in your process manager, container, or hosting platform. Do not
commit `.env` files.

## Run one process (or share sessions)

Sessions live in memory by default. If you start two processes with the same token, each
one keeps a separate copy and users may lose their conversation state when a message lands
on the other process.

Pick one:

- Run a single process.
- Use a shared `session_storage` such as Redis. See
  [Custom storage](sessions.md#custom-storage).

Also avoid running polling and a webhook for the same token at the same time. Zalo
delivers to only one place.

## Example: systemd service

```ini title="/etc/systemd/system/zalo-bot.service"
[Unit]
Description=Zalo bot
After=network-online.target
Wants=network-online.target

[Service]
WorkingDirectory=/opt/zalo-bot
EnvironmentFile=/etc/zalo-bot.env
ExecStart=/opt/zalo-bot/.venv/bin/python bot.py
Restart=always
RestartSec=5
User=zalo

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now zalo-bot
sudo journalctl -u zalo-bot -f
```

## Example: Docker

```dockerfile title="Dockerfile"
FROM python:3.12-slim

WORKDIR /app
RUN pip install --no-cache-dir "zalo-py[webhook]"

COPY bot.py .
CMD ["python", "bot.py"]
```

```bash
docker build -t zalo-bot .
docker run --rm --env-file .env zalo-bot
```

For a webhook, publish the port and put it behind a reverse proxy.

## Webhook behind a reverse proxy

Zalo must reach your server over `https://`. Terminate TLS at the proxy and forward to the
bot:

```nginx title="nginx"
server {
    listen 443 ssl;
    server_name bot.example.com;

    location /webhook {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

Do not strip the `X-Bot-Api-Secret-Token` header. It is how zalo.py verifies every
request.

Then register the public URL:

```python
await bot.set_webhook(
    "https://bot.example.com/webhook",
    "a-secret-token",
)
```

## Health check and logs

A cheap check at startup:

```python
me = await bot.get_me()
print(f"Running: {me.account_name} ({me.id})")
```

If this raises `ZaloAPIError`, the token is usually wrong.

For polling, watch for `[polling] ...` lines. For webhooks, keep the server logs; a
failing handler still returns `200`, so the traceback is the only signal.

## Summary

- Keep the token in the environment.
- Run one process or share sessions.
- Use polling or a webhook, not both.
- Restart on failure and close the bot on shutdown.
- Keep the secret header intact behind a proxy.
- Watch the logs.

Next: [API Reference](../reference/api.md) for every method and model.
