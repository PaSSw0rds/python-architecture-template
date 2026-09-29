"""Caller-facing data boundary for Task requests and responses."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CreateTaskRequest(BaseModel):
    """Parsed CreateTask payload.

    Unknown fields and implicit type coercion are rejected. Title normalization
    and length rules belong to the Task Domain, not to this schema.
    """

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    workspace_id: str = Field(min_length=1, max_length=64)
    title: str


class CreatedTaskView(BaseModel):
    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: str
    workspace_id: str
    title: str
    created_at: datetime


class CreateTaskResponse(BaseModel):
    """Result of one CreateTask request; serialize with ``model_dump(mode="json")``."""

    model_config = ConfigDict(frozen=True)

    status: Literal["created", "conflict", "invalid"]
    request_id: str
    task: CreatedTaskView | None = None
    detail: str | None = None
