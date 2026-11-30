
import os
from dotenv import load_dotenv
from src.zalo_py.core import Bot
from zalo_py.models import Message, Session
load_dotenv()


async def test_bot_startup():
    token = os.getenv("ZaloBotTest")

    bot =  Bot(token)

    @bot.on_message(contains="hello")
    async def say_hello(message:Message, session:Session):
        print(message.chat.id)
        await bot.send_message(message.chat.id, "hello")


