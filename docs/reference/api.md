# API Reference

Trang này tập hợp các hàm và model để tra cứu nhanh. Mọi hàm public đều là async, trừ khi
ghi chú khác.

## `Bot`

```python
from zalo_py.core import Bot

bot = Bot(
    token,
    webhook_secret=None,
    session_ttl=3600,
    max_retries=3,
    session_storage=None,  # mặc định là MemorySessionStorage
)
```

### Thuộc tính

| Thuộc tính | Kiểu | Ghi chú |
| --- | --- | --- |
| `token` | `str` | Bot token |
| `info` | `BotInfo \| None` | Kết quả của `get_me()` |
| `is_running` | `bool` | `True` khi polling đang chạy |
| `handlers` | `list[dict]` | Hàm xử lý, theo thứ tự đăng ký |
| `sessions` | `dict[str, Session]` | Phiên trong RAM; chỉ có khi dùng storage mặc định |
| `session_storage` | `SessionStorage` | Nơi đọc và ghi phiên |
| `webhook_secret` | `str \| None` | Secret dùng để xác thực webhook |
| `session_ttl` | `int` | Thời gian sống của phiên, tính bằng giây |

### Vòng đời

| Hàm | Mô tả |
| --- | --- |
| `await bot.close()` | Đóng kết nối HTTP. Gọi nhiều lần vẫn an toàn |
| `async with Bot(...) as bot` | Tự đóng khi ra khỏi khối lệnh |

### Đăng ký và gọi hàm xử lý

| Hàm | Mô tả |
| --- | --- |
| `bot.on_message(text=None, regex=None, step=None, contains=None)` | Decorator đăng ký hàm xử lý |
| `await bot.handle_update(message)` | Chạy hàm khớp đầu tiên và trả kết quả |

`on_message` không phải async. Nó trả về một decorator.

### Thông tin bot

| Hàm | Trả về | Ghi chú |
| --- | --- | --- |
| `await bot.get_me()` | `BotInfo` | Đồng thời lưu kết quả vào `bot.info` |
| `bot.get_chat(chat_id, type)` | `Chat` | Không gọi API |

### Gửi tin nhắn

| Hàm | Trả về | Ghi chú |
| --- | --- | --- |
| `await bot.send_message(chat_id, text, parse_mode=None, text_styles=None)` | `Message` | Văn bản 1 đến 2000 ký tự |
| `await bot.send_photo(chat_id, photo_url, caption=None)` | `Message` | Ảnh qua URL công khai |
| `await bot.send_sticker(chat_id, sticker_id)` | `Message` | |
| `await bot.send_voice(chat_id, voice_url)` | `Message` | URL phải kết thúc bằng `.aac` |
| `await bot.send_action(chat_id, action=ChatAction.TYPING)` | `bool` | Trả `True` khi API chấp nhận |

### Nhận tin nhắn

| Hàm | Trả về | Ghi chú |
| --- | --- | --- |
| `await bot.get_update(timeout=None)` | `Update \| None` | `None` khi hết thời gian chờ, mã 408 |
| `await bot.start_polling(timeout=None, delete_webhook=True)` | `None` | Chạy đến khi bị dừng |
| `bot.stop_polling()` | `None` | Dừng mềm, không async |

### Webhook

| Hàm | Trả về | Ghi chú |
| --- | --- | --- |
| `await bot.set_webhook(url, secret_token)` | `WebhookSetResult` | URL phải là `https://`, secret 8 đến 256 ký tự |
| `await bot.delete_webhook()` | `WebhookInfo` | |
| `await bot.get_webhook_info()` | `WebhookInfo` | `url` rỗng nghĩa là chưa đặt webhook |
| `await bot.test_webhook()` | `WebhookVerification` | Gọi webhook một lần |
| `await bot.handle_webhook_request(headers, body)` | `WebhookResponse` | Dùng được với mọi framework |
| `await bot.run_webhook(host="127.0.0.1", port=8080, path="/webhook")` | `None` | Cần extra `webhook` |

## Model

```python
from zalo_py.models import (
    BotInfo, Chat, Message, Session, Update,
    User, WebhookInfo, WebhookResponse,
    WebhookSetResult, WebhookVerification,
)
```

### `Message`

| Trường | Kiểu |
| --- | --- |
| `message_id` | `str` |
| `date` | `int` |
| `message_type` | `str \| None` |
| `sender` | `User \| None` |
| `chat` | `Chat \| None` |
| `text` | `str \| None` |
| `photo_url` | `str \| None` |
| `caption` | `str \| None` |
| `sticker_code` | `str \| None` |
| `sticker_url` | `str \| None` |
| `voice_url` | `str \| None` |

Thuộc tính: `is_text`, `is_photo`, `has_caption`, `is_sticker`, `is_voice`.

Hàm: `send`, `send_photo`, `send_sticker`, `send_voice`, `typing`.

### `Chat`

| Trường | Kiểu |
| --- | --- |
| `id` | `str` |
| `chat_type` | `str` |

Hàm: `send_message`, `send_photo`, `send_sticker`, `send_voice`, `typing`.

### `User`

| Trường | Kiểu |
| --- | --- |
| `id` | `str` |
| `display_name` | `str` |
| `is_bot` | `bool` |

### `Session`

| Trường hoặc hàm | Kiểu | Ghi chú |
| --- | --- | --- |
| `id` | `str` | `"<chat_id>:<sender_id>"` |
| `step` | `str \| None` | Bước hiện tại |
| `data` | `dict \| None` | Có thể là `None` với phiên mới |
| `expires_at` | `int \| None` | Số giây epoch |
| `set_step(step, seconds)` | | Đổi bước và đặt hạn |
| `clear()` | | Đặt lại bước, dữ liệu và hạn |
| `is_expired` | `bool` | Thuộc tính |
| `to_dict()` | `dict` | Cho backend lưu trữ |
| `from_dict(data)` | `Session` | Classmethod, cho backend lưu trữ |

### `Update`

| Trường | Kiểu |
| --- | --- |
| `event_name` | `str` |
| `message` | `Message \| None` |

### `BotInfo`

| Trường | Kiểu |
| --- | --- |
| `id` | `str` |
| `account_name` | `str` |
| `account_type` | `str` |
| `can_join_groups` | `bool` |

### Model webhook

| Model | Trường |
| --- | --- |
| `WebhookInfo` | `url`, `updated_at` |
| `WebhookVerification` | `ok`, `url`, `outcome`, `hint` |
| `WebhookSetResult` | `url`, `updated_at`, `verification` |
| `WebhookResponse` | `status`, `body` |

## Lưu trữ

```python
from zalo_py.storage import MemorySessionStorage, SessionStorage
```

| Hàm | Mô tả |
| --- | --- |
| `await storage.get(session_id)` | Trả `Session`, hoặc `None` khi không có hay đã hết hạn |
| `await storage.save(session)` | Thay phiên theo `session.id` |
| `await storage.delete(session_id)` | Xóa phiên |
| `await storage.close()` | Giải phóng tài nguyên |

`MemorySessionStorage` là mặc định. Viết một lớp theo `SessionStorage` rồi truyền qua
`Bot(session_storage=...)` để dùng Redis hoặc database.

## Enum

```python
from zalo_py.enum import ChatAction, MessageType, ParseMode
```

| Enum | Giá trị |
| --- | --- |
| `ParseMode` | `HTML="html"`, `MARKDOWN="markdown"` |
| `ChatAction` | `TYPING="typing"`, `UPLOAD_PHOTO="upload_photo"` |
| `MessageType` | `TEXT="CHAT_TEXT"`, `PHOTO="CHAT_PHOTO"`, `STICKER="CHAT_STICKER"` |

## Exception

```python
from zalo_py.exceptions import ZaloAPIError
```

| Thuộc tính hoặc hàm | Kiểu |
| --- | --- |
| `error_code` | `int \| str` |
| `description` | `str` |
| `to_dict()` | `dict` |

## Hằng số

```python
from zalo_py.core import (
    DEFAULT_POLLING_TIMEOUT,  # 35
    DEFAULT_SESSION_TTL,      # 3600
    MAX_MESSAGE_LENGTH,       # 2000
    WEBHOOK_SECRET_HEADER,    # "X-Bot-Api-Secret-Token"
)
```
