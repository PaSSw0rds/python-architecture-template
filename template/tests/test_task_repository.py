"""Behavioral contract for TaskRepository.create_if_title_available.

A future adapter should satisfy the same cases: uniqueness is one workspace plus
the domain key, a conflict raises TaskTitleNotAvailableError, and the rejected
task is not stored.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from {{ package_name }}.modules.task.application.ports import TaskTitleNotAvailableError
from {{ package_name }}.modules.task.domain.models import Task, TaskTitle
from {{ package_name }}.modules.task.infrastructure.repositories import InMemoryTaskRepository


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
async def test_in_memory_repository_create_contract() -> None:
    repository = InMemoryTaskRepository()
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

    assert await repository.list_tasks() == (first, other_workspace, another_title)
