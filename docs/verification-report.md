# Verification report

Date: 2026-09-28  
Repository: `python-architecture-template working tree`

## Result

The template passed delivery acceptance. No test was skipped, and no production architecture or feature was added during verification. The current repository has no commits and no Git remote.

## Repository and generated-project boundaries

The repository root is the template product and maintenance workspace. It contains:

- `copier.yml`, which defines questions, selects `template/` as the render source, and runs the trusted `uv lock` task.
- Root `pyproject.toml` and `uv.lock`, which install Copier and pytest for testing the template itself.
- `tests/test_template.py`, which generates disposable projects and validates them from outside.
- `docs/`, ADRs, the maintainer guide, and CI configuration for template maintainers.

`template/` is the source copied into each business project. Its own `pyproject.toml` is therefore intentionally separate: after rendering, it becomes the generated project's package metadata and configures Ruff, Pyright, pytest, pytest-asyncio, Import Linter, build metadata, and development dependencies. The root `pyproject.toml` must not be copied because generated services do not need Copier or the template integration test harness.

The local `.idea/` directory is outside `template/` and is not rendered into projects.

## Copier path verification

Relevant configuration:

```yaml
_subdirectory: template
_answers_file: .copier-answers.yml
_templates_suffix: ""
_tasks:
  - command: uv lock
```

The only dynamic directory is `template/src/{{ package_name }}`. It represents the import package inside the generated project's `src/` directory, not another project root.

Command executed:

```bash
uv run copier copy --trust --defaults \
  -d project_name='Acceptance Project' \
  -d package_name='acceptance_core' \
  . "$TEMP/project"
```

Result:

- Copier exit status: `0`.
- Generated root contains `pyproject.toml`, `.copier-answers.yml`, `uv.lock`, `docs/`, `scripts/`, `tests/`, and `src/` directly.
- Package exists at `src/acceptance_core`.
- No `acceptance-project/` directory exists below the destination.
- Each explicit path assertion exited with status `0`.

The command reports a dirty local-template warning because the main repository deliberately has no commit. This does not occur when consumers use a published immutable Git tag.

## Generated-project positive verification

Commands executed in the rendered Acceptance Project:

```bash
uv sync --locked
uv run python scripts/check.py
```

Both commands exited with status `0`. The check script produced:

- Ruff lint: `All checks passed`.
- Ruff format: `23 files already formatted`.
- Pyright strict: `0 errors, 0 warnings, 0 informations`.
- pytest: `11 passed` from 11 collected tests.
- Import Linter: `5 kept, 0 broken`.

## Negative architecture verification

### Domain importing Infrastructure

A disposable copy was modified by appending this import to `domain/models.py`:

```python
from acceptance_core.infrastructure.repositories import InMemoryTaskRepository
```

Command:

```bash
uv run lint-imports
```

Expected and observed exit status: `1`.

Observed reasons:

- `All top-level modules are declared architecture layers BROKEN`.
- `Domain is independent BROKEN`.
- Diagnostic: `acceptance_core.domain.models -> acceptance_core.infrastructure.repositories`.

This proves the test observes a real broken dependency rather than merely checking configuration text.

### Undeclared top-level module

A disposable copy added `src/acceptance_core/rogue.py` without declaring it as a layer.

Command:

```bash
uv run lint-imports
```

Expected and observed exit status: `1`.

Observed reasons:

- Exhaustive layers contract reported `BROKEN`.
- Diagnostic: `The following modules are not listed as layers: acceptance_core.rogue`.

The contract uses the official `containers = ["acceptance_core"]` form with `exhaustive = true`, so new children of the package container cannot silently escape the architecture.

## Copier v1 to v2 update verification

The automated test `test_copier_update_preserves_business_changes_and_relocks` performed the following entirely under pytest temporary directories:

1. Created a temporary template Git repository, committed the template, and tagged unsigned `v1.0.0`.
2. Generated a business project from v1 with `--trust`, including `.copier-answers.yml` and `uv.lock`.
3. Initialized and committed only the temporary business repository.
4. Added and committed a business-owned modification to `domain/models.py`.
5. Changed template documentation, committed it, and tagged unsigned `v2.0.0`.
6. Ran `copier update --trust --defaults --vcs-ref v2.0.0`.
7. Asserted that the v2 template change appeared, the business modification remained, no unmerged Git entries or conflict markers existed, and `uv sync --locked` succeeded.

Verification command:

```bash
uv sync --locked
uv run pytest -vv
```

Exit status: `0`. Pytest collected five template acceptance tests and reported `5 passed in 18.51s`:

- generated project full validation;
- illegal Domain-to-Infrastructure dependency rejection;
- undeclared top-level module rejection;
- conflict-marker rejection;
- Copier v1-to-v2 update with business-code preservation and relocking.

No commit or tag was created in the main repository during this process.

## How to use each repository type

### Template repository maintainers

Work at the repository root. Modify files under `template/`, architecture documentation, Copier configuration, or template integration tests as appropriate. Run:

```bash
uv sync --locked
uv run pytest -vv
```

Before publishing, review an actual generated project and the disposable upgrade test, then release the template with an immutable Git tag as described in `docs/guide-for-maintainers.md`.

### Generated business projects

Create a project from a reviewed tag using Copier with `--trust`; this permission is required because the template runs `uv lock`. Inside the generated project, use:

```bash
uv sync --locked
uv run python scripts/check.py
```

Application development happens only in the generated repository. Upgrade it from a clean worktree with `copier update --trust --vcs-ref <reviewed-tag>`, resolve any reported conflict, and rerun the check script before committing the update.
