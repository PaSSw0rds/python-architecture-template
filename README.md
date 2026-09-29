# python-architecture-template

A Copier template for framework-agnostic, async-first Python services using Clean Architecture and Ports & Adapters.

## Create a project

The template runs `uv lock` after rendering, so Copier must be allowed to run trusted template tasks:

```bash
uv tool run copier copy --trust --vcs-ref v1.0.0 \
  https://github.com/PaSSw0rds/python-architecture-template.git my-service
cd my-service
task setup
task check
```

### Options

| Question | Values | Default | Effect |
|---|---|---|---|
| `persistence` | `none`, `sqlalchemy` | `none` | `sqlalchemy` adds an async SQLAlchemy 2.x Task repository, aiosqlite, database settings, and an engine owned by Bootstrap |

Every project includes typed settings (Pydantic v2 and pydantic-settings) and Pydantic request/response schemas. Pass `-d persistence=sqlalchemy` to `copier copy` or `copier update` to select the SQLAlchemy stack. Schema migrations (Alembic) are not included; see [ADR 0004](docs/adr/0004-settings-and-optional-persistence.md).

`--trust` permits commands declared by the template author to execute on your machine. Review the template source, the selected Git tag, and `copier.yml` before trusting it. Never use `--trust` with an unknown or mutable template source.

## Update a project

Commit or stash local changes, then update to a reviewed template release:

```bash
uv tool run copier update --trust --vcs-ref vNEXT
task check
```

The update task regenerates `uv.lock`. The check script rejects unresolved Git entries and conflict markers before running validation; resolve every conflict rather than treating a partially merged update as successful.

Current template version: 1.1.0. After CI succeeds on `main`, the release workflow
creates the matching immutable `v1.1.0` tag if it does not already exist. `v1.0.0`
is the first supported release baseline; pre-release `v0.x` history is not an
update source. Projects generated from `v1.0.x` update to v1.1.0 without a migration:
the new `persistence` answer defaults to `none`. `vNEXT` means the next reviewed
tag, not a branch tip.

See [the architecture](docs/architecture.md), [maintainer guide](docs/guide-for-maintainers.md), [Copier guide](docs/copier-guide.md), and [AGENTS.md](AGENTS.md). Template-maintenance rules live in the root `AGENTS.md`. Generated projects receive their own business-development `AGENTS.md`.

## Template verification

The maintenance environment resolves its development dependencies from the public
Python package index when it runs. The repository does not commit a root `uv.lock`.
Generated projects still receive their own lock file from Copier's trusted `uv lock` task.

```bash
task setup
task check
```

The integration suite renders projects with non-default names and both `persistence` choices, runs all generated-project checks, proves invalid imports and undeclared top-level modules fail, and exercises Git-backed Copier upgrades, including real updates from the `v1.0.0` and `v1.0.1` tags. The checkout must include those tags.

Run `task --list` to see the public maintenance commands and their descriptions.
Go Task is a development prerequisite; it is not a generated-project runtime dependency.
