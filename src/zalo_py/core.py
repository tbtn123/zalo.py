import asyncio
import hmac
import json
import re
import traceback
from typing import Any, Callable, Mapping, Optional

from zalo_py.enum import ChatAction, ParseMode
from zalo_py.exceptions import ZaloAPIError
from zalo_py.http import Requester
from zalo_py.models import (
    BotInfo,
    Chat,
    Message,
    Session,
    Webhook,
    WebhookInfo,
    WebhookResponse,
    WebhookSetResult,
    WebhookVerification,
)

BASE_URL = "https://bot-api.zaloplatforms.com"


DEFAULT_POLLING_TIMEOUT = 35

WEBHOOK_SECRET_HEADER = "X-Bot-Api-Secret-Token"


def _get_header(headers: Mapping[str, str], name: str) -> Optional[str]:
    for key, value in headers.items():
        if key.lower() == name.lower():
            return value
    return None


class Bot:
    def __init__(self, token: str, webhook_secret: Optional[str] = None):
        self.token = token
        self.info: Optional[BotInfo] = None
        self._http = Requester(token)
        self.is_running = False
        self.handlers: list[dict] = []
        self.sessions: dict[str, Session] = {}
        self.webhook_secret = webhook_secret

    def _upsert_session(self, session_id: str) -> Session:
        self._cleanup_check_session(session_id)

        session = self.sessions.get(session_id)
        if session is None:
            session = self.sessions[session_id] = Session(id=session_id)

        return session

    def _cleanup_check_session(self, session_id: str) -> None:
        session = self.sessions.get(session_id)
        if session is not None and session.is_expired:
            self.sessions.pop(session_id, None)


    def on_message(self, text: str = None, regex: str = None, step: str = None, contains: str = None):
        def decorator(func: Callable):
            self.handlers.append({
                "callback": func,
                "text": text,
                "contains" : contains,
                "regex": regex,
                "step": step,
            })
            return func
        return decorator

    async def handle_update(self, message: Message) -> Any:
        if message.chat is None or message.sender is None:
            return None

        session_id = f"{message.chat.id}:{message.sender.id}"
        session = self._upsert_session(session_id)
        text = message.text or ""

        for handler in self.handlers:
            if handler["text"] and handler["text"] != message.text: continue
            if handler["contains"] and handler["contains"] not in text: continue
            if handler["regex"] and not re.match(handler["regex"], text): continue
            if handler["step"] and handler["step"] != session.step: continue

            return await handler["callback"](message, session)

        return None
            

    def _sent_message(self, data: dict, chat_id: str) -> Message:
        """Build the Message returned by a send call.

        Send responses only carry message_id/date, so attach the chat we sent
        to in order to keep chaining (sent.reply(...), sent.send_sticker(...)).
        """
        message = Message.from_dict(data, bot=self)
        if message.chat is None:
            message.chat = Chat(id=chat_id, chat_type="", _bot=self)
        return message

    async def get_me(self) -> BotInfo:
        data : dict  = await self._http.request("getMe")

        Result = BotInfo.from_dict(data=data)
        self.info = Result
        return Result


    

    def get_chat(self, chat_id:str, type:str) -> Chat:
        Result = Chat(id=chat_id, chat_type=type, _bot=self)
        return Result

    async def send_message(self, chat_id: str, text: str, parse_mode: Optional[ParseMode | str] = None, text_styles: Optional[list] = None) -> Message:
        payload: dict = {}
        payload["chat_id"] = chat_id
        payload["text"] = text

        if parse_mode is not None:
            payload["parse_mode"] = ParseMode(parse_mode).value
        if text_styles is not None:
            payload["text_styles"] = text_styles

        data: dict = await self._http.request("sendMessage", payload=payload)
        return self._sent_message(data, chat_id)


    async def send_photo(self, chat_id: str, photo_url: str, caption: Optional[str] = None) -> Message:
        payload = {}
        payload["chat_id"] = chat_id

        payload["photo"] = photo_url
        if caption is not None: payload["caption"] = caption
        data: dict = await self._http.request("sendPhoto", payload=payload)
        return self._sent_message(data, chat_id)

    async def send_sticker(self, chat_id: str, sticker_id: str) -> Message:
        payload = {"chat_id": chat_id, "sticker": sticker_id}
        data: dict = await self._http.request("sendSticker", payload=payload)
        return self._sent_message(data, chat_id)

    async def send_voice(self, chat_id: str, voice_url: str) -> Message:
        if not voice_url.lower().split("?")[0].endswith(".aac"):
            raise ValueError("voice_url must point to a .aac file")
        payload = {"chat_id": chat_id, "voice_url": voice_url}
        data: dict = await self._http.request("sendVoice", payload=payload)
        return self._sent_message(data, chat_id)

    async def send_action(self, chat_id: str, action: ChatAction | str = ChatAction.TYPING) -> bool:
        """Show a temporary status such as "typing". sendChatAction returns no result."""
        payload = {"chat_id": chat_id, "action": ChatAction(action).value}
        await self._http.request("sendChatAction", payload=payload)
        return True

    async def get_update(self, timeout: Optional[int | str] = None) -> Optional[Message]:
        seconds = DEFAULT_POLLING_TIMEOUT if timeout is None else int(timeout)
        payload = {"timeout": str(seconds)}

        try:
            data: dict = await self._http.request("getUpdates", payload=payload, timeout=seconds + 5)
        except ZaloAPIError as exc:
            if str(exc.error_code) == "408":
                return None
            raise

        raw_message = data.get("message") if data else None
        if raw_message is None:
            return None

        return Message.from_dict(raw_message, bot=self)

    async def start_polling(self, timeout: Optional[str | int] = None, delete_webhook: bool = True) -> None:
        if delete_webhook:
            await self._clear_webhook()

        self.is_running = True
        try:
            while self.is_running:
                try:
                    message = await self.get_update(timeout)
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    print(f"[polling] {e}")
                    await asyncio.sleep(1)
                    continue

                if message is not None:
                    await self.handle_update(message)
        finally:
            self.is_running = False

    def stop_polling(self) -> None:
        self.is_running = False

    async def _clear_webhook(self) -> None:
        """Delete any configured webhook so polling can receive updates.

        getUpdates and webhooks are mutually exclusive, but getWebhookInfo is
        not available on every API version (it returns 404 today), so this
        always attempts the delete and tolerates "nothing configured".
        """
        try:
            await self.delete_webhook()
        except ZaloAPIError as exc:
            if str(exc.error_code) not in {"400", "404"}:
                raise

    async def set_webhook(self, url: str, secret_token: str) -> WebhookSetResult:
        if not url.startswith("https://"):
            raise ValueError("webhook url must be https://")
        if not 8 <= len(secret_token) <= 256:
            raise ValueError("secret_token must be 8-256 characters")

        payload = {"url": url, "secret_token": secret_token}
        data: dict = await self._http.request("setWebhook", payload=payload)
        self.webhook_secret = secret_token
        return WebhookSetResult.from_dict(data)

    async def delete_webhook(self) -> WebhookInfo:
        data: dict = await self._http.request("deleteWebhook")
        return WebhookInfo.from_dict(data)

    async def get_webhook_info(self) -> WebhookInfo:
        data: dict = await self._http.request("getWebhookInfo")
        return WebhookInfo.from_dict(data)

    async def test_webhook(self) -> WebhookVerification:
        data: dict = await self._http.request("testWebhook")
        return WebhookVerification.from_dict(data)

    async def handle_webhook_request(self, headers: Mapping[str, str], body: bytes | str | dict) -> WebhookResponse:
        if self.webhook_secret is not None:
            received = _get_header(headers, WEBHOOK_SECRET_HEADER)
            if received is None or not hmac.compare_digest(received, self.webhook_secret):
                return WebhookResponse(status=403, body={"message": "Unauthorized"})

        if isinstance(body, dict):
            payload = body
        else:
            try:
                payload = json.loads(body)
            except (json.JSONDecodeError, UnicodeDecodeError):
                return WebhookResponse(status=400, body={"message": "Invalid JSON"})

        update = Webhook.from_dict(payload, bot=self)
        if update.message is not None:
            try:
                await self.handle_update(update.message)
            except Exception:
                # Zalo expects 2xx; a failing handler must not trigger a redelivery loop.
                traceback.print_exc()

        return WebhookResponse(status=200, body={"message": "Success"})

    async def run_webhook(self, host: str = "127.0.0.1", port: int = 8080, path: str = "/webhook") -> None:
        from zalo_py.webhook import run_server

        await run_server(self, host=host, port=port, path=path)

    
