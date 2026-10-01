from __future__ import annotations

import asyncio

from {{ package_name }}.modules.task.application.ports import TaskTitleNotAvailableError
from {{ package_name }}.modules.task.domain.models import Task


class InMemoryTaskRepository:
    """Process-scoped adapter owned by Bootstrap.

    Concurrent calls are atomic on one event loop. The lock is released on
    success, conflict, and cancellation. No connection or session is opened.
    ``list_tasks`` is for tests; it is not part of ``TaskRepository``.
    """

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._tasks: dict[str, Task] = {}
        self._title_index: set[tuple[str, str]] = set()

    async def create_if_title_available(self, task: Task, uniqueness_key: str) -> None:
        index_key = (task.workspace_id, uniqueness_key)
        async with self._lock:
            if index_key in self._title_index:
                raise TaskTitleNotAvailableError(task.title.value)
            self._title_index.add(index_key)
            try:
                self._tasks[str(task.id)] = task
            except Exception:
                self._title_index.discard(index_key)
                raise

    async def list_tasks(self) -> tuple[Task, ...]:
        async with self._lock:
            return tuple(self._tasks.values())
