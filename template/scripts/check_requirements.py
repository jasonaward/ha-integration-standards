"""The manifest's requirements: write them for pip-audit, and warn about newer versions.

Dependabot doesn't read Home Assistant's manifest.json, so CI runs this weekly and on
every push (6.2.4 of the integration standard):

    python scripts/check_requirements.py requirements-manifest.txt
    pip-audit --strict --requirement requirements-manifest.txt

A known vulnerability fails pip-audit. A newer release of a pinned requirement only
warns here: updating it is a decision, taken in a release.
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

from packaging.requirements import Requirement
from packaging.version import Version

PYPI = "https://pypi.org/pypi/{}/json"


def manifest_requirements(root: Path) -> list[str]:
    manifests = sorted(root.glob("custom_components/*/manifest.json"))
    if len(manifests) != 1:
        sys.exit(f"Expected one custom_components/*/manifest.json, found {len(manifests)}")
    return list(json.loads(manifests[0].read_text(encoding="utf-8")).get("requirements", []))


def newest(name: str, include_prereleases: bool) -> Version | None:
    with urllib.request.urlopen(PYPI.format(name), timeout=30) as response:  # noqa: S310
        releases = json.load(response)["releases"]
    versions = [
        Version(v)
        for v, files in releases.items()
        if files and not all(f.get("yanked") for f in files)
    ]
    versions = [v for v in versions if include_prereleases or not v.is_prerelease]
    return max(versions, default=None)


def main() -> int:
    if len(sys.argv) != 2:
        sys.exit("Usage: check_requirements.py OUTPUT")
    requirements = manifest_requirements(Path.cwd())
    Path(sys.argv[1]).write_text("".join(f"{r}\n" for r in requirements), encoding="utf-8")
    if not requirements:
        print("The manifest has no requirements.")
    for line in requirements:
        requirement = Requirement(line)
        pinned = [s.version for s in requirement.specifier if s.operator == "=="]
        if not pinned:
            print(f"::error::{line} isn't pinned with == (2.3)")
            return 1
        current = Version(pinned[0])
        try:
            latest = newest(requirement.name, include_prereleases=current.is_prerelease)
        except urllib.error.HTTPError as err:
            print(f"::error::{requirement.name} isn't on PyPI ({err.code}); release it first")
            return 1
        if latest is not None and latest > current:
            print(f"::warning::{requirement.name} {latest} is out; the manifest pins {current}")
        else:
            print(f"{requirement.name} {current} is the newest release.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
