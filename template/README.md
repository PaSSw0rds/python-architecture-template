# {{ project_name }}

{{ project_description }}

This project is generated from `python-architecture-template`. It uses Clean Architecture with framework-independent async use cases.

## Setup and validation

```bash
uv sync --locked
uv run python scripts/check.py
```

The check script rejects unresolved update conflicts, then runs Ruff, Pyright, pytest, and Import Linter.

## Template updates

From a clean Git worktree, update to a reviewed immutable template tag:

```bash
uv tool run copier update --trust --vcs-ref vNEXT
uv run python scripts/check.py
```

`--trust` allows commands declared by the template to execute locally. This template uses that permission to run `uv lock` after generation and updates. Review the template repository, selected tag, and `copier.yml` before trusting them. Never trust an unknown or mutable source. Resolve all reported Git conflicts and conflict markers before accepting an update.

## Architecture

- `domain`: pure entities, values, and business rules.
- `application`: use cases, DTOs, and Ports.
- `infrastructure`: concrete technical Adapters.
- `presentation`: framework-independent input/output mapping.
- `bootstrap.py`: the sole composition root.

See `docs/architecture.md` and `AGENTS.md` before adding behavior.
