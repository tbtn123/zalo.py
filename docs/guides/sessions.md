# Hội thoại nhiều bước

Bot không nhớ gì giữa các tin nhắn. Mỗi tin là một sự kiện riêng. Nếu bạn hỏi "Bạn tên
gì?" và tin tiếp theo là "Nam", bot cần biết "Nam" là câu trả lời cho câu hỏi đó.

Phiên hội thoại, gọi là `session` trong code, giải quyết việc này. Nó nhớ bạn đang ở
bước nào và đã thu thập được gì.

## Phiên được tạo khi nào?

zalo.py tạo phiên ngay trước khi xử lý tin nhắn, nếu chưa có:

```python
session_id = f"{message.chat.id}:{message.sender.id}"
session = self._upsert_session(session_id)
```

Bạn không tạo phiên. Hàm xử lý chỉ dùng nó.

## Các thành phần

```python
session.id          # "c1:u1"
session.step        # "name" hoặc None
session.data        # dict, có thể là None khi mới tạo
session.expires_at  # số giây epoch
```

Phiên mới có `data = None`. Đừng gán `session.data["x"] = ...` ngay lần đầu. Khởi tạo
trước:

```python
session.data = session.data or {}
session.data["name"] = message.text
```

## `set_step()`

```python
session.set_step("name", seconds=60)
```

Hàm đặt `step` thành `"name"` và đặt hạn mới bằng hiện tại cộng `seconds`.

Nếu truyền `None` cho `step`, bước hiện tại được giữ nguyên và chỉ gia hạn thời gian.
Muốn xóa hẳn bước, dùng `session.clear()`.

Nếu `seconds=None`, mặc định nội bộ là 15 giây.

## `clear()`

```python
session.clear()
```

Đặt lại `step = None`, `data = {}` và `expires_at = 0`. Dùng khi luồng hội thoại kết thúc.

## Hết hạn

Phiên có hạn. Hết hạn thì coi như mất. Tin nhắn tiếp theo sẽ tạo phiên mới, còn `step` và
`data` cũ thì mất.

Với storage mặc định, zalo.py dọn phiên hết hạn tối đa 60 giây một lần để bộ nhớ không
phình mãi. Storage tùy chỉnh tự xử lý hạn, ví dụ bằng TTL của Redis.

Hạn được đặt lúc tạo phiên và không trượt theo từng tin nhắn. Muốn gia hạn mỗi tin, gọi
`session.set_step(session.step, seconds=...)` trong hàm xử lý.

## Ví dụ: luồng đặt hàng

```python
@bot.on_message(text="/order")
async def order_start(message, session):
    session.set_step("item", seconds=120)
    await message.send("Bạn muốn đặt món gì?")


@bot.on_message(step="item")
async def order_item(message, session):
    session.data = session.data or {}
    session.data["item"] = message.text
    session.set_step("address", seconds=120)
    await message.send("Giao đến đâu?")


@bot.on_message(step="address")
async def order_address(message, session):
    session.data = session.data or {}
    session.data["address"] = message.text

    await message.send(
        f"Đã nhận: {session.data['item']}, giao đến {session.data['address']}"
    )
    session.clear()
```

Luồng chạy:

1. Người dùng gõ `/order`. Phiên chuyển sang bước `item`.
2. Tin tiếp theo của người đó khớp `step="item"`. Món được lưu và phiên chuyển sang
   `address`.
3. Tin tiếp theo khớp `step="address"`. Đơn được xác nhận, rồi `clear()`.

Người khác nhắn `hello` trong lúc này không bị kéo vào, vì phiên của họ khác.

## Dùng chung cho polling và webhook

Trạng thái nằm trên `Bot`, không phụ thuộc cách tin nhắn đến. Đổi từ polling sang webhook
mà phiên vẫn chạy, miễn là cùng một tiến trình `Bot`.

Nếu chạy nhiều tiến trình, mỗi tiến trình giữ một bản sao riêng. Người dùng có thể "mất
trí nhớ" khi tin nhắn rơi vào tiến trình khác. Với luồng nhiều bước quan trọng, chạy một
tiến trình hoặc truyền `session_storage` dùng chung (xem bên dưới).

## Lưu trữ tùy chỉnh { #custom-storage }

Mặc định `Bot` giữ phiên trong RAM bằng `MemorySessionStorage`. Muốn dùng Redis, database
hoặc thứ khác, viết một lớp theo `SessionStorage` rồi truyền vào `Bot`:

```python
import json
import time

from zalo_py.core import Bot
from zalo_py.models import Session


class RedisSessionStorage:
    def __init__(self, redis):
        self.redis = redis

    async def get(self, session_id):
        raw = await self.redis.get(f"session:{session_id}")
        if raw is None:
            return None
        session = Session.from_dict(json.loads(raw))
        return None if session.is_expired else session

    async def save(self, session):
        ttl = max(1, (session.expires_at or 0) - int(time.time()))
        await self.redis.set(
            f"session:{session.id}",
            json.dumps(session.to_dict()),
            ex=ttl,
        )

    async def delete(self, session_id):
        await self.redis.delete(f"session:{session_id}")

    async def close(self):
        await self.redis.aclose()


bot = Bot("token", session_storage=RedisSessionStorage(redis))
```

Hợp đồng của storage:

- `get()` trả `None` khi phiên không có hoặc đã hết hạn.
- `save()` thay phiên theo `session.id`.
- `Bot` gọi `save()` sau khi hàm xử lý khớp chạy xong, nên bạn không phải tự lưu. Nếu hàm
  gọi `session.clear()`, `Bot` gọi `delete()` thay vì `save()`.
- `Bot` chỉ đóng storage mặc định. Storage bạn truyền vào là bạn quản lý.
- `session.data` phải chuyển được sang định dạng của backend (ví dụ JSON).

Nếu nhiều bot dùng chung một Redis, thêm tiền tố riêng cho từng bot để phiên không lẫn.

`bot.sessions` chỉ dùng được với storage mặc định. Với storage tùy chỉnh, đọc qua backend
của bạn.

## Tóm tắt

- Phiên được tạo tự động theo từng chat và từng người gửi.
- `set_step()` đổi bước và đặt hạn. `clear()` đặt lại.
- `data` có thể là `None`, nên khởi tạo trước khi dùng.
- Hạn tính từ lúc tạo và không trượt.
- Mặc định trạng thái nằm trong RAM; truyền `session_storage` để dùng Redis hoặc database.

Tiếp theo: [Gửi tin nhắn](messages.md) để trả lời phong phú hơn.
