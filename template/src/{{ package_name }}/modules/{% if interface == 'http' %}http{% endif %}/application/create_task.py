from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from {{ package_name }}.modules.task.application import (
    CreatedTask,
    CreateTaskCommand,
    CreateTaskHandler,
    InvalidTaskInputError,
    TaskAlreadyExistsError,
)


@dataclass(frozen=True, slots=True)
class CreateTaskResult:
    status: Literal["created", "conflict", "invalid"]
    task: CreatedTask | None = None
    detail: str | None = None


class CreateTask:
    def __init__(self, handler: CreateTaskHandler) -> None:
        self._handler = handler

    async def execute(self, workspace_id: str, title: str) -> CreateTaskResult:
        try:
            task = await self._handler.handle(CreateTaskCommand(workspace_id, title))
        except InvalidTaskInputError as error:
            return CreateTaskResult(status="invalid", detail=str(error))
        except TaskAlreadyExistsError:
            return CreateTaskResult(status="conflict")
        return CreateTaskResult(status="created", task=task)
