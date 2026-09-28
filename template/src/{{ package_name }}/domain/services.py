from __future__ import annotations

from dataclasses import dataclass

from .models import TaskTitle


@dataclass(frozen=True, slots=True)
class TaskTitleConflictService:
    """Defines when two task titles conflict within one workspace."""

    def uniqueness_key(self, title: TaskTitle) -> str:
        return title.value.casefold()
