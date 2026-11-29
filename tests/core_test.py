
import os
from dotenv import load_dotenv
from src.zalo_py.core import Bot
load_dotenv()


async def test_bot_startup():
    token = os.getenv("ZaloBotTest")

    bot =  Bot(token)

    await bot.send_message()

