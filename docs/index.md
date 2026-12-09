# zalo.py

Viết bot Zalo bằng Python mà không phải tự dựng phần gọi API, đọc dữ liệu trả về và giữ
trạng thái trò chuyện.

[Đọc hướng dẫn](vi/index.md){ .md-button .md-button--primary }
[English docs](en/index.md){ .md-button }
[GitHub](https://github.com/tbtn123/zalo.py){ .md-button }

## Cài đặt

```bash
pip install zalo-py
```

## Ví dụ

```python
import asyncio

from zalo_py.core import Bot

bot = Bot("your-bot-token")


@bot.on_message(contains="hello")
async def hello(message, session):
    await message.send("hi!")


asyncio.run(bot.start_polling())
```

## Tài liệu

- [Giới thiệu](vi/index.md): zalo.py là gì và nên bắt đầu từ đâu.
- [Cài đặt](vi/installation.md): bản core hoặc bản có webhook.
- [Bot đầu tiên](vi/quickstart.md): làm từng bước.
- [API Reference](vi/api.md): tra cứu hàm và model.
