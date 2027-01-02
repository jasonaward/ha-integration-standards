"""Keep up with Home Assistant, and tell the maintainer (standard 7.3).

Two steps, run by .github/workflows/keeping-up.yml:

- ``probe``: after a test run, record its outcome, the Home Assistant and Python
  versions, and the deprecated uses Home Assistant reported (tests/conftest.py writes
  them to the file in KEEPING_UP_DEPRECATIONS instead of failing).
- ``issues``: turn what the probes found into issues labeled ``keeping-up``: one
  per finding, updated rather than duplicated, and closed once the problem is gone.
  It never changes code.

Text from outside (test output) is passed to ``gh`` as data, never through
a shell. Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

LABEL = "keeping-up"
MARKER = re.compile(r"<!-- keeping-up:(.+?) -->")
PROBES = {
    "latest": "the newest Home Assistant release",
    "beta": "the newest Home Assistant beta",
    "next-python": "the next Python version",
}


# --------------------------------------------------------------------------- probe


def probe(args: argparse.Namespace) -> int:
    reported = Path(os.environ.get("KEEPING_UP_DEPRECATIONS", "/nonexistent"))
    lines = reported.read_text(encoding="utf-8").splitlines() if reported.is_file() else []
    result = {
        "name": args.name,
        "outcome": args.outcome,
        "home_assistant": args.home_assistant,
        "python": args.python,
        "deprecations": sorted({line.strip() for line in lines if line.strip()}),
    }
    Path(args.out).write_text(json.dumps(result, indent=2), encoding="utf-8")
    return 0


# -------------------------------------------------------------------------- issues


def results(directory: Path) -> dict[str, dict]:
    """What each probe that reported wrote, by its name."""
    read = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(directory.rglob("*.json"))]
    return {data["name"]: data for data in read if isinstance(data, dict) and "outcome" in data}


def gone(key: str, probes: dict[str, dict]) -> bool:
    """Whether the probes that would find this again ran, so not finding it means it's gone."""
    kind, _, name = key.partition(":")
    if kind == "tests":
        return name in probes
    return kind == "deprecation" and all(
        probes.get(name, {}).get("outcome") == "success" for name in ("latest", "beta")
    )


def findings(directory: Path) -> dict[str, dict[str, str]]:
    """What the probes found, by a stable key."""
    found: dict[str, dict[str, str]] = {}
    for name, data in results(directory).items():
        where = PROBES.get(name, name)
        versions = f"Home Assistant {data['home_assistant']}, Python {data['python']}"
        if data["outcome"] != "success":
            found[f"tests:{name}"] = {
                "title": f"Tests fail on {where} ({versions})",
                "body": f"The tests failed on {where} ({versions}). See the latest "
                "**Keeping up** workflow run for the log.",
            }
        for message in data["deprecations"]:
            key = "deprecation:" + hashlib.sha256(message.encode()).hexdigest()[:12]
            found.setdefault(
                key,
                {
                    "title": "Deprecated use reported by Home Assistant " + data["home_assistant"],
                    "body": "Home Assistant reported this while the tests ran:\n\n"
                    f"```text\n{message[:2000]}\n```",
                },
            )
    return found


def gh(*args: str, dry_run: bool = False) -> str:
    if dry_run:
        print("gh", *args)
        return "[]"
    # A list, never a shell: text from outside is passed to gh as data.
    return subprocess.run(  # noqa: S603
        ["gh", *args],  # noqa: S607 (gh is on the runner's PATH)
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def issues(args: argparse.Namespace) -> int:
    found = findings(Path(args.dir))
    dry = args.dry_run
    gh("label", "create", LABEL, "--force", "--color", "fbca04", dry_run=dry)
    existing = json.loads(
        gh(
            "issue",
            "list",
            "--label",
            LABEL,
            "--state",
            "open",
            "--limit",
            "500",
            "--json",
            "number,title,body",
            dry_run=dry,
        )
    )
    open_by_key = {}
    for issue in existing:
        marker = MARKER.search(issue.get("body") or "")
        if marker:
            open_by_key[marker[1]] = issue
    for key, finding in found.items():
        body = f"{finding['body']}\n\n<!-- keeping-up:{key} -->\n"
        issue = open_by_key.get(key)
        if issue is None:
            gh(
                "issue",
                "create",
                "--label",
                LABEL,
                "--title",
                finding["title"],
                "--body",
                body,
                dry_run=dry,
            )
        elif issue["body"] != body or issue["title"] != finding["title"]:
            gh(
                "issue",
                "edit",
                str(issue["number"]),
                "--title",
                finding["title"],
                "--body",
                body,
                dry_run=dry,
            )
    probes = results(Path(args.dir))
    for key, issue in open_by_key.items():
        if key not in found and gone(key, probes):
            gh(
                "issue",
                "close",
                str(issue["number"]),
                "--comment",
                "No longer found by the Keeping up workflow.",
                dry_run=dry,
            )
    print(f"{len(found)} finding(s)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="step", required=True)
    p = sub.add_parser("probe")
    p.add_argument("--name", required=True, choices=sorted(PROBES))
    p.add_argument("--outcome", required=True)
    p.add_argument("--home-assistant", required=True)
    p.add_argument("--python", required=True)
    p.add_argument("--out", required=True)
    i = sub.add_parser("issues")
    i.add_argument("--dir", required=True)
    i.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    return {"probe": probe, "issues": issues}[args.step](args)


if __name__ == "__main__":
    sys.exit(main())
