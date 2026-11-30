from typing import Any, Optional

from httpx import AsyncClient

from zalo_py.exceptions import ZaloAPIError

BASE_URL = "https://bot-api.zaloplatforms.com"


class Requester:
    def __init__(self, token: str):
        self.token = token
        self.endpoint = f"{BASE_URL}/bot{token}"

    async def request(self, method: str, payload: Optional[dict] = None, timeout: float = 10.0) -> Any:
        """POST to a Bot API method and return the unwrapped ``result``.

        Zalo answers API-level failures with HTTP 200 and ``{"ok": false}``, so
        the ``ok`` flag is the authoritative error signal. A non-JSON body means
        the request never reached the API (proxy, WAF, 5xx page), which is the
        only case where the HTTP status is meaningful.
        """
        async with AsyncClient(timeout=timeout) as client:
            resp = await client.post(f"{self.endpoint}/{method}", json=payload)

        try:
            data = resp.json()
        except ValueError:
            resp.raise_for_status()
            raise ZaloAPIError(resp.status_code, resp.text[:200] or "Non-JSON response")

        if not isinstance(data, dict) or data.get("ok") is not True:
            if isinstance(data, dict):
                raise ZaloAPIError(data.get("error_code", resp.status_code), data.get("description", ""))
            raise ZaloAPIError(resp.status_code, str(data)[:200])

        return data.get("result")
