from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import pytest

from {{ package_name }}.application.dto import CreateTaskCommand
from {{ package_name }}.application.errors import TaskAlreadyExistsError
from {{ package_name }}.application.ports import TaskTitleNotAvailableError
from {{ package_name }}.application.services import CreateTaskService
from {{ package_name }}.domain.models import Task
from {{ package_name }}.domain.services import TaskTitleConflictService
from {{ package_name }}.infrastructure.repositories import InMemoryTaskRepository


class FixedClock:
    def now(self) -> datetime:
        return datetime(2026, 1, 2, tzinfo=UTC)


class FailingRepository:
    async def create_if_title_available(self, task: Task, uniqueness_key: str) -> None:
        del task, uniqueness_key
        raise RuntimeError("storage unavailable")


def make_service(repository: InMemoryTaskRepository | FailingRepository) -> CreateTaskService:
    return CreateTaskService(repository, FixedClock(), TaskTitleConflictService())


@pytest.mark.asyncio
async def test_create_task_returns_application_dto() -> None:
    repository = InMemoryTaskRepository()
    result = await make_service(repository).execute(
        CreateTaskCommand("workspace-1", "Review design")
    )

    assert result.workspace_id == "workspace-1"
    assert result.title == "Review design"
    assert len(await repository.list_tasks()) == 1


@pytest.mark.asyncio
async def test_atomic_create_reports_conflict() -> None:
    repository = InMemoryTaskRepository()
    service = make_service(repository)
    await service.execute(CreateTaskCommand("workspace-1", "Review design"))

    with pytest.raises(TaskAlreadyExistsError):
        await service.execute(CreateTaskCommand("workspace-1", "review DESIGN"))


@pytest.mark.asyncio
async def test_concurrent_create_has_exactly_one_winner() -> None:
    repository = InMemoryTaskRepository()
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
async def test_repository_port_exception_is_specific() -> None:
    repository = InMemoryTaskRepository()
    task_service = make_service(repository)
    await task_service.execute(CreateTaskCommand("workspace-1", "Title"))

    with pytest.raises(TaskTitleNotAvailableError):
        first = (await repository.list_tasks())[0]
        await repository.create_if_title_available(first, "title")
