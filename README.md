# python-architecture-template

A Copier template for framework-agnostic, async-first Python services using Clean Architecture and Ports & Adapters.

## Create a project

The template runs `uv lock` after rendering, so Copier must be allowed to run trusted template tasks:

```bash
uv tool run copier copy --trust https://github.com/PaSSw0rds/python-architecture-template.git my-service
cd my-service
task setup
task check
```

### Options

| Question | Values | Default | Effect |
|---|---|---|---|
| `interface` | `none`, `http` | `none` | `http` adds FastAPI, static frontend, Hello World and CreateTask APIs; start with `task http` |
| `persistence` | `none`, `sqlalchemy` | `none` | `sqlalchemy` replaces the in-memory adapter with an async SQLAlchemy 2.x Task repository, aiosqlite, global database settings with an optional Task URL override, and an engine owned by Bootstrap |

Every project includes typed settings (Pydantic v2 and pydantic-settings) and Pydantic request/response schemas. Pass `-d persistence=sqlalchemy` to `copier copy` or `copier update` to select the SQLAlchemy stack. Schema migrations (Alembic) are not included; see [ADR 0004](docs/adr/0004-settings-and-optional-persistence.md).

`--trust` permits commands declared by the template author to execute on your machine. Review the template source, the selected Git tag, and `copier.yml` before trusting it. Never use `--trust` with an unknown or mutable template source.

## Update a project

Commit or stash local changes, then update to a reviewed template release:

```bash
uv tool run copier update --trust --vcs-ref vNEXT
task check
```

The update task regenerates `uv.lock`. The check script rejects unresolved Git entries and conflict markers before running validation; resolve every conflict rather than treating a partially merged update as successful.

Current template version: 1.5.1. After CI succeeds on `main`, the release workflow
creates the matching immutable `v1.5.1` tag if it does not already exist. `v1.0.0`
is the first supported release baseline; pre-release `v0.x` history is not an
update source. Projects generated from `v1.0.x` update without a migration: the
`persistence` answer defaults to `none`. Projects generated from `v1.1.0` keep
their recorded answer; SQLAlchemy projects lose the in-memory adapter and gain the
optional Task database URL override. `vNEXT` means the next reviewed tag, not a
branch tip.

See [the architecture](docs/architecture.md), [maintainer guide](docs/guide-for-maintainers.md), [Copier guide](docs/copier-guide.md), and [AGENTS.md](AGENTS.md). Template-maintenance rules live in the root `AGENTS.md`. Generated projects receive their own business-development `AGENTS.md`.

## Template verification

The maintenance environment resolves its development dependencies from the public
Python package index when it runs. The repository does not commit a root `uv.lock`.
Generated projects still receive their own lock file from Copier's trusted `uv lock` task.

```bash
task setup
task check
```

The daily integration suite validates Copier configuration and rendered structure,
runs the complete generated-project check for all four `interface × persistence` combinations,
proves representative architecture violations fail, and exercises one Git-backed
base-to-next update. Release-specific compatibility checks are designed for the
actual source and target releases instead of accumulating in the daily suite.

Run `task --list` to see the public maintenance commands and their descriptions.
Go Task is a development prerequisite; it is not a generated-project runtime dependency.

## HTTP variant (1.3.0)

Pass `-d interface=http` to Copier copy or update. After setup, copy `.env.example`
to `.env` and run `task http`. The demo at http://127.0.0.1:8000/ calls Hello World
and the existing CreateTask business handler; API documentation is at `/docs`.
Existing projects default to `interface=none` when updating from v1.2.0. No path
migration is required. Static frontend and API share one origin; authentication,
admin panels, CORS, task listing, and deployment configuration are not included.

Candidate 1.4.0 makes Task Application self-contained and moves HTTP to its own module.
The Python API is `CreateTaskHandler.handle(CreateTaskCommand) -> CreatedTask`.
See [ADR 0006](docs/adr/0006-task-and-http-modules.md) for boundaries and upgrade review.

Candidate 1.4.1 waits for SQLAlchemy Session cleanup before propagating cancellation,
including repeated cancellation during cleanup. Integration failures now include
the complete generated-command output. The failed 1.4.0 CI run and subsequent
validation are recorded in [the verification report](docs/verification-report.md).


Version 1.5.0 adds a unified `bootstrap.main()` entry point and optional Docker
packaging for HTTP projects (`docker=true`). Template source uses explicit
`.jinja` suffixes; generated projects retain ordinary filenames. Upgrades from
v1.4.1 preserve business customizations and can enable Docker during update.

Version 1.5.1 extends Docker packaging to `interface=none`: the default entry point
exits successfully until extended with business behavior, and only HTTP images
expose a port and pass server arguments. The template integration suite is trimmed
to representative update and architecture cases without dropping required coverage.
