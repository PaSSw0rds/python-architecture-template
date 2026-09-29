"""Global settings shared by the whole application.

Only values that are genuinely application-wide belong here. A business module
declares its own settings in ``modules/<name>/config.py``. Bootstrap composes
both into ``AppSettings`` and is the only place that reads the environment.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel{% if persistence == 'sqlalchemy' %}, ConfigDict, SecretStr{% endif %}

type Environment = Literal["development", "test", "production"]
type LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]


class GlobalSettings(BaseModel):
    environment: Environment = "development"
    log_level: LogLevel = "INFO"
{%- if persistence == 'sqlalchemy' %}


class DatabaseSettings(BaseModel):
    """Default connection settings for the one application SQLAlchemy engine.

    ``url`` is required and selects the dialect and async driver, for example
    ``sqlite+aiosqlite:///./local.db`` or ``postgresql+asyncpg://...``.
    When the Task module sets ``database_url``, Bootstrap uses that URL
    instead. ``echo``, ``pool_pre_ping``, and ``create_schema`` still apply to
    the engine. ``create_schema`` is for local development and tests only;
    production schemas are managed by migrations.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    url: SecretStr
    echo: bool = False
    pool_pre_ping: bool = True
    create_schema: bool = False
{%- endif %}
