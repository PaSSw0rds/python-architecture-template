from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class CreateTaskCommand:
    workspace_id: str
    title: str


@dataclass(frozen=True, slots=True)
class CreatedTask:
    id: str
    workspace_id: str
    title: str
    created_at: datetime
