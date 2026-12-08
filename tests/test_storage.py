import asyncio
import time

import pytest

from zalo_py.core import Bot
from zalo_py.models import Message, Session
from zalo_py.storage import MemorySessionStorage


class FakeStorage:
    def __init__(self):
        self.sessions: dict[str, Session] = {}
        self.saved: list[str] = []
        self.deleted: list[str] = []
        self.closed = False

    async def get(self, session_id: str):
        session = self.sessions.get(session_id)
        if session is None or session.is_expired:
            self.sessions.pop(session_id, None)
            return None
        return session

    async def save(self, session: Session):
        self.sessions[session.id] = session
        self.saved.append(session.id)

    async def delete(self, session_id: str):
        self.sessions.pop(session_id, None)
        self.deleted.append(session_id)

    async def close(self):
        self.closed = True


class FakeRequester:
    async def close(self):
        pass


def make_bot(**kwargs) -> Bot:
    bot = Bot("token", **kwargs)
    bot._http = FakeRequester()  # type: ignore[assignment]
    return bot


def _message(text: str = "hi", user_id: str = "u1") -> Message:
    return Message.from_dict(
        {
            "message_id": "in1",
            "date": 1,
            "from": {"id": user_id, "display_name": "Tester"},
            "chat": {"id": "c1", "chat_type": "PRIVATE"},
            "text": text,
        }
    )


def test_session_dict_roundtrip():
    session = Session(id="c1:u1", step="ask", data={"x": 1}, expires_at=123)

    assert Session.from_dict(session.to_dict()) == session


def test_memory_get_returns_none_for_missing():
    store = MemorySessionStorage()

    assert asyncio.run(store.get("missing")) is None


def test_memory_roundtrip_returns_same_object():
    store = MemorySessionStorage()
    session = Session(id="c1:u1", expires_at=int(time.time()) + 60)

    asyncio.run(store.save(session))

    assert asyncio.run(store.get("c1:u1")) is session


def test_memory_get_drops_expired_session():
    store = MemorySessionStorage()
    session = Session(id="c1:u1", expires_at=int(time.time()) - 1)
    store.sessions[session.id] = session

    assert asyncio.run(store.get("c1:u1")) is None
    assert "c1:u1" not in store.sessions


def test_memory_sweep_drops_expired_only_and_is_rate_limited():
    store = MemorySessionStorage()
    stale = Session(id="a", expires_at=int(time.time()) - 1)
    fresh = Session(id="b", expires_at=int(time.time()) + 60)
    store.sessions = {"a": stale, "b": fresh}
    store._last_sweep = 0

    store._sweep()

    assert "a" not in store.sessions
    assert store.sessions["b"] is fresh

    store.sessions["c"] = Session(id="c", expires_at=int(time.time()) - 1)
    store._sweep()

    assert "c" in store.sessions  # within SESSION_SWEEP_INTERVAL of last sweep


def test_bot_saves_session_after_handler():
    store = FakeStorage()
    bot = make_bot(session_storage=store)
    seen: list[str] = []

    @bot.on_message()
    async def handler(message, session):
        seen.append(session.id)
        session.data = {"n": 1}

    asyncio.run(bot.handle_update(_message()))

    assert seen == ["c1:u1"]
    assert store.sessions["c1:u1"].data == {"n": 1}
    assert store.saved == ["c1:u1"]


def test_injected_storage_keeps_state_between_messages():
    store = FakeStorage()
    bot = make_bot(session_storage=store)
    seen: list = []

    @bot.on_message(text="start")
    async def start(message, session):
        session.set_step("ask", seconds=60)

    @bot.on_message(step="ask")
    async def ask(message, session):
        seen.append(session.data)

    asyncio.run(bot.handle_update(_message("start")))
    asyncio.run(bot.handle_update(_message("hello")))

    assert seen == [None]
    assert store.sessions["c1:u1"].step == "ask"


def test_clear_deletes_session_from_injected_storage():
    store = FakeStorage()
    bot = make_bot(session_storage=store)

    @bot.on_message()
    async def handler(message, session):
        session.clear()

    asyncio.run(bot.handle_update(_message()))

    assert store.deleted == ["c1:u1"]
    assert "c1:u1" not in store.sessions


def test_default_memory_storage_is_exposed_as_sessions():
    bot = make_bot()
    store = bot.session_storage

    asyncio.run(store.save(Session(id="c1:u1")))

    assert bot.sessions["c1:u1"].id == "c1:u1"


def test_sessions_property_rejects_custom_storage():
    bot = make_bot(session_storage=FakeStorage())

    with pytest.raises(AttributeError):
        _ = bot.sessions


def test_bot_does_not_close_injected_storage():
    store = FakeStorage()
    bot = make_bot(session_storage=store)

    asyncio.run(bot.close())

    assert store.closed is False


def test_bot_closes_default_storage():
    bot = make_bot()
    asyncio.run(bot.session_storage.save(Session(id="c1:u1")))

    asyncio.run(bot.close())

    assert bot.sessions == {}
