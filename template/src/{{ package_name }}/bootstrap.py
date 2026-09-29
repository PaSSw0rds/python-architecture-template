from __future__ import annotations

from dataclasses import dataclass

from {{ package_name }}.modules.task.application.create_task import CreateTaskService
from {{ package_name }}.modules.task.infrastructure.clock import SystemClock
from {{ package_name }}.modules.task.infrastructure.repositories import InMemoryTaskRepository
from {{ package_name }}.modules.task.presentation.handlers import CreateTaskHandler


@dataclass(frozen=True, slots=True)
class Application:
    create_task: CreateTaskHandler


def build_application() -> Application:
    repository = InMemoryTaskRepository()
    service = CreateTaskService(repository, SystemClock())
    return Application(create_task=CreateTaskHandler(service))
