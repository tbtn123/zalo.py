import asyncio

import pytest

from zalo_py.core import Bot
from zalo_py.enum import ChatAction
from zalo_py.exceptions import ZaloAPIError
from zalo_py.http import Requester
from zalo_py.models import Chat, Message


class FakeRequester:
    def __init__(self, result: dict | None = None):
        self.result = result if result is not None else {"message_id": "m1", "date": 1}
        self.calls: list[tuple[str, dict | None]] = []

    async def request(self, method: str, payload: dict | None = None, timeout: float = 10.0):
        self.calls.append((method, payload))
        return self.result


def make_bot(result: dict | None = None) -> Bot:
    bot = Bot("token")
    bot._http = FakeRequester(result)  # type: ignore[assignment]
    return bot


def test_send_sticker_uses_api_field_name():
    bot = make_bot()

    message = asyncio.run(bot.send_sticker("c1", "0e078a2fb66a5f34067b"))

    assert bot._http.calls == [("sendSticker", {"chat_id": "c1", "sticker": "0e078a2fb66a5f34067b"})]
    assert message.message_id == "m1"
    assert message._bot is bot


def test_send_voice_requires_aac():
    bot = make_bot()

    with pytest.raises(ValueError):
        asyncio.run(bot.send_voice("c1", "https://example.com/audio.mp3"))

    asyncio.run(bot.send_voice("c1", "https://example.com/audio.aac?v=2"))
    assert bot._http.calls == [("sendVoice", {"chat_id": "c1", "voice_url": "https://example.com/audio.aac?v=2"})]


def test_send_action_returns_true_without_result():
    bot = make_bot(result=None)

    assert asyncio.run(bot.send_action("c1", ChatAction.TYPING)) is True
    assert bot._http.calls == [("sendChatAction", {"chat_id": "c1", "action": "typing"})]


def test_send_action_accepts_plain_string():
    bot = make_bot(result=None)

    asyncio.run(bot.send_action("c1", "typing"))

    assert bot._http.calls == [("sendChatAction", {"chat_id": "c1", "action": "typing"})]


def test_message_is_bound_and_replies_to_its_chat():
    bot = make_bot()
    raw = {
        "message_id": "in1",
        "date": 1,
        "from": {"id": "u1", "display_name": "Tester"},
        "chat": {"id": "c1", "chat_type": "PRIVATE"},
        "text": "hi",
    }

    incoming = Message.from_dict(raw, bot=bot)
    outgoing = asyncio.run(incoming.send("hello"))

    assert incoming.chat is not None and incoming.chat._bot is bot
    assert bot._http.calls == [("sendMessage", {"chat_id": "c1", "text": "hello"})]
    assert outgoing._bot is bot


def test_message_shortcuts_cover_every_sender():
    bot = make_bot()
    message = Message.from_dict(
        {"message_id": "in1", "date": 1, "chat": {"id": "c1", "chat_type": "PRIVATE"}, "from": {"id": "u1"}},
        bot=bot,
    )

    asyncio.run(message.send_photo("https://example.com/p.jpg", caption="cap"))
    asyncio.run(message.send_sticker("stick"))
    asyncio.run(message.send_voice("https://example.com/a.aac"))
    asyncio.run(message.typing())

    assert [method for method, _ in bot._http.calls] == [
        "sendPhoto", "sendSticker", "sendVoice", "sendChatAction",
    ]
    assert bot._http.calls[0][1] == {"chat_id": "c1", "photo": "https://example.com/p.jpg", "caption": "cap"}


def test_chat_shortcuts_use_chat_id():
    bot = make_bot()
    chat = Chat.from_dict({"id": "c9", "chat_type": "GROUP"}, bot=bot)

    asyncio.run(chat.send_sticker("s1"))
    asyncio.run(chat.typing())

    assert bot._http.calls == [
        ("sendSticker", {"chat_id": "c9", "sticker": "s1"}),
        ("sendChatAction", {"chat_id": "c9", "action": "typing"}),
    ]


def test_returned_message_can_chain_even_without_chat_in_response():
    bot = make_bot()

    sent = asyncio.run(bot.send_message("c1", "first"))
    assert sent.chat is not None and sent.chat.id == "c1"

    asyncio.run(sent.send("second"))
    asyncio.run(sent.typing())

    assert bot._http.calls == [
        ("sendMessage", {"chat_id": "c1", "text": "first"}),
        ("sendMessage", {"chat_id": "c1", "text": "second"}),
        ("sendChatAction", {"chat_id": "c1", "action": "typing"}),
    ]


def test_unbound_message_raises_clear_error():
    message = Message.from_dict({"message_id": "1", "date": 0, "chat": {"id": "c1", "chat_type": "PRIVATE"}})

    with pytest.raises(RuntimeError, match="not attached to Bot"):
        asyncio.run(message.send("hi"))


def test_get_update_returns_update_with_event_name():
    from zalo_py.models import Update

    bot = make_bot({
        "event_name": "message.text.received",
        "message": {
            "message_id": "in1",
            "date": 1,
            "from": {"id": "u1", "display_name": "Tester"},
            "chat": {"id": "c1", "chat_type": "PRIVATE"},
            "text": "hi",
        },
    })

    update = asyncio.run(bot.get_update(timeout=1))

    assert isinstance(update, Update)
    assert update.event_name == "message.text.received"
    assert update.message is not None and update.message.text == "hi"
    assert update.message._bot is bot


def test_requester_raises_zalo_error_for_http_200_ok_false(monkeypatch):
    class FakeResponse:
        status_code = 200
        text = ""

        def json(self):
            return {"ok": False, "error_code": 404, "description": "Not Found"}

        def raise_for_status(self):
            raise AssertionError("HTTP status is not the error signal")

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setattr("zalo_py.http.httpx.AsyncClient", FakeClient)

    with pytest.raises(ZaloAPIError) as exc_info:
        asyncio.run(Requester("token").request("getMe"))

    assert exc_info.value.error_code == 404
    assert exc_info.value.description == "Not Found"


def test_requester_returns_none_when_ok_without_result(monkeypatch):
    class FakeResponse:
        status_code = 200
        text = ""

        def json(self):
            return {"ok": True}

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setattr("zalo_py.http.httpx.AsyncClient", FakeClient)

    assert asyncio.run(Requester("token").request("sendChatAction")) is None
