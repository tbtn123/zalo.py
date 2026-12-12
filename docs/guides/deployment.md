# Triển khai

Trang này là checklist để chạy bot ngoài máy cá nhân. Thư viện không đổi; cái đổi là cách
giữ bí mật, chạy tiến trình và theo dõi bot.

## Checklist

| Chủ đề | Khuyến nghị |
| --- | --- |
| Bí mật | Đọc token từ biến môi trường, không để trong source code |
| Tiến trình | Một tiến trình chạy lâu cho mỗi bot token |
| Phiên | Một tiến trình, hoặc `session_storage` dùng chung |
| Cách nhận tin | Polling hoặc webhook, không dùng cả hai cho cùng token |
| Khởi động lại | Để process manager tự khởi động lại khi lỗi |
| Tắt máy | Gọi `bot.stop_polling()` và `await bot.close()` |
| Log | Giữ lỗi `[polling] ...` và traceback của hàm xử lý |

## Giữ bí mật trong biến môi trường

```python
import os

from zalo_py.core import Bot

bot = Bot(os.environ["ZALO_BOT_TOKEN"])
```

Đặt `ZALO_BOT_TOKEN` trong process manager, container hoặc nền tảng hosting. Đừng commit
file `.env`.

## Chạy một tiến trình (hoặc chia sẻ phiên)

Mặc định phiên nằm trong RAM. Nếu chạy hai tiến trình với cùng token, mỗi tiến trình giữ
một bản sao riêng và người dùng có thể mất trạng thái khi tin nhắn rơi vào tiến trình
kia.

Chọn một trong hai:

- Chạy một tiến trình duy nhất.
- Dùng `session_storage` dùng chung như Redis. Xem
  [Lưu trữ tùy chỉnh](sessions.md#custom-storage).

Cũng đừng chạy polling và webhook cho cùng token cùng lúc. Zalo chỉ gửi đến một nơi.

## Ví dụ: service systemd

```ini title="/etc/systemd/system/zalo-bot.service"
[Unit]
Description=Zalo bot
After=network-online.target
Wants=network-online.target

[Service]
WorkingDirectory=/opt/zalo-bot
EnvironmentFile=/etc/zalo-bot.env
ExecStart=/opt/zalo-bot/.venv/bin/python bot.py
Restart=always
RestartSec=5
User=zalo

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now zalo-bot
sudo journalctl -u zalo-bot -f
```

## Ví dụ: Docker

```dockerfile title="Dockerfile"
FROM python:3.12-slim

WORKDIR /app
RUN pip install --no-cache-dir "zalo-py[webhook]"

COPY bot.py .
CMD ["python", "bot.py"]
```

```bash
docker build -t zalo-bot .
docker run --rm --env-file .env zalo-bot
```

Với webhook, mở cổng và đặt phía sau reverse proxy.

## Webhook sau reverse proxy

Zalo phải truy cập server qua `https://`. Kết thúc TLS ở proxy rồi chuyển tiếp vào bot:

```nginx title="nginx"
server {
    listen 443 ssl;
    server_name bot.example.com;

    location /webhook {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

Đừng bỏ header `X-Bot-Api-Secret-Token`. Đó là cách zalo.py xác thực mọi request.

Rồi đăng ký URL công khai:

```python
await bot.set_webhook(
    "https://bot.example.com/webhook",
    "a-secret-token",
)
```

## Kiểm tra sức khỏe và log

Một kiểm tra rẻ tiền lúc khởi động:

```python
me = await bot.get_me()
print(f"Đang chạy: {me.account_name} ({me.id})")
```

Nếu lỗi `ZaloAPIError`, thường là token sai.

Với polling, để ý các dòng `[polling] ...`. Với webhook, giữ log server; hàm xử lý lỗi vẫn
trả `200`, nên traceback là tín hiệu duy nhất.

## Tóm tắt

- Giữ token trong biến môi trường.
- Chạy một tiến trình hoặc chia sẻ phiên.
- Dùng polling hoặc webhook, không dùng cả hai.
- Khởi động lại khi lỗi và đóng bot khi tắt.
- Giữ nguyên header bí mật khi qua proxy.
- Theo dõi log.

Tiếp theo: [API Reference](../reference/api.md) để tra cứu mọi hàm và model.
