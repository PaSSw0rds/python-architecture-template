# python-architecture-template

A Copier template for framework-agnostic, async-first Python services using Clean Architecture and Ports & Adapters.

## Create a project

The template runs `uv lock` after rendering, so Copier must be allowed to run trusted template tasks:

```bash
uv tool run copier copy --trust --vcs-ref v1.0.0 \
  https://example.com/your-org/python-architecture-template.git my-service
cd my-service
uv sync --locked
uv run python scripts/check.py
```

`--trust` permits commands declared by the template author to execute on your machine. Review the template source, the selected Git tag, and `copier.yml` before trusting it. Never use `--trust` with an unknown or mutable template source.

## Update a project

Commit or stash local changes, then update to a reviewed template release:

```bash
uv tool run copier update --trust --vcs-ref v1.1.0
uv run python scripts/check.py
```

The update task regenerates `uv.lock`. The check script rejects unresolved Git entries and conflict markers before running validation; resolve every conflict rather than treating a partially merged update as successful.

See [the architecture](docs/architecture.md) and [maintainer guide](docs/guide-for-maintainers.md).

## Template verification

```bash
uv sync
uv run pytest
```

The integration suite renders projects with non-default names, runs all generated-project checks, proves invalid imports and undeclared top-level modules fail, and exercises a Git-backed Copier upgrade.

