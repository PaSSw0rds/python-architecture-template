class TaskAlreadyExistsError(Exception):
    """The workspace already contains a task with the same title."""


class InvalidTaskTitleError(Exception):
    """The title violates a task invariant."""
