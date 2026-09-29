# Verification report

Date: 2026-09-29
Repository: `python-architecture-template` working tree for v0.4.0

This file records the pre-release audit. It is not a substitute for `task check`.

## Result

The working tree was not committed, tagged, or pushed. Upgrade tests used disposable Git repositories and did not move `v0.1.0`, `v0.2.0`, `v0.2.1`, or `v0.3.0`.

Template integration suite:

```bash
uv run pytest -q
```

Result: `40 passed`.

A separate disposable template checkout tagged `v0.4.0` rendered the default project. That project has `bootstrap.py`, `modules/task`, and `shared` under `src/example_service`, and no global `application`, `domain`, `infrastructure`, or `presentation` directories. `.copier-answers.yml` records `_commit: v0.4.0` and the template checkout as `_src_path`.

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

Upgrade coverage in the integration suite includes unmodified and customized updates from `v0.2.0` and `v0.2.1` to the current template tagged `v0.4.0`, plus `v0.3.0` to `v0.4.0`. Conflicting business edits to `README.md` and `Taskfile.yml` remain in the files with conflict markers, and `scripts/check.py` fails on the unmerged paths.
