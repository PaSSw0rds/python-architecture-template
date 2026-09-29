from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime

import pytest

from {{ package_name }}.modules.task.application.create_task import CreateTaskService
from {{ package_name }}.modules.task.domain.models import Task
{%- if persistence == 'sqlalchemy' %}
from {{ package_name }}.modules.task.infrastructure.sqlalchemy_repository import (
    SqlAlchemyTaskRepository,
)
{%- else %}
from {{ package_name }}.modules.task.infrastructure.repositories import InMemoryTaskRepository
{%- endif %}
from {{ package_name }}.modules.task.presentation.handlers import (
    CreateTaskHandler,
    current_request_id,
)
from {{ package_name }}.modules.task.presentation.schemas import CreateTaskResponse
{%- if persistence == 'sqlalchemy' %}

type TaskStore = SqlAlchemyTaskRepository
{%- else %}

type TaskStore = InMemoryTaskRepository
{%- endif %}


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
    repository: TaskStore | BlockingRepository | ExplodingRepository,
) -> CreateTaskHandler:
    service = CreateTaskService(repository, FixedClock())
    return CreateTaskHandler(service)
{%- if persistence != 'sqlalchemy' %}


@pytest.fixture
def repository() -> TaskStore:
    return InMemoryTaskRepository()
{%- endif %}


@pytest.mark.asyncio
async def test_handler_maps_created_and_conflict_responses(repository: TaskStore) -> None:
    handler = handler_for(repository)
    payload = {"workspace_id": "workspace-1", "title": "Review design"}

    created = await handler.handle(payload, "request-1")
    conflict = await handler.handle(payload, "request-2")

    assert created.status == "created"
    assert created.task is not None
    assert created.task.title == "Review design"
    assert conflict == CreateTaskResponse(status="conflict", request_id="request-2")
    assert current_request_id() is None


@pytest.mark.asyncio
async def test_handler_maps_invalid_title_to_response(repository: TaskStore) -> None:
    handler = handler_for(repository)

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
async def test_created_response_serializes_to_json_types(repository: TaskStore) -> None:
    handler = handler_for(repository)

    created = await handler.handle(
        {"workspace_id": "workspace-1", "title": "  Review   design "}, "request-json"
    )
    body = created.model_dump(mode="json")

    assert body["status"] == "created"
    assert body["task"]["title"] == "Review design"
    assert body["task"]["created_at"] == "2026-01-02T00:00:00Z"
    assert body["detail"] is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("payload", "expected_detail"),
    [
        ({"workspace_id": "workspace-1"}, "title: Field required"),
        ({"workspace_id": "", "title": "Title"}, "workspace_id: String should have at least 1"),
        ({"workspace_id": "w" * 65, "title": "Title"}, "workspace_id: String should have at most"),
        ({"workspace_id": 1, "title": "Title"}, "workspace_id: Input should be a valid string"),
        ({"workspace_id": "workspace-1", "title": "Title", "owner": "x"}, "owner: Extra inputs"),
    ],
)
async def test_invalid_payload_maps_to_invalid_response(
    repository: TaskStore, payload: dict[str, object], expected_detail: str
) -> None:
    handler = handler_for(repository)

    response = await handler.handle(payload, "request-invalid-payload")

    assert response.status == "invalid"
    assert response.detail is not None
    assert expected_detail in response.detail
    assert await repository.list_tasks() == ()
    assert current_request_id() is None


@pytest.mark.asyncio
async def test_handler_logs_outcome_with_request_id(
    repository: TaskStore, caplog: pytest.LogCaptureFixture
) -> None:
    handler = handler_for(repository)

    with caplog.at_level(logging.INFO, logger="{{ package_name }}.modules.task"):
        await handler.handle({"workspace_id": "workspace-1", "title": "Title"}, "request-log")

    assert "request-log" in caplog.text
    assert "created" in caplog.text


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
