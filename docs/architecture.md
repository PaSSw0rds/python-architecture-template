# Architecture

## Dependency rule

Generated projects use Module First business ownership with controlled top-level architecture areas:

```text
bootstrap -> settings
          -> modules/<business>/config
          -> modules/<business>/presentation -> application -> domain
          -> modules/<business>/infrastructure -> application -> domain
          -> shared
```

The arrows indicate allowed dependencies, not required imports. Each business module owns its Domain, Application, Presentation, and Infrastructure code, but creates only the layers it needs. Domain depends only on its own Domain and approved foundations. Application depends on its own Domain. Presentation depends only on its own Application. Infrastructure may depend on its own Application and Domain. Bootstrap is the composition root and may import every layer. Task Infrastructure is a technical adapter; HTTP Infrastructure registers Presentation.

Import Linter enforces the package root, the declared modules and approved collaboration direction, and each module's internal layers with container-based exhaustive contracts. Additional forbidden contracts remove dependencies that broad ordering would otherwise allow, such as Presentation importing Domain directly or Shared importing a business module.

## Business modules and Shared Kernel

Business modules are independent unless an explicit public entry and direction are approved. HTTP Application calling Task Application is the declared exception. Direct imports of another module's internal Domain, Application Service, Presentation, or Infrastructure code are prohibited. A real cross-module requirement must first define interface ownership and dependency direction in an ADR; the template does not speculate with an event bus or public API framework.

`shared` is a small, domain-neutral Shared Kernel, not a miscellaneous directory. A component belongs there only when it is genuinely cross-business, has a precise responsibility, and cannot naturally belong to an existing module. Similar code in two places is not by itself evidence for sharing. Shared must never depend on a business module or its Infrastructure Adapter. Generic Utils, Helpers, Managers, Common modules, base services, universal exception hierarchies, and speculative resource wrappers are rejected.

## Service boundaries

Architecture defines boundaries, not mandatory execution paths. A use case may use only Application and Domain code; it does not have to pass through every layer. Add an abstraction because it owns a real responsibility, not because a directory exists for it.

An Application Service is named for one business use case. It may directly perform simple logic. It coordinates Domain behavior and Ports only when those collaborators are required. A Domain Service contains a specific business rule that does not naturally belong to one Entity or Value Object. Rules that do belong to an Entity or Value Object stay there. Neither service type is a generic bucket for reusable functions.

Before adding an interface, base class, Service, Manager, Helper, Port, or Adapter, answer:

1. Does it have an independent and explicit responsibility?
2. Is it required by a real business rule, technical boundary, resource lifecycle, or established reuse need?
3. Would deleting it and merging its behavior into the caller reduce maintainability?
4. Is there already a component whose responsibility matches?

If the answers do not justify separation, keep the logic with its current owner. Conversely, do not use simplicity as an excuse to put multiple domain invariants or a complex workflow into one Application Service; extract behavior when it gains a distinct owner or reason to change.

## Examples: choose the smallest honest path

### Simple addition

An `AddNumbersService` may validate its input and return `left + right` directly. There is no domain invariant, external technology, lifecycle, or independent reuse need, so an `AdditionService` Domain Service, `CalculatorPort`, and `LocalCalculatorAdapter` would only relay the call. Do not create them.

### State-constrained behavior

An order that may be cancelled only before shipment should enforce `order.cancel()` on the `Order` Entity. The state transition and invariant belong to that Entity. The Application Service coordinates the use case but must not duplicate the rule. Use a Domain Service only when a genuine rule spans multiple Domain objects and has no natural Entity or Value Object owner.

### External storage

Saving an order crosses a technical boundary. Application owns a behavior-oriented `OrderRepository` Port; Infrastructure implements it for the selected database; Bootstrap wires the implementation. The Port exists to isolate storage semantics and failures, not to make a simple use case look layered. If no external storage or service is called, no Adapter is needed.

The included `modules/task` feature is deliberately a multi-layer example, not a required blueprint for every module or feature. `TaskTitle` owns normalization, validation, and its conflict key because those rules naturally belong to the Value Object. The Repository Port exists because atomic persistence and title reservation are real external-storage concerns. Adapters must not implement that operation as a separate existence query followed by a save, which would introduce a time-of-check/time-of-use race.

## Async lifecycle

Domain code is synchronous. Application Services may be asynchronous because Ports represent I/O.

- A ContextVar stores lightweight request context only. Every `set()` token is reset in `finally`, including exceptions and cancellation.
- Use AsyncExitStack only when managing real resources that require coordinated cleanup. Place it at the scope that owns those resources. Bootstrap coordinates application-lifetime resources. It is not a ceremonial requirement.
- TaskGroup is for bounded, structurally related concurrency. Cancellation propagates. Each child acquires and closes its own database Session or Unit of Work; mutable sessions are never shared across tasks.
- Process-lived resources are opened by Bootstrap and closed during application shutdown. Request-lived resources are created within the request scope. CreateTask's repository is process-scoped and owned by Bootstrap. The use case is one atomic call and leaves no connection or session for its caller to close, so it does not use AsyncExitStack or TaskGroup. The SQLAlchemy adapter opens and closes a session inside each call; the engine it draws from is the only application-lifetime resource and is disposed by Bootstrap.

## Configuration

Configuration is part of every generated project (ADR 0004). The top-level `settings.py` holds only application-wide values (`environment`, `log_level`, and in the SQLAlchemy variant `database`). A module that needs its own values declares them in `modules/<business>/config.py`; `config` sits below Presentation and Infrastructure and above Application in the module's layer contract. Bootstrap defines the single `AppSettings(BaseSettings)` loader, applies explicit per-field module-over-global precedence, and injects plain values. In the SQLAlchemy variant, Task reuses the application-wide database URL unless its module config sets `database_url`. That override replaces only the connection URL; echo, pool, and schema-creation options stay global. Bootstrap selects the effective URL for the one engine without exposing settings to Domain or Application. Only Bootstrap imports `pydantic_settings`; business modules and Shared cannot import `settings`, and `settings` cannot import modules.

HTTP Presentation uses Pydantic v2 schemas to parse and serialize caller data. Domain and Application never import Pydantic.

## Optional persistence

The `persistence` Copier question selects `none` (default, in-memory adapter) or `sqlalchemy`. The SQLAlchemy variant replaces the in-memory adapter with a Task-owned ORM model and `SqlAlchemyTaskRepository` behind the unchanged `TaskRepository` Port. Bootstrap's `open_application` owns the engine lifetime, and tests use that adapter against SQLite. The application-wide database URL is the required default; an optional Task URL overrides only the connection URL, while the global engine options remain in effect. Every repository call uses its own session and transaction. SQLAlchemy stays in Infrastructure and Bootstrap; Import Linter forbids it in Domain, Application, and Presentation. Schema migrations (Alembic) are outside this template release.

## Template boundary

`template/` is the Copier source. Files outside it document and test the template itself. Rendered projects are standalone and contain no runtime dependency on the template repository.

## Task and HTTP module boundary

Task owns the complete creation use case. Its public entry is
`modules.task.application`: `CreateTaskHandler`, `CreateTaskCommand`, `CreatedTask`,
`InvalidTaskInputError`, `InvalidTaskTitleError`, and `TaskAlreadyExistsError`. Call
`await handler.handle(CreateTaskCommand(workspace_id, title))` to obtain `CreatedTask`.
The Handler validates workspace IDs and normalizes and validates titles through Domain, persists atomically
through its Repository Port, maps expected errors, and returns primitive fields
and a datetime. Domain entities, Value Objects and UUID objects stay inside Task.
Task has no Presentation layer or dependency on HTTP.

When HTTP is selected, dependencies follow:

```text
HTTP Controller -> HTTP Application -> Task Application public API
                                    -> Task Domain + Repository Port
Bootstrap -> HTTP Infrastructure + HTTP Application + Task Handler + adapters
```

HTTP Infrastructure builds FastAPI, registers Presentation routes, and mounts
`modules/http/presentation/static`. It receives the lifespan and dependency getter
from Bootstrap. Presentation owns structural Pydantic validation, request IDs,
ContextVar cleanup, status codes and JSON mapping. HTTP Application accepts ordinary
parameters, constructs the Task command, and maps success, conflict and invalid
input into a plain result containing the existing `CreatedTask`; it has no FastAPI,
Pydantic, status codes or filesystem paths. Homepage and Hello World stay in
Controllers because they need no application workflow.

Only HTTP Application may import Task, through `modules.task.application` public
exports. HTTP other layers cannot import Task. Imports of Task internal submodules,
including its Repository Port, are forbidden. Task cannot depend on HTTP. HTTP
Infrastructure may register its own Presentation; other dependencies point inward.
Bootstrap owns composition, environment settings and engine shutdown. The HTTP
factory is `bootstrap:create_http_app`; there is no top-level `entrypoints` area.
URL paths, JSON shape, 201/409/422 responses and page interactions are preserved.


## Process entry point

Every variant exposes `bootstrap.main()` and can run with
`python -m <package_name>.bootstrap` in its installed environment. The non-HTTP
variant has an intentional `pass` placeholder and exits without loading settings
or opening resources. The HTTP variant starts Uvicorn using the import string for
`bootstrap:create_http_app`. Module imports never start the server; the
`__main__` guard owns process startup. Composition and resource lifetime remain
in the existing application factories and lifespan.
