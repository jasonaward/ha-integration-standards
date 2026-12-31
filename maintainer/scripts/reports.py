"""The weekly report and the security report across a maintainer's projects.

Runs in the maintainer's private repository, from .github/workflows/reports.yml, which
is off until it's wanted (see ../README.md):

- ``weekly``: one issue, assigned to the maintainer, on how each project is keeping up.
- ``security``: one private issue on alerts, advisories, settings and releases.

It reads the projects with READ_TOKEN (read-only) and writes issues here with
GITHUB_TOKEN. It never changes a project. Standard library only.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

API = "https://api.github.com"
DUE_SOON_DAYS = 14


# ----------------------------------------------------------------------------- API

Fetch = Callable[[str, str, dict | None], object]


def http(token: str) -> Fetch:
    """A GitHub REST client: fetch(method, path, body) -> parsed JSON (None if 404)."""

    def fetch(method: str, path: str, body: dict | None = None) -> object:
        url = path if path.startswith("https://") else API + path
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "maintainer-reports"}
        if url.startswith(API + "/") and token:
            # The token goes to GitHub's API only, never to another host.
            headers["Authorization"] = f"Bearer {token}"
            headers["X-GitHub-Api-Version"] = "2022-11-28"
        request = urllib.request.Request(  # noqa: S310 (GitHub's API or a fixed host)
            url,
            method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers=headers,
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
                data = response.read()
                return json.loads(data) if data else {}
        except urllib.error.HTTPError as err:
            if err.code in (403, 404):
                return None
            raise

    return fetch


@dataclass
class Config:
    maintainer: str
    repository: str  # this private repository, owner/name
    projects: list[dict]
    expected: dict = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path) -> Config:
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            maintainer=data["maintainer"],
            repository=data["repository"],
            projects=data["projects"],
            expected=data.get("expected", {}),
        )


# -------------------------------------------------------------------------- weekly


def exceptions_due(text: str, today: date) -> list[str]:
    """Exceptions (8.4) expected within DUE_SOON_DAYS, or already past."""
    due = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 5 or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", cells[3]):
            continue
        expected = date.fromisoformat(cells[3])
        if expected <= today + timedelta(days=DUE_SOON_DAYS):
            state = "past" if expected < today else "due"
            due.append(f"{cells[0]} ({cells[1]}) {state} {cells[3]}: {cells[2]}")
    return due


def _content(read: Fetch, repo: str, path: str) -> str | None:
    data = read("GET", f"/repos/{repo}/contents/{urllib.parse.quote(path)}", None)
    if not isinstance(data, dict) or "content" not in data:
        return None
    return base64.b64decode(data["content"]).decode("utf-8", errors="replace")


def weekly_section(read: Fetch, project: dict, now: datetime) -> str:
    repo = project["repo"]
    lines = [f"## [{repo}](https://github.com/{repo})", ""]
    runs = read(
        "GET", f"/repos/{repo}/actions/workflows/tests.yml/runs?branch=main&per_page=1", None
    )
    run = (runs or {}).get("workflow_runs", [None])[0] if isinstance(runs, dict) else None
    if run:
        lines.append(
            f"- **Tests**: {run.get('conclusion') or run.get('status')} "
            f"({run['created_at'][:10]}, [run]({run['html_url']}))"
        )
    else:
        lines.append("- **Tests**: no runs found")
    issues = read("GET", f"/repos/{repo}/issues?labels=keeping-up&state=open&per_page=100", None)
    for issue in issues or []:
        lines.append(f"- **Keeping up**: [{issue['title']}]({issue['html_url']})")
    pulls = read("GET", f"/repos/{repo}/pulls?state=open&per_page=100", None) or []
    waiting = [p for p in pulls if p["user"]["login"] == "dependabot[bot]"]
    if waiting:
        lines.append(f"- **Dependabot**: {len(waiting)} pull request(s) waiting")
        lines += [f"  - [{p['title']}]({p['html_url']})" for p in waiting]
    exceptions = _content(read, repo, "docs/exceptions.md")
    for item in exceptions_due(exceptions or "", now.date()):
        lines.append(f"- **Exception**: {item}")
    hacs = _content(read, repo, "hacs.json")
    if hacs:
        minimum = json.loads(hacs).get("homeassistant", "")
        match = re.match(r"(\d{4})\.(\d+)", minimum)
        if match:
            months = (now.year - int(match[1])) * 12 + now.month - int(match[2])
            flag = " (over 12 months: review it, 2.7)" if months > 12 else ""
            lines.append(f"- **Minimum Home Assistant**: {minimum}, {months} months old{flag}")
    score = read("GET", f"https://api.scorecard.dev/projects/github.com/{repo}", None)
    if isinstance(score, dict) and "score" in score:
        low = [c["name"] for c in score.get("checks", []) if 0 <= c.get("score", 10) < 10]
        lines.append(
            f"- **Scorecard**: {score['score']}" + (f"; below 10: {', '.join(low)}" if low else "")
        )
    since = (now - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    commits = read("GET", f"/repos/{repo}/commits?path=.github/workflows&since={since}", None)
    for commit in commits or []:
        title = commit["commit"]["message"].splitlines()[0]
        lines.append(f"- **Workflow change**: [{title}]({commit['html_url']})")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------------ security


def settings_drift(read: Fetch, repo: str, expected: dict) -> list[str]:
    """Settings that differ from what the standard expects (6.2.3)."""
    found = []
    for path, label in (
        ("collaborators", "collaborator"),
        ("keys", "deploy key"),
        ("hooks", "webhook"),
    ):
        items = read("GET", f"/repos/{repo}/{path}?per_page=100", None)
        if items is None:
            found.append(f"couldn't read {path} (does the read token have Administration?)")
            continue
        allowed = set(expected.get(path, []))
        for item in items:
            name = item.get("login") or item.get("title") or str(item.get("id"))
            if name not in allowed:
                found.append(f"unexpected {label}: {name}")
    protection = read("GET", f"/repos/{repo}/branches/main/protection", None)
    if not isinstance(protection, dict):
        found.append("main has no branch protection, or it couldn't be read")
    else:
        if (protection.get("allow_force_pushes") or {}).get("enabled"):
            found.append("force pushes to main are allowed")
        if (protection.get("allow_deletions") or {}).get("enabled"):
            found.append("main can be deleted")
        if not (protection.get("required_signatures") or {}).get("enabled"):
            found.append("signed commits aren't required on main")
        if not (protection.get("required_conversation_resolution") or {}).get("enabled"):
            found.append("conversation resolution isn't required on main")
        if not protection.get("required_status_checks"):
            found.append("main has no required checks")
    environments = read("GET", f"/repos/{repo}/environments", None)
    if not isinstance(environments, dict):
        environments = {}
    names = {e["name"]: e for e in environments.get("environments", [])}
    for name in expected.get("environments", ["release"]):
        rules = (names.get(name) or {}).get("protection_rules", [])
        if name not in names:
            found.append(f"no '{name}' environment")
        elif not any(r.get("type") == "required_reviewers" for r in rules):
            found.append(f"the '{name}' environment doesn't require the maintainer's approval")
    reporting = read("GET", f"/repos/{repo}/private-vulnerability-reporting", None)
    if isinstance(reporting, dict) and not reporting.get("enabled"):
        found.append("private vulnerability reporting is off")
    return found


def unsigned_commits(read: Fetch, repo: str, now: datetime) -> list[str]:
    since = (now - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    commits = read("GET", f"/repos/{repo}/commits?sha=main&since={since}&per_page=100", None)
    return [
        f"[{c['sha'][:7]}]({c['html_url']})"
        for c in commits or []
        if not c["commit"].get("verification", {}).get("verified")
    ]


def pypi_without_tags(project: dict, tags: set[str], pypi: Fetch) -> list[str]:
    name = project.get("pypi")
    if not name:
        return []
    data = pypi("GET", f"https://pypi.org/pypi/{name}/json", None)
    if not isinstance(data, dict):
        return [f"couldn't read PyPI for {name}"]
    return [
        f"{name} {v} is on PyPI with no tag v{v}" for v in data["releases"] if f"v{v}" not in tags
    ]


def verify_release(repo: str, token: str) -> str:
    """Verify the latest release's assets against their attestations, with gh."""
    with tempfile.TemporaryDirectory() as directory:
        env = dict(os.environ, GH_TOKEN=token)
        try:
            subprocess.run(
                ["gh", "release", "download", "--repo", repo, "--dir", directory],
                check=True,
                capture_output=True,
                env=env,
                timeout=300,
            )
        except subprocess.CalledProcessError:
            return "no release to verify"
        failed = []
        for asset in sorted(Path(directory).iterdir()):
            result = subprocess.run(
                ["gh", "attestation", "verify", str(asset), "--repo", repo],
                capture_output=True,
                env=env,
                timeout=300,
            )
            if result.returncode != 0:
                failed.append(asset.name)
        return f"attestation failed for {', '.join(failed)}" if failed else "verified"


def security_section(
    read: Fetch, project: dict, now: datetime, pypi: Fetch, verify: Callable[[str], str]
) -> str:
    repo = project["repo"]
    lines = [f"## [{repo}](https://github.com/{repo})", ""]
    for path, label in (
        ("dependabot/alerts?state=open&per_page=100", "Dependabot alert"),
        ("code-scanning/alerts?state=open&per_page=100", "Code scanning alert"),
        ("secret-scanning/alerts?state=open&per_page=100", "Secret scanning alert"),
    ):
        alerts = read("GET", f"/repos/{repo}/{path}", None)
        if alerts is None:
            lines.append(f"- **{label}s**: couldn't be read")
            continue
        for alert in alerts:
            advisory = alert.get("security_advisory") or {}
            rule = alert.get("rule") or {}
            what = advisory.get("ghsa_id") or rule.get("id") or alert.get("secret_type", "")
            lines.append(f"- **{label}**: [{what}]({alert['html_url']})")
    for state in ("triage", "draft"):
        advisories = read("GET", f"/repos/{repo}/security-advisories?state={state}", None)
        for advisory in advisories or []:
            lines.append(
                f"- **Advisory ({state})**: [{advisory['summary']}]({advisory['html_url']})"
            )
    runs = read(
        "GET", f"/repos/{repo}/actions/workflows/tests.yml/runs?branch=main&per_page=1", None
    )
    run = (runs or {}).get("workflow_runs", [None])[0] if isinstance(runs, dict) else None
    if run:
        jobs = read("GET", f"/repos/{repo}/actions/runs/{run['id']}/jobs", None) or {}
        for job in jobs.get("jobs", []):
            if job["name"] == "dependencies" and job.get("conclusion") == "failure":
                lines.append(f"- **Dependency audit**: failing ([job]({job['html_url']}))")
    for item in settings_drift(read, repo, project.get("expected", {})):
        lines.append(f"- **Setting**: {item}")
    for item in unsigned_commits(read, repo, now):
        lines.append(f"- **Unsigned commit on main**: {item}")
    tags = {t["name"] for t in read("GET", f"/repos/{repo}/tags?per_page=100", None) or []}
    for item in pypi_without_tags(project, tags, pypi):
        lines.append(f"- **PyPI**: {item}")
    lines.append(f"- **Latest release**: {verify(repo)}")
    if len(lines) == 3:
        lines.append("- Nothing found.")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------- main


def post_report(write: Fetch, config: Config, kind: str, body: str, now: datetime) -> None:
    here = config.repository
    title = f"{kind}, {now.date().isoformat()}"
    old = write("GET", f"/repos/{here}/issues?state=open&labels=report&per_page=30", None) or []
    for issue in old:
        if issue["title"].startswith(kind + ","):
            write(
                "PATCH",
                f"/repos/{here}/issues/{issue['number']}",
                {"state": "closed", "state_reason": "not_planned"},
            )
    write(
        "POST",
        f"/repos/{here}/issues",
        {"title": title, "body": body, "labels": ["report"], "assignees": [config.maintainer]},
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("step", choices=["weekly", "security"])
    parser.add_argument("--config", default="projects.json")
    args = parser.parse_args(argv)
    config = Config.load(Path(args.config))
    now = datetime.now(UTC)
    read = http(os.environ["READ_TOKEN"])
    here = http(os.environ["GITHUB_TOKEN"])
    if args.step == "weekly":
        body = "Weekly report.\n\n"
        body += "\n".join(weekly_section(read, p, now) for p in config.projects)
        post_report(here, config, "Weekly report", body, now)
    else:
        pypi = http("")
        token = os.environ["READ_TOKEN"]
        body = "Security report. Private: nothing here is copied anywhere public.\n\n"
        body += "\n".join(
            security_section(read, p, now, pypi, lambda repo: verify_release(repo, token))
            for p in config.projects
        )
        post_report(here, config, "Security report", body, now)
    return 0


if __name__ == "__main__":
    sys.exit(main())
