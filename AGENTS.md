# AGENTS.md

Guidance for coding agents working in this repository.

## What this is

`zalo.py` is an async Python wrapper for the Zalo Bot API. The import name is
`zalo_py`. It supports long polling and webhooks, with handlers registered through
decorators.

## Setup

```bash
uv sync                 # installs runtime and dev dependencies
uv sync --extra webhook # adds starlette and uvicorn
```

The minimum supported Python version is 3.11. `.python-version` pins 3.11 so local
runs test the floor.

## Commands

```bash
uv run pytest                  # run tests
uv run pytest tests/test_send.py -q
uv run ruff check .
uv run ruff format .           # optional
uv run python scripts/check_docs_parity.py   # docs must match in vi and en
uv run python local_testing/bot.py
```

## Layout

```
src/zalo_py/core.py        Bot class, polling loop, handler dispatch, webhook handling
src/zalo_py/models.py      dataclasses parsed with from_dict
src/zalo_py/storage.py     SessionStorage protocol and in-memory default
src/zalo_py/http.py        Requester: httpx POST, retries, ZaloAPIError mapping
src/zalo_py/webhook.py     Starlette app factory and uvicorn entry point
src/zalo_py/enum.py        ParseMode, ChatAction, MessageType
src/zalo_py/exceptions.py  ZaloAPIError
tests/                     pytest tests, mostly with a FakeRequester
local_testing/             runnable bots
docs/                      parallel Vietnamese (docs/vi/) and English (docs/en/) docs
mkdocs.yml                 MkDocs Material config and bilingual navigation
scripts/                   repo maintenance scripts
```

## Conventions

- Keep the public API async. Do not add blocking calls to request paths.
- Models are plain dataclasses with a `from_dict` classmethod.
- The API uses `from`, `sticker`, and `url`; models rename them to `sender`,
  `sticker_code`, and `sticker_url`.
- Handler filters are ANDed. The first registered match wins.
- Sessions go through `SessionStorage`. `Bot` saves the session after a matching
  handler finishes, and deletes it when `session.is_expired` is true.
- Tests replace `bot._http` with `FakeRequester` instead of using the network.
- Keep docstrings on public methods. They are the main API documentation.
- Use short, plain English in docs and README.

## Limits and gotchas

- Text is capped at 2000 characters (`MAX_MESSAGE_LENGTH`).
- `send_voice` requires an `.aac` URL.
- Webhook URLs must start with `https://`; secrets are 8 to 256 characters.
- `get_update` returns `None` on API error 408 instead of raising.
- Polling deletes the existing webhook first and ignores 400 and 404 errors.
