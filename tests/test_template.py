from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess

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
    git(destination, "init")
    configure_git(destination)
    git(destination, "add", "copier.yml", "template")
    git(destination, "commit", "-m", "template v1")
    git(destination, "tag", "--no-sign", "v1.0.0")


def copy_project(template: Path, destination: Path) -> None:
    assert COPIER is not None
    run(
        COPIER,
        "copy",
        "--trust",
        "--defaults",
        "--vcs-ref",
        "v1.0.0",
        "-d",
        "project_name=Fleet Planner",
        "-d",
        "package_name=fleet_core",
        str(template),
        str(destination),
        cwd=template.parent,
    )


def copier_answers(project: Path) -> dict[str, object]:
    answers = yaml.safe_load((project / ".copier-answers.yml").read_text(encoding="utf-8"))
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

    run("uv", "sync", "--locked", cwd=generated_project)
    completed = run("uv", "run", "python", "scripts/check.py", cwd=generated_project)

    assert "11 passed" in completed.stdout
    assert "Contracts: 5 kept, 0 broken" in completed.stdout


def test_generated_project_records_resolvable_template_provenance(tmp_path: Path) -> None:
    template = tmp_path / "template-repository"
    project = tmp_path / "business-project"
    checkout = tmp_path / "template-checkout"
    make_template_repository(template)

    copy_project(template.resolve(), project)

    answers = copier_answers(project)
    commit = answers.get("_commit")
    assert resolved_template_source(project).samefile(template)
    assert isinstance(commit, str)

    expected_commit = git(template, "rev-parse", "--verify", "v1.0.0^{commit}").stdout.strip()
    recorded_commit = git(template, "rev-parse", "--verify", f"{commit}^{{commit}}").stdout.strip()
    assert recorded_commit == expected_commit

    git(tmp_path, "clone", "--no-checkout", str(template), str(checkout))
    git(checkout, "checkout", "--detach", commit)
    assert git(checkout, "rev-parse", "HEAD").stdout.strip() == expected_commit


def test_illegal_cross_layer_import_fails(generated_project: Path, tmp_path: Path) -> None:
    project = tmp_path / "illegal-import"
    shutil.copytree(generated_project, project, ignore=shutil.ignore_patterns(".venv"))
    domain_model = project / "src/fleet_core/domain/models.py"
    domain_model.write_text(
        domain_model.read_text(encoding="utf-8")
        + "\nfrom fleet_core.infrastructure.repositories import InMemoryTaskRepository\n",
        encoding="utf-8",
    )

    completed = run("uv", "run", "lint-imports", cwd=project, check=False)

    assert completed.returncode != 0
    assert "fleet_core.domain" in completed.stdout
    assert "fleet_core.infrastructure" in completed.stdout


def test_undeclared_top_level_module_fails(generated_project: Path, tmp_path: Path) -> None:
    project = tmp_path / "undeclared-module"
    shutil.copytree(generated_project, project, ignore=shutil.ignore_patterns(".venv"))
    (project / "src/fleet_core/rogue.py").write_text('"""Undeclared module."""\n', encoding="utf-8")

    completed = run("uv", "run", "lint-imports", cwd=project, check=False)

    assert completed.returncode != 0
    assert "not listed as layers" in completed.stdout
    assert "fleet_core.rogue" in completed.stdout


def test_check_script_rejects_conflict_markers(generated_project: Path, tmp_path: Path) -> None:
    project = tmp_path / "conflicted-project"
    shutil.copytree(generated_project, project, ignore=shutil.ignore_patterns(".venv"))
    marker = "<" * 7 + " ours\n" + "=" * 7 + "\n" + ">" * 7 + " theirs\n"
    (project / "conflicted.txt").write_text(marker, encoding="utf-8")

    completed = run("uv", "run", "python", "scripts/check.py", cwd=project, check=False)

    assert completed.returncode != 0
    assert "Conflict markers found" in completed.stderr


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

    models = project / "src/fleet_core/domain/models.py"
    business_change = "\n# Business-owned note retained across template updates.\n"
    models.write_text(models.read_text(encoding="utf-8") + business_change, encoding="utf-8")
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
    assert git(template, "rev-parse", "--verify", f"{updated_commit}^{{commit}}").stdout.strip() == git(
        template, "rev-parse", "--verify", "v2.0.0^{commit}"
    ).stdout.strip()
    assert business_change.strip() in models.read_text(encoding="utf-8")
    assert "Template release: v2" in (project / "docs/architecture.md").read_text(encoding="utf-8")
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
