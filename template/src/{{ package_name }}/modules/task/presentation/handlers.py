from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass
from typing import Literal

from {{ package_name }}.modules.task.application.create_task import CreateTaskService
from {{ package_name }}.modules.task.application.dto import CreatedTask, CreateTaskCommand
from {{ package_name }}.modules.task.application.errors import (
    InvalidTaskTitleError,
    TaskAlreadyExistsError,
)

_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)


def current_request_id() -> str | None:
    return _request_id.get()


@dataclass(frozen=True, slots=True)
class CreateTaskResponse:
    """Caller-facing result of one CreateTask request."""

    status: Literal["created", "conflict", "invalid"]
    request_id: str
    task: CreatedTask | None = None
    detail: str | None = None


class CreateTaskHandler:
    def __init__(self, service: CreateTaskService) -> None:
        self._service = service

    async def handle(self, payload: dict[str, str], request_id: str) -> CreateTaskResponse:
        """Map one CreateTask request to a caller-facing response.

        ``payload`` must contain ``workspace_id`` and ``title``. A missing key
        raises KeyError. That is a caller-contract failure, not a response
        status. The request ContextVar is reset before the exception propagates.
        """
        token = _request_id.set(request_id)
        try:
            command = CreateTaskCommand(
                workspace_id=payload["workspace_id"],
                title=payload["title"],
            )
            try:
                created = await self._service.execute(command)
            except InvalidTaskTitleError as error:
                return CreateTaskResponse(
                    status="invalid",
                    request_id=request_id,
                    detail=str(error),
                )
            except TaskAlreadyExistsError:
                return CreateTaskResponse(status="conflict", request_id=request_id)
            return CreateTaskResponse(status="created", request_id=request_id, task=created)
        finally:
            _request_id.reset(token)
