from __future__ import annotations

import pytest

from {{ package_name }}.bootstrap import build_application


@pytest.mark.asyncio
async def test_composed_application_runs_create_task_end_to_end() -> None:
    application = build_application()

    response = await application.create_task.handle(
        {"workspace_id": "workspace-1", "title": "Ship template"},
        "request-1",
    )

    assert response.status == "created"
    assert response.task is not None
    assert response.task.title == "Ship template"
