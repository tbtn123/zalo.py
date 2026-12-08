# Hội thoại nhiều bước

Bot không tự nhớ gì giữa các tin nhắn. Mỗi tin đến là một sự kiện riêng lẻ. Nếu bạn hỏi
"Bạn tên gì?" rồi tin sau là "Nam", bot cần biết "Nam" là câu trả lời cho câu hỏi nào.

Phiên trò chuyện, hay `session` trong code, giải quyết việc đó. Nó nhớ bạn đang ở bước nào
và đã thu được gì.

## Phiên được tạo khi nào?

zalo.py tạo phiên ngay trước khi xử lý một tin nhắn, nếu chưa có:

```python
session_id = f"{message.chat.id}:{message.sender.id}"
session = self._upsert_session(session_id)
```

Bạn không phải tạo. Hàm xử lý chỉ việc dùng.

## Các thành phần

```python
session.id          # "c1:u1"
session.step        # "name" hoặc None
session.data        # dict, có thể là None lúc mới tạo
session.expires_at  # epoch giây
```

Phiên mới tạo có `data = None`. Đừng gán trực tiếp `session.data["x"] = ...` ngay lần
đầu. Khởi tạo trước:

```python
session.data = session.data or {}
session.data["name"] = message.text
```

## `set_step()`

```python
session.set_step("name", seconds=60)
```

Nó đặt `step` thành `"name"` và đặt hạn mới là bây giờ cộng `seconds`.

Nếu bạn truyền `None` cho `step`, bước hiện tại được giữ nguyên, chỉ có hạn được gia hạn.
Muốn xóa hẳn thì dùng `session.clear()`.

Nếu `seconds=None`, thời hạn dùng mặc định nội bộ là 15 giây.

## `clear()`

```python
session.clear()
```

Đặt lại `step = None`, `data = {}`, `expires_at = 0`. Dùng khi kết thúc một luồng hội thoại.

## Hết hạn

Phiên có hạn. Khi hết hạn, nó bị coi là không còn. Lần xử lý tin nhắn tiếp theo sẽ tạo
phiên mới, và `step` cùng `data` cũ mất.

Với storage mặc định, zalo.py dọn phiên hết hạn định kỳ, tối đa 60 giây một lần, để
không phình bộ nhớ. Storage tùy chỉnh tự xử lý hết hạn, ví dụ bằng TTL của Redis.

Hạn được đặt lúc tạo phiên và không tự gia hạn mỗi khi có tin mới. Nếu muốn mỗi tin nhắn
lại gia hạn thêm, gọi `session.set_step(session.step, seconds=...)` trong hàm xử lý.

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

Luồng chạy như sau:

1. Người dùng gõ `/order`. Phiên chuyển sang bước `item`.
2. Tin tiếp theo của người đó khớp `step="item"`. Món được lưu, phiên chuyển sang
   `address`.
3. Tin tiếp theo khớp `step="address"`. Đơn được chốt, rồi `clear()`.

Người khác nhắn `hello` trong lúc này không bị kéo vào luồng, vì phiên của họ khác.

## Dùng chung cho polling và webhook

Trạng thái nằm trên `Bot`, không phụ thuộc cách nhận tin. Đổi từ polling sang webhook,
phiên vẫn hoạt động như cũ, miễn là cùng một tiến trình `Bot`.

Nếu bạn chạy nhiều tiến trình, mỗi tiến trình giữ một bản trạng thái riêng. Người dùng có
thể bị "mất trí nhớ" khi tin nhắn rơi vào tiến trình khác. Với luồng nhiều bước quan
trọng, chạy một tiến trình hoặc truyền một `session_storage` dùng chung (xem dưới).

## Lưu trữ tùy chỉnh

Mặc định `Bot` lưu phiên trong RAM bằng `MemorySessionStorage`. Muốn dùng Redis,
database, hoặc nơi khác, viết một class theo `SessionStorage` rồi truyền vào `Bot`:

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
- `save()` ghi đè phiên theo `session.id`.
- `Bot` tự gọi `save()` sau khi hàm xử lý khớp chạy xong, nên bạn không phải lưu tay.
  Nếu hàm xử lý gọi `session.clear()`, `Bot` gọi `delete()` thay vì `save()`.
- `Bot` chỉ đóng storage mặc định. Storage bạn truyền vào do bạn quản lý vòng đời.
- `session.data` phải chuyển được sang định dạng của backend (ví dụ JSON).

Nếu dùng chung một Redis cho nhiều bot, thêm tiền tố theo bot vào khóa để phiên không
lẫn nhau.

`bot.sessions` chỉ dùng được với storage mặc định. Với storage tùy chỉnh, hãy đọc qua
backend của bạn.

## Tóm tắt

- Phiên tự tạo theo cặp chat và người gửi.
- `set_step()` đổi bước và đặt hạn. `clear()` reset.
- `data` có thể là `None`, nên khởi tạo trước khi dùng.
- Hạn tính từ lúc tạo, không tự trượt.
- Trạng thái mặc định nằm trong RAM; truyền `session_storage` để dùng Redis/database.
