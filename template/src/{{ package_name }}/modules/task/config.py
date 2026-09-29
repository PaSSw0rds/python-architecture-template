"""Settings owned by the Task module.

Bootstrap loads these values and injects them. Task Domain and Application never
import this module; they receive plain values through constructors.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class TaskConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] | None = None
    """Overrides the global log level for Task loggers when set."""
