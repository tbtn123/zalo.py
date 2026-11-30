from dataclasses import dataclass, field
import time, gc
from typing import TYPE_CHECKING, Any, Optional

from zalo_py.enum import ParseMode

if TYPE_CHECKING:
    from zalo_py.core import Bot


@dataclass
class BotInfo:
    id: str 
    account_name : str 
    account_type : str 
    can_join_groups: bool 

    @classmethod
    def from_dict(cls, data: dict) -> "BotInfo":
        return cls(
            id=data.get("id"),
            account_name=data.get("account_name"),
            account_type=data.get("account_type"),
            can_join_groups=data.get("can_join_groups", False),
        )


"""
NOTE: these are different from API result

sender = from 
sticker_code = sticker 
sticker_url = url 


"""
@dataclass
class Message:
    message_id: str
    date: int
    message_type: Optional[str] = None
    sender: Optional[User] = None       
    chat: Optional[Chat] = None         
    text: Optional[str] = None
    photo_url: Optional[str] = None
    caption: Optional[str] = None
    sticker_code : Optional[str] = None 
    sticker_url : Optional[str] = None
    voice_url: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Message":
        sender = data.get("from")
        chat = data.get("chat")
        return cls(
            message_id=data.get("message_id"),
            date=data.get("date"),
            message_type=data.get("message_type"),
            sender=User.from_dict(sender) if sender else None,
            chat=Chat.from_dict(chat) if chat else None,
            text=data.get("text"),
            photo_url=data.get("photo_url"),
            caption=data.get("caption"),
            sticker_code=data.get("sticker"),
            sticker_url=data.get("url"),
            voice_url=data.get("voice_url"),
        )

    @property
    def is_text(self) -> bool:
        return self.text is not None

    @property
    def is_photo(self) -> bool:
        return self.photo_url is not None 
    @property
    def is_caption(self) -> bool:
        return self.caption is not None 
    
    @property
    def is_sticker(self) -> bool:
        return self.sticker_code is not None or self.sticker_url is not None

    @property
    def is_voice(self) -> bool:
        return self.voice_url is not None

    

    
@dataclass
class User:
    id: str 
    display_name : str
    is_bot : bool

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        return cls(
            id=data.get("id"),
            display_name=data.get("display_name") or data.get("name"),
            is_bot=data.get("is_bot", False),
        )


@dataclass
class Chat:
    id: str
    chat_type: str
    _bot: Optional[Bot] = None

    def _require_bot(self) -> "Bot":
        if self._bot is None:
            raise RuntimeError("This Chat Object is not attached to Bot yet.")
        return self._bot

    #custom prop
    async def send_message(self, text: str, parse_mode: Optional[ParseMode | str] = None, text_styles: Optional[list] = None):
        return await self._require_bot().send_message(self.id, text, parse_mode, text_styles)

    async def send_photo(self, photo_url: str, caption: Optional[str] = None):
        return await self._require_bot().send_photo(self.id, photo_url=photo_url, caption=caption)

    @classmethod
    def from_dict(cls, data: dict) -> "Chat":
        return cls(
            id=data.get("id"),
            chat_type=data.get("chat_type"),
        )

    


@dataclass
class Update:
    event_name : str
    message : Optional[Message]


@dataclass
class Webhook:
    event_name : str 
    message: Optional[Message]


@dataclass
class Session:
    id: str
    step: Optional[str] = None
    data: Optional[dict | Any] = None
    expires_at: Optional[int] = None

    def set_step(self, step: Optional[str], seconds: Optional[int]):
        if step is not None: self.step = step
        self.expires_at = int(time.time()) + (seconds if seconds is not None else 15)

    def clear(self):
        self.data = {}
        self.expires_at = 0
        self.step = None

    def force_clear(self):
        del self
        gc.collect()

    @property
    def is_expired(self):
        return self.expires_at is not None and int(time.time()) > self.expires_at



    