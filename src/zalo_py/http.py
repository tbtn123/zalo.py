
from typing import Optional

from httpx import AsyncClient

from zalo_py.exceptions import ZaloAPIError

BASE_URL = "https://bot-api.zaloplatforms.com"


class Requester:
    def __init__(self, token: str):
        self.token = token
        self.endpoint = f"{BASE_URL}/bot{token}"

    async def request(self, method: str, payload: Optional[dict] = None, timeout: float = 10.0) -> dict:
        async with AsyncClient(timeout=timeout) as client:
            resp = await client.post(f"{self.endpoint}/{method}", json=payload)
            resp.raise_for_status()

            data = resp.json()

            if data.get("ok") is not True:
                raise ZaloAPIError(data.get("error_code"), data.get("description"))

            return data["result"]
        


        
            

        
        