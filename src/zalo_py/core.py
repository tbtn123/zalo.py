import asyncio
import re
from typing import Any, Callable, Optional

from zalo_py.enum import ParseMode
from zalo_py.exceptions import ZaloAPIError
from zalo_py.http import Requester
from zalo_py.models import *

BASE_URL = "https://bot-api.zaloplatforms.com"


DEFAULT_POLLING_TIMEOUT = 35


class Bot:
    def __init__(self, token: str):
        self.token = token
        self.info: Optional[BotInfo] = None
        self._http = Requester(token)
        self.is_running = False
        self.handlers: list[dict] = []
        self.sessions: dict[str, Session] = {}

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
        Result = Message.from_dict(data)
        return Result


    async def send_photo(self, chat_id: str, photo_url: str, caption: Optional[str] = None) -> Message:
        payload = {}
        payload["chat_id"] = chat_id

        payload["photo"] = photo_url
        if caption is not None: payload["caption"] = caption
        data: dict = await self._http.request("sendPhoto", payload=payload)
        Result = Message.from_dict(data)
        return Result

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

        return Message.from_dict(raw_message)

    async def start_polling(self, timeout: Optional[str | int] = None) -> None:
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
