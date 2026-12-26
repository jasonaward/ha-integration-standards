"""Offline tests of the maintainer repository's reports and check-in (7.6, 7.7)."""

from __future__ import annotations

import base64
import importlib.util
import json
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "maintainer"
spec = importlib.util.spec_from_file_location("reports", ROOT / "scripts" / "reports.py")
reports = importlib.util.module_from_spec(spec)
sys.modules["reports"] = reports  # dataclasses look their module up
spec.loader.exec_module(reports)

NOW = datetime(2026, 12, 7, 12, tzinfo=UTC)
CONFIG = reports.Config(
    maintainer="jasonaward",
    repository="jasonaward/maintainer",
    projects=[{"repo": "jasonaward/ha-acme"}],
)


class Fake:
    """A GitHub API stand-in: answers GETs by path prefix and records every write."""

    def __init__(self, routes: dict[str, object]) -> None:
        self.routes = routes
        self.writes: list[tuple[str, str, dict | None]] = []

    def __call__(self, method: str, path: str, body: dict | None = None) -> object:
        if method != "GET":
            self.writes.append((method, path, body))
            return {}
        for prefix, answer in sorted(self.routes.items(), key=lambda kv: -len(kv[0])):
            if path.startswith(prefix):
                return answer
        return []


def _when(days_ago: int) -> str:
    return (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _activity(days_ago: int) -> dict[str, object]:
    return {
        "/users/jasonaward/events/public": [
            {"repo": {"name": "jasonaward/ha-acme"}, "created_at": _when(days_ago)}
        ]
    }


def test_project_config_is_valid():
    config = reports.Config.load(ROOT / "projects.json")
    assert config.maintainer and config.repository.endswith("/maintainer")
    assert all("/" in p["repo"] for p in config.projects)


def test_exceptions_due_soon_or_past():
    text = (
        "| Rule | Kind | Why | Expected by | Approved |\n|---|---|---|---|---|\n"
        "| 6.4 | Adopting | Library. | 2026-12-10 | Jason Ward |\n"
        "| 6.5 | Temporary | Later. | 2027-06-01 | Jason Ward |\n"
        "| 6.6 | Adopting | Plan. | 2026-12-01 | Jason Ward |\n"
        "| 6.2.6 | Permanent | Never. | Permanent | Jason Ward |\n"
    )
    due = reports.exceptions_due(text, date(2026, 12, 7))
    assert [d.split(" ")[0] for d in due] == ["6.4", "6.6"]
    assert "past" in due[1] and "due" in due[0]


def test_a_recent_checkin_closes_reminders_and_notices():
    read = Fake(
        _activity(3)
        | {
            "/repos/jasonaward/ha-acme/issues": [
                {"number": 9, "body": f"x {reports.NOTICE_MARKER}"},
                {"number": 10, "body": "unrelated"},
            ]
        }
    )
    here = Fake({"/repos/jasonaward/maintainer/issues": [{"number": 4, "title": "r"}]})
    notice = Fake({})
    result = reports.checkin(read, reports.Writers(here=here, notice=notice), CONFIG, NOW)
    assert "3 day" in result
    assert here.writes == [("PATCH", "/repos/jasonaward/maintainer/issues/4", {"state": "closed"})]
    assert [w[1] for w in notice.writes] == ["/repos/jasonaward/ha-acme/issues/9"]


def test_reminders_then_a_public_notice_without_security_details():
    for days, expect_notice in ((31, False), (46, False), (61, False), (95, True)):
        read = Fake(_activity(days))
        here, notice = Fake({}), Fake({})
        reports.checkin(read, reports.Writers(here=here, notice=notice), CONFIG, NOW)
        created = [w for w in here.writes if w[0] == "POST"]
        assert created and created[0][2]["assignees"] == ["jasonaward"], days
        assert bool(notice.writes) == expect_notice, days
    body = notice.writes[0][2]["body"]
    assert "may not be maintained" in body and "GHSA" not in body


def test_at_180_days_the_notice_names_public_advisories():
    read = Fake(
        _activity(185)
        | {
            "/repos/jasonaward/ha-acme/dependabot/alerts": [
                {"security_advisory": {"ghsa_id": "GHSA-aaaa-bbbb-cccc"}}
            ]
        }
    )
    notice = Fake({})
    reports.checkin(read, reports.Writers(here=Fake({}), notice=notice), CONFIG, NOW)
    assert "GHSA-aaaa-bbbb-cccc" in notice.writes[0][2]["body"]


def test_a_report_closed_by_the_maintainer_is_a_checkin():
    read = Fake(
        {
            "/repos/jasonaward/maintainer/issues": [
                {"closed_by": {"login": "github-actions[bot]"}, "closed_at": _when(1)},
                {"closed_by": {"login": "jasonaward"}, "closed_at": _when(5)},
            ]
        }
    )
    assert reports.last_checkin(read, CONFIG) == NOW - timedelta(days=5)


def test_settings_drift_is_reported():
    read = Fake(
        {
            "/repos/r/collaborators": [{"login": "stranger"}],
            "/repos/r/keys": [],
            "/repos/r/hooks": [{"id": 1, "config": {}}],
            "/repos/r/branches/main/protection": {
                "allow_force_pushes": {"enabled": True},
                "required_signatures": {"enabled": False},
                "required_status_checks": {"contexts": ["pytest"]},
                "required_conversation_resolution": {"enabled": True},
            },
            "/repos/r/environments": {"environments": [{"name": "release"}]},
            "/repos/r/private-vulnerability-reporting": {"enabled": False},
        }
    )
    drift = reports.settings_drift(read, "r", {})
    for fragment in (
        "collaborator: stranger",
        "webhook: 1",
        "force pushes",
        "signed commits",
        "approval",
        "private vulnerability reporting is off",
    ):
        assert any(fragment in d for d in drift), (fragment, drift)


def test_weekly_and_security_sections_read_everything():
    content = base64.b64encode(json.dumps({"homeassistant": "2025.6.0"}).encode()).decode()
    read = Fake(
        {
            "/repos/r/actions/workflows/tests.yml/runs": {
                "workflow_runs": [
                    {
                        "id": 5,
                        "conclusion": "success",
                        "created_at": _when(1),
                        "html_url": "https://x.example/run",
                    }
                ]
            },
            "/repos/r/contents/hacs.json": {"content": content},
            "/repos/r/pulls": [
                {"user": {"login": "dependabot[bot]"}, "title": "Bump x", "html_url": "u"}
            ],
            "/repos/r/actions/runs/5/jobs": {
                "jobs": [{"name": "dependencies", "conclusion": "failure", "html_url": "j"}]
            },
            "/repos/r/dependabot/alerts": [
                {"security_advisory": {"ghsa_id": "GHSA-1"}, "html_url": "a"}
            ],
            "/repos/r/commits": [
                {"sha": "abcdef12", "html_url": "c", "commit": {"message": "m", "verification": {}}}
            ],
        }
    )
    weekly = reports.weekly_section(read, {"repo": "r"}, NOW)
    assert "success" in weekly and "1 pull request(s) waiting" in weekly
    assert "over 12 months" in weekly
    pypi = Fake({"https://pypi.org/pypi/lib/json": {"releases": {"0.1.0": [], "0.0.9": []}}})
    read.routes["/repos/r/tags"] = [{"name": "v0.1.0"}]
    security = reports.security_section(
        read, {"repo": "r", "pypi": "lib"}, NOW, pypi, lambda repo: "verified"
    )
    for fragment in ("GHSA-1", "Dependency audit", "Unsigned commit", "0.0.9", "verified"):
        assert fragment in security, (fragment, security)


def test_the_token_never_leaves_githubs_api(monkeypatch):
    seen = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b"{}"

    def urlopen(request, timeout):
        seen.append((request.full_url, request.headers.get("Authorization")))
        return Response()

    monkeypatch.setattr(reports.urllib.request, "urlopen", urlopen)
    fetch = reports.http("secret")
    fetch("GET", "/repos/r", None)
    fetch("GET", "https://api.scorecard.dev/projects/github.com/r", None)
    assert seen[0][1] == "Bearer secret"
    assert seen[1][1] is None


def test_expiring_and_unset_tokens_are_reported(monkeypatch):
    now = datetime(2027, 1, 1, tzinfo=UTC)
    monkeypatch.setenv("READ_TOKEN_EXPIRES", "2027-01-20")
    monkeypatch.setenv("NOTICE_TOKEN_EXPIRES", "2027-06-01")
    assert reports.token_warning(now) == "- **Token**: READ_TOKEN expires in 19 days\n"
    monkeypatch.delenv("NOTICE_TOKEN_EXPIRES")
    assert "set the NOTICE_TOKEN_EXPIRES variable" in reports.token_warning(now)
