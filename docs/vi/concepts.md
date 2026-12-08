# Khái niệm

Bạn sẽ gặp năm đối tượng chính:

| Đối tượng | Đại diện cho |
| --- | --- |
| `Bot` | Kết nối tới Zalo API, giữ các hàm xử lý và trạng thái trò chuyện |
| `Message` | Một tin nhắn đến hoặc đã gửi |
| `Chat` | Một cuộc trò chuyện |
| `User` | Người gửi |
| `Session` | Trạng thái trò chuyện của một người trong một chat |

Ngoài ra còn `Update` và vài dataclass cho webhook.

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
await message.send_photo("https://example.com/a.jpg", caption="ảnh")
await message.send_sticker("sticker-id")
await message.send_voice("https://example.com/a.aac")
await message.typing()
```

## `Chat`

`Chat` cũng có hàm gửi, nhưng nhận chat id ngầm định:

```python
chat = bot.get_chat("chat-id", "PRIVATE")
await chat.send_message("hello")
await chat.send_sticker("sticker-id")
await chat.typing()
```

`bot.get_chat(...)` chỉ tạo handle. Nó không kiểm tra chat có thật hay không.

## `User`

```python
message.sender.id
message.sender.display_name
message.sender.is_bot
```

`display_name` lấy từ `display_name` hoặc `name` của API.

## `Session`

Session, hay phiên trò chuyện, nhớ trạng thái giữa các tin nhắn. Khóa của nó:

```
<chat_id>:<sender_id>
```

Cùng một người nhắn ở hai chat khác nhau sẽ có hai phiên khác nhau.

```python
session.step
session.data
session.expires_at
session.set_step("name", seconds=60)
session.clear()
```

Chi tiết ở trang [Session](sessions.md).

## `Update`

`Update` là gói Zalo trả về khi hỏi tin mới:

```python
update.event_name
update.message
```

`start_polling()` tự lấy `update.message` và chuyển cho hàm xử lý. Bạn chỉ chạm tới `Update`
khi gọi `get_update()` thủ công.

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

Các hàm nhận enum hoặc chuỗi tương ứng, nên `parse_mode="html"` cũng hợp lệ.

## Tóm tắt

- `Bot` giữ mọi thứ. Mỗi token một `Bot`.
- `Message` là thứ bạn xử lý nhiều nhất. Nó tự biết trả lời về đâu.
- `Chat` và `User` nằm trong `Message`.
- `Session` nhớ trạng thái trò chuyện theo cặp chat và người gửi.
- `Update` thường không cần chạm tới.
