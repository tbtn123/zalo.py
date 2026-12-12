# Câu hỏi thường gặp

## Bot chạy nhưng không trả lời?

Kiểm tra theo thứ tự:

1. Token đúng chưa? Gọi `await bot.get_me()` xem có lỗi không.
2. Tin nhắn có khớp bộ lọc không? `text` phải khớp chính xác, `contains` chỉ cần chứa
   chuỗi con, còn `regex` khớp từ đầu chuỗi.
3. Có hàm bắt tất cả đăng ký trước không? zalo.py chỉ chạy hàm khớp đầu tiên.
4. Hội thoại có đang ở bước khác không? Nếu hàm dùng `step=...`, phiên phải đúng bước đó.
5. Tin nhắn có đủ thông tin người gửi và chat không? Tin thiếu một trong hai sẽ bị bỏ qua.

## Nên dùng polling hay webhook?

- Cần thử nhanh, chưa có domain: dùng polling.
- Đã có server và muốn nhận tin ổn định: dùng webhook.
- Đổi cách nhận tin không phải viết lại bot. Logic trả lời giữ nguyên, vì hai đường chỉ
  khác nguồn tin đến.

Xem [Long polling](../guides/polling.md) và [Webhook](../guides/webhook.md).

## Vì sao `start_polling()` xóa webhook của tôi?

Vì Zalo chỉ gửi tin đến một nơi. Nếu vẫn còn webhook, polling không nhận được gì. Nếu
chắc chắn không muốn xóa, dùng `start_polling(delete_webhook=False)`.

## Làm sao biết bot đã kết nối?

```python
me = await bot.get_me()
print(me.account_name, me.id)
```

Nếu lỗi, thường là token sai.

## Vì sao hàm xử lý không nhận được `step`?

- `session.set_step("name", seconds=60)` phải chạy trước tin nhắn tiếp theo.
- `set_step(None, seconds=...)` không xóa bước hiện tại; nó chỉ gia hạn. Muốn xóa, dùng
  `session.clear()`.
- Khi phiên hết hạn, `step` mất. Mặc định phiên sống 3600 giây và không trượt theo từng
  tin nhắn.

## Vì sao `session.data` bị `None`?

Phiên mới có `data = None`. Khởi tạo trước khi ghi:

```python
session.data = session.data or {}
session.data["key"] = value
```

## Gửi ảnh bị lỗi?

- URL phải công khai, vì Zalo tải ảnh từ internet.
- Thử mở URL trong cửa sổ ẩn danh.
- `caption` là tùy chọn.

## Gửi voice bị `ValueError`?

`send_voice` chỉ nhận file `.aac`. Các đuôi khác như `.mp3`, `.wav`, `.ogg` bị từ chối
trước khi gọi mạng. Query string được bỏ qua, nên `audio.aac?v=2` hợp lệ.

## Text dài bao nhiêu thì được?

Tối đa 2000 ký tự (`MAX_MESSAGE_LENGTH`). Văn bản rỗng hoặc chỉ toàn khoảng trắng cũng bị
từ chối. Nội dung dài hơn thì chia nhỏ và gửi nhiều tin.

## Webhook trả `403`?

Header `X-Bot-Api-Secret-Token` sai hoặc thiếu. Kiểm tra:

- Secret đã đăng ký khớp với secret đang dùng.
- Proxy hoặc tunnel không làm rơi header.
- Secret dài 8 đến 256 ký tự.

## Webhook trả `400`?

Body không phải JSON hợp lệ. Kiểm tra `Content-Type: application/json` và payload.

## Vì sao lỗi trong hàm xử lý vẫn trả `200`?

Để Zalo không gửi lại mãi. Lỗi được in ra `stderr`; xem log để biết.

## Dùng Flask hoặc Django cho webhook được không?

Được. Gọi `handle_webhook_request()`, hàm chỉ cần headers và body:

```python
result = await bot.handle_webhook_request(headers, body)
return result.status, result.body
```

Nó không phụ thuộc Starlette, nên chạy được với mọi framework.

## Chạy nhiều bot cùng lúc?

Một token thì một `Bot`:

```python
bot_a = Bot(token_a)
bot_b = Bot(token_b)

await asyncio.gather(
    bot_a.start_polling(),
    bot_b.start_polling(),
)
```

Mỗi bot có hàm xử lý và trạng thái trò chuyện riêng.

## Chạy nhiều tiến trình thì trạng thái trò chuyện có dùng chung?

Không. Mặc định trạng thái nằm trong RAM của từng tiến trình. Chạy nhiều tiến trình thì
mỗi cái giữ một bản sao, nên người dùng có thể "mất trí nhớ" khi tin nhắn rơi vào tiến
trình khác.

Với luồng nhiều bước quan trọng, chạy một tiến trình hoặc truyền `session_storage` dùng
chung như Redis hay database. Xem
[Lưu trữ tùy chỉnh](../guides/sessions.md#custom-storage).

## Đổi từ polling sang webhook có phải sửa hàm xử lý không?

Không. Cả hai đường đều gọi đúng những hàm bạn đã viết. Bạn chỉ đổi cách nhận tin và đăng
ký URL webhook.

## Làm sao gỡ webhook để quay lại polling?

```python
await bot.delete_webhook()
await bot.start_polling()
```

`start_polling()` cũng xóa webhook trước và bỏ qua lỗi 400, 404.
