# Webhook

Long polling để bot hỏi Zalo. Webhook làm ngược lại: Zalo gọi server của bạn mỗi khi có
tin nhắn. Cách này nhanh hơn, nhưng cần một URL `https://` công khai.

## Khi nào dùng webhook?

| | Long polling | Webhook |
| --- | --- | --- |
| Ai khởi động | Bot hỏi Zalo | Zalo gọi server của bạn |
| Cần domain `https://` | Không | Có |
| Chạy local | Chạy được ngay | Cần tunnel |
| Phù hợp | Bot nhỏ, học | Production |

Cả hai đường đều gọi đúng những hàm xử lý bạn đã viết. Đổi cách nhận tin không có nghĩa
là phải viết lại logic trả lời.

## Cài thêm

```bash
pip install "zalo-py[webhook]"
```

`run_webhook()` cần `starlette` và `uvicorn`. Thiếu hai gói này sẽ báo `ImportError`.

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
- `secret_token` phải dài 8 đến 256 ký tự.

Giá trị sai sẽ ném `ValueError` mà không tốn lượt gọi API.

Khi thành công, secret được lưu vào `bot.webhook_secret`, nên các request đến được xác
thực ngay.

## Bước 2. Chạy server

```python
await bot.run_webhook(host="0.0.0.0", port=8080, path="/webhook")
```

| Tham số | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `host` | `127.0.0.1` | Địa chỉ bind |
| `port` | `8080` | Cổng |
| `path` | `/webhook` | Đường dẫn nhận tin; phải khớp URL đã đăng ký |

Hàm này chạy đến khi server dừng. Chạy nó như chương trình chính, hoặc trong một task
riêng.

## Header bí mật

Mọi request từ Zalo đều có:

```
X-Bot-Api-Secret-Token: a-secret-token
```

zalo.py so header này với secret bằng `hmac.compare_digest`, an toàn hơn so sánh chuỗi
thông thường.

| Tình huống | Mã trả về |
| --- | --- |
| Secret đúng | `200` |
| Secret sai hoặc thiếu | `403` |
| Body không phải JSON hợp lệ | `400` |
| Hàm xử lý ném lỗi | `200`, lỗi được in ra |

Trả `200` khi hàm xử lý lỗi là có chủ đích. Nếu trả lỗi, Zalo sẽ gửi lại mãi. `200`
nghĩa là "đã nhận"; lỗi nằm trong log để bạn sửa.

## Chạy local

Zalo từ chối `localhost` và IP nội bộ. Cách nhanh nhất là dùng tunnel:

```bash
cloudflared tunnel --url http://localhost:8080
```

Cloudflared in ra URL dạng `https://abc.trycloudflare.com`. Đăng ký URL đó:

```python
await bot.set_webhook(
    "https://abc.trycloudflare.com/webhook",
    "local-dev-secret",
)
```

Rồi chạy server ở cổng 8080.

Nếu chưa muốn đăng ký với Zalo, bạn vẫn test local được. Gán secret thủ công:

```python
bot.webhook_secret = "local-dev-secret"
await bot.run_webhook(host="0.0.0.0", port=8080)
```

Gửi thử một request:

```bash
curl -i -X POST http://localhost:8080/webhook \
  -H 'X-Bot-Api-Secret-Token: local-dev-secret' \
  -H 'Content-Type: application/json' \
  -d '{"event_name":"message.text.received","message":{"message_id":"1","date":0,"from":{"id":"u1","display_name":"Tester","is_bot":false},"chat":{"id":"c1","chat_type":"PRIVATE"},"text":"ping"}}'
```

## Dùng với FastAPI

Nhiều dự án đã có FastAPI. Bạn không cần server có sẵn của zalo.py. Chỉ cần gọi
`handle_webhook_request()`; hàm nhận headers và body rồi trả `WebhookResponse` với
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

FastAPI nhận request. zalo.py xác thực rồi gọi đúng hàm xử lý.

`handle_webhook_request()` không phụ thuộc Starlette. Nó nhận `headers` là bất kỳ mapping
nào và `body` là bytes, str hoặc dict. Vì vậy bạn gắn được vào Flask, Django, Litestar
hoặc framework khác.

## Kiểm tra và gỡ webhook

```python
info = await bot.get_webhook_info()
print(info.url)  # rỗng nghĩa là chưa đặt webhook

check = await bot.test_webhook()
print(check.ok, check.outcome, check.hint)
```

`get_webhook_info()` cho biết Zalo đang gửi tin đến đâu. `test_webhook()` nhờ Zalo gọi
webhook một lần. Nếu lỗi, `hint` thường giải thích lý do.

Gỡ webhook để quay lại polling:

```python
await bot.delete_webhook()
```

## Tóm tắt

- Webhook cần URL `https://` công khai.
- `set_webhook()` kiểm tra URL và secret trước khi gọi mạng.
- Secret được kiểm qua header `X-Bot-Api-Secret-Token`.
- `run_webhook()` tiện cho demo. `handle_webhook_request()` gắn được vào framework khác.
- Hàm xử lý lỗi vẫn trả `200` để Zalo không gửi lại mãi.

Tiếp theo: [Triển khai](deployment.md) để xem checklist production.
