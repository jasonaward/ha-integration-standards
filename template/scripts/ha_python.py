"""Print the Python version a Home Assistant release needs (standard 7.3.1).

Given the packages a test job installs, works out which Home Assistant release pip will
install (an exact pin, or the newest release, or with --pre the newest beta), reads the
Python it requires from PyPI, and prints the lowest major.minor it allows, so the tests
follow Home Assistant when it moves to a newer Python. With --next, prints the one
after, for the early-warning job. Standard library only: it runs before Python is set up.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request

PYPI = "https://pypi.org/pypi/homeassistant/json"
PINNED = re.compile(
    r"(?:^|\s)(?:pytest-)?homeassistant(?:\[[\w,-]+\])?==(\d{4}\.\d+\.\d+(?:b\d+)?)"
)


def version_key(version: str) -> tuple[int, int, int, float]:
    """Sort key for a Home Assistant version; a release sorts after its betas."""
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:b(\d+))?", version)
    if match is None:
        return (0, 0, 0, 0)
    beta = float(match[4]) if match[4] else float("inf")
    return (int(match[1]), int(match[2]), int(match[3]), beta)


def target(packages: str, pre: bool, data: dict) -> str:
    """The Home Assistant version the packages resolve to."""
    pinned = PINNED.search(packages)
    if pinned:
        return pinned[1]
    if not pre:
        return data["info"]["version"]
    candidates = [v for v, files in data["releases"].items() if files and "dev" not in v]
    return max(candidates, key=version_key)


def lowest_python(requires: str) -> tuple[int, int]:
    """The lowest major.minor a Requires-Python string allows (">=3.14.2" -> 3.14)."""
    match = re.search(r">=\s*(\d+)\.(\d+)", requires or "")
    if match is None:
        raise ValueError(f"can't read a minimum Python from {requires!r}")
    return int(match[1]), int(match[2])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("packages", help="what the job installs, as passed to pip")
    parser.add_argument("--pre", action="store_true", help="the newest beta, too")
    parser.add_argument("--next", action="store_true", help="the Python after that one")
    args = parser.parse_args(argv)
    with urllib.request.urlopen(PYPI, timeout=30) as response:  # noqa: S310 (fixed URL)
        data = json.load(response)
    version = target(args.packages, args.pre, data)
    release = data["releases"].get(version) or []
    if not release:
        with urllib.request.urlopen(  # noqa: S310 (fixed host)
            f"https://pypi.org/pypi/homeassistant/{version}/json", timeout=30
        ) as response:
            requires = json.load(response)["info"]["requires_python"]
    else:
        requires = release[0].get("requires_python") or data["info"]["requires_python"]
    major, minor = lowest_python(requires)
    if args.next:
        minor += 1
    print(f"{major}.{minor}")
    print(f"Home Assistant {version} requires Python {requires}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
