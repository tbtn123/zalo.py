# Bot đầu tiên

Làm theo đúng thứ tự này là có bot chạy được:

1. Tạo `Bot` với token.
2. Viết hàm xử lý tin nhắn.
3. Trả lời bằng `message.send`.
4. Chạy `start_polling`.

Chưa cần webhook, chưa cần server.

## Chuẩn bị token

Lấy token trên Zalo Bot Platform. Đừng dán thẳng vào code, để trong biến môi trường:

```bash
export ZALO_BOT_TOKEN="your-bot-token"
```

```python
import os

token = os.environ["ZALO_BOT_TOKEN"]
```

Nhớ thêm `.env` vào `.gitignore` nếu bạn dùng file `.env`.

## Bước 1. Tạo bot

```python
from zalo_py.core import Bot

bot = Bot(os.environ["ZALO_BOT_TOKEN"])
```

`Bot(...)` không gọi mạng. Nó chỉ chuẩn bị sẵn để gọi API. Vì vậy bạn có thể tạo bot ở cấp
module mà không sợ chậm hay lỗi mạng lúc import.

## Bước 2. Viết hàm xử lý tin nhắn

```python
@bot.on_message(contains="hello")
async def say_hello(message, session):
    await message.send("hi!")
```

Đọc từng phần:

- `@bot.on_message(contains="hello")` đăng ký hàm này cho tin nhắn có chứa chữ `hello`.
- `async def say_hello(message, session)` là hàm sẽ chạy. Nó nhận hai tham số:
  - `message`: tin nhắn đến, có `text`, `sender`, `chat`.
  - `session`: chỗ nhớ trạng thái của người gửi trong chat này.
- `await message.send("hi!")` trả lời vào đúng chat. Bạn không cần biết chat id.

Khi đang trả lời một tin nhắn, dùng `message.send` cho gọn. Nếu muốn gửi chủ động vào một
chat khác, dùng `bot.send_message(chat_id, text)`.

## Bước 3. Chạy bot

```python
import asyncio

asyncio.run(bot.start_polling())
```

`start_polling()` chạy mãi. Nó làm ba việc:

1. Xóa webhook cũ, vì Zalo chỉ gửi tin đến một nơi.
2. Hỏi Zalo xem có tin mới không.
3. Có tin thì tìm hàm xử lý phù hợp và chạy.

Nếu chưa rõ polling, đọc trang [Long Polling](polling.md) sau. Giờ cứ chạy thử đã.

## Bản đầy đủ

```python title="bot.py"
import asyncio
import os

from zalo_py.core import Bot

bot = Bot(os.environ["ZALO_BOT_TOKEN"])


@bot.on_message(contains="hello")
async def say_hello(message, session):
    await message.send(f"Chào {message.sender.display_name}!")


async def main():
    try:
        me = await bot.get_me()
        print(f"Đang chạy: {me.account_name} ({me.id})")
        await bot.start_polling()
    finally:
        bot.stop_polling()
        await bot.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
```

Chạy:

```bash
python bot.py
```

Rồi nhắn `hello` cho bot trên Zalo.

## Vì sao cần `finally`?

`start_polling()` chạy vô hạn. Khi bạn nhấn `Ctrl+C`, chương trình nhận
`KeyboardInterrupt`. Khối `finally` đảm bảo kết nối HTTP được đóng, kể cả khi thoát giữa
chừng.

Với bot chạy lâu, đây là thói quen nên giữ.

## Hàm đầu tiên khớp sẽ thắng

Giả sử bạn có hai hàm cùng điều kiện:

```python
@bot.on_message(contains="hello")
async def first(message, session):
    ...

@bot.on_message(contains="hello")
async def second(message, session):
    ...
```

Chỉ `first` chạy. zalo.py duyệt theo thứ tự đăng ký và dừng ở hàm đầu tiên khớp.

Vì vậy hàm bắt tất cả, tức `@bot.on_message()` không có điều kiện, phải đăng ký cuối
cùng. Nếu không, nó sẽ nhận hết tin nhắn.

## Nếu bot không trả lời

Kiểm tra nhanh:

- Token đúng chưa? Thử `await bot.get_me()`.
- Tin nhắn có khớp điều kiện không? `contains` phân biệt hoa thường.
- Có hàm bắt tất cả đứng trước không?
- Tin nhắn có `chat` và `sender` không?

## Tóm tắt

- Tạo `Bot(token)` một lần.
- `@bot.on_message(...)` đăng ký hàm xử lý.
- `message.send(...)` trả lời đúng chat.
- `asyncio.run(bot.start_polling())` để chạy.
- Đóng bot trong `finally`.

Tiếp theo: [Khái niệm](concepts.md).
