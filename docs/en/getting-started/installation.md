# Installation

zalo.py has two builds:

- **Core** — everything you need for long polling.
- **Webhook** — adds the server pieces for receiving messages over HTTP.

## Requirements

- Python 3.11 or newer.
- A bot token from Zalo Bot Platform.

The package declares `requires-python = ">=3.11"`, so older versions may fail during
install or hit syntax errors.

## Install

=== "Core"

    ```bash
    pip install zalo-py
    ```

    This pulls in `httpx`. It is enough to call the API, receive messages with polling,
    and keep conversation state.

=== "Webhook"

    ```bash
    pip install "zalo-py[webhook]"
    ```

    This adds `starlette` and `uvicorn`. You need it when you call `run_webhook()`.

!!! tip "Keep the quotes"
    On `zsh`, `[` can be treated as a special character. Wrap the package name in
    quotes to be safe.

## Work inside the repository

```bash
uv sync                    # runtime and dev dependencies
uv sync --extra webhook    # adds starlette and uvicorn
uv sync --group docs       # adds MkDocs to build the docs
```

## Verify the install

```python
import zalo_py

print(zalo_py.__name__)
```

Seeing `zalo_py` means the install worked. If it fails, check that you installed
`zalo-py` and not `zalo.py`.

## Summary

- Install `zalo-py` for polling.
- Install `zalo-py[webhook]` to call `run_webhook()`.
- Python 3.11 or newer and a bot token are required.

Next: [First bot](quickstart.md).
