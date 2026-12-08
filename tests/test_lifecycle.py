import asyncio
import time

import pytest

from zalo_py.core import MAX_MESSAGE_LENGTH, Bot


class FakeRequester:
    def __init__(self, result: dict | None = None):
        self.result = result if result is not None else {"message_id": "m1", "date": 1}
        self.calls: list[tuple[str, dict | None]] = []

    async def request(self, method: str, payload: dict | None = None, timeout: float = 10.0):
        self.calls.append((method, payload))
        return self.result

    async def close(self):
        self.calls.append(("close", None))


def make_bot(result: dict | None = None, **kwargs) -> Bot:
    bot = Bot("token", **kwargs)
    bot._http = FakeRequester(result)  # type: ignore[assignment]
    return bot


def _message(chat_id: str = "c1", text: str = "hi"):
    from zalo_py.models import Message

    return Message.from_dict(
        {
            "message_id": "in1",
            "date": 1,
            "from": {"id": "u1", "display_name": "Tester"},
            "chat": {"id": chat_id, "chat_type": "PRIVATE"},
            "text": text,
        }
    )


def test_send_message_rejects_empty_text():
    bot = make_bot()

    for text in ("", "   ", "\n"):
        with pytest.raises(ValueError, match="must not be empty"):
            asyncio.run(bot.send_message("c1", text))

    assert bot._http.calls == []


def test_send_message_rejects_overlong_text():
    bot = make_bot()

    with pytest.raises(ValueError, match=str(MAX_MESSAGE_LENGTH)):
        asyncio.run(bot.send_message("c1", "x" * (MAX_MESSAGE_LENGTH + 1)))

    asyncio.run(bot.send_message("c1", "x" * MAX_MESSAGE_LENGTH))
    assert len(bot._http.calls) == 1


def test_session_is_saved_after_handler():
    bot = make_bot(session_ttl=10)
    seen: dict = {}

    @bot.on_message()
    async def handler(message, session):
        seen["id"] = session.id
        session.data = {"seen": True}

    asyncio.run(bot.handle_update(_message()))

    assert seen["id"] == "c1:u1"
    stored = bot.sessions["c1:u1"]
    assert stored.data == {"seen": True}
    assert stored.expires_at is not None


def test_expired_session_is_replaced_with_fresh_state():
    bot = make_bot(session_ttl=10)
    data_seen: list = []

    @bot.on_message()
    async def handler(message, session):
        data_seen.append(session.data)

    asyncio.run(bot.handle_update(_message()))
    bot.sessions["c1:u1"].data = {"old": True}
    bot.sessions["c1:u1"].expires_at = int(time.time()) - 1

    asyncio.run(bot.handle_update(_message()))

    assert data_seen == [None, None]
    assert bot.sessions["c1:u1"].data is None


def test_clear_deletes_session():
    bot = make_bot()

    @bot.on_message()
    async def handler(message, session):
        session.data = {"x": 1}
        session.clear()

    asyncio.run(bot.handle_update(_message()))

    assert "c1:u1" not in bot.sessions


def test_catch_all_first_shadows_later_handlers():
    bot = make_bot()
    calls: list[str] = []

    @bot.on_message()
    async def catch_all(message, session):
        calls.append("catch_all")

    @bot.on_message(contains="hi")
    async def specific(message, session):
        calls.append("specific")

    asyncio.run(bot.handle_update(_message()))

    assert calls == ["catch_all"]


def test_catch_all_last_runs_after_specific_handlers():
    bot = make_bot()
    calls: list[str] = []

    @bot.on_message(contains="nomatch")
    async def specific(message, session):
        calls.append("specific")

    @bot.on_message()
    async def catch_all(message, session):
        calls.append("catch_all")

    asyncio.run(bot.handle_update(_message()))

    assert calls == ["catch_all"]


def test_first_match_wins():
    bot = make_bot()
    calls: list[str] = []

    @bot.on_message(contains="hi")
    async def first(message, session):
        calls.append("first")

    @bot.on_message(contains="hi")
    async def second(message, session):
        calls.append("second")

    asyncio.run(bot.handle_update(_message()))

    assert calls == ["first"]


def test_polling_dispatches_update_message_and_stops():
    from zalo_py.models import Update

    bot = make_bot()
    calls: list[str] = []

    @bot.on_message()
    async def handler(message, session):
        calls.append(message.text)

    updates = [
        Update.from_dict(
            {
                "event_name": "message.text.received",
                "message": {
                    "message_id": "1",
                    "date": 0,
                    "from": {"id": "u1", "display_name": "Tester"},
                    "chat": {"id": "c1", "chat_type": "PRIVATE"},
                    "text": "first",
                },
            }
        ),
        None,
    ]

    async def fake_get_update(timeout=None):
        if not updates:
            bot.stop_polling()
            return None
        return updates.pop(0)

    bot.get_update = fake_get_update  # type: ignore[method-assign]

    asyncio.run(asyncio.wait_for(bot.start_polling(), 2))

    assert calls == ["first"]


def test_bot_closes_requester():
    async def run():
        async with make_bot() as bot:
            await bot.get_me()
            return bot

    bot = asyncio.run(run())
    assert ("close", None) in bot._http.calls
