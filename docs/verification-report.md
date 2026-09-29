# Verification report

Date: 2026-09-29
Repository: `python-architecture-template working tree`

## Result

The v0.3.0 template renders a Module First project with Clean Architecture and Ports and Adapters inside `modules/task`. No test was skipped. The main repository was not committed, tagged, or pushed; all Copier upgrade repositories and release tags used by tests were temporary.

A recoverable local branch, `codex/backup-v0.3.0-pre-refactor`, points to the pre-refactor `v0.2.1` commit.

## Fresh generated project

A disposable Git template repository was created from the working tree, tagged for the test, and used to render a fresh project. The generated package contains only `bootstrap.py`, `modules`, and `shared` at its controlled top level. CreateTask lives under `modules/task`; the old global `application`, `domain`, `infrastructure`, and `presentation` directories do not exist.

Commands:

```bash
uv sync --locked
uv run python scripts/check.py
```

Observed results:

- Ruff lint: passed.
- Ruff format: 26 files already formatted.
- Pyright strict: 0 errors, 0 warnings, 0 informations.
- Generated-project pytest: 11 passed.
- Import Linter: 8 kept, 0 broken.

The generated tests retain CreateTask behavior, atomic duplicate-title enforcement, the twenty-way concurrent-create single-winner assertion, repository failure propagation, framework-independent Handler mapping, ContextVar restoration, and cancellation propagation.

## Architecture rejection tests

Disposable generated-project copies proved that the following changes fail Import Linter:

- Task Domain importing Task Infrastructure;
- Task Presentation importing Task Infrastructure;
- Task importing a separately declared Storage business module;
- Shared importing Task business code;
- an undeclared package-level module.

Additional generated-project checks reject conflict markers, `*.rej` files, unresolved Git entries, and residual legacy top-level layer directories.

## Copier upgrade verification

All upgrade tests create isolated Git repositories below pytest temporary directories.

- Unmodified v0.2.0 and v0.2.1 projects update to the Module First layout without old global layer directories or unmerged files.
- A v0.2.1 project with customized `services.py`, `models.py`, and `bootstrap.py` updates cleanly, retains every business marker, passes the complete generated-project check, and has no unmerged files.
- A v0.2.1 project with additional CancelTask Application and Domain files retains those files. Because their owner cannot be inferred safely, the update/check path reports unresolved or legacy structure instead of deleting or silently classifying them.
- The existing generic Copier update test still verifies source provenance, preservation of a business-owned model change, documentation merge, relocking, and absence of unresolved state.

The v0.3.0 pre-migration performs `git mv` only for the known stock CreateTask files and rewrites their module imports before Copier's merge. A post-migration step automatically keeps an unambiguous user-only conflict side; conflicts in which both sides contain content remain explicit. The migration does not treat every old file as Task code.

## Template integration suite

Command:

```bash
uv sync --locked
uv run pytest -q
```

Result: `15 passed in 53.36s`.
