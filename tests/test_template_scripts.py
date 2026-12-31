"""Offline tests of the template's scripts for keeping up with Home Assistant (7.3)."""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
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
    found = keeping_up.findings(tmp_path)
    assert set(found) == {
        "tests:beta",
        next(k for k in found if k.startswith("deprecation:")),
    }
    keeping_up.main(["issues", "--dir", str(tmp_path), "--dry-run"])
    out = capsys.readouterr().out
    assert out.count("gh issue create") == 2


@pytest.mark.parametrize("name", ["ha_python", "keeping_up"])
def test_scripts_run_on_the_runners_system_python(name):
    """Workflows run these with the runner's python3 (3.12) before setting up Python."""
    python = shutil.which("python3.12")
    if python is None:
        pytest.skip("no Python 3.12 here")
    subprocess.run([python, str(SCRIPTS / f"{name}.py"), "--help"], check=True, capture_output=True)
