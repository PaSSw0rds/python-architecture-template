from __future__ import annotations

import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from {{ package_name }}.bootstrap import AppSettings, {% if persistence == 'sqlalchemy' %}task_database_url, {% endif %}task_log_level
from {{ package_name }}.modules.task.config import TaskConfig

PREFIX = "{{ package_name | upper }}_"
{%- if persistence == 'sqlalchemy' %}
DATABASE_URL = "postgresql+asyncpg://app:s3cret@db.example.invalid/app"
{%- endif %}


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name in list(os.environ):
        if name.startswith(PREFIX):
            monkeypatch.delenv(name)
    monkeypatch.chdir(tmp_path)
{%- if persistence == 'sqlalchemy' %}
    monkeypatch.setenv(f"{PREFIX}DATABASE__URL", DATABASE_URL)
{%- endif %}


def load() -> AppSettings:
    return AppSettings(){% if persistence == 'sqlalchemy' %}  # pyright: ignore[reportCallIssue]{% endif %}


def test_defaults_apply_without_configuration() -> None:
    settings = load()

    assert settings.environment == "development"
    assert settings.log_level == "INFO"
    assert settings.task == TaskConfig()


def test_global_fields_are_flat_and_module_fields_are_nested(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(f"{PREFIX}ENVIRONMENT", "production")
    monkeypatch.setenv(f"{PREFIX}LOG_LEVEL", "WARNING")
    monkeypatch.setenv(f"{PREFIX}TASK__LOG_LEVEL", "DEBUG")

    settings = load()

    assert settings.environment == "production"
    assert settings.log_level == "WARNING"
    assert settings.task.log_level == "DEBUG"


def test_environment_overrides_dotenv_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(
        f"{PREFIX}LOG_LEVEL=ERROR\n{PREFIX}ENVIRONMENT=test\n", encoding="utf-8"
    )
    monkeypatch.setenv(f"{PREFIX}LOG_LEVEL", "DEBUG")

    settings = load()

    assert settings.environment == "test"
    assert settings.log_level == "DEBUG"


def test_module_log_level_overrides_global_only_when_set() -> None:
    values: dict[str, object] = {"log_level": "ERROR"}
{%- if persistence == 'sqlalchemy' %}
    values["database"] = {"url": DATABASE_URL}
{%- endif %}
    inherited = AppSettings.model_validate(values)
    overridden = inherited.model_copy(update={"task": TaskConfig(log_level="DEBUG")})

    assert task_log_level(inherited) == "ERROR"
    assert task_log_level(overridden) == "DEBUG"


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("ENVIRONMENT", "staging"),
        ("LOG_LEVEL", "VERBOSE"),
        ("TASK__LOG_LEVEL", "TRACE"),
        ("TASK__UNKNOWN", "1"),
    ],
)
def test_invalid_values_fail_at_startup(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str
) -> None:
    monkeypatch.setenv(f"{PREFIX}{name}", value)

    with pytest.raises(ValidationError):
        load()
{%- if persistence == 'sqlalchemy' %}


def test_database_url_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(f"{PREFIX}DATABASE__URL")

    with pytest.raises(ValidationError, match="database"):
        load()


def test_database_url_is_secret() -> None:
    settings = load()

    assert settings.database.url.get_secret_value() == DATABASE_URL
    assert "s3cret" not in repr(settings)
    assert "s3cret" not in str(settings.model_dump())


def test_task_database_url_overrides_global_only_when_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    override = "postgresql+asyncpg://task:override@db.example.invalid/task"
    inherited = load()
    monkeypatch.setenv(f"{PREFIX}TASK__DATABASE_URL", override)
    overridden = load()

    assert task_database_url(inherited).get_secret_value() == DATABASE_URL
    assert task_database_url(overridden).get_secret_value() == override
    assert overridden.database.url.get_secret_value() == DATABASE_URL
    assert "override" not in repr(overridden)
    assert "override" not in str(overridden.model_dump())


def test_schema_creation_is_rejected_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(f"{PREFIX}ENVIRONMENT", "production")
    monkeypatch.setenv(f"{PREFIX}DATABASE__CREATE_SCHEMA", "true")

    with pytest.raises(ValidationError, match="create_schema must be false in production"):
        load()
{%- endif %}
