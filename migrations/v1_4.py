"""Preserve customized retired paths for explicit review before Copier removes them."""

import subprocess
import sys
from pathlib import Path

import yaml
from jinja2 import Environment, StrictUndefined

source = Path(sys.argv[1])
answers = yaml.safe_load(Path(".copier-answers.yml").read_text())
package = answers["package_name"]
root = Path("src") / package
paths = list((root / "modules/task/presentation").rglob("*"))
paths += list((root / "entrypoints").rglob("*"))
paths += [Path("tests/test_handler.py")]
env = Environment(keep_trailing_newline=True, undefined=StrictUndefined)
for path in paths:
    if (
        "__pycache__" in path.parts
        or path.suffix in {".pyc", ".pyo"}
        or path.name == ".DS_Store"
    ):
        continue
    if not path.is_file():
        continue
    relative = path.as_posix().replace(f"src/{package}/", "src/{{ package_name }}/")
    if "/entrypoints/" in relative:
        relative = relative.replace(
            "/entrypoints/", "/{% if interface == 'http' %}entrypoints{% endif %}/"
        )
    if relative.endswith("/presentation/http.py"):
        relative = relative.replace(
            "http.py", "{% if interface == 'http' %}http.py{% endif %}"
        )
    stock = subprocess.run(
        ["git", "-C", str(source), "show", f"v1.3.0:template/{relative}"],
        capture_output=True,
        check=False,
    )
    original = (
        env.from_string(stock.stdout.decode()).render(**answers).encode()
        if stock.returncode == 0
        else None
    )
    if path.read_bytes() != original:
        destination = Path(".template-upgrade-review") / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            raise SystemExit(f"Review backup already exists: {destination}")
        destination.write_bytes(path.read_bytes())
        print(f"Customized retired path preserved for review: {destination}")
