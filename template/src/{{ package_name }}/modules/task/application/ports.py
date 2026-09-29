from __future__ import annotations

from datetime import datetime
from typing import Protocol

from {{ package_name }}.modules.task.domain.models import Task


class TaskTitleNotAvailableError(Exception):
    """Atomic create rejected a title uniqueness key."""


class TaskRepository(Protocol):
    async def create_if_title_available(self, task: Task, uniqueness_key: str) -> None:
        """Atomically reserve the workspace/key pair and persist the task.

        Raise TaskTitleNotAvailableError when the pair is already reserved. An
        implementation must not split this contract into an unlocked check and save.
        """
        ...


class Clock(Protocol):
    def now(self) -> datetime: ...
