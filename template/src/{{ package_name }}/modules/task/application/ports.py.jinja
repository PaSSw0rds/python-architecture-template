from __future__ import annotations

from datetime import datetime
from typing import Protocol

from {{ package_name }}.modules.task.domain.models import Task


class TaskTitleNotAvailableError(Exception):
    """Atomic create rejected a title uniqueness key."""


class TaskRepository(Protocol):
    async def create_if_title_available(self, task: Task, uniqueness_key: str) -> None:
        """Reserve one title in one workspace and persist the task, atomically.

        The uniqueness scope is exactly ``(task.workspace_id, uniqueness_key)``.
        ``uniqueness_key`` comes from ``TaskTitle.uniqueness_key()``. The adapter
        stores that key and does not normalize or compare the title again.
        Another workspace may store the same key.

        Success makes the reservation and the task visible together. When the
        pair is already reserved, raise TaskTitleNotAvailableError and leave
        existing tasks unchanged. Any other failure also leaves no partial
        reservation and no partial task. Do not implement this as a separate
        unlocked existence check followed by a save.

        Bootstrap creates the repository and owns its lifetime. This operation
        is process-scoped: it does not open a connection, session, or other
        resource that the caller must close.
        """
        ...


class Clock(Protocol):
    def now(self) -> datetime: ...
