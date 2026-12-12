# Cài đặt

zalo.py có hai bản:

- **Core** — đủ để chạy long polling.
- **Webhook** — thêm phần server để nhận tin nhắn qua HTTP.

## Yêu cầu

- Python 3.11 trở lên.
- Một bot token lấy từ Zalo Bot Platform.

Package khai báo `requires-python = ">=3.11"`, nên bản Python cũ hơn có thể lỗi lúc cài
hoặc lỗi cú pháp khi chạy.

## Cài đặt

=== "Core"

    ```bash
    pip install zalo-py
    ```

    Bản này kéo theo `httpx`. Đủ để gọi API, nhận tin bằng polling và giữ trạng thái
    trò chuyện.

=== "Webhook"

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
uv sync --group docs       # thêm MkDocs để build tài liệu
```

## Kiểm tra

```python
import zalo_py

print(zalo_py.__name__)
```

Ra `zalo_py` là cài xong. Nếu lỗi, kiểm tra lại bạn đã cài `zalo-py` chứ không phải
`zalo.py`.

## Tóm tắt

- Cài `zalo-py` cho polling.
- Cài `zalo-py[webhook]` để gọi `run_webhook()`.
- Cần Python 3.11 trở lên và một bot token.

Tiếp theo: [Bot đầu tiên](quickstart.md).
