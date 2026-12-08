# Giới thiệu

zalo.py giúp bạn viết bot Zalo bằng Python mà không phải tự dựng phần gọi API, đọc dữ liệu
trả về và giữ trạng thái trò chuyện.

Bạn chỉ cần viết hàm trả lời tin nhắn. Phần còn lại thư viện lo.

## Làm được gì?

- Nhận tin nhắn bằng long polling hoặc webhook.
- Trả lời văn bản, ảnh, sticker, voice và trạng thái "đang nhập".
- Chọn tin nhắn cần xử lý bằng điều kiện đơn giản: đúng nội dung, chứa từ khóa, hoặc khớp
  biểu thức chính quy.
- Nhớ trạng thái của từng người trong từng cuộc trò chuyện, để làm luồng hỏi đáp nhiều
  bước.
- Tự thử lại khi mạng lỗi hoặc Zalo báo vượt hạn mức.

## Cài đặt

```bash
pip install zalo-py
```

Muốn dùng webhook thì cài thêm:

```bash
pip install "zalo-py[webhook]"
```

## Bot đầu tiên

Tạo file `bot.py`:

```python
import asyncio

from zalo_py.core import Bot

bot = Bot("your-bot-token")


@bot.on_message(contains="hello")
async def hello(message, session):
    await message.send("hi!")


asyncio.run(bot.start_polling())
```

Thay `your-bot-token` bằng token lấy từ Zalo Bot Platform, rồi chạy:

```bash
python bot.py
```

Nhắn `hello` cho bot, bạn sẽ nhận lại `hi!`.

Trong ví dụ này, bạn chỉ cần để ý `message.send`. Tham số `session` dùng cho những cuộc
trò chuyện nhiều bước, sẽ nói ở phần sau.

## Đọc tiếp

- [Cài đặt](installation.md): cài bản core hoặc bản có webhook.
- [Bot đầu tiên](quickstart.md): làm từng bước và giải thích từng dòng.
- [Khái niệm](concepts.md): những đối tượng bạn sẽ gặp khi viết bot.
- [Long Polling](polling.md) và [Webhook](webhook.md): hai cách nhận tin nhắn.
- [Bộ lọc tin nhắn](handlers.md): chọn đúng tin nhắn để xử lý.
- [Hội thoại nhiều bước](sessions.md): nhớ trạng thái giữa các tin nhắn.
- [Gửi tin nhắn](messages.md): văn bản, ảnh, sticker, voice.
- [Xử lý lỗi](errors.md): khi Zalo trả lỗi hoặc mạng có vấn đề.
- [API Reference](api.md): tra cứu hàm và model.
- [FAQ](faq.md): mấy câu hay gặp.

## Ghi chú

zalo.py đang ở bản thử nghiệm, API có thể thay đổi. Cần Python 3.11 trở lên.
