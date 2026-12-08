# Bộ lọc tin nhắn

`@bot.on_message(...)` nhận bốn bộ lọc:

| Bộ lọc | Khớp khi |
| --- | --- |
| `text` | Nội dung bằng đúng chuỗi |
| `contains` | Nội dung chứa chuỗi con |
| `regex` | `re.match` thành công trên nội dung |
| `step` | Phiên của người gửi đang ở bước này |

Nhiều bộ lọc cùng lúc thì phải cùng đúng. Hàm xử lý đầu tiên khớp sẽ thắng.

## Không dùng bộ lọc thì sao?

Bạn sẽ phải dồn mọi thứ vào một hàm:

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

Thêm việc mới là sửa hàm cũ. Dễ sót.

Còn khi dùng bộ lọc, mỗi việc nằm một chỗ:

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

Khớp `hello`, `hello there`, `say hello`. Đây là bộ lọc linh hoạt nhất cho bot đơn giản.

`contains` so sánh nguyên văn, nên `"Hello"` không khớp `"hello"`. Nếu cần không phân biệt
hoa thường, dùng `regex` với `(?i)`.

## `regex`: biểu thức chính quy

```python
@bot.on_message(regex=r"^/start")
async def start(message, session):
    await message.send("bot is alive")
```

zalo.py dùng `re.match`, nghĩa là khớp từ đầu chuỗi. Dấu `^` là dư nhưng giúp code rõ ý.

```python
@bot.on_message(regex=r"(?i)^/echo\s+(.+)")
async def echo(message, session):
    text = message.text or ""
    ...
```

Nếu đặt `step` cùng `regex`, cả hai điều kiện phải cùng đúng thì hàm mới chạy.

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

Tin nhắn tiếp theo của cùng người trong cùng chat sẽ khớp `step="name"`. Người khác nhắn
cùng lúc không bị ảnh hưởng, vì mỗi người có phiên riêng.

## Thứ tự đăng ký quan trọng

zalo.py duyệt các hàm theo thứ tự đăng ký và dừng ở hàm đầu tiên khớp.

```python
@bot.on_message()
async def catch_all(message, session):
    print("Tôi bắt tất cả!")

@bot.on_message(contains="hello")
async def hello(message, session):
    await message.send("hi!")
```

Ở đây `hello` không bao giờ chạy, vì `catch_all` đứng trước và khớp mọi thứ.

Quy tắc thực tế: hàm càng cụ thể càng đứng trước, hàm bắt tất cả đứng cuối.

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

`start_polling()` và webhook đều gọi `handle_update()`. Bạn gọi trực tiếp được, hữu ích khi
test:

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

`handle_update()` trả về giá trị mà hàm xử lý trả về. Nếu không hàm nào khớp, hoặc
`message.chat` hay `message.sender` là `None`, nó trả `None`.

## Tóm tắt

- Bốn điều kiện lọc: `text`, `contains`, `regex`, `step`.
- Nhiều điều kiện thì phải cùng đúng.
- Hàm đầu tiên khớp sẽ thắng.
- Đặt hàm cụ thể trước, bắt tất cả sau.
- `handle_update()` dùng được để test mà không cần mạng.
