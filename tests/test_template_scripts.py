"""Offline tests of the template's scripts for keeping up with Home Assistant (7.5)."""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "template" / "scripts"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ha_python = _load("ha_python")
keeping_up = _load("keeping_up")

PYPI = {
    "info": {"version": "2026.12.1", "requires_python": ">=3.14.2"},
    "releases": {
        "2026.12.1": [{"requires_python": ">=3.14.2"}],
        "2027.1.0b2": [{"requires_python": ">=3.15.0"}],
        "2027.1.0b10": [{"requires_python": ">=3.15.0"}],
        "2027.2.0.dev0": [{"requires_python": ">=3.15.0"}],
        "2026.3.1": [{"requires_python": ">=3.14.2"}],
    },
}


def test_ha_python_follows_the_release_a_job_installs():
    assert ha_python.target("pytest-homeassistant -r x", False, PYPI) == "2026.12.1"
    assert ha_python.target("pytest-homeassistant -r x", True, PYPI) == "2027.1.0b10"
    pinned = "homeassistant==2026.3.1 pytest-homeassistant-custom-component>=0.13"
    assert ha_python.target(pinned, True, PYPI) == "2026.3.1"
    assert ha_python.target("pytest-homeassistant==2026.3.1", False, PYPI) == "2026.3.1"
    extra = "pytest-homeassistant[bluetooth]"
    assert ha_python.target(f"{extra}==2026.3.1 -r x", False, PYPI) == "2026.3.1"
    assert ha_python.target(f"{extra} -r x", False, PYPI) == "2026.12.1"
    assert ha_python.lowest_python(">=3.15.0") == (3, 15)
    with pytest.raises(ValueError):
        ha_python.lowest_python("")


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
    names = keeping_up.imported_names(tmp_path)
    assert "DataUpdateCoordinator" in names
    assert "homeassistant.helpers.update_coordinator" in names
    assert "HomeAssistant" not in names  # too common to mean anything
    posts = keeping_up.matching_posts(
        keeping_up.read_feed(FEED), names, datetime(2026, 11, 28, tzinfo=UTC)
    )
    assert [p["title"] for p in posts] == ["Changes to the update coordinator"]
    assert posts[0]["names"] == ["DataUpdateCoordinator"]


def test_a_feed_with_a_document_type_is_refused():
    with pytest.raises(ValueError):
        keeping_up.read_feed(b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><rss/>')


def test_findings_become_one_issue_each(tmp_path, capsys):
    probe = {
        "name": "beta",
        "outcome": "failure",
        "home_assistant": "2027.1.0b1",
        "python": "3.14",
        "deprecations": ["X was used from acme, which will be removed in 2027.7"],
    }
    (tmp_path / "probe-beta.json").write_text(json.dumps(probe))
    ok = dict(probe, name="latest", outcome="success", deprecations=probe["deprecations"])
    (tmp_path / "probe-latest.json").write_text(json.dumps(ok))
    (tmp_path / "blog.json").write_text(
        json.dumps(
            [
                {
                    "title": "T\n$(rm -rf /)",
                    "link": "https://x.example/p",
                    "date": "d",
                    "names": ["DataUpdateCoordinator"],
                }
            ]
        )
    )
    found = keeping_up.findings(tmp_path)
    assert set(found) == {
        "tests:beta",
        next(k for k in found if k.startswith("deprecation:")),
        "blog:https://x.example/p",
    }
    assert "\n" not in found["blog:https://x.example/p"]["title"]
    keeping_up.main(["issues", "--dir", str(tmp_path), "--dry-run"])
    out = capsys.readouterr().out
    assert out.count("gh issue create") == 3


@pytest.mark.parametrize("name", ["ha_python", "keeping_up"])
def test_scripts_run_on_the_runners_system_python(name):
    """Workflows run these with the runner's python3 (3.12) before setting up Python."""
    python = shutil.which("python3.12")
    if python is None:
        pytest.skip("no Python 3.12 here")
    subprocess.run([python, str(SCRIPTS / f"{name}.py"), "--help"], check=True, capture_output=True)
