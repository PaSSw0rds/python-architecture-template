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

## 1.4.0 CI failure and 1.4.1 correction

Date: 2026-10-01. The earlier local acceptance remains a historical result, not
evidence that Linux CI passed. [CI run 36755468533, attempt 1](https://github.com/PaSSw0rds/python-architecture-template/actions/runs/36755468533/attempts/1)
at commit `c0dadb5` failed with **5 failed, 87 passed** on Linux/Python 3.12.
All five failures came from SQLAlchemy generated checks, including fresh copies
and v1.3.0 upgrades. Go Task returned 201 (command execution error); the nested
pytest output reported one failing test but truncated its assertion. The release
workflow skipped tagging, so v1.4.0 was not published. Preserve that failed run.

The original failing assertion was not reproduced in macOS/Python 3.12 or the
Linux ARM64/Python 3.12 container. Investigation did reproduce a cancellation
contract defect deterministically: cancelling a repository call during Session
close returned before close completed. SQLAlchemy's shielded background cleanup
does not by itself make the caller wait. The existing cancellation test's fixed
10 ms delay also depended on scheduling. This defect is consistent with the CI
symptoms, but the truncated original log does not prove it was their sole cause.

The 1.4.1 correction joins Session cleanup before propagating cancellation,
including repeated cancellation. A controlled close barrier regression failed
against the old implementation and passed after the correction. The existing
pool test now checks immediately after cancellation returns, without a sleep.
The integration runner prints complete failed-command output before raising, so
future CI failures retain the nested assertion instead of only the outer 201.

The first local correction check failed Ruff's SIM117 rule; the generated-project
check also caught the deprecated AsyncIterator annotation on asynccontextmanager.
Both were corrected. The corrected SQLAlchemy project passed Ruff, strict Pyright,
38 tests and 11 import contracts on Python 3.12.13. Its Linux ARM64/Python 3.12.12
container also passed all 38 tests. These are local validations, not remote CI.

Final 1.4.1 working-tree `UV_PYTHON=3.12 task check`: **92 passed in 284.86s**,
including all four fresh-copy choices and twelve immutable-v1.3.0 upgrade cases.

An original-commit rerun (attempt 2) was requested for comparison, then cancelled
after recognizing that a successful main-branch rerun would automatically publish
the known-defective v1.4.0 candidate. It is not diagnostic evidence. Attempt 1
remains the original failure record; no conclusion about flakiness is established.
