class TaskAlreadyExistsError(Exception):
    """The workspace already contains a task with the same title."""


class InvalidTaskInputError(ValueError):
    """Input violates the Task creation contract."""


class InvalidTaskTitleError(InvalidTaskInputError):
    """The title violates a task invariant."""
