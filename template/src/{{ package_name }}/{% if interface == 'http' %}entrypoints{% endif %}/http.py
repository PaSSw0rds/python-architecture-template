from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from {{ package_name }}.bootstrap import Application, {% if persistence == 'sqlalchemy' %}open_application{% else %}build_application{% endif %}
from {{ package_name }}.modules.task.presentation.handlers import CreateTaskHandler
from {{ package_name }}.modules.task.presentation.http import create_router


def create_app() -> FastAPI:
    application: Application | None = None

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
        nonlocal application
{%- if persistence == 'sqlalchemy' %}
        async with open_application() as opened:
            application = opened
            try:
                yield
            finally:
                application = None
{%- else %}
        application = build_application()
        try:
            yield
        finally:
            application = None
{%- endif %}

    def get_handler() -> CreateTaskHandler:
        if application is None:
            raise RuntimeError("Application lifespan has not started")
        return application.create_task

    app = FastAPI(title={{ project_name | tojson }}, lifespan=lifespan)
    static = Path(__file__).parent / "static"
    app.mount("/static", StaticFiles(directory=static), name="static")
    app.include_router(create_router(get_handler))

    @app.get("/", include_in_schema=False)
    async def index() -> FileResponse:
        return FileResponse(static / "index.html")

    @app.get("/api/hello")
    async def hello() -> dict[str, str]:
        return {"message": "Hello, world!"}

    return app
