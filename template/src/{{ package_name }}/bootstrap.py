from __future__ import annotations

import logging
{%- if persistence == 'sqlalchemy' %}
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
{%- endif %}
from dataclasses import dataclass
{%- if persistence == 'sqlalchemy' %}
from typing import Self
{%- endif %}

{% if persistence == 'sqlalchemy' -%}
from pydantic import SecretStr, model_validator
{% endif -%}
from pydantic_settings import BaseSettings, SettingsConfigDict
{%- if persistence == 'sqlalchemy' %}
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
{%- endif %}

from {{ package_name }}.modules.task.application.create_task import CreateTaskService
from {{ package_name }}.modules.task.application.ports import TaskRepository
from {{ package_name }}.modules.task.config import TaskConfig
from {{ package_name }}.modules.task.infrastructure.clock import SystemClock
{%- if persistence == 'sqlalchemy' %}
from {{ package_name }}.modules.task.infrastructure.orm import TaskOrmBase
from {{ package_name }}.modules.task.infrastructure.sqlalchemy_repository import (
    SqlAlchemyTaskRepository,
)
{%- else %}
from {{ package_name }}.modules.task.infrastructure.repositories import InMemoryTaskRepository
{%- endif %}
from {{ package_name }}.modules.task.presentation.handlers import CreateTaskHandler
from {{ package_name }}.settings import {% if persistence == 'sqlalchemy' %}DatabaseSettings, {% endif %}GlobalSettings, LogLevel

_logger = logging.getLogger(__name__)


# SettingsConfigDict extends ConfigDict; Pyright treats the TypedDict attribute as invariant.
class AppSettings(BaseSettings, GlobalSettings):  # pyright: ignore[reportIncompatibleVariableOverride]
    """The single settings loader: global fields plus one field per module config.

    Sources, highest priority first: init arguments, environment variables,
    ``.env``, defaults. Global fields are flat (``{{ package_name | upper }}_LOG_LEVEL``);
    module fields are nested (``{{ package_name | upper }}_TASK__LOG_LEVEL``).
    """

    model_config = SettingsConfigDict(
        env_prefix="{{ package_name | upper }}_",
        env_nested_delimiter="__",
        env_file=".env",
        extra="ignore",
        frozen=True,
    )

    task: TaskConfig = TaskConfig()
{%- if persistence == 'sqlalchemy' %}
    database: DatabaseSettings

    @model_validator(mode="after")
    def _schema_creation_is_not_for_production(self) -> Self:
        if self.environment == "production" and self.database.create_schema:
            raise ValueError(
                "database.create_schema must be false in production; "
                "manage the production schema with migrations"
            )
        return self
{%- endif %}


def task_log_level(settings: AppSettings) -> LogLevel:
    """A Task log level overrides the global one; otherwise the global one applies."""
    return settings.task.log_level or settings.log_level
{%- if persistence == 'sqlalchemy' %}


def task_database_url(settings: AppSettings) -> SecretStr:
    """The Task database URL overrides the application-wide URL when set."""
    return settings.task.database_url or settings.database.url
{%- endif %}


def configure_logging(settings: AppSettings) -> None:
    """Set logger levels only; the process entry point owns handlers and formatting."""
    logging.getLogger("{{ package_name }}").setLevel(settings.log_level)
    logging.getLogger("{{ package_name }}.modules.task").setLevel(task_log_level(settings))


@dataclass(frozen=True, slots=True)
class Application:
    create_task: CreateTaskHandler


def _compose(repository: TaskRepository) -> Application:
    service = CreateTaskService(repository, SystemClock())
    return Application(create_task=CreateTaskHandler(service))
{%- if persistence == 'sqlalchemy' %}


@asynccontextmanager
async def open_application(
    settings: AppSettings | None = None,
) -> AsyncGenerator[Application]:
    """Own the database engine for the application's lifetime.

    Each repository call opens and closes its own session, so concurrent
    requests never share one. The engine is disposed on exit, including when
    the body raises or is cancelled.
    """
    if settings is None:
        # Required fields such as database.url come from the environment.
        settings = AppSettings()  # pyright: ignore[reportCallIssue]
    configure_logging(settings)
    database = settings.database
    engine = create_async_engine(
        task_database_url(settings).get_secret_value(),
        echo=database.echo,
        pool_pre_ping=database.pool_pre_ping,
    )
    try:
        if database.create_schema:
            async with engine.begin() as connection:
                await connection.run_sync(TaskOrmBase.metadata.create_all)
        session_factory = async_sessionmaker(engine, expire_on_commit=False)
        application = _compose(SqlAlchemyTaskRepository(session_factory))
        _logger.info("Application opened for environment %s", settings.environment)
        yield application
    finally:
        await engine.dispose()
{%- else %}


def build_application(settings: AppSettings | None = None) -> Application:
    if settings is None:
        settings = AppSettings()
    configure_logging(settings)
    application = _compose(InMemoryTaskRepository())
    _logger.info("Application built for environment %s", settings.environment)
    return application
{%- endif %}
