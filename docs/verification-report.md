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


## Candidate 1.4.0 acceptance

Date: 2026-10-01. Scope: uncommitted template working tree; no repository commit,
push or release was performed. Historical results above remain unchanged.

Final root `task check`: **92 passed in 318.56s**. The root run used Python 3.14.6;
generated projects retain their Python >=3.12 requirement and strict Pyright
Python 3.12 target.

The integration suite builds disposable Git-backed sources from the working tree,
including `migrations/`, rather than validating the current released tag:

- All four `interface=none|http` and `persistence=none|sqlalchemy` fresh-copy
  combinations pass their complete generated `task check`: Ruff lint/format,
  strict Pyright, pytest and Import Linter.
- Task tests cover the Application Handler's typed CreatedTask result, title
  normalization, workspace/title rejection before storage, atomic conflicts,
  repository calls and unexpected failure propagation, without web dependencies.
- HTTP Application tests call the real Task Handler and verify ordinary outcome
  mapping. Controller tests verify 201/409/422, strict request structure, JSON
  serialization, exception detail hiding and context restoration after ordinary
  responses, failures and cancellation.
- Negative import tests reject HTTP Controllers calling Task, HTTP Application
  accessing Task internals or Ports, reverse Task-to-HTTP imports, Bootstrap and
  environment dependencies, protocol/path imports in HTTP Application, and the
  existing inward-layer and exhaustive-package violations.
- Twelve immutable-v1.3.0 upgrade combinations cover stock, Domain-customized and
  retired-path-customized projects for both interface and persistence choices.
  Stock projects run their old complete checks before upgrading, so cache files
  are present. Stock and Domain-customized updates then pass complete checks and
  provenance/conflict validation. Customized retired handlers, schemas, tests,
  HTTP wiring and JavaScript are preserved byte-for-byte in
  `.template-upgrade-review/`; checks explicitly block pending manual porting.
- Both HTTP wheels contain index.html, app.js and style.css in the HTTP module.
  Isolated wheel installations serve pages, static files, docs/OpenAPI, Hello
  World and Task creation/conflict APIs. Actual Uvicorn shutdown completes.

Chrome browser acceptance was performed separately for both in-memory and SQLite
HTTP combinations. The greeting button returned Hello, world!, task creation
normalized repeated spaces, repeated submission displayed the conflict message,
and a whitespace title displayed the Task validation error. Server responses were
201, 409 and 422 respectively. Both temporary servers completed shutdown.

`git diff --check` also passed. The Python API change and retired-code review
procedure are documented in the generated README, architecture guidance and
ADR 0006. Copier's native version-gated migration and `_copier_python` mechanism
are described in the [upstream configuration reference](https://copier.readthedocs.io/en/latest/configuring/).
