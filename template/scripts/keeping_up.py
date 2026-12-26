"""Keep up with Home Assistant, and tell the maintainer (standard 7.5).

Three steps, run by .github/workflows/keeping-up.yml:

- ``probe``: after a test run, record its outcome, the Home Assistant and Python
  versions, and the deprecated uses Home Assistant reported (tests/conftest.py writes
  them to the file in KEEPING_UP_DEPRECATIONS instead of failing).
- ``blog``: read Home Assistant's developer blog feed and keep the posts that name a
  module or name the integration imports.
- ``issues``: turn what the other steps found into issues labeled ``keeping-up``: one
  per finding, updated rather than duplicated, and closed once the problem is gone.
  It never changes code.

Text from outside (feed entries, test output) is passed to ``gh`` as data, never through
a shell. Standard library only.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

FEED = "https://developers.home-assistant.io/blog/rss.xml"
FEED_LIMIT = 4 * 1024 * 1024
LABEL = "keeping-up"
MARKER = re.compile(r"<!-- keeping-up:(.+?) -->")
# Names too common in the blog to mean anything on their own.
COMMON = {"HomeAssistant", "callback", "Platform", "ConfigEntry"}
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


# ---------------------------------------------------------------------------- blog


def imported_names(root: Path) -> set[str]:
    """The Home Assistant modules and names the integration imports."""
    names: set[str] = set()
    for path in root.glob("custom_components/*/**/*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("homeassistant"):
                names.add(node.module or "")
                names.update(alias.name for alias in node.names)
            elif isinstance(node, ast.Import):
                names.update(
                    alias.name for alias in node.names if alias.name.startswith("homeassistant")
                )
    return {n for n in names if n not in COMMON and len(n) >= 6}


def read_feed(data: bytes) -> list[dict[str, str]]:
    """Entries of an RSS feed, refusing a document type (which entities need)."""
    if len(data) > FEED_LIMIT or b"<!DOCTYPE" in data[:4096].upper():
        raise ValueError("unexpected feed")
    root = ET.fromstring(data)  # noqa: S314 (no DTD, size-capped)
    entries = []
    for item in root.iter("item"):
        text = " ".join(
            (item.findtext(tag) or "")
            for tag in ("title", "description", "{http://purl.org/rss/1.0/modules/content/}encoded")
        )
        entries.append(
            {
                "title": (item.findtext("title") or "").strip(),
                "link": (item.findtext("link") or "").strip(),
                "date": (item.findtext("pubDate") or "").strip(),
                "text": html.unescape(re.sub(r"<[^>]+>", " ", text)),
            }
        )
    return entries


def matching_posts(
    entries: list[dict[str, str]], names: set[str], since: datetime
) -> list[dict[str, object]]:
    found = []
    for entry in entries:
        try:
            published = parsedate_to_datetime(entry["date"])
        except ValueError:  # an unreadable date
            continue
        if published < since:
            continue
        hits = sorted(
            n for n in names if re.search(rf"(?<![\w.]){re.escape(n)}(?![\w])", entry["text"])
        )
        if hits:
            found.append(
                {
                    "title": entry["title"],
                    "link": entry["link"],
                    "date": entry["date"],
                    "names": hits,
                }
            )
    return found


def blog(args: argparse.Namespace) -> int:
    with urllib.request.urlopen(FEED, timeout=30) as response:  # noqa: S310 (fixed URL)
        data = response.read(FEED_LIMIT + 1)
    since = datetime.now(UTC) - timedelta(days=args.days)
    posts = matching_posts(read_feed(data), imported_names(Path(args.root)), since)
    Path(args.out).write_text(json.dumps(posts, indent=2), encoding="utf-8")
    print(f"{len(posts)} matching post(s)")
    return 0


# -------------------------------------------------------------------------- issues


def _clean(text: str, limit: int = 200) -> str:
    return re.sub(r"\s+", " ", text).strip()[:limit]


def findings(directory: Path) -> dict[str, dict[str, str]]:
    """What the probes and the blog step found, by a stable key."""
    found: dict[str, dict[str, str]] = {}
    for path in sorted(directory.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "outcome" in data:
            name = data["name"]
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
                        "title": "Deprecated use reported by Home Assistant "
                        + data["home_assistant"],
                        "body": "Home Assistant reported this while the tests ran:\n\n"
                        f"```text\n{message[:2000]}\n```",
                    },
                )
        elif isinstance(data, list):
            for post in data:
                found[f"blog:{post['link']}"] = {
                    "title": f"Developer blog: {_clean(post['title'], 120)}",
                    "body": f"[{_clean(post['title'])}]({post['link']}) ({post['date']}) "
                    f"names what the integration imports: "
                    f"{', '.join('`' + _clean(n, 80) + '`' for n in post['names'])}.",
                }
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
    for key, issue in open_by_key.items():
        if key not in found and not key.startswith("blog:"):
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
    b = sub.add_parser("blog")
    b.add_argument("--root", default=".")
    b.add_argument("--days", type=int, default=8)
    b.add_argument("--out", required=True)
    i = sub.add_parser("issues")
    i.add_argument("--dir", required=True)
    i.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    return {"probe": probe, "blog": blog, "issues": issues}[args.step](args)


if __name__ == "__main__":
    sys.exit(main())
