# Long Polling

Bot cần biết khi nào có tin mới. Có hai cách để biết: hoặc bot hỏi Zalo liên tục, hoặc
Zalo gọi vào server của bot. Long polling là cách thứ nhất, và là cách dễ chạy nhất.

## Polling thường khác long polling ở đâu?

Polling thường là hỏi dồn: "Có gì không? Có gì không?". Tốn rất nhiều lần gọi API mà vẫn
có độ trễ.

Long polling thì khác. Bot hỏi một lần, Zalo giữ kết nối cho đến khi có tin hoặc hết thời
gian chờ. Cách này giúp bot không phải hỏi liên tục mà vẫn nhận tin gần như ngay.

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

`start_polling()` chạy mãi. Nó dừng khi bạn gọi `bot.stop_polling()`, khi tác vụ bị hủy,
hoặc khi tiến trình kết thúc.

## Tham số

```python
await bot.start_polling(
    timeout=35,             # mỗi lần chờ tối đa bao nhiêu giây
    delete_webhook=True,    # xóa webhook cũ trước khi poll
)
```

| Tham số | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `timeout` | `35` | Số giây mỗi lần chờ tin. `None` dùng mặc định |
| `delete_webhook` | `True` | Xóa webhook trước, vì Zalo chỉ gửi tin đến một nơi |

Zalo không gửi cùng lúc cho cả webhook và polling. Nếu webhook còn đăng ký, tin nhắn sẽ đi
về webhook và polling không thấy gì. `start_polling()` tự xóa giúp bạn.

Khi xóa, lỗi `400` và `404` được bỏ qua, thường là do chưa có webhook. Lỗi khác vẫn được
báo ra.

## Dừng bot

Cách mềm:

```python
bot.stop_polling()
```

Nó chỉ đặt `is_running = False`. Vòng lặp dừng sau khi lần poll hiện tại kết thúc, nên có
thể mất tới `timeout` giây.

Cách dứt khoát:

```python
task = asyncio.create_task(bot.start_polling())
...
task.cancel()
```

`cancel()` làm vòng lặp thoát ngay. Nhớ `await` tác vụ đó để dọn dẹp:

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

`await bot.close()` đóng kết nối HTTP. Với bot chạy lâu, nên có bước này.

## Khi có lỗi

`start_polling()` in lỗi ra màn hình rồi thử lại sau 1 giây. Một lần mạng chập chờn không
làm bot dừng hẳn.

Riêng trường hợp hết thời gian chờ, Zalo trả mã `408`. zalo.py hiểu đây là "không có tin
mới" và trả `None`, không coi là lỗi.

Nếu muốn tự kiểm soát vòng lặp, dùng `get_update()`:

```python
while True:
    update = await bot.get_update(timeout=35)
    if update and update.message:
        await bot.handle_update(update.message)
```

## Polling hay webhook?

| | Long Polling | Webhook |
| --- | --- | --- |
| Cần domain công khai | Không | Có, phải là `https://` |
| Độ trễ | Thấp | Thấp hơn một chút |
| Độ ổn định | Phụ thuộc mạng của bạn | Phụ thuộc server của bạn |
| Chạy local | Rất dễ | Cần tunnel |
| Hợp với | Học, thử nghiệm, bot nhỏ | Chạy thật, nhiều người dùng |

Với bot cơ bản, đổi từ polling sang webhook không phải sửa những hàm bạn đã viết. Cả hai
cách đều gọi `handle_update()`.

## Tóm tắt

- `start_polling()` là cách nhanh nhất để chạy bot.
- Nó tự xóa webhook trước.
- `timeout` mặc định 35 giây. Mã `408` được coi là không có tin.
- `stop_polling()` dừng mềm. `task.cancel()` dừng ngay.
- Nhớ `await bot.close()` khi thoát.
