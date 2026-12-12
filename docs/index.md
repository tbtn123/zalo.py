# zalo.py

Viết bot Zalo bằng Python mà không phải tự dựng phần gọi API, đọc dữ liệu trả về và giữ
trạng thái trò chuyện.

[Bot đầu tiên](getting-started/quickstart.md){ .md-button .md-button--primary }
[Cài đặt](getting-started/installation.md){ .md-button }
[GitHub](https://github.com/tbtn123/zalo.py){ .md-button }

Bản tiếng Anh có trong menu ngôn ngữ ở góc trên bên phải.

## Vì sao dùng zalo.py?

<div class="grid cards" markdown>

- :material-rocket-launch-outline: **Chạy trong vài phút**

    ---

    Tạo `Bot`, đăng ký một hàm xử lý, gọi `start_polling()`. Không cần server, không cần
    cấu hình phức tạp.

- :material-filter-variant: **Bộ lọc dễ đọc**

    ---

    Chọn tin nhắn bằng `text`, `contains`, `regex` hoặc `step`. Hàm nào khớp trước thì
    chạy trước, nên luồng xử lý luôn rõ ràng.

- :material-message-processing-outline: **Nhớ ngữ cảnh**

    ---

    Mỗi người trong mỗi cuộc trò chuyện có một `Session` riêng. Làm luồng hỏi đáp nhiều
    bước mà không phải tự quản lý biến toàn cục.

- :material-swap-horizontal: **Polling hay webhook đều được**

    ---

    Đổi cách nhận tin nhắn mà không phải viết lại hàm xử lý. Cả hai đường đều gọi chung
    `handle_update()`.

</div>

## Cài đặt

```bash
pip install zalo-py
```

Cần thêm webhook:

```bash
pip install "zalo-py[webhook]"
```

Xem [Cài đặt](getting-started/installation.md) để biết yêu cầu và cách làm việc trong
repo.

## Ví dụ

```python title="bot.py"
import asyncio

from zalo_py.core import Bot

bot = Bot("your-bot-token")


@bot.on_message(contains="hello")
async def hello(message, session):
    await message.send("hi!")


asyncio.run(bot.start_polling())
```

Thay `your-bot-token` bằng token từ Zalo Bot Platform, chạy `python bot.py`, rồi nhắn
`hello` cho bot.

## Bắt đầu từ đâu?

<div class="grid cards" markdown>

- :material-book-open-variant: **[Bot đầu tiên](getting-started/quickstart.md)**

    Làm từng bước, giải thích từng dòng và có bản đầy đủ để chạy ngay.

- :material-shape-outline: **[Khái niệm](getting-started/concepts.md)**

    `Bot`, `Message`, `Chat`, `User`, `Session` và cách chúng liên kết với nhau.

- :material-send-outline: **[Gửi tin nhắn](guides/messages.md)**

    Văn bản, ảnh, sticker, voice và trạng thái "đang nhập".

- :material-code-json: **[API Reference](reference/api.md)**

    Tra cứu nhanh hàm, thuộc tính và model.

</div>

## Ghi chú

zalo.py đang ở bản thử nghiệm, API có thể thay đổi. Cần Python 3.11 trở lên.
