# Xử lý lỗi

Bạn sẽ gặp ba loại lỗi:

| Loại | Khi nào | Bắt bằng |
| --- | --- | --- |
| `ValueError` | Dữ liệu sai, trước khi gọi mạng | `except ValueError` |
| `ZaloAPIError` | Zalo trả `ok: false` | `except ZaloAPIError` |
| `httpx.TransportError` | Mạng lỗi sau các lần thử lại | `except httpx.TransportError` |

## `ValueError`: lỗi phía bạn

zalo.py kiểm tra dữ liệu trước khi gửi request. Giá trị sai được báo ngay và không tốn
lượt gọi API.

Các trường hợp hay gặp:

| Tình huống | Thông báo |
| --- | --- |
| Văn bản rỗng hoặc chỉ khoảng trắng | `text must not be empty` |
| Văn bản dài quá 2000 ký tự | `text must be at most 2000 characters` |
| `parse_mode` không hợp lệ | `... is not a valid ParseMode` |
| Voice không phải `.aac` | `voice_url must point to a .aac file` |
| URL webhook không phải `https://` | `webhook url must be https://` |
| Secret webhook sai độ dài | `secret_token must be 8-256 characters` |

```python
try:
    await bot.send_voice("chat-id", "https://example.com/a.mp3")
except ValueError as exc:
    print(f"Dữ liệu sai: {exc}")
```

Vì lỗi xảy ra trước khi gọi mạng, bạn có thể kiểm tra ở tầng ứng dụng và trả lời người
dùng ngay.

## `ZaloAPIError`: lỗi từ Zalo

Khi Zalo trả `{"ok": false, ...}`, zalo.py ném `ZaloAPIError` với hai thuộc tính:

```python
from zalo_py.exceptions import ZaloAPIError

try:
    await bot.send_message("chat-id", "hi")
except ZaloAPIError as exc:
    print(exc.error_code)    # ví dụ 404
    print(exc.description)   # "Not Found"
    print(exc.to_dict())     # {"error_code": 404, "description": "Not Found"}
```

Các mã hay gặp:

| Mã | Ý nghĩa thường gặp |
| --- | --- |
| `400` | Request sai |
| `401` | Sai token hoặc không có quyền |
| `403` | Bị chặn |
| `404` | Không tìm thấy |
| `408` | Hết thời gian chờ. Polling coi là không có tin |
| `429` | Vượt hạn mức |

Nếu `error_code` là chuỗi số, zalo.py đổi thành `int`. Nhờ vậy bạn so
`exc.error_code == 404` mà không phải lo kiểu dữ liệu.

## Thử lại tự động

`Requester` xử lý hai trường hợp:

- `httpx.TransportError`: thử lại với backoff tăng dần.
- Hạn mức `429`: thử lại với backoff tăng dần.

`max_retries` đặt số lần thử tối đa. Mặc định là 3:

```python
bot = Bot("token", max_retries=5)
```

Backoff là 1 giây, 2 giây, 4 giây, rồi tăng tiếp. Nếu hết lượt mà vẫn lỗi, lỗi cuối được
ném ra.

## Polling không chết vì lỗi

`start_polling()` bắt mọi `Exception` trong vòng lặp, in ra rồi thử lại sau một giây:

```python
except Exception as e:
    print(f"[polling] {e}")
    await asyncio.sleep(1)
```

Mạng chập chờn không làm bot dừng. Nhưng lỗi vẫn nằm trong log, nên để ý các dòng
`[polling] ...` để biết chuyện gì đang xảy ra.

## Webhook và lỗi trong hàm xử lý

Trong webhook, nếu hàm xử lý ném lỗi, lỗi và traceback được in ra, nhưng response vẫn là
`200`.

Lý do là trả lỗi sẽ khiến Zalo gửi lại mãi. `200` nghĩa là "đã nhận"; lỗi là việc của bạn
cần sửa.

## Mẫu xử lý gọn

```python
import httpx

from zalo_py.exceptions import ZaloAPIError


async def safe_send(message, text):
    try:
        await message.send(text)
    except ValueError as exc:
        print(f"Dữ liệu sai: {exc}")
    except ZaloAPIError as exc:
        print(f"Lỗi Zalo {exc.error_code}: {exc.description}")
    except httpx.TransportError as exc:
        print(f"Lỗi mạng: {exc}")
```

## Tóm tắt

- `ValueError`: dữ liệu sai, ném trước khi gọi mạng.
- `ZaloAPIError`: Zalo trả lỗi, có `error_code` và `description`.
- `httpx.TransportError`: mạng lỗi sau các lần thử lại.
- `max_retries` áp dụng cho lỗi mạng và hạn mức `429`.
- Polling tự thử lại. Webhook luôn trả `200`.

Tiếp theo: [Triển khai](deployment.md) để xem checklist production.
