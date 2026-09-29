# Verification report

Date: 2026-09-29
Repository: `python-architecture-template` working tree for v1.0.0

This file records the pre-release audit. It is not a substitute for `task check`.

## Result

Version `v1.0.0` is the first supported release baseline. Pre-release `v0.x` tags
and their migration-only compatibility tests were removed.

Template integration suite:

```bash
uv run pytest -q
```

Result: `34 passed`.

A disposable Git-backed template checkout rendered the default project. That
project has `bootstrap.py`, `modules/task`, and `shared` under
`src/example_service`, and no global `application`, `domain`, `infrastructure`, or
`presentation` directories. `.copier-answers.yml` records the selected immutable
test tag and the template checkout as `_src_path`.

Commands in that generated project, all exit 0:

```bash
task --list
task setup
task lint
task typecheck
task test
task architecture
task check
```

Observed: Ruff passed, Pyright 0 errors, pytest `17 passed`, Import Linter `Contracts: 8 kept, 0 broken`. After `git add -A`, Git status did not include `.venv` or `__pycache__`.

Update coverage uses disposable local release tags and verifies that Copier keeps
committed business changes, records resolvable provenance, renders the new
template revision, rejects unresolved conflicts, and regenerates `uv.lock`.
