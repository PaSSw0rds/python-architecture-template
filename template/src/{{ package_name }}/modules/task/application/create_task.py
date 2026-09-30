from __future__ import annotations

from uuid import uuid4

from {{ package_name }}.modules.task.domain.models import InvalidTaskTitle, Task, TaskTitle

from .dto import CreatedTask, CreateTaskCommand
from .errors import InvalidTaskInputError, InvalidTaskTitleError, TaskAlreadyExistsError
from .ports import Clock, TaskRepository, TaskTitleNotAvailableError


class CreateTaskHandler:
    def __init__(
        self,
        repository: TaskRepository,
        clock: Clock,
    ) -> None:
        self._repository = repository
        self._clock = clock

    async def handle(self, command: CreateTaskCommand) -> CreatedTask:
        if not 1 <= len(command.workspace_id) <= 64:
            raise InvalidTaskInputError("Workspace ID must contain 1 to 64 characters")
        try:
            title = TaskTitle(command.title)
        except InvalidTaskTitle as error:
            raise InvalidTaskTitleError(str(error)) from error
        task = Task(
            id=uuid4(),
            workspace_id=command.workspace_id,
            title=title,
            created_at=self._clock.now(),
        )
        key = title.uniqueness_key()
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
