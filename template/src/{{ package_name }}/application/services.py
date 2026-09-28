from __future__ import annotations

from uuid import uuid4

from {{ package_name }}.domain.models import Task, TaskTitle
from {{ package_name }}.domain.services import TaskTitleConflictService

from .dto import CreatedTask, CreateTaskCommand
from .errors import TaskAlreadyExistsError
from .ports import Clock, TaskRepository, TaskTitleNotAvailableError


class CreateTaskService:
    def __init__(
        self,
        repository: TaskRepository,
        clock: Clock,
        title_conflicts: TaskTitleConflictService,
    ) -> None:
        self._repository = repository
        self._clock = clock
        self._title_conflicts = title_conflicts

    async def execute(self, command: CreateTaskCommand) -> CreatedTask:
        title = TaskTitle(command.title)
        task = Task(
            id=uuid4(),
            workspace_id=command.workspace_id,
            title=title,
            created_at=self._clock.now(),
        )
        key = self._title_conflicts.uniqueness_key(title)
        try:
            await self._repository.create_if_title_available(task, key)
        except TaskTitleNotAvailableError as error:
            raise TaskAlreadyExistsError(command.title) from error
        return CreatedTask(
            id=str(task.id),
            workspace_id=task.workspace_id,
            title=task.title.value,
            created_at=task.created_at,
        )
