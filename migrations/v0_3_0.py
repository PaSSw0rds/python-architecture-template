from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Literal

STANDARD_FILES = {
    "domain/__init__.py": "modules/task/domain/__init__.py",
    "domain/models.py": "modules/task/domain/models.py",
    "application/__init__.py": "modules/task/application/__init__.py",
    "application/dto.py": "modules/task/application/dto.py",
    "application/errors.py": "modules/task/application/errors.py",
    "application/ports.py": "modules/task/application/ports.py",
    "application/services.py": "modules/task/application/create_task.py",
    "infrastructure/__init__.py": "modules/task/infrastructure/__init__.py",
    "infrastructure/clock.py": "modules/task/infrastructure/clock.py",
    "infrastructure/repositories.py": "modules/task/infrastructure/repositories.py",
    "presentation/__init__.py": "modules/task/presentation/__init__.py",
    "presentation/handlers.py": "modules/task/presentation/handlers.py",
}


def git_move(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["git", "mv", str(source), str(destination)],
        check=True,
    )


def package_root(package_name: str) -> Path:
    if package_name:
        return Path("src") / package_name
    candidates = [path for path in Path("src").iterdir() if path.is_dir()]
    if len(candidates) != 1:
        raise SystemExit("Cannot identify the generated package under src/")
    return candidates[0]


def rewrite_source(source: str, package_name: str) -> str:
    replacements = {
        f"{package_name}.application.services": (
            f"{package_name}.modules.task.application.create_task"
        ),
        f"{package_name}.application": f"{package_name}.modules.task.application",
        f"{package_name}.domain": f"{package_name}.modules.task.domain",
        f"{package_name}.infrastructure": f"{package_name}.modules.task.infrastructure",
        f"{package_name}.presentation": f"{package_name}.modules.task.presentation",
    }
    updated = source
    for old, new in replacements.items():
        updated = updated.replace(old, new)
    old_handler_imports = "\n".join(
        (
            f"from {package_name}.modules.task.application.dto import CreateTaskCommand",
            f"from {package_name}.modules.task.application.errors import TaskAlreadyExistsError",
            f"from {package_name}.modules.task.application.create_task import CreateTaskService",
        )
    )
    new_handler_imports = "\n".join(
        (
            f"from {package_name}.modules.task.application.create_task import CreateTaskService",
            f"from {package_name}.modules.task.application.dto import CreateTaskCommand",
            f"from {package_name}.modules.task.application.errors import TaskAlreadyExistsError",
        )
    )
    return updated.replace(old_handler_imports, new_handler_imports)


def rewrite_module_imports(package: Path) -> None:
    package_name = package.name
    for path in (package / "modules" / "task").rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        updated = rewrite_source(source, package_name)
        if updated != source:
            path.write_text(updated, encoding="utf-8")
    subprocess.run(
        ["git", "add", str(package / "modules" / "task")],
        check=True,
    )


def preserve_user_only_conflicts(path: Path) -> bool:
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    resolved: list[str] = []
    index = 0
    changed = False
    while index < len(lines):
        if not lines[index].startswith("<<<<<<< before updating"):
            resolved.append(lines[index])
            index += 1
            continue
        separator = next(
            (
                position
                for position in range(index + 1, len(lines))
                if lines[position].startswith("=======")
            ),
            None,
        )
        end = next(
            (
                position
                for position in range((separator or index) + 1, len(lines))
                if lines[position].startswith(">>>>>>> after updating")
            ),
            None,
        )
        if separator is None or end is None:
            return False
        before = lines[index + 1 : separator]
        after = lines[separator + 1 : end]
        before_has_content = any(line.strip() for line in before)
        after_has_content = any(line.strip() for line in after)
        if before_has_content and after_has_content:
            resolved.extend(lines[index : end + 1])
        elif after_has_content:
            resolved.extend(after)
            changed = True
        else:
            resolved.extend(before)
            changed = True
        index = end + 1
    if changed:
        path.write_text("".join(resolved), encoding="utf-8")
    return changed and not any(
        line.startswith(("<<<<<<<", "=======", ">>>>>>>")) for line in resolved
    )


def resolve_safe_conflicts(package: Path) -> None:
    resolved = [
        path
        for path in package.rglob("*.py")
        if path.is_file() and preserve_user_only_conflicts(path)
    ]
    if resolved:
        subprocess.run(["git", "add", *(str(path) for path in resolved)], check=True)


def stock_manifest() -> Path:
    git_dir = Path(
        subprocess.run(
            ["git", "rev-parse", "--git-dir"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    )
    return git_dir / "copier-v030-stock"


def answers_field(name: str) -> str | None:
    path = Path(".copier-answers.yml")
    if not path.is_file():
        return None
    prefix = f"{name}:"
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(prefix):
            value = line[len(prefix) :].strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
                value = value[1:-1]
            return value or None
    return None


def record_migrated_stock(package_name: str) -> None:
    """Hash the old template after the same mechanical import rewrite.

    The digest is the pristine migrated file, not the user's working copy.
    A later conflict matches it only when the project still contains stock.
    """
    if not package_name:
        return
    source = answers_field("_src_path")
    commit = answers_field("_commit")
    if source is None or commit is None:
        return
    template = Path(source)
    if not template.is_absolute():
        template = Path.cwd() / template
    lines: list[str] = []
    package = package_root(package_name)
    for old_relative, new_relative in STANDARD_FILES.items():
        spec = f"{commit}:template/src/{{{{ package_name }}}}/{old_relative}"
        original = subprocess.run(
            ["git", "-C", str(template), "show", spec],
            capture_output=True,
        )
        if original.returncode != 0:
            continue
        rendered = original.stdout.decode().replace("{{ package_name }}", package_name)
        migrated = rewrite_source(rendered, package_name)
        digest = subprocess.run(
            ["git", "hash-object", "--stdin"],
            input=migrated.encode(),
            check=True,
            capture_output=True,
        ).stdout.decode().strip()
        destination = package / new_relative
        lines.append(f"{digest} {destination.as_posix()}")
    stock_manifest().write_text("\n".join(lines) + ("\n" if lines else ""))


def take_template_for_unmodified_stock() -> None:
    """Use the new template when a conflict is only the stock import rewrite."""
    manifest = stock_manifest()
    if not manifest.is_file():
        return
    entries = [line.split(" ", 1) for line in manifest.read_text().splitlines() if line]
    manifest.unlink()
    for digest, relative in entries:
        # Copier records the pre-update project blob at stage 2.
        current = subprocess.run(
            ["git", "rev-parse", f":2:{relative}"],
            capture_output=True,
            text=True,
        )
        if current.returncode != 0 or current.stdout.strip() != digest:
            continue
        blob = subprocess.run(["git", "show", f":3:{relative}"], capture_output=True)
        if blob.returncode != 0:
            continue
        path = Path(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob.stdout)
        subprocess.run(["git", "add", "--", relative], check=True)


def main(package_name: str, stage: Literal["before", "after"]) -> None:
    package = package_root(package_name)
    if stage == "before":
        for old_relative, new_relative in STANDARD_FILES.items():
            source = package / old_relative
            destination = package / new_relative
            if source.is_file() and not destination.exists():
                git_move(source, destination)
        rewrite_module_imports(package)
        record_migrated_stock(package.name)
    else:
        take_template_for_unmodified_stock()
        resolve_safe_conflicts(package)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in {"before", "after"}:
        raise SystemExit("usage: v0_3_0.py PACKAGE_NAME {before,after}")
    main(sys.argv[1], sys.argv[2])
