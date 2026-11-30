
ERROR_DICT = {
    400: "Bad request",
    401: "Unauthorized",
    403: "Internal server error",
    404: "Not found",
    408: "Request timeout",
    429: "Quota exceeded",
}


class ZaloAPIError(Exception):
    """Error returned by the Bot API.

    Zalo reports these inside an HTTP 200 body as {"ok": false, "error_code":
    ..., "description": ...}, so the HTTP status itself is not the error.
    Codes outside ERROR_DICT (for example 410) do occur.
    """

    def __init__(self, error_code: str | int, description: str):
        self.error_code = int(error_code) if str(error_code).isdigit() else error_code
        self.description = description
        super().__init__(f"[{self.error_code}] {description}")

    def to_dict(self) -> dict:
        return {
            "error_code": self.error_code,
            "description": self.description,
        }


