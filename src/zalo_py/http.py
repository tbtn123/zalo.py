import asyncio
from typing import Any, Optional

import httpx

from zalo_py.exceptions import ZaloAPIError

BASE_URL = "https://bot-api.zaloplatforms.com"

QUOTA_ERROR_CODE = 429


class Requester:
    def __init__(self, token: str, max_retries: int = 3, backoff: float = 1.0):
        self.token = token
        self.endpoint = f"{BASE_URL}/bot{token}"
        self.max_retries = max_retries
        self.backoff = backoff
        self._client: Optional[httpx.AsyncClient] = None

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient()
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def request(self, method: str, payload: Optional[dict] = None, timeout: float = 10.0) -> Any:
        client = self._get_client()

        for attempt in range(self.max_retries + 1):
            last_attempt = attempt == self.max_retries

            try:
                resp = await client.post(f"{self.endpoint}/{method}", json=payload, timeout=timeout)
            except httpx.TransportError:
                if last_attempt:
                    raise
                await asyncio.sleep(self.backoff * 2**attempt)
                continue

            try:
                data = resp.json()
            except ValueError:
                resp.raise_for_status()
                raise ZaloAPIError(resp.status_code, resp.text[:200] or "Non-JSON response")

            if not isinstance(data, dict):
                raise ZaloAPIError(resp.status_code, str(data)[:200])

            if data.get("ok") is True:
                return data.get("result")

            error = ZaloAPIError(data.get("error_code", resp.status_code), data.get("description", ""))
            if error.error_code == QUOTA_ERROR_CODE and not last_attempt:
                await asyncio.sleep(self.backoff * 2**attempt)
                continue
            raise error

        raise AssertionError("unreachable")
