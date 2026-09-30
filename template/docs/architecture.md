# Architecture

Business ownership comes first. Dependencies point inward inside each module:

```text
bootstrap -> settings
          -> modules/<business>/config
          -> modules/<business>/presentation -> application -> domain
          -> modules/<business>/infrastructure -> application -> domain
          -> shared
```

Business modules are mutually independent by default. Presentation and Infrastructure inside a module are independent. Bootstrap performs all concrete wiring and is the only composition root.

Architecture defines boundaries, not mandatory execution paths. A use case uses only the layers and collaborators it needs. An Application Service may perform simple logic directly; it does not require a Domain Service, Port, Repository, or Adapter by default.

Put an invariant on the Entity or Value Object that naturally owns it. Add a Domain Service only for a real domain rule with no natural object owner, and add a Port/Adapter only for a real technical boundary. Do not create an interface, base class, Service, Manager, Helper, or Adapter merely to fill the directory structure. Equally, do not accumulate distinct invariants or complex workflows in an Application Service just to avoid an appropriate abstraction.

Before adding an abstraction, ask whether it has an independent responsibility, whether a real business rule, technical boundary, lifecycle, or reuse need requires it, whether merging it into its caller would reduce maintainability, and whether an existing component already owns the behavior.

## Examples

- **Simple addition:** `AddNumbersService` can return `left + right`. With no domain invariant or external dependency, adding `AdditionService`, a Port, or an Adapter would add indirection only.
- **State constraint:** an order that can be cancelled only before shipment should enforce the rule on the `Order` Entity. The Application Service coordinates; it does not own or duplicate the invariant.
- **External storage:** persistence belongs behind an Application-owned Repository Port and an Infrastructure Adapter so database semantics remain outside Application and Domain.

The included `modules/task` feature is a deliberately multi-layer example, not a mandatory path for every module or feature. A business module creates only the layers it needs. `TaskTitle` owns its normalization, validation, and conflict key. The Repository Port is justified by the real requirement to atomically persist and reserve that key. Adapters must never implement this as a separate existence query followed by a save. The port states the workspace-and-key scope, the conflict exception, and that a failed call leaves no partial write.

## Module boundaries

Code with a clear business owner stays in that module. One module must not import another module's Domain, Application Service, Presentation, or Infrastructure implementation. If cross-module collaboration becomes necessary, first decide interface ownership and dependency direction, then record the decision in an ADR. This template intentionally provides no event bus or public-API framework in advance of that need.

Import Linter applies three levels of control: the package root exhaustively declares `bootstrap`, `modules`, and `shared`; `modules` exhaustively declares each mutually independent business module; and each declared business module enforces its actual internal layers. Adding a module or layer therefore requires an explicit architecture change rather than an unreviewed directory.

## Add a business module

1. Create `src/<package>/modules/<name>/` and only the layer packages that module needs.
2. In `pyproject.toml`, add `<name>` to the exhaustive `modules` layers contract. Add a module-internal layers contract when that module has more than one layer.
3. If the module has its own settings, add `modules/<name>/config.py`, declare `config` in its layer contract, and mount it on `AppSettings` in `bootstrap.py`.
4. Put use-case code in that module. Add a Port and an Infrastructure Adapter only when the use case crosses a technical boundary such as storage, time, or a network service. Wire the concrete Adapter only in `bootstrap.py`.
5. Run `task architecture`, then `task check`.

Do not import another business module. Do not put the new code in `shared` unless it is domain-neutral and has no natural business owner.

## Configuration

Configuration has three places, each with one responsibility:

- `settings.py` holds global settings only: values that are genuinely application-wide, such as `environment`, `log_level`{% if persistence == 'sqlalchemy' %}, and the default `database` connection properties{% endif %}.
- `modules/<name>/config.py` holds settings owned by one module, as a plain Pydantic model. Create it only when the module has a real setting, and add `config` to that module's layer contract between `presentation | infrastructure` and `application`. Domain and Application never import it; they receive plain values through constructors.
- `bootstrap.py` defines `AppSettings(BaseSettings)`, the only loader. Global fields are flat (`{{ package_name | upper }}_LOG_LEVEL`); each module config is a nested field (`{{ package_name | upper }}_TASK__LOG_LEVEL`).

Sources apply in pydantic-settings order: init arguments, environment variables, `.env`, defaults. Module-over-global precedence is written per field in Bootstrap, as `task_log_level` does; there is no generic merge. `environment` is global only.{% if persistence == 'sqlalchemy' %} The global `database.url` is the required default, and `task.database_url` may override only that URL through `task_database_url`; `echo`, `pool_pre_ping`, and `create_schema` remain global database properties.{% endif %} Bootstrap loads settings once and injects values; there is no settings singleton, and no code outside Bootstrap imports `pydantic_settings`. Copy `.env.example` to `.env` for local work; never commit `.env`, and inject production secrets through the environment.

Presentation parses and serializes caller data with Pydantic schemas (`presentation/schemas.py`). Invalid payloads become an `invalid` response. Domain and Application stay free of Pydantic.
{%- if persistence == 'sqlalchemy' %}

## Persistence

`modules/task/infrastructure/orm.py` defines the Task-owned declarative base and `TaskRecord`; `sqlalchemy_repository.py` implements `TaskRepository` with SQLAlchemy `AsyncSession`. This variant has no in-memory repository. A new module defines its own base and metadata instead of sharing one.

- Bootstrap's `open_application` creates one `AsyncEngine` from the resolved database URL, builds an `async_sessionmaker`, and disposes the engine on exit, including errors and cancellation.
- Each repository call opens its own session and transaction and closes it before returning. Sessions are never shared across concurrent tasks. A call cancelled while its commit is in flight may still have stored the task; the write is always all-or-nothing.
- The unique constraint on `(workspace_id, title_key)` performs the atomic reservation. `IntegrityError` is classified by reading committed state in a new session.
- SQLAlchemy stays in Infrastructure and Bootstrap; Import Linter forbids it in Domain, Application, and Presentation.

The default URL uses aiosqlite so tests need no external service. `{{ package_name | upper }}_DATABASE__URL` is the application-wide default; `{{ package_name | upper }}_TASK__DATABASE_URL` optionally overrides that URL for the one engine Bootstrap opens. `echo`, `pool_pre_ping`, and `create_schema` stay on the global database settings. `TaskConfig` only declares the optional URL: Bootstrap resolves the precedence and passes the selected URL to the engine, so Domain and Application remain configuration-independent. A later module that reuses this engine follows the same URL. To use another database, install its async driver (for example `uv add asyncpg` for `postgresql+asyncpg://...`, or `aiomysql` for `mysql+aiomysql://...`). Known dialect differences: SQLite serializes writers while PostgreSQL and MySQL lock rows, so concurrency must be verified on the target database; MySQL applies a binary collation to `title_key` so the Domain key alone decides uniqueness; timestamps are stored as UTC and returned timezone-aware. Set `TEST_DATABASE_URL` to run the repository tests against a disposable external database.

`database.create_schema` creates tables for development and tests only and is rejected when `environment=production`. Manage production schemas with Alembic (or an equivalent migration tool) as a separate, reviewed step; migrations are not part of this template.
{%- endif %}

## Shared Kernel

`shared` is reserved for concrete, domain-neutral foundations that are genuinely used across business modules. Similar-looking code is not sufficient reason to extract it. Code with Task, Storage, Identity, or another business meaning stays with that module.

Do not add generic `utils`, `helpers`, `managers`, `common`, base services, universal exceptions, or speculative lifecycle wrappers. Every Shared component must have a responsibility-revealing name, must not depend on a business module or its Infrastructure Adapter, and must be documented with the reason it cannot belong to an existing module. The empty package establishes the controlled boundary; it does not justify adding abstractions before a real requirement exists.

Domain stays synchronous. ContextVar values are reset with their tokens in `finally`. CreateTask's repository is process-scoped and owned by Bootstrap. That use case is one atomic call and leaves no connection or session for its caller to close, so Bootstrap does not wrap it in AsyncExitStack or TaskGroup. TaskGroup children acquire distinct database sessions and preserve cancellation propagation. Use AsyncExitStack only when managing real resources that require coordinated cleanup. Place it at the scope that owns those resources. Bootstrap coordinates application-lifetime resources.

{% if interface == 'http' %}

## HTTP entrypoint boundary

The optional `entrypoints` area sits above Bootstrap and business modules. Its
FastAPI application factory explicitly registers Task's Presentation router and
serves package-owned static assets. Lifespan calls Bootstrap once to create the
business application, injects its existing CreateTaskHandler through a typed
getter, and releases the application on shutdown. SQLAlchemy engines remain owned
by Bootstrap. Task routes never import Bootstrap or Infrastructure. No business
composition is duplicated in the entrypoint, and no automatic module discovery
or generic controller framework is used. Domain and Application cannot depend on
FastAPI or Uvicorn. The Hello World route has no business responsibility and stays
in the entrypoint. Presentation schemas and handlers remain usable without HTTP.
{% endif %}
