from __future__ import annotations

import logging
from collections.abc import Callable
from contextvars import ContextVar
from uuid import uuid4

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from ..application.create_task import CreateTask
from .schemas import CreatedTaskView, CreateTaskRequest, CreateTaskResponse

_logger = logging.getLogger(__name__)
_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)


def current_request_id() -> str | None:
    return _request_id.get()


def create_router(get_use_case: Callable[[], CreateTask]) -> APIRouter:
    router = APIRouter(prefix="/api/tasks", tags=["tasks"])

    @router.post(
        "",
        status_code=201,
        response_model=CreateTaskResponse,
        responses={
            409: {"model": CreateTaskResponse, "description": "Title already exists"},
            422: {
                "description": "Invalid request structure or task title",
                "content": {
                    "application/json": {
                        "schema": {
                            "anyOf": [
                                {"$ref": "#/components/schemas/CreateTaskResponse"},
                                {
                                    "type": "object",
                                    "required": ["detail"],
                                    "properties": {
                                        "detail": {"type": "array", "items": {"type": "object"}}
                                    },
                                },
                            ]
                        }
                    }
                },
            },
        },
    )
    async def create_task(payload: CreateTaskRequest) -> JSONResponse:
        request_id = str(uuid4())
        token = _request_id.set(request_id)
        try:
            result = await get_use_case().execute(payload.workspace_id, payload.title)
            response = CreateTaskResponse(
                status=result.status,
                request_id=request_id,
                task=CreatedTaskView.model_validate(result.task) if result.task else None,
                detail=result.detail,
            )
            _logger.info("CreateTask request %s finished: %s", request_id, result.status)
            codes = {"created": 201, "conflict": 409, "invalid": 422}
            return JSONResponse(
                status_code=codes[result.status], content=response.model_dump(mode="json")
            )
        finally:
            _request_id.reset(token)

    return router
