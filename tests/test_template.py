from __future__ import annotations

import os
import shutil
import subprocess
import tomllib
from pathlib import Path

import pexpect
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
COPIER = shutil.which("copier")
TASK = shutil.which("task")
TEMPLATE_JUNK = {
    ".ruff_cache",
    ".pytest_cache",
    ".mypy_cache",
    "__pycache__",
    ".venv",
    ".DS_Store",
}
SQLALCHEMY_ONLY_PATHS = (
    "src/fleet_core/modules/task/infrastructure/orm.py",
    "src/fleet_core/modules/task/infrastructure/sqlalchemy_repository.py",
    "tests/conftest.py",
    "tests/test_sqlalchemy_repository.py",
)
TEST_BASE_REF = "v0.0.0-test-base"
TEST_NEXT_REF = "v0.0.0-test-next"


def run(
    *command: str,
    cwd: Path,
    check: bool = True,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    completed = subprocess.run(
        command,
        cwd=cwd,
        check=False,
        text=True,
        capture_output=True,
        env=env,
    )
    if check and completed.returncode:
        # Pytest truncates subprocess output in exception representations.
        # Captured output keeps the actual generated-project failure visible.
        print(completed.stdout)
        print(completed.stderr)
        completed.check_returncode()
    return completed


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return run("git", *args, cwd=cwd)


def configure_git(cwd: Path) -> None:
    git(cwd, "config", "user.name", "Template Tests")
    git(cwd, "config", "user.email", "template-tests@example.invalid")


def ignore_template_junk(directory: str, names: list[str]) -> set[str]:
    del directory
    return {
        name
        for name in names
        if name in TEMPLATE_JUNK or name.endswith((".pyc", ".pyo"))
    }


def copy_template_tree(destination: Path) -> None:
    shutil.copytree(
        ROOT / "template",
        destination,
        ignore=ignore_template_junk,
    )


def make_template_repository(destination: Path) -> None:
    destination.mkdir()
    shutil.copytree(ROOT / "migrations", destination / "migrations")
    shutil.copy2(ROOT / "copier.yml", destination / "copier.yml")
    copy_template_tree(destination / "template")
    git(destination, "init")
    configure_git(destination)
    git(destination, "add", "copier.yml", "template", "migrations")
    git(destination, "commit", "-m", "template v1")
    git(destination, "tag", "--no-sign", TEST_BASE_REF)


def copy_project(
    template: Path,
    destination: Path,
    *,
    ref: str = TEST_BASE_REF,
    persistence: str | None = None,
    interface: str | None = None,
    docker: bool | None = None,
) -> subprocess.CompletedProcess[str]:
    assert COPIER is not None
    data = ["-d", "project_name=Fleet Planner", "-d", "package_name=fleet_core"]
    if interface is not None:
        data += ["-d", f"interface={interface}"]
    if persistence is not None:
        data += ["-d", f"persistence={persistence}"]
    if docker is not None:
        data += ["-d", f"docker={str(docker).lower()}"]
    return run(
        COPIER,
        "copy",
        "--trust",
        "--defaults",
        "--vcs-ref",
        ref,
        *data,
        str(template),
        str(destination),
        cwd=template.parent,
    )


def git_identity_env() -> dict[str, str]:
    env = os.environ.copy()
    env["GIT_CONFIG_COUNT"] = "2"
    env["GIT_CONFIG_KEY_0"] = "user.name"
    env["GIT_CONFIG_VALUE_0"] = "Template Tests"
    env["GIT_CONFIG_KEY_1"] = "user.email"
    env["GIT_CONFIG_VALUE_1"] = "template-tests@example.invalid"
    return env


def assert_no_update_conflicts(project: Path) -> None:
    assert not git(project, "diff", "--name-only", "--diff-filter=U").stdout.strip()
    assert not list(project.rglob("*.rej"))
    assert not any(
        line.startswith(("<" * 7, "=" * 7, ">" * 7))
        for path in project.rglob("*")
        if path.is_file() and ".git" not in path.parts and ".venv" not in path.parts
        for line in _text_lines(path)
    )


def copy_with_lint_violation(
    source: Path, destination: Path, relative: str, line: str
) -> Path:
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns(".venv"))
    target = destination / relative
    target.write_text(
        target.read_text(encoding="utf-8") + f"\n{line}\n", encoding="utf-8"
    )
    return destination


def copy_project_with_defaults(
    template: Path,
    destination: Path,
    *,
    ref: str = TEST_BASE_REF,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    assert COPIER is not None
    return run(
        COPIER,
        "copy",
        "--trust",
        "--defaults",
        "--vcs-ref",
        ref,
        str(template),
        str(destination),
        cwd=template.parent,
        check=check,
    )


def commit_generated_project(project: Path, message: str) -> None:
    if not (project / ".git").exists():
        git(project, "init")
        configure_git(project)
    git(project, "add", "-A")
    git(project, "commit", "-m", message)


def project_text(project: Path) -> str:
    return "\n".join(
        path.read_text(encoding="utf-8")
        for path in project.rglob("*")
        if path.is_file()
        and ".git" not in path.parts
        and ".venv" not in path.parts
        and path.suffix not in {".pyc", ".lock"}
    )


def copier_answers(project: Path) -> dict[str, object]:
    answers = yaml.safe_load(
        (project / ".copier-answers.yml").read_text(encoding="utf-8")
    )
    assert isinstance(answers, dict)
    return answers


def resolved_template_source(project: Path) -> Path:
    source = copier_answers(project).get("_src_path")
    assert isinstance(source, str)
    source_path = Path(source)
    if not source_path.is_absolute():
        source_path = project / source_path
    return source_path.resolve(strict=True)


@pytest.fixture(scope="module")
def generated_project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    base = tmp_path_factory.mktemp("generated")
    template = base / "template-repository"
    project = base / "project"
    make_template_repository(template)
    copy_project(template, project)
    return project


@pytest.fixture(scope="module")
def sqlalchemy_project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    base = tmp_path_factory.mktemp("generated-sqlalchemy")
    template = base / "template-repository"
    project = base / "project"
    make_template_repository(template)
    copy_project(template, project, persistence="sqlalchemy")
    return project


def test_root_task_list_documents_public_commands() -> None:
    assert TASK is not None, "Go Task must be installed to validate Taskfile.yml"
    completed = run(TASK, "--list", cwd=ROOT)

    for name in ("setup", "test", "check"):
        assert name in completed.stdout
    assert "template-maintenance" in completed.stdout


def test_default_project_generates_and_shows_after_copy_message(tmp_path: Path) -> None:
    template = tmp_path / "template-repository"
    project = tmp_path / "default-project"
    make_template_repository(template)

    completed = copy_project_with_defaults(template, project)
    output = completed.stdout + completed.stderr

    assert (project / "src/example_service/bootstrap.py").is_file()
    assert f'Project "Example Service" was created at {project}' in output
    assert "task setup" in output
    assert "task check" in output
    assert "AGENTS.md and docs/architecture.md" in output
    assert "CreateTask use case" in output


def test_project_metadata_renders_toml_special_characters(tmp_path: Path) -> None:
    template = tmp_path / "template-repository"
    project = tmp_path / "special-character-project"
    make_template_repository(template)
    assert COPIER is not None

    project_name = 'Fleet "Planner" \\ Control'
    project_description = 'Plans "priority" routes with C:\\fleet\\data and emoji ✈'
    run(
        COPIER,
        "copy",
        "--trust",
        "--defaults",
        "--vcs-ref",
        TEST_BASE_REF,
        "-d",
        f"project_name={project_name}",
        "-d",
        "package_name=fleet_core",
        "-d",
        f"project_description={project_description}",
        str(template),
        str(project),
        cwd=tmp_path,
    )

    with (project / "pyproject.toml").open("rb") as pyproject_file:
        metadata = tomllib.load(pyproject_file)["project"]

    assert metadata["name"] == "fleet-core"
    assert metadata["description"] == project_description
    readme = (project / "README.md").read_text(encoding="utf-8")
    assert readme.startswith(f"# {project_name}\n\n{project_description}\n")


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("project_name", "", "non-empty, single-line project name"),
        ("project_name", " Fleet Planner", "non-empty, single-line project name"),
        ("project_name", "Fleet\nPlanner", "non-empty, single-line project name"),
        ("package_name", "Fleet_Core", "lowercase snake_case Python package"),
        ("package_name", "fleet-core", "lowercase snake_case Python package"),
        ("package_name", "fleet__core", "lowercase snake_case Python package"),
        ("package_name", "fleet_", "lowercase snake_case Python package"),
        ("package_name", "1fleet", "lowercase snake_case Python package"),
        ("package_name", "class", "lowercase snake_case Python package"),
        ("project_description", "", "non-empty, single-line description"),
        ("project_description", " Description", "non-empty, single-line description"),
        ("project_description", "First\nSecond", "non-empty, single-line description"),
    ],
)
def test_cli_data_rejects_invalid_answers(
    tmp_path: Path, field: str, value: str, expected: str
) -> None:
    template = tmp_path / "template-repository"
    project = tmp_path / "invalid-project"
    make_template_repository(template)
    assert COPIER is not None

    completed = run(
        COPIER,
        "copy",
        "--trust",
        "--defaults",
        "--vcs-ref",
        TEST_BASE_REF,
        "-d",
        f"{field}={value}",
        str(template),
        str(project),
        cwd=tmp_path,
        check=False,
    )

    assert completed.returncode != 0
    assert expected in completed.stderr
    assert not project.exists()


def test_interactive_cli_reprompts_after_invalid_project_name(tmp_path: Path) -> None:
    template = tmp_path / "template-repository"
    project = tmp_path / "interactive-project"
    make_template_repository(template)
    assert COPIER is not None

    child = pexpect.spawn(
        COPIER,
        ["copy", "--trust", "--vcs-ref", TEST_BASE_REF, str(template), str(project)],
        cwd=str(tmp_path),
        encoding="utf-8",
        timeout=30,
    )
    child.setwinsize(40, 200)
    child.expect("Human-readable project name")
    child.sendcontrol("u")
    child.sendline(" Fleet Planner")
    child.expect("Enter a non-empty")
    child.sendcontrol("u")
    child.sendline("Fleet Planner")
    child.expect("Importable Python package name")
    child.sendline("")
    child.expect("One-line project description")
    child.sendline("")
    child.expect("Task persistence stack")
    child.sendline("")
    child.expect("Application interface")
    child.sendline("")
    child.expect(pexpect.EOF)
    child.close()

    assert child.exitstatus == 0
    assert (project / "src/fleet_planner/bootstrap.py").is_file()
    assert copier_answers(project)["persistence"] == "none"


def test_strict_undefined_rejects_missing_template_variable(tmp_path: Path) -> None:
    template = tmp_path / "template-repository"
    project = tmp_path / "undefined-project"
    make_template_repository(template)
    (template / "template/undefined.txt.jinja").write_text(
        "{{ missing_template_value }}\n", encoding="utf-8"
    )
    git(template, "add", "template/undefined.txt.jinja")
    git(template, "commit", "-m", "add undefined template variable")
    git(template, "tag", "--no-sign", "v1.1.0")

    completed = copy_project_with_defaults(template, project, ref="v1.1.0", check=False)

    assert completed.returncode != 0
    assert "missing_template_value" in completed.stderr
    assert "undefined" in completed.stderr.lower()


@pytest.mark.parametrize("persistence", ["none", "sqlalchemy"])
def test_generated_project_passes_all_checks(
    persistence: str, request: pytest.FixtureRequest
) -> None:
    fixture = "generated_project" if persistence == "none" else "sqlalchemy_project"
    project: Path = request.getfixturevalue(fixture)
    assert copier_answers(project)["persistence"] == persistence
    assert (project / "uv.lock").is_file()
    assert (project / "Taskfile.yml").is_file()
    assert (project / ".env.example").is_file()
    package = project / "src/fleet_core"
    for relative in (
        "bootstrap.py",
        "settings.py",
        "modules/task/config.py",
        "modules/task/application/create_task.py",
        "modules/task/domain/models.py",
        "modules/task/application/__init__.py",
        "shared/__init__.py",
    ):
        assert (package / relative).is_file(), relative
    for legacy_layer in ("application", "domain", "infrastructure", "presentation"):
        assert not (package / legacy_layer).exists()
    assert (package / "modules/task/infrastructure/repositories.py").is_file() == (
        persistence == "none"
    )
    for relative in SQLALCHEMY_ONLY_PATHS:
        assert (project / relative).is_file() == (persistence == "sqlalchemy"), relative

    assert TASK is not None, "Go Task must be installed to validate generated commands"
    listed = run(TASK, "--list", cwd=project)
    for name in ("setup", "lint", "typecheck", "test", "architecture", "check"):
        assert name in listed.stdout
    run(TASK, "setup", cwd=project)
    completed = run(TASK, "check", cwd=project)

    assert "pytest" in completed.stdout
    assert "Contracts:" in completed.stdout
    assert "0 broken" in completed.stdout


@pytest.mark.parametrize("persistence", ["none", "sqlalchemy"])
def test_dependencies_follow_the_persistence_choice(
    persistence: str, request: pytest.FixtureRequest
) -> None:
    fixture = "generated_project" if persistence == "none" else "sqlalchemy_project"
    project: Path = request.getfixturevalue(fixture)
    with (project / "pyproject.toml").open("rb") as pyproject_file:
        dependencies = tomllib.load(pyproject_file)["project"]["dependencies"]
    names = {dependency.split(">")[0].split("[")[0] for dependency in dependencies}

    assert {"pydantic", "pydantic-settings"} <= names
    assert ({"sqlalchemy", "aiosqlite"} & names != set()) == (
        persistence == "sqlalchemy"
    )
    assert ({"sqlalchemy", "aiosqlite"} <= names) == (persistence == "sqlalchemy")
    source = project_text(project / "src")
    assert ("sqlalchemy" in source) == (persistence == "sqlalchemy")
    example = (project / ".env.example").read_text(encoding="utf-8")
    assert "FLEET_CORE_ENVIRONMENT=" in example
    assert ("FLEET_CORE_DATABASE__URL=" in example) == (persistence == "sqlalchemy")
    assert ("FLEET_CORE_TASK__DATABASE_URL=" in example) == (
        persistence == "sqlalchemy"
    )


@pytest.mark.parametrize(
    ("relative", "line", "expected_source", "expected_target"),
    [
        (
            "src/fleet_core/modules/task/domain/models.py",
            "import pydantic",
            "fleet_core.modules.task.domain",
            "pydantic",
        ),
        (
            "src/fleet_core/modules/task/application/create_task.py",
            "from fleet_core.modules.task.config import TaskConfig",
            "fleet_core.modules.task.application",
            "fleet_core.modules.task.config",
        ),
        (
            "src/fleet_core/modules/task/infrastructure/repositories.py",
            "from fleet_core.settings import GlobalSettings",
            "fleet_core.modules",
            "fleet_core.settings",
        ),
        (
            "src/fleet_core/modules/task/infrastructure/repositories.py",
            "import pydantic_settings",
            "fleet_core.modules",
            "pydantic_settings",
        ),
        (
            "src/fleet_core/settings.py",
            "from fleet_core.modules.task.config import TaskConfig",
            "fleet_core.settings",
            "fleet_core.modules",
        ),
    ],
)
def test_settings_and_technology_boundaries_are_enforced(
    generated_project: Path,
    tmp_path: Path,
    relative: str,
    line: str,
    expected_source: str,
    expected_target: str,
) -> None:
    project = copy_with_lint_violation(
        generated_project, tmp_path / "violation", relative, line
    )

    completed = run("uv", "run", "lint-imports", cwd=project, check=False)

    assert completed.returncode != 0
    assert expected_source in completed.stdout
    assert expected_target in completed.stdout


@pytest.mark.parametrize(
    ("relative", "line", "expected_source"),
    [
        (
            "src/fleet_core/modules/task/domain/models.py",
            "import sqlalchemy",
            "fleet_core.modules.task.domain",
        ),
        (
            "src/fleet_core/modules/task/application/ports.py",
            "from sqlalchemy.ext.asyncio import AsyncSession",
            "fleet_core.modules.task.application",
        ),
        (
            "src/fleet_core/modules/task/application/create_task.py",
            "import sqlalchemy",
            "fleet_core.modules.task.application",
        ),
    ],
)
def test_sqlalchemy_stays_in_infrastructure_and_bootstrap(
    sqlalchemy_project: Path,
    tmp_path: Path,
    relative: str,
    line: str,
    expected_source: str,
) -> None:
    project = copy_with_lint_violation(
        sqlalchemy_project, tmp_path / "violation", relative, line
    )

    completed = run("uv", "run", "lint-imports", cwd=project, check=False)

    assert completed.returncode != 0
    assert expected_source in completed.stdout
    assert "sqlalchemy" in completed.stdout


def test_generated_project_records_resolvable_template_provenance(
    tmp_path: Path,
) -> None:
    template = tmp_path / "template-repository"
    project = tmp_path / "business-project"
    checkout = tmp_path / "template-checkout"
    make_template_repository(template)

    copy_project(template.resolve(), project)

    answers = copier_answers(project)
    commit = answers.get("_commit")
    assert resolved_template_source(project).samefile(template)
    assert isinstance(commit, str)

    expected_commit = git(
        template, "rev-parse", "--verify", f"{TEST_BASE_REF}^{{commit}}"
    ).stdout.strip()
    recorded_commit = git(
        template, "rev-parse", "--verify", f"{commit}^{{commit}}"
    ).stdout.strip()
    assert recorded_commit == expected_commit

    git(tmp_path, "clone", "--no-checkout", str(template), str(checkout))
    git(checkout, "checkout", "--detach", commit)
    assert git(checkout, "rev-parse", "HEAD").stdout.strip() == expected_commit


def test_task_domain_cannot_import_task_infrastructure(
    generated_project: Path, tmp_path: Path
) -> None:
    project = tmp_path / "illegal-import"
    shutil.copytree(generated_project, project, ignore=shutil.ignore_patterns(".venv"))
    domain_model = project / "src/fleet_core/modules/task/domain/models.py"
    domain_model.write_text(
        domain_model.read_text(encoding="utf-8")
        + "\nfrom fleet_core.modules.task.infrastructure.repositories import InMemoryTaskRepository\n",
        encoding="utf-8",
    )

    completed = run("uv", "run", "lint-imports", cwd=project, check=False)

    assert completed.returncode != 0
    assert "fleet_core.modules.task.domain" in completed.stdout
    assert "fleet_core.modules.task.infrastructure" in completed.stdout


def test_task_application_cannot_import_infrastructure_adapter(
    generated_project: Path, tmp_path: Path
) -> None:
    project = tmp_path / "presentation-import"
    shutil.copytree(generated_project, project, ignore=shutil.ignore_patterns(".venv"))
    handlers = project / "src/fleet_core/modules/task/application/create_task.py"
    handlers.write_text(
        handlers.read_text(encoding="utf-8")
        + "\nfrom fleet_core.modules.task.infrastructure.clock import SystemClock\n",
        encoding="utf-8",
    )

    completed = run("uv", "run", "lint-imports", cwd=project, check=False)

    assert completed.returncode != 0
    assert "fleet_core.modules.task.application" in completed.stdout
    assert "fleet_core.modules.task.infrastructure" in completed.stdout


def test_business_modules_cannot_import_each_other(
    generated_project: Path, tmp_path: Path
) -> None:
    project = tmp_path / "cross-module-import"
    shutil.copytree(generated_project, project, ignore=shutil.ignore_patterns(".venv"))
    pyproject = project / "pyproject.toml"
    pyproject.write_text(
        pyproject.read_text(encoding="utf-8").replace(
            'layers = ["task"]', 'layers = ["task | storage"]'
        ),
        encoding="utf-8",
    )
    storage = project / "src/fleet_core/modules/storage"
    storage.mkdir()
    (storage / "__init__.py").write_text("", encoding="utf-8")
    (storage / "api.py").write_text('STORAGE_NAME = "local"\n', encoding="utf-8")
    create_task = project / "src/fleet_core/modules/task/application/create_task.py"
    create_task.write_text(
        create_task.read_text(encoding="utf-8")
        + "\nfrom fleet_core.modules.storage.api import STORAGE_NAME\n",
        encoding="utf-8",
    )

    completed = run("uv", "run", "lint-imports", cwd=project, check=False)

    assert completed.returncode != 0
    assert "fleet_core.modules.task" in completed.stdout
    assert "fleet_core.modules.storage" in completed.stdout


def test_undeclared_business_module_fails(
    generated_project: Path, tmp_path: Path
) -> None:
    project = tmp_path / "undeclared-business-module"
    shutil.copytree(generated_project, project, ignore=shutil.ignore_patterns(".venv"))
    billing = project / "src/fleet_core/modules/billing"
    billing.mkdir()
    (billing / "__init__.py").write_text('"""Billing."""\n', encoding="utf-8")

    completed = run("uv", "run", "lint-imports", cwd=project, check=False)

    assert completed.returncode != 0
    assert "not listed as layers" in completed.stdout
    assert "fleet_core.modules.billing" in completed.stdout


def test_undeclared_task_layer_fails(generated_project: Path, tmp_path: Path) -> None:
    project = tmp_path / "undeclared-task-layer"
    shutil.copytree(generated_project, project, ignore=shutil.ignore_patterns(".venv"))
    helper = project / "src/fleet_core/modules/task/helpers.py"
    helper.write_text('"""Undeclared task layer."""\n', encoding="utf-8")

    completed = run("uv", "run", "lint-imports", cwd=project, check=False)

    assert completed.returncode != 0
    assert "not listed as layers" in completed.stdout
    assert "fleet_core.modules.task.helpers" in completed.stdout


def test_task_infrastructure_cannot_import_bootstrap(
    generated_project: Path, tmp_path: Path
) -> None:
    project = copy_with_lint_violation(
        generated_project,
        tmp_path / "reverse-bootstrap",
        "src/fleet_core/modules/task/infrastructure/clock.py",
        "import fleet_core.bootstrap",
    )
    completed = run("uv", "run", "lint-imports", cwd=project, check=False)
    assert completed.returncode != 0
    assert "BROKEN" in completed.stdout


def test_task_application_cannot_import_task_infrastructure(
    generated_project: Path, tmp_path: Path
) -> None:
    project = tmp_path / "application-infrastructure"
    shutil.copytree(generated_project, project, ignore=shutil.ignore_patterns(".venv"))
    create_task = project / "src/fleet_core/modules/task/application/create_task.py"
    create_task.write_text(
        create_task.read_text(encoding="utf-8")
        + "\nfrom fleet_core.modules.task.infrastructure.clock import SystemClock\n",
        encoding="utf-8",
    )

    completed = run("uv", "run", "lint-imports", cwd=project, check=False)

    assert completed.returncode != 0
    assert "fleet_core.modules.task.application" in completed.stdout
    assert "fleet_core.modules.task.infrastructure" in completed.stdout


def test_shared_cannot_import_business_module(
    generated_project: Path, tmp_path: Path
) -> None:
    project = tmp_path / "shared-import"
    shutil.copytree(generated_project, project, ignore=shutil.ignore_patterns(".venv"))
    shared = project / "src/fleet_core/shared/__init__.py"
    shared.write_text(
        "from fleet_core.modules.task.domain.models import Task\n",
        encoding="utf-8",
    )

    completed = run("uv", "run", "lint-imports", cwd=project, check=False)

    assert completed.returncode != 0
    assert "fleet_core.shared" in completed.stdout
    assert "fleet_core.modules" in completed.stdout


def test_undeclared_top_level_module_fails(
    generated_project: Path, tmp_path: Path
) -> None:
    project = tmp_path / "undeclared-module"
    shutil.copytree(generated_project, project, ignore=shutil.ignore_patterns(".venv"))
    (project / "src/fleet_core/rogue.py").write_text(
        '"""Undeclared module."""\n', encoding="utf-8"
    )

    completed = run("uv", "run", "lint-imports", cwd=project, check=False)

    assert completed.returncode != 0
    assert "not listed as layers" in completed.stdout
    assert "fleet_core.rogue" in completed.stdout


def test_check_script_rejects_conflict_markers(
    generated_project: Path, tmp_path: Path
) -> None:
    project = tmp_path / "conflicted-project"
    shutil.copytree(generated_project, project, ignore=shutil.ignore_patterns(".venv"))
    marker = "<" * 7 + " ours\n" + "=" * 7 + "\n" + ">" * 7 + " theirs\n"
    (project / "conflicted.txt").write_text(marker, encoding="utf-8")
    ignored = project / ".venv" / "cached.txt"
    ignored.parent.mkdir()
    ignored.write_text(marker, encoding="utf-8")

    completed = run(
        "uv",
        "run",
        "--no-project",
        "python",
        "scripts/check.py",
        cwd=project,
        check=False,
    )

    assert completed.returncode != 0
    assert "Conflict markers found" in completed.stderr
    assert "conflicted.txt" in completed.stderr
    assert ".venv" not in completed.stderr


def test_check_script_rejects_legacy_layers(
    generated_project: Path, tmp_path: Path
) -> None:
    project = tmp_path / "legacy-layer"
    shutil.copytree(generated_project, project, ignore=shutil.ignore_patterns(".venv"))
    legacy = project / "src/fleet_core/application"
    legacy.mkdir()
    (legacy / "custom.py").write_text('OWNER = "unknown"\n', encoding="utf-8")

    completed = run("uv", "run", "python", "scripts/check.py", cwd=project, check=False)

    assert completed.returncode != 0
    assert "Legacy top-level architecture directories remain" in completed.stderr


def test_check_script_rejects_rejected_patch_files(
    generated_project: Path, tmp_path: Path
) -> None:
    project = tmp_path / "rejected-patch"
    shutil.copytree(generated_project, project, ignore=shutil.ignore_patterns(".venv"))
    (project / "migration.rej").write_text("rejected change\n", encoding="utf-8")

    completed = run("uv", "run", "python", "scripts/check.py", cwd=project, check=False)

    assert completed.returncode != 0
    assert "Rejected patch files found" in completed.stderr


def test_copier_update_preserves_business_changes_and_passes_checks(
    tmp_path: Path,
) -> None:
    assert COPIER is not None
    assert TASK is not None
    template = tmp_path / "template-repository"
    project = tmp_path / "business-project"
    make_template_repository(template)
    copy_project(template, project)

    git(project, "init")
    configure_git(project)
    git(project, "add", ".")
    git(project, "commit", "-m", "generated from v1")

    models = project / "src/fleet_core/modules/task/domain/models.py"
    business_change = '\n\nBUSINESS_OWNED_NOTE = "retained across template updates"\n'
    models.write_text(
        models.read_text(encoding="utf-8") + business_change, encoding="utf-8"
    )
    git(project, "add", str(models.relative_to(project)))
    git(project, "commit", "-m", "business customization")

    architecture = template / "template/docs/architecture.md.jinja"
    architecture.write_text(
        architecture.read_text(encoding="utf-8") + "\nTemplate release: v2\n",
        encoding="utf-8",
    )
    git(template, "add", "template/docs/architecture.md.jinja")
    git(template, "commit", "-m", "template v2")
    git(template, "tag", "--no-sign", TEST_NEXT_REF)

    update_env = git_identity_env()
    operator_cwd = tmp_path / "operator-cwd"
    operator_cwd.mkdir()
    completed = run(
        COPIER,
        "update",
        "--trust",
        "--defaults",
        "--vcs-ref",
        TEST_NEXT_REF,
        str(project),
        cwd=operator_cwd,
        env=update_env,
    )

    output = completed.stdout + completed.stderr
    assert 'Template update rendered for "Fleet Planner".' in output
    assert "Review the Git diff" in output
    assert ".rej files and conflict markers" in output
    assert "Run `task check`" in output
    assert "checks passed" not in output.lower()

    assert resolved_template_source(project).samefile(template)
    assert not resolved_template_source(project).samefile(project)
    updated_commit = copier_answers(project).get("_commit")
    assert isinstance(updated_commit, str)
    assert (
        git(
            template, "rev-parse", "--verify", f"{updated_commit}^{{commit}}"
        ).stdout.strip()
        == git(
            template, "rev-parse", "--verify", f"{TEST_NEXT_REF}^{{commit}}"
        ).stdout.strip()
    )
    assert business_change.strip() in models.read_text(encoding="utf-8")
    assert "Template release: v2" in (project / "docs/architecture.md").read_text(
        encoding="utf-8"
    )
    assert_no_update_conflicts(project)
    completed = run(TASK, "check", cwd=project)
    assert "pytest" in completed.stdout
    assert "Contracts:" in completed.stdout
    assert "0 broken" in completed.stdout


def test_generated_gitignore_hides_local_artifacts(
    generated_project: Path, tmp_path: Path
) -> None:
    repo = tmp_path / "ignore-check"
    repo.mkdir()
    shutil.copy(generated_project / ".gitignore", repo / ".gitignore")
    git(repo, "init")
    for path in (
        ".venv/lib/python",
        "src/pkg/__pycache__/mod.pyc",
        ".pytest_cache/v/cache",
        ".ruff_cache/CACHEDIR.TAG",
        ".mypy_cache/missing",
        "update.rej",
        "update.orig",
        ".env",
        ".env.local",
    ):
        ignored = git(repo, "check-ignore", "-q", path)
        assert ignored.returncode == 0
    example = run("git", "check-ignore", "-q", ".env.example", cwd=repo, check=False)
    assert example.returncode == 1


def test_subdirectory_template_excludes_caches(tmp_path: Path) -> None:
    template = tmp_path / "template-repository"
    project = tmp_path / "cache-project"
    make_template_repository(template)
    cache = template / "template" / "__pycache__"
    cache.mkdir()
    (cache / "junk.pyc").write_bytes(b"not-python")
    ruff_cache = template / "template" / ".ruff_cache"
    ruff_cache.mkdir()
    (ruff_cache / "CACHEDIR.TAG").write_text("cache", encoding="utf-8")
    git(template, "add", "-f", "template/__pycache__/junk.pyc")
    git(template, "add", "-f", "template/.ruff_cache/CACHEDIR.TAG")
    git(template, "commit", "-m", "add caches")
    git(template, "tag", "--no-sign", "v1.2.0")

    copy_project_with_defaults(template, project, ref="v1.2.0")

    assert not (project / "__pycache__").exists()
    assert not (project / ".ruff_cache").exists()
    assert not list(project.rglob("*.pyc"))


def _text_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        return []


@pytest.fixture(scope="module", params=["none", "sqlalchemy"])
def http_project(
    request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory
) -> Path:
    base = tmp_path_factory.mktemp(f"http-{request.param}")
    template = base / "template-repository"
    project = base / "project"
    make_template_repository(template)
    copy_project(template, project, persistence=request.param, interface="http")
    return project


def test_http_project_passes_all_checks(http_project: Path) -> None:
    assert TASK is not None
    assert copier_answers(http_project)["interface"] == "http"
    assert (
        http_project / "src/fleet_core/modules/http/presentation/static/index.html"
    ).is_file()
    assert "http" in run(TASK, "--list", cwd=http_project).stdout
    run(TASK, "setup", cwd=http_project)
    completed = run(TASK, "check", cwd=http_project)
    assert "0 broken" in completed.stdout


def test_non_http_project_has_no_web_stack(generated_project: Path) -> None:
    assert copier_answers(generated_project)["interface"] == "none"
    assert not (generated_project / "src/fleet_core/entrypoints").exists()
    assert not (generated_project / "src/fleet_core/modules/http").exists()
    dependencies = tomllib.loads((generated_project / "pyproject.toml").read_text())[
        "project"
    ]["dependencies"]
    assert not any(name.startswith(("fastapi", "uvicorn")) for name in dependencies)
    tasks = yaml.safe_load((generated_project / "Taskfile.yml").read_text())["tasks"]
    assert "http" not in tasks
    assert "docker-build" not in tasks
    assert not (generated_project / "Dockerfile").exists()
    assert not (generated_project / ".dockerignore").exists()


@pytest.mark.parametrize(
    ("relative", "line"),
    [
        (
            "src/fleet_core/modules/http/presentation/task_controller.py",
            "from fleet_core.modules.task.application import CreateTaskHandler",
        ),
        (
            "src/fleet_core/modules/http/application/create_task.py",
            "from fleet_core.modules.task.application.ports import TaskRepository",
        ),
        (
            "src/fleet_core/modules/http/application/create_task.py",
            "from fleet_core.modules.task.application.create_task import CreateTaskHandler",
        ),
        (
            "src/fleet_core/modules/http/application/create_task.py",
            "from fleet_core.modules.task.application.dto import CreatedTask",
        ),
        (
            "src/fleet_core/modules/http/application/create_task.py",
            "from fleet_core.modules.task.domain.models import Task",
        ),
        ("src/fleet_core/modules/http/application/create_task.py", "import fastapi"),
        ("src/fleet_core/modules/http/application/create_task.py", "import pydantic"),
        (
            "src/fleet_core/modules/http/application/create_task.py",
            "from pathlib import Path",
        ),
        (
            "src/fleet_core/modules/http/presentation/task_controller.py",
            "import fleet_core.bootstrap",
        ),
        (
            "src/fleet_core/modules/http/application/create_task.py",
            "import fleet_core.bootstrap",
        ),
        ("src/fleet_core/modules/task/application/create_task.py", "import fastapi"),
        ("src/fleet_core/modules/task/domain/models.py", "import uvicorn"),
        (
            "src/fleet_core/modules/http/infrastructure/app.py",
            "from fleet_core.modules.task.infrastructure.clock import SystemClock",
        ),
        (
            "src/fleet_core/modules/http/infrastructure/app.py",
            "import pydantic_settings",
        ),
        (
            "src/fleet_core/modules/task/application/create_task.py",
            "import fleet_core.modules.http.infrastructure.app",
        ),
    ],
)
def test_http_architecture_boundaries(
    http_project: Path, tmp_path: Path, relative: str, line: str
) -> None:
    project = copy_with_lint_violation(
        http_project, tmp_path / "violation", relative, line
    )
    completed = run("uv", "run", "lint-imports", cwd=project, check=False)
    assert completed.returncode != 0
    assert "BROKEN" in completed.stdout


@pytest.mark.parametrize("persistence", ["none", "sqlalchemy"])
@pytest.mark.parametrize("interface", ["none", "http"])
@pytest.mark.parametrize("customization", ["stock", "domain", "retired"])
def test_update_from_v1_3_preserves_business_changes(
    tmp_path: Path, persistence: str, interface: str, customization: str
) -> None:
    import tarfile

    assert COPIER is not None and TASK is not None
    template = tmp_path / "template-repository"
    template.mkdir()
    archive = tmp_path / "release.tar"
    run(
        "git",
        "archive",
        "--format=tar",
        f"--output={archive}",
        "v1.3.0",
        "copier.yml",
        "template",
        cwd=ROOT,
    )
    with tarfile.open(archive) as source:
        source.extractall(template, filter="data")
    git(template, "init")
    configure_git(template)
    git(template, "add", "copier.yml", "template")
    git(template, "commit", "-m", "immutable v1.3.0 source")
    git(template, "tag", "--no-sign", "v1.3.0")
    project = tmp_path / "business"
    copy_project(
        template, project, ref="v1.3.0", persistence=persistence, interface=interface
    )
    if customization == "stock":
        run(TASK, "setup", cwd=project)
        run(TASK, "check", cwd=project)
    commit_generated_project(project, "generated baseline")
    models = project / "src/fleet_core/modules/task/domain/models.py"
    note = '\n\nBUSINESS_NOTE = "preserved"\n'
    retired: dict[Path, bytes] = {}
    if customization == "domain":
        models.write_text(models.read_text() + note)
    elif customization == "retired":
        paths = [
            project / "src/fleet_core/modules/task/presentation/schemas.py",
            project / "src/fleet_core/modules/task/presentation/handlers.py",
            project / "tests/test_handler.py",
        ]
        if interface == "http":
            paths += [
                project / "src/fleet_core/entrypoints/http.py",
                project / "src/fleet_core/entrypoints/static/app.js",
            ]
        for path in paths:
            suffix = (
                "\n// custom browser behavior\n"
                if path.suffix == ".js"
                else '\n\nCUSTOM_NOTE = "preserved"\n'
            )
            path.write_text(path.read_text() + suffix)
            retired[path.relative_to(project)] = path.read_bytes()
    if customization != "stock":
        commit_generated_project(project, "business customization")
    shutil.rmtree(template / "template")
    copy_template_tree(template / "template")
    shutil.copy2(ROOT / "copier.yml", template / "copier.yml")
    shutil.copytree(ROOT / "migrations", template / "migrations", dirs_exist_ok=True)
    git(template, "add", "copier.yml", "template", "migrations")
    git(template, "commit", "-m", "HTTP candidate")
    git(template, "tag", "--no-sign", "v1.4.1")
    options = ["-d", "interface=http"] if interface == "http" else []
    run(
        COPIER,
        "update",
        "--trust",
        "--defaults",
        "--vcs-ref",
        "v1.4.1",
        *options,
        str(project),
        cwd=tmp_path,
        env=git_identity_env(),
    )
    assert copier_answers(project)["interface"] == interface
    assert copier_answers(project)["persistence"] == persistence
    assert copier_answers(project)["_commit"] == "v1.4.1"
    assert resolved_template_source(project).samefile(template)
    if customization == "domain":
        assert note.strip() in models.read_text()
    if customization == "retired":
        for relative, content in retired.items():
            assert (
                project / ".template-upgrade-review" / relative
            ).read_bytes() == content
        check = run(TASK, "check", cwd=project, check=False)
        assert check.returncode != 0
        assert "Customized retired code requires review" in check.stderr
    else:
        assert_no_update_conflicts(project)
        assert not (project / ".template-upgrade-review").exists()
        run(TASK, "check", cwd=project)


def test_http_wheel_serves_assets_and_business_api(
    http_project: Path, tmp_path: Path
) -> None:
    import json
    import socket
    import time
    import urllib.error
    import urllib.request
    import zipfile

    dist = tmp_path / "dist"
    run("uv", "build", "--wheel", "--out-dir", str(dist), cwd=http_project)
    (wheel,) = dist.glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        for asset in ("index.html", "app.js", "style.css"):
            assert (
                f"fleet_core/modules/http/presentation/static/{asset}"
                in archive.namelist()
            )
    environment = tmp_path / "installed"
    run("uv", "venv", str(environment), cwd=tmp_path)
    executable = environment / "bin/python"
    run("uv", "pip", "install", "--python", str(executable), str(wheel), cwd=tmp_path)
    env = os.environ.copy()
    env["FLEET_CORE_DATABASE__URL"] = f"sqlite+aiosqlite:///{tmp_path / 'installed.db'}"
    env["FLEET_CORE_DATABASE__CREATE_SCHEMA"] = "true"
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    log = tmp_path / "server.log"
    with log.open("w") as output:
        server = subprocess.Popen(
            [
                str(executable),
                "-m",
                "uvicorn",
                "fleet_core.bootstrap:create_http_app",
                "--factory",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
            ],
            cwd=tmp_path,
            env=env,
            stdout=output,
            stderr=output,
        )
        try:
            base = f"http://127.0.0.1:{port}"
            for _ in range(100):
                try:
                    with urllib.request.urlopen(
                        base + "/api/hello", timeout=1
                    ) as response:
                        assert json.load(response) == {"message": "Hello, world!"}
                    break
                except urllib.error.URLError:
                    assert server.poll() is None, log.read_text()
                    time.sleep(0.1)
            else:
                pytest.fail(log.read_text())
            for path in (
                "/",
                "/static/app.js",
                "/static/style.css",
                "/docs",
                "/openapi.json",
            ):
                with urllib.request.urlopen(base + path, timeout=5) as response:
                    assert response.status == 200
            request = urllib.request.Request(
                base + "/api/tasks",
                data=json.dumps(
                    {"workspace_id": "installed", "title": "Wheel task"}
                ).encode(),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=5) as response:
                assert response.status == 201
                assert json.load(response)["task"]["title"] == "Wheel task"
            with pytest.raises(urllib.error.HTTPError) as conflict:
                urllib.request.urlopen(request, timeout=5)
            assert conflict.value.code == 409
        finally:
            server.terminate()
            server.wait(timeout=10)
    assert "Application shutdown complete" in log.read_text()


@pytest.mark.parametrize("persistence", ["none", "sqlalchemy"])
@pytest.mark.parametrize("interface", ["none", "http"])
def test_suffix_migration_from_v1_4_1_preserves_customization(
    tmp_path: Path, persistence: str, interface: str
) -> None:
    import tarfile

    assert COPIER is not None and TASK is not None
    template = tmp_path / "template-repository"
    template.mkdir()
    archive = tmp_path / "release.tar"
    run(
        "git", "archive", "--format=tar", f"--output={archive}",
        "v1.4.1", "copier.yml", "template", "migrations", cwd=ROOT,
    )
    with tarfile.open(archive) as source:
        source.extractall(template, filter="data")
    git(template, "init")
    configure_git(template)
    git(template, "add", "copier.yml", "template", "migrations")
    git(template, "commit", "-m", "immutable v1.4.1 source")
    git(template, "tag", "--no-sign", "v1.4.1")
    project = tmp_path / "business"
    copy_project(template, project, ref="v1.4.1", persistence=persistence, interface=interface)
    commit_generated_project(project, "generated baseline")
    config = project / "src/fleet_core/modules/task/config.py"
    note = "\n\n# Business-owned configuration customization\n"
    config.write_text(config.read_text() + note)
    commit_generated_project(project, "business customization")

    shutil.rmtree(template / "template")
    shutil.rmtree(template / "migrations")
    copy_template_tree(template / "template")
    shutil.copy2(ROOT / "copier.yml", template / "copier.yml")
    shutil.copytree(ROOT / "migrations", template / "migrations")
    git(template, "add", "copier.yml", "template", "migrations")
    git(template, "commit", "-m", "explicit Jinja suffix candidate")
    git(template, "tag", "--no-sign", "v1.4.2")
    run(
        COPIER, "update", "--trust", "--defaults", "--vcs-ref", "v1.4.2",
        *(["-d", "docker=true"] if interface == "http" else []),
        str(project), cwd=tmp_path, env=git_identity_env(),
    )
    assert_no_update_conflicts(project)
    assert note.strip() in config.read_text()
    assert (project / "Dockerfile").exists() == (interface == "http")
    assert (project / ".dockerignore").exists() == (interface == "http")
    assert copier_answers(project)["_commit"] == "v1.4.2"
    assert resolved_template_source(project).samefile(template)
    assert not list(project.rglob("*.jinja"))
    run(TASK, "setup", cwd=project)
    run(TASK, "check", cwd=project)



@pytest.mark.parametrize("persistence", ["none", "sqlalchemy"])
def test_docker_http_project_passes_checks(tmp_path: Path, persistence: str) -> None:
    assert TASK is not None
    template = tmp_path / "template-repository"
    project = tmp_path / "project"
    make_template_repository(template)
    copy_project(template, project, persistence=persistence, interface="http", docker=True)
    assert copier_answers(project)["docker"] is True
    assert (project / "Dockerfile").is_file()
    assert (project / ".dockerignore").is_file()
    assert not list(project.rglob("*.jinja"))
    run(TASK, "setup", cwd=project)
    run(TASK, "check", cwd=project)


def test_docker_requires_http(tmp_path: Path) -> None:
    template = tmp_path / "template-repository"
    make_template_repository(template)
    assert COPIER is not None
    completed = run(
        COPIER, "copy", "--trust", "--defaults", "--vcs-ref", TEST_BASE_REF,
        "-d", "interface=none", "-d", "docker=true", str(template),
        str(tmp_path / "project"), cwd=tmp_path, check=False,
    )
    assert completed.returncode != 0
    assert "Docker packaging requires interface=http" in completed.stderr
