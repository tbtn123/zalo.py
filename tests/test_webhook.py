import asyncio
import json

import pytest

from zalo_py.core import Bot
from zalo_py.exceptions import ZaloAPIError
from zalo_py.models import WebhookInfo, WebhookResponse


def _update_payload(text: str = "hello") -> dict:
    return {
        "event_name": "message.text.received",
        "message": {
            "message_id": "1",
            "date": 0,
            "from": {"id": "u1", "display_name": "Tester", "is_bot": False},
            "chat": {"id": "c1", "chat_type": "PRIVATE"},
            "text": text,
        },
    }


class FakeRequester:
    def __init__(self, responses: dict):
        self.responses = responses
        self.calls: list[tuple[str, dict | None]] = []

    async def request(self, method: str, payload: dict | None = None, timeout: float = 10.0):
        self.calls.append((method, payload))
        response = self.responses[method]
        if isinstance(response, Exception):
            raise response
        return response


def make_bot(responses: dict | None = None, secret: str | None = None) -> Bot:
    bot = Bot("token", webhook_secret=secret)
    bot._http = FakeRequester(responses or {})  # type: ignore[assignment]
    return bot


def test_set_webhook_parses_verification_and_keeps_secret():
    async def run():
        bot = make_bot({"setWebhook": {
            "url": "https://example.com/hook",
            "updated_at": 1749538250568,
            "verification": {"ok": True, "url": "https://example.com/hook", "outcome": "webhook.ok", "hint": "ok"},
        }})
        result = await bot.set_webhook("https://example.com/hook", "my-secret-token")
        return bot, result

    bot, result = asyncio.run(run())
    assert result.url == "https://example.com/hook"
    assert result.updated_at == 1749538250568
    assert result.verification is not None and result.verification.outcome == "webhook.ok"
    assert bot.webhook_secret == "my-secret-token"
    assert bot._http.calls == [("setWebhook", {"url": "https://example.com/hook", "secret_token": "my-secret-token"})]


def test_delete_and_get_webhook_info_parse():
    async def run():
        bot = make_bot({
            "deleteWebhook": {"url": "", "updated_at": 2},
            "getWebhookInfo": {"url": "https://example.com/hook", "updated_at": 1},
        })
        return await bot.delete_webhook(), await bot.get_webhook_info()

    deleted, info = asyncio.run(run())
    assert isinstance(deleted, WebhookInfo) and deleted.url == ""
    assert info.url == "https://example.com/hook" and info.updated_at == 1


def test_webhook_request_rejects_wrong_secret():
    bot = make_bot(secret="right-secret")

    response = asyncio.run(bot.handle_webhook_request({"x-bot-api-secret-token": "wrong"}, b"{}"))

    assert isinstance(response, WebhookResponse)
    assert response.status == 403


def test_webhook_request_rejects_invalid_json():
    bot = make_bot()

    response = asyncio.run(bot.handle_webhook_request({}, b"{not json"))

    assert response.status == 400


def test_webhook_request_dispatches_handler():
    bot = make_bot(secret="right-secret")
    received: list[str] = []

    @bot.on_message()
    async def handler(message, session):
        received.append(message.text)

    headers = {"X-Bot-Api-Secret-Token": "right-secret"}
    response = asyncio.run(bot.handle_webhook_request(headers, json.dumps(_update_payload()).encode()))

    assert response.status == 200 and response.body == {"message": "Success"}
    assert received == ["hello"]


def _run_polling(delete_webhook: bool, delete_response):
    async def run():
        bot = make_bot({"deleteWebhook": delete_response})

        async def stop(*_args):
            raise asyncio.CancelledError

        bot.get_update = stop  # type: ignore[method-assign]
        await bot.start_polling(timeout=1, delete_webhook=delete_webhook)
        return [method for method, _ in bot._http.calls]

    return asyncio.run(run())


def test_webhook_request_acknowledges_failing_handler(capsys):
    bot = make_bot(secret="right-secret")

    @bot.on_message()
    async def broken(message, session):
        raise RuntimeError("handler blew up")

    headers = {"X-Bot-Api-Secret-Token": "right-secret"}
    response = asyncio.run(bot.handle_webhook_request(headers, _update_payload()))

    assert response.status == 200
    assert "handler blew up" in capsys.readouterr().err


def test_start_polling_deletes_stale_webhook():
    assert _run_polling(True, {"url": "", "updated_at": 2}) == ["deleteWebhook"]
    assert _run_polling(False, {"url": "", "updated_at": 2}) == []


def test_start_polling_tolerates_missing_webhook_config():
    assert _run_polling(True, ZaloAPIError(400, "Bad request")) == ["deleteWebhook"]
    assert _run_polling(True, ZaloAPIError(404, "Not Found")) == ["deleteWebhook"]


def test_start_polling_raises_on_real_delete_errors():
    with pytest.raises(ZaloAPIError):
        _run_polling(True, ZaloAPIError(401, "Unauthorized"))


def test_set_webhook_validates_inputs():
    bot = make_bot()

    with pytest.raises(ValueError):
        asyncio.run(bot.set_webhook("http://example.com/hook", "my-secret-token"))

    with pytest.raises(ValueError):
        asyncio.run(bot.set_webhook("https://example.com/hook", "short"))


def test_starlette_app_roundtrip():
    testclient = pytest.importorskip("starlette.testclient")
    from zalo_py.webhook import create_app

    bot = make_bot(secret="right-secret")
    received: list[str] = []

    @bot.on_message()
    async def handler(message, session):
        received.append(message.text)

    client = testclient.TestClient(create_app(bot))

    ok = client.post("/webhook", json=_update_payload(), headers={"X-Bot-Api-Secret-Token": "right-secret"})
    assert ok.status_code == 200 and ok.json() == {"message": "Success"}

    denied = client.post("/webhook", json=_update_payload(), headers={"X-Bot-Api-Secret-Token": "nope"})
    assert denied.status_code == 403

    assert received == ["hello"]
