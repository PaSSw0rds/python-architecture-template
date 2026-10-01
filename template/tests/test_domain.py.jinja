from __future__ import annotations

import pytest

from {{ package_name }}.modules.task.domain.models import InvalidTaskTitle, TaskTitle


def test_task_title_normalizes_whitespace() -> None:
    assert TaskTitle("  Review   design ").value == "Review design"


def test_task_title_rejects_empty_value() -> None:
    with pytest.raises(InvalidTaskTitle):
        TaskTitle("   ")


def test_task_title_rejects_value_longer_than_100_characters() -> None:
    with pytest.raises(InvalidTaskTitle):
        TaskTitle("x" * 101)

    assert len(TaskTitle("x" * 100).value) == 100


def test_task_title_uses_case_insensitive_normalized_conflict_key() -> None:
    assert (
        TaskTitle("Review Design").uniqueness_key() == TaskTitle("review design").uniqueness_key()
    )
