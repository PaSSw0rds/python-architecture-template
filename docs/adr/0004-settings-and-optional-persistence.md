# ADR 0004: Settings baseline and optional SQLAlchemy persistence

Status: accepted for v1.1.0; amended for v1.2.0 (Task database URL override,
SQLAlchemy variant without the in-memory adapter)

## Settings are a baseline

Every generated project needs typed configuration, so Pydantic v2 and
pydantic-settings are baseline runtime dependencies, not options.

- Global settings live in the top-level `settings.py` area (`GlobalSettings`):
  only values that are genuinely application-wide, such as `environment`,
  `log_level`, and shared resources such as the database.
- A business module that needs its own settings declares them in
  `modules/<name>/config.py` as a plain Pydantic model. The module creates the
  file only when it has a real setting. `config` is a declared module layer
  below Presentation and Infrastructure and above Application, so Domain and
  Application never import it; they receive plain values through constructors.
- Bootstrap defines the single `AppSettings(BaseSettings)` loader. It inherits
  `GlobalSettings` so global variables stay flat (`<PKG>_LOG_LEVEL`) and mounts
  each module config as a nested field (`<PKG>_TASK__LOG_LEVEL`).
- Source precedence is pydantic-settings' native order: init arguments,
  environment, `.env`, defaults. Module-over-global precedence is declared per
  field in Bootstrap (for example `task_log_level` and, in the SQLAlchemy
  variant, `task_database_url`). There is no generic merge.
- There is no settings singleton and no `get_settings()`. Only Bootstrap may
  import `pydantic_settings`; Import Linter enforces this and the direction
  between `settings` and `modules`.

## Persistence is optional

`copier.yml` asks `persistence: none | sqlalchemy` with default `none`.

- `none` keeps the in-memory Task adapter only.
- `sqlalchemy` uses SQLAlchemy 2.x (`sqlalchemy[asyncio]`) and aiosqlite, a
  Task-owned declarative base and `TaskRecord` model (using `MappedAsDataclass`
  on that model only), and `SqlAlchemyTaskRepository`, which implements the
  unchanged `TaskRepository` Port. That variant does not include
  `InMemoryTaskRepository`. Its tests run the SQLAlchemy adapter against
  SQLite.
- Bootstrap owns the `AsyncEngine` through the `open_application` async context
  manager and disposes it on every exit path. The adapter opens one session and
  transaction per call; sessions are never shared across concurrent tasks.
- The application-wide `database.url` is required. Task persistence reuses it
  by default, while `task.database_url` may override only that URL. `echo`,
  `pool_pre_ping`, and `create_schema` stay on the global database settings and
  apply to the single engine. Bootstrap resolves this precedence explicitly;
  Task Domain and Application never read settings.
- Official SQLAlchemy engine, pool, session, and type-extension APIs are used
  directly. There is no BaseRepository, BaseService, DI framework, or custom
  database SDK.
- Uniqueness is enforced by a database constraint. An `IntegrityError` is
  classified by re-reading committed state in a new session rather than by
  parsing dialect-specific messages.

Conditional files use Copier's native rule that a path whose rendered name is
empty is skipped. Updating from v1.0.x fills the missing answer with the
default under `--defaults` or prompts interactively; no migration is needed.

## Not included

Alembic is not part of this release. `database.create_schema` creates tables
for development and tests only and is rejected when `environment=production`.
Production schemas should be managed by Alembic (or an equivalent migration
tool) as a separate, reviewed step.
