# Webhook

Long polling để bot hỏi Zalo. Webhook làm ngược lại: Zalo gọi vào server của bạn mỗi khi
có tin. Cách này nhanh hơn, nhưng cần một URL công khai dùng `https://`.

## Khi nào dùng webhook?

| | Long Polling | Webhook |
| --- | --- | --- |
| Ai khởi đầu | Bot hỏi Zalo | Zalo gọi server bạn |
| Cần domain `https://` | Không | Có |
| Chạy local | Được ngay | Cần tunnel |
| Hợp với | Bot nhỏ, học thử | Chạy thật |

Hai cách đều gọi vào cùng những hàm bạn đã viết. Chuyển cách chạy không phải viết lại
phần trả lời tin nhắn.

## Cài thêm

```bash
pip install "zalo-py[webhook]"
```

`run_webhook()` cần `starlette` và `uvicorn`. Thiếu thì bạn nhận `ImportError`.

## Bước 1. Đăng ký URL

```python
result = await bot.set_webhook(
    "https://example.com/webhook",
    "a-secret-token",
)
print(result.url, result.verification)
```

zalo.py kiểm tra trước khi gọi mạng:

- `url` phải bắt đầu bằng `https://`.
- `secret_token` phải dài từ 8 đến 256 ký tự.

Sai điều kiện nào cũng báo lỗi `ValueError`, không tốn lần gọi API.

Khi thành công, secret được lưu vào `bot.webhook_secret`, nên các yêu cầu gửi đến được
xác thực ngay.

## Bước 2. Chạy server

```python
await bot.run_webhook(host="0.0.0.0", port=8080, path="/webhook")
```

| Tham số | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `host` | `127.0.0.1` | Địa chỉ bind |
| `port` | `8080` | Cổng |
| `path` | `/webhook` | Đường dẫn nhận tin, phải khớp URL đã đăng ký |

Hàm này chạy cho đến khi server dừng. Chạy nó như chương trình chính, hoặc trong một tác
vụ riêng.

## Header bí mật

Mỗi yêu cầu Zalo gửi đến đều có header:

```
X-Bot-Api-Secret-Token: a-secret-token
```

zalo.py so header này với secret bằng `hmac.compare_digest`, cách so sánh an toàn hơn so
với so chuỗi thông thường.

| Tình huống | Mã trả về |
| --- | --- |
| Secret đúng | `200` |
| Secret sai hoặc thiếu | `403` |
| Body không phải JSON hợp lệ | `400` |
| Hàm xử lý bên trong báo lỗi | `200`, lỗi được in ra |

Hàm xử lý báo lỗi vẫn trả `200` là có chủ đích. Nếu trả lỗi, Zalo sẽ gửi lại liên tục. Trả
`200` nghĩa là "đã nhận", còn lỗi của bạn thì nằm trong log để sửa.

## Chạy local

Zalo từ chối URL `localhost` và IP nội bộ. Cách nhanh nhất là mở tunnel:

```bash
cloudflared tunnel --url http://localhost:8080
```

Cloudflared in ra một URL kiểu `https://abc.trycloudflare.com`. Đăng ký:

```python
await bot.set_webhook(
    "https://abc.trycloudflare.com/webhook",
    "local-dev-secret",
)
```

Rồi chạy server ở cổng 8080.

Nếu chưa muốn đăng ký với Zalo, bạn vẫn test cục bộ được. Gán secret thủ công:

```python
bot.webhook_secret = "local-dev-secret"
await bot.run_webhook(host="0.0.0.0", port=8080)
```

Gửi thử:

```bash
curl -i -X POST http://localhost:8080/webhook \
  -H 'X-Bot-Api-Secret-Token: local-dev-secret' \
  -H 'Content-Type: application/json' \
  -d '{"event_name":"message.text.received","message":{"message_id":"1","date":0,"from":{"id":"u1","display_name":"Tester","is_bot":false},"chat":{"id":"c1","chat_type":"PRIVATE"},"text":"ping"}}'
```

## Dùng với FastAPI

Nhiều dự án đã có sẵn FastAPI. Bạn không cần dùng server của zalo.py. Chỉ cần gọi
`handle_webhook_request()`, nó nhận header và body rồi trả về `WebhookResponse` gồm
`status` và `body`.

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from zalo_py.core import Bot

app = FastAPI()
bot = Bot("your-bot-token", webhook_secret="a-secret-token")


@bot.on_message(contains="ping")
async def ping(message, session):
    await message.send("pong")


@app.post("/webhook")
async def webhook(request: Request):
    result = await bot.handle_webhook_request(
        request.headers,
        await request.body(),
    )
    return JSONResponse(result.body, status_code=result.status)
```

FastAPI lo việc nhận yêu cầu. zalo.py kiểm tra yêu cầu đó rồi gọi đúng hàm xử lý.

`handle_webhook_request()` không phụ thuộc Starlette. Nó chỉ nhận `headers` dạng mapping và
`body` dạng bytes, str hoặc dict. Vì vậy bạn cắm được vào Flask, Django, Litestar hay
framework nào cũng được.

## Kiểm tra và gỡ webhook

```python
info = await bot.get_webhook_info()
print(info.url)  # rỗng nghĩa là chưa có webhook

check = await bot.test_webhook()
print(check.ok, check.outcome, check.hint)
```

`get_webhook_info()` cho biết Zalo đang gửi tin đi đâu. `test_webhook()` nhờ Zalo gọi thử
một lần. Nếu lỗi, `hint` thường nói lý do.

Gỡ webhook để quay lại polling:

```python
await bot.delete_webhook()
```

## Tóm tắt

- Webhook cần URL `https://` công khai.
- `set_webhook()` kiểm tra URL và secret trước khi gọi mạng.
- Secret được so qua header `X-Bot-Api-Secret-Token`.
- `run_webhook()` tiện cho demo. `handle_webhook_request()` để cắm vào framework khác.
- Hàm xử lý báo lỗi vẫn trả `200` để tránh Zalo gửi lại mãi.
