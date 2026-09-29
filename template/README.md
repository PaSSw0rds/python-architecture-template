# {{ project_name }}

{{ project_description }}

This project is generated from `python-architecture-template`. It uses Module First organization with Clean Architecture, Ports and Adapters, and framework-independent async use cases.

## Setup and validation

```bash
task setup
task check
```

The check script rejects unresolved update conflicts, then runs Ruff, Pyright, pytest, and Import Linter.

## Template updates

From a clean Git worktree, update to a reviewed immutable template tag. `.gitignore` keeps the virtual environment, tool caches, and Copier `*.rej` / `*.orig` files out of Git status, so local tooling does not make the worktree dirty:

```bash
uv tool run copier update --trust --vcs-ref vNEXT
task check
```

`--trust` allows commands declared by the template to execute locally. This template uses that permission to run `uv lock` after generation and updates. Review the template repository, selected tag, and `copier.yml` before trusting them. Never trust an unknown or mutable source. Resolve all reported Git conflicts and conflict markers before accepting an update.

## Architecture

- `modules/<business>/domain`: pure entities, values, and business rules owned by one business module.
- `modules/<business>/application`: use cases, DTOs, errors, and Protocol Ports.
- `modules/<business>/infrastructure`: concrete technical Adapters.
- `modules/<business>/presentation`: framework-independent input/output mapping.
- `modules/<business>/config.py`: settings owned by one module, created only when needed.
- `shared`: a deliberately small, domain-neutral Shared Kernel; it is not a utilities directory.
- `settings.py`: global, application-wide settings.
- `bootstrap.py`: the sole composition root and the only settings loader.

## Configuration

Settings load from `{{ package_name | upper }}_*` environment variables and an optional `.env` file. Copy `.env.example` to `.env` for local development; never commit `.env`. Global settings are flat (`{{ package_name | upper }}_ENVIRONMENT`), module settings are nested (`{{ package_name | upper }}_TASK__LOG_LEVEL`). Bootstrap resolves every module-over-global precedence rule explicitly.
{%- if persistence == 'sqlalchemy' %}

## Persistence

This project uses SQLAlchemy 2.x with `AsyncSession` and does not include an in-memory repository. The default database URL uses aiosqlite, including for tests. Open the application with `async with open_application() as application:` so the engine is disposed on exit. Set `{{ package_name | upper }}_DATABASE__URL` for the application-wide connection and optionally set `{{ package_name | upper }}_TASK__DATABASE_URL` when Task persistence needs a different database; the Task value replaces only that URL. Echo, pool, and schema-creation settings stay on the global database configuration. Install the matching async driver when changing dialects. Production schema migrations are not included; manage them with Alembic. See `docs/architecture.md`.
{%- endif %}

A business module creates only the layers it actually needs. See `docs/architecture.md` and `AGENTS.md` before adding behavior or shared code.

Run `task --list` to see the available project commands. Go Task is development
tooling and is not required by the application at runtime. For troubleshooting,
`task check` delegates to `uv run python scripts/check.py`, which is the single
complete quality-check workflow.
