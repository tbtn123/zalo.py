# Long polling

Bot cần biết khi nào có tin nhắn mới. Có hai cách: bot hỏi Zalo liên tục, hoặc Zalo gọi
server của bạn. Long polling là cách thứ nhất, và dễ chạy nhất.

## Long polling hoạt động thế nào?

Polling thường hỏi liên tục: "Có gì chưa? Có gì chưa?" Cách này tốn lượt gọi API mà vẫn
có độ trễ.

Long polling hỏi một lần, rồi Zalo giữ kết nối mở cho đến khi có tin nhắn hoặc hết thời
gian chờ. Bot không phải hỏi dồn dập mà vẫn nhận tin gần như ngay lập tức.

## Chạy

```python
import asyncio

from zalo_py.core import Bot

bot = Bot("your-bot-token")


@bot.on_message(contains="ping")
async def ping(message, session):
    await message.send("pong")


if __name__ == "__main__":
    asyncio.run(bot.start_polling())
```

`start_polling()` chạy đến khi bị dừng. Nó dừng khi bạn gọi `bot.stop_polling()`, khi
task bị hủy, hoặc khi tiến trình kết thúc.

## Tham số

```python
await bot.start_polling(
    timeout=35,             # số giây chờ mỗi lần poll
    delete_webhook=True,    # xóa webhook cũ trước
)
```

| Tham số | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `timeout` | `35` | Số giây chờ mỗi lần poll. `None` dùng mặc định |
| `delete_webhook` | `True` | Xóa webhook trước, vì Zalo chỉ gửi đến một nơi |

Zalo không gửi đồng thời cho webhook và polling. Nếu vẫn còn webhook, tin sẽ đi đến đó
và polling không thấy gì. `start_polling()` tự xóa webhook giúp bạn.

Lỗi `400` và `404` được bỏ qua khi xóa, thường vì không có webhook nào. Lỗi khác vẫn
được ném ra.

## Dừng bot

Dừng mềm:

```python
bot.stop_polling()
```

Cách này chỉ đặt `is_running = False`. Vòng lặp dừng sau khi lần poll hiện tại xong, nên
có thể mất tới `timeout` giây.

Dừng ngay:

```python
task = asyncio.create_task(bot.start_polling())
...
task.cancel()
```

`cancel()` làm vòng lặp thoát ngay. Nhớ `await` task để dọn dẹp:

```python
task.cancel()
try:
    await task
except asyncio.CancelledError:
    pass
```

## Tắt máy gọn gàng

```python
async def main():
    try:
        await bot.start_polling()
    finally:
        bot.stop_polling()
        await bot.close()
```

`await bot.close()` đóng kết nối HTTP. Với bot chạy lâu, giữ bước này.

## Khi một lần poll lỗi

`start_polling()` in lỗi ra rồi thử lại sau một giây. Mạng chập chờn không làm bot dừng.

Khi poll hết thời gian chờ, Zalo trả mã `408`. zalo.py coi đó là "không có tin mới" và
trả `None` thay vì ném lỗi.

Muốn tự điều khiển vòng lặp, dùng `get_update()`:

```python
while True:
    update = await bot.get_update(timeout=35)
    if update and update.message:
        await bot.handle_update(update.message)
```

## Polling hay webhook?

| | Long polling | Webhook |
| --- | --- | --- |
| Cần domain công khai | Không | Có, phải là `https://` |
| Độ trễ | Thấp | Thấp hơn một chút |
| Độ ổn định | Phụ thuộc mạng của bạn | Phụ thuộc server của bạn |
| Chạy local | Rất dễ | Cần tunnel |
| Phù hợp | Học, thử nghiệm, bot nhỏ | Production, nhiều người dùng |

Với bot cơ bản, đổi từ polling sang webhook không cần sửa hàm xử lý. Cả hai đường đều
gọi `handle_update()`.

## Tóm tắt

- `start_polling()` là cách nhanh nhất để chạy bot.
- Nó xóa webhook trước.
- `timeout` mặc định 35 giây. Mã `408` nghĩa là không có tin.
- `stop_polling()` dừng mềm. `task.cancel()` dừng ngay.
- Nhớ `await bot.close()` khi thoát.

Tiếp theo: [Webhook](webhook.md) khi bạn cần một endpoint công khai.
