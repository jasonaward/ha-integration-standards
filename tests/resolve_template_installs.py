"""Check that every test job of a generated project can install what it asks for.

Generates a project for a minimum before and after Home Assistant 2026.11, reads each
job's packages from its tests.yml, and resolves them with uv, without installing. The
jobs install with pip; uv only stands in as a fast resolver here.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml
from copier import run_copy

ROOT = Path(__file__).resolve().parent.parent
MIN_PYTEST = 8  # older versions can't load tests on Python 3.14
ANSWERS = {
    "owner": "acme-fan",
    "author": "Alex Example",
    "public_email": "hello@fans.example",
    "domain": "acme_heater",
    "product": "Acme Heater",
    "company": "Acme",
    "trademarks": "Acme",
    "device": "heater",
    "equipment": "heaters",
    "description": "The Acme Heater is a heater.",
    "website": "https://www.acme.example",
    "first_date": "2026-11-19",
}


def resolve(project: Path, packages: str, prerelease: str, exact: str | None) -> str | None:
    """None if the packages resolve (to Home Assistant `exact`, if given), else the error."""
    tokens = packages.split()
    lines = []
    while tokens:
        item = tokens.pop(0)
        lines.append(f"-r {tokens.pop(0)}" if item == "-r" else item)
    wanted = project / "wanted.in"
    wanted.write_text("\n".join(lines) + "\n")
    result = subprocess.run(
        ["uv", "pip", "compile", "--quiet", "--no-header", "--python-version", "3.14.6",
         f"--prerelease={prerelease}", str(wanted)],
        cwd=project, capture_output=True, text=True, check=False,
    )  # fmt: skip
    if result.returncode != 0:
        return result.stderr.strip()
    if exact and f"\nhomeassistant=={exact}\n" not in f"\n{result.stdout}":
        return f"resolved to another Home Assistant than {exact}:\n{result.stdout}"
    # A missing test build can make pip fall back to one years old, with a pytest that
    # can't load tests on Python 3.14; that still "resolves".
    pytest = re.search(r"^pytest==(\d+)\.", result.stdout, re.MULTILINE)
    if pytest is None or int(pytest[1]) < MIN_PYTEST:
        return f"resolved to an old test package (pytest {pytest[1] if pytest else '?'})"
    return None


def main() -> int:
    failures = 0
    for minimum in ("2026.3.1", "2026.11.0"):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            run_copy(
                str(ROOT),
                project,
                data={**ANSWERS, "minimum_ha": minimum},
                defaults=True,
                unsafe=True,
                quiet=True,
                vcs_ref="HEAD",
            )
            workflow = yaml.safe_load((project / ".github/workflows/tests.yml").read_text())
            for job in workflow["jobs"]["pytest"]["strategy"]["matrix"]["include"]:
                exact = minimum if job["name"].startswith("minimum") else None
                error = resolve(project, job["packages"], job["prerelease"], exact)
                status = "ok" if error is None else f"FAILS\n{error}"
                print(f"minimum {minimum}, {job['name']}: {status}")
                failures += error is not None
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
