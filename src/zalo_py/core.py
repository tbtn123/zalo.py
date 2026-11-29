from typing import Optional

from zalo_py.enum import ParseMode
from zalo_py.http import Requester
from zalo_py.models import *

BASE_URL = "https://bot-api.zaloplatforms.com"


DEFAULT_POLLING_TIMEOUT = 35


class Bot:
    def __init__(self,token:str):
        self.token = token
        self.info = BotInfo 
        self._http = Requester(token)
        self.is_running = False
        self.handlers: dict[str, list] = {}

    async def get_me(self) -> BotInfo:
        data : dict  = await self._http.request("getMe")

        Result = BotInfo.from_dict(data=data)
        self.info = Result
        return Result

    def get_chat(self, chat_id:str, type:str) -> Chat:
        Result = Chat(id=chat_id, chat_type=type, _bot=self)
        return Result

    async def send_message(self, chat_id:str, text:str, parse_mode:Optional[ParseMode | str] , text_styles:Optional[list]) -> Message:


        payload : dict = {}
        payload["chat_id"] = chat_id
        payload["text"] = text 

        

        if(parse_mode is not None):
            parse_mode_enum = ParseMode(parse_mode)
            payload["parse_mode"] = parse_mode_enum 
        if(text_styles is not None):
            payload["text_styles"] = text_styles

        data : dict = await self._http.request("sendMessage" , payload=payload)
        Result = Message.from_dict(data)
        return Result


    async def send_photo(self, chat_id:str, photo_url:str, caption:Optional[str]) -> Message:
        payload = {}
        payload["chat_id"] = chat_id

        payload["photo"] = photo_url
        if(caption is not None): payload["caption"] = caption
        data : dict = await self._http.request("sendPhoto", payload=payload)
        Result = Message.from_dict(data)
        return Result

    async def get_update(self, timeout: Optional[int|str]) -> Message:
        payload = {}
        payload["timeout"] = str(DEFAULT_POLLING_TIMEOUT) if (timeout is None) else timeout
        data : dict = self._http.request("getMessage", payload )
        result = Message.from_dict(data)

    async def start_polling(self,timeout:Optional[str|int]):
        self.is_running = True 
        while self.is_running:
            try:
                Msg = self.get_update(timeout)

            except Exception as e:
                print(e)

    