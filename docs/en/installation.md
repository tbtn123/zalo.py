# Installation

There are two builds:

- The core build if you only use long polling.
- The webhook build if you want to run a server that receives messages.

## Core build

```bash
pip install zalo-py
```

This pulls in `httpx`. It is enough to call the API, receive messages with polling,
and keep conversation state.

## Webhook build

```bash
pip install "zalo-py[webhook]"
```

This adds `starlette` and `uvicorn`. You need it when you call `run_webhook()`.

!!! tip "Keep the quotes"
    On `zsh`, `[` can be treated as a special character. Wrap the package name in
    quotes to be safe.

## Working in the repository

```bash
uv sync                    # runtime and dev
uv sync --extra webhook    # adds starlette and uvicorn
uv sync --group docs       # adds mkdocs to build the docs
```

## Check the install

```python
import zalo_py

print(zalo_py.__name__)
```

Seeing `zalo_py` means the install worked.

## Requirements

Python 3.11 or newer. The package declares `requires-python = ">=3.11"`, so older
versions may fail during install or with syntax errors.

You also need a bot token from Zalo Bot Platform.

## Next

Continue with [First bot](quickstart.md).
