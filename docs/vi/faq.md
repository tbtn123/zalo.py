# Câu hỏi thường gặp

## Bot chạy nhưng không trả lời?

Kiểm tra lần lượt:

1. Token có đúng không? Gọi `await bot.get_me()` xem có lỗi không.
2. Điều kiện bắt tin nhắn có khớp không? `text` phải giống hệt, `contains` chỉ cần chứa từ
   khóa, còn `regex` chỉ khớp từ đầu chuỗi.
3. Có hàm nào bắt tất cả tin nhắn đứng trước không? zalo.py chỉ chạy hàm đầu tiên khớp.
4. Trạng thái trò chuyện có đang ở bước khác không? Nếu hàm có `step=...`, trạng thái phải
   đúng bước đó.
5. Tin nhắn có đủ thông tin về người gửi và cuộc trò chuyện không? Tin thiếu một trong hai
   sẽ bị bỏ qua.

## Nên dùng polling hay webhook?

- Muốn chạy thử nhanh, không cần tên miền: dùng polling.
- Đã có server và muốn nhận tin ổn định: dùng webhook.
- Bạn không phải viết lại bot khi đổi cách nhận tin. Phần trả lời tin nhắn giữ nguyên, vì
  cả hai cách chỉ khác nhau ở chỗ tin nhắn đến từ đâu.

Xem [Long Polling](polling.md) và [Webhook](webhook.md).

## Vì sao `start_polling()` xóa webhook của tôi?

Vì Zalo chỉ gửi tin đến một nơi. Nếu webhook vẫn còn đăng ký, polling sẽ không nhận được
gì. Nếu chắc chắn không muốn xóa, dùng `start_polling(delete_webhook=False)`.

## Làm sao biết bot đã kết nối?

```python
me = await bot.get_me()
print(me.account_name, me.id)
```

Nếu lỗi, thường là token sai.

## Vì sao hàm xử lý không nhận được `step`?

- `session.set_step("name", seconds=60)` phải chạy trước tin nhắn kế tiếp.
- `set_step(None, seconds=...)` không xóa bước hiện tại, nó chỉ gia hạn thời gian. Muốn xóa
  thì dùng `session.clear()`.
- Khi phiên hết hạn, `step` cũng mất. Mặc định phiên sống 3600 giây và không tự gia hạn
  theo từng tin nhắn.

## Vì sao `session.data` bị `None`?

Phiên mới tạo có `data = None`. Khởi tạo trước khi ghi:

```python
session.data = session.data or {}
session.data["key"] = value
```

## Gửi ảnh bị lỗi?

- URL phải công khai, vì Zalo tải ảnh từ Internet.
- Thử mở URL bằng trình duyệt ở chế độ ẩn danh.
- `caption` là tuỳ chọn.

## Gửi voice bị `ValueError`?

`send_voice` chỉ nhận file `.aac`. Các đuôi khác như `.mp3`, `.wav`, `.ogg` bị từ chối trước
khi gọi mạng. Query string được bỏ qua, nên `audio.aac?v=2` vẫn hợp lệ.

## Text dài bao nhiêu thì được?

Tối đa 2000 ký tự (`MAX_MESSAGE_LENGTH`). Text rỗng hoặc chỉ có khoảng trắng cũng bị từ
chối. Nội dung dài hơn thì chia nhỏ và gửi nhiều lần.

## Webhook trả `403`?

Header `X-Bot-Api-Secret-Token` sai hoặc thiếu. Kiểm tra:

- Secret đăng ký có khớp secret đang dùng không.
- Proxy hoặc tunnel có làm mất header không.
- Secret có nằm trong khoảng 8 đến 256 ký tự không.

## Webhook trả `400`?

Body không phải JSON hợp lệ. Kiểm tra `Content-Type: application/json` và nội dung gửi lên.

## Vì sao lỗi trong hàm xử lý vẫn trả `200`?

Để tránh Zalo gửi lại mãi. Lỗi được in ra `stderr`, bạn xem log để sửa.

## Chạy nhiều bot cùng lúc?

Mỗi token một `Bot`:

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

Không. Trạng thái nằm trong bộ nhớ của từng tiến trình. Chạy nhiều tiến trình thì mỗi tiến
trình giữ một bản riêng, nên người dùng có thể bị "mất trí nhớ" khi tin nhắn rơi vào tiến
trình khác.

Với luồng nhiều bước quan trọng, chạy một tiến trình hoặc truyền một `session_storage`
dùng chung (Redis, database, ...). Xem [Lưu trữ tùy chỉnh](sessions.md#luu-tru-tuy-chinh).

## Đổi từ polling sang webhook có phải sửa hàm xử lý không?

Không. Cả hai cách đều gọi vào cùng những hàm bạn đã viết. Bạn chỉ đổi cách nhận tin và
đăng ký URL webhook.

## Làm sao gỡ webhook để quay lại polling?

```python
await bot.delete_webhook()
await bot.start_polling()
```

`start_polling()` cũng tự gọi `delete_webhook()` trước và bỏ qua lỗi 400 hoặc 404.
