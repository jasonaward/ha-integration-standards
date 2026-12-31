"""The standard agrees with itself: its rules, references, examples, check and changelog."""

from __future__ import annotations

import ast
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "check"))
import check_standard  # noqa: E402

STANDARD = (ROOT / "STANDARD.md").read_text(encoding="utf-8")
CHANGELOG = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
HOW = {"check", "tests", "audit", "maintainer", "standard", "rules"}
# What a project has to do about an Action needed bullet (8.3).
ACTIONS = {"template", "code", "settings"}
# Earlier versions' changelog sections, so a new entry never lands in one by accident. To
# correct one that isn't tagged (8.2), update its hash with it.
PUBLISHED = {"0.1.0": "8e98f82f7fb9ee8cccd033bce71fa7f50c6da7aa125b783442958b8545a3975e"}
# Numbers that look like rules and aren't.
NOT_RULES = re.compile(
    # A quantity: "2.8 seconds", "1.5 MB", "3.5%".
    r"\d+\.\d+\s?(?:%|°|[kMGT]i?B\b|ms\b|(?:milli)?seconds?|minutes?|hours?|days?|times)|"
    r"(?:Semantic Versioning|Covenant|License,? Version|License|Version|Python|HACS|CycloneDX|"
    r"v|==|>=|~=|<)\s?\d+(?:\.\d+)+",
)


def _rules_table() -> dict[str, tuple[str, set[str]]]:
    rows = re.findall(
        r"(?m)^\| (\d[\d.]*) \| (\w+) \| ([^|]+) \| [^|]+ \|$",
        (ROOT / "RULES.md").read_text(encoding="utf-8"),
    )
    assert len({r[0] for r in rows}) == len(rows), "a rule is listed twice"
    return {rule: (level, set(how.split(", "))) for rule, level, how in rows}


def _rule_texts() -> dict[str, str]:
    """Each rule's own text, without the rules listed under it."""
    texts: dict[str, str] = {}
    section = rule = ""
    for line in STANDARD.splitlines():
        if heading := re.match(r"#{2,3} (\d+(?:\.\d+)?)\.? ", line):
            section = rule = heading[1]
            texts[rule] = ""
        elif (item := re.match(r"(\d+)\. (.*)", line)) and section:
            rule = f"{section}.{item[1]}"
            texts[rule] = item[2]
        elif rule:
            texts[rule] += " " + line.strip()
    return texts


def _tracked(*suffixes: str) -> list[Path]:
    names = subprocess.run(
        ["git", "ls-files", "-co", "--exclude-standard"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    return [ROOT / n for n in names if n.endswith(suffixes) and (ROOT / n).is_file()]


def _findings() -> list[tuple[str, str]]:
    """(error or warn, rule) for each finding the check can report, where it's a constant."""
    found = []
    tree = ast.parse((ROOT / "check/check_standard.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in ("error", "warn")
            and len(node.args) == 3
            and isinstance(node.args[2], ast.Constant)
        ):
            found.append((node.func.attr, node.args[2].value))
    return found


# --- The rules and their labels ------------------------------------------------------


def test_every_rule_is_listed_once():
    """A renumbering shows here, so projects' exceptions are reviewed with it (8.4)."""
    listed = set(_rules_table())
    # 8.1 and 8.2 describe this repository, not a project.
    found = check_standard.standard_rules() - {"8.1", "8.2"}
    assert listed == found, f"add {sorted(found - listed)}, remove {sorted(listed - found)}"


def test_labels_are_known_and_levels_match_the_text():
    texts = _rule_texts()
    for rule, (level, how) in _rules_table().items():
        assert how <= HOW, (rule, how)
        body = re.sub(r"^\*\*[^*]+\*\*:?\s*", "", texts[rule].strip())
        should = body.startswith("_Should_") or any(
            "Every rule in this subsection is a _should_" in texts[of]
            for of in (rule, rule.rpartition(".")[0])
            if of in texts
        )
        assert level == ("should" if should else "must"), rule
        has_children = any(r.startswith(rule + ".") for r in texts)
        assert ("rules" not in how) or (how == {"rules"} and has_children), rule


def test_the_check_reports_on_the_rules_labeled_check():
    findings = {rule for _, rule in _findings()}
    for required in (
        "EXPECTED_FILES",
        "REQUIRED_FILES",
        "REQUIRED_WORKFLOWS",
        "INTEGRATION_FILES",
    ):
        findings |= set(getattr(check_standard, required).values())
    findings |= {"5.2", "5.5", "5.6", "5.7", "5.8"}  # reported by a variable
    labeled = check_standard.checked_rules()
    children = {r for r in labeled if any(f.startswith(r + ".") for f in findings)}
    assert findings - labeled == set(), "label these check"
    assert labeled - findings - children == set(), "nothing in the check reports these"


def test_a_should_rule_is_never_an_error():
    table = _rules_table()
    required = {
        rule
        for name in ("REQUIRED_FILES", "REQUIRED_WORKFLOWS", "INTEGRATION_FILES")
        for rule in getattr(check_standard, name).values()
    }
    errors = {rule for kind, rule in _findings() if kind == "error"} | required
    assert not [rule for rule in errors if table[rule][0] == "should"]


def test_no_rule_names_an_owner_or_author():
    """Only the standard's own address names its owner, so anyone can use the rest."""
    for path in _tracked(".md", ".jinja", ".yml", ".py", ".json", ".sh"):
        name = path.relative_to(ROOT).as_posix()
        if name.startswith("tests/") or name in ("CHANGELOG.md", ".github/CODEOWNERS"):
            continue
        text = path.read_text(encoding="utf-8").replace("jasonaward/ha-integration-standards", "")
        text = text.replace("[@jasonaward](https://github.com/jasonaward)", "")
        assert not re.search(r"jasonaward|Jason\s+Ward", text), name


# --- References ----------------------------------------------------------------------


def test_references_name_rules_that_exist():
    known = check_standard.standard_rules() | {str(n) for n in range(1, 10)}
    wrong = []
    for path in _tracked(".md", ".jinja", ".yml", ".py", ".sh", ".toml"):
        name = path.relative_to(ROOT).as_posix()
        if name in ("CHANGELOG.md", "RULES.md") or name.startswith("tests/"):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            text = NOT_RULES.sub("", re.sub(r"https?://\S+", "", line))
            refs = [
                r
                for group in re.findall(r"\(([^()]*)\)", text)
                if re.fullmatch(
                    r"(?:(?:section |sections |standard |to |and |or |,|;|\s)*[\d.]+)+", group
                )
                for r in re.findall(r"\d[\d.]*\d|\d", group)
            ]
            refs += re.findall(r"(?:sections?|standard's|standard) (\d\.\d+(?:\.\d+)?)\b", text)
            if name == "STANDARD.md":
                prose = re.sub(r"`[^`]*`", "", text)
                refs += re.findall(
                    r"(?<![\d.=/@])([1-9]\.\d{1,2}(?:\.\d{1,2})?)(?![\d.]*\d)", prose
                )
            refs = [r for r in refs if "." in r]
            wrong += [f"{name}:{number}: {r}" for r in refs if r not in known]
    assert not wrong, wrong


@pytest.mark.parametrize("path", _tracked(".md"), ids=lambda p: p.relative_to(ROOT).as_posix())
def test_numbered_lists_run_in_order(path):
    last: dict[int, int] = {}
    fenced = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        if fenced or not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        if line.startswith("#") or (indent == 0 and not re.match(r"\d+\. ", line)):
            last = {}
        elif item := re.match(r"\s*(\d+)\. ", line):
            last = {i: n for i, n in last.items() if i <= indent}
            assert int(item[1]) in (1, last.get(indent, 0) + 1), f"{path.name}:{number}: {line}"
            last[indent] = int(item[1])


def test_links_to_files_here_work():
    broken = []
    for path in _tracked(".md"):
        if path.is_relative_to(ROOT / "template"):
            continue
        for target in re.findall(
            r"\]\((?!https?:|#|mailto:)([^)#\s]+)", path.read_text(encoding="utf-8")
        ):
            inside = path.name != "STANDARD.md"  # its standard text links a project's files
            if inside and "<" not in target and not (path.parent / target).exists():
                broken.append(f"{path.name}: {target}")
    assert not broken, broken


# --- Examples and the changelog ------------------------------------------------------


def test_the_exceptions_example_is_valid(tmp_path):
    example = re.search(r"(?s)```markdown\n(\s*\| Rule \| Kind.*?)```", STANDARD)[1]
    (tmp_path / "docs").mkdir()
    lines = [line.strip() for line in example.splitlines()]
    (tmp_path / "docs/exceptions.md").write_text("\n".join(lines))
    project = check_standard.Project(root=tmp_path, report=check_standard.Report())
    rows = check_standard.exception_rows(project)
    assert rows and not [row for row in rows if "error" in row], rows
    table = _rules_table()
    for row in rows:
        assert table[row["rule"]][0] == "must", row
        assert not any(
            check_standard._covers(n, row["rule"]) for n in check_standard.NEVER_EXCEPTED
        )


def _section(version: str) -> str:
    return re.search(rf"(?ms)^## {re.escape(version)} .*?(?=^## |\Z)", CHANGELOG)[0].strip()


def test_published_changelog_sections_dont_change():
    for version, expected in PUBLISHED.items():
        assert hashlib.sha256(_section(version).encode()).hexdigest() == expected, version


def test_the_newest_changelog_section_is_this_version():
    newest = re.search(r"(?m)^## (\d\S*)", CHANGELOG)[1]
    assert newest == check_standard.standard_version()


def test_action_needed_bullets_say_which_rules_and_what_kind():
    """8.3: each names its rules and whether it's the template, code or settings."""
    bullets = re.split(r"(?m)^- ", _section(check_standard.standard_version()))[1:]
    actions = [b for b in bullets if b.startswith("**Action needed:**")]
    assert bullets[: len(actions)] == actions, "Action needed comes first"
    known = check_standard.standard_rules()
    for bullet in actions:
        label = re.match(r"\*\*Action needed:\*\* \((\w+): ([\d., ]+)\)", " ".join(bullet.split()))
        assert label and label[1] in ACTIONS, bullet[:80]
        assert set(label[2].split(", ")) <= known, bullet[:80]
