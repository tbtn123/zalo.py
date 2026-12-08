# Gửi tin nhắn

Có ba cách gửi, cùng một kết quả:

```python
await message.send("text")                    # trả lời tin nhắn đến
await chat.send_message("text")               # gửi vào một Chat handle
await bot.send_message("chat-id", "text")     # gửi bằng chat id
```

Ngoài văn bản còn có ảnh, sticker, voice và trạng thái "đang nhập".

## Dùng `message.send` khi đang trả lời

Khi xử lý một tin nhắn, cách gọn nhất là dùng chính `message`:

```python
@bot.on_message(contains="ping")
async def ping(message, session):
    await message.typing()
    await message.send("pong")
```

`message.send()` lấy chat id từ tin nhắn. Bạn không phải nhớ id.

Hàm gửi trả về một `Message` mới, cũng gắn với bot. Bạn gửi tiếp được:

```python
sent = await message.send("dòng 1")
await sent.send("dòng 2")
```

## Văn bản

```python
await bot.send_message("chat-id", "Xin chào")
```

Text phải từ 1 đến 2000 ký tự:

```python
from zalo_py.core import MAX_MESSAGE_LENGTH

print(MAX_MESSAGE_LENGTH)  # 2000
```

Nếu text rỗng, chỉ toàn khoảng trắng, hoặc dài hơn 2000 ký tự, zalo.py báo lỗi `ValueError`
trước khi gọi mạng.

```python
try:
    await bot.send_message("chat-id", "x" * 2001)
except ValueError as exc:
    print(exc)  # text must be at most 2000 characters
```

Nội dung dài thì bạn chia nhỏ rồi gửi nhiều lần.

## Định dạng

```python
from zalo_py.enum import ParseMode

await message.send("<b>Đậm</b>", parse_mode=ParseMode.HTML)
await message.send("**Đậm**", parse_mode=ParseMode.MARKDOWN)
```

`ParseMode` có hai giá trị: `HTML` (`"html"`) và `MARKDOWN` (`"markdown"`). Truyền chuỗi
cũng được:

```python
await message.send("<i>Nghiêng</i>", parse_mode="html")
```

Riêng `text_styles` được chuyển nguyên văn cho Zalo API, không qua xử lý:

```python
await message.send("Một đoạn văn", text_styles=[...])
```

Cấu trúc của `text_styles` theo tài liệu Zalo Bot API. zalo.py không kiểm tra hay biến đổi.

## Ảnh

```python
await bot.send_photo(
    "chat-id",
    "https://example.com/photo.jpg",
    caption="Ảnh minh hoạ",
)
```

Ảnh gửi bằng URL công khai. Zalo tự tải ảnh về, nên URL phải truy cập được từ Internet.

```python
await message.send_photo("https://example.com/photo.jpg", caption="caption")
```

`caption` là tuỳ chọn.

## Sticker

```python
await bot.send_sticker("chat-id", "0e078a2fb66a5f34067b")
await message.send_sticker("0e078a2fb66a5f34067b")
```

`sticker_id` là mã sticker của Zalo. Mã sai thì nhận `ZaloAPIError`.

## Voice

```python
await bot.send_voice("chat-id", "https://example.com/audio.aac")
await message.send_voice("https://example.com/audio.aac")
```

zalo.py chỉ nhận file `.aac`. URL khác sẽ báo lỗi `ValueError` trước khi gọi mạng. Query
string được bỏ qua khi kiểm tra, nên `audio.aac?v=2` vẫn hợp lệ.

## Trạng thái "đang nhập"

```python
from zalo_py.enum import ChatAction

await bot.send_action("chat-id", ChatAction.TYPING)
await message.typing()          # viết tắt
await chat.typing()             # qua Chat handle
```

Trạng thái tự biến mất sau một lúc. Bạn không cần tắt.

`ChatAction` có hai giá trị: `TYPING` (`"typing"`) và `UPLOAD_PHOTO` (`"upload_photo"`).

## Dùng `Chat` handle

Nếu đã có chat id và muốn gọi gọn:

```python
chat = bot.get_chat("chat-id", "PRIVATE")
await chat.send_message("hello")
await chat.send_photo("https://example.com/a.jpg")
await chat.send_sticker("sticker-id")
await chat.send_voice("https://example.com/a.aac")
await chat.typing()
```

`get_chat()` chỉ tạo handle, không kiểm tra chat có thật hay không.

## Ba cách gửi, chọn cách nào?

| Cách | Cần biết | Hợp khi |
| --- | --- | --- |
| `message.send(...)` | Không | Đang xử lý tin nhắn đến |
| `chat.send_message(...)` | `chat_id`, `chat_type` | Đã có handle chat |
| `bot.send_message(...)` | `chat_id` | Gửi chủ động, ngoài lúc xử lý tin nhắn |

## Tóm tắt

- `message.send()` là cách gọn nhất khi đang trả lời.
- Text tối đa 2000 ký tự, không được rỗng.
- Ảnh và voice gửi bằng URL công khai. Voice phải là `.aac`.
- `parse_mode` nhận enum hoặc chuỗi.
- `text_styles` được chuyển nguyên văn cho API.
