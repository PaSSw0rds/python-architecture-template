from __future__ import annotations

import logging
from collections.abc import Iterator
{%- if persistence == 'sqlalchemy' %}
from pathlib import Path
{%- endif %}

import pytest
{%- if persistence == 'sqlalchemy' %}
from sqlalchemy import event
from sqlalchemy.engine import Engine
{%- endif %}

from {{ package_name }}.bootstrap import AppSettings, {% if persistence == 'sqlalchemy' %}open_application{% else %}build_application{% endif %}
from {{ package_name }}.modules.task.config import TaskConfig
{%- if persistence == 'sqlalchemy' %}
from {{ package_name }}.settings import DatabaseSettings
{%- endif %}

LOGGER_NAMES = ("{{ package_name }}", "{{ package_name }}.modules.task")


@pytest.fixture(autouse=True)
def restore_logger_levels() -> Iterator[None]:
    levels = {name: logging.getLogger(name).level for name in LOGGER_NAMES}
    try:
        yield
    finally:
        for name, level in levels.items():
            logging.getLogger(name).setLevel(level)
{%- if persistence == 'sqlalchemy' %}


@pytest.fixture
def disposed_engines() -> Iterator[list[Engine]]:
    disposed: list[Engine] = []

    def record(engine: Engine) -> None:
        disposed.append(engine)

    event.listen(Engine, "engine_disposed", record)
    try:
        yield disposed
    finally:
        event.remove(Engine, "engine_disposed", record)


def settings_for(database_url: str, **overrides: object) -> AppSettings:
    return AppSettings.model_validate(
        {"database": DatabaseSettings.model_validate({"url": database_url, "create_schema": True})}
        | overrides
    )


@pytest.mark.asyncio
async def test_composed_application_runs_create_task_end_to_end(
    database_url: str, disposed_engines: list[Engine]
) -> None:
    async with open_application(settings_for(database_url)) as application:
        response = await application.create_task.handle(
            {"workspace_id": "workspace-1", "title": "Ship template"},
            "request-1",
        )
        conflict = await application.create_task.handle(
            {"workspace_id": "workspace-1", "title": "ship TEMPLATE"},
            "request-2",
        )

    assert response.status == "created"
    assert response.task is not None
    assert response.task.title == "Ship template"
    assert conflict.status == "conflict"
    assert len(disposed_engines) == 1


@pytest.mark.asyncio
async def test_engine_is_disposed_when_the_application_body_fails(
    database_url: str, disposed_engines: list[Engine]
) -> None:
    with pytest.raises(RuntimeError, match="request failed"):
        async with open_application(settings_for(database_url)):
            raise RuntimeError("request failed")

    assert len(disposed_engines) == 1


@pytest.mark.asyncio
async def test_task_database_url_override_selects_the_task_engine(tmp_path: Path) -> None:
    global_database = tmp_path / "global.db"
    task_database = tmp_path / "task.db"
    settings = settings_for(
        f"sqlite+aiosqlite:///{global_database}",
        task=TaskConfig.model_validate({"database_url": f"sqlite+aiosqlite:///{task_database}"}),
    )

    async with open_application(settings):
        pass

    assert task_database.is_file()
    assert not global_database.exists()


@pytest.mark.asyncio
async def test_bootstrap_applies_global_and_module_log_levels(database_url: str) -> None:
    settings = settings_for(database_url, log_level="WARNING", task=TaskConfig(log_level="DEBUG"))

    async with open_application(settings):
        pass

    assert logging.getLogger("{{ package_name }}").level == logging.WARNING
    assert logging.getLogger("{{ package_name }}.modules.task").level == logging.DEBUG
{%- else %}


@pytest.mark.asyncio
async def test_composed_application_runs_create_task_end_to_end() -> None:
    application = build_application(AppSettings.model_validate({}))

    response = await application.create_task.handle(
        {"workspace_id": "workspace-1", "title": "Ship template"},
        "request-1",
    )

    assert response.status == "created"
    assert response.task is not None
    assert response.task.title == "Ship template"


def test_bootstrap_applies_global_and_module_log_levels() -> None:
    settings = AppSettings.model_validate(
        {"log_level": "WARNING", "task": TaskConfig(log_level="DEBUG")}
    )

    build_application(settings)

    assert logging.getLogger("{{ package_name }}").level == logging.WARNING
    assert logging.getLogger("{{ package_name }}.modules.task").level == logging.DEBUG
{%- endif %}
