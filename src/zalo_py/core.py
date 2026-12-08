import asyncio
import hmac
import json
import re
import time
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
    Update,
    WebhookInfo,
    WebhookResponse,
    WebhookSetResult,
    WebhookVerification,
)
from zalo_py.storage import MemorySessionStorage, SessionStorage

BASE_URL = "https://bot-api.zaloplatforms.com"


DEFAULT_POLLING_TIMEOUT = 35
DEFAULT_SESSION_TTL = 3600
MAX_MESSAGE_LENGTH = 2000

WEBHOOK_SECRET_HEADER = "X-Bot-Api-Secret-Token"


def _get_header(headers: Mapping[str, str], name: str) -> Optional[str]:
    """Returns the value of a header, matching its name case-insensitively.

    Args:
        headers: Request headers.
        name: Header name, in any casing.

    Returns:
        Optional[str]: Header value, or None when the header is absent.
    """
    for key, value in headers.items():
        if key.lower() == name.lower():
            return value
    return None


class Bot:
    """Client for the Zalo Bot API.

    Create one instance per token, register handlers with `on_message`, then run
    `start_polling` or `run_webhook`.

    Args:
        token: Zalo bot token.
        webhook_secret: Secret used to verify webhook calls, only needed with
            `run_webhook`.
        session_ttl: Session lifetime in seconds.
        max_retries: Attempts per request or listener call before giving up.
        session_storage: Custom session storage. Defaults to in-memory storage.

    Attributes:
        token: Zalo bot token.
        info: Bot info from `get_me`, or None until it is called.
        is_running: True while `start_polling` is alive.
        handlers: Registered handlers, in registration order.
        sessions: In-memory sessions, only when the default storage is used.
        session_storage: Store used to load and save sessions.
        webhook_secret: Secret used to verify webhook calls.
        session_ttl: Session lifetime in seconds.

    Example:
        >>> bot = Bot("token")
        >>> @bot.on_message(contains="hi")
        ... async def hi(message, session):
        ...     await message.send("hello")
        >>> asyncio.run(bot.start_polling())
    """

    def __init__(
        self,
        token: str,
        webhook_secret: Optional[str] = None,
        session_ttl: int = DEFAULT_SESSION_TTL,
        max_retries: int = 3,
        session_storage: SessionStorage | None = None,
    ):
        """Sets up the bot.

        Args:
            token: Zalo bot token.
            webhook_secret: Secret used to verify webhook calls.
            session_ttl: Session lifetime in seconds.
            max_retries: Attempts per request before giving up.
            session_storage: Custom session storage. Defaults to in-memory storage.
        """
        self.token = token
        self.info: Optional[BotInfo] = None
        self._http = Requester(token, max_retries=max_retries)
        self.is_running = False
        self.handlers: list[dict] = []
        self._owns_storage = session_storage is None
        self.session_storage: SessionStorage = (
            MemorySessionStorage() if session_storage is None else session_storage
        )
        self.webhook_secret = webhook_secret
        self.session_ttl = session_ttl

    @property
    def sessions(self) -> dict[str, Session]:
        """In-memory sessions keyed by `"<chat_id>:<sender_id>"`.

        Only available with the default `MemorySessionStorage`. Custom storage
        backends own their data, so this raises `AttributeError` for them.

        Raises:
            AttributeError: If `session_storage` is a custom backend.
        """
        if isinstance(self.session_storage, MemorySessionStorage):
            return self.session_storage.sessions
        raise AttributeError("bot.sessions requires MemorySessionStorage")

    async def close(self) -> None:
        """Closes the HTTP client and the default session storage.

        Safe to call more than once. A custom storage passed to `__init__` is left
        open, so the caller keeps control of its lifecycle.
        """
        await self._http.close()
        if self._owns_storage:
            await self.session_storage.close()

    async def __aenter__(self) -> "Bot":
        """Returns this instance, making `async with Bot(...) as bot` work.

        Returns:
            Bot: This same instance.
        """
        return self

    async def __aexit__(self, *exc_info) -> None:
        """Closes the bot when the `async with` block ends.

        Args:
            *exc_info: Exception info from the block. Exceptions are not suppressed.
        """
        await self.close()

    async def _upsert_session(self, session_id: str) -> Session:
        """Returns the session for a chat/sender pair, creating it when needed.

        Expired sessions are replaced, so their `step` and `data` are lost. A new
        session is not saved until a handler matches and finishes.

        Args:
            session_id: Session key, usually `"<chat_id>:<sender_id>"`.

        Returns:
            Session: Live session from `session_storage`, or a new unsaved one.
        """
        session = await self.session_storage.get(session_id)
        if session is not None:
            return session

        return Session(id=session_id, expires_at=int(time.time()) + self.session_ttl)

    async def _persist_session(self, session: Session) -> None:
        """Saves a session after a handler runs, or deletes it once cleared.

        Args:
            session: Session handed to the handler.
        """
        if session.is_expired:
            await self.session_storage.delete(session.id)
        else:
            await self.session_storage.save(session)


    def on_message(self, text: str = None, regex: str = None, step: str = None, contains: str = None):
        """Registers a handler for incoming messages.

        Filters are ANDed, and the first registered handler that matches wins.

        Args:
            text: Match only this exact text.
            regex: Match when `re.match` succeeds on the message text.
            step: Match only while the sender's session is on this step.
            contains: Match when the message text contains this substring.

        Returns:
            Callable: Decorator that registers the function and returns it unchanged.
        """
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

    @staticmethod
    def _matches(handler: dict, message: Message, session: Session) -> bool:
        """Returns True when every filter set on the handler passes.

        Args:
            handler: Handler dict built by `on_message`.
            message: Incoming message.
            session: Session of the sender in this chat.

        Returns:
            bool: True when all filters pass.
        """
        text = message.text or ""
        if handler["text"] and handler["text"] != message.text: return False
        if handler["contains"] and handler["contains"] not in text: return False
        if handler["regex"] and not re.match(handler["regex"], text): return False
        if handler["step"] and handler["step"] != session.step: return False
        return True

    async def handle_update(self, message: Message) -> Any:
        """Runs the first handler that matches the message and returns its result.

        Polling and the webhook path already call this.

        Args:
            message: Message to dispatch.

        Returns:
            Any: Value returned by the handler, or None when nothing matched or the
                message has no chat or sender.
        """
        if message.chat is None or message.sender is None:
            return None

        session_id = f"{message.chat.id}:{message.sender.id}"
        session = await self._upsert_session(session_id)

        for handler in self.handlers:
            if not self._matches(handler, message, session):
                continue

            try:
                return await handler["callback"](message, session)
            finally:
                await self._persist_session(session)

        return None
            

    def _sent_message(self, data: dict, chat_id: str) -> Message:
        """Builds a Message from a send response, filling in the chat if missing.

        Args:
            data: Parsed API result.
            chat_id: Chat the message was sent to.

        Returns:
            Message: Bound to this bot, with `chat` always set. The fallback chat has
                an empty `chat_type`.
        """
        message = Message.from_dict(data, bot=self)
        if message.chat is None:
            message.chat = Chat(id=chat_id, chat_type="", _bot=self)
        return message

    async def get_me(self) -> BotInfo:
        """Returns the bot's own account info and caches it on `self.info`.

        Returns:
            BotInfo: Id, name, type and group support.

        Raises:
            ZaloAPIError: If the API rejects the call, e.g. an invalid token.
            httpx.TransportError: If the network keeps failing after the retries.
        """
        data : dict  = await self._http.request("getMe")

        Result = BotInfo.from_dict(data=data)
        self.info = Result
        return Result


    

    def get_chat(self, chat_id:str, type:str) -> Chat:
        """Returns a Chat handle for an id, without an API call.

        Args:
            chat_id: Id of the chat.
            type: Chat type expected by the API, e.g. `PRIVATE` or `GROUP`.

        Returns:
            Chat: Handle bound to this bot.
        """
        Result = Chat(id=chat_id, chat_type=type, _bot=self)
        return Result

    async def send_message(self, chat_id: str, text: str, parse_mode: Optional[ParseMode | str] = None, text_styles: Optional[list] = None) -> Message:
        """Sends a text message.

        Args:
            chat_id: Id of the target chat.
            text: Message text, up to `MAX_MESSAGE_LENGTH` characters.
            parse_mode: `ParseMode` or its string value.
            text_styles: Text style ranges, forwarded to the API as-is.

        Returns:
            Message: The sent message.

        Raises:
            ValueError: If `text` is empty, only whitespace, or longer than
                `MAX_MESSAGE_LENGTH`, or if `parse_mode` is not a valid `ParseMode`.
            ZaloAPIError: If the API rejects the call.
        """
        if not text or not text.strip():
            raise ValueError("text must not be empty")
        if len(text) > MAX_MESSAGE_LENGTH:
            raise ValueError(f"text must be at most {MAX_MESSAGE_LENGTH} characters")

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
        """Sends a photo from a public URL.

        Args:
            chat_id: Id of the target chat.
            photo_url: Public URL of the photo, fetched by Zalo.
            caption: Optional caption.

        Returns:
            Message: The sent message.

        Raises:
            ZaloAPIError: If the API rejects the call, e.g. an unreachable URL.
        """
        payload = {}
        payload["chat_id"] = chat_id

        payload["photo"] = photo_url
        if caption is not None: payload["caption"] = caption
        data: dict = await self._http.request("sendPhoto", payload=payload)
        return self._sent_message(data, chat_id)

    async def send_sticker(self, chat_id: str, sticker_id: str) -> Message:
        """Sends a sticker.

        Args:
            chat_id: Id of the target chat.
            sticker_id: Id of the sticker.

        Returns:
            Message: The sent message.

        Raises:
            ZaloAPIError: If the API rejects the call, e.g. an unknown sticker id.
        """
        payload = {"chat_id": chat_id, "sticker": sticker_id}
        data: dict = await self._http.request("sendSticker", payload=payload)
        return self._sent_message(data, chat_id)

    async def send_voice(self, chat_id: str, voice_url: str) -> Message:
        """Sends a voice clip from a public URL.

        Args:
            chat_id: Id of the target chat.
            voice_url: Public URL of an `.aac` file. A query string is ignored when
                checking.

        Returns:
            Message: The sent message.

        Raises:
            ValueError: If `voice_url` does not point to an `.aac` file.
            ZaloAPIError: If the API rejects the call.
        """
        if not voice_url.lower().split("?")[0].endswith(".aac"):
            raise ValueError("voice_url must point to a .aac file")
        payload = {"chat_id": chat_id, "voice_url": voice_url}
        data: dict = await self._http.request("sendVoice", payload=payload)
        return self._sent_message(data, chat_id)

    async def send_action(self, chat_id: str, action: ChatAction | str = ChatAction.TYPING) -> bool:
        """Shows a chat action, such as a typing indicator, which clears on its own.

        Args:
            chat_id: Id of the target chat.
            action: `ChatAction` or its string value.

        Returns:
            bool: True once the API accepts the call.

        Raises:
            ValueError: If `action` is not a valid `ChatAction`.
            ZaloAPIError: If the API rejects the call.
        """
        payload = {"chat_id": chat_id, "action": ChatAction(action).value}
        await self._http.request("sendChatAction", payload=payload)
        return True

    async def get_update(self, timeout: Optional[int | str] = None) -> Optional[Update]:
        """Waits up to `timeout` seconds for one update.

        `start_polling` already loops over this.

        Args:
            timeout: Seconds to wait for an update. None uses `DEFAULT_POLLING_TIMEOUT`.

        Returns:
            Optional[Update]: The update, or None when nothing arrived in time.

        Raises:
            ValueError: If `timeout` cannot be converted to an int.
            ZaloAPIError: On an API error other than 408.
            httpx.TransportError: If the request times out or the network keeps failing.
        """
        seconds = DEFAULT_POLLING_TIMEOUT if timeout is None else int(timeout)
        payload = {"timeout": str(seconds)}

        try:
            data: dict = await self._http.request("getUpdates", payload=payload, timeout=seconds + 5)
        except ZaloAPIError as exc:
            if str(exc.error_code) == "408":
                return None
            raise

        if not data:
            return None

        return Update.from_dict(data, bot=self)

    async def start_polling(self, timeout: Optional[str | int] = None, delete_webhook: bool = True) -> None:
        """Pulls updates and dispatches them to the registered handlers.

        Blocks until stopped. Loop errors are printed and retried after one second.

        Args:
            timeout: Seconds each poll waits for an update. None uses the default.
            delete_webhook: Deletes the webhook first, since Zalo delivers updates to
                one place only. Errors 400 and 404 are ignored.

        Raises:
            ZaloAPIError: If deleting the webhook fails with an error other than 400 or
                404.
        """
        if delete_webhook:
            await self._clear_webhook()

        self.is_running = True
        try:
            while self.is_running:
                try:
                    update = await self.get_update(timeout)
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    print(f"[polling] {e}")
                    await asyncio.sleep(1)
                    continue

                if update is not None and update.message is not None:
                    await self.handle_update(update.message)
        finally:
            self.is_running = False

    def stop_polling(self) -> None:
        """Asks `start_polling` to stop after the current poll finishes.

        Only flips `is_running`; cancel the polling task to stop immediately.
        """
        self.is_running = False

    async def _clear_webhook(self) -> None:
        """Deletes the webhook, ignoring errors that mean no webhook is set.

        Raises:
            ZaloAPIError: If the API fails with an error other than 400 or 404.
        """
        try:
            await self.delete_webhook()
        except ZaloAPIError as exc:
            if str(exc.error_code) not in {"400", "404"}:
                raise

    async def set_webhook(self, url: str, secret_token: str) -> WebhookSetResult:
        """Points Zalo at your webhook URL so updates are pushed instead of polled.

        The token is also kept on `self.webhook_secret`, so incoming calls are verified
        right away.

        Args:
            url: Public webhook URL, must start with `https://`.
            secret_token: Secret echoed back in the `X-Bot-Api-Secret-Token` header, 8
                to 256 characters.

        Returns:
            WebhookSetResult: Stored webhook and its verification details.

        Raises:
            ValueError: If `url` is not https or `secret_token` is not 8 to 256
                characters.
            ZaloAPIError: If the API rejects the call.
        """
        if not url.startswith("https://"):
            raise ValueError("webhook url must be https://")
        if not 8 <= len(secret_token) <= 256:
            raise ValueError("secret_token must be 8-256 characters")

        payload = {"url": url, "secret_token": secret_token}
        data: dict = await self._http.request("setWebhook", payload=payload)
        self.webhook_secret = secret_token
        return WebhookSetResult.from_dict(data)

    async def delete_webhook(self) -> WebhookInfo:
        """Removes the webhook, so you can go back to `start_polling`.

        Returns:
            WebhookInfo: The removed webhook.

        Raises:
            ZaloAPIError: If the API rejects the call.
        """
        data: dict = await self._http.request("deleteWebhook")
        return WebhookInfo.from_dict(data)

    async def get_webhook_info(self) -> WebhookInfo:
        """Returns where updates are currently being delivered.

        An empty `url` means no webhook is set.

        Returns:
            WebhookInfo: Current URL and last update time.

        Raises:
            ZaloAPIError: If the API rejects the call.
        """
        data: dict = await self._http.request("getWebhookInfo")
        return WebhookInfo.from_dict(data)

    async def test_webhook(self) -> WebhookVerification:
        """Asks Zalo to call your webhook once, to check it is reachable.

        Returns:
            WebhookVerification: Outcome, with a hint when the call failed.

        Raises:
            ZaloAPIError: If the API rejects the call.
        """
        data: dict = await self._http.request("testWebhook")
        return WebhookVerification.from_dict(data)

    async def handle_webhook_request(self, headers: Mapping[str, str], body: bytes | str | dict) -> WebhookResponse:
        """Handles one webhook call and returns the response to send back to Zalo.

        Verifies the secret, parses the body and runs the matching handler. Handler
        exceptions are printed and still answered with 200.

        Args:
            headers: Request headers, matched case-insensitively.
            body: Raw JSON body as bytes or str, or an already parsed dict.

        Returns:
            WebhookResponse: 403 on a bad or missing secret, 400 on invalid JSON, 200
                otherwise.
        """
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

        update = Update.from_dict(payload, bot=self)
        if update.message is not None:
            try:
                await self.handle_update(update.message)
            except Exception:
                traceback.print_exc()

        return WebhookResponse(status=200, body={"message": "Success"})

    async def run_webhook(self, host: str = "127.0.0.1", port: int = 8080, path: str = "/webhook") -> None:
        """Serves the built-in webhook server. Blocks while it runs.

        Run it as a task or through `asyncio.run`, and point Zalo at the public URL with
        `set_webhook`.

        Args:
            host: Address to bind.
            port: Port to bind.
            path: Path that receives updates. Must match the URL registered with Zalo.

        Raises:
            ImportError: If `uvicorn` is not installed.
            OSError: If the address cannot be bound, e.g. the port is taken.
        """
        from zalo_py.webhook import run_server

        await run_server(self, host=host, port=port, path=path)

    
