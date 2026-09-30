from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    ".pyright",
}
LEGACY_LAYER_DIRS = ("application", "domain", "infrastructure", "presentation")


def iter_project_files() -> Iterator[Path]:
    """Yield project files without descending into VCS, virtualenv, or tool caches."""
    script = Path(__file__)
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [name for name in dirnames if name not in SKIP_DIRS]
        for name in filenames:
            path = Path(dirpath) / name
            if path != script:
                yield path


def ensure_no_conflicts() -> None:
    review = ROOT / ".template-upgrade-review"
    if review.exists() and any(path.is_file() for path in review.rglob("*")):
        raise SystemExit("Customized retired code requires review: .template-upgrade-review")
    git = subprocess.run(
        ["git", "diff", "--name-only", "--diff-filter=U"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if git.returncode == 0 and git.stdout.strip():
        raise SystemExit(f"Unresolved Git entries:\n{git.stdout}")

    markers = ("<" * 7, "=" * 7, ">" * 7)
    conflicts: list[str] = []
    rejected: list[str] = []
    for path in iter_project_files():
        relative = str(path.relative_to(ROOT))
        if path.suffix == ".rej":
            rejected.append(relative)
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        if any(line.startswith(markers) for line in lines):
            conflicts.append(relative)
    if conflicts:
        raise SystemExit("Conflict markers found in: " + ", ".join(conflicts))
    if rejected:
        raise SystemExit("Rejected patch files found: " + ", ".join(sorted(rejected)))


def ensure_module_first_layout() -> None:
    source_roots = tuple((ROOT / "src").glob("*"))
    legacy = [
        str(path.relative_to(ROOT))
        for source_root in source_roots
        for name in LEGACY_LAYER_DIRS
        if (path := source_root / name).exists()
    ]
    if legacy:
        raise SystemExit(
            "Legacy top-level architecture directories remain: "
            + ", ".join(sorted(legacy))
            + ". Move owned code under modules/<business> and remove duplicate implementations."
        )


def run(*command: str) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def main() -> None:
    ensure_no_conflicts()
    ensure_module_first_layout()
    run("uv", "run", "ruff", "check", ".")
    run("uv", "run", "ruff", "format", "--check", ".")
    run("uv", "run", "pyright")
    run("uv", "run", "pytest")
    run("uv", "run", "lint-imports")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
