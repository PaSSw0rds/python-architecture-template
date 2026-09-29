from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import pytest

from {{ package_name }}.modules.task.application.create_task import CreateTaskService
from {{ package_name }}.modules.task.application.dto import CreateTaskCommand
from {{ package_name }}.modules.task.application.errors import (
    InvalidTaskTitleError,
    TaskAlreadyExistsError,
)
from {{ package_name }}.modules.task.application.ports import TaskTitleNotAvailableError
from {{ package_name }}.modules.task.domain.models import Task
{%- if persistence == 'sqlalchemy' %}
from {{ package_name }}.modules.task.infrastructure.sqlalchemy_repository import (
    SqlAlchemyTaskRepository,
)

type TaskStore = SqlAlchemyTaskRepository
{%- else %}
from {{ package_name }}.modules.task.infrastructure.repositories import InMemoryTaskRepository

type TaskStore = InMemoryTaskRepository
{%- endif %}


class FixedClock:
    def now(self) -> datetime:
        return datetime(2026, 1, 2, tzinfo=UTC)


class FailingRepository:
    async def create_if_title_available(self, task: Task, uniqueness_key: str) -> None:
        del task, uniqueness_key
        raise RuntimeError("storage unavailable")


def make_service(repository: TaskStore | FailingRepository) -> CreateTaskService:
    return CreateTaskService(repository, FixedClock())
{%- if persistence != 'sqlalchemy' %}


@pytest.fixture
def repository() -> TaskStore:
    return InMemoryTaskRepository()
{%- endif %}


@pytest.mark.asyncio
async def test_create_task_returns_application_dto(repository: TaskStore) -> None:
    result = await make_service(repository).execute(
        CreateTaskCommand("workspace-1", "Review design")
    )

    assert result.workspace_id == "workspace-1"
    assert result.title == "Review design"
    assert len(await repository.list_tasks()) == 1


@pytest.mark.asyncio
async def test_invalid_title_is_rejected_before_storage(repository: TaskStore) -> None:
    with pytest.raises(InvalidTaskTitleError, match="must not be empty"):
        await make_service(repository).execute(CreateTaskCommand("workspace-1", "   "))

    assert await repository.list_tasks() == ()


@pytest.mark.asyncio
async def test_same_title_is_allowed_in_another_workspace(repository: TaskStore) -> None:
    service = make_service(repository)
    await service.execute(CreateTaskCommand("workspace-1", "Review design"))

    created = await service.execute(CreateTaskCommand("workspace-2", "review DESIGN"))

    assert created.workspace_id == "workspace-2"
    assert len(await repository.list_tasks()) == 2


@pytest.mark.asyncio
async def test_atomic_create_reports_conflict(repository: TaskStore) -> None:
    service = make_service(repository)
    await service.execute(CreateTaskCommand("workspace-1", "Review design"))

    with pytest.raises(TaskAlreadyExistsError):
        await service.execute(CreateTaskCommand("workspace-1", "review DESIGN"))


@pytest.mark.asyncio
async def test_concurrent_create_has_exactly_one_winner(repository: TaskStore) -> None:
    service = make_service(repository)

    async def attempt() -> bool:
        try:
            await service.execute(CreateTaskCommand("workspace-1", "Same title"))
        except TaskAlreadyExistsError:
            return False
        return True

    results = await asyncio.gather(*(attempt() for _ in range(20)))

    assert results.count(True) == 1
    assert len(await repository.list_tasks()) == 1


@pytest.mark.asyncio
async def test_unexpected_repository_failure_propagates() -> None:
    with pytest.raises(RuntimeError, match="storage unavailable"):
        await make_service(FailingRepository()).execute(CreateTaskCommand("workspace-1", "Title"))


@pytest.mark.asyncio
async def test_repository_port_exception_is_specific(repository: TaskStore) -> None:
    task_service = make_service(repository)
    await task_service.execute(CreateTaskCommand("workspace-1", "Title"))

    with pytest.raises(TaskTitleNotAvailableError):
        first = (await repository.list_tasks())[0]
        await repository.create_if_title_available(first, "title")
