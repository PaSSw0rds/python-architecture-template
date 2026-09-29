"""Behavioral contract for TaskRepository.create_if_title_available.

Every adapter must satisfy the same cases: uniqueness is one workspace plus the
domain key, a conflict raises TaskTitleNotAvailableError, the rejected task is
not stored, and concurrent attempts on one key have exactly one winner.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Protocol
from uuid import uuid4

import pytest
{%- if persistence == 'sqlalchemy' %}
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker
{%- endif %}

from {{ package_name }}.modules.task.application.ports import (
    TaskRepository,
    TaskTitleNotAvailableError,
)
from {{ package_name }}.modules.task.domain.models import Task, TaskTitle
from {{ package_name }}.modules.task.infrastructure.repositories import InMemoryTaskRepository
{%- if persistence == 'sqlalchemy' %}
from {{ package_name }}.modules.task.infrastructure.sqlalchemy_repository import (
    SqlAlchemyTaskRepository,
)
{%- endif %}


class ContractRepository(TaskRepository, Protocol):
    async def list_tasks(self) -> tuple[Task, ...]: ...

{% if persistence == 'sqlalchemy' %}
@pytest.fixture(params=["in_memory", "sqlalchemy"])
def repository(request: pytest.FixtureRequest, engine: AsyncEngine) -> ContractRepository:
    if request.param == "in_memory":
        return InMemoryTaskRepository()
    return SqlAlchemyTaskRepository(async_sessionmaker(engine, expire_on_commit=False))
{%- else %}
@pytest.fixture(params=["in_memory"])
def repository(request: pytest.FixtureRequest) -> ContractRepository:
    assert request.param == "in_memory"
    return InMemoryTaskRepository()
{%- endif %}


def make_task(workspace_id: str, title: str) -> tuple[Task, str]:
    task_title = TaskTitle(title)
    task = Task(
        id=uuid4(),
        workspace_id=workspace_id,
        title=task_title,
        created_at=datetime(2026, 1, 2, tzinfo=UTC),
    )
    return task, task_title.uniqueness_key()


@pytest.mark.asyncio
async def test_repository_create_contract(repository: ContractRepository) -> None:
    first, key = make_task("workspace-1", "Review Design")
    await repository.create_if_title_available(first, key)

    duplicate, same_key = make_task("workspace-1", "review design")
    assert same_key == key
    with pytest.raises(TaskTitleNotAvailableError):
        await repository.create_if_title_available(duplicate, same_key)
    assert await repository.list_tasks() == (first,)

    other_workspace, other_key = make_task("workspace-2", "Review Design")
    await repository.create_if_title_available(other_workspace, other_key)
    another_title, another_key = make_task("workspace-1", "Another title")
    await repository.create_if_title_available(another_title, another_key)

    assert set(await repository.list_tasks()) == {first, other_workspace, another_title}


@pytest.mark.asyncio
async def test_concurrent_creates_of_one_key_have_exactly_one_winner(
    repository: ContractRepository,
) -> None:
    attempts = [make_task("workspace-1", "Same title") for _ in range(10)]
    outcomes: list[bool] = []

    async def attempt(task: Task, key: str) -> None:
        try:
            await repository.create_if_title_available(task, key)
        except TaskTitleNotAvailableError:
            outcomes.append(False)
        else:
            outcomes.append(True)

    async with asyncio.TaskGroup() as group:
        for task, key in attempts:
            group.create_task(attempt(task, key))

    assert outcomes.count(True) == 1
    stored = await repository.list_tasks()
    assert len(stored) == 1
    assert stored[0] in {task for task, _ in attempts}
