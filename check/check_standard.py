#!/usr/bin/env python3
"""Check a project against the Home Assistant integration standard.

    python check/check_standard.py PATH_TO_PROJECT

Errors are **must** rules that certainly aren't met; warnings are _should_ rules, and
musts it can't be sure about. Exits 1 when there are errors. Uses only the Python
standard library (3.12 or later). The standard text the README must contain is read from
STANDARD.md next to this script, so the check always matches the version of the standard
it comes with.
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
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
STANDARD = HERE.parent / "STANDARD.md"
RULES = STANDARD.with_name("RULES.md")
LICENSE = HERE.parent / "LICENSE"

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

TRAILER = re.compile(r"^(Co-Authored-By|Claude-Session):", re.IGNORECASE | re.MULTILINE)

# The template's README sections, in order (5.1): (heading pattern, expected). "cloud" means
# expected when the integration uses a service.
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
    "hacs.json": "2.4",
    ".gitignore": "6.1.5",
    ".standard-version": "8.3",
    ".github/CODEOWNERS": "7.1",
    ".github/dependabot.yml": "6.2.2",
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
# Files a project should have, with the rule each carries out.
EXPECTED_FILES = {
    "CONTRIBUTING.md": "7.1",
    "CODE_OF_CONDUCT.md": "7.1",
    ".github/pull_request_template.md": "7.1",
    ".github/ISSUE_TEMPLATE/config.yml": "7.1",
    "docs/testing.md": "6.6.1",  # a must when the integration changes anything, for the audit
    "REVIEW.md": "6.7.2",
    ".github/workflows/scorecard.yml": "6.2.6",
    ".github/workflows/keeping-up.yml": "7.3.2",
    "scripts/keeping_up.py": "7.3.2",
    "scripts/ha_python.py": "7.3.1",
}
# Exceptions (8.4): where they're kept, their kinds, and the rules none may cover.
EXCEPTIONS = "docs/exceptions.md"
EXCEPTION_KINDS = ("Permanent", "Temporary")
NEVER_EXCEPTED = (
    "2", "3.3", "4.1", "4.2", "4.3.1", "4.3.3", "6.1", "6.2.1", "6.2.2", "6.2.3", "6.2.4",
    "6.2.7",
)  # fmt: skip
# Files no exception covers, though the rest of their rules (7.1, 8.3) can have one.
NEVER_EXCEPTED_FILES = ("LICENSE", "NOTICE", ".standard-version", ".github/CODEOWNERS")
# The rule at the end of each finding.
FINDING_RULE = re.compile(r"\((\d+(?:\.\d+)*)\)$")
# The header lines of an audit report (4.3.3).
AUDIT_HEADER = ["Version:", "Standard:", "Date:", "Reviewer:", "Live test:"]
# Headings that belong inside an entry, and cut its notes short as a "## " line (4.2).
SUBSECTIONS = (
    "added", "changed", "changes", "fixed", "fixes", "removed", "deprecated", "security",
    "features", "new features", "improvements", "bug fixes", "breaking changes",
)  # fmt: skip
LATIN = re.compile(r"\b(e\.g\.|i\.e\.|etc\.|etcetera)", re.IGNORECASE)
BRAND_ICONS = {"icon.png": 256, "icon@2x.png": 512}
BRAND_LOGOS = {"logo.png": (128, 256), "logo@2x.png": (256, 512)}
ALLOWED_EMAIL = re.compile(
    # Reserved for examples, tests and home networks; GitHub's noreply addresses; git's user.
    r"[@.]example\.(com|org|net)$|\.(example|test|invalid|localhost|local|lan|internal|home\.arpa)$|"
    r"@users\.noreply\.github\.com$|^git@",
    re.IGNORECASE,
)
# The maintainer's repository, from the manifest's documentation link (2.3).
REPOSITORY = re.compile(r"https://github\.com/([A-Za-z0-9-]+)/([A-Za-z0-9_.-]+)")
COPYRIGHT = re.compile(r"Copyright \d{4}(?:-\d{4})? (\S.*?) and contributors")
BADGE_HOSTS = ("img.shields.io", "badgen.net", "badge.fury.io", "codecov.io")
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
    owner: str = ""  # the GitHub account, from the manifest's documentation link
    maintainer: str = ""  # the code owner, from the manifest
    repo: str = ""

    @property
    def author(self) -> str:
        """The name in NOTICE's copyright line (3.2)."""
        found = COPYRIGHT.search(self.read("NOTICE") or "")
        return found[1] if found else ""

    @property
    def public_email(self) -> str:
        """The address the owner set aside for the public: the one SECURITY.md gives (3.3)."""
        found = (m[0] for m in EMAIL.finditer(self.read("SECURITY.md") or ""))
        return next((address for address in found if not ALLOWED_EMAIL.search(address)), "")

    def allows_email(self, address: str) -> bool:
        """An image's name (icon@2x.png), an example, a noreply address or the public one."""
        lower = address.lower()
        return (
            lower.endswith(NOT_EMAIL_SUFFIX)
            or ALLOWED_EMAIL.search(address) is not None
            or lower == self.public_email.lower()
        )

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


def json_object(text: str) -> dict:
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("not an object")
    return data


def without_comments(text: str) -> str:
    """YAML or shell text without its comments."""
    return re.sub(r"(?m)(^|\s)#.*$", "", text)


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
    top = 0  # how far the rules are indented
    field = 0  # how far the rule's own keys are indented; its comment's lines are further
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
        top = top or indent
        if indent and indent == top and re.match(r"^[a-z0-9-]+:", stripped):
            name, _, value = stripped.partition(":")
            current, field, in_comment = name, 0, False
            rules[name] = (value.strip().strip("\"'"), "")
        elif indent > top and current:
            field = field or indent
            key, _, value = stripped.partition(":")
            status, comment = rules[current]
            if indent == field:
                in_comment = key == "comment"
                if key == "status":
                    rules[current] = (value.strip().strip("\"'"), comment)
                elif in_comment:
                    rules[current] = (status, value.strip().lstrip(">-|").strip())
            elif in_comment:
                rules[current] = (status, (comment + " " + stripped).strip())
    return rules


# ----------------------------------------------------------------------- checks


def check_basics(p: Project) -> None:
    r = p.report
    for name, rule in REQUIRED_FILES.items():
        if not p.path(name).is_file():
            r.error(name, "missing", rule)
    for name, rule in EXPECTED_FILES.items():
        if not p.path(name).is_file():
            r.warn(name, "missing", rule)
    owners = p.read(".github/CODEOWNERS")
    if owners is not None:
        lines = [line.split("#")[0].split() for line in owners.splitlines()]
        lines = [line for line in lines if line]
        # The last matching line wins, so one naming nobody or somebody else opens a gap.
        everyone = {name.lower() for line in lines for name in line[1:]}
        if (
            not any(line[0] == "*" for line in lines)
            or any(len(line) != 2 for line in lines)
            or len(everyone) != 1
            or (p.maintainer and everyone != {f"@{p.maintainer}".lower()})
        ):
            who = f"@{p.maintainer}" if p.maintainer else "the maintainer"
            r.error(
                ".github/CODEOWNERS",
                f"should make {who} the only owner of every file ('* @<maintainer>')",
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
        r.warn(".github/ISSUE_TEMPLATE", "no bug report form", "7.1")
    workflows = p.path(".github/workflows")
    for name, rule in REQUIRED_WORKFLOWS.items():
        if not (workflows / name).is_file():
            r.error(f".github/workflows/{name}", "missing", rule)
    scorecard = p.read(".github/workflows/scorecard.yml")
    if scorecard is not None and (
        "ossf/scorecard-action@" not in scorecard or "publish_results: true" not in scorecard
    ):
        r.warn(
            ".github/workflows/scorecard.yml",
            "should run ossf/scorecard-action and publish its results",
            "6.2.6",
        )
    if not list(p.path("docs/brand").glob("*.svg")):
        r.warn("docs/brand", "no SVG sources for the brand images", "2.5")


def check_integration(p: Project, repository: str = "") -> None:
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
        p.manifest = json_object(p.read(f"{base}/manifest.json") or "{}")
    except ValueError as err:
        r.error(f"{base}/manifest.json", f"invalid JSON: {err}", "2.3")
        return
    m, where = p.manifest, f"{base}/manifest.json"
    if m.get("domain") != p.domain:
        r.error(where, f"domain should be {p.domain!r}", "2.3")
    codeowners = m.get("codeowners")
    named = codeowners[0] if isinstance(codeowners, list) and len(codeowners) == 1 else ""
    if re.fullmatch(r"@[A-Za-z0-9-]+(/[A-Za-z0-9_.-]+)?", str(named)):
        p.maintainer = str(named)[1:]
    else:
        r.error(where, 'codeowners should be ["@<maintainer>"], one account or team', "2.3")
    link = REPOSITORY.fullmatch(str(m.get("documentation", "")))
    if link is None:
        r.error(where, "documentation should be https://github.com/<owner>/<repository>", "2.3")
    else:
        p.owner, p.repo = link[1], link[2]
        url = link[0]
        if repository and url.lower() != f"https://github.com/{repository}".lower():
            r.error(where, f"documentation should be this repository, {repository}", "2.3")
        if str(m.get("issue_tracker")).lower() != f"{url}/issues".lower():
            r.error(where, f"issue_tracker should be {url}/issues", "2.3")
        name = "ha-" + p.domain.replace("_", "-")
        if p.repo.lower() != name:
            r.warn(where, f"the repository is {p.repo}, not {name}", "3.4")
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
        r.warn(where, "do the requirements log? loggers should name their loggers", "2.3")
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
        if not re.search(r"(?:^|_)flow(?:_|$)", flow.stem):  # not airflow.py
            continue
        if re.search(
            r"CONF_SCAN_INTERVAL|[\"']scan_interval[\"']|update_interval",
            flow.read_text(encoding="utf-8"),
        ):
            r.warn(
                str(flow.relative_to(p.root)),
                "can users set the polling interval? They mustn't (appropriate-polling)",
                "2.1",
            )


def check_hacs(p: Project) -> None:
    text = p.read("hacs.json")
    if text is None:
        return
    try:
        hacs = json_object(text)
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


def release_notes(text: str, version: str) -> tuple[str, list[str]]:
    """The notes the release publishes for a version, and what's wrong with them (4.2).

    The release workflow publishes exactly this, so the check and the release can't
    disagree. It reads lines, not Markdown: the notes run from the first version's
    heading to the next line starting "## ".
    """
    lines = text.replace("\r\n", "\n").split("\n")
    starts = [i for i, line in enumerate(lines) if line.startswith("## ")]
    while starts and lines[starts[0]].rstrip() == "## Unreleased":
        starts.pop(0)
    form = "## <version> (YYYY-MM-DD)" if "b" not in version else "## <version> (YYYY-MM-DD, beta)"
    wanted = form.replace("<version>", version)
    if not starts:
        return "", [f"no entry for {version}: add '{wanted}'"]
    start = starts[0]
    end = starts[1] if len(starts) > 1 else len(lines)
    problems = []
    beta = ", beta" if "b" in version else ""
    heading = re.fullmatch(
        rf"## {re.escape(version)} \((\d{{4}}-\d\d-\d\d){beta}\)", lines[start].rstrip()
    )
    if heading is None or not _is_date(heading[1]):
        problems.append(f"the first entry should be '{wanted}', not '{lines[start].rstrip()}'")
    if any(lines[i].startswith(f"## {version} (") for i in starts[1:]):
        problems.append(f"{version} has two entries")
    body = lines[start + 1 : end]
    for number, line in enumerate(body, start + 2):
        if line.strip() and not line.startswith(("- ", "  ")):
            problems.append(f"line {number}: the entry for {version} should have only bullets")
            break
        if re.match(r"\s+#{2,6}\s", line) or "<!--" in re.sub(r"`[^`]*`", "", line):
            problems.append(f"line {number}: no headings or comments in the entry for {version}")
            break
    bullets = [line for line in body if line.startswith("- ")]
    if not any(re.search(r"\w", line[2:]) for line in bullets):
        problems.append(f"the entry for {version} is empty")
    # An action in any form of the label, so a slip like a colon outside the bold shows.
    actions = [bool(re.match(r"- \*\*Action needed\b", line, re.IGNORECASE)) for line in bullets]
    if actions != sorted(actions, reverse=True):
        problems.append("**Action needed:** bullets should come first in the entry")
    if any(
        action and not line.startswith("- **Action needed:** ")
        for action, line in zip(actions, bullets, strict=True)
    ):
        problems.append("write '- **Action needed:** ' exactly")
    return "\n".join(body).strip("\n") + "\n", problems


def check_changelog(p: Project, releasing: bool = False) -> None:
    text = p.read("CHANGELOG.md")
    if text is None or not VERSION.match(p.version):
        return
    # Once its tag exists an entry is published, not being released, and stays as it is.
    tags = git(p, "tag", "--list", f"v{p.version}", p.version)  # older tags may have no v
    if not releasing and (tags or "").strip():
        return
    for problem in release_notes(text, p.version)[1]:
        p.report.error("CHANGELOG.md", problem, "4.2")
    # A comment or code block left open above the entry would hide it from readers. This
    # reads lines, not Markdown, so it only asks.
    before = re.sub(r"(?<!`)`[^`\n]+`(?!`)", "", text.split(f"\n## {p.version} (", 1)[0])
    if before.rfind("<!--") > before.rfind("-->") or before.count("\n```") % 2:
        p.report.warn("CHANGELOG.md", f"is the entry for {p.version} in a comment or code?", "4.2")
    after = [h for h in re.findall(r"(?m)^## (.+)$", text) if h.strip() != "Unreleased"][1:2]
    if after and re.fullmatch(rf"\W*(?:{'|'.join(SUBSECTIONS)})\W*", after[0], re.IGNORECASE):
        p.report.warn(
            "CHANGELOG.md",
            f"the release's notes stop at '## {after[0]}': put its bullets in the entry",
            "4.2",
        )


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
                p.report.error(
                    where,
                    f"{name}: status should be done, todo or exempt, on a line of its own",
                    "2.1",
                )
            elif status != "done" and not comment:
                p.report.error(where, f"{name}: {status} needs a comment", "2.1")
            if status == "todo" and release and tier != "platinum":
                p.report.error(where, f"{name} is todo; a release needs Gold", "2.1")
            if status == "todo" and tier == "platinum":
                p.report.warn(where, f"{name} is todo; the project should reach Platinum", "2.1")


def check_brand(p: Project) -> None:
    folder = f"custom_components/{p.domain}/brand"
    for name in BRAND_ICONS:
        if not p.path(f"{folder}/{name}").is_file():
            p.report.error(f"{folder}/{name}", "missing", "2.5")
        if not p.path(f"{folder}/dark_{name}").is_file():
            p.report.warn(f"{folder}/dark_{name}", "missing", "2.5")
    for name, size in {**BRAND_ICONS, **{f"dark_{n}": s for n, s in BRAND_ICONS.items()}}.items():
        path = p.path(f"{folder}/{name}")
        if path.is_file() and png_size(path) != (size, size):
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


def _images(text: str) -> list[str]:
    """The addresses of images in Markdown, in its inline form."""
    return re.findall(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)", text)


def _is_other_badge(url: str) -> bool:
    """A badge that isn't an install button or Scorecard's, by its host (5.7)."""
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
    except ValueError:
        return False
    if not host or host in ("my.home-assistant.io", "api.scorecard.dev"):
        return False
    return host in BADGE_HOSTS or "badge" in parts.path.lower()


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

    intro = text.split("\n## ", 1)[0]
    if "api.scorecard.dev/projects/github.com/" not in intro:
        r.warn(where, "no OpenSSF Scorecard badge on the line after the title", "6.2.6")
    found = re.findall(r"^## (.+?)\s*$", text, re.MULTILINE)
    positions = []
    for heading in found:
        index = next(
            (i for i, (pat, _) in enumerate(README_SECTIONS) if re.fullmatch(pat, heading)),
            None,
        )
        if index is not None:
            positions.append(index)
    if positions != sorted(positions):
        r.warn(where, "sections aren't in the template's order", "5.1")
    for i, (pat, expected) in enumerate(README_SECTIONS):
        if i not in positions and (expected is True or (expected == "cloud" and p.cloud)):
            rule = "5.5" if expected == "cloud" else "5.1"
            r.warn(where, f"no '## {pat}' section: is its content elsewhere?", rule)
    if not re.search(
        r"<!-- ha-marketplace:exclude-start -->\s*\n## Installation\n.*?"
        r"<!-- ha-marketplace:exclude-end -->\s*\n## ",
        text,
        re.DOTALL,
    ):
        r.warn(where, "'## Installation' isn't between the ha-marketplace:exclude markers", "5.7")

    blocks = standard_blocks()
    fill = {"<domain>": p.domain}
    if p.owner:
        fill |= {"<owner>": p.owner, "<repository>": p.repo}
    body = _norm(text)
    # GitHub ignores the case of an owner and a repository, so their links may differ in it.
    for form in (f"{p.owner}/{p.repo}", f"owner={p.owner}&repository={p.repo}"):
        body = re.sub(re.escape(form), form, body, flags=re.IGNORECASE)

    def need(section: str, index: int, label: str, alternative: str | None = None) -> None:
        report = r.warn if section == "5.7" else r.error
        paragraphs = blocks.get(section, [])
        if index >= len(paragraphs):
            r.error("STANDARD.md", "standard text not found", section)
            return
        if any(_pattern(text, fill).search(body) for text in _variants(paragraphs[index])):
            return
        if alternative and alternative in body:
            return
        report(where, f"standard text ({label}) is missing or changed", section)

    # The hobby notice may be in the project's own words, so only its absence shows.
    if "hobby" not in intro.lower():
        r.warn(where, "do the notices say it's a hobby project, offered as is?", "5.2")
    if p.unofficial:
        need("5.2", 1, "unofficial notice")
        ways = blocks.get("5.2", [])[3:5]
        if p.cloud and not any(_pattern(s, fill).search(body) for s in ways):
            r.warn(where, "do the notices say how it connects to the service?", "5.2")
    need("5.2", 2, "no-warranty notice")
    if p.minimum_ha:
        # 2026.4 says 2026.4.0, but not 2026.4.1.
        minimum = re.escape(p.minimum_ha.removesuffix(".0")) + r"(\.0)?"
        if not re.search(rf"(?<![\d.]){minimum}(?!\.?\d)", text):
            r.error(where, f"should give the minimum version, {p.minimum_ha}", "2.7")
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
        # A project with no AI-written code leaves out the first sentence.
        without = _norm(first).split(". ", 1)[1]
        if not any(_pattern(form, fill).search(body) for form in (first, alt_first, without)):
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
    others = [url for url in _images(text) if _is_other_badge(url)]
    if others:
        r.warn(where, f"badges other than the install buttons and Scorecard: {len(others)}", "5.7")
    if re.search(r"\bTODO\b", text):
        r.warn(where, "contains TODO, which a release can't have", "4.3.3")
    for name in ["README.md", "CHANGELOG.md"] + [
        f.relative_to(p.root).as_posix() for f in sorted(p.path("docs").rglob("*.md"))
    ]:
        if found := LATIN.search(p.read(name) or ""):
            r.warn(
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
        if not p.author:
            r.error("NOTICE", "needs 'Copyright <year> <author> and contributors'", "7.1")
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
            r.warn("NOTICE", "does it say the brand images are original?", "7.1")
        addresses = [m[0] for m in EMAIL.finditer(text) if not p.allows_email(m[0])]
        if any(COPYRIGHT.search(line) and EMAIL.search(line) for line in text.splitlines()):
            r.error("NOTICE", "the copyright line has an email address", "3.3")
        elif addresses:
            r.warn("NOTICE", "is its email address only a credit for adapted code?", "3.3")
    text = p.read("CODE_OF_CONDUCT.md")
    if text is not None:
        if "Contributor Covenant 3.0" not in text:
            r.warn("CODE_OF_CONDUCT.md", "should be the Contributor Covenant 3.0", "7.1")
        if "[NOTE:" in text:
            r.warn("CODE_OF_CONDUCT.md", "still has the Covenant's [NOTE: ...] placeholders", "7.1")
        if not any(p.allows_email(m[0]) for m in EMAIL.finditer(text)):
            r.warn("CODE_OF_CONDUCT.md", "should give the public email as its contact", "7.1")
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
            r.warn("CONTRIBUTING.md", "needs a Reporting section", "7.1")
        if "AI" not in text:
            r.warn("CONTRIBUTING.md", "needs the policy on AI-assisted contributions", "7.1")
        if "Apache" not in text:
            r.warn(
                "CONTRIBUTING.md",
                "should say contributions are licensed under the Apache License 2.0",
                "7.1",
            )
    text = p.read(".github/pull_request_template.md")
    if text is not None and "AI" not in text:
        r.warn(
            ".github/pull_request_template.md",
            "the checklist should ask about AI assistance",
            "7.1",
        )
    text = p.read(".github/ISSUE_TEMPLATE/config.yml")
    if text is not None:
        if not re.search(r"^blank_issues_enabled:\s*false", text, re.MULTILINE):
            r.warn(
                ".github/ISSUE_TEMPLATE/config.yml",
                "blank_issues_enabled should be false",
                "7.1",
            )
        if "security" not in text.lower():
            r.warn(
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
        r.warn(
            ".github/ISSUE_TEMPLATE",
            "needs a 'Variant report' form for untested variants",
            "6.8.4",
        )


def check_dependency_audit(p: Project) -> None:
    """6.2.4: CI audits the manifest's requirements, and the README says how."""
    # Any workflow but the release's, which uses pip-audit to list what was installed.
    workflows = [
        file.read_text(encoding="utf-8", errors="replace")
        for file in p.path(".github/workflows").glob("*.y*ml")
        if file.stem != "release"
    ]
    commands = without_comments("\n".join(workflows))
    where, rule = ".github/workflows/tests.yml", "6.2.4"
    if not re.search(r"pip-audit(?!==)", commands):
        p.report.error(where, "no job auditing the manifest's requirements with pip-audit", rule)
    elif "pip-audit --strict" not in commands or "check_requirements.py" not in commands:
        p.report.warn(where, "does a job audit the manifest's requirements, strictly?", rule)
    if not p.path("scripts/check_requirements.py").is_file():
        p.report.error("scripts/check_requirements.py", "missing", "6.2.4")
    if not re.search("vulnerabilit|advisor", p.read("README.md") or "", re.IGNORECASE):
        p.report.warn(
            "README.md",
            "should say how dependencies are checked for known vulnerabilities",
            "6.2.4",
        )


def check_tests(p: Project) -> None:
    tests = [f for f in p.path("tests").rglob("*.py")] if p.path("tests").is_dir() else []
    conftest = p.read("tests/conftest.py") or ""
    if not tests:
        p.report.error("tests", "no tests", "2.6")
    elif "autouse=True" not in conftest or "used from" not in conftest:
        p.report.warn(
            "tests/conftest.py",
            "does a fixture fail every test on a deprecated use Home Assistant reports?",
            "2.6",
        )
    for name in ("requirements_test.txt", "requirements_ci.txt"):
        text = re.sub(r"\\\n", " ", p.read(name) or "")  # a line may go on after a backslash
        for line in text.splitlines():
            # Hashes and a marker ("; python_version ...") don't change what's pinned.
            line = re.split(r"#|;|\s--hash", line, maxsplit=1)[0].strip()
            line = re.sub(r"\s*==\s*", "==", line)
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


def noreply_account(email: str) -> str:
    """The account in a GitHub noreply address, or "" for any other address."""
    found = re.fullmatch(r"(?:\d+\+)?(.+)@users\.noreply\.github\.com", email, re.IGNORECASE)
    return found[1].lower() if found else ""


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
    commits = [r.strip("\n").split("\x1f", 5) for r in log.split("\x1e") if r.strip("\n")]
    # Certainly the maintainer: the owner's or code owner's account, by its noreply address
    # or used as a name, and NOTICE's author. Anyone else is only named, to be looked at.
    accounts = {name.lower() for name in (p.owner, p.maintainer) if name}
    names = accounts | ({p.author.lower()} if p.author else set())
    others, credited = set(), []
    for sha, author, author_email, committer, committer_email, message in commits:
        where = f"commit {sha[:7]}"
        for name, email in ((author, author_email), (committer, committer_email)):
            if noreply_account(email) or email.lower() == "noreply@github.com":
                continue
            if name.lower() in names:
                p.report.error(where, f"{name}'s commits should use the noreply address", "3.3")
            elif not name.endswith("[bot]"):
                others.add(name)
        # In anyone's commit, a line that gives the maintainer's name and another address.
        for name, address in re.findall(r"(?m)^[\w-]+: *([^<\n]*?) *<([^>\s]+@[^>\s]+)>", message):
            if name.lower() in names and not noreply_account(address):
                p.report.error(where, f"the message has an email address of {name}'s", "3.3")
        account = noreply_account(author_email)
        if account not in accounts and (account or author.lower() not in names):
            # A contributor's own, or the maintainer's from an account this can't know.
            if TRAILER.search(message) and not author.endswith("[bot]"):
                credited.append(sha[:7])
            continue
        if committer_email.lower() == "noreply@github.com":
            # Merging on GitHub adds these when a pull request has other authors, after its
            # checks have run, and the commit can't be changed then.
            message, added = re.subn(r"(?mi)^Co-authored-by:.*$", "", message)
            credited += [sha[:7]] if added else []
        if TRAILER.search(message):
            p.report.error(where, "the message has co-author or other trailer lines", "3.3")
        for match in EMAIL.finditer(message):
            # Git can make an address up from a computer's own name, such as alex@laptop.local.
            if not p.allows_email(match[0]) or match[0].lower().endswith(".local"):
                p.report.error(where, "the message has an email address", "3.3")
                break
    if credited:
        p.report.warn(
            "git history",
            f"co-author or session lines in {', '.join(credited)}: is any from an AI tool, or in "
            "a commit of the maintainer's?",
            "3.3",
        )
    if "/" in p.maintainer:
        p.report.warn(
            "git history",
            f"the members of {p.maintainer} aren't known here: check that their commits have no "
            "co-author lines",
            "3.3",
        )
    if others:
        p.report.warn(
            "git history",
            f"commits by {', '.join(sorted(others))} show an email address: is any the maintainer?",
            "3.3",
        )


def _audit_line(text: str, label: str) -> str:
    """What follows a label at the start of a line, which may be a bullet or bold."""
    name = re.escape(label.rstrip(":"))
    found = re.search(rf"(?m)^[ \t]*(?:[-*] )?\**{name}\**:\**[ \t]+(\S.*?)[ \t]*$", text)
    return found[1] if found else ""


def check_release(p: Project) -> None:
    """Only when releasing: the audit report for this version (4.3.3)."""
    name = f"docs/audits/{p.version}.md"
    text = p.read(name)
    if text is None:
        p.report.error(name, "missing: every release needs an audit report", "4.3.3")
    else:
        for label in AUDIT_HEADER:
            if not _audit_line(text, label):
                p.report.error(name, f"no '{label}' line in the header", "4.3.3")
            elif "TODO" in _audit_line(text, label):
                p.report.error(name, f"'{label}' isn't filled in", "4.3.3")
        if _audit_line(text, "Standard:").split(" ")[0] != standard_version():
            p.report.error(name, f"isn't an audit against {standard_version()}", "4.3.3")
        named = _audit_line(text, "Version:").split(" ")[0].strip("*`,;").removeprefix("v")
        if named != p.version:
            p.report.error(name, f"doesn't say it audits {p.version}", "4.3.3")
    if re.search(r"\bTODO\b", p.read("README.md") or ""):
        p.report.error("README.md", "a release can't have TODO left", "4.3.3")
    if re.search(r"\bTODO\b", release_notes(p.read("CHANGELOG.md") or "", p.version)[0]):
        p.report.error("CHANGELOG.md", "the entry being released can't have TODO left", "4.3.3")


def check_actions(p: Project, where: str, content: str) -> None:
    """Every action a workflow uses is pinned: a commit, or an image's digest."""
    uses = r"^\s*(?:-\s*)?(?:\{(?:.*,)?\s*)?uses:\s*[\"']?([^\s#\"',}]+)"
    for use in re.findall(uses, content, re.MULTILINE):
        pinned = r"[.$]/.*|docker://.+@sha256:[0-9a-f]{64}|[\w.-]+/[\w./-]+@[0-9a-f]{40}"
        if not re.fullmatch(pinned, use):
            p.report.error(where, f"not pinned to a full commit SHA: {use}", "6.2.2")


def check_repository(p: Project, files: list[Path]) -> None:
    r = p.report
    text = p.read(".gitignore")
    if text is not None:
        # Git's own answer for a file of each kind, which follows wildcards and exceptions.
        files_of = {pattern: f"x/{pattern.replace('*', 'x')}" for pattern in GITIGNORE}
        listed = git(
            p, "-c", "core.excludesFile=/dev/null", "check-ignore", "--no-index", *files_of.values()
        )
        ignored = set((listed or "").splitlines())
        if listed is None:  # not a git repository, or nothing is ignored
            lines = {line.strip() for line in text.splitlines()}
            ignored = {files_of[pattern] for pattern in GITIGNORE if pattern in lines}
        for pattern in GITIGNORE:
            if files_of[pattern] not in ignored:
                r.error(".gitignore", f"should exclude {pattern}", "6.1.5")
    text = p.read(".github/dependabot.yml")
    if text is not None:
        for ecosystem in ("github-actions", "pip"):
            if not re.search(rf"package-ecosystem:\s*[\"']?{ecosystem}", text):
                r.error(".github/dependabot.yml", f"no version updates for {ecosystem}", "6.2.2")
    scheduled = False
    for workflow in sorted(p.path(".github/workflows").glob("*.y*ml")):
        where = str(workflow.relative_to(p.root))
        content = workflow.read_text(encoding="utf-8", errors="replace") + "\n"
        top = re.search(
            r"^permissions:[ \t]*(\S.*)?\n((?:(?:[ \t#].*)?\n)*)", content, re.MULTILINE
        )
        if top is None:
            r.error(where, "needs top-level permissions (contents: read)", "6.2.2")
        else:
            inline, block = (top[1] or "").split("#")[0].strip(" \t\"'"), top[2]
            granted = re.findall(r"^\s+[\w-]+:\s*[\"']?(\w+)", block, re.MULTILINE)
            if inline.startswith("{"):
                granted += re.findall(r":\s*[\"']?(\w+)", inline)
            elif inline not in ("", "read-all"):
                granted.append(inline)
            if any(g not in ("read", "none") for g in granted):
                r.error(where, "top-level permissions must be read-only", "6.2.2")
        check_actions(p, where, content)
        if where.endswith("/tests.yml"):
            scheduled = scheduled or "schedule:" in content
            # A warning: a job can take the version from somewhere this can't follow.
            if p.minimum_ha and not _names_version(content, p.minimum_ha):
                r.warn(where, f"names no job for the minimum version, {p.minimum_ha}", "2.7")
        elif "/.github/workflows/tests.yml" in content:
            scheduled = scheduled or "schedule:" in content
    if not scheduled:
        r.warn(
            ".github/workflows/tests.yml",
            "no scheduled run (at least weekly, against the newest release and beta)",
            "7.3.1",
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
    for action in sorted(p.path(".github/actions").glob("**/action.y*ml")):
        where = str(action.relative_to(p.root))
        check_actions(p, where, action.read_text(encoding="utf-8", errors="replace"))
    release = p.read(".github/workflows/release.yml")
    if release is not None:
        release = without_comments(release)
        for needed, why in (
            ("release: true", "the standard's release check"),
            ("default_branch", "a guard to release only from the default branch"),
            ("tests.yml", "the full tests"),
            ("validate.yml", "hassfest and HACS validation"),
            ("name: release-notes", "the release notes this check takes from the changelog"),
        ):
            if needed not in release:
                r.error(".github/workflows/release.yml", f"doesn't run or set {why}", "4.3.1")
        if "environment:" not in release:
            r.error(".github/workflows/release.yml", "has no release environment", "4.3.1")
        elif not re.search(r"environment:\s*(?:name:\s*)?[\"']?release\b", release):
            r.warn(".github/workflows/release.yml", "is its environment 'release'?", "4.3.1")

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
            if p.allows_email(address):
                continue
            r.error(
                rel, "an email address other than the public one, which SECURITY.md gives", "3.3"
            )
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
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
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
            row["error"] = "a should rule needs no exception: remove the row"
        elif kind not in EXCEPTION_KINDS:
            row["error"] = f"kind '{kind}' isn't one of {', '.join(EXCEPTION_KINDS)}"
        elif not why or not approved:
            row["error"] = "needs why it isn't met and who approved it"
        elif kind == "Permanent" and expected != "Permanent":
            row["error"] = "a Permanent exception's expected date is 'Permanent'"
        elif kind != "Permanent" and not _is_date(expected):
            row["error"] = f"expected date '{expected}' isn't a real date, as YYYY-MM-DD"
        elif p.author and approved.removeprefix("@").lower() not in (
            p.author.lower(),
            p.maintainer.lower(),
        ):
            row["error"] = (
                f"approved by '{approved}': only the maintainer approves, by account "
                f"(@{p.maintainer}) or as named in NOTICE ({p.author})"
            )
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


def run(root: Path, release: bool = False, repository: str = "") -> Report:
    report = Report()
    p = Project(root=root, report=report)
    check_integration(p, repository)  # first: it finds the owner
    check_basics(p)
    if p.domain:
        check_hacs(p)
        check_changelog(p, release)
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
        "--release", action="store_true", help="also check what a release needs (4.3.3)"
    )
    parser.add_argument(
        "--repository", default="", help="owner/name the project is in, to check its links (2.3)"
    )
    parser.add_argument(
        "--notes", type=Path, help="with --release, write the release notes to this file (4.2)"
    )
    args = parser.parse_args(argv)
    if args.notes and not args.release:
        parser.error("--notes needs --release")
    root = Path(args.path).resolve()
    report = run(root, release=args.release, repository=args.repository)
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
    if report.errors:
        return 1
    if args.notes:
        manifest = next(root.glob("custom_components/*/manifest.json"))
        version = json.loads(manifest.read_text(encoding="utf-8"))["version"]
        changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
        args.notes.write_text(release_notes(changelog, version)[0], encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
