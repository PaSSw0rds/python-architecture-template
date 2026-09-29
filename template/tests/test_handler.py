from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import pytest

from {{ package_name }}.modules.task.application.create_task import CreateTaskService
from {{ package_name }}.modules.task.domain.models import Task
from {{ package_name }}.modules.task.infrastructure.repositories import InMemoryTaskRepository
from {{ package_name }}.modules.task.presentation.handlers import (
    CreateTaskHandler,
    CreateTaskResponse,
    current_request_id,
)


class FixedClock:
    def now(self) -> datetime:
        return datetime(2026, 1, 2, tzinfo=UTC)


class BlockingRepository:
    def __init__(self) -> None:
        self.started = asyncio.Event()

    async def create_if_title_available(self, task: Task, uniqueness_key: str) -> None:
        del task, uniqueness_key
        self.started.set()
        await asyncio.Future[None]()


class ExplodingRepository:
    async def create_if_title_available(self, task: Task, uniqueness_key: str) -> None:
        del task, uniqueness_key
        raise RuntimeError("storage unavailable")


def handler_for(
    repository: InMemoryTaskRepository | BlockingRepository | ExplodingRepository,
) -> CreateTaskHandler:
    service = CreateTaskService(repository, FixedClock())
    return CreateTaskHandler(service)


@pytest.mark.asyncio
async def test_handler_maps_created_and_conflict_responses() -> None:
    handler = handler_for(InMemoryTaskRepository())
    payload = {"workspace_id": "workspace-1", "title": "Review design"}

    created = await handler.handle(payload, "request-1")
    conflict = await handler.handle(payload, "request-2")

    assert created.status == "created"
    assert created.task is not None
    assert created.task.title == "Review design"
    assert conflict == CreateTaskResponse(status="conflict", request_id="request-2")
    assert current_request_id() is None


@pytest.mark.asyncio
async def test_handler_maps_invalid_title_to_response() -> None:
    handler = handler_for(InMemoryTaskRepository())

    invalid = await handler.handle(
        {"workspace_id": "workspace-1", "title": "   "},
        "request-invalid",
    )

    assert invalid == CreateTaskResponse(
        status="invalid",
        request_id="request-invalid",
        detail="Task title must not be empty",
    )
    assert current_request_id() is None


@pytest.mark.asyncio
async def test_missing_payload_field_raises_and_restores_context() -> None:
    handler = handler_for(InMemoryTaskRepository())

    with pytest.raises(KeyError, match="title"):
        await handler.handle({"workspace_id": "workspace-1"}, "request-missing")

    assert current_request_id() is None


@pytest.mark.asyncio
async def test_context_is_restored_after_cancellation() -> None:
    repository = BlockingRepository()
    handler = handler_for(repository)
    current_task = asyncio.current_task()
    assert current_task is not None

    async def cancel_handler() -> None:
        await repository.started.wait()
        current_task.cancel()

    canceller = asyncio.create_task(cancel_handler())

    with pytest.raises(asyncio.CancelledError):
        await handler.handle(
            {"workspace_id": "workspace-1", "title": "Title"},
            "cancelled-request",
        )
    await canceller
    assert current_request_id() is None


@pytest.mark.asyncio
async def test_context_is_restored_after_error() -> None:
    handler = handler_for(ExplodingRepository())

    with pytest.raises(RuntimeError, match="storage unavailable"):
        await handler.handle(
            {"workspace_id": "workspace-1", "title": "Title"},
            "failed-request",
        )

    assert current_request_id() is None
