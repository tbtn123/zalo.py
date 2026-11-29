
from httpx import AsyncClient
from zalo_py.models import * 
from zalo_py.exceptions import ZaloAPIError
BASE_URL = "https://bot-api.zaloplatforms.com"


class Requester:
    def __init__(self, token:str):
        self.token = token 
        self.endpoint = BASE_URL + f"/bot${token}"

    async def request(self, method:str, payload:dict) -> dict:
        if payload is None : payload = None 
        async with AsyncClient() as client:
            resp = await client.post(f"{self.endpoint}/{method}", json=payload)
            resp.raise_for_status()

            data = resp.json()

            if(data["ok"] != True):
                raise ZaloAPIError(data["error_code"], data["description"])

            return data
        


        
            

        
        