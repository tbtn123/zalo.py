

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from zalo_py.core import Bot


def create_app(bot: Bot, path: str = "/webhook") -> Starlette:
    async def endpoint(request: Request) -> JSONResponse:
        result = await bot.handle_webhook_request(request.headers, await request.body())
        return JSONResponse(result.body, status_code=result.status)

    return Starlette(routes=[Route(path, endpoint, methods=["POST"])])


async def run_server(bot: Bot, host: str = "127.0.0.1", port: int = 8080, path: str = "/webhook") -> None:
    import uvicorn

    config = uvicorn.Config(create_app(bot, path), host=host, port=port, log_level="info")
    await uvicorn.Server(config).serve()
