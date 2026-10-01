from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from ..application.create_task import CreateTask
from ..presentation.controllers import create_router as create_page_router
from ..presentation.task_controller import create_router as create_task_router


def create_app(
    lifespan: Callable[[FastAPI], AbstractAsyncContextManager[None]],
    get_use_case: Callable[[], CreateTask],
) -> FastAPI:
    app = FastAPI(title={{ project_name | tojson }}, lifespan=lifespan)
    static = Path(__file__).parent.parent / "presentation/static"
    app.mount("/static", StaticFiles(directory=static), name="static")
    app.include_router(create_page_router())
    app.include_router(create_task_router(get_use_case))
    return app
