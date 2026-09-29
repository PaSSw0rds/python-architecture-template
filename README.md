# python-architecture-template

A Copier template for framework-agnostic, async-first Python services using Clean Architecture and Ports & Adapters.

## Create a project

The template runs `uv lock` after rendering, so Copier must be allowed to run trusted template tasks:

```bash
uv tool run copier copy --trust --vcs-ref v1.0.0 \
  https://example.com/your-org/python-architecture-template.git my-service
cd my-service
task setup
task check
```

`--trust` permits commands declared by the template author to execute on your machine. Review the template source, the selected Git tag, and `copier.yml` before trusting it. Never use `--trust` with an unknown or mutable template source.

## Update a project

Commit or stash local changes, then update to a reviewed template release:

```bash
uv tool run copier update --trust --vcs-ref vNEXT
task check
```

The update task regenerates `uv.lock`. The check script rejects unresolved Git entries and conflict markers before running validation; resolve every conflict rather than treating a partially merged update as successful.

Current template version: 1.0.0. This is the first supported release baseline;
pre-release `v0.x` history is not an update source. Create projects from the
immutable `v1.0.0` tag after it is published. `vNEXT` means the next reviewed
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

The integration suite renders projects with non-default names, runs all generated-project checks, proves invalid imports and undeclared top-level modules fail, and exercises a Git-backed Copier upgrade.

Run `task --list` to see the public maintenance commands and their descriptions.
Go Task is a development prerequisite; it is not a generated-project runtime dependency.
