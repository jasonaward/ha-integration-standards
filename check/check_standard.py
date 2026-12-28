#!/usr/bin/env python3
"""Check a project against the Home Assistant integration standard.

    python check/check_standard.py PATH_TO_PROJECT

Errors are **must** rules that aren't met; warnings are _should_ rules. Exits 1 when
there are errors. Uses only the Python standard library (3.12 or later). The standard
text the README must contain is read from STANDARD.md next to this script, so the check
always matches the version of the standard it comes with.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import struct
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import date
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
STANDARD = HERE.parent / "STANDARD.md"
RULES = STANDARD.with_name("RULES.md")
LICENSE = HERE.parent / "LICENSE"

OWNER = "jasonaward"
AUTHOR = "Jason Ward"
VERSION = re.compile(r"^0\.(0|[1-9]\d*)\.(0|[1-9]\d*)(b[1-9]\d*)?$")
HA_VERSION = re.compile(r"^20\d\d\.\d{1,2}\.\d+(b0)?$")
PINNED = re.compile(r"^[A-Za-z0-9_.\-]+(\[[A-Za-z0-9_,.\-]+\])?==[A-Za-z0-9_.+!\-]+$")

QUALITY_SCALE = {
    "bronze": [
        "action-setup", "appropriate-polling", "brands", "common-modules",
        "config-flow", "config-flow-test-coverage", "dependency-transparency",
        "docs-actions", "docs-conditions", "docs-high-level-description",
        "docs-installation-instructions", "docs-removal-instructions", "docs-triggers",
        "entity-event-setup", "entity-unique-id",
        "has-entity-name", "runtime-data", "test-before-configure", "test-before-setup",
        "unique-config-entry",
    ],
    "silver": [
        "action-exceptions", "config-entry-unloading", "docs-configuration-parameters",
        "docs-installation-parameters", "entity-unavailable", "integration-owner",
        "log-when-unavailable", "parallel-updates", "reauthentication-flow", "test-coverage",
    ],
    "gold": [
        "devices", "diagnostics", "discovery", "discovery-update-info", "docs-data-update",
        "docs-examples", "docs-known-limitations", "docs-supported-devices",
        "docs-supported-functions", "docs-troubleshooting", "docs-use-cases",
        "dynamic-devices", "entity-category", "entity-device-class",
        "entity-disabled-by-default", "entity-translations", "exception-translations",
        "icon-translations", "reconfiguration-flow", "repair-issues", "stale-devices",
    ],
    "platinum": ["async-dependency", "inject-websession", "strict-typing"],
}  # fmt: skip

NOREPLY = re.compile(r"@users\.noreply\.github\.com$", re.IGNORECASE)
TRAILER = re.compile(
    r"^(Co-Authored-By|Signed-off-by|Claude-Session):", re.IGNORECASE | re.MULTILINE
)

# (heading pattern, required); "cloud" means required when the integration uses a service.
README_SECTIONS: list[tuple[str, bool | str]] = [
    (r"Use cases", True),
    (r"Supported devices", True),
    (r"Unsupported devices", True),
    (r"Prerequisites", True),
    (r"Installation", True),
    (r"Configuration", True),
    (r"Configuration options", True),
    (r"Supported functionality", True),
    (r"Triggers", False),
    (r"Conditions", False),
    (r"Actions", False),
    (r"Examples", True),
    (r"Data updates", True),
    (r"Load on .+", "cloud"),
    (r"Security and privacy", True),
    (r"(.+ )?[Ss]afety", False),
    (r"Known limitations", True),
    (r"Troubleshooting", True),
    (r"Removing the integration", True),
    (r"Development", True),
    (r"Acknowledgments", False),
    (r"License and disclaimer", True),
]

# Files every project has, with the rule each carries out: the most specific one, so an
# exception for 7.1 can't cover a file that a never-excepted rule needs (8.4).
REQUIRED_FILES = {
    "README.md": "5.1",
    "CHANGELOG.md": "4.2",
    "LICENSE": "7.1",
    "NOTICE": "7.1",
    "SECURITY.md": "6.2.1",
    "CONTRIBUTING.md": "7.1",
    "CODE_OF_CONDUCT.md": "7.1",
    "hacs.json": "2.4",
    ".gitignore": "6.1.5",
    ".standard-version": "8.3",
    ".github/CODEOWNERS": "7.1",
    ".github/pull_request_template.md": "7.1",
    ".github/dependabot.yml": "6.2.2",
    ".github/ISSUE_TEMPLATE/config.yml": "7.1",
    "requirements_test.txt": "2.6",
    "requirements_ci.txt": "2.6",
}
GITIGNORE = [
    "answers.json", "config_entry-*.json", "*.har", "*.flow", "*.pcap", "*.log",
    "secrets.yaml", ".env",
]  # fmt: skip
# Home Assistant releases the retired pytest-homeassistant-custom-component has no build
# for, since 2026.3 (from 2026.11, Home Assistant's own pytest-homeassistant has them all).
NO_TEST_BUILD = {"2026.3.0"}
# The standard's should: a minimum no older than about 12 months (2.7).
MINIMUM_MAX_AGE_MONTHS = 12
# Files in the integration's folder.
INTEGRATION_FILES = {
    "manifest.json": "2.3",
    "quality_scale.yaml": "2.1",
    "translations/en.json": "7.1",
}
# Workflows a project must have (section 7), by file name.
REQUIRED_WORKFLOWS = {
    "tests.yml": "2.6",
    "validate.yml": "2.6",
    "codeql.yml": "6.2.3",
    "standard.yml": "2.6",
    "release.yml": "4.3.1",
}
# Files added by later rules, with the rule each carries out, so a project adopting the
# standard can record an exception for one (8.4).
REQUIRED_BY_RULE = {
    "docs/testing.md": "6.6.1",
    "REVIEW.md": "6.7.2",
    ".github/workflows/scorecard.yml": "6.2.6",
    ".github/workflows/keeping-up.yml": "7.5",
    "scripts/keeping_up.py": "7.5",
    "scripts/ha_python.py": "7.5.1",
}
# Exceptions (8.4): where they're kept, their kinds, and the rules none may cover.
EXCEPTIONS = "docs/exceptions.md"
EXCEPTION_KINDS = ("Permanent", "Temporary", "Adopting")
NEVER_EXCEPTED = (
    "2", "3.3", "4.1", "4.3.1", "4.3.4", "6.1", "6.2.1", "6.2.2", "6.2.3", "6.2.4",
    "6.2.7",
)  # fmt: skip
# Files no exception covers, though the rest of their rules (7.1, 8.3) can have one.
NEVER_EXCEPTED_FILES = ("LICENSE", "NOTICE", ".standard-version", ".github/CODEOWNERS")
# The rule at the end of each finding.
FINDING_RULE = re.compile(r"\((\d+(?:\.\d+)*)\)$")
# The header lines of an audit report (4.3.4).
AUDIT_HEADER = ["Version:", "Standard:", "Date:", "Reviewer:", "Context:", "Live test:"]
# Headings some changelogs use inside a version's entry.
SUBSECTIONS = {
    "added", "changed", "deprecated", "removed", "fixed", "security", "breaking changes",
    "bug fixes", "features", "enhancements", "action needed", "notes", "changes", "fixes",
    "new", "new features", "improvements", "improved", "updated", "other changes",
}  # fmt: skip
LATIN = re.compile(r"\b(e\.g\.|i\.e\.|etc\.|etcetera)", re.IGNORECASE)
BRAND_REQUIRED = {
    "icon.png": 256,
    "icon@2x.png": 512,
    "dark_icon.png": 256,
    "dark_icon@2x.png": 512,
}
BRAND_LOGOS = {"logo.png": (128, 256), "logo@2x.png": (256, 512)}
ALLOWED_EMAIL = re.compile(
    r"(@(example\.(com|org|net)|[a-z0-9-]+\.example)$)|(@users\.noreply\.github\.com$)|"
    r"(^opensource@)",
    re.IGNORECASE,
)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b")
NOT_EMAIL_SUFFIX = (".png", ".svg", ".jpg", ".jpeg", ".webp", ".gif")
SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "node_modules",
}


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    notices: list[str] = field(default_factory=list)

    # Each finding ends with the one rule it's about, which an exception must cover (8.4).
    def error(self, where: str, message: str, rule: str) -> None:
        self.errors.append(f"{where}: {message} ({rule})")

    def warn(self, where: str, message: str, rule: str) -> None:
        self.warnings.append(f"{where}: {message} ({rule})")


@dataclass
class Project:
    root: Path
    report: Report
    domain: str = ""
    manifest: dict = field(default_factory=dict)
    version: str = ""
    minimum_ha: str = ""

    @property
    def repo(self) -> str:
        return "ha-" + self.domain.replace("_", "-")

    @property
    def cloud(self) -> bool:
        return str(self.manifest.get("iot_class", "")).startswith("cloud_")

    @property
    def unofficial(self) -> bool:
        return str(self.manifest.get("name", "")).endswith("(unofficial)")

    def path(self, name: str) -> Path:
        return self.root / name

    def read(self, name: str) -> str | None:
        p = self.path(name)
        return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None


# ---------------------------------------------------------------------- helpers


QUOTE = re.compile(r"^(?:>[ ]?)+")
FENCE = re.compile(r"(`{3,})[^`]*$|(~{3,})")
MARKER = re.compile(r"(?:[-*+]|(\d{1,9})[.)])(?=\s|$)")
RULER = re.compile(r"(?:(?:\*[ ]*){3,}|(?:-[ ]*){3,}|(?:_[ ]*){3,})$")
TABLE = re.compile(r"\|?[ ]*:?-+:?[ ]*(?:\|[ ]*:?-+:?[ ]*)*\|?$")
DEFINITION = re.compile(r"\[[^\]]+\]:[ ]*\S+(?:[ ]+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?$")
# The HTML that starts a block, which lasts until its closing text or a blank line.
RAW_HTML = re.compile(r"<(pre|script|style|textarea)(?=[\s>]|$)", re.IGNORECASE)
BLOCK_HTML = re.compile(
    r"</?(?:address|article|aside|base|basefont|blockquote|body|caption|center|col|colgroup|dd|"
    r"details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|footer|form|frame|frameset|h[1-6]|"
    r"head|header|hr|html|iframe|legend|li|link|main|menu|menuitem|nav|noframes|ol|optgroup|"
    r"option|p|param|section|source|summary|table|tbody|td|tfoot|th|thead|title|tr|track|ul)"
    r"(?=\s|/?>|$)",
    re.IGNORECASE,
)
ATTRIBUTE = r"\s+[a-zA-Z_:][\w.:-]*(?:\s*=\s*(?:[^\s\"'=<>`]+|'[^']*'|\"[^\"]*\"))?"
TAG = rf"<[a-zA-Z][a-zA-Z\d-]*(?:{ATTRIBUTE})*\s*/?>|</[a-zA-Z][a-zA-Z\d-]*\s*>"
INLINE = re.compile(
    r"\\([^\w\s])"  # an escaped character
    r"|(?<!`)(`+)(?!`)(.+?)(?<!`)\2(?!`)"  # code
    r"|<!--.*?--!?>"
    r"|<([a-zA-Z][a-zA-Z\d+.-]+:[^\s<>]*|[^\s<>@`]+@[^\s<>@`]+)>"  # a bare link
    rf"|{TAG}",
    re.DOTALL,
)


@dataclass
class Block:
    """A top-level heading, or a list item with the text that belongs to it."""

    level: int  # a heading's level, or 0 for a list item
    lines: list[str]
    parent: Block | None = None
    offset: int = 0
    code: bool = False  # whether the list item has a code block
    line: int = -1  # the line a heading starts on, from 0

    @property
    def text(self) -> str:
        return _inline("\n".join(self.lines))


class Markdown:
    """Headings, list items and visible text as GitHub shows them.

    Comments and code blocks aren't text. Headings and lists written in HTML are only
    text: the standard's formats are Markdown. tests/test_markdown.py compares this with
    GitHub's own parser.
    """

    def __init__(self, text: str) -> None:
        self.blocks: list[Block] = []
        self.nested: list[Block] = []  # headings in list items
        self.visible: list[str] = []  # every line that isn't in a comment or code block
        self.items: list[Block] = []  # the open list items, outermost first
        self.paragraph: list[str] = []  # the open paragraph
        self.quoted = False  # whether that paragraph is in a quote
        self.table = False
        self.empty = False  # whether the last line was a bullet without text
        self.fence = ""
        self.quoted_fence = ""  # the fence of a code block in a quote
        self.html: list[str] = []  # the open HTML block
        self.html_end = ""  # what closes it; a blank line if empty
        self.inside = 0  # how many list items the code or HTML block is in
        self.at = 0  # the current line, and the first one of the open paragraph
        self.start = 0
        for self.at, line in enumerate(text.expandtabs(4).split("\n")):
            self._line(line)
        self._close_html()

    def _text(self, content: str) -> None:
        self.visible.append(content)
        if self.items:
            self.items[-1].lines.append(content)

    def _heading(self, level: int, lines: list[str], line: int) -> None:
        (self.nested if self.items else self.blocks).append(Block(level, lines, line=line))

    def _close_html(self) -> None:
        if not self.html:
            return
        # A comment that isn't closed hides the rest of the block.
        first, *others = "\n".join(self.html).split("<!--")
        html = first + "".join(part.partition("-->")[2] for part in others)
        self.html = []
        self.visible.append(html)
        if self.items:
            shown = unescape(re.sub(r"</?[a-zA-Z][^>]*(?:>|\Z)", "", html))
            # Escaped, because Markdown's formatting isn't read inside HTML.
            self.items[-1].lines.append(re.sub(r"([^\w\s])", r"\\\1", shown))

    def _in_open_block(self, line: str, content: str, indent: int) -> bool:
        """Handle a line of an open code or HTML block."""
        if not self.fence and not self.html:
            return False
        base = self.items[self.inside - 1].offset if self.inside else 0
        if content and indent < base:  # the list item, and so its block, has ended
            self.fence = ""
            self._close_html()
            return False
        if self.fence:
            if indent - base < 4 and re.fullmatch(
                rf"{self.fence[0]}{{{len(self.fence)},}}", content
            ):
                self.fence = ""
            elif content and self.inside:
                self.items[self.inside - 1].code = True
            return True
        if not self.html_end and not content:
            self._close_html()
            return False
        self.html.append(content)
        if self.html_end and self.html_end in line.lower():
            self._close_html()
        return True

    def _line(self, line: str) -> None:
        content = line.strip()
        indent = len(line) - len(line.lstrip())
        if self._in_open_block(line, content, indent):
            return
        if self.quoted_fence:
            if content.startswith(">"):
                quote = QUOTE.sub("", content).strip()
                if re.fullmatch(rf"{self.quoted_fence[0]}{{{len(self.quoted_fence)},}}", quote):
                    self.quoted_fence = ""
                return
            self.quoted_fence = ""  # the code ends with its quote
        if not content:
            self.visible.append("")
            self.paragraph = []
            self.table = False
            if self.empty and indent < self.items[-1].offset:
                self.items.pop()  # an empty bullet ends at a blank line
            self.empty = False
            return
        self.empty = False
        depth = sum(indent >= item.offset for item in self.items)
        inner = indent - (self.items[depth - 1].offset if depth else 0)
        # Whether this line is in the open paragraph's own quote and list item.
        same = depth == len(self.items) and not self.quoted
        if inner >= 4:
            if self.paragraph:
                self._continue(content)
            else:
                del self.items[depth:]
                if self.items:
                    self.items[-1].code = True
                self.table = False
            return
        if same and any(self.paragraph) and re.fullmatch(r"=+|-+", content):
            self._heading(1 if content[0] == "=" else 2, self.paragraph, self.start)
            self.paragraph = []
            return
        if self.paragraph and same and "|" in content and TABLE.match(content):
            if _cells(self.paragraph[-1]) == _cells(content):
                self.paragraph, self.table = [], True
                return
        if not self._starts_block(content, same and bool(self.paragraph)):
            if self.paragraph:
                self._continue(content)
                return
            if self.table and depth == len(self.items):
                self._text(content)
                return
        del self.items[depth:]
        self.paragraph, self.quoted, self.table = [], False, False
        self.visible.append("")  # code can't extend from one block into the next
        while not RULER.match(content) and (marker := MARKER.match(content)):
            rest = content[marker.end() :]
            spaces = len(rest) - len(rest.lstrip())
            self.empty = not rest.strip()
            code = spaces > 4
            indent += marker.end() + (1 if code or self.empty else spaces)
            item = Block(0, [], self.items[-1] if self.items else None, indent, code)
            self.blocks.append(item)
            self.items.append(item)
            content = "" if code else rest.strip()
        if content:
            self._open(line, content)

    def _continue(self, content: str) -> None:
        if DEFINITION.match(content) and not any(self.paragraph):
            self.paragraph.append("")  # a link's address opens a paragraph but isn't shown
            self.visible.append(content)
        else:
            if not any(self.paragraph):
                self.start = self.at
            self.paragraph.append(content)
            self._text(content)

    def _starts_block(self, content: str, interrupts: bool) -> bool:
        """Whether a line starts something other than a paragraph."""
        if RULER.match(content) or _atx(content) or FENCE.match(content) or content[0] == ">":
            return True
        if marker := MARKER.match(content):
            # Only a bullet or a 1 with text can interrupt a paragraph.
            return not interrupts or (marker[1] in (None, "1") and marker.end() < len(content))
        if content.startswith("<!--") or RAW_HTML.match(content) or BLOCK_HTML.match(content):
            return True
        return not interrupts and bool(re.fullmatch(TAG, content))

    def _open(self, line: str, content: str) -> None:
        """Start the heading, quote, code, HTML or paragraph on a line."""
        if RULER.match(content):
            return
        if heading := _atx(content):
            self._text(heading[1])
            self._heading(heading[0], [heading[1]], self.at)
        elif fence := FENCE.match(content):
            self.fence, self.inside = fence[1] or fence[2], len(self.items)
        elif content[0] == ">":
            quote = QUOTE.sub("", content).strip()
            if fence := FENCE.match(quote):
                self.quoted_fence = fence[1] or fence[2]
                return
            heading = _atx(quote)
            self._text(heading[1] if heading else quote)
            plain = quote and not (RULER.match(quote) or heading)
            self.paragraph, self.quoted = [quote] if plain else [], True
        elif self._starts_block(content, False):
            raw = RAW_HTML.match(content)
            self.html_end = "-->" if content.startswith("<!--") else ""
            if raw:
                self.html_end = f"</{raw[1].lower()}>"
            self.html, self.inside = [content], len(self.items)
            if self.html_end and self.html_end in line.lower():
                self._close_html()
        else:
            self._continue(content)


def _cells(row: str) -> int:
    """How many cells a table row has."""
    return len(re.findall(r"(?<!\\)\|", row.strip().removeprefix("|").removesuffix("|"))) + 1


def _atx(content: str) -> tuple[int, str] | None:
    """A '#' heading's level and text."""
    level = len(content) - len(content.lstrip("#"))
    if not 1 <= level <= 6 or content[level : level + 1] not in ("", " "):
        return None
    text = content[level:]
    bare = text.rstrip("#")
    return level, (bare if not bare or bare.endswith(" ") else text).strip()


# Characters that would be formatting, and private ones that stand in for literal ones.
LITERAL = {ord(c): 0xE000 + i for i, c in enumerate("*_`~[]!()&")}


def _inline(text: str) -> str:
    """Markdown text without its formatting."""
    text = INLINE.sub(lambda m: (m[1] or m[3] or m[4] or "").translate(LITERAL), text)
    text = re.sub(r"!?\[([^\]]*)\](?:\([^)]*\)|\[[^\]]*\])", r"\1", text)
    # An underscore inside a word isn't formatting.
    text = unescape(re.sub(r"[*`~]|(?<![^\W_])_+|_+(?![^\W_])", "", text))
    text = text.translate({private: literal for literal, private in LITERAL.items()})
    return " ".join(text.split())


def _versions(text: str) -> tuple[list[str], list[str]]:
    """The version number at the start of each second-level heading: however the heading
    is formatted, and only those written plainly, which are the project's own entries.

    A published project adopting in place can have versions outside 4.1's format.
    """
    every, plain = [], []
    for block in Markdown(text).blocks:
        if block.level != 2:
            continue
        plain_number = re.match(r"\[?v?(\d+(?:\.\d+)+[^\s\]]*)", block.lines[0], re.IGNORECASE)
        if plain_number:
            plain.append(re.sub(r"\W+$", "", plain_number[1]))
        number = re.match(
            r"[\[(]*(?:(?:version|release) )?v?"
            r"(\d+(?:\.\d+)+(?: (?:alpha|beta|b|rc)(?: ?\d+)?(?![a-z])"
            r"|[-+.]?[a-z][a-z\d.+-]*|[-+]\d[a-z\d.+-]*)?)"
            r"(?![a-z\d]|\.\d|\s+[a-z])",  # a title that only mentions a version isn't its entry
            block.text,
            re.IGNORECASE,
        )
        if number:
            every.append(re.sub(r"\W+$", "", number[1]))
        elif plain_number:
            every.append(plain[-1])
    return every, plain


def _release_lines(text: str, version: str) -> tuple[int, int] | None:
    """The first line of a version's entry and the line after its last, as release.yml
    finds them: without reading Markdown, and past a second copy of the same heading."""
    lines = text.split("\n")
    heading = f"## {version} ("
    start = next((i for i, line in enumerate(lines) if line.startswith(heading)), None)
    if start is None:
        return None
    for i in range(start + 1, len(lines)):
        if lines[i].startswith("## ") and not lines[i].startswith(heading):
            return start, i
    return start, len(lines)


def _verdicts(text: str) -> list[str] | None:
    """The rule of each verdict with evidence under '## Exceptions'; None without the section."""
    items, inside, seen = [], False, False
    for block in Markdown(text).blocks:
        if not block.level:
            items += [block] * inside
        elif block.level <= 2:
            inside = block.level == 2 and block.text == "Exceptions"
            seen = seen or inside
    words = "(?:Keep|Change|Remove)"
    verdict = re.compile(
        rf"(?:\[[ xX]\] )?(\d+(?:\.\d+)+) ?: ?{words}\b"
        rf"(?! ?(?:, ?|/ ?|\| ?|(?:, )?or ){words}\b)(.*)"
    )
    rules = standard_rules()
    found = []
    for item in items:
        if match := verdict.match(item.text):
            # Evidence can be code, or bullets below the verdict, but not another rule's.
            evidence = [match[2]]
            for below in items:
                other = re.match(r"(\d+(?:\.\d+)+) ?:", below.text)
                if below.parent is item and not (other and other[1] in rules):
                    evidence.append(below.text)
            # A choice left open or a placeholder isn't evidence.
            empty = r"(?i)^\W*(?:todo|tbd)\b.*|\b(?:or|keep|change|remove|undecided|to do)\b"
            if item.code or any(re.search(r"\w", re.sub(empty, "", part)) for part in evidence):
                found.append(match[1])
    return found if seen else None


def _image_targets(text: str) -> list[str]:
    """The address of every image, outside comments and code."""
    text = "\n".join(Markdown(text).visible)
    # Code within one paragraph, and comments; a tag's attributes can have backticks too.
    hidden = r"(?<!`)(?P<ticks>`+)(?!`)(?:(?!\n\n).)+?(?<!`)(?P=ticks)(?!`)|<!--.*?--!?>"
    text = re.sub(rf"(?P<tag>{TAG})|{hidden}", lambda m: m["tag"] or "", text, flags=re.DOTALL)
    address = r"\s*(?:<([^>\n]*)>|([^\s)]+))"
    alt = r"!\[((?:[^\[\]]|\[[^\[\]]*\])*)\]"
    found = [m[2] or m[3] or "" for m in re.finditer(rf"{alt}\({address}", text)]
    named: dict[str, str] = {}
    for m in re.finditer(rf"(?m)^\[([^\]]+)\]:{address}", text):
        named.setdefault(" ".join(m[1].lower().split()), m[2] or m[3])  # the first one counts
    for match in re.finditer(rf"{alt}(?:\[([^\]]*)\])?(?!\()", text):
        found.append(named.get(" ".join((match[2] or match[1]).lower().split())) or "")
    for tag in re.finditer(TAG, text):
        if re.match(r"<img\s", tag[0], re.IGNORECASE):
            for m in re.finditer(
                r"""([^\s=>]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>"']+))""", tag[0]
            ):
                if m[1].lower() == "src":
                    found.append(m[2] or m[3] or m[4] or "")
                    break
    return [unescape(url).strip() for url in found if url]


def _other_badge(url: str) -> bool:
    """True for a badge that isn't an install button or Scorecard's, judged by its host."""
    try:
        parts = urlsplit(url)
        host, path = parts.hostname or "", parts.path
    except ValueError:
        host, path = "", ""
    if host == "api.scorecard.dev" or (
        host == "my.home-assistant.io" and path.startswith("/badges/")
    ):
        return False
    return "badge" in url.lower() or host == "shields.io" or host.endswith(".shields.io")


def _norm(text: str) -> str:
    """Text without quote markers and with single spaces."""
    lines = [re.sub(r"^(\s*>)+\s?", "", line) for line in text.splitlines()]
    return " ".join(" ".join(lines).split())


def _pattern(text: str, fill: dict[str, str]) -> re.Pattern[str]:
    """A regex for standard text: known placeholders filled, others matching anything."""
    for key, value in fill.items():
        text = text.replace(key, value)
    parts = re.split(r"<[A-Za-z][^<>]*>", _norm(text))
    return re.compile(".+?".join(re.escape(part) for part in parts))


def _variants(text: str) -> list[str]:
    """Standard text with its allowed forms (5.2): a single trademark, no connection."""
    forms = [text]
    if "are trademarks" in text:
        forms.append(text.replace("are trademarks", "is a trademark"))
    if re.search(r"<How it\s+connects>", text):
        forms += [re.sub(r"<How it\s+connects>\s+", "", form) for form in forms]
    return forms


def standard_sections() -> list[str]:
    """Each section of the standard to audit: its numbered subsections, or the section."""
    text = STANDARD.read_text(encoding="utf-8")
    subsections = re.findall(r"^### (\d+\.\d+) ", text, re.MULTILINE)
    sections = []
    for number in re.findall(r"^## (\d+)\. ", text, re.MULTILINE):
        inside = [s for s in subsections if s.split(".")[0] == number]
        sections += inside or [number]
    return sections


def standard_rules() -> set[str]:
    """Every rule number in the standard below a whole section: subsections (6.6) and
    their numbered rules (6.6.5), and the numbered rules of a section without
    subsections (8.4)."""
    rules: set[str] = set()
    current = ""
    for line in STANDARD.read_text(encoding="utf-8").splitlines():
        heading = re.match(r"^#{2,3} (\d+(?:\.\d+)?)\.? ", line)
        if heading:
            current = heading.group(1)
            if "." in current:
                rules.add(current)
            continue
        item = re.match(r"^(\d+)\. ", line)
        if item and current:
            rules.add(f"{current}.{item.group(1)}")
    return rules


def section_rule(heading: str) -> str:
    """The rule in 5.1 for a README section, from its heading or a pattern for it."""
    text = STANDARD.read_text(encoding="utf-8")
    listed = text[text.index("### 5.1 Sections") : text.index("### 5.2 ")]
    word = heading.split(" .+")[0].split("|")[0].strip("()? ")
    for item in re.split(r"(?m)^(?=\d+\. )", listed)[1:]:
        if f"`## {word}" in item:
            return "5.1." + item.split(".")[0]
    return "5.1"


def _section_named(number: str, report: str) -> bool:
    """True if a line of the report starts with the section's number, as a verdict does."""
    pattern = rf"(?m)^[\s>|#*-]*{re.escape(number)}(?:\.\d+)*(?![\d])(?!\.\d)"
    if "." not in number:
        pattern = rf"(?m)^[\s>|#*-]*{re.escape(number)}(?:\.\d+)*\b"
    return re.search(pattern, report) is not None


def standard_blocks() -> dict[str, list[str]]:
    """The standard text of each subsection of STANDARD.md, split into paragraphs."""
    text = STANDARD.read_text(encoding="utf-8")
    blocks: dict[str, list[str]] = {}
    for match in re.finditer(
        r"^### (\d\.\d) .*?\n(.*?)(?=^### |^## |\Z)", text, re.MULTILINE | re.DOTALL
    ):
        for body in re.finditer(
            r"> _Standard text_\n>\n> ```markdown\n(.*?)\n> ```", match[2], re.DOTALL
        ):
            lines = [
                line[2:] if line.startswith("> ") else line[1:] for line in body[1].splitlines()
            ]
            paragraphs = re.split(r"\n\s*(?:>\s*)?\n", "\n".join(lines))
            blocks.setdefault(match[1], []).extend(p for p in paragraphs if p.strip())
    return blocks


def version_key(version: str) -> tuple[int, int, float]:
    """Sort key for 0.MINOR.PATCH[bN]: a beta comes before its release."""
    found = VERSION.match(version)
    if not found:
        return (-1, -1, -1)
    _, minor, patch = version.split("b")[0].split(".")
    return (int(minor), int(patch), int(found[3][1:]) if found[3] else float("inf"))


def ha_key(version: str) -> tuple[int, int]:
    year, month = version.split(".")[:2]
    return (int(year), int(month))


def ha_age_months(version: str, today: date) -> int:
    """How many months old a Home Assistant version is: its number is its release month."""
    year, month = ha_key(version)
    return (today.year - year) * 12 + today.month - month


def standard_version() -> str:
    found = re.search(r"\*\*Version (\d+\.\d+\.\d+)\*\*", STANDARD.read_text(encoding="utf-8"))
    return found[1] if found else "?"


def tracked_files(root: Path) -> list[Path]:
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-co", "--exclude-standard", "-z"],
            capture_output=True, check=True, text=True,
        ).stdout  # fmt: skip
        return [
            root / name
            for name in out.split("\0")
            if name and not name.startswith(".standard/") and (root / name).is_file()
        ]
    except (OSError, subprocess.CalledProcessError):
        result = []
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and d != ".standard"]
            result += [Path(dirpath) / name for name in filenames]
        return result


def png_size(path: Path) -> tuple[int, int] | None:
    data = path.read_bytes()[:24]
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", data[16:24])


def quality_scale(text: str) -> dict[str, tuple[str, str]]:
    """rule -> (status, comment), from the simple YAML Home Assistant uses."""
    rules: dict[str, tuple[str, str]] = {}
    current = None
    in_comment = False
    for raw in text.splitlines():
        line = (
            raw.split(" #", 1)[0].rstrip()
            if not raw.lstrip().startswith("comment")
            else raw.rstrip()
        )
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        stripped = line.strip()
        if indent == 2 and re.match(r"^[a-z0-9-]+:", stripped):
            name, _, value = stripped.partition(":")
            current, in_comment = name, False
            rules[name] = (value.strip(), "")
        elif indent >= 4 and current:
            key, _, value = stripped.partition(":")
            status, comment = rules[current]
            if key == "status" and not in_comment:
                rules[current] = (value.strip(), comment)
            elif key == "comment" and not in_comment:
                rules[current] = (status, value.strip().lstrip(">-|").strip())
                in_comment = True
            elif in_comment:
                rules[current] = (status, (comment + " " + stripped).strip())
    return rules


# ----------------------------------------------------------------------- checks


def check_basics(p: Project) -> None:
    r = p.report
    for name, rule in REQUIRED_FILES.items():
        if not p.path(name).is_file():
            r.error(name, "missing", rule)
    owners = p.read(".github/CODEOWNERS")
    if owners is not None:
        lines = [line.split("#")[0].split() for line in owners.splitlines()]
        lines = [line for line in lines if line]
        # The last matching line wins, so one naming nobody or somebody else opens a gap.
        if ["*", f"@{OWNER}"] not in lines or any(line[1:] != [f"@{OWNER}"] for line in lines):
            r.error(
                ".github/CODEOWNERS",
                f"should make @{OWNER} the only owner of every file ('* @{OWNER}')",
                "7.1",
            )
        if p.path(".github/CODEOWNERS").stat().st_size >= 3_000_000:
            r.error(".github/CODEOWNERS", "GitHub ignores this file from 3 MB", "7.1")
    version_file = p.read(".standard-version")
    if version_file is not None:
        wanted = version_file.strip()
        if not re.fullmatch(r"\d+\.\d+\.\d+", wanted):
            r.error(".standard-version", f"not a version: {wanted!r}", "7.1")
        elif wanted != standard_version():
            r.error(
                ".standard-version",
                f"follows {wanted}, but the workflow runs the check of {standard_version()}: "
                "change the two together",
                "8.3",
            )
    templates = p.path(".github/ISSUE_TEMPLATE")
    if (
        not [f for f in templates.glob("*.y*ml") if f.name != "config.yml"]
        if templates.is_dir()
        else True
    ):
        r.error(".github/ISSUE_TEMPLATE", "no bug report form", "7.1")
    workflows = p.path(".github/workflows")
    for name, rule in REQUIRED_WORKFLOWS.items():
        if not (workflows / name).is_file():
            r.error(f".github/workflows/{name}", "missing", rule)
    for name, rule in REQUIRED_BY_RULE.items():
        if not p.path(name).is_file():
            r.error(name, "missing", rule)
    scorecard = p.read(".github/workflows/scorecard.yml")
    if scorecard is not None and (
        "ossf/scorecard-action@" not in scorecard or "publish_results: true" not in scorecard
    ):
        r.error(
            ".github/workflows/scorecard.yml",
            "should run ossf/scorecard-action and publish its results",
            "6.2.6",
        )
    if not list(p.path("docs/brand").glob("*.svg")):
        r.error("docs/brand", "no SVG sources for the brand images", "2.5")


def check_integration(p: Project) -> None:
    r = p.report
    components = p.path("custom_components")
    domains = (
        [d for d in components.iterdir() if d.is_dir() and not d.name.startswith(("_", "."))]
        if components.is_dir()
        else []
    )
    if len(domains) != 1:
        r.error(
            "custom_components",
            f"expected exactly one integration, found {len(domains)}",
            "2.4",  # HACS's layout; without it, little else can be checked
        )
        return
    p.domain = domains[0].name
    base = f"custom_components/{p.domain}"
    for name, rule in INTEGRATION_FILES.items():
        if not p.path(f"{base}/{name}").is_file():
            r.error(f"{base}/{name}", "missing", rule)
    if p.path(f"{base}/strings.json").is_file():
        r.error(
            f"{base}/strings.json",
            "Home Assistant doesn't use strings.json for custom integrations",
            "7.1",
        )
    try:
        p.manifest = json.loads(p.read(f"{base}/manifest.json") or "{}")
    except ValueError as err:
        r.error(f"{base}/manifest.json", f"invalid JSON: {err}", "2.3")
        return
    m, where = p.manifest, f"{base}/manifest.json"
    url = f"https://github.com/{OWNER}/{p.repo}"
    if m.get("domain") != p.domain:
        r.error(where, f"domain should be {p.domain!r}", "2.3")
    if m.get("codeowners") != [f"@{OWNER}"]:
        r.error(where, f'codeowners should be ["@{OWNER}"]', "2.3")
    if m.get("documentation") != url:
        r.error(where, f"documentation should be {url}", "2.3")
    if m.get("issue_tracker") != f"{url}/issues":
        r.error(where, f"issue_tracker should be {url}/issues", "2.3")
    requirements = m.get("requirements")
    if not isinstance(requirements, list):
        r.error(where, "requirements should be a list (empty if none)", "2.3")
        requirements = []
    for req in requirements:
        if not PINNED.match(str(req)):
            r.error(where, f"requirement not pinned exactly: {req}", "2.3")
    loggers = m.get("loggers", [])
    if not isinstance(loggers, list):
        r.error(where, "loggers should be a list", "2.3")
    elif requirements and not loggers:
        r.error(where, "loggers should name the loggers of the requirements", "2.3")
    if not m.get("categories"):
        r.warn(where, "no categories, which it should have", "2.4")
    p.version = str(m.get("version", ""))
    if not VERSION.match(p.version):
        r.error(where, f"version {p.version!r} isn't 0.MINOR.PATCH or 0.MINOR.PATCHbN", "4.1")
    name = str(m.get("name", ""))
    if not name:
        r.error(where, "no name", "3.5")
    for init in sorted(p.path(base).glob("*/__init__.py")):
        if re.search(r"^__version__ = ", init.read_text(encoding="utf-8"), re.MULTILINE):
            r.error(
                str(init.parent.relative_to(p.root)),
                "a bundled client library: it belongs in its own repository on PyPI",
                "6.4",
            )
    for flow in sorted(p.path(base).glob("*flow*.py")):
        if re.search(
            r"CONF_SCAN_INTERVAL|[\"']scan_interval[\"']|update_interval",
            flow.read_text(encoding="utf-8"),
        ):
            r.error(
                str(flow.relative_to(p.root)),
                "users mustn't set the polling interval (appropriate-polling)",
                "2.1",
            )


def check_hacs(p: Project) -> None:
    text = p.read("hacs.json")
    if text is None:
        return
    try:
        hacs = json.loads(text)
    except ValueError as err:
        p.report.error("hacs.json", f"invalid JSON: {err}", "2.4")
        return
    want = {
        "zip_release": True,
        "filename": f"{p.domain}.zip",
        "hide_default_branch": True,
    }
    for key, value in want.items():
        if hacs.get(key) != value:
            p.report.error("hacs.json", f"{key} should be {json.dumps(value)}", "2.4")
    if hacs.get("name") != p.manifest.get("name"):
        p.report.error("hacs.json", "name should match the manifest's name", "2.4")
    minimum = str(hacs.get("homeassistant", ""))
    if not HA_VERSION.match(minimum):
        p.report.error(
            "hacs.json", "homeassistant should be the minimum version, like 2026.3.1", "2.7"
        )
    elif ha_key(minimum) < (2026, 3) or minimum in NO_TEST_BUILD:
        p.report.error(
            "hacs.json",
            "the minimum is 2026.3.1 or later: 2026.3 shows the brand/ images, and the "
            "retired test package has no build for 2026.3.0",
            "2.7",
        )
    else:
        p.minimum_ha = minimum
        if ha_age_months(minimum, date.today()) > MINIMUM_MAX_AGE_MONTHS:
            p.report.warn(
                "hacs.json",
                f"the minimum, {minimum}, is more than {MINIMUM_MAX_AGE_MONTHS} months old: "
                "review it, and raise it in a planned MINOR release",
                "2.7",
            )


def check_changelog(p: Project) -> None:
    text = p.read("CHANGELOG.md")
    if text is None:
        return
    headings = re.findall(r"^## (.+)$", text, re.MULTILINE)
    versions = []
    for heading in headings:
        if heading == "Unreleased":
            continue
        found = re.fullmatch(r"(\S+) \((\d{4}-\d\d-\d\d)(, beta)?\)", heading)
        if not found or not VERSION.match(found[1]):
            p.report.error(
                "CHANGELOG.md",
                f"heading isn't '## <version> (YYYY-MM-DD[, beta])': {heading}",
                "4.2",
            )
            continue
        if bool(found[3]) != ("b" in found[1]):
            p.report.error(
                "CHANGELOG.md",
                f"'beta' should mark exactly the beta versions: {heading}",
                "4.2",
            )
        versions.append(found[1])
    # Every version, even under a heading in the wrong format, which 4.2 may except.
    every, entries = _versions(text)
    if len(set(every)) != len(every):
        p.report.error("CHANGELOG.md", "a version appears twice", "4.1")
    elif versions != sorted(versions, key=version_key, reverse=True):
        p.report.error("CHANGELOG.md", "versions aren't newest first", "4.2")
    for heading, body in re.findall(r"^## (.+?)\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL):
        for line in body.splitlines():
            if line.strip() and not line.startswith(("- ", "  ")):
                p.report.error("CHANGELOG.md", f"'## {heading}' should contain only bullets", "4.2")
                break
        if "**Action needed:**" in body and not body.strip().startswith("- **Action needed:**"):
            p.report.error(
                "CHANGELOG.md",
                f"**Action needed:** should be the first bullet in '## {heading}'",
                "4.2",
            )
    if p.version:
        _check_release_notes(p, text)
    if p.version and not entries:
        p.report.error("CHANGELOG.md", f"no entry for {p.version}", "4.2")
    elif p.version and entries[0] != p.version:
        p.report.error("CHANGELOG.md", f"the newest entry should be {p.version}", "4.1")


def _check_release_notes(p: Project, text: str) -> None:
    """4.3.1: the notes the release workflow takes should be the entry readers see."""
    found = _release_lines(text, p.version)
    if found is None:
        if p.version in _versions(text)[1]:
            p.report.error(
                "CHANGELOG.md",
                f"no line starts with '## {p.version} (', which the release workflow looks for",
                "4.2",
            )
        return
    start, end = found
    lines = text.split("\n")
    read = Markdown(text)
    headings = {block.line: block for block in read.blocks if block.level}
    hides = "a comment, code or HTML hides a '## ' line that the release's notes would"
    problem = ""
    copies = [
        i
        for i in range(start + 1, end)
        if lines[i].startswith(f"## {p.version} (") and i not in headings
    ]
    if start not in headings:
        problem = f"{hides} start at: line {start + 1}"
    elif copies:
        problem = f"{hides} skip: line {copies[0] + 1}"
    elif end < len(lines) and end not in headings:
        problem = f"{hides} end at: line {end + 1}"
    elif (
        end < len(lines)
        and " ".join(re.findall(r"[a-z]+|\d+", headings[end].text.lower())) in SUBSECTIONS
    ):
        problem = (
            f"'{lines[end].strip()}' would end the release's notes: put its bullets in the entry"
        )
    elif not re.search(
        r"\w", _inline("\n".join(Markdown("\n".join(lines[start + 1 : end])).visible))
    ):
        problem = f"the entry for {p.version} has no notes"
    for block in [*headings.values(), *read.nested]:
        line = block.line
        other = re.match(
            r"\[?v?(\d+(?:\.\d+)+\S*)[\]): -]*(?:\(?\d[\d-]*(?:, beta)?\)?)?$", block.text
        )
        if not start < line < end or lines[line].startswith(f"## {p.version} ("):
            continue
        if (block.level <= 2 and line in headings) or (
            other and other[1].rstrip("])") != p.version
        ):
            problem = problem or (
                f"the release's notes would include '{block.text}' (line {line + 1}): "
                "start an older version's heading with '## ', and use a bullet for the rest"
            )
    if problem:
        p.report.error("CHANGELOG.md", problem, "4.3.1")


def check_quality_scale(p: Project) -> None:
    where = f"custom_components/{p.domain}/quality_scale.yaml"
    text = p.read(where)
    if text is None:
        return
    rules = quality_scale(text)
    release = bool(p.version) and "b" not in p.version
    for tier, names in QUALITY_SCALE.items():
        for name in names:
            if name not in rules:
                p.report.error(where, f"{name} isn't listed", "2.1")
                continue
            status, comment = rules[name]
            if status not in ("done", "todo", "exempt"):
                p.report.error(where, f"{name}: status should be done, todo or exempt", "2.1")
            elif status != "done" and not comment:
                p.report.error(where, f"{name}: {status} needs a comment", "2.1")
            if status == "todo" and release and tier != "platinum":
                p.report.error(where, f"{name} is todo; a release needs Gold", "2.1")
            if status == "todo" and tier == "platinum":
                p.report.warn(where, f"{name} is todo; the project should reach Platinum", "2.1")


def check_brand(p: Project) -> None:
    folder = f"custom_components/{p.domain}/brand"
    for name, size in BRAND_REQUIRED.items():
        path = p.path(f"{folder}/{name}")
        if not path.is_file():
            p.report.error(f"{folder}/{name}", "missing", "2.5")
        elif png_size(path) != (size, size):
            p.report.error(f"{folder}/{name}", f"should be a {size}×{size} PNG", "2.5")
    for base, (low, high) in BRAND_LOGOS.items():
        for name in (base, f"dark_{base}"):
            path = p.path(f"{folder}/{name}")
            if not path.is_file():
                p.report.warn(f"{folder}/{name}", "missing", "2.5")
            elif (dims := png_size(path)) is None or not low <= min(dims) <= high:
                p.report.error(
                    f"{folder}/{name}",
                    f"should be a PNG with its shortest side {low}–{high}",
                    "2.5",
                )


def check_readme(p: Project) -> None:
    text = p.read("README.md")
    if text is None:
        return
    r, where = p.report, "README.md"
    title = f"# {p.manifest.get('name', '')} for Home Assistant"
    if not text.strip():
        r.error(where, "empty", "5.1")
        return
    if text.splitlines()[0].strip() != title:
        r.error(where, f"first line should be '{title}'", "3.5")

    intro = text.split("\n## ", 1)[0].split("\n> ", 1)[0]
    if "api.scorecard.dev/projects/github.com/" not in intro:
        r.error(where, "no OpenSSF Scorecard badge on the line after the title", "6.2.6")
    intro = "\n".join(line for line in intro.splitlines() if not line.startswith("[!["))
    if not re.search(r"\]\(https?://", intro):
        r.error(
            where,
            "the introduction should link the manufacturer's or service's website",
            "5.1.1",
        )

    found = re.findall(r"^## (.+?)\s*$", text, re.MULTILINE)
    positions = []
    for heading in found:
        index = next(
            (i for i, (pat, _) in enumerate(README_SECTIONS) if re.fullmatch(pat, heading)),
            None,
        )
        if index is None:
            r.warn(where, f"section not in the standard: '## {heading}'", "5.1")
        else:
            positions.append(index)
    if positions != sorted(positions):
        r.error(where, "sections aren't in the standard's order", "5.1")
    for i, (pat, required) in enumerate(README_SECTIONS):
        needed = required is True or (required == "cloud" and p.cloud)
        if needed and i not in positions:
            r.error(where, f"missing section '## {pat}'", section_rule(pat))

    sections = dict(re.findall(r"^## (.+?)\s*\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL))
    subsections = {
        "Supported devices": ["Tested", "Likely to work, not tested"],
        "Installation": ["Marketplace or HACS", "Manual"],
    }
    for section, subs in subsections.items():
        found_subs = re.findall(r"^### (.+?)\s*$", sections.get(section, ""), re.MULTILINE)
        if found_subs[: len(subs)] != subs:
            r.error(
                where,
                f"'## {section}' should start with " + ", ".join(f"'### {s}'" for s in subs),
                section_rule(section),
            )
    marked = re.search(
        r"<!-- ha-marketplace:exclude-start -->\s*\n## Installation\n.*?"
        r"<!-- ha-marketplace:exclude-end -->\s*\n## ",
        text,
        re.DOTALL,
    )
    if not marked:
        r.error(where, "'## Installation' isn't between the ha-marketplace:exclude markers", "5.7")
    likely = re.search(
        r"### Likely to work, not tested\n(.*?)(?=^#|\Z)",
        sections.get("Supported devices", ""),
        re.MULTILINE | re.DOTALL,
    )
    if likely and "CONTRIBUTING.md" not in likely[1]:
        r.error(
            where,
            "'Likely to work, not tested' should link the reporting guide in CONTRIBUTING.md",
            "5.3",
        )
    trouble = sections.get("Troubleshooting", "")
    subs = re.findall(r"^### (.+?)\s*$", trouble, re.MULTILINE)
    if not any(s.startswith("Symptom: ") for s in subs):
        r.error(
            where, "'## Troubleshooting' should describe problems as '### Symptom: ...'", "5.1.17"
        )
    if not subs or subs[-1] != "Reporting a problem":
        r.error(where, "'## Troubleshooting' should end with '### Reporting a problem'", "5.1.17")
    else:
        last = trouble.split("### Reporting a problem", 1)[1]
        if "CONTRIBUTING.md" not in last or "/issues" not in last:
            r.error(
                where,
                "'Reporting a problem' should link the issue tracker and CONTRIBUTING.md",
                "5.1.17",
            )

    blocks = standard_blocks()
    fill = {"<version>": p.version, "ha-<domain>": p.repo, "<domain>": p.domain}
    body = _norm(text)

    def need(section: str, index: int, label: str, alternative: str | None = None) -> None:
        paragraphs = blocks.get(section, [])
        if index >= len(paragraphs):
            r.error("STANDARD.md", "standard text not found", section)
            return
        if any(_pattern(text, fill).search(body) for text in _variants(paragraphs[index])):
            return
        if alternative and alternative in body:
            return
        r.error(where, f"standard text ({label}) is missing or changed", section)

    need("5.2", 0, "hobby notice")
    if p.unofficial:
        need("5.2", 1, "unofficial notice")
        if p.cloud:
            notices = blocks.get("5.2", [])
            if not any(_pattern(s, fill).search(body) for s in notices[3:5]):
                r.error(
                    where,
                    "standard text (how it connects to the service) is missing",
                    "5.2",
                )
    need("5.2", 2, "no-warranty notice")
    if p.minimum_ha:
        prerequisites = sections.get("Prerequisites", "")
        year_month = ".".join(p.minimum_ha.split(".")[:2])
        if not re.search(rf"\b{re.escape(year_month)}(\.\d+)?\b", prerequisites):
            r.error(
                where,
                f"'## Prerequisites' should give the minimum version, {p.minimum_ha}",
                "2.7",
            )
    statement = blocks.get("5.6", [])
    if statement:
        first = statement[0]
        alt_first = re.sub(
            r"^All of the maintainer's code in this integration is written by AI, as part of "
            r"learning when and how\s+AI-written code",
            "This integration is developed with AI assistance, as part of learning when and "
            "how AI-assisted code",
            first,
        )
        if not (_pattern(first, fill).search(body) or _pattern(alt_first, fill).search(body)):
            r.error(where, "standard text (how it's made) is missing or changed", "5.6")
    need("5.6", 1, "maintenance", "This integration is no longer actively maintained.")
    need("5.6", 2, "aims, not a guarantee")
    need("5.7", 0, "HACS button")
    need("5.7", 1, "setup button")
    license_paragraphs = blocks.get("5.8", [])
    for i in range(1, len(license_paragraphs)):
        if i == len(license_paragraphs) - 1 and not p.unofficial:
            continue
        need("5.8", i, "license and disclaimer")
    development = sections.get("Development", "")
    if (
        statement
        and not _norm(development).startswith(_norm(statement[0])[:40])
        and not _norm(development).startswith("This integration is developed with AI")
    ):
        r.error(where, "'## Development' should start with the how-it's-made statement", "5.6")

    others = [url for url in _image_targets(text) if _other_badge(url)]
    if others:
        r.warn(where, f"badges other than the install buttons and Scorecard: {len(others)}", "5.7")
    if re.search(r"\bTODO\b", text):
        r.warn(where, "contains TODO, which a release can't have", "4.3.4")
    for name in ["README.md", "CHANGELOG.md"] + [
        f.relative_to(p.root).as_posix() for f in sorted(p.path("docs").rglob("*.md"))
    ]:
        if found := LATIN.search(p.read(name) or ""):
            r.error(
                name,
                f"uses '{found[0]}' (write 'for example', 'that is' or 'and so on')",
                "5.9",
            )


def check_docs(p: Project) -> None:
    r = p.report
    text = p.read("LICENSE")
    if text is not None:
        reference = LICENSE.read_text(encoding="utf-8")
        cut = "END OF TERMS AND CONDITIONS"
        if cut not in text or _norm(text.split(cut)[0]) != _norm(reference.split(cut)[0]):
            r.error("LICENSE", "should be the Apache License 2.0, unmodified", "7.1")
    text = p.read("NOTICE")
    if text is not None:
        if not re.search(rf"Copyright \d{{4}}(-\d{{4}})? {AUTHOR} and contributors", text):
            r.error("NOTICE", f"needs 'Copyright <year> {AUTHOR} and contributors'", "7.1")
        if '"AS IS"' not in text or "liab" not in text.lower():
            r.error("NOTICE", "needs the AS IS and no-liability lines", "7.1")
        if p.unofficial and "trademark" not in text.lower():
            r.error("NOTICE", "needs the trademark paragraph", "7.1")
        if (
            p.domain
            and p.path(f"custom_components/{p.domain}/brand").is_dir()
            and not re.search(
                r"\b(brand|icon|logo)\b[^.]*\boriginal\b",
                text,
                re.IGNORECASE,
            )
        ):
            r.error("NOTICE", "should say the brand images are original", "7.1")
    text = p.read("CODE_OF_CONDUCT.md")
    if text is not None:
        if "Contributor Covenant 3.0" not in text:
            r.error("CODE_OF_CONDUCT.md", "should be the Contributor Covenant 3.0", "7.1")
        if "[NOTE:" in text:
            r.error(
                "CODE_OF_CONDUCT.md",
                "still has the Covenant's [NOTE: ...] placeholders",
                "7.1",
            )
        if not re.search(r"opensource@[a-z0-9.-]+\.[a-z]{2,}", text):
            r.error(
                "CODE_OF_CONDUCT.md",
                "the reporting contact should be the opensource@ address",
                "3.3",
            )
    text = p.read("SECURITY.md")
    if (
        text is not None
        and "security/advisories/new" not in text
        and "Report a vulnerability" not in text
    ):
        r.error("SECURITY.md", "should explain private reporting (Report a vulnerability)", "6.2.1")
    text = p.read("CONTRIBUTING.md")
    if text is not None:
        if not re.search(r"^#+ Reporting\s*$", text, re.MULTILINE):
            r.error("CONTRIBUTING.md", "needs a Reporting section", "7.1")
        if "AI" not in text:
            r.error("CONTRIBUTING.md", "needs the policy on AI-assisted contributions", "7.1")
        if "Apache" not in text:
            r.error(
                "CONTRIBUTING.md",
                "should say contributions are licensed under the Apache License 2.0",
                "7.1",
            )
    text = p.read(".github/pull_request_template.md")
    if text is not None and "AI" not in text:
        r.error(
            ".github/pull_request_template.md",
            "the checklist should ask about AI assistance",
            "7.1",
        )
    text = p.read(".github/ISSUE_TEMPLATE/config.yml")
    if text is not None:
        if not re.search(r"^blank_issues_enabled:\s*false", text, re.MULTILINE):
            r.error(
                ".github/ISSUE_TEMPLATE/config.yml",
                "blank_issues_enabled should be false",
                "7.1",
            )
        if "security" not in text.lower():
            r.error(
                ".github/ISSUE_TEMPLATE/config.yml",
                "should link private security reporting",
                "7.1",
            )
    forms = (
        [f for f in p.path(".github/ISSUE_TEMPLATE").glob("*.y*ml") if f.name != "config.yml"]
        if p.path(".github/ISSUE_TEMPLATE").is_dir()
        else []
    )
    plan = p.read("docs/testing.md") or ""
    has_variants = re.search(r"^## Untested variants", plan, re.MULTILINE) is not None
    if (
        forms
        and has_variants
        and not any(
            re.search(r"^name:\s*Variant report\s*$", f.read_text(encoding="utf-8"), re.MULTILINE)
            for f in forms
        )
    ):
        r.error(
            ".github/ISSUE_TEMPLATE",
            "needs a 'Variant report' form for untested variants",
            "6.8.4",
        )


def check_dependency_audit(p: Project) -> None:
    """6.2.4: CI audits the manifest's requirements, and the README says how."""
    workflow = p.read(".github/workflows/tests.yml") or ""
    if (
        re.search(r"^\s*pip-audit --strict\b", workflow, re.MULTILINE) is None
        or "check_requirements.py" not in workflow
    ):
        p.report.error(
            ".github/workflows/tests.yml",
            "no job auditing the manifest's requirements with pip-audit",
            "6.2.4",
        )
    if not p.path("scripts/check_requirements.py").is_file():
        p.report.error("scripts/check_requirements.py", "missing", "6.2.4")
    security = (p.read("README.md") or "").split("## Security and privacy", 1)[-1]
    security = security.split("\n## ", 1)[0]
    if "known vulnerabilities" not in security:
        p.report.error(
            "README.md",
            "'## Security and privacy' should say how dependencies are checked for "
            "known vulnerabilities",
            "6.2.4",
        )


def check_tests(p: Project) -> None:
    tests = [f for f in p.path("tests").rglob("*.py")] if p.path("tests").is_dir() else []
    conftest = p.read("tests/conftest.py") or ""
    if not tests:
        p.report.error("tests", "no tests", "2.6")
    elif not (
        "autouse=True" in conftest and "deprecated" in conftest and "used from {DOMAIN}" in conftest
    ):
        p.report.error(
            "tests/conftest.py",
            "needs an autouse fixture that fails tests when Home Assistant reports a "
            "deprecated use, by its frame helper or a deprecated constant",
            "2.6",
        )
    for name in ("requirements_test.txt", "requirements_ci.txt"):
        for line in (p.read(name) or "").splitlines():
            line = line.split("#", 1)[0].strip()
            if line and not line.startswith("-") and not PINNED.match(line):
                p.report.error(name, f"not pinned exactly: {line}", "2.6")
    pyproject = p.read("pyproject.toml") or ""
    if re.search(r"exclude_also[^\]]*except ImportError", pyproject, re.DOTALL):
        p.report.error(
            "pyproject.toml",
            "don't exclude every 'except ImportError' from coverage; mark version code",
            "2.7",
        )


def git(p: Project, *args: str) -> str | None:
    try:
        return subprocess.run(
            ["git", "-C", str(p.root), *args],
            capture_output=True,
            check=True,
            text=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return None


def is_maintainer(name: str, email: str) -> bool:
    return name == AUTHOR or bool(
        re.search(rf"\+{OWNER}@users\.noreply\.github\.com$", email, re.IGNORECASE)
    )


def check_history(p: Project) -> None:
    """The maintainer's commits on this branch: noreply address, no trailers, no addresses.

    Commits by contributors and bots (Dependabot signs off its commits) keep their own
    lines and addresses, as section 3 says.
    """
    if git(p, "rev-parse", "--is-shallow-repository") == "true\n":
        p.report.warn("git history", "shallow clone: only part of the history was checked", "3.3")
    log = git(p, "log", "HEAD", "--format=%H%x1f%an%x1f%ae%x1f%cn%x1f%ce%x1f%B%x1e")
    if log is None:
        p.report.warn("git history", "not a git repository; commits weren't checked", "3.3")
        return
    for record in filter(None, (r.strip() for r in log.split("\x1e"))):
        sha, author, author_email, committer, committer_email, message = record.split("\x1f", 5)
        where = f"commit {sha[:7]}"
        people = ((author, author_email), (committer, committer_email))
        for name, email in people:
            if name == AUTHOR and not NOREPLY.search(email):
                p.report.error(where, f"{AUTHOR}'s commits should use the noreply address", "3.3")
        if not is_maintainer(author, author_email):
            continue
        if TRAILER.search(message):
            p.report.error(where, "the message has co-author or other trailer lines", "3.3")
        for match in EMAIL.finditer(message):
            if not ALLOWED_EMAIL.search(match[0]):
                p.report.error(where, "the message has an email address", "3.3")
                break


def check_release(p: Project) -> None:
    """Only when releasing: the audit report for this version (4.3.4)."""
    name = f"docs/audits/{p.version}.md"
    text = p.read(name)
    if text is None:
        p.report.error(name, "missing: every release needs an audit report", "4.3.4")
    else:
        for label in AUDIT_HEADER:
            if not re.search(rf"^{re.escape(label)} .+", text, re.MULTILINE):
                p.report.error(name, f"no '{label}' line in the header", "4.3.4")
        if not re.search(rf"^Version: {re.escape(p.version)}\s*$", text, re.MULTILINE):
            p.report.error(name, f"doesn't say it audits {p.version}", "4.3.4")
        missing = [
            rule
            for names in QUALITY_SCALE.values()
            for rule in names
            if not re.search(rf"(?<![\w-]){re.escape(rule)}(?![\w-])", text)
        ]
        if missing:
            p.report.error(
                name, f"no verdict for {len(missing)} rule(s), such as {missing[0]}", "4.3.4"
            )
        sections = [s for s in standard_sections() if not _section_named(s, text)]
        if sections:
            p.report.error(name, f"no verdict for section(s) {', '.join(sections)}", "4.3.4")
        rows = exception_rows(p)
        if rows:
            verdicts = _verdicts(text)
            if verdicts is None:
                p.report.error(name, "no '## Exceptions' section with a verdict on each", "4.3.4")
            rules = [row["rule"] for row in rows]
            for rule in dict.fromkeys(rules):
                if verdicts is not None and verdicts.count(rule) < rules.count(rule):
                    p.report.error(
                        name,
                        f"no verdict on the exception for {rule} "
                        f"('- {rule}: Keep, Change or Remove. <evidence>', one for each row)",
                        "4.3.4",
                    )
        for row in exception_rows(p):
            if row["kind"] == "Adopting" and "b" not in p.version:
                p.report.error(
                    EXCEPTIONS,
                    f"{p.version} is a release, which can't have Adopting exceptions "
                    f"({row['rule']})",
                    "8.4",
                )
    readme = p.read("README.md") or ""
    if re.search(r"\bTODO\b", readme):
        p.report.error("README.md", "a release can't have TODO left", "4.3.4")


def check_repository(p: Project, files: list[Path]) -> None:
    r = p.report
    text = p.read(".gitignore")
    if text is not None:
        lines = {line.strip() for line in text.splitlines()}
        for pattern in GITIGNORE:
            if pattern not in lines:
                r.error(".gitignore", f"should exclude {pattern}", "6.1.5")
    text = p.read(".github/dependabot.yml")
    if text is not None:
        for ecosystem in ("github-actions", "pip"):
            if not re.search(rf"package-ecosystem:\s*[\"']?{ecosystem}", text):
                r.error(".github/dependabot.yml", f"no version updates for {ecosystem}", "6.2.2")
    scheduled = False
    for workflow in sorted(p.path(".github/workflows").glob("*.y*ml")):
        where = str(workflow.relative_to(p.root))
        content = workflow.read_text(encoding="utf-8")
        top = re.search(r"^permissions:[ \t]*(\S.*)?\n((?:[ \t]+.*\n)*)", content, re.MULTILINE)
        if top is None:
            r.error(where, "needs top-level permissions (contents: read)", "6.2.2")
        else:
            inline, block = (top[1] or "").split("#")[0].strip(), top[2]
            granted = re.findall(r"^\s+[\w-]+:\s*(\w+)", block, re.MULTILINE)
            if inline not in ("", "{}", "read-all") or any(
                g not in ("read", "none") for g in granted
            ):
                r.error(where, "top-level permissions must be read-only", "6.2.2")
        for use in re.findall(r"^\s*-?\s*uses:\s*([^\s#]+)", content, re.MULTILINE):
            if use.startswith(("./", "docker://")):
                continue
            if not re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", use):
                r.error(where, f"not pinned to a full commit SHA: {use}", "6.2.2")
        if where.endswith("/tests.yml"):
            scheduled = scheduled or "schedule:" in content
            # A warning: a job can take the version from somewhere this can't follow.
            if p.minimum_ha and not _names_version(content, p.minimum_ha):
                r.warn(where, f"names no job for the minimum version, {p.minimum_ha}", "2.7")
        elif "uses: ./.github/workflows/tests.yml" in content:
            scheduled = scheduled or "schedule:" in content
    if not scheduled:
        r.warn(
            ".github/workflows/tests.yml",
            "no scheduled run (daily, against the newest release and beta)",
            "7.5.1",
        )
    pins = {
        name: re.findall(
            r"ha-integration-standards/\.github/workflows/check\.yml@([0-9a-f]{40})", text
        )
        for name in ("standard.yml", "release.yml")
        if (text := p.read(f".github/workflows/{name}") or "")
    }
    if len({sha for found in pins.values() for sha in found}) > 1:
        r.error(".github/workflows", "standard.yml and release.yml pin different commits", "8.3")
    standard = p.read(".github/workflows/standard.yml") or ""
    if standard and "ha-integration-standards/.github/workflows/check.yml@" not in standard:
        r.error(".github/workflows/standard.yml", "doesn't run the standard's shared check", "2.6")
    release = p.read(".github/workflows/release.yml") or ""
    if release:
        for needed, why in (
            ("release: true", "the standard's release check"),
            ("environment: release", "the release environment (6.2.3)"),
            ("default_branch", "a guard to release only from the default branch"),
            ("tests.yml", "the full tests"),
            ("validate.yml", "hassfest and HACS validation"),
        ):
            if needed not in release:
                r.error(".github/workflows/release.yml", f"doesn't run or set {why}", "4.3.1")

    for path in files:
        rel = path.relative_to(p.root).as_posix()
        for pattern in GITIGNORE:
            if fnmatch.fnmatch(path.name, pattern):
                r.error(rel, "personal data or secrets file is in the repository", "6.1.4")
        if path.suffix.lower() in (
            ".png",
            ".jpg",
            ".jpeg",
            ".gif",
            ".webp",
            ".ico",
            ".zip",
            ".pyc",
        ):
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if rel == "NOTICE":
            continue  # credit for adapted code may name its author's address (section 3)
        for match in EMAIL.finditer(content):
            address = match[0]
            if address.lower().endswith(NOT_EMAIL_SUFFIX) or ALLOWED_EMAIL.search(address):
                continue
            r.error(rel, "email address that isn't allowed by the standard", "3.3")
            break


def _names_version(workflow: str, version: str) -> bool:
    """Is this Home Assistant version in the workflow, outside comments and job names?"""
    text = re.sub(r"(?m)((^|\s)#|^\s*(- )?name:).*$", "", workflow)
    return re.search(rf"(?<![\w.]){re.escape(version)}(?![\w.])", text) is not None


def _is_date(text: str) -> bool:
    try:
        return date.fromisoformat(text).isoformat() == text
    except ValueError:
        return False


def should_rules() -> set[str]:
    """The rules RULES.md lists as should."""
    return set(re.findall(r"(?m)^\| (\d[\d.]*) \| should \|", RULES.read_text(encoding="utf-8")))


def exception_rows(p: Project) -> list[dict[str, str]]:
    """The rows of docs/exceptions.md, as dicts; malformed rows have an 'error'."""
    text = p.read(EXCEPTIONS)
    if text is None:
        return []
    rows = []
    for line in text.splitlines():
        if not line.startswith("|") or re.fullmatch(r"\|[\s|:-]+\|?", line.strip()):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == "Rule":
            continue
        if len(cells) != 5:
            rows.append({"rule": cells[0] if cells else "?", "error": "needs 5 columns"})
            continue
        rule, kind, why, expected, approved = cells
        row = {"rule": rule.split()[0] if rule else "", "kind": kind, "why": why}
        row["expected"], row["approved"] = expected, approved
        if not re.fullmatch(r"\d+(\.\d+)*", row["rule"]) or len(rule.split()) > 1:
            row["error"] = (
                f"'{rule}' isn't a rule number (a quality-scale rule is exempted in "
                "quality_scale.yaml, never here)"
            )
        elif row["rule"] not in standard_rules():
            row["error"] = (
                f"'{rule}' isn't a rule in the standard: name the most specific rule, "
                "never a whole section"
            )
        elif row["rule"] in should_rules():
            row["error"] = (
                "a should rule needs no exception: write the reason it's skipped in the "
                "README or quality_scale.yaml"
            )
        elif kind not in EXCEPTION_KINDS:
            row["error"] = f"kind '{kind}' isn't one of {', '.join(EXCEPTION_KINDS)}"
        elif not why or not approved:
            row["error"] = "needs why it isn't met and who approved it"
        elif kind == "Permanent" and expected != "Permanent":
            row["error"] = "a Permanent exception's expected date is 'Permanent'"
        elif kind != "Permanent" and not _is_date(expected):
            row["error"] = f"expected date '{expected}' isn't a real date, as YYYY-MM-DD"
        elif approved != AUTHOR:
            row["error"] = f"approved by '{approved}': only the maintainer, {AUTHOR}, approves"
        rows.append(row)
    return rows


def _covers(rule: str, section: str) -> bool:
    return section == rule or section.startswith(rule + ".")


def checked_rules() -> set[str]:
    """Every rule this check can report on: the ones RULES.md labels "check"."""
    rows = re.findall(r"(?m)^\| (\d[\d.]*) \|[^|]*\|([^|]*)\|", RULES.read_text(encoding="utf-8"))
    return {rule for rule, how in rows if "check" in how}


def apply_exceptions(p: Project, today: date | None = None) -> None:
    """8.4: validate docs/exceptions.md and turn excepted errors into notices."""
    r = p.report
    today = today or date.today()
    valid = []
    for row in exception_rows(p):
        rule = row["rule"]
        if "error" in row:
            r.error(EXCEPTIONS, f"{rule}: {row['error']}", "8.4")
        elif any(_covers(n, rule) or _covers(rule, n) for n in NEVER_EXCEPTED):
            r.error(EXCEPTIONS, f"{rule} can't be excepted", "8.4")
        elif row["kind"] != "Permanent" and date.fromisoformat(row["expected"]) < today:
            r.error(
                EXCEPTIONS,
                f"{rule} was expected by {row['expected']}: meet it, or move the date "
                "with a new reason",
                "8.4",
            )
        else:
            valid.append(row)
    used = set()
    for findings in (r.errors, r.warnings):
        kept = []
        for message in findings:
            rule = FINDING_RULE.search(message)[1]
            match = next((row for row in valid if _covers(row["rule"], rule)), None)
            if match is None or message.split(":")[0] in (EXCEPTIONS, *NEVER_EXCEPTED_FILES):
                kept.append(message)
            else:
                used.add(match["rule"])
                r.notices.append(f"{message} [excepted: {match['kind']}, {match['expected']}]")
        findings[:] = kept
    checked = checked_rules()
    for row in valid:
        if row["rule"] not in used and any(_covers(row["rule"], s) for s in checked):
            r.warn(
                EXCEPTIONS,
                f"nothing the check tests under {row['rule']} fails now: if the rule is met, "
                "remove the exception",
                "8.4",
            )


def run(root: Path, release: bool = False) -> Report:
    report = Report()
    p = Project(root=root, report=report)
    check_basics(p)
    check_integration(p)
    if p.domain:
        check_hacs(p)
        check_changelog(p)
        check_quality_scale(p)
        check_brand(p)
        check_readme(p)
    check_docs(p)
    check_tests(p)
    check_dependency_audit(p)
    check_repository(p, tracked_files(root))
    check_history(p)
    if release and p.domain:
        check_release(p)
    apply_exceptions(p)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("path", nargs="?", default=".", help="the project to check")
    parser.add_argument(
        "--release", action="store_true", help="also check what a release needs (4.3.4)"
    )
    args = parser.parse_args(argv)
    root = Path(args.path).resolve()
    report = run(root, release=args.release)
    github = os.environ.get("GITHUB_ACTIONS") == "true"
    for message in report.errors:
        print(f"::error::{message}" if github else f"error: {message}")
    for message in report.warnings:
        print(f"::warning::{message}" if github else f"warning: {message}")
    for message in report.notices:
        print(f"::notice::{message}" if github else f"notice: {message}")
    print(
        f"Standard {standard_version()}: {len(report.errors)} error(s), "
        f"{len(report.warnings)} warning(s), {len(report.notices)} excepted."
    )
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
