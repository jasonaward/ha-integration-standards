"""Home Assistant developer blog posts that name what an integration imports.

Not run by anything: kept for when it's wanted (see ../README.md). Standard library only.
"""

from __future__ import annotations

import argparse
import ast
import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

FEED = "https://developers.home-assistant.io/blog/rss.xml"
FEED_LIMIT = 4 * 1024 * 1024
# Names too common in the blog to mean anything on their own.
COMMON = {"HomeAssistant", "callback", "Platform", "ConfigEntry"}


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("root", help="the project's working copy")
    parser.add_argument("--days", type=int, default=8)
    args = parser.parse_args(argv)
    with urllib.request.urlopen(FEED, timeout=30) as response:
        data = response.read(FEED_LIMIT + 1)
    since = datetime.now(UTC) - timedelta(days=args.days)
    posts = matching_posts(read_feed(data), imported_names(Path(args.root)), since)
    for post in posts:
        print(f"{post['title']} ({post['date']}): {post['link']}: {', '.join(post['names'])}")
    print(f"{len(posts)} matching post(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
