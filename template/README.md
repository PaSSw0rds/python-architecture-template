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
- `shared`: a deliberately small, domain-neutral Shared Kernel; it is not a utilities directory.
- `bootstrap.py`: the sole composition root.

A business module creates only the layers it actually needs. See `docs/architecture.md` and `AGENTS.md` before adding behavior or shared code.

Run `task --list` to see the available project commands. Go Task is development
tooling and is not required by the application at runtime. For troubleshooting,
`task check` delegates to `uv run python scripts/check.py`, which is the single
complete quality-check workflow.
