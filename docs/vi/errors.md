# Xử lý lỗi

Có ba loại lỗi bạn sẽ gặp:

| Loại | Khi nào | Bắt bằng |
| --- | --- | --- |
| `ValueError` | Dữ liệu đầu vào sai, chưa gọi mạng | `except ValueError` |
| `ZaloAPIError` | Zalo trả `ok: false` | `except ZaloAPIError` |
| `httpx.TransportError` | Mạng lỗi sau khi đã thử lại | `except httpx.TransportError` |

## `ValueError`: lỗi phía bạn

zalo.py kiểm tra dữ liệu trước khi gửi yêu cầu. Gặp lỗi thì báo ngay, không tốn lượt gọi
API.

Mấy trường hợp hay gặp:

| Tình huống | Thông báo |
| --- | --- |
| Text rỗng hoặc toàn khoảng trắng | `text must not be empty` |
| Text dài quá 2000 ký tự | `text must be at most 2000 characters` |
| `parse_mode` không hợp lệ | `... is not a valid ParseMode` |
| Voice không phải `.aac` | `voice_url must point to a .aac file` |
| Webhook URL không phải `https://` | `webhook url must be https://` |
| Secret webhook sai độ dài | `secret_token must be 8-256 characters` |

```python
try:
    await bot.send_voice("chat-id", "https://example.com/a.mp3")
except ValueError as exc:
    print(f"Dữ liệu sai: {exc}")
```

Vì lỗi này xảy ra trước khi gọi mạng, bạn có thể kiểm tra đầu vào ở tầng ứng dụng và phản
hồi người dùng ngay.

## `ZaloAPIError`: lỗi từ Zalo

Khi Zalo trả `{"ok": false, ...}`, zalo.py báo lỗi `ZaloAPIError` với hai thuộc tính:

```python
from zalo_py.exceptions import ZaloAPIError

try:
    await bot.send_message("chat-id", "hi")
except ZaloAPIError as exc:
    print(exc.error_code)    # ví dụ 404
    print(exc.description)   # "Not Found"
    print(exc.to_dict())     # {"error_code": 404, "description": "Not Found"}
```

Mấy mã hay gặp:

| Mã | Nghĩa thường gặp |
| --- | --- |
| `400` | Yêu cầu sai |
| `401` | Token sai hoặc không có quyền |
| `403` | Bị từ chối |
| `404` | Không tìm thấy |
| `408` | Hết thời gian chờ. Polling coi là không có tin |
| `429` | Vượt hạn mức |

Nếu `error_code` là chuỗi toàn chữ số, zalo.py chuyển thành `int`. Vì thế bạn so sánh
`exc.error_code == 404` được, không phải lo kiểu dữ liệu.

## Thử lại tự động

`Requester` xử lý hai trường hợp:

- Lỗi mạng `httpx.TransportError`: thử lại với backoff tăng dần.
- Quota `429`: thử lại với backoff tăng dần.

Số lần thử tối đa do `max_retries` quyết định, mặc định là 3:

```python
bot = Bot("token", max_retries=5)
```

Backoff là 1 giây, 2 giây, 4 giây, cứ thế. Hết lượt mà vẫn lỗi thì lỗi cuối được raise ra
ngoài.

## Polling không chết vì lỗi

`start_polling()` bắt mọi `Exception` trong vòng lặp, in ra, rồi thử lại sau 1 giây:

```python
except Exception as e:
    print(f"[polling] {e}")
    await asyncio.sleep(1)
```

Một lần mạng chập chờn không làm bot dừng hẳn. Nhưng lỗi vẫn nằm trong log, nên bạn cần
theo dõi dòng `[polling] ...` để biết có gì đang sai.

## Webhook và lỗi trong hàm xử lý

Trong webhook, nếu hàm xử lý báo lỗi, lỗi được in ra kèm traceback, còn response vẫn là
`200`.

Lý do là nếu trả lỗi, Zalo sẽ gửi lại liên tục. `200` nghĩa là "đã nhận", còn lỗi là việc
bạn cần sửa.

## Mẫu xử lý gọn

```python
import httpx

from zalo_py.exceptions import ZaloAPIError


async def safe_send(message, text):
    try:
        await message.send(text)
    except ValueError as exc:
        print(f"Input sai: {exc}")
    except ZaloAPIError as exc:
        print(f"Zalo lỗi {exc.error_code}: {exc.description}")
    except httpx.TransportError as exc:
        print(f"Mạng lỗi: {exc}")
```

## Tóm tắt

- `ValueError`: dữ liệu sai, xảy ra trước khi gọi mạng.
- `ZaloAPIError`: Zalo trả lỗi, có `error_code` và `description`.
- `httpx.TransportError`: mạng lỗi sau khi đã thử lại.
- `max_retries` áp dụng cho lỗi mạng và quota `429`.
- Polling tự thử lại. Webhook luôn trả `200`.
