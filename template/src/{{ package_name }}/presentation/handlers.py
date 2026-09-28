from __future__ import annotations

from contextvars import ContextVar
from dataclasses import asdict

from {{ package_name }}.application.dto import CreateTaskCommand
from {{ package_name }}.application.errors import TaskAlreadyExistsError
from {{ package_name }}.application.services import CreateTaskService

_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)


def current_request_id() -> str | None:
    return _request_id.get()


class CreateTaskHandler:
    def __init__(self, service: CreateTaskService) -> None:
        self._service = service

    async def handle(self, payload: dict[str, str], request_id: str) -> dict[str, object]:
        token = _request_id.set(request_id)
        try:
            command = CreateTaskCommand(
                workspace_id=payload["workspace_id"],
                title=payload["title"],
            )
            try:
                created = await self._service.execute(command)
            except TaskAlreadyExistsError:
                return {"status": "conflict", "request_id": request_id}
            return {"status": "created", "task": asdict(created), "request_id": request_id}
        finally:
            _request_id.reset(token)
