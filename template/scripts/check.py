from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache"}
LEGACY_LAYER_DIRS = ("application", "domain", "infrastructure", "presentation")


def ensure_no_conflicts() -> None:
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
    for path in ROOT.rglob("*"):
        if not path.is_file() or path == Path(__file__) or SKIP_PARTS.intersection(path.parts):
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        if any(line.startswith(markers) for line in lines):
            conflicts.append(str(path.relative_to(ROOT)))
    if conflicts:
        raise SystemExit("Conflict markers found in: " + ", ".join(conflicts))

    rejected = [str(path.relative_to(ROOT)) for path in ROOT.rglob("*.rej")]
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
