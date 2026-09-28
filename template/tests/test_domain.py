from __future__ import annotations

import pytest

from {{ package_name }}.domain.models import InvalidTaskTitle, TaskTitle
from {{ package_name }}.domain.services import TaskTitleConflictService


def test_task_title_normalizes_whitespace() -> None:
    assert TaskTitle("  Review   design ").value == "Review design"


def test_task_title_rejects_empty_value() -> None:
    with pytest.raises(InvalidTaskTitle):
        TaskTitle("   ")


def test_conflict_service_uses_case_insensitive_normalized_key() -> None:
    service = TaskTitleConflictService()

    assert service.uniqueness_key(TaskTitle("Review Design")) == service.uniqueness_key(
        TaskTitle("review design")
    )
