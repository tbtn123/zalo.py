# Gửi tin nhắn

Có ba cách gửi, kết quả như nhau:

```python
await message.send("text")                    # trả lời tin nhắn đang xử lý
await chat.send_message("text")               # gửi qua Chat handle
await bot.send_message("chat-id", "text")     # gửi theo chat id
```

Ngoài văn bản còn có ảnh, sticker, voice và trạng thái "đang nhập".

## Dùng `message.send` khi đang trả lời

Khi xử lý tin nhắn, đường ngắn nhất là dùng chính `message`:

```python
@bot.on_message(contains="ping")
async def ping(message, session):
    await message.typing()
    await message.send("pong")
```

`message.send()` lấy chat id từ tin nhắn. Bạn không phải nhớ id.

Các hàm gửi trả về một `Message` mới, cũng gắn với bot. Bạn có thể trả lời tiếp:

```python
sent = await message.send("dòng 1")
await sent.send("dòng 2")
```

## Văn bản

```python
await bot.send_message("chat-id", "Hello")
```

Văn bản phải dài từ 1 đến 2000 ký tự:

```python
from zalo_py.core import MAX_MESSAGE_LENGTH

print(MAX_MESSAGE_LENGTH)  # 2000
```

Nếu văn bản rỗng, chỉ toàn khoảng trắng, hoặc dài quá 2000 ký tự, zalo.py ném `ValueError`
trước khi gọi mạng.

```python
try:
    await bot.send_message("chat-id", "x" * 2001)
except ValueError as exc:
    print(exc)  # text must be at most 2000 characters
```

Nội dung dài hơn thì chia nhỏ và gửi nhiều tin.

## Định dạng

```python
from zalo_py.enum import ParseMode

await message.send("<b>Bold</b>", parse_mode=ParseMode.HTML)
await message.send("**Bold**", parse_mode=ParseMode.MARKDOWN)
```

`ParseMode` có hai giá trị: `HTML` (`"html"`) và `MARKDOWN` (`"markdown"`). Truyền chuỗi
cũng được:

```python
await message.send("<i>Italic</i>", parse_mode="html")
```

`text_styles` được chuyển nguyên cho Zalo API, không xử lý gì:

```python
await message.send("Một đoạn", text_styles=[...])
```

Cấu trúc `text_styles` theo tài liệu Zalo Bot API. zalo.py không kiểm tra hay biến đổi.

## Ảnh

```python
await bot.send_photo(
    "chat-id",
    "https://example.com/photo.jpg",
    caption="Ảnh mẫu",
)
```

Ảnh gửi bằng URL công khai. Zalo tải ảnh về, nên URL phải truy cập được từ internet.

```python
await message.send_photo("https://example.com/photo.jpg", caption="chú thích")
```

`caption` là tùy chọn.

## Sticker

```python
await bot.send_sticker("chat-id", "0e078a2fb66a5f34067b")
await message.send_sticker("0e078a2fb66a5f34067b")
```

`sticker_id` là mã sticker của Zalo. Mã sai sẽ ném `ZaloAPIError`.

## Voice

```python
await bot.send_voice("chat-id", "https://example.com/audio.aac")
await message.send_voice("https://example.com/audio.aac")
```

zalo.py chỉ nhận file `.aac`. URL khác sẽ ném `ValueError` trước khi gọi mạng. Phần query
string được bỏ qua khi kiểm tra, nên `audio.aac?v=2` hợp lệ.

## Trạng thái "đang nhập"

```python
from zalo_py.enum import ChatAction

await bot.send_action("chat-id", ChatAction.TYPING)
await message.typing()          # viết tắt
await chat.typing()             # qua Chat handle
```

Trạng thái tự mất. Bạn không cần tắt.

`ChatAction` có hai giá trị: `TYPING` (`"typing"`) và `UPLOAD_PHOTO` (`"upload_photo"`).

## Dùng `Chat` handle

Nếu đã có chat id và muốn gọi ngắn hơn:

```python
chat = bot.get_chat("chat-id", "PRIVATE")
await chat.send_message("hello")
await chat.send_photo("https://example.com/a.jpg")
await chat.send_sticker("sticker-id")
await chat.send_voice("https://example.com/a.aac")
await chat.typing()
```

`get_chat()` chỉ tạo handle. Nó không kiểm tra chat có tồn tại hay không.

## Ba cách gửi, chọn cách nào?

| Cách | Cần gì | Hợp khi |
| --- | --- | --- |
| `message.send(...)` | Không cần thêm gì | Đang xử lý tin nhắn đến |
| `chat.send_message(...)` | `chat_id`, `chat_type` | Đã có sẵn Chat handle |
| `bot.send_message(...)` | `chat_id` | Gửi chủ động, ngoài hàm xử lý |

## Tóm tắt

- `message.send()` là đường ngắn nhất khi trả lời.
- Văn bản tối đa 2000 ký tự và không được rỗng.
- Ảnh và voice gửi bằng URL công khai. Voice phải là `.aac`.
- `parse_mode` nhận enum hoặc chuỗi.
- `text_styles` được chuyển nguyên cho API.

Tiếp theo: [Xử lý lỗi](errors.md) để đối phó khi có sự cố.
