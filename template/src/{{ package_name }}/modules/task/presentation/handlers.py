from __future__ import annotations

import logging
from collections.abc import Mapping
from contextvars import ContextVar

from pydantic import ValidationError

from {{ package_name }}.modules.task.application.create_task import CreateTaskService
from {{ package_name }}.modules.task.application.dto import CreateTaskCommand
from {{ package_name }}.modules.task.application.errors import (
    InvalidTaskTitleError,
    TaskAlreadyExistsError,
)

from .schemas import CreatedTaskView, CreateTaskRequest, CreateTaskResponse

_logger = logging.getLogger(__name__)
_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)


def current_request_id() -> str | None:
    return _request_id.get()


def _describe(error: ValidationError) -> str:
    return "; ".join(
        f"{'.'.join(str(part) for part in issue['loc']) or 'payload'}: {issue['msg']}"
        for issue in error.errors()
    )


class CreateTaskHandler:
    def __init__(self, service: CreateTaskService) -> None:
        self._service = service

    async def handle(self, payload: Mapping[str, object], request_id: str) -> CreateTaskResponse:
        """Map one CreateTask request to a caller-facing response.

        A payload that fails ``CreateTaskRequest`` validation, including a
        missing field, returns status ``invalid``. The request ContextVar is
        reset on every exit path, including errors and cancellation.
        """
        token = _request_id.set(request_id)
        try:
            response = await self._handle(payload, request_id)
            _logger.info("CreateTask request %s finished: %s", request_id, response.status)
            return response
        finally:
            _request_id.reset(token)

    async def _handle(self, payload: Mapping[str, object], request_id: str) -> CreateTaskResponse:
        try:
            request = CreateTaskRequest.model_validate(payload)
        except ValidationError as error:
            return CreateTaskResponse(
                status="invalid", request_id=request_id, detail=_describe(error)
            )
        command = CreateTaskCommand(workspace_id=request.workspace_id, title=request.title)
        try:
            created = await self._service.execute(command)
        except InvalidTaskTitleError as error:
            return CreateTaskResponse(status="invalid", request_id=request_id, detail=str(error))
        except TaskAlreadyExistsError:
            return CreateTaskResponse(status="conflict", request_id=request_id)
        return CreateTaskResponse(
            status="created",
            request_id=request_id,
            task=CreatedTaskView.model_validate(created),
        )
