"""The check and the template agree: a project made from the template passes the check
(once it has brand images), and breaking a rule makes the check fail."""

from __future__ import annotations

import os
import re
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import pytest
import yaml
from copier import run_copy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "check"))

import check_standard  # noqa: E402

OWNER = "acme-fan"
AUTHOR = "Alex Example"
PEOPLE = {"owner": OWNER, "author": AUTHOR, "public_email": "hello@fans.dev"}
VENDOR = {
    **PEOPLE,
    "domain": "acme_heater",
    "product": "Acme Heater",
    "company": "Acme",
    "trademarks": "Acme and HeatPro",
    "device": "heater",
    "equipment": "heaters",
    "description": "The Acme Heater is a heater with Wi-Fi.",
    "website": "https://www.acme.example",
    "first_date": "2026-11-19",
}
OWN = {
    **PEOPLE,
    "domain": "my_sensor",
    "product": "My Sensor",
    "device": "sensor",
    "description": "My Sensor is a homemade temperature sensor.",
    "website": "https://sensor.example",
    "iot_class": "local_polling",
    "first_date": "2026-11-19",
}


def _png(width: int, height: int) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        )

    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    rows = b"".join(b"\0" + b"\0\0\0\0" * width for _ in range(height))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )


def _make(tmp_path: Path, answers: dict[str, str]) -> Path:
    dst = tmp_path / "project"
    run_copy(
        str(ROOT),
        dst,
        data=answers,
        defaults=True,
        unsafe=True,
        quiet=True,
        vcs_ref="HEAD",
    )
    brand = dst / "custom_components" / answers["domain"] / "brand"
    brand.mkdir()
    for prefix in ("", "dark_"):
        (brand / f"{prefix}icon.png").write_bytes(_png(256, 256))
        (brand / f"{prefix}icon@2x.png").write_bytes(_png(512, 512))
        (brand / f"{prefix}logo.png").write_bytes(_png(512, 256))
        (brand / f"{prefix}logo@2x.png").write_bytes(_png(1024, 512))
        (dst / "docs" / "brand" / f"{prefix}icon.svg").write_text("<svg/>")
    _git(dst, "init", "-q")
    _git(dst, "add", "-A")
    _git(dst, "commit", "-q", "-m", "First commit")
    return dst


def _git(path: Path, *args: str) -> None:
    identity = ["-c", "user.name=Alex Example", "-c", f"user.email={NOREPLY}"]
    subprocess.run(["git", *identity, "-C", str(path), *args], check=True)


NOREPLY = "1+acme-fan@users.noreply.github.com"


@pytest.fixture(scope="module")
def vendor(tmp_path_factory) -> Path:
    return _make(tmp_path_factory.mktemp("vendor"), VENDOR)


@pytest.fixture
def project(vendor, tmp_path) -> Path:
    copy = tmp_path / "copy"
    shutil.copytree(vendor, copy)
    return copy


def _errors(path: Path) -> list[str]:
    return check_standard.run(path).errors


def _edit(path: Path, name: str, old: str, new: str) -> None:
    file = path / name
    text = file.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {name}"
    file.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_vendor_project_passes(vendor):
    report = check_standard.run(vendor)
    assert report.errors == []
    assert any(w.startswith("README.md: contains TODO") for w in report.warnings)


def test_own_product_passes(tmp_path):
    project = _make(tmp_path, OWN)
    assert _errors(project) == []
    readme = (project / "README.md").read_text(encoding="utf-8")
    assert "**Unofficial.**" not in readme
    assert "## Load on" not in readme


def test_template_license_is_the_standards_license():
    assert (ROOT / "template" / "LICENSE").read_bytes() == (ROOT / "LICENSE").read_bytes()


def test_template_standard_version_matches():
    assert (ROOT / "template" / ".standard-version").read_text().strip() == (
        check_standard.standard_version()
    )


MANIFEST = "custom_components/acme_heater/manifest.json"
QUALITY = "custom_components/acme_heater/quality_scale.yaml"

BREAKS = [
    (
        "custom_components/acme_heater/manifest.json",
        '"requirements": []',
        '"requirements": ["a>=1"]',
        "not pinned exactly",
    ),
    ("NOTICE", "trademark", "name", "trademark paragraph"),
    (
        ".github/workflows/release.yml",
        "release-notes",
        "own-notes",
        "release notes this check takes",
    ),
    ("README.md", "used here only to say", "used to say", "unofficial notice"),
    ("README.md", "lengthy, iterative process", "quick process", "how it's made"),
    ("README.md", "even if advised", "unless advised", "5.8"),
    ("CHANGELOG.md", "## 0.1.0b1 (2026-11-19, beta)", "## 0.1.0b1", "the first entry should be"),
    (
        "custom_components/acme_heater/manifest.json",
        '"0.1.0b1"',
        '"1.0.0"',
        "isn't 0.MINOR",
    ),
    (
        "custom_components/acme_heater/manifest.json",
        '"@acme-fan"',
        '"@someone"',
        "CODEOWNERS: should make @someone",
    ),
    (
        "custom_components/acme_heater/quality_scale.yaml",
        "  config-flow: done\n",
        "",
        "config-flow isn't listed",
    ),
    (
        ".github/workflows/tests.yml",
        "@3d3c42e5aac5ba805825da76410c181273ba90b1",
        "@v7",
        "not pinned",
    ),
    (".gitignore", "*.har\n", "", "should exclude *.har"),
    ("NOTICE", "Alex Example and contributors", "Someone", "Copyright"),
    (
        "CONTRIBUTING.md",
        "Thanks for helping.",
        "Write to someone@mailhost.dev.",
        "email address",
    ),
    ("hacs.json", '"zip_release": true', '"zip_release": false', "zip_release"),
    ("LICENSE", "Apache License", "Other License", "LICENSE"),
    (
        "CHANGELOG.md",
        "- **TODO**: user-facing changes",
        (
            "- **Entities**: renamed.\n- **Action needed:** update automations.\n- **TODO**: "
            "user-facing changes"
        ),
        "should come first",
    ),
    ("CHANGELOG.md", "- **First test release**", "First test release", "only bullets"),
    ("requirements_ci.txt", "pytest-cov==7.1.0", "pytest-cov", "not pinned exactly"),
    (".github/workflows/tests.yml", "pip-audit --strict", "echo --strict", "pip-audit"),
    ("hacs.json", '"hide_default_branch": true', '"hide_default_branch": false', "hide_default"),
    ("hacs.json", '"2026.3.1"', '"2025.12.0"', "2026.3.1 or later"),
    ("hacs.json", '"2026.3.1"', '"2026.3.0"', "no build for 2026.3.0"),
    ("README.md", "Home Assistant 2026.3.1 or later", "Home Assistant", "minimum version"),
    (".gitignore", "*.har", "*.har\n!*.har", "should exclude *.har"),
    (".gitignore", "*.har", "/*.har", "should exclude *.har"),
    (QUALITY, "config-flow: done", "config-flow: {status: done}", "on a line of its own"),
    (".github/dependabot.yml", "package-ecosystem: pip", "package-ecosystem: npm", "for pip"),
    ("README.md", "No warranty, no liability", "Warranty", "no-warranty notice"),
    ("hacs.json", "{", "[{", "invalid JSON"),
    (MANIFEST, "{", "[{", "invalid JSON"),
    (".github/workflows/release.yml", "  release:", "  # release: true\n  release:", None),
    ("hacs.json", '"filename": "', '"filename": "x', "filename should be"),
    ("hacs.json", '"name": "', '"name": "x', "match the manifest's name"),
    (MANIFEST, '"domain": "', '"domain": "x', "domain should be"),
    ("README.md", "# Acme Heater (unofficial) for", "# Acme Heater for", "first line should be"),
    ("README.md", "not a guarantee", "a promise", "aims, not a guarantee"),
    (QUALITY, "    comment: ", "    note: ", "needs a comment"),
    (QUALITY, "config-flow: done", "config-flow: finished", "status should be"),
    ("NOTICE", '"AS IS"', "AS IT IS", "AS IS and no-liability"),
    ("NOTICE", "liability", "promise", "AS IS and no-liability"),
    ("NOTICE", "and contributors", "<a@mailhost.dev> and contributors", "the copyright line has"),
    (".github/dependabot.yml", "github-actions", "npm", "updates for github-actions"),
    (".github/workflows/codeql.yml", "permissions:\n  contents: read\n", "", "needs top-level"),
    (".github/workflows/standard.yml", "/check.yml@", "/other.yml@", "standard's shared check"),
    (".github/workflows/release.yml", "release: true", "release: false", "release check"),
    (".github/workflows/release.yml", "/validate.yml", "/other.yml", "hassfest and HACS"),
    (".github/workflows/release.yml", "    environment: release\n", "", "no release environment"),
    (".standard-version", "0.2.0", "0.1.0", "change the two together"),
    (
        "pyproject.toml",
        '"if TYPE_CHECKING:"]',
        '"if TYPE_CHECKING:", "except ImportError:"]',
        "mark version code",
    ),
    (".github/workflows/release.yml", "default_branch", "any_branch", "default branch"),
    (
        ".github/workflows/release.yml",
        "uses: ./.github/workflows/tests.yml",
        "run: echo",
        "full tests",
    ),
    (
        "CHANGELOG.md",
        "## 0.1.0b1 (2026-11-19, beta)",
        "## 0.1.0b2 (2026-11-20, beta)\n\n- **x**: y.\n\n## 0.1.0b1 (2026-11-19, beta)",
        "the first entry should be '## 0.1.0b1",
    ),
    (
        "custom_components/acme_heater/quality_scale.yaml",
        "  strict-typing:\n    status: todo",
        "  strict-typing:\n    status: todo",
        None,
    ),
]


@pytest.mark.parametrize(("name", "old", "new", "expected"), BREAKS)
def test_breaking_a_rule_fails(project, name, old, new, expected):
    _edit(project, name, old, new)
    if expected is None:  # a should rule: a warning, not an error
        report = check_standard.run(project)
        assert report.errors == []
        assert report.warnings
        return
    errors = _errors(project)
    assert any(expected in error for error in errors), errors


SHOULDS = [
    ("README.md", "Hobby project", "Project", "hobby project"),
    ("README.md", "may not be permitted", "is permitted", "how it connects"),
    ("README.md", "## Use cases", "## Ideas", "no '## Use cases' section"),
    ("README.md", "## Load on Acme's service", "## Limits", "no '## Load on"),
    ("README.md", "## Development", "## Prerequisites", "aren't in the template's order"),
    ("README.md", "repository=ha-acme-heater", "repository=ha-other", "HACS button"),
    ("README.md", "api.scorecard.dev", "scorecard.example", "no OpenSSF Scorecard badge"),
    ("README.md", "a heater with Wi-Fi.", "a heater, e.g. a big one.", "e.g."),
    ("README.md", "a heater with Wi-Fi.", "a heater, a fan, etc.", "etc."),
    ("README.md", "<!-- ha-marketplace:exclude-start -->\n", "", "exclude markers"),
    (".github/ISSUE_TEMPLATE/config.yml", "false", "true", "blank_issues_enabled"),
    ("CODE_OF_CONDUCT.md", "Contributor Covenant 3.0", "Our rules", "Contributor Covenant"),
    ("CODE_OF_CONDUCT.md", "hello@fans.dev", "us", "public email"),
    ("CONTRIBUTING.md", "## Reporting", "## Reports", "Reporting section"),
    ("NOTICE", "original artwork", "artwork", "brand images are original"),
    (".github/workflows/release.yml", "environment: release", "environment: live", "'release'?"),
    (".github/workflows/tests.yml", "pip-audit --strict", "pip-audit", "strictly?"),
]


@pytest.mark.parametrize(("name", "old", "new", "expected"), SHOULDS)
def test_skipping_a_should_only_warns(project, name, old, new, expected):
    _edit(project, name, old, new)
    report = check_standard.run(project)
    assert report.errors == []
    assert any(expected in warning for warning in report.warnings), report.warnings


@pytest.mark.parametrize(
    ("name", "pattern", "expected"),
    [
        ("README.md", "(?i)vulnerabilit(y|ies)", "known vulnerabilities"),
        ("tests/conftest.py", "autouse=True", "fail every test on a deprecated"),
    ],
)
def test_wording_the_check_cant_be_sure_about_warns(project, name, pattern, expected):
    file = project / name
    file.write_text(re.sub(pattern, "x", file.read_text(encoding="utf-8")), encoding="utf-8")
    report = check_standard.run(project)
    assert report.errors == []
    assert any(expected in w for w in report.warnings), report.warnings


def test_missing_should_files_only_warn(project):
    for name, rule in check_standard.EXPECTED_FILES.items():
        (project / name).unlink()
        report = check_standard.run(project)
        assert any(f"{name}: missing ({rule})" in w for w in report.warnings), name
    for name in ("dark_icon.png", "dark_icon@2x.png"):
        (project / "custom_components/acme_heater/brand" / name).unlink()
    shutil.rmtree(project / "docs/brand")
    assert _errors(project) == []


def test_a_plain_readme_with_the_required_content_passes(project):
    """Headings, order and the hobby notice's wording are the project's own (5.1, 5.2)."""
    readme = project / "README.md"
    text = readme.read_text(encoding="utf-8")
    start = text.index("> **Hobby project")
    end = text.index("> **Unofficial.**")
    text = text[:start] + "> A hobby project, still changing, offered as is.\n>\n" + text[end:]
    text = re.sub(r"(?m)^## (?!License)(.+)$", r"## About \1", text)
    readme.write_text(text, encoding="utf-8")
    assert _errors(project) == []


# --- Any owner (2.3, 3) ---------------------------------------------------------------


def test_links_must_name_the_repository_the_check_runs_in(project):
    run = check_standard.run
    assert run(project, repository="acme-fan/ha-acme-heater").errors == []
    assert run(project, repository="Acme-Fan/HA-acme-heater").errors == []
    errors = run(project, repository="someone/ha-acme-heater").errors
    assert any("this repository, someone/ha-acme-heater" in e for e in errors), errors


def test_a_repository_with_another_name_only_warns(project):
    for path in project.rglob("*"):
        if path.is_file() and ".git/" not in str(path) and path.suffix in (".md", ".json", ".yml"):
            text = path.read_text(encoding="utf-8")
            path.write_text(text.replace("ha-acme-heater", "heater"), encoding="utf-8")
    report = check_standard.run(project, repository="acme-fan/heater")
    assert report.errors == []
    assert any("not ha-acme-heater (3.4)" in w for w in report.warnings), report.warnings


def test_an_organization_has_a_person_or_team_as_maintainer(tmp_path):
    for maintainer in ("alex", "acme-fan/heater-team"):
        folder = tmp_path / maintainer.replace("/", "-")
        project = _make(folder, {**VENDOR, "maintainer": maintainer})
        assert _errors(project) == [], maintainer
        owners = (project / ".github/CODEOWNERS").read_text(encoding="utf-8")
        assert owners.endswith(f"* @{maintainer}\n")
        warned = any("aren't known here" in w for w in check_standard.run(project).warnings)
        assert warned is ("/" in maintainer)  # a team's members can't be read from the files
        _edit(project, ".github/CODEOWNERS", f"@{maintainer}", "@acme-fan")
        assert any("CODEOWNERS" in e for e in _errors(project))


def test_letter_case_in_names_doesnt_matter(project):
    manifest = "custom_components/acme_heater/manifest.json"
    _edit(
        project,
        manifest,
        "github.com/acme-fan/ha-acme-heater",
        "github.com/Acme-Fan/ha-acme-heater",
    )
    _edit(project, manifest, '"@acme-fan"', '"@ACME-fan"')
    assert _errors(project) == []


def _commit(project: Path, name: str, email: str, message: str = "x") -> None:
    subprocess.run(
        ["git", "-c", f"user.name={name}", "-c", f"user.email={email}", "-C", str(project),
         "commit", "-q", "--allow-empty", "--allow-empty-message", "-m", message],
        check=True,
    )  # fmt: skip


@pytest.mark.parametrize("name", ["Alex Example", "alex example", "acme-fan"])
@pytest.mark.parametrize("role", ["AUTHOR", "COMMITTER"])
def test_the_maintainers_other_address_is_found(project, monkeypatch, name, role):
    monkeypatch.setenv(f"GIT_{role}_NAME", name)
    monkeypatch.setenv(f"GIT_{role}_EMAIL", "alex@mailhost.dev")
    _commit(project, "GitHub", "noreply@github.com")
    assert any("should use the noreply address" in e for e in _errors(project))


def test_a_name_that_isnt_certainly_the_maintainers_only_warns(project):
    _commit(project, "Alex", NOREPLY)
    _commit(
        project, "Alex", "2+alexk@users.noreply.github.com", "x\n\nCo-authored-by: Bo <bo@b.dev>"
    )
    _commit(project, "Alex Example", "3+other@users.noreply.github.com", "x\n\nClaude-Session: a")
    for name in ("Alex", "Bea", "Cy", "Di", "renovate[bot]"):
        _commit(project, name, f"{name}@mailhost.dev")
    report = check_standard.run(project)
    assert report.errors == []
    assert any("commits by Alex, Bea, Cy, Di show" in w for w in report.warnings), report.warnings
    lines = next(w for w in report.warnings if "co-author or session lines" in w)
    assert lines.count(",") == 2, lines  # both commits, and the sentence's own comma


def test_the_maintainers_address_in_a_contributors_commit_is_found(project):
    message = "Fix (#4)\n\nCo-authored-by: Alex Example <alex@mailhost.dev>"
    _commit(project, "A Contributor", "9+contrib@users.noreply.github.com", message)
    assert any("an email address of Alex Example's" in e for e in _errors(project))


def test_a_link_beside_the_maintainers_name_isnt_an_address(project):
    message = f"x\n\nReviewed-by: {AUTHOR} <https://github.com/acme-fan>"
    _commit(project, "A Contributor", "3+someone@users.noreply.github.com", message)
    assert _errors(project) == []


def test_githubs_own_commits_dont_warn(project):
    _commit(project, "GitHub", "noreply@github.com")
    assert not any("show an email" in w for w in check_standard.run(project).warnings)


def test_an_organizations_maintainer_is_known_by_account(tmp_path):
    project = _make(tmp_path, {**VENDOR, "author": "Acme Club", "maintainer": "jane-doe"})
    _commit(project, "Jane Doe", "2+jane-doe@users.noreply.github.com")
    assert _errors(project) == []
    _commit(project, "Jane Doe", "2+jane-doe@users.noreply.github.com", "x\n\nClaude-Session: a")
    assert any("trailer lines" in e for e in _errors(project))


def test_other_peoples_addresses_are_only_named(project):
    _commit(project, "A Contributor", "someone@mailhost.dev")
    report = check_standard.run(project)
    assert report.errors == []
    assert any("commits by A Contributor show" in w for w in report.warnings), report.warnings
    assert not any("mailhost" in w for w in report.warnings)


def test_a_computers_own_address_in_a_message_is_found(project):
    _commit(project, "Alex Example", NOREPLY, "x\n\nSigned-off-by: Al <al@laptop.local>")
    assert any("has an email address" in e for e in _errors(project))


def test_sign_offs_and_empty_messages_are_fine(project):
    _commit(project, "Alex Example", NOREPLY, f"x\n\nSigned-off-by: Alex Example <{NOREPLY}>")
    _commit(project, "Alex Example", NOREPLY, "")
    assert _errors(project) == []


@pytest.mark.parametrize(
    ("name", "found"),
    [
        ("config_flow.py", True),
        ("options_flow.py", True),
        ("flow_steps.py", True),
        ("airflow.py", False),
    ],
)
def test_only_flows_are_searched_for_a_polling_option(project, name, found):
    (project / "custom_components/acme_heater" / name).write_text("update_interval = 30\n")
    warnings = check_standard.run(project).warnings
    assert any("appropriate-polling" in w for w in warnings) is found


def test_an_example_in_the_security_policy_isnt_the_public_email(project):
    policy = project / "SECURITY.md"
    text = policy.read_text(encoding="utf-8")
    policy.write_text(f"Never post person@example.com's data.\n\n{text}", encoding="utf-8")
    assert _errors(project) == []


@pytest.mark.parametrize("named", ["0.1.0b1 (commit 1a2b3c4)", "v0.1.0b1", "`0.1.0b1`"])
def test_an_audit_report_may_say_more_about_its_version(project, named):
    _no_todo(project)
    text = _audit_report().replace("Version: 0.1.0b1", f"Version: {named}")
    (project / "docs/audits/0.1.0b1.md").write_text(text)
    assert check_standard.run(project, release=True).errors == []


@pytest.mark.parametrize("tag", ["v0.1.0b1", "0.1.0b1"])
def test_a_published_entry_isnt_judged_until_the_next_release(project, tag):
    """Its tag exists, so it can't be changed (4.1); a project may adopt after it."""
    _edit(project, "CHANGELOG.md", "## 0.1.0b1 (2026-11-19, beta)", "## [0.1.0b1] - 2026-11-19")
    assert any("the first entry should be" in e for e in _errors(project))
    _git(project, "tag", tag)
    assert _errors(project) == []
    errors = check_standard.run(project, release=True).errors
    assert any("the first entry should be" in e for e in errors), errors


@pytest.mark.parametrize(
    ("answer", "value"),
    [
        ("owner", "acme-fan\n"),
        ("maintainer", "alex "),
        ("author", " Alex"),
        ("author", ""),
        ("author", "A\nB"),
        ("product", 'Acme "Pro" Heater'),
        ("product", "Acme\\Heater"),
    ],
)
def test_the_template_refuses_names_that_break_its_files(tmp_path, answer, value):
    with pytest.raises(ValueError, match=r"Validation error|Use a|Give a name|Leave out"):
        _make(tmp_path, {**VENDOR, answer: value})


def test_mixed_owners_fail(project):
    manifest = "custom_components/acme_heater/manifest.json"
    _edit(project, manifest, "github.com/acme-fan/ha-acme-heater/issues", "github.com/x/y/issues")
    assert any("issue_tracker should be" in e for e in _errors(project))


@pytest.mark.parametrize(
    ("address", "allowed"),
    [
        ("hello@fans.dev", True),
        ("Hello@Fans.dev", True),
        ("opensource@mailhost.dev", False),
        ("someone@heater.test", True),
        ("git@github.com", True),
        ("root@homeassistant.local", True),
        ("root@camera.lan", True),
        ("root@nas.home.arpa", True),
        ("someone@example.com", True),
        ("alex@mailhost.dev", False),
    ],
)
def test_only_the_public_email_is_allowed(project, address, allowed):
    _edit(project, "CONTRIBUTING.md", "Thanks for helping.", f"Write to {address}.")
    found = any("email address" in e for e in _errors(project))
    assert found is not allowed


def test_a_project_with_no_ai_written_code_leaves_that_out(project):
    readme = project / "README.md"
    text = readme.read_text(encoding="utf-8")
    start = text.index("All of the maintainer's code")
    end = text.index("The maintainer directs the work")
    readme.write_text(text[:start] + text[end:], encoding="utf-8")
    assert _errors(project) == []


# --- The entry being released (4.2) ---------------------------------------------------

ENTRY = "## 0.1.0b1 (2026-11-19, beta)"


def _notes(text: str, version: str = "0.1.0b1") -> tuple[str, list[str]]:
    return check_standard.release_notes(text, version)


@pytest.mark.parametrize(
    "text",
    [
        f"{ENTRY}\n\n- **A**: b.\n",
        f"# Changelog\n\nAbout this file.\n\n{ENTRY}\n- A\n  more\n\n  still more\n- B",
        f"## Unreleased\n\n- C.\n\n{ENTRY}\n\n- A.\n",
        f"{ENTRY}\r\n\r\n- A.\r\n",
        f"{ENTRY}\n\n- **Action needed:** do x.\n- **Action needed:** do y.\n- B.\n",
        f"{ENTRY}\n\n- Use `<!--` in templates.\n",
        f"{ENTRY}\n\n- A.\n\n## Unreleased\n\nIdeas, not bullets.\n",
        # Older entries aren't checked, whatever they look like.
        f"{ENTRY}\n\n- A.\n\n## v0.0.9 - Winter\n\nText.\n\n### Added\n\n- B.\n\n## 0.0.9\n",
        f"{ENTRY}\n\n- A.\n\n## 0.0.8\n\n- B.\n\n## 0.0.9\n\n<!--\n## 0.0.1\n",
        f"<!-- newest first -->\n\n```\n- **Name**: change.\n```\n\n{ENTRY}\n\n- A.\n",
    ],
)
def test_a_correct_entry_passes(text):
    assert _notes(text)[1] == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("# Changelog\n", "no entry for 0.1.0b1"),
        ("## Unreleased\n\n- A.\n", "no entry for 0.1.0b1"),
        ("## 0.1.0b1\n\n- A.\n", "the first entry should be"),
        ("## 0.1.0b1 (2026-11-19)\n\n- A.\n", "the first entry should be"),
        ("## 0.1.0b1 (2026-13-45, beta)\n\n- A.\n", "the first entry should be"),
        ("## [0.1.0b1] (2026-11-19, beta)\n\n- A.\n", "the first entry should be"),
        (f"{ENTRY} - Heat pumps\n\n- A.\n", "the first entry should be"),
        (f"## 0.2.0 (2027-01-10)\n\n- B.\n\n{ENTRY}\n\n- A.\n", "the first entry should be"),
        (f"{ENTRY}\n\n- A.\n\n{ENTRY}\n\n- B.\n", "two entries"),
        (f"{ENTRY}\n", "is empty"),
        (f"{ENTRY}\n\n- \n", "is empty"),
        (f"{ENTRY}\n\n## 0.0.9\n\n- A.\n", "is empty"),
        (f"{ENTRY}\n\nSome text.\n\n- A.\n", "only bullets"),
        (f"{ENTRY}\n\n- A.\n\n### 0.0.9\n\n- B.\n", "only bullets"),
        (f"{ENTRY}\n\n- A.\n\n # Older\n", "only bullets"),
        (f"{ENTRY}\n\n- A.\n\n<!-- note -->\n", "only bullets"),
        (f"{ENTRY}\n\n- A.\n\n  ## 0.0.9 (2026-01-01)\n", "no headings or comments"),
        (f"{ENTRY}\n\n- A. <!-- hidden\n- B.\n", "no headings or comments"),
        (f"{ENTRY}\n\n- A.\n- **Action needed:** x.\n", "should come first"),
        (f"{ENTRY}\n\n- A.\n- **Action needed**: x.\n", "should come first"),
        (f"{ENTRY}\n\n- **Action needed**: x.\n", "exactly"),
    ],
)
def test_a_wrong_entry_fails(text, expected):
    problems = _notes(text)[1]
    assert any(expected in problem for problem in problems), problems


def test_the_notes_are_the_lines_below_the_heading():
    text = f"# Changelog\n\n{ENTRY}\n\n- A.\n  More.\n\n- B.\n\n## 0.0.9\n\n- Old.\n"
    assert _notes(text)[0] == "- A.\n  More.\n\n- B.\n"


def test_a_subsection_that_cuts_the_notes_short_warns(project):
    file = project / "CHANGELOG.md"
    file.write_text(f"{ENTRY}\n\n- A.\n\n## 🐛 Fixes:\n\n- B.\n", encoding="utf-8")
    report = check_standard.run(project)
    assert report.errors == []
    assert any("the release's notes stop at" in w for w in report.warnings), report.warnings
    file.write_text(f"{ENTRY}\n\n- A.\n\n## 0.0.9: fixes\n\n- B.\n", encoding="utf-8")
    assert not any("notes stop" in w for w in check_standard.run(project).warnings)


@pytest.mark.parametrize(
    ("before", "warns"),
    [
        ("<!--\n", True),
        ("```\n", True),
        ("<!-- note -->\n", False),
        ("Use `<!--` for notes.\n", False),
        ("~~~markdown\n```\n~~~\n", True),  # it only asks, so a rare miss does no harm
    ],
)
def test_an_entry_that_may_be_hidden_only_warns(project, before, warns):
    text = f"# Changelog\n\n{before}\n{ENTRY}\n\n- A.\n"
    (project / "CHANGELOG.md").write_text(text, encoding="utf-8")
    report = check_standard.run(project)
    assert report.errors == []
    assert any("in a comment or code" in w for w in report.warnings) is warns


def test_the_maintainer_approves_by_account_or_name(tmp_path):
    project = _make(tmp_path, {**VENDOR, "author": "Acme Fans", "maintainer": "alex"})
    _bundle(project)
    for approved in ("alex", "@Alex", "Acme Fans"):
        _exceptions(project, f"| 6.4 | Temporary | Waiting. | 2099-01-01 | {approved} |")
        assert _errors(project) == [], approved


def test_no_exception_covers_the_entry_being_released(project):
    _exceptions(project, "| 4.2 | Temporary | Later. | 2099-01-01 | Alex Example |")
    assert any("4.2 can't be excepted" in e for e in _errors(project))


def test_the_release_check_writes_the_notes(project, tmp_path):
    _no_todo(project)
    (project / "docs/audits/0.1.0b1.md").write_text(_audit_report())
    notes = tmp_path / "notes.md"
    command = [sys.executable, str(ROOT / "check/check_standard.py"), "--release"]
    command += ["--notes", str(notes), str(project)]
    result = subprocess.run(command, check=False, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout
    changelog = (project / "CHANGELOG.md").read_text(encoding="utf-8")
    assert notes.read_text(encoding="utf-8") == _notes(changelog)[0]
    assert notes.read_text(encoding="utf-8").startswith("- **First test release**")


def test_the_release_publishes_the_notes_the_check_wrote():
    """The two workflows agree on where the notes are, and nothing else makes them."""
    check = (ROOT / ".github/workflows/check.yml").read_text(encoding="utf-8")
    release = (ROOT / "template/.github/workflows/release.yml.jinja").read_text(encoding="utf-8")
    assert '--notes "$RUNNER_TEMP/notes.md"' in check
    assert "path: ${{ runner.temp }}/notes.md" in check
    assert "name: release-notes\n" in check and "name: release-notes\n" in release
    assert "--notes-file release-notes/notes.md" in release
    assert "CHANGELOG" not in release


@pytest.mark.parametrize(
    ("url", "other"),
    [
        ("https://img.shields.io/x.svg", True),
        ("https://github.com/acme-fan/x/actions/workflows/tests.yml/badge.svg", True),
        ("https://my.home-assistant.io/badges/x.svg", False),
        ("https://my.home-assistant.io.evil.example/badges/x.svg", True),
        ("https://evil.example/api.scorecard.dev/badge", True),
        ("https://api.scorecard.dev/projects/github.com/acme-fan/x/badge", False),
        ("docs/badge.png", False),
        ("https://www.acme.example/photo.png", False),
        ("https://[bad/badge", False),
    ],
)
def test_other_badges_are_judged_by_host(url, other):
    assert check_standard._is_other_badge(url) is other


def test_strings_json_fails(project):
    (project / "custom_components/acme_heater/strings.json").write_text("{}")
    assert any("strings.json" in e for e in _errors(project))


def test_bundled_library_fails(project):
    library = project / "custom_components/acme_heater/pyacme"
    library.mkdir()
    (library / "__init__.py").write_text('__version__ = "0.1.0"\n')
    assert any("bundled client library" in e for e in _errors(project))


def test_a_polling_option_warns(project):
    flow = project / "custom_components/acme_heater/config_flow.py"
    flow.write_text(flow.read_text() + '\nCONF_SCAN_INTERVAL = "scan_interval"\n')
    report = check_standard.run(project)
    assert report.errors == []  # an old option being dropped mentions it too
    assert any("appropriate-polling" in w for w in report.warnings)


def test_a_project_without_tests_fails(project):
    shutil.rmtree(project / "tests")
    assert any("no tests" in e for e in _errors(project))


def test_a_security_policy_needs_private_reporting(project):
    (project / "SECURITY.md").write_text("Email hello@fans.dev.\n")
    assert any("private reporting" in e for e in _errors(project))


def test_a_deprecation_check_kept_elsewhere_only_warns(project):
    (project / "tests/conftest.py").write_text("")
    report = check_standard.run(project)
    assert report.errors == []
    assert any("deprecated use" in w for w in report.warnings)


@pytest.mark.parametrize(
    ("name", "old", "new"),
    [
        ("requirements_ci.txt", "pytest-cov==7.1.0", "pytest-cov==7.1.0 --hash=sha256:abc"),
        ("requirements_ci.txt", "pytest-cov==7.1.0", "pytest-cov==7.1.0 \\\n    --hash=sha256:abc"),
        ("requirements_ci.txt", "pytest-cov==7.1.0", "pytest-cov == 7.1.0"),
        (".gitignore", ".env\n", ".env*\n"),
        (".gitignore", "*.log\n", "**/*.log\n"),
        ("README.md", "a heater with Wi-Fi.", "a heater with Wi-Fi (user@mail.example.com)."),
        ("requirements_ci.txt", "pytest-cov==7.1.0", 'pytest-cov==7.1.0; python_version > "3"'),
        (
            ".github/workflows/release.yml",
            "environment: release",
            "environment:\n      name: release",
        ),
        (
            ".github/workflows/codeql.yml",
            "permissions:\n  contents: read",
            "permissions: {contents: read}",
        ),
        (
            ".github/workflows/codeql.yml",
            "permissions:\n  contents: read",
            'permissions: "read-all"',
        ),
        (QUALITY, "  config-flow: done", '  config-flow: "done"'),
        (
            QUALITY,
            "  config-flow: done",
            "  config-flow:\n    comment: Not needed.\n    status: exempt",
        ),
    ],
)
def test_other_correct_forms_pass(project, name, old, new):
    before = check_standard.run(project).warnings
    _edit(project, name, old, new)
    report = check_standard.run(project)
    assert report.errors == []
    assert report.warnings == before


@pytest.mark.parametrize(
    "grant", ["{contents: write}", "write-all", '{contents: "write"}', "write"]
)
def test_inline_permissions_must_be_read_only(project, grant):
    _edit(
        project,
        ".github/workflows/codeql.yml",
        "permissions:\n  contents: read",
        f"permissions: {grant}",
    )
    assert any("must be read-only" in e for e in _errors(project))


def test_a_status_named_in_a_comment_isnt_the_rules_status():
    rule = "    comment: |\n      status: done\n      later\n    status: todo\n"
    text = f"rules:\n  config-flow:\n{rule}"
    assert check_standard.quality_scale(text) == {"config-flow": ("todo", "status: done later")}


def test_permissions_are_read_past_a_blank_line(project):
    _edit(
        project,
        ".github/workflows/codeql.yml",
        "permissions:\n  contents: read\n",
        "permissions:\n  contents: read\n\n# More.\n  issues: write\n",
    )
    assert any("must be read-only" in e for e in _errors(project))


@pytest.mark.parametrize(
    "step",
    [
        "uses: docker://hacs/action:latest",
        "- {uses: hacs/action@main}",
        "- {name: x, uses: hacs/action@main}",
    ],
)
@pytest.mark.parametrize("name", ["workflows/extra.yml", "actions/extra/action.yml"])
def test_every_way_of_using_an_action_must_be_pinned(project, name, step):
    path = project / ".github" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"permissions: {{}}\nsteps:\n  {step}\n", encoding="utf-8")
    assert any("not pinned to a full commit SHA" in e for e in _errors(project))


@pytest.mark.parametrize(
    "step",
    [
        f"uses: docker://hacs/action@sha256:{'0' * 64}",
        "uses: $/.github/workflows/tests.yml",
        f'{{name: "Tool uses: defaults", uses: hacs/action@{"0" * 40}}}',
    ],
)
def test_other_pinned_steps_pass(project, step):
    path = project / ".github/workflows/extra.yml"
    path.write_text(f"permissions: {{}}\nsteps:\n  - {step}\n", encoding="utf-8")
    assert _errors(project) == []


def test_words_in_a_comment_arent_a_release_workflow(project):
    path = project / ".github/workflows/release.yml"
    text = "".join(f"# {line}\n" for line in path.read_text(encoding="utf-8").splitlines())
    path.write_text(f"permissions: {{}}\njobs: {{}}\n{text}", encoding="utf-8")
    errors = _errors(project)
    for missing in ("release check", "full tests", "no release environment"):
        assert any(missing in e for e in errors), missing


def test_a_quality_scale_may_be_indented_by_four(project):
    path = project / QUALITY
    text = path.read_text(encoding="utf-8")
    path.write_text(re.sub(r"(?m)^( +)", r"\1\1", text), encoding="utf-8")
    assert _errors(project) == []


def test_a_file_that_isnt_text_is_no_crash(project):
    (project / ".github/workflows/odd.yml").write_bytes(b"permissions: {}\n# \xff\n")
    assert _errors(project) == []


def test_a_missing_icon_fails(project):
    (project / "custom_components/acme_heater/brand/icon.png").unlink()
    assert any("icon.png: missing" in e for e in _errors(project))


def _merge_on_github(project, message):
    """A commit as GitHub's merge button makes it: the maintainer's, committed by GitHub."""
    committer = {"GIT_COMMITTER_NAME": "GitHub", "GIT_COMMITTER_EMAIL": "noreply@github.com"}
    subprocess.run(
        ["git", "-C", str(project), "commit", "-q", "--allow-empty", "-m", message],
        env={**os.environ, **committer, "GIT_AUTHOR_NAME": AUTHOR, "GIT_AUTHOR_EMAIL": NOREPLY},
        check=True,
    )


def test_co_authors_github_adds_when_merging_only_warn(project):
    """They appear after the pull request's checks, in a commit that can't be changed."""
    credit = "Co-authored-by: A Person <person@mailhost.dev>"
    _merge_on_github(project, f"Add x (#4)\n\n{credit}")
    report = check_standard.run(project)
    assert report.errors == []
    assert any("co-author or session lines" in w for w in report.warnings)


@pytest.mark.parametrize(
    "line",
    ["Claude-Session: x", f"Co-authored-by: {AUTHOR} <alex@mailhost.dev>", "From a@mailhost.dev"],
)
def test_other_lines_in_a_merge_still_fail(project, line):
    _merge_on_github(project, f"Add x (#4)\n\n{line}")
    assert _errors(project) != []


def test_a_quoted_action_is_still_read(project):
    path = project / ".github/workflows/tests.yml"
    text = path.read_text(encoding="utf-8")
    path.write_text(re.sub(r"uses: (actions/checkout@\w+)", r'uses: "\1"', text), encoding="utf-8")
    assert _errors(project) == []
    path.write_text(re.sub(r"uses: actions/checkout@\w+", 'uses: "a/b@v1"', text), encoding="utf-8")
    assert any("not pinned to a full commit SHA: a/b@v1" in e for e in _errors(project))


def test_an_images_name_in_a_commit_message_isnt_an_address(project):
    _commit(project, AUTHOR, NOREPLY, "Add icon@2x.png")
    assert _errors(project) == []


def test_commit_trailers_fail(project):
    (project / "x.txt").write_text("x")
    _git(project, "add", "x.txt")
    _git(
        project,
        "commit",
        "-q",
        "-m",
        "Change\n\nCo-Authored-By: Someone <a@mailhost.dev>",
    )
    errors = _errors(project)
    assert any("trailer" in e for e in errors), errors
    assert any("email address" in e for e in errors), errors


def test_maintainer_commits_use_noreply(project):
    (project / "x.txt").write_text("x")
    subprocess.run(
        ["git", "-c", "user.name=Alex Example", "-c", "user.email=alex@mailhost.dev",
         "-C", str(project), "commit", "-q", "-am", "x", "--allow-empty"],
        check=True,
    )  # fmt: skip
    assert any("noreply address" in e for e in _errors(project))


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("Date: 2026-11-26", "Date: TODO", "'Date:' isn't filled in"),
        ("Standard: 0.2.0", "Standard: 0.1.0", "isn't an audit against"),
    ],
)
def test_an_audit_report_must_be_filled_in(project, old, new, expected):
    _no_todo(project)
    (project / "docs/audits/0.1.0b1.md").write_text(_audit_report().replace(old, new))
    errors = check_standard.run(project, release=True).errors
    assert any(expected in e for e in errors), errors


def test_requirements_that_dont_log_only_warn(project):
    _edit(project, MANIFEST, '"requirements": []', '"requirements": ["astral==3.2"]')
    report = check_standard.run(project)
    assert report.errors == []
    assert any("do the requirements log?" in w for w in report.warnings)


@pytest.mark.parametrize(("stated", "passes"), [("2026.11.1", True), ("2026.11", False)])
def test_the_readme_gives_the_exact_minimum(project, stated, passes):
    """The README also names 2026.11 where it describes the Marketplace."""
    _edit(project, "hacs.json", "2026.3.1", "2026.11.1")
    _edit(project, "README.md", "Home Assistant 2026.3.1", f"Home Assistant {stated}")
    assert any("should give the minimum" in e for e in _errors(project)) is not passes


def _audit_report(version: str = "0.1.0b1") -> str:
    return (
        f"# Audit of {version}\n\nVersion: {version}\nStandard: 0.2.0\nDate: 2026-11-26\n"
        "Reviewer: an AI agent without the author's context\n"
        "Live test: not needed; nothing that runs has changed.\n\nNothing found.\n"
    )


def _no_todo(project: Path) -> None:
    readme = project / "README.md"
    readme.write_text(readme.read_text().replace("TODO", "Filled in"))
    changelog = project / "CHANGELOG.md"
    changelog.write_text(changelog.read_text().replace("TODO", "Filled in"))


def test_release_needs_the_audit_report(project):
    _no_todo(project)
    errors = check_standard.run(project, release=True).errors
    assert any("audit report" in e for e in errors), errors
    (project / "docs/audits/0.1.0b1.md").write_text(_audit_report())
    assert check_standard.run(project, release=True).errors == []


def test_audit_report_needs_its_header(project):
    _no_todo(project)
    report = project / "docs/audits/0.1.0b1.md"
    for label in check_standard.AUDIT_HEADER:
        report.write_text(_audit_report().replace(label, "Other:"))
        errors = check_standard.run(project, release=True).errors
        assert any(f"'{label}'" in e for e in errors), errors
    bullets = re.sub(
        r"(?m)^(Version|Standard|Date|Reviewer|Live test):", r"- **\1**:", _audit_report()
    )
    report.write_text(bullets)
    assert check_standard.run(project, release=True).errors == []
    report.write_text(_audit_report(version="0.1.0b0"))
    errors = check_standard.run(project, release=True).errors
    assert any("doesn't say it audits 0.1.0b1" in e for e in errors), errors


def test_release_has_no_todo(project):
    (project / "docs/audits/0.1.0b1.md").write_text(_audit_report())
    errors = check_standard.run(project, release=True).errors
    assert any(e.startswith("README.md:") and "TODO" in e for e in errors), errors
    assert any(e.startswith("CHANGELOG.md:") and "TODO" in e for e in errors), errors


def test_bot_and_contributor_commits_keep_their_lines(project):
    """Dependabot signs off; contributors may add co-authors (section 3)."""
    for name, email, message in (
        (
            "dependabot[bot]",
            "49699333+dependabot[bot]@users.noreply.github.com",
            "Bump x\n\nSigned-off-by: dependabot[bot] <support@github.com>",
        ),
        (
            "A Contributor",
            "contributor@mailhost.dev",
            "Fix y\n\nCo-authored-by: Friend <friend@mailhost.dev>",
        ),
    ):
        subprocess.run(
            ["git", "-c", f"user.name={name}", "-c", f"user.email={email}",
             "-C", str(project), "commit", "-q", "--allow-empty", "-m", message],
            check=True,
        )  # fmt: skip
    assert _errors(project) == []


def test_other_branches_arent_checked(project):
    _git(project, "checkout", "-q", "-b", "elsewhere")
    _git(project, "commit", "-q", "--allow-empty", "-m", "x\n\nClaude-Session: abc")
    _git(project, "checkout", "-q", "-")
    assert _errors(project) == []


def test_empty_readme_is_an_error_not_a_crash(project):
    (project / "README.md").write_text("")
    assert any("README.md: empty" in e for e in _errors(project))


def test_missing_workflow_fails(project):
    (project / ".github/workflows/codeql.yml").unlink()
    assert any("codeql.yml: missing" in e for e in _errors(project))


def test_notice_may_credit_an_address(project):
    _edit(
        project,
        "NOTICE",
        "Alex Example and contributors",
        "Alex Example and contributors\n\nAdapts code by A Person <person@mailhost.dev>",
    )
    report = check_standard.run(project)
    assert report.errors == []
    assert any("only a credit for adapted code" in w for w in report.warnings)


def test_local_device_of_another_company(tmp_path):
    """5.2: no connection sentence and no load section for a local device."""
    project = _make(tmp_path, {**VENDOR, "iot_class": "local_polling"})
    assert _errors(project) == []
    readme = (project / "README.md").read_text(encoding="utf-8")
    assert "**Unofficial.**" in readme
    assert "## Load on" not in readme
    assert "terms of service" not in readme.split("## Use cases")[0]


def test_public_interface(tmp_path):
    project = _make(tmp_path, {**VENDOR, "service_interface": "public"})
    assert _errors(project) == []
    readme = (project / "README.md").read_text(encoding="utf-8")
    assert "public interface, so it can stop working" in readme
    assert "the way Acme's app does" not in readme


def test_action_needed_first_passes(project):
    _edit(
        project,
        "CHANGELOG.md",
        "- **First test release**",
        "- **Action needed:** reinstall.\n- **First test release**",
    )
    assert not [e for e in _errors(project) if "Action needed" in e]


def test_versions_must_match(project):
    _edit(project, "custom_components/acme_heater/manifest.json", "0.1.0b1", "0.1.0b2")
    assert any("the first entry should be '## 0.1.0b2" in e for e in _errors(project))


def test_release_needs_gold(project):
    _edit(project, "custom_components/acme_heater/manifest.json", "0.1.0b1", "0.1.0")
    _edit(
        project,
        "CHANGELOG.md",
        "## 0.1.0b1 (2026-11-19, beta)",
        "## 0.1.0 (2026-11-19)",
    )
    assert any("a release needs Gold" in e for e in _errors(project))


@pytest.mark.parametrize(("rule", "blocks"), [("repair-issues", True), ("strict-typing", False)])
def test_a_stable_release_needs_all_of_gold_but_not_platinum(project, rule, blocks):
    path = project / QUALITY
    text = re.sub(r"status: todo", "status: exempt", path.read_text(encoding="utf-8"))
    text = re.sub(rf"(?m)^  {rule}:.*\n(    .*\n)*", "", text)
    path.write_text(f"{text.rstrip()}\n  {rule}:\n    status: todo\n    comment: Later.\n")
    _edit(project, MANIFEST, "0.1.0b1", "0.1.0")
    _edit(project, "CHANGELOG.md", "## 0.1.0b1 (2026-11-19, beta)", "## 0.1.0 (2026-11-19)")
    assert any(f"{rule} is todo; a release needs Gold" in e for e in _errors(project)) is blocks


def test_secrets_files_fail(project):
    (project / "capture.har").write_text("{}")
    subprocess.run(["git", "-C", str(project), "add", "-f", "capture.har"], check=True)
    assert any("capture.har" in e for e in _errors(project))


def test_brand_image_size(project):
    icon = project / "custom_components/acme_heater/brand/icon.png"
    icon.write_bytes(_png(300, 300))
    assert any("256×256" in e for e in _errors(project))


def test_command_line(vendor):
    result = subprocess.run(
        [sys.executable, str(ROOT / "check" / "check_standard.py"), str(vendor)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout
    assert "0 error(s)" in result.stdout


@pytest.mark.parametrize("release", [False, True])
def test_the_command_fails_on_an_error_and_writes_no_notes(project, tmp_path, release):
    """Everything depends on this: CI sees only the exit code."""
    (project / "NOTICE").unlink()
    notes = tmp_path / "notes.md"
    command = [sys.executable, str(ROOT / "check" / "check_standard.py"), str(project)]
    if release:
        _no_todo(project)
        (project / "docs/audits/0.1.0b1.md").write_text(_audit_report())
        command += ["--release", "--notes", str(notes)]
    result = subprocess.run(command, check=False, capture_output=True, text=True)
    assert result.returncode == 1, result.stdout
    assert "1 error(s)" in result.stdout
    assert not notes.exists()


@pytest.mark.parametrize(
    ("iot_class", "interface"),
    [("local_push", "app"), ("cloud_polling", "app"), ("cloud_polling", "public")],
)
def test_one_word_trademark(tmp_path, iot_class, interface):
    """5.2: "BulbCo is a trademark", with or without a connection sentence."""
    answers = {
        **VENDOR,
        "company": "BulbCo",
        "trademarks": "BulbCo",
        "iot_class": iot_class,
        "service_interface": interface,
    }
    project = _make(tmp_path, answers)
    assert _errors(project) == []
    for name in ("README.md", "NOTICE"):
        assert "BulbCo is a trademark of" in (project / name).read_text().replace("\n", " "), name


def test_workflow_permissions_must_be_read_only(project):
    _edit(
        project,
        ".github/workflows/codeql.yml",
        "permissions:\n  contents: read",
        "permissions: write-all",
    )
    assert any("must be read-only" in e for e in _errors(project))


def test_both_workflows_pin_the_same_standard(project):
    text = (project / ".github/workflows/release.yml").read_text()
    sha = re.search(r"check\.yml@([0-9a-f]{40})", text)[1]
    _edit(project, ".github/workflows/release.yml", sha, "0" * 40)
    assert any("pin different commits" in e for e in _errors(project))


def test_minimum_age():
    from datetime import date

    age = check_standard.ha_age_months
    assert age("2026.3.1", date(2026, 12, 5)) == 9
    assert age("2025.11.0", date(2026, 12, 5)) == 13


def test_old_minimum_warns(project):
    _edit(project, "hacs.json", '"2026.3.1"', '"2026.4.0"')
    _edit(
        project, "README.md", "Home Assistant 2026.3.1 or later", "Home Assistant 2026.4 or later"
    )
    tests = project / ".github/workflows/tests.yml"
    tests.write_text(tests.read_text(encoding="utf-8").replace("==2026.3.1", "==2026.4.0"))
    check_standard.date = _FixedDate
    try:
        report = check_standard.run(project)
    finally:
        import datetime

        check_standard.date = datetime.date
    assert report.errors == []
    assert any("more than 12 months old" in w for w in report.warnings), report.warnings


class _FixedDate:
    @staticmethod
    def today():
        import datetime

        return datetime.date(2027, 6, 1)

    fromisoformat = __import__("datetime").date.fromisoformat


def test_skill_and_changelog_match_the_standards_version():
    """The skill summarises one version of the standard and changes with it (8.3)."""
    version = re.search(r"\*\*Version (\d+\.\d+\.\d+)\*\*", (ROOT / "STANDARD.md").read_text())
    assert version
    skill = (ROOT / "skills/ha-integration-standards/SKILL.md").read_text()
    assert f"version **{version[1]}**" in skill
    changelog = (ROOT / "CHANGELOG.md").read_text()
    assert changelog.split("\n## ", 1)[1].startswith(version[1])


# ------------------------------------------------------------------ exceptions (8.4)

EXCEPTIONS_HEADER = (
    "| Rule | Kind | Why it isn't met | Expected by | Approved |\n|---|---|---|---|---|\n"
)


def _bundle(project: Path) -> None:
    """Break 6.4, a must rule the check tests and an exception can cover."""
    library = project / "custom_components/acme_heater/pyacme"
    library.mkdir()
    (library / "__init__.py").write_text('__version__ = "0.1.0"\n')


def _exceptions(project: Path, *rows: str) -> None:
    (project / "docs/exceptions.md").write_text(
        "# Exceptions\n\n" + EXCEPTIONS_HEADER + "".join(r + "\n" for r in rows)
    )


def test_an_exception_turns_an_error_into_a_notice(project):
    _bundle(project)
    assert any("a bundled client library" in e for e in _errors(project))
    _exceptions(project, "| 6.4 | Temporary | Not written yet. | 2099-01-01 | Alex Example |")
    report = check_standard.run(project)
    assert report.errors == []
    assert any("bundled" in n and "Temporary" in n for n in report.notices)


def test_an_exceptions_reason_may_have_an_escaped_bar(project):
    _bundle(project)
    _exceptions(project, r"| 6.4 | Temporary | It's a \| b here. | 2099-01-01 | Alex Example |")
    assert _errors(project) == []


def test_an_exception_past_its_date_fails(project):
    _bundle(project)
    _exceptions(project, "| 6.4 | Temporary | Not written yet. | 2020-01-01 | Alex Example |")
    errors = _errors(project)
    assert any("expected by 2020-01-01" in e for e in errors), errors
    assert any("a bundled client library" in e for e in errors), errors


def test_some_rules_cant_be_excepted(project):
    _exceptions(
        project,
        "| 6.1.4 | Permanent | Would rather not. | Permanent | Alex Example |",
        "| 2.1 | Permanent | Can't be discovered. | Permanent | Alex Example |",
        "| 4.3.3 | Temporary | Later. | 2099-01-01 | Alex Example |",
    )
    errors = _errors(project)
    for rule in ("6.1.4", "2.1", "4.3.3"):
        assert any(f": {rule} can't be excepted" in e for e in errors), (rule, errors)


def test_an_exception_names_one_rule_in_the_standard(project):
    _exceptions(
        project,
        "| 5 | Temporary | All of section 5. | 2099-01-01 | Alex Example |",
        "| 6.6.99 | Temporary | No such rule. | 2099-01-01 | Alex Example |",
        "| 2.1 discovery | Permanent | A quality-scale rule. | Permanent | Alex Example |",
    )
    errors = _errors(project)
    assert any("'5' isn't a rule in the standard" in e for e in errors), errors
    assert any("'6.6.99' isn't a rule in the standard" in e for e in errors), errors
    assert any("quality_scale.yaml, never here" in e for e in errors), errors


def test_rules_include_subsections_and_numbered_rules():
    rules = check_standard.standard_rules()
    assert {"6.6", "6.6.5", "6.8.5", "7.3.1", "8.4", "4.3.3"} <= rules
    assert "6" not in rules and "8" not in rules


def test_the_never_excepted_list_matches_the_standard():
    text = (ROOT / "STANDARD.md").read_text(encoding="utf-8")
    line = text[text.index("**Never excepted:**") :]
    line = " ".join(line[: line.index("\n   - The README's")].split())
    listed = set(re.findall(r"\((\d+(?:\.\d+)*)\)|(\d+\.\d+(?:\.\d+)?)", line))
    numbers = {a or b for a, b in listed}
    numbers |= {f"6.2.{n}" for n in range(1, 5)}  # "6.2.1 to 6.2.4"
    numbers |= {"2"}  # "section 2"
    # The only files of 7.1 no exception covers.
    assert "`LICENSE` and `NOTICE` (7.1); `.standard-version` (7.1)" in line
    assert "`.github/CODEOWNERS` (7.1)" in line
    numbers.discard("7.1")
    assert set(check_standard.NEVER_EXCEPTED_FILES) == {
        "LICENSE",
        "NOTICE",
        ".standard-version",
        ".github/CODEOWNERS",
    }
    assert numbers == set(check_standard.NEVER_EXCEPTED)


@pytest.mark.parametrize(
    "content",
    [
        None,
        "",
        "# * @acme-fan\n",
        "* @someone\n",
        "* @acme-fan @someone\n",
        "* @acme-fan\n/docs/exceptions.md @someone\n",
        "* @acme-fan\n/docs/exceptions.md\n",
        "/docs/ @acme-fan\n",
        "* @acme-fan\n" + "# Padding.\n" * 300_000,
        # Over the limit only as stored, with its Windows line endings.
        "* @acme-fan\r\n" + "# Padding.\r\n" * 270_000,
    ],
    ids=lambda content: str(content)[:40],
)
def test_the_maintainer_owns_every_file(project, content):
    _exceptions(project, "| 7.1 | Temporary | Waiting. | 2099-01-01 | Alex Example |")
    file = project / ".github/CODEOWNERS"
    file.unlink() if content is None else file.write_bytes(content.encode())
    errors = _errors(project)
    assert any(e.startswith(".github/CODEOWNERS:") for e in errors), errors


def test_this_repository_has_the_templates_owners():
    ours = (ROOT / ".github/CODEOWNERS").read_text(encoding="utf-8")
    template = (ROOT / "template/.github/CODEOWNERS.jinja").read_text(encoding="utf-8")
    assert ours == template.replace("{{ maintainer }}", "jasonaward")


@pytest.mark.parametrize("rule", ["7.1", "8.3"])
@pytest.mark.parametrize("content", [None, "nonsense\n", "0.0.1\n"])
def test_no_exception_hides_the_adoption_file(project, rule, content):
    _exceptions(project, f"| {rule} | Temporary | Waiting. | 2099-01-01 | Alex Example |")
    file = project / ".standard-version"
    file.unlink() if content is None else file.write_text(content)
    errors = _errors(project)
    assert any(e.startswith(".standard-version:") for e in errors), errors


def test_malformed_exceptions_fail(project):
    _exceptions(
        project,
        "| 6.4 | Someday | Not written yet. | 2099-01-01 | Alex Example |",
        "| 6.6.1 | Permanent | Not needed. | 2099-01-01 | Alex Example |",
        "| 5.4 | Temporary | Waiting. | next year | Alex Example |",
        "| 6.5 | Temporary | Waiting. | 2099-01-01 |",
        "| README | Temporary | Waiting. | 2099-01-01 | Alex Example |",
    )
    errors = _errors(project)
    for fragment in ("kind 'Someday'", "is 'Permanent'", "'next year'", "5 columns", "'README'"):
        assert any(fragment in e for e in errors), (fragment, errors)


def test_an_exception_for_a_met_rule_warns(project):
    _exceptions(project, "| 6.4 | Temporary | Waiting. | 2099-01-01 | Alex Example |")
    report = check_standard.run(project)
    assert report.errors == []
    assert any("6.4 fails now" in w for w in report.warnings), report.warnings


def test_not_done_yet_isnt_an_exception(project):
    """A project has adopted the standard once it meets it (8.5)."""
    _bundle(project)
    _exceptions(project, "| 6.4 | Adopting | Not moved yet. | 2099-01-01 | Alex Example |")
    errors = _errors(project)
    assert any("a bundled client library" in e for e in errors), errors
    assert any("(8.4)" in e for e in errors), errors


# --- What the integration can change, and untested variants (6.6, 6.8) ----------------

CALCULATOR = {
    **PEOPLE,
    "domain": "acme_estimate",
    "product": "Acme Estimate",
    "device": "estimate",
    "description": "Acme Estimate works out costs from readings already in Home Assistant.",
    "website": "https://estimate.example",
    "iot_class": "calculated",
    "changes": "read",
    "first_date": "2026-11-19",
}
MESSENGER = {
    **VENDOR,
    "domain": "acme_messages",
    "product": "Acme Messages",
    "device": "account",
    "description": "Acme Messages is a messaging service.",
    "changes": "irreversible",
}


def _plan(project: Path) -> str:
    return (project / "docs/testing.md").read_text(encoding="utf-8")


def test_device_that_changes_things_gets_every_section(vendor):
    plan = _plan(vendor)
    for heading in ("## System health", "## Canary", "## Write test", "## Untested variants"):
        assert heading in plan
    assert "Changes that can't be undone" not in plan
    assert (vendor / ".github/ISSUE_TEMPLATE/variant_report.yml").exists()
    review = (vendor / "REVIEW.md").read_text(encoding="utf-8")
    assert "## Changes (6.6)" in review and "## Untested variants (6.8)" in review
    contributing = (vendor / "CONTRIBUTING.md").read_text(encoding="utf-8")
    assert "### An untested model, firmware, version or plan" in contributing


def test_calculation_only_integration_has_no_live_changes(tmp_path):
    project = _make(tmp_path, CALCULATOR)
    assert _errors(project) == []
    plan = _plan(project)
    for heading in ("## System health", "## Write test", "## Untested variants"):
        assert heading not in plan
    assert not (project / ".github/ISSUE_TEMPLATE/variant_report.yml").exists()
    review = (project / "REVIEW.md").read_text(encoding="utf-8")
    assert "## Changes (6.6)" not in review and "## Untested variants" not in review
    assert "untested model" not in (project / "CONTRIBUTING.md").read_text(encoding="utf-8")


def test_service_with_changes_it_cant_undo(tmp_path):
    project = _make(tmp_path, MESSENGER)
    assert _errors(project) == []
    plan = _plan(project)
    assert "**Changes that can't be undone**" in plan
    assert "It never makes a change that can't be undone." in plan
    review = (project / "REVIEW.md").read_text(encoding="utf-8")
    assert "never made by the write test" in review
    form = (project / ".github/ISSUE_TEMPLATE/variant_report.yml").read_text(encoding="utf-8")
    assert "Changes you tried" in form


@pytest.mark.parametrize("answers", [VENDOR, CALCULATOR, MESSENGER], ids=["device", "calc", "msg"])
def test_rendered_files_are_clean(tmp_path, answers):
    project = _make(tmp_path, answers)
    for path in project.rglob("*"):
        if path.is_file() and path.suffix in {".md", ".yml", ".yaml", ".json", ".py"}:
            text = path.read_text(encoding="utf-8")
            if ".github/workflows" not in str(path):  # GitHub's own ${{ }} belongs there
                assert "{{" not in text and "{%" not in text, path
            if path.suffix != ".py":
                assert "\n\n\n" not in text, path


def test_a_missing_variant_form_warns_when_there_are_variants(project):
    (project / ".github/ISSUE_TEMPLATE/variant_report.yml").unlink()
    report = check_standard.run(project)
    assert report.errors == []
    assert any("Variant report" in w for w in report.warnings), report.warnings


def test_never_excepted_covers_parents_and_children_not_siblings(project):
    _exceptions(
        project,
        "| 6.2 | Temporary | A parent of never-excepted rules. | 2099-01-01 | Alex Example |",
        "| 6.1.4 | Temporary | A child of 6.1. | 2099-01-01 | Alex Example |",
        "| 6.2.5 | Temporary | A sibling of 6.2.4. | 2099-01-01 | Alex Example |",
    )
    errors = _errors(project)
    assert any(": 6.2 can't be excepted" in e for e in errors), errors
    assert any(": 6.1.4 can't be excepted" in e for e in errors), errors
    assert not any("6.2.5" in e and "can't be excepted" in e for e in errors), errors


def test_an_exception_covers_its_rule_and_below_never_above_or_beside(project):
    _bundle(project)  # fails 6.4
    for rule, covered in (("6.4", True), ("6.4.2", False), ("6.5", False)):
        _exceptions(project, f"| {rule} | Temporary | Waiting. | 2099-01-01 | Alex Example |")
        errors = _errors(project)
        assert (not any("a bundled client library" in e for e in errors)) == covered, (rule, errors)


def test_license_and_notice_are_never_excepted_but_other_files_can_be(project):
    (project / "LICENSE").unlink()
    (project / "custom_components/acme_heater/translations/en.json").unlink()
    _exceptions(project, "| 7.1 | Temporary | Later. | 2099-01-01 | Alex Example |")
    errors = _errors(project)
    assert any(e.startswith("LICENSE:") for e in errors), errors
    assert not any("en.json" in e for e in errors), errors


def test_a_7_1_exception_doesnt_cover_files_other_rules_need(project):
    needed = ["SECURITY.md", ".gitignore", ".github/dependabot.yml"]
    needed += [f".github/workflows/{name}" for name in ("codeql.yml", "release.yml")]
    for name in needed:
        (project / name).unlink()
    _exceptions(project, "| 7.1 | Temporary | Later. | 2099-01-01 | Alex Example |")
    errors = _errors(project)
    for name in needed:
        assert any(e.startswith(f"{name}: missing") for e in errors), (name, errors)


def test_exception_rows_are_checked(project):
    _exceptions(
        project,
        "| 6.3.2 | Temporary | A should rule. | 2099-01-01 | Alex Example |",
        "| 6.4 | Temporary | No such day. | 2027-02-30 | Alex Example |",
        "| 6.5 | Temporary | Not the maintainer. | 2099-01-01 | An AI assistant |",
    )
    errors = _errors(project)
    for fragment in ("should rule needs no exception", "isn't a real date", "only the maintainer"):
        assert any(fragment in e for e in errors), (fragment, errors)


def test_the_minimum_version_must_be_the_one_tested(project):
    tests = project / ".github/workflows/tests.yml"
    text = tests.read_text(encoding="utf-8")
    tests.write_text(text.replace("homeassistant==2026.3.1", "homeassistant==2026.9.0"))
    report = check_standard.run(project)
    assert report.errors == []
    assert any("no job for the minimum version" in w for w in report.warnings)


def test_only_the_tests_workflow_schedule_counts(project):
    tests = project / ".github/workflows/tests.yml"
    tests.write_text(tests.read_text(encoding="utf-8").replace("schedule:", "nothing:"))
    report = check_standard.run(project)
    assert any("no scheduled run" in w for w in report.warnings), report.warnings


def test_a_7_1_exception_never_hides_the_quality_scale_or_the_rest(project):
    _exceptions(project, "| 7.1 | Permanent | Later. | Permanent | Alex Example |")
    scale = next(project.glob("custom_components/*/quality_scale.yaml"))
    text = scale.read_text(encoding="utf-8")
    scale.unlink()
    assert any("quality_scale.yaml: missing" in e for e in _errors(project))
    scale.write_text(text)
    (project / "custom_components/another").mkdir()
    assert any("exactly one integration" in e for e in _errors(project))


def test_no_finding_a_never_excepted_rule_needs_is_under_another():
    """Every file the check requires, where 8.4 allows no exception, is under that rule."""
    files = {
        **check_standard.REQUIRED_FILES,
        **check_standard.REQUIRED_WORKFLOWS,
        **check_standard.INTEGRATION_FILES,
    }
    exceptable = {
        name
        for name, rule in files.items()
        if not any(check_standard._covers(n, rule) for n in check_standard.NEVER_EXCEPTED)
    } - set(check_standard.NEVER_EXCEPTED_FILES)
    assert exceptable == {
        "README.md",
        "translations/en.json",
    }


@pytest.mark.parametrize(
    ("line", "named"),
    [
        ("packages: homeassistant==2026.3.1", True),
        ('ha: "2026.3.1"', True),
        ("packages: homeassistant==2026.3.10", False),
        ("packages: homeassistant==2026.9.0 # was homeassistant==2026.3.1", False),
        ("- name: minimum supported (2026.3.1)", False),
    ],
)
def test_which_lines_name_the_minimum(line, named):
    assert check_standard._names_version(f"      {line}\n", "2026.3.1") is named


def test_a_separate_daily_workflow_counts(project):
    tests = project / ".github/workflows/tests.yml"
    tests.write_text(tests.read_text(encoding="utf-8").replace("schedule:", "nothing:"))
    (project / ".github/workflows/daily.yml").write_text(
        "on:\n  schedule:\n    - cron: '23 6 * * *'\npermissions:\n  contents: read\n"
        "jobs:\n  tests:\n    uses: ./.github/workflows/tests.yml\n"
    )
    report = check_standard.run(project)
    assert not any("no scheduled run" in w for w in report.warnings), report.warnings


def test_an_excepted_warning_is_a_notice(project):
    tests = project / ".github/workflows/tests.yml"
    tests.write_text(tests.read_text(encoding="utf-8").replace("schedule:", "nothing:"))
    _exceptions(project, "| 7.3.1 | Temporary | Waiting. | 2099-01-01 | Alex Example |")
    report = check_standard.run(project)
    assert not any("7.3.1" in w for w in report.warnings), report.warnings
    assert any("no scheduled run" in n for n in report.notices), report.notices


def test_every_finding_ends_with_exactly_one_rule(tmp_path):
    """Whatever is wrong, even an empty folder checked for release."""
    (tmp_path / "custom_components/x").mkdir(parents=True)
    report = check_standard.run(tmp_path, release=True)
    assert len(report.errors) > 20
    for message in report.errors + report.warnings:
        assert len(re.findall(r"\(\d+(?:\.\d+)+\)", message)) == 1, message


@pytest.mark.parametrize(
    "answers",
    [
        {},
        {
            "domain": "acme_heater_with_a_long_name_for_it",
            "product": "Acme Smart Home Energy Management System Pro",
            "device": "e-bike: 'big'",
        },
    ],
)
def test_a_new_project_passes_its_own_lint(tmp_path, answers):
    """Its first pull request runs these; a release needs them."""
    project = _make(tmp_path, {**VENDOR, **answers})
    for form in (project / ".github/ISSUE_TEMPLATE").glob("*.yml"):
        yaml.safe_load(form.read_text(encoding="utf-8"))
    for command in (["check"], ["format", "--check"]):
        result = subprocess.run(
            [sys.executable, "-m", "ruff", *command, "."],
            cwd=project,
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stdout + result.stderr
