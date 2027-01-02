"""Offline tests of the optional reports in maintainer/."""

from __future__ import annotations

import base64
import importlib.util
import json
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent / "maintainer"
spec = importlib.util.spec_from_file_location("reports", ROOT / "scripts" / "reports.py")
reports = importlib.util.module_from_spec(spec)
sys.modules["reports"] = reports  # dataclasses look their module up
spec.loader.exec_module(reports)

spec = importlib.util.spec_from_file_location("blog", ROOT / "scripts" / "developer_blog.py")
developer_blog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(developer_blog)

NOW = datetime(2026, 12, 7, 12, tzinfo=UTC)
CONFIG = reports.Config(
    maintainer="acme",
    repository="acme/maintainer",
    projects=[{"repo": "acme/ha-acme"}],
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


def test_project_config_is_valid():
    config = reports.Config.load(ROOT / "projects.json")
    assert config.maintainer and config.repository.endswith("/maintainer")
    assert all("/" in p["repo"] for p in config.projects)


def test_exceptions_due_soon_or_past():
    text = (
        "| Rule | Kind | Why | Expected by | Approved |\n|---|---|---|---|---|\n"
        "| 6.4 | Temporary | Library. | 2026-12-10 | Alex Example |\n"
        "| 6.5 | Temporary | Later. | 2027-06-01 | Alex Example |\n"
        "| 6.6 | Temporary | Plan. | 2026-12-01 | Alex Example |\n"
        "| 6.2.6 | Permanent | Never. | Permanent | Alex Example |\n"
    )
    due = reports.exceptions_due(text, date(2026, 12, 7))
    assert [d.split(" ")[0] for d in due] == ["6.4", "6.6"]
    assert "past" in due[1] and "due" in due[0]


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


def test_the_reports_are_off():
    workflow = (ROOT / ".github/workflows/reports.yml").read_text(encoding="utf-8")
    assert "\n  # schedule:" in workflow and "\n  schedule:" not in workflow


FEED = b"""<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>
<item><title>Changes to the update coordinator</title>
<link>https://developers.home-assistant.io/blog/2026/12/01/coordinator</link>
<pubDate>Tue, 01 Dec 2026 00:00:00 GMT</pubDate>
<content:encoded><![CDATA[<p><code>DataUpdateCoordinator</code> now</p>]]>
</content:encoded></item>
<item><title>Unrelated news</title>
<link>https://developers.home-assistant.io/blog/2026/12/02/other</link>
<pubDate>Wed, 02 Dec 2026 00:00:00 GMT</pubDate><description>Nothing here.</description></item>
<item><title>Old coordinator news</title>
<link>https://developers.home-assistant.io/blog/2025/01/01/old</link>
<pubDate>Wed, 01 Jan 2025 00:00:00 GMT</pubDate>
<description>DataUpdateCoordinator</description></item>
</channel></rss>"""


def test_blog_posts_that_name_an_import_are_found(tmp_path):
    code = tmp_path / "custom_components/acme/coordinator.py"
    code.parent.mkdir(parents=True)
    code.write_text(
        "from homeassistant.core import HomeAssistant, callback\n"
        "from homeassistant.helpers.update_coordinator import DataUpdateCoordinator\n"
    )
    names = developer_blog.imported_names(tmp_path)
    assert "DataUpdateCoordinator" in names
    assert "homeassistant.helpers.update_coordinator" in names
    assert "HomeAssistant" not in names  # too common to mean anything
    posts = developer_blog.matching_posts(
        developer_blog.read_feed(FEED), names, datetime(2026, 11, 28, tzinfo=UTC)
    )
    assert [p["title"] for p in posts] == ["Changes to the update coordinator"]
    assert posts[0]["names"] == ["DataUpdateCoordinator"]


def test_a_feed_with_a_document_type_is_refused():
    with pytest.raises(ValueError):
        developer_blog.read_feed(b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><rss/>')
