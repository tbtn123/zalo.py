from enum import Enum


class ParseMode(str, Enum):
    HTML = "html"
    MARKDOWN = "markdown"


class MessageType(str, Enum):
    TEXT = "CHAT_TEXT"
    PHOTO = "CHAT_PHOTO"
    STICKER = "CHAT_STICKER"


class ChatAction(str, Enum):
    TYPING = "typing"
    UPLOAD_PHOTO = "upload_photo"
