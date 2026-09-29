from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
COPIER = shutil.which("copier")


def run(
    *command: str,
    cwd: Path,
    check: bool = True,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=cwd,
        check=check,
        text=True,
        capture_output=True,
        env=env,
    )


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return run("git", *args, cwd=cwd)


def configure_git(cwd: Path) -> None:
    git(cwd, "config", "user.name", "Template Tests")
    git(cwd, "config", "user.email", "template-tests@example.invalid")


def make_template_repository(destination: Path) -> None:
    destination.mkdir()
    shutil.copy2(ROOT / "copier.yml", destination / "copier.yml")
    shutil.copytree(ROOT / "template", destination / "template")
    shutil.copytree(ROOT / "migrations", destination / "migrations")
    git(destination, "init")
    configure_git(destination)
    git(destination, "add", "copier.yml", "template", "migrations")
    git(destination, "commit", "-m", "template v1")
    git(destination, "tag", "--no-sign", "v1.0.0")


def copy_project(template: Path, destination: Path, *, ref: str = "v1.0.0") -> None:
    assert COPIER is not None
    run(
        COPIER,
        "copy",
        "--trust",
        "--defaults",
        "--vcs-ref",
        ref,
        "-d",
        "project_name=Fleet Planner",
        "-d",
        "package_name=fleet_core",
        str(template),
        str(destination),
        cwd=template.parent,
    )


def make_v03_upgrade_repository(destination: Path, old_ref: str) -> None:
    destination.mkdir()
    archive = destination.parent / f"{old_ref}.tar"
    git(
        ROOT,
        "archive",
        "--format=tar",
        "--output",
        str(archive),
        old_ref,
        "copier.yml",
        "template",
    )
    run("tar", "-xf", str(archive), cwd=destination)
    git(destination, "init")
    configure_git(destination)
    git(destination, "add", "copier.yml", "template")
    git(destination, "commit", "-m", old_ref)
    git(destination, "tag", "--no-sign", old_ref)

    shutil.rmtree(destination / "template")
    shutil.copytree(ROOT / "template", destination / "template")
    shutil.copytree(ROOT / "migrations", destination / "migrations")
    shutil.copy2(ROOT / "copier.yml", destination / "copier.yml")
    git(destination, "add", "-A")
    git(destination, "commit", "-m", "template v0.3.0")
    git(destination, "tag", "--no-sign", "v0.3.0")


def update_project(project: Path) -> subprocess.CompletedProcess[str]:
    assert COPIER is not None
    update_env = os.environ.copy()
    update_env["GIT_CONFIG_COUNT"] = "2"
    update_env["GIT_CONFIG_KEY_0"] = "user.name"
    update_env["GIT_CONFIG_VALUE_0"] = "Template Tests"
    update_env["GIT_CONFIG_KEY_1"] = "user.email"
    update_env["GIT_CONFIG_VALUE_1"] = "template-tests@example.invalid"
    return run(
        COPIER,
        "update",
        "--trust",
        "--defaults",
        "--vcs-ref",
        "v0.3.0",
        str(project),
        cwd=project.parent,
        check=False,
        env=update_env,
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


def test_generated_project_passes_all_checks(generated_project: Path) -> None:
    assert (generated_project / ".copier-answers.yml").is_file()
    assert (generated_project / "uv.lock").is_file()
    package = generated_project / "src/fleet_core"
    assert (package / "modules/task/application/create_task.py").is_file()
    assert (package / "modules/task/domain/models.py").is_file()
    assert (package / "modules/task/infrastructure/repositories.py").is_file()
    assert (package / "modules/task/presentation/handlers.py").is_file()
    assert (package / "shared/__init__.py").is_file()
    for legacy_layer in ("application", "domain", "infrastructure", "presentation"):
        assert not (package / legacy_layer).exists()

    run("uv", "sync", "--locked", cwd=generated_project)
    completed = run("uv", "run", "python", "scripts/check.py", cwd=generated_project)

    assert "11 passed" in completed.stdout
    assert "Contracts: 8 kept, 0 broken" in completed.stdout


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
        template, "rev-parse", "--verify", "v1.0.0^{commit}"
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


def test_task_presentation_cannot_import_task_infrastructure(
    generated_project: Path, tmp_path: Path
) -> None:
    project = tmp_path / "presentation-import"
    shutil.copytree(generated_project, project, ignore=shutil.ignore_patterns(".venv"))
    handlers = project / "src/fleet_core/modules/task/presentation/handlers.py"
    handlers.write_text(
        handlers.read_text(encoding="utf-8")
        + "\nfrom fleet_core.modules.task.infrastructure.clock import SystemClock\n",
        encoding="utf-8",
    )

    completed = run("uv", "run", "lint-imports", cwd=project, check=False)

    assert completed.returncode != 0
    assert "fleet_core.modules.task.presentation" in completed.stdout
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

    completed = run("uv", "run", "python", "scripts/check.py", cwd=project, check=False)

    assert completed.returncode != 0
    assert "Conflict markers found" in completed.stderr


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


@pytest.mark.parametrize("old_ref", ["v0.2.0", "v0.2.1"])
def test_unmodified_v02_project_updates_to_module_first(
    tmp_path: Path, old_ref: str
) -> None:
    template = tmp_path / "template-repository"
    project = tmp_path / "business-project"
    make_v03_upgrade_repository(template, old_ref)
    copy_project(template, project, ref=old_ref)
    commit_generated_project(project, f"generated from {old_ref}")

    completed = update_project(project)

    assert completed.returncode == 0, completed.stderr
    package = project / "src/fleet_core"
    assert (package / "modules/task/application/create_task.py").is_file()
    assert (package / "shared/__init__.py").is_file()
    for legacy_layer in ("application", "domain", "infrastructure", "presentation"):
        assert not (package / legacy_layer).exists()
    assert not git(project, "diff", "--name-only", "--diff-filter=U").stdout.strip()
    if old_ref == "v0.2.1":
        run("uv", "sync", "--locked", cwd=project)
        checked = run("uv", "run", "python", "scripts/check.py", cwd=project)
        assert "11 passed" in checked.stdout
        assert "Contracts: 8 kept, 0 broken" in checked.stdout


def test_v02_update_preserves_modified_architecture_files_or_reports_conflict(
    tmp_path: Path,
) -> None:
    template = tmp_path / "template-repository"
    project = tmp_path / "business-project"
    make_v03_upgrade_repository(template, "v0.2.1")
    copy_project(template, project, ref="v0.2.1")
    commit_generated_project(project, "generated from v0.2.1")

    marked_files = {
        project / "src/fleet_core/application/services.py": "CUSTOM_SERVICE_BEHAVIOR",
        project / "src/fleet_core/domain/models.py": "CUSTOM_DOMAIN_RULE",
        project / "src/fleet_core/bootstrap.py": "CUSTOM_BOOTSTRAP_WIRING",
    }
    for path, marker in marked_files.items():
        path.write_text(
            path.read_text(encoding="utf-8") + f"\n\n{marker} = True\n",
            encoding="utf-8",
        )
    commit_generated_project(project, "customize architecture files")

    completed = update_project(project)
    text_after_update = project_text(project)

    for marker in marked_files.values():
        assert marker in text_after_update
    assert completed.returncode == 0, completed.stderr
    assert not git(project, "diff", "--name-only", "--diff-filter=U").stdout.strip()
    check = run("uv", "run", "python", "scripts/check.py", cwd=project, check=False)
    assert check.returncode == 0, check.stdout + check.stderr


def test_v02_update_preserves_and_reports_unclassified_cancel_task(
    tmp_path: Path,
) -> None:
    template = tmp_path / "template-repository"
    project = tmp_path / "business-project"
    make_v03_upgrade_repository(template, "v0.2.1")
    copy_project(template, project, ref="v0.2.1")
    commit_generated_project(project, "generated from v0.2.1")

    cancel_task = project / "src/fleet_core/application/cancel_task.py"
    cancellation = project / "src/fleet_core/domain/cancellation.py"
    cancel_task.write_text('CANCEL_TASK_MARKER = "application"\n', encoding="utf-8")
    cancellation.write_text('CANCEL_RULE_MARKER = "domain"\n', encoding="utf-8")
    commit_generated_project(project, "add CancelTask")

    update_project(project)

    assert "CANCEL_TASK_MARKER" in project_text(project)
    assert "CANCEL_RULE_MARKER" in project_text(project)
    check = run("uv", "run", "python", "scripts/check.py", cwd=project, check=False)
    assert check.returncode != 0
    assert any(
        phrase in (check.stdout + check.stderr)
        for phrase in (
            "Unresolved Git entries",
            "Legacy top-level architecture directories remain",
        )
    )


def test_copier_update_preserves_business_changes_and_relocks(tmp_path: Path) -> None:
    assert COPIER is not None
    template = tmp_path / "template-repository"
    project = tmp_path / "business-project"
    make_template_repository(template)
    copy_project(template, project)

    git(project, "init")
    configure_git(project)
    git(project, "add", ".")
    git(project, "commit", "-m", "generated from v1")

    models = project / "src/fleet_core/modules/task/domain/models.py"
    business_change = "\n# Business-owned note retained across template updates.\n"
    models.write_text(
        models.read_text(encoding="utf-8") + business_change, encoding="utf-8"
    )
    git(project, "add", str(models.relative_to(project)))
    git(project, "commit", "-m", "business customization")

    architecture = template / "template/docs/architecture.md"
    architecture.write_text(
        architecture.read_text(encoding="utf-8") + "\nTemplate release: v2\n",
        encoding="utf-8",
    )
    git(template, "add", "template/docs/architecture.md")
    git(template, "commit", "-m", "template v2")
    git(template, "tag", "--no-sign", "v2.0.0")

    update_env = os.environ.copy()
    update_env["GIT_CONFIG_COUNT"] = "2"
    update_env["GIT_CONFIG_KEY_0"] = "user.name"
    update_env["GIT_CONFIG_VALUE_0"] = "Template Tests"
    update_env["GIT_CONFIG_KEY_1"] = "user.email"
    update_env["GIT_CONFIG_VALUE_1"] = "template-tests@example.invalid"
    operator_cwd = tmp_path / "operator-cwd"
    operator_cwd.mkdir()
    run(
        COPIER,
        "update",
        "--trust",
        "--defaults",
        "--vcs-ref",
        "v2.0.0",
        str(project),
        cwd=operator_cwd,
        env=update_env,
    )

    assert resolved_template_source(project).samefile(template)
    assert not resolved_template_source(project).samefile(project)
    updated_commit = copier_answers(project).get("_commit")
    assert isinstance(updated_commit, str)
    assert (
        git(
            template, "rev-parse", "--verify", f"{updated_commit}^{{commit}}"
        ).stdout.strip()
        == git(template, "rev-parse", "--verify", "v2.0.0^{commit}").stdout.strip()
    )
    assert business_change.strip() in models.read_text(encoding="utf-8")
    assert "Template release: v2" in (project / "docs/architecture.md").read_text(
        encoding="utf-8"
    )
    assert not git(project, "diff", "--name-only", "--diff-filter=U").stdout.strip()
    assert not any(
        line.startswith(("<" * 7, "=" * 7, ">" * 7))
        for path in project.rglob("*")
        if path.is_file() and ".git" not in path.parts and ".venv" not in path.parts
        for line in _text_lines(path)
    )
    run("uv", "sync", "--locked", cwd=project)


def _text_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        return []
