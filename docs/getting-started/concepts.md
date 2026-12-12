# Khái niệm

zalo.py có năm đối tượng bạn sẽ dùng hằng ngày, cộng thêm vài lớp phụ cho webhook.

## Các đối tượng liên kết thế nào?

| Đối tượng | Đại diện cho |
| --- | --- |
| `Bot` | Kết nối tới Zalo API, giữ các hàm xử lý và trạng thái trò chuyện |
| `Message` | Một tin nhắn đến hoặc đã gửi |
| `Chat` | Một cuộc trò chuyện |
| `User` | Người gửi |
| `Session` | Trạng thái trò chuyện của một người trong một chat |

Một `Bot` sở hữu các hàm xử lý và các phiên. Một `Message` đến kèm `Chat` và `User`, và
đưa cho bạn một `Session` trong lúc hàm xử lý chạy.

## `Bot`

Một token thì một `Bot`.

```python
from zalo_py.core import Bot

bot = Bot(
    "token",
    session_ttl=3600,   # session sống bao lâu, tính bằng giây
    max_retries=3,      # số lần thử lại mỗi lần gọi API
    # session_storage=...  # tùy chọn: Redis, database, ...
)
```

Mấy thuộc tính hay dùng:

| Thuộc tính | Ý nghĩa |
| --- | --- |
| `info` | Kết quả `get_me()`, hoặc `None` nếu chưa gọi |
| `is_running` | `True` khi polling đang chạy |
| `handlers` | Danh sách hàm xử lý, theo thứ tự đăng ký |
| `sessions` | Phiên trong RAM, chỉ có khi dùng storage mặc định |
| `session_storage` | Nơi đọc và ghi phiên |

`Bot` dùng được như context manager:

```python
async with Bot("token") as bot:
    await bot.start_polling()
```

Ra khỏi khối lệnh thì kết nối HTTP tự đóng.

## `Message`

Đây là thứ bạn xử lý nhiều nhất. Các trường hay dùng:

| Trường | Kiểu | Ghi chú |
| --- | --- | --- |
| `message_id` | `str` | Id tin nhắn |
| `date` | `int` | Thời điểm theo Zalo |
| `message_type` | `str \| None` | Loại tin |
| `sender` | `User \| None` | Người gửi |
| `chat` | `Chat \| None` | Cuộc trò chuyện |
| `text` | `str \| None` | Nội dung văn bản |
| `photo_url` | `str \| None` | URL ảnh |
| `caption` | `str \| None` | Chú thích ảnh |
| `sticker_code` | `str \| None` | Mã sticker |
| `sticker_url` | `str \| None` | URL sticker |
| `voice_url` | `str \| None` | URL voice |

Zalo API dùng `from`, `sticker`, `url`. zalo.py đổi thành `sender`, `sticker_code`,
`sticker_url` cho dễ đọc. Bạn không phải nhớ tên gốc.

Có vài thuộc tính kiểm tra nhanh:

```python
message.is_text
message.is_photo
message.is_sticker
message.is_voice
message.has_caption
```

Và mấy hàm trả lời:

```python
await message.send("text")
await message.send_photo("https://example.com/a.jpg", caption="a photo")
await message.send_sticker("sticker-id")
await message.send_voice("https://example.com/a.aac")
await message.typing()
```

## `Chat`

`Chat` cũng có hàm gửi, nhưng chat id đã ngầm hiểu:

```python
chat = bot.get_chat("chat-id", "PRIVATE")
await chat.send_message("hello")
await chat.send_sticker("sticker-id")
await chat.typing()
```

`bot.get_chat(...)` chỉ tạo handle. Nó không kiểm tra chat có tồn tại hay không.

## `User`

```python
message.sender.id
message.sender.display_name
message.sender.is_bot
```

`display_name` lấy từ `display_name` hoặc `name` của API.

## `Session`

Phiên nhớ trạng thái giữa các tin nhắn. Khóa của nó:

```
<chat_id>:<sender_id>
```

Cùng một người ở hai chat khác nhau có hai phiên khác nhau.

```python
session.step
session.data
session.expires_at
session.set_step("name", seconds=60)
session.clear()
```

Chi tiết ở [Hội thoại nhiều bước](../guides/sessions.md).

## `Update`

`Update` là lớp bọc Zalo trả về khi bạn hỏi tin mới:

```python
update.event_name
update.message
```

`start_polling()` lấy `update.message` rồi chuyển cho hàm xử lý phù hợp. Bạn chỉ chạm
vào `Update` khi tự gọi `get_update()`.

## Enum

```python
from zalo_py.enum import ChatAction, MessageType, ParseMode

ParseMode.HTML
ParseMode.MARKDOWN

ChatAction.TYPING
ChatAction.UPLOAD_PHOTO

MessageType.TEXT
MessageType.PHOTO
MessageType.STICKER
```

Các hàm nhận cả enum lẫn chuỗi, nên `parse_mode="html"` cũng chạy.

## Tóm tắt

- `Bot` giữ mọi thứ. Một token thì một `Bot`.
- `Message` là thứ bạn xử lý nhiều nhất. Nó biết trả lời vào đâu.
- `Chat` và `User` nằm trong `Message`.
- `Session` nhớ trạng thái theo từng chat và từng người gửi.
- Bạn hiếm khi phải chạm vào `Update`.

Tiếp theo: [Long polling](../guides/polling.md) hoặc [Webhook](../guides/webhook.md).
