# Cài đặt

Có hai bản:

- Bản core nếu bạn chỉ dùng long polling.
- Bản có webhook nếu bạn muốn chạy server nhận tin.

## Bản core

```bash
pip install zalo-py
```

Bản này kéo theo `httpx`. Đủ để gọi API, nhận tin bằng polling và giữ trạng thái trò
chuyện.

## Bản có webhook

```bash
pip install "zalo-py[webhook]"
```

Bản này thêm `starlette` và `uvicorn`. Cần khi bạn gọi `run_webhook()`.

!!! tip "Cứ giữ dấu ngoặc kép"
    Trên `zsh`, dấu `[` có thể bị hiểu là ký tự đặc biệt. Bọc trong ngoặc kép cho chắc.

## Làm việc trong repo

```bash
uv sync                    # runtime và dev
uv sync --extra webhook    # thêm starlette, uvicorn
uv sync --group docs       # thêm mkdocs để build tài liệu
```

## Kiểm tra

```python
import zalo_py

print(zalo_py.__name__)
```

Ra `zalo_py` là cài xong.

## Yêu cầu

Python 3.11 trở lên. Package khai báo `requires-python = ">=3.11"`, nên bản cũ hơn có thể
lỗi lúc cài hoặc lỗi cú pháp.

Bạn cũng cần một bot token lấy từ Zalo Bot Platform.

## Tiếp theo

Sang [Bot đầu tiên](quickstart.md).
