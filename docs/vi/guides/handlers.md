# Bộ lọc tin nhắn

`@bot.on_message(...)` nhận bốn bộ lọc:

| Bộ lọc | Khớp khi |
| --- | --- |
| `text` | Nội dung bằng đúng chuỗi này |
| `contains` | Nội dung chứa chuỗi con này |
| `regex` | `re.match` khớp với nội dung |
| `step` | Phiên của người gửi đang ở bước này |

Các bộ lọc được AND với nhau:

```python
@bot.on_message(contains="order", step="confirm")
async def confirm_order(message, session):
    ...
```

Hàm này chỉ chạy khi nội dung chứa `order` **và** phiên đang ở bước `confirm`.

## Không dùng bộ lọc thì sao?

Bạn sẽ nhồi hết vào một hàm:

```python
@bot.on_message()
async def everything(message, session):
    if message.text == "/start":
        ...
    elif message.text and "hello" in message.text:
        ...
    elif message.text and message.text.startswith("/"):
        ...
```

Thêm một hành vi mới là phải sửa một hàm cũ. Rất dễ sót trường hợp.

Có bộ lọc, mỗi hành vi nằm một chỗ:

```python
@bot.on_message(text="/start")
async def start(message, session):
    ...

@bot.on_message(contains="hello")
async def hello(message, session):
    ...

@bot.on_message(regex=r"^/")
async def command(message, session):
    ...
```

## `text`: khớp chính xác

```python
@bot.on_message(text="ping")
async def ping(message, session):
    await message.send("pong")
```

Chỉ khớp khi `message.text == "ping"`. `"ping me"` không khớp.

## `contains`: chứa chuỗi con

```python
@bot.on_message(contains="hello")
async def hello(message, session):
    await message.send("hi!")
```

Khớp `hello`, `hello there` và `say hello`. Đây là bộ lọc linh hoạt nhất cho bot đơn
giản.

`contains` so sánh nguyên văn, nên `"Hello"` không khớp `"hello"`. Muốn không phân biệt
hoa thường, dùng `regex` với `(?i)`.

## `regex`: biểu thức chính quy

```python
@bot.on_message(regex=r"^/start")
async def start(message, session):
    await message.send("bot is alive")
```

zalo.py dùng `re.match`, tức chỉ khớp từ đầu chuỗi. Dấu `^` là thừa nhưng giúp đọc rõ ý.

```python
@bot.on_message(regex=r"(?i)^/echo\s+(.+)")
async def echo(message, session):
    text = message.text or ""
    ...
```

Nếu kết hợp `step` với `regex`, cả hai điều kiện đều phải đúng.

## `step`: theo trạng thái hội thoại

```python
@bot.on_message(regex=r"^/start")
async def start(message, session):
    session.set_step("name", seconds=60)
    await message.send("Bạn tên gì?")


@bot.on_message(step="name")
async def save_name(message, session):
    session.data = session.data or {}
    session.data["name"] = message.text
    await message.send(f"Chào {session.data['name']}!")
    session.clear()
```

Tin nhắn tiếp theo của đúng người đó trong đúng chat sẽ khớp `step="name"`. Người khác
không bị ảnh hưởng vì mỗi người có phiên riêng.

## Thứ tự đăng ký quan trọng

zalo.py duyệt theo thứ tự đăng ký và dừng ở hàm đầu tiên khớp.

```python
@bot.on_message()
async def catch_all(message, session):
    print("Tôi bắt hết!")

@bot.on_message(contains="hello")
async def hello(message, session):
    await message.send("hi!")
```

Ở đây `hello` không bao giờ chạy vì `catch_all` đứng trước và khớp mọi thứ.

Quy tắc: hàm cụ thể đứng trước, hàm bắt tất cả đứng cuối.

```python
@bot.on_message(text="/start")
async def start(message, session): ...

@bot.on_message(contains="hello")
async def hello(message, session): ...

@bot.on_message()          # cuối cùng
async def log(message, session):
    print(message.text)
```

## Tự gọi hàm xử lý

Cả `start_polling()` lẫn webhook đều gọi `handle_update()`. Bạn có thể gọi trực tiếp,
rất tiện khi test:

```python
from zalo_py.models import Message

message = Message.from_dict(
    {
        "message_id": "1",
        "date": 0,
        "from": {"id": "u1", "display_name": "Tester"},
        "chat": {"id": "c1", "chat_type": "PRIVATE"},
        "text": "hello",
    },
    bot=bot,
)

await bot.handle_update(message)
```

`handle_update()` trả về kết quả của hàm xử lý. Nếu không hàm nào khớp, hoặc
`message.chat` hay `message.sender` là `None`, nó trả `None`.

## Tóm tắt

- Bốn bộ lọc: `text`, `contains`, `regex`, `step`.
- Nhiều bộ lọc phải cùng đúng.
- Hàm đầu tiên khớp sẽ thắng.
- Hàm cụ thể đứng trước, hàm bắt tất cả đứng cuối.
- `handle_update()` cho phép test mà không cần mạng.

Tiếp theo: [Hội thoại nhiều bước](sessions.md) để dùng `step` trong luồng thực tế.
