from __future__ import annotations

from dataclasses import dataclass

from {{ package_name }}.application.services import CreateTaskService
from {{ package_name }}.domain.services import TaskTitleConflictService
from {{ package_name }}.infrastructure.clock import SystemClock
from {{ package_name }}.infrastructure.repositories import InMemoryTaskRepository
from {{ package_name }}.presentation.handlers import CreateTaskHandler


@dataclass(frozen=True, slots=True)
class Application:
    create_task: CreateTaskHandler
    task_repository: InMemoryTaskRepository


def build_application() -> Application:
    repository = InMemoryTaskRepository()
    service = CreateTaskService(repository, SystemClock(), TaskTitleConflictService())
    return Application(create_task=CreateTaskHandler(service), task_repository=repository)
