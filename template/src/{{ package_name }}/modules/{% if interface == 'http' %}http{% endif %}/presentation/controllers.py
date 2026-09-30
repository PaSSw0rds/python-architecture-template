from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse


def create_router() -> APIRouter:
    router = APIRouter()

    @router.get("/", include_in_schema=False)
    async def index() -> FileResponse:
        return FileResponse(Path(__file__).parent / "static/index.html")

    @router.get("/api/hello")
    async def hello() -> dict[str, str]:
        return {"message": "Hello, world!"}

    return router
