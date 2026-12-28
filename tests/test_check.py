"""The check and the template agree: a project made from the template passes the check
(once it has brand images), and breaking a rule makes the check fail."""

from __future__ import annotations

import random
import re
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path
from types import SimpleNamespace

import pytest
from copier import run_copy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "check"))

import check_standard  # noqa: E402

VENDOR = {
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
    identity = ["-c", "user.name=Jason Ward", "-c", f"user.email={NOREPLY}"]
    subprocess.run(["git", *identity, "-C", str(path), *args], check=True)


NOREPLY = "1+jasonaward@users.noreply.github.com"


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


BREAKS = [
    ("README.md", "offered as is", "offered freely", "hobby notice"),
    ("README.md", "may not be permitted", "is permitted", "how it connects"),
    ("README.md", "used here only to say", "used to say", "unofficial notice"),
    ("README.md", "lengthy, iterative process", "quick process", "how it's made"),
    ("README.md", "even if advised", "unless advised", "5.8"),
    (
        "README.md",
        "repository=ha-acme-heater",
        "repository=ha-other",
        "HACS button",
    ),
    ("README.md", "## Use cases", "## Ideas", "missing section '## Use cases'"),
    ("README.md", "### Reporting a problem", "### Getting help", "Reporting a problem"),
    ("CHANGELOG.md", "## 0.1.0b1 (2026-11-19, beta)", "## 0.1.0b1", "heading isn't"),
    (
        "custom_components/acme_heater/manifest.json",
        '"0.1.0b1"',
        '"1.0.0"',
        "isn't 0.MINOR",
    ),
    (
        "custom_components/acme_heater/manifest.json",
        '"@jasonaward"',
        '"@someone"',
        "codeowners",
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
    (".github/ISSUE_TEMPLATE/config.yml", "false", "true", "blank_issues_enabled"),
    (".gitignore", "*.har\n", "", "should exclude *.har"),
    ("NOTICE", "Jason Ward and contributors", "Someone", "Copyright"),
    (
        "CODE_OF_CONDUCT.md",
        "Contributor Covenant 3.0",
        "Our rules",
        "Contributor Covenant",
    ),
    ("CONTRIBUTING.md", "## Reporting", "## Reports", "Reporting section"),
    (
        "CONTRIBUTING.md",
        "Thanks for helping.",
        "Write to someone@mailhost.test.",
        "email address",
    ),
    ("hacs.json", '"zip_release": true', '"zip_release": false', "zip_release"),
    ("LICENSE", "Apache License", "Other License", "LICENSE"),
    ("README.md", "### Marketplace or HACS", "### HACS", "Marketplace or HACS"),
    ("tests/conftest.py", "used from {DOMAIN}", "called from {DOMAIN}", "deprecated use"),
    (
        "CHANGELOG.md",
        "- **TODO**: user-facing changes",
        (
            "- **Entities**: renamed.\n- **Action needed:** update automations.\n- **TODO**: "
            "user-facing changes"
        ),
        "should be the first bullet",
    ),
    ("CHANGELOG.md", "- **First test release**", "First test release", "only bullets"),
    ("README.md", "See [Acme's website](https://www.acme.example).", "", "website"),
    ("README.md", "### Symptom: ", "### Problem: ", "Symptom"),
    ("requirements_ci.txt", "pytest-cov==7.1.0", "pytest-cov", "not pinned exactly"),
    (".github/workflows/tests.yml", "pip-audit --strict", "echo --strict", "pip-audit"),
    ("README.md", "for known vulnerabilities", "for problems", "known vulnerabilities"),
    ("hacs.json", '"hide_default_branch": true', '"hide_default_branch": false', "hide_default"),
    ("hacs.json", '"2026.3.1"', '"2025.12.0"', "2026.3.1 or later"),
    ("hacs.json", '"2026.3.1"', '"2026.3.0"', "no build for 2026.3.0"),
    ("README.md", "Home Assistant 2026.3 or later", "Home Assistant", "minimum version"),
    ("README.md", "a heater with Wi-Fi.", "a heater, e.g. a big one.", "e.g."),
    ("README.md", "a heater with Wi-Fi.", "a heater, a fan, etc.", "etc."),
    ("NOTICE", "original artwork", "artwork", "brand images are original"),
    (".standard-version", "0.2.0", "0.1.0", "change the two together"),
    (
        "pyproject.toml",
        '"if TYPE_CHECKING:"]',
        '"if TYPE_CHECKING:", "except ImportError:"]',
        "mark version code",
    ),
    (
        ".github/workflows/release.yml",
        "environment: release",
        "environment: other",
        "release environment",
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
        "## 0.1.0b1 (2026-11-19, beta)\n\n- **x**: y.\n\n## 0.1.0b2 (2026-11-20, beta)",
        "newest first",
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


def test_strings_json_fails(project):
    (project / "custom_components/acme_heater/strings.json").write_text("{}")
    assert any("strings.json" in e for e in _errors(project))


def test_bundled_library_fails(project):
    library = project / "custom_components/acme_heater/pyacme"
    library.mkdir()
    (library / "__init__.py").write_text('__version__ = "0.1.0"\n')
    assert any("bundled client library" in e for e in _errors(project))


def test_polling_option_fails(project):
    flow = project / "custom_components/acme_heater/config_flow.py"
    flow.write_text(flow.read_text() + '\nCONF_SCAN_INTERVAL = "scan_interval"\n')
    assert any("appropriate-polling" in e for e in _errors(project))


def test_commit_trailers_fail(project):
    (project / "x.txt").write_text("x")
    _git(project, "add", "x.txt")
    _git(
        project,
        "commit",
        "-q",
        "-m",
        "Change\n\nCo-Authored-By: Someone <a@mailhost.test>",
    )
    errors = _errors(project)
    assert any("trailer" in e for e in errors), errors
    assert any("email address" in e for e in errors), errors


def test_maintainer_commits_use_noreply(project):
    (project / "x.txt").write_text("x")
    subprocess.run(
        ["git", "-c", "user.name=Jason Ward", "-c", "user.email=jason@mailhost.test",
         "-C", str(project), "commit", "-q", "-am", "x", "--allow-empty"],
        check=True,
    )  # fmt: skip
    assert any("noreply address" in e for e in _errors(project))


def _audit_report(version: str = "0.1.0b1", rules: list[str] | None = None) -> str:
    if rules is None:
        rules = [rule for names in check_standard.QUALITY_SCALE.values() for rule in names]
    header = (
        f"# Audit of {version}\n\nVersion: {version}\nStandard: 0.2.0\nDate: 2026-11-26\n"
        "Reviewer: an AI agent without the author's context\nContext: the repository only\n"
        "Live test: not needed; nothing that runs has changed.\n\n"
    )
    sections = "".join(f"- **{s}**: met.\n" for s in check_standard.standard_sections())
    return header + "".join(f"- {rule}: done. Evidence.\n" for rule in rules) + sections


def _no_todo(project: Path) -> None:
    readme = project / "README.md"
    readme.write_text(readme.read_text().replace("TODO", "Filled in"))


def test_release_needs_the_audit_report(project):
    _no_todo(project)
    errors = check_standard.run(project, release=True).errors
    assert any("audit report" in e for e in errors), errors
    (project / "docs/audits/0.1.0b1.md").write_text(_audit_report())
    assert check_standard.run(project, release=True).errors == []


def test_audit_report_needs_its_header_and_every_rule(project):
    _no_todo(project)
    report = project / "docs/audits/0.1.0b1.md"
    report.write_text("# Audit of 0.1.0b1\n")
    errors = check_standard.run(project, release=True).errors
    assert any("'Reviewer:'" in e for e in errors), errors
    report.write_text(_audit_report(rules=["brands"]))
    errors = check_standard.run(project, release=True).errors
    assert any("no verdict for 53 rule(s)" in e for e in errors), errors
    report.write_text(_audit_report(version="0.1.0b0"))
    errors = check_standard.run(project, release=True).errors
    assert any("doesn't say it audits 0.1.0b1" in e for e in errors), errors
    # A rule name inside a longer one doesn't count: "devices" isn't "stale-devices".
    everything = _audit_report()
    report.write_text(everything.replace("- devices: done", "- gadgets: done"))
    errors = check_standard.run(project, release=True).errors
    assert any("such as devices" in e for e in errors), errors
    report.write_text(everything.replace("- **5.2**: met.", ""))
    errors = check_standard.run(project, release=True).errors
    assert any("section(s) 5.2 " in e for e in errors), errors


def test_release_has_no_todo(project):
    (project / "docs/audits/0.1.0b1.md").write_text(_audit_report())
    errors = check_standard.run(project, release=True).errors
    assert any("TODO" in e for e in errors), errors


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
            "contributor@mailhost.test",
            "Fix y\n\nCo-authored-by: Friend <friend@mailhost.test>",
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


def test_changelog_order(project):
    _edit(
        project,
        "CHANGELOG.md",
        "## 0.1.0b1 (2026-11-19, beta)",
        "## 0.1.0b0 (2026-11-20, beta)\n\n- **x**: y.\n\n## 0.1.0b1 (2026-11-19, beta)",
    )
    _edit(project, "custom_components/acme_heater/manifest.json", "0.1.0b1", "0.1.0b0")
    errors = _errors(project)
    assert any("newest first" in e or "isn't 0.MINOR" in e for e in errors), errors


def test_changelog_order_by_version():
    key = check_standard.version_key
    assert key("0.1.0b1") < key("0.1.0b2") < key("0.1.0") < key("0.1.1b1") < key("0.2.0")


def test_notice_may_credit_an_address(project):
    _edit(
        project,
        "NOTICE",
        "Jason Ward and contributors",
        "Jason Ward and contributors\n\nAdapts code by A Person <person@mailhost.test>",
    )
    assert _errors(project) == []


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
    assert any("newest entry should be 0.1.0b2" in e for e in _errors(project))


def test_release_needs_gold(project):
    _edit(project, "custom_components/acme_heater/manifest.json", "0.1.0b1", "0.1.0")
    _edit(
        project,
        "CHANGELOG.md",
        "## 0.1.0b1 (2026-11-19, beta)",
        "## 0.1.0 (2026-11-19)",
    )
    assert any("a release needs Gold" in e for e in _errors(project))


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
    assert "BulbCo is a trademark of BulbCo" in (project / "README.md").read_text()


def test_workflow_permissions_must_be_read_only(project):
    _edit(
        project,
        ".github/workflows/codeql.yml",
        "permissions:\n  contents: read",
        "permissions: write-all",
    )
    assert any("must be read-only" in e for e in _errors(project))


def test_installation_needs_the_marketplace_markers(project):
    _edit(project, "README.md", "<!-- ha-marketplace:exclude-start -->\n", "")
    assert any("exclude markers" in e for e in _errors(project))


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
    _edit(project, "README.md", "Home Assistant 2026.3 or later", "Home Assistant 2026.4 or later")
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


def _exceptions(project: Path, *rows: str) -> None:
    (project / "docs/exceptions.md").write_text(
        "# Exceptions\n\n" + EXCEPTIONS_HEADER + "".join(r + "\n" for r in rows)
    )


def test_an_exception_turns_an_error_into_a_notice(project):
    (project / "REVIEW.md").unlink()
    assert any("REVIEW.md: missing (6.7.2)" in e for e in _errors(project))
    _exceptions(project, "| 6.7.2 | Adopting | Not written yet. | 2099-01-01 | Jason Ward |")
    report = check_standard.run(project)
    assert report.errors == []
    assert any("REVIEW.md" in n and "Adopting" in n for n in report.notices)


def test_an_exception_past_its_date_fails(project):
    (project / "REVIEW.md").unlink()
    _exceptions(project, "| 6.7.2 | Adopting | Not written yet. | 2020-01-01 | Jason Ward |")
    errors = _errors(project)
    assert any("expected by 2020-01-01" in e for e in errors), errors
    assert any("REVIEW.md: missing" in e for e in errors), errors


def test_some_rules_cant_be_excepted(project):
    _exceptions(
        project,
        "| 6.1.4 | Permanent | Would rather not. | Permanent | Jason Ward |",
        "| 2.1 | Permanent | Can't be discovered. | Permanent | Jason Ward |",
        "| 4.3.4 | Temporary | Later. | 2099-01-01 | Jason Ward |",
    )
    errors = _errors(project)
    for rule in ("6.1.4", "2.1", "4.3.4"):
        assert any(f": {rule} can't be excepted" in e for e in errors), (rule, errors)


def test_an_exception_names_one_rule_in_the_standard(project):
    _exceptions(
        project,
        "| 5 | Temporary | All of section 5. | 2099-01-01 | Jason Ward |",
        "| 6.6.99 | Temporary | No such rule. | 2099-01-01 | Jason Ward |",
        "| 2.1 discovery | Permanent | A quality-scale rule. | Permanent | Jason Ward |",
    )
    errors = _errors(project)
    assert any("'5' isn't a rule in the standard" in e for e in errors), errors
    assert any("'6.6.99' isn't a rule in the standard" in e for e in errors), errors
    assert any("quality_scale.yaml, never here" in e for e in errors), errors


def test_rules_include_subsections_and_numbered_rules():
    rules = check_standard.standard_rules()
    assert {"6.6", "6.6.5", "6.8.5", "7.8.1", "8.4", "4.3.4"} <= rules
    assert "6" not in rules and "8" not in rules


def test_the_never_excepted_list_matches_the_standard():
    text = (ROOT / "STANDARD.md").read_text(encoding="utf-8")
    line = text[text.index("**Never excepted:**") :]
    line = line[: line.index("\n   - A release")]
    listed = set(re.findall(r"\((\d+(?:\.\d+)*)\)|(\d+\.\d+(?:\.\d+)?)", line))
    numbers = {a or b for a, b in listed}
    numbers |= {f"6.2.{n}" for n in range(1, 5)}  # "6.2.1 to 6.2.4"
    numbers |= {"2"}  # "section 2"
    # The only files of 7.1 no exception covers.
    assert "`LICENSE`\n     and `NOTICE` (7.1); `.standard-version` (7.1)" in line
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
        "# * @jasonaward\n",
        "* @someone\n",
        "* @jasonaward @someone\n",
        "* @jasonaward\n/docs/exceptions.md @someone\n",
        "* @jasonaward\n/docs/exceptions.md\n",
        "/docs/ @jasonaward\n",
        "* @jasonaward\n" + "# Padding.\n" * 300_000,
        # Over the limit only as stored, with its Windows line endings.
        "* @jasonaward\r\n" + "# Padding.\r\n" * 270_000,
    ],
    ids=lambda content: str(content)[:40],
)
def test_the_maintainer_owns_every_file(project, content):
    _exceptions(project, "| 7.1 | Adopting | Stage 3. | 2099-01-01 | Jason Ward |")
    file = project / ".github/CODEOWNERS"
    file.unlink() if content is None else file.write_bytes(content.encode())
    errors = _errors(project)
    assert any(e.startswith(".github/CODEOWNERS:") for e in errors), errors


def test_this_repository_has_the_templates_owners():
    ours = (ROOT / ".github/CODEOWNERS").read_text(encoding="utf-8")
    assert ours == (ROOT / "template/.github/CODEOWNERS").read_text(encoding="utf-8")


@pytest.mark.parametrize("rule", ["7.1", "8.3"])
@pytest.mark.parametrize("content", [None, "nonsense\n", "0.0.1\n"])
def test_no_exception_hides_the_adoption_file(project, rule, content):
    _exceptions(project, f"| {rule} | Adopting | Stage 3. | 2099-01-01 | Jason Ward |")
    file = project / ".standard-version"
    file.unlink() if content is None else file.write_text(content)
    errors = _errors(project)
    assert any(e.startswith(".standard-version:") for e in errors), errors


@pytest.mark.parametrize("section", ["", "\n## Exceptions\n\n- 8.4: Keep. Still true.\n"])
def test_no_exception_hides_a_missing_verdict(project, section):
    _exceptions(
        project,
        "| 8.4 | Temporary | Waiting. | 2099-01-01 | Jason Ward |",
        "| 6.7.2 | Temporary | Waiting. | 2099-01-01 | Jason Ward |",
    )
    audits = project / "docs/audits"
    audits.mkdir(parents=True, exist_ok=True)
    (audits / "0.1.0b1.md").write_text(f"# Audit\n{section}")
    errors = check_standard.run(project, release=True).errors
    expected = "no verdict on the exception for 6.7.2" if section else "no '## Exceptions' section"
    assert any(expected in e for e in errors), errors


@pytest.mark.parametrize(
    ("line", "accepted"),
    [
        ("- 6.7.2: Keep. No second reviewer yet.", True),
        ("- 6.7.2: Change. The date passed.", True),
        ("- 6.7.2: Remove. REVIEW.md exists now.", True),
        ("- **6.7.2**: Keep: no second reviewer yet.", True),
        ("- 6.7.2: Keep.\n  No second reviewer yet.", True),
        ("* 6.7.2: Keep. No second reviewer yet.", True),
        ("-  6.7.2:  Keep.  No second reviewer yet.", True),
        ("  - 6.7.2: Keep. No second reviewer yet.", True),
        ("- _6.7.2_: Keep. No second reviewer yet.", True),
        ("- **6.7.2:** Keep. No second reviewer yet.", True),
        ("- **6.7.2: Keep.** No second reviewer yet.", True),
        ("- [6.7.2](../STANDARD.md): Keep. No second reviewer yet.", True),
        ("- [x] 6.7.2: Keep. No second reviewer yet.", True),
        ("1. 6.7.2: Keep. No second reviewer yet.", True),
        ("- 6.7.2: Keep (no second reviewer yet)", True),
        ("- 6.7.2:\n  Keep. No second reviewer yet.", True),
        ("- 6.7.2: Keep.\nNo second reviewer yet.", True),
        ("- 6.7.2: Keep.\n  - No second reviewer yet.", True),
        ("- Reviewed:\n  - 6.7.2: Keep. No second reviewer yet.", True),
        ("### Kept\n\n- 6.7.2: Keep. No second reviewer yet.", True),
        ("- 6.7.2: Keep. No second reviewer yet.\r", True),
        ("- 6.7.2: Keep. <!-- evidence? -->", False),
        ("<!-- - 6.7.2: Keep. No second reviewer yet. -->", False),
        ("```\n- 6.7.2: Keep. No second reviewer yet.\n```", False),
        ("- 6.7.2: Keep.\n  - **6.6.1**: Keep. Evidence for another rule.", False),
        ("## Notes\n\n- 6.7.2: Keep. In another section.", False),
        ("- 6.7.2 Keep. No colon.", False),
        ("- 6.7.2: Keep. <https://github.com/acme/x/issues/1>", True),
        ("- 6.7.2: Keep. `<domain>`", True),
        ("- 6.7.2: Keep. <br>", False),
        ("- 6.7.2: Keep.\n\n  ```\n  No reviewer: 404\n  ```", True),
        ("- 6.7.2: Keep.\n  - 2026.12: still no second reviewer.", True),
        ("- 6.7.2: Keep, Change or Remove. <evidence>", False),
        ("- 6.7.2: Keep or Change. Undecided.", False),
        ("- 6.7.2: Keep | Change | Remove", False),
        ("- 6.7.2: Keep or remove. Undecided.", False),
        ("- 6.7.2: Keep. TODO", False),
        ("- 6.7.2: Keep. TODO: add evidence", False),
        ("- 6.7.2: Keep. To do.", False),
        ("- 6.7.2: Keep. The README's TODO list is unrelated.", True),
        ("- 6.7.2: Keep. Change the date once a reviewer is found.", True),
        ("### Exceptions\n\n- 6.7.2: Keep. Two verdicts, one in a subsection.", True),
        ("## Rules\n\n### Exceptions\n\n- 6.7.2: Keep. Not the section.", False),
        ("# Exceptions\n\n- 6.7.2: Keep. Not the section.", False),
        ("> Rows are from docs/exceptions.md.\n---\n\n- 6.7.2: Keep. No reviewer.", True),
        ("| a | b |\n| - | - |\n| c | d |\n---\n\n- 6.7.2: Keep. No reviewer.", True),
        ("<details>\n<summary>Kept</summary>\n\n- 6.7.2: Keep. No reviewer.\n\n</details>", True),
        ("- 5.7: the `<!--` marker is right.\n- 6.7.2: Keep. No reviewer.", True),
        ("- 6.7.2: Keep.\n\n  No second reviewer yet.", True),
        ("- 6.7.2: Keep.\n\n  - 6.6.1: Keep. Evidence for another rule.", False),
        ("    - 6.7.2: Keep. A code block, not a bullet.", False),
        ("+ 6.7.2: Keep. No second reviewer yet.", True),
        ("- 6.7.2: Keep.", False),
        ("- 6.7.2: Keep.\n\nNo second reviewer yet.", False),
        ("- 6.7.2: Keep.\n - 6.6.1: Remove. Evidence for another rule.", False),
        ("- 6.7.2: Keep.\n   * 6.6.1: Remove. Evidence for another rule.", False),
        ("- 6.7.2: Keep.\n  1. 6.6.1: Remove. Evidence for another rule.", False),
        ("- 6.7.2: not looked at", False),
        ("- 6.7.2: Keepsake.", False),
        ("- 6.7.2: `Kee_p`. No second reviewer yet.", False),
        ("- 6.7.2: Kee_p. No second reviewer yet.", False),
        ("- 6.7.2: Kee\\*p. No second reviewer yet.", False),
        ("- 6.7.2: __Keep__. No second reviewer yet.", True),
        ("- 6.7.2: Kee&#42;p. No second reviewer yet.", False),
        ("<ul>\n<li>6.7.2: Keep. HTML isn't a Markdown bullet.</li>\n</ul>", False),
        ("- 6.7.2: _Keep_.", False),
        ("- 6.7.2: _Keep_. No second reviewer yet.", True),
        ("- 6.7.21: Keep. Another rule.", False),
        ("- 6.6.1: Keep. Unlike 6.7.2: Keep. Another rule.", False),
        ("- 6.7.2: Keep.\n- 6.6.1: Keep. Evidence for another rule.", False),
    ],
)
def test_a_verdict_is_a_word_and_evidence(project, line, accepted):
    _exceptions(project, "| 6.7.2 | Temporary | Waiting. | 2099-01-01 | Jason Ward |")
    audits = project / "docs/audits"
    audits.mkdir(parents=True, exist_ok=True)
    (audits / "0.1.0b1.md").write_text(f"# Audit\n\n## Exceptions\n\n{line}\n")
    errors = check_standard.run(project, release=True).errors
    assert any("exception for 6.7.2" in e for e in errors) is not accepted, errors


def test_each_row_needs_its_own_verdict(project):
    row = "| 6.7.2 | Temporary | {} | 2099-01-01 | Jason Ward |"
    _exceptions(project, row.format("Waiting."), row.format("Another reason."))
    audits = project / "docs/audits"
    audits.mkdir(parents=True, exist_ok=True)
    verdict = "- 6.7.2: Keep. Evidence.\n"
    for count, accepted in ((1, False), (2, True)):
        (audits / "0.1.0b1.md").write_text(f"# Audit\n\n## Exceptions\n\n{verdict * count}")
        errors = check_standard.run(project, release=True).errors
        assert any("exception for 6.7.2" in e for e in errors) is not accepted, errors


@pytest.mark.parametrize(
    ("url", "warned"),
    [
        ("https://img.shields.io/github/v/release/acme/heater", True),
        ("https://shields.io/x.svg", True),
        ("<docs/images/build badge.svg>", True),
        ("//img.shields.io/x.svg", True),
        ("https://IMG.SHIELDS.IO/x.svg", True),
        ("https://example.com/Badge.svg", True),
        ("<https://img.shields.io/github/v/release/acme/heater>", True),
        ('https://img.shields.io/x.svg "Version"', True),
        ("https://example.com/badge.svg", True),
        ("https://example.com/badge.svg?from=my.home-assistant.io/badges", True),
        ("https://example.com/badge.svg?from=api.scorecard.dev/", True),
        ("https://[broken/badge.svg", True),
        ("docs/images/badge.png", True),
        ("https://my.home-assistant.io/badges/brand.svg", False),
        ("https://api.scorecard.dev/projects/github.com/acme/heater/badge", False),
        ("https://scorecard.example.com/badge.svg", True),
        ("https://my.home-assistant.io/images/badge.svg", True),
        ("https://img&#46;shields.io/x.svg", True),
        ("https://example.com/shields.io.png", False),
        ("https://notshields.io/x.svg", False),
    ],
)
def test_badges_are_judged_by_their_host(project, url, warned):
    readme = project / "README.md"
    readme.write_text(readme.read_text() + f"\n![Image]({url})\n")
    warnings = check_standard.run(project).warnings
    assert any("badges other than" in w for w in warnings) is warned, warnings


def test_malformed_exceptions_fail(project):
    _exceptions(
        project,
        "| 6.7.2 | Someday | Not written yet. | 2099-01-01 | Jason Ward |",
        "| 6.6.1 | Permanent | Not needed. | 2099-01-01 | Jason Ward |",
        "| 6.2.6 | Temporary | Waiting. | next year | Jason Ward |",
        "| 6.5 | Temporary | Waiting. | 2099-01-01 |",
        "| README | Temporary | Waiting. | 2099-01-01 | Jason Ward |",
    )
    errors = _errors(project)
    for fragment in ("kind 'Someday'", "is 'Permanent'", "'next year'", "5 columns", "'README'"):
        assert any(fragment in e for e in errors), (fragment, errors)


def test_an_exception_for_a_met_rule_warns(project):
    _exceptions(project, "| 6.7.2 | Temporary | Waiting. | 2099-01-01 | Jason Ward |")
    report = check_standard.run(project)
    assert report.errors == []
    assert any("6.7.2 fails now" in w for w in report.warnings), report.warnings


def test_a_release_has_no_adopting_exceptions_and_audits_each(project):
    _no_todo(project)
    _edit(project, "custom_components/acme_heater/manifest.json", "0.1.0b1", "0.1.0")
    _edit(project, "CHANGELOG.md", "## 0.1.0b1 (", "## 0.1.0 (")
    _edit(project, "CHANGELOG.md", ", beta)", ")")
    (project / "REVIEW.md").unlink()
    _exceptions(project, "| 6.7.2 | Adopting | Not written yet. | 2099-01-01 | Jason Ward |")
    (project / "docs/audits/0.1.0.md").write_text(_audit_report("0.1.0"))
    errors = check_standard.run(project, release=True).errors
    assert any("can't have Adopting exceptions" in e for e in errors), errors
    assert any("'## Exceptions' section" in e for e in errors), errors
    _exceptions(project, "| 6.7.2 | Temporary | Waiting. | 2099-01-01 | Jason Ward |")
    (project / "docs/audits/0.1.0.md").write_text(
        _audit_report("0.1.0") + "\n## Exceptions\n\n- 6.6.1: Keep. Still true.\n"
    )
    errors = check_standard.run(project, release=True).errors
    assert any("no verdict on the exception for 6.7.2" in e for e in errors), errors
    (project / "docs/audits/0.1.0.md").write_text(
        _audit_report("0.1.0") + "\n## Exceptions\n\n- 6.7.2: Keep. Evidence.\n"
    )
    errors = check_standard.run(project, release=True).errors
    assert [e for e in errors if "8.4" in e or "REVIEW.md" in e] == [], errors


def test_new_files_each_name_their_rule(project):
    for name, rule in check_standard.REQUIRED_BY_RULE.items():
        (project / name).unlink()
        assert any(f"{name}: missing ({rule})" in e for e in _errors(project)), name


# --- What the integration can change, and untested variants (6.6, 6.8) ----------------

CALCULATOR = {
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


def test_variant_form_is_required_when_there_are_variants(project):
    (project / ".github/ISSUE_TEMPLATE/variant_report.yml").unlink()
    assert any("Variant report" in e for e in _errors(project))


def test_never_excepted_covers_parents_and_children_not_siblings(project):
    _exceptions(
        project,
        "| 6.2 | Temporary | A parent of never-excepted rules. | 2099-01-01 | Jason Ward |",
        "| 6.1.4 | Temporary | A child of 6.1. | 2099-01-01 | Jason Ward |",
        "| 6.2.5 | Temporary | A sibling of 6.2.4. | 2099-01-01 | Jason Ward |",
    )
    errors = _errors(project)
    assert any(": 6.2 can't be excepted" in e for e in errors), errors
    assert any(": 6.1.4 can't be excepted" in e for e in errors), errors
    assert not any("6.2.5" in e and "can't be excepted" in e for e in errors), errors


def test_an_exception_covers_its_rule_and_below_never_above_or_beside(project):
    (project / "REVIEW.md").unlink()  # fails 6.7.2
    for rule, covered in (("6.7.2", True), ("6.7", True), ("6.7.1", False), ("6.6.5", False)):
        _exceptions(project, f"| {rule} | Temporary | Waiting. | 2099-01-01 | Jason Ward |")
        errors = _errors(project)
        assert (not any("REVIEW.md: missing" in e for e in errors)) == covered, (rule, errors)


def test_a_project_adopting_in_stages_can_except_what_8_5_says(project):
    """Stage 4 is the README and changelog, so an earlier stage can except them."""
    readme = project / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8").replace("## Use cases", "## Ideas"))
    (project / "CHANGELOG.md").write_text("# Changelog\n\nNot in the format yet.\n")
    assert _errors(project)
    _exceptions(
        project,
        *(f"| {rule} | Adopting | Stage 4. | 2099-01-01 | Jason Ward |" for rule in ("5.1", "4.2")),
    )
    # The minimum version (2.7) can't be excepted, and this README still gives it.
    assert _errors(project) == []


def test_license_and_notice_are_never_excepted_but_other_files_can_be(project):
    (project / "LICENSE").unlink()
    (project / "CONTRIBUTING.md").unlink()
    _exceptions(project, "| 7.1 | Adopting | Later. | 2099-01-01 | Jason Ward |")
    errors = _errors(project)
    assert any(e.startswith("LICENSE:") for e in errors), errors
    assert not any(e.startswith("CONTRIBUTING.md:") for e in errors), errors


def test_each_readme_section_has_its_rule():
    for pattern, required in check_standard.README_SECTIONS:
        if not required:
            continue
        assert check_standard.section_rule(pattern) != "5.1", pattern
    assert check_standard.section_rule("Troubleshooting") == "5.1.17"
    assert check_standard.section_rule("Configuration") == "5.1.7"
    assert check_standard.section_rule("Configuration options") == "5.1.8"


def test_a_7_1_exception_doesnt_cover_files_other_rules_need(project):
    needed = ["SECURITY.md", ".gitignore", ".github/dependabot.yml"]
    needed += [f".github/workflows/{name}" for name in ("codeql.yml", "release.yml")]
    for name in needed:
        (project / name).unlink()
    _exceptions(project, "| 7.1 | Adopting | Later. | 2099-01-01 | Jason Ward |")
    errors = _errors(project)
    for name in needed:
        assert any(e.startswith(f"{name}: missing") for e in errors), (name, errors)


def test_exception_rows_are_checked(project):
    _exceptions(
        project,
        "| 6.3.3 | Temporary | A should rule. | 2099-01-01 | Jason Ward |",
        "| 6.4 | Temporary | No such day. | 2027-02-30 | Jason Ward |",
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
    _exceptions(project, "| 7.1 | Permanent | Later. | Permanent | Jason Ward |")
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
        "CHANGELOG.md",
        "CONTRIBUTING.md",
        "CODE_OF_CONDUCT.md",
        ".github/pull_request_template.md",
        ".github/ISSUE_TEMPLATE/config.yml",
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


@pytest.mark.parametrize(
    ("image", "warned"),
    [
        ("[![Version](https://img.shields.io/x.svg)](https://example.com)", True),
        ("![A [bracket] here](https://img.shields.io/x.svg)", True),
        ("![Version][v]\n\n[v]: https://img.shields.io/x.svg", True),
        ("![Version]\n\n[version]: <https://img.shields.io/x.svg>", True),
        ('<img alt="Version" src="https://img.shields.io/x.svg">', True),
        ("<a href='x'><img src='https://img.shields.io/x.svg'></a>", True),
        ("[Not an image](https://img.shields.io/x.svg)", False),
        ("![a][b]\n\n[b]: https://example.com/x.svg\n[b]: https://img.shields.io/x.svg", False),
        ("""<img alt="src='https://img.shields.io/x.svg'" src="https://example.com/x">""", False),
        ("""<img alt="src='https://example.com/x'" src="https://img.shields.io/x.svg">""", True),
        ("`![Version](https://img.shields.io/x.svg)`", False),
        ("```\n![Version](https://img.shields.io/x.svg)\n```", False),
        ("<!-- ![Version](https://img.shields.io/x.svg) -->", False),
        ('> ```html\n> <img src="https://img.shields.io/x.svg">\n> ```', False),
        ("> ```\n> code\n> ```\n> ![Version](https://img.shields.io/x.svg)", True),
        ("> ```\n> code\n\n![Version](https://img.shields.io/x.svg)", True),
        ("```sh``` is needed.\n\n![Version](https://img.shields.io/x.svg)", True),
        ("A `<!--` marker.\n\n![Version](https://img.shields.io/x.svg)", True),
        ("Text `not code\n\n![Version](https://img.shields.io/x.svg)\n\nText `end", True),
        ("- Text `not code\n- ![Version](https://img.shields.io/x.svg)\n- Text `end", True),
        ("## Text `not code\n![Version](https://img.shields.io/x.svg)\n## Text `end", True),
        ("Text `not code\n***\n![Version](https://img.shields.io/x.svg)\n***\nText `end", True),
        ("Text `code\n![Version](https://img.shields.io/x.svg)\nstill code`", False),
        ("""<img alt="`" src="https://img.shields.io/x.svg" title="`">""", True),
    ],
)
def test_badges_are_found_in_every_form(project, image, warned):
    readme = project / "README.md"
    readme.write_text(readme.read_text() + f"\n{image}\n")
    warnings = check_standard.run(project).warnings
    assert any("badges other than" in w for w in warnings) is warned, warnings


@pytest.mark.parametrize("version", ["1.2.0", "0.0.9-beta.1", "0.9.0rc1", "0.9.0.1", "2024.1.0"])
def test_a_4_2_exception_doesnt_hide_an_older_kind_of_version_reused(project, version):
    _exceptions(project, "| 4.2 | Adopting | Stage 4. | 2099-01-01 | Jason Ward |")
    text = (project / "CHANGELOG.md").read_text().rstrip("\n")
    for times, reused in ((1, False), (2, True)):
        older = f"\n\n## {version}\n\n- Notes.\n" * times
        (project / "CHANGELOG.md").write_text(text + older)
        errors = _errors(project)
        assert any("a version appears twice" in e for e in errors) is reused, errors


@pytest.mark.parametrize("hidden", ["<!--\n{}\n-->", "```\n{}\n```"])
def test_a_hidden_copy_of_the_entry_cant_become_the_release_notes(project, hidden):
    """The release workflow takes its notes from the first line that looks like the heading."""
    _exceptions(project, "| 4.2 | Adopting | Stage 4. | 2099-01-01 | Jason Ward |")
    text = (project / "CHANGELOG.md").read_text()
    copy = hidden.format("## 0.1.0b1 (2026-01-01, beta)\n\n- Old notes.")
    (project / "CHANGELOG.md").write_text(
        text.replace("## 0.1.0b1 (", copy + "\n\n## 0.1.0b1 (", 1)
    )
    errors = _errors(project)
    assert any("start at: line" in e and "(4.3.1)" in e for e in errors), errors


def test_the_visible_entry_has_to_be_the_one_the_release_uses(project):
    _exceptions(project, "| 4.2 | Adopting | Stage 4. | 2099-01-01 | Jason Ward |")
    text = (project / "CHANGELOG.md").read_text()
    copy = "<!--\n## 0.1.0b1 (2026-01-01, beta)\n\n- Old notes.\n-->\n\n"
    text = text.replace("## 0.1.0b1 (", copy + "## [0.1.0b1] (", 1)
    (project / "CHANGELOG.md").write_text(text)
    errors = _errors(project)
    assert any("hides a '## ' line" in e and "(4.3.1)" in e for e in errors), errors


@pytest.mark.parametrize("hidden", ["<!--\n{}\n-->", "```\n{}\n```", "<details>\n{}\n</details>"])
def test_a_hidden_heading_cant_cut_the_release_notes_short(project, hidden):
    _exceptions(project, "| 4.2 | Adopting | Stage 4. | 2099-01-01 | Jason Ward |")
    text = (project / "CHANGELOG.md").read_text().rstrip("\n")
    older = hidden.format("## 0.0.9 (2025-01-01)")
    (project / "CHANGELOG.md").write_text(f"{text}\n\n{older}\n\n- More notes.\n")
    errors = _errors(project)
    assert any("hides a '## ' line" in e and "(4.3.1)" in e for e in errors), errors


def test_a_hidden_heading_in_an_older_entry_is_fine(project):
    _exceptions(project, "| 4.2 | Adopting | Stage 4. | 2099-01-01 | Jason Ward |")
    text = (project / "CHANGELOG.md").read_text().rstrip("\n")
    older = "## 0.0.9 (2025-01-01)\n\n- Notes.\n\n## 0.0.8 (2025-01-01)\n\n```\n## 0.0.7\n```\n"
    (project / "CHANGELOG.md").write_text(f"{text}\n\n{older}")
    assert _errors(project) == []


@pytest.mark.parametrize(
    "newest",
    [
        "1.2.0",
        "[1.2.0]",
        "1.2.0 (2027-01-01)",
        "v1.2.0 - 2027-01-01",
        "0.3.0 - Heat pumps (2027-02-10)",
        "0.3.0 (10 February 2027)",
        "1.2 (2027-02-10)",
        "2026.12.0 (2027-02-10)",
    ],
)
def test_another_version_cant_be_the_newest(project, newest):
    _exceptions(project, "| 4.2 | Adopting | Stage 4. | 2099-01-01 | Jason Ward |")
    text = (project / "CHANGELOG.md").read_text()
    entry = f"## {newest}\n\n- Notes.\n\n## 0.1.0b1 ("
    (project / "CHANGELOG.md").write_text(text.replace("## 0.1.0b1 (", entry, 1))
    assert any("the newest entry should be 0.1.0b1" in e for e in _errors(project))


def _changelog(project, text: str, *, excepted: bool = True) -> list[str]:
    """The check's 4.1 and 4.3.1 errors for a changelog, with 4.2 excepted or not."""
    if excepted:
        _exceptions(project, "| 4.2 | Adopting | Stage 4. | 2099-01-01 | Jason Ward |")
    (project / "CHANGELOG.md").write_text(f"# Changelog\n\n{text}\n")
    return [e for e in _errors(project) if "(4.2)" not in e or not excepted]


ENTRY = "## 0.1.0b1 (2026-11-19, beta)"


@pytest.mark.parametrize(
    "heading",
    ["(2026-11-19) - Heat pumps", "(19 November 2026)", "(2026-11-19, hotfix)"],
)
def test_the_current_entry_counts_whatever_follows_its_number(project, heading):
    text = f"## 0.1.0b1 {heading}\n\n- Notes.\n\n## 0.0.9 (2026-01-01)\n\n- Notes."
    assert _changelog(project, text) == []


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        (f"## Unreleased\n\n- **A**: new.\n\n{ENTRY}\n\n## 0.0.9 (2026-01-01)\n\n- B.", "no notes"),
        (f"{ENTRY}\n", "no notes"),
        (f"{ENTRY}\n\n- <!-- TODO -->\n", "no notes"),
        (f"{ENTRY}\n\n## Added\n\n- **A**: new.", "'## Added' would end"),
        (f"{ENTRY}\n\n- **A**: new.\n\n## Fixed\n\n- **B**: fixed.", "'## Fixed' would end"),
        (f"{ENTRY}\n\n- A.\n\n### 0.0.9 (2026-01-01)\n\n- B.", "would include '0.0.9"),
        (f"{ENTRY}\n\n- A.\n\n### 0.0.9b1 (2026-01-01, beta)\n\n- B.", "would include '0.0.9b1"),
        (f"{ENTRY}\n\n- A.\n\n0.0.9 (2026-01-01)\n---\n\n- B.", "would include '0.0.9"),
        (f"{ENTRY}\n\n- A.\n\n# 0.0.9\n\n- B.", "would include '0.0.9"),
        (f"{ENTRY}\n\n- A.\n\n ## 0.0.9 (2026-01-01)\n\n- B.", "would include '0.0.9"),
        (f"{ENTRY}\n\n- A.\n\n##\t0.0.9 (2026-01-01)\n\n- B.", "would include '0.0.9"),
        (f"{ENTRY}\n\n- A.\n\n ## Older versions\n\n- B.", "would include 'Older"),
        (f"{ENTRY}\n\n- A.\n\n  ## 0.0.9 (2026-01-01)\n\n- B.", "would include '0.0.9"),
        (f"{ENTRY}\n\n- A.\n\n### [0.0.9] - 2026-01-01\n\n- B.", "would include '[0.0.9"),
        (f"{ENTRY}\n\n- A.\n\n## 🐛 Fixes:\n\n- B.", "would end"),
        (f"{ENTRY}\n\n- A.\n\n## New features\n\n- B.", "would end"),
        (
            f"## Upgrading to 0.1.0b1\n\n- A.\n\n{ENTRY}\n\n- B.\n\n```\n## example\n```\n\n- C.",
            "hides a '## ' line",
        ),
        (f"{ENTRY}\n\n- A.\n\n```\n{ENTRY}\n```\n\n- B.", "hides a '## ' line"),
        (
            f"## Unreleased\n\n- A.\n\n{ENTRY}\n\n- B.\n\n<!--\n## x\n-->\n\n- C.",
            "hides a '## ' line",
        ),
    ],
)
def test_the_release_notes_are_the_entry(project, text, problem):
    errors = _changelog(project, text)
    assert any(problem in e and "(4.3.1)" in e for e in errors), errors


@pytest.mark.parametrize(
    "text",
    [
        f"<!-- Template:\n## Unreleased\n\n- **Thing**: what changed. -->\n\n{ENTRY}\n\n- A.",
        f"<!--\n## [version] - date\n-->\n\n{ENTRY}\n\n- A.",
        f"{ENTRY}\n\n- A.\n\n### Highlights\n\n- B.\n\n### 0.1.0b1 in detail\n\n- C.",
        f"{ENTRY}\n\n- A.\n\n## Older releases\n\n- B.",
        f"{ENTRY}\n\n- A.\n\n### [0.1.0b1]\n\n- B.",
        f"{ENTRY}\n\n- A.\n\n### 2026.12.0 support\n\n- B.",
        f"{ENTRY}\n\n- A.\n\n## Version 0.0.9 Beta 2\n\n- B.\n\n## Version 0.0.9 Beta 1\n\n- C.",
        f"{ENTRY}\n\n- A.\n\n## 0.0.9 RC 2\n\n- B.\n\n## 0.0.9 RC 1\n\n- C.\n\n## 0.0.9\n\n- D.",
        f"{ENTRY}\n\n- A.\n\n## 0.0.9: fixes\n\n- B.\n\n## 0.0.8 RC1\n\n- C.\n\n## 0.0.8\n\n- D.",
        f"{ENTRY}\n\n- A.\n\n## **0.0.9**\n\n- B.\n\n## **0.0.9** beta 1\n\n- C.",
        f"## **0.1.0b1 migration guide**\n\n- A.\n\n{ENTRY}\n\n- B.",
        f"{ENTRY}\r\n\r\n- A.\r\n\r\n## 0.0.9 (2026-01-01)\r\n\r\n- B.\r",
    ],
)
def test_a_correct_entry_isnt_blocked(project, text):
    assert _changelog(project, text) == []


@pytest.mark.parametrize(
    "heading", [f" {ENTRY}", ENTRY.replace("## ", "##\t"), f"{ENTRY[3:]}\n---"]
)
def test_a_heading_the_release_cant_find_fails(project, heading):
    errors = _changelog(project, f"{heading}\n\n- A.", excepted=False)
    assert any("no line starts with '## 0.1.0b1 ('" in e and "(4.2)" in e for e in errors), errors


def test_a_repeated_entry_gives_one_error(project):
    errors = _changelog(project, f"{ENTRY}\n\n- A.\n\n{ENTRY}\n\n- B.")
    assert len(errors) == 1 and "appears twice" in errors[0], errors


@pytest.mark.parametrize("name", sorted(check_standard.SUBSECTIONS))
def test_no_subsection_can_end_the_notes(name):
    report = check_standard.Report()
    text = f"{ENTRY}\n\n- A.\n\n## {name.capitalize()}\n\n- B.\n"
    project = SimpleNamespace(version="0.1.0b1", report=report)
    check_standard._check_release_notes(project, text)
    assert any("would end" in e for e in report.errors), report.errors


def test_the_check_takes_the_release_notes_as_the_workflow_does(tmp_path):
    """release.yml's own command, on changelogs made of awkward lines."""
    workflow = (ROOT / "template/.github/workflows/release.yml.jinja").read_text()
    script = re.search(r"awk -v v=\"\$VERSION\" '(.*?)'", workflow, re.DOTALL)[1]
    lines = [ENTRY, "## 0.0.9 (2026-01-01)", "## 0.1.0b10 (x)", " " + ENTRY, "##", "- A.", ""]
    lines += ["<!--", "-->", "```", "### Notes", "## [0.1.0b1] (x)", f"{ENTRY}\r"]
    rng = random.Random(0)  # noqa: S311
    for _ in range(150):
        text = "".join(rng.choice(lines) + "\n" for _ in range(rng.randint(1, 10)))
        file = tmp_path / "CHANGELOG.md"
        file.write_bytes(text.encode())
        taken = subprocess.run(
            ["awk", "-v", "v=0.1.0b1", script, str(file)],
            capture_output=True,
            check=True,
        ).stdout.decode()
        found = check_standard._release_lines(text, "0.1.0b1")
        kept = text.split("\n")[found[0] : found[1]] if found else []
        ours = "\n".join(line for line in kept if not line.startswith("## 0.1.0b1 ("))
        assert ours.strip("\n") == taken.strip("\n"), text


def test_code_that_opens_a_comment_doesnt_hide_the_changelog(project):
    text = (project / "CHANGELOG.md").read_text()
    unreleased = "## Unreleased\n\n- **README**: a stray `<!--` is gone.\n\n## 0.1.0b1 ("
    (project / "CHANGELOG.md").write_text(text.replace("## 0.1.0b1 (", unreleased, 1))
    assert _errors(project) == []


@pytest.mark.parametrize("fence", ["```", "~~~~"])
def test_an_example_in_a_code_block_isnt_a_release(project, fence):
    text = (project / "CHANGELOG.md").read_text()
    example = f"\n- **Docs**: an example:\n  {fence}html\n  <h2>0.1.0b1</h2>\n  {fence}\n"
    (project / "CHANGELOG.md").write_text(text.rstrip("\n") + "\n" + example)
    errors = _errors(project)
    assert not any("a version appears twice" in e for e in errors), errors


@pytest.mark.parametrize(
    "heading",
    [
        "**2027 migration**",
        "2027 migration",
        "2026-12-28",
        "**2027.01 migration**",
        "**2027.01.15**",
        "**0.9.migration**",
        "**0.09.0 migration**",
        "**2027.1.15 migration**",
        "**2027.11.15**",
        "**1.2.0 (migration guide)**",
    ],
)
def test_a_number_in_a_heading_isnt_a_version(project, heading):
    _exceptions(project, "| 4.2 | Adopting | Stage 4. | 2099-01-01 | Jason Ward |")
    _edit(project, "CHANGELOG.md", "## 0.1.0b1 (", f"## {heading}\n\n- Notes.\n\n## 0.1.0b1 (")
    assert _errors(project) == []


@pytest.mark.parametrize(
    "again",
    [
        "0.9.0",
        "0.9.0:",
        "0.9.0.",
        "[0.9.0]",
        "v0.9.0,",
        "**0.9.0**",
        " 0.9.0",
        "V0.9.0",
        "(0.9.0)",
        "0.9.0_",
        "`0.9.0`",
    ],
)
def test_a_4_2_exception_doesnt_hide_a_reused_version(project, again):
    _exceptions(project, "| 4.2 | Adopting | Stage 4. | 2099-01-01 | Jason Ward |")
    (project / "CHANGELOG.md").write_text(f"# Changelog\n\n## 0.9.0\n\n## {again}\n")
    errors = _errors(project)
    assert any("a version appears twice" in e for e in errors), errors
    assert any("the newest entry should be" in e for e in errors), errors


@pytest.mark.parametrize(
    "line",
    [
        '## <a name="x"></a>0.9.0',
        "0.9.0\n-----",
        "## Version 0.9.0",
        "## [0.9.0](https://example.com) (2026-01-01)",
        "## 0.9.0 ##",
        "##\t0.9.0",
        "## 0\\.9.0",
        "## 0.9.0\r",
        "- a stray `<!--` marker\n\n## 0.9.0",
    ],
)
def test_a_4_2_exception_doesnt_hide_a_version_reused_in_html(project, line):
    _exceptions(project, "| 4.2 | Adopting | Stage 4. | 2099-01-01 | Jason Ward |")
    (project / "CHANGELOG.md").write_text(f"# Changelog\n\n## 0.9.0\n\n{line}\n")
    errors = _errors(project)
    assert any("a version appears twice" in e for e in errors), errors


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
    _exceptions(project, "| 7.5.1 | Temporary | Waiting. | 2099-01-01 | Jason Ward |")
    report = check_standard.run(project)
    assert not any("7.5.1" in w for w in report.warnings), report.warnings
    assert any("no scheduled run" in n for n in report.notices), report.notices


def test_every_finding_ends_with_exactly_one_rule(tmp_path):
    """Whatever is wrong, even an empty folder checked for release."""
    (tmp_path / "custom_components/x").mkdir(parents=True)
    report = check_standard.run(tmp_path, release=True)
    assert len(report.errors) > 20
    for message in report.errors + report.warnings:
        assert len(re.findall(r"\(\d+(?:\.\d+)+\)", message)) == 1, message
