from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


class InvalidTaskTitle(ValueError):
    """Raised when a task title violates domain invariants."""


@dataclass(frozen=True, slots=True)
class TaskTitle:
    value: str

    def __post_init__(self) -> None:
        normalized = " ".join(self.value.split())
        if not normalized:
            raise InvalidTaskTitle("Task title must not be empty")
        if len(normalized) > 100:
            raise InvalidTaskTitle("Task title must not exceed 100 characters")
        object.__setattr__(self, "value", normalized)


@dataclass(frozen=True, slots=True)
class Task:
    id: UUID
    workspace_id: str
    title: TaskTitle
    created_at: datetime
