"""The check and release workflows do what 4.3.1 and 8.1 say, step by step."""

from __future__ import annotations

import os
import re
import subprocess
import textwrap
import zipfile
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent


def _load(name: str) -> dict:
    text = (ROOT / name).read_text(encoding="utf-8")
    text = re.sub(r"\{% (end)?raw %\}", "", text)
    text = text.replace("{{ _copier_conf.vcs_ref_hash }}", "0" * 40)
    return yaml.safe_load(text)


CHECK = _load(".github/workflows/check.yml")["jobs"]["check"]
RELEASE = _load("template/.github/workflows/release.yml.jinja")["jobs"]


def _step(job: dict, name: str) -> dict:
    return next(step for step in job["steps"] if step.get("name", "").startswith(name))


def _run(script: str, cwd: Path, **env: str) -> subprocess.CompletedProcess[str]:
    """Run a step's script as GitHub does."""
    return subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script],
        cwd=cwd,
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        check=False,
    )


def test_a_release_waits_for_every_check():
    assert set(RELEASE["release"]["needs"]) == {"standard", "tests", "validate", "sbom"}
    for job in ("standard", "tests", "validate"):
        assert RELEASE[job]["needs"] == "version"
    assert RELEASE["standard"]["with"]["release"] is True
    branch = "github.ref == format('refs/heads/{0}', github.event.repository.default_branch)"
    assert RELEASE["version"]["if"] == branch
    workflow = _load("template/.github/workflows/release.yml.jinja")
    assert list(workflow[True]) == ["workflow_dispatch"]  # YAML reads the key "on" as true
    assert workflow["concurrency"] == {"group": "release", "cancel-in-progress": False}
    assert RELEASE["release"]["environment"] == "release"


def test_the_release_job_has_what_its_steps_need(project):
    job = RELEASE["release"]
    assert job["permissions"] == {
        "contents": "write",
        "id-token": "write",
        "attestations": "write",
    }
    cache = project / "custom_components/acme_heater/__pycache__"
    cache.mkdir()
    (cache / "x.pyc").touch()
    result = _run(_step(job, "Zip the integration")["run"], project)
    assert result.returncode == 0, result.stderr
    with zipfile.ZipFile(project / "acme_heater.zip") as archive:
        assert archive.namelist() == ["manifest.json"]  # at the top, as HACS needs
    assert _step(job, "Attest build provenance")["with"]["subject-path"] == "*.zip"
    notes = _step(job, "Release notes")["with"]
    upload = _step(CHECK, "Release notes")["with"]
    assert notes == {"name": upload["name"], "path": "release-notes"}


@pytest.mark.parametrize("requirements", ["", "acme==1.0\n"])
def test_the_bill_of_materials_is_made_without_write_access(tmp_path, requirements):
    """Resolving packages can run their code, which mustn't reach the release job's token."""
    job = RELEASE["sbom"]
    assert "permissions" not in job  # the workflow's own: contents: read
    (tmp_path / "pip").write_text("#!/bin/sh\n")
    (tmp_path / "python").write_text(f"#!/bin/sh\nprintf '{requirements}' > \"$2\"\n")
    (tmp_path / "pip-audit").write_text('#!/bin/sh\n[ "$1" = --strict ] && touch sbom.cdx.json\n')
    for name in ("pip", "python", "pip-audit"):
        (tmp_path / name).chmod(0o755)
    (tmp_path / "requirements_ci.txt").write_text("pip-audit==2.0\n")
    output = tmp_path / "output"
    output.touch()
    env = {"RUNNER_TEMP": str(tmp_path), "GITHUB_OUTPUT": str(output)}
    path = f"{tmp_path}:{os.environ['PATH']}"
    result = _run(_step(job, "List the requirements")["run"], tmp_path, PATH=path, **env)
    assert result.returncode == 0, result.stderr
    assert (output.read_text() == "made=true\n") is bool(requirements)
    assert (tmp_path / "sbom.cdx.json").exists() is bool(requirements)


def test_the_release_job_installs_nothing():
    steps = RELEASE["release"]["steps"]
    assert not any(re.search(r"\b(pip|python|npm)\b", step.get("run", "")) for step in steps)
    download = _step(RELEASE["release"], "Download the bill")
    assert download["with"] == {"name": "sbom", "path": "sbom"}  # not over the zip
    attest = _step(RELEASE["release"], "Attest the bill")
    assert attest["with"]["subject-path"] == "sbom/sbom.cdx.json"
    assert download["if"] == attest["if"] == "needs.sbom.outputs.made == 'true'"


@pytest.mark.parametrize("listed", [False, True])
def test_the_bill_of_materials_is_attached_when_there_is_one(project, tmp_path, listed):
    (tmp_path / "gh").write_text('#!/bin/sh\necho "$@"\n')
    (tmp_path / "gh").chmod(0o755)
    if listed:
        (project / "sbom").mkdir()
        (project / "sbom/sbom.cdx.json").touch()
    env = {"VERSION": "0.2.0", "GITHUB_REPOSITORY": "o/r", "GITHUB_SHA": "abc"}
    path = f"{tmp_path}:{os.environ['PATH']}"
    script = _step(RELEASE["release"], "Create the tag")["run"]
    result = _run(script, project, PATH=path, **env)
    assert ("acme_heater.zip sbom/sbom.cdx.json --repo" in result.stdout) is listed


def test_no_workflow_has_more_access_than_it_needs():
    """Write access is given to single jobs, and no checkout leaves a token behind."""
    folders = (ROOT / ".github/workflows", ROOT / "template/.github/workflows")
    for path in (p for folder in folders for p in folder.iterdir()):
        text = path.read_text(encoding="utf-8")
        assert re.search(r"(?m)^permissions:( \{\}|\n  contents: read)\n(?!  )", text), path
        checkouts = text.count("uses: actions/checkout@")
        assert text.count("persist-credentials: false") == checkouts, path


TESTS = (ROOT / "template/.github/workflows/tests.yml.jinja").read_text(encoding="utf-8")


def test_coverage_is_gated_on_the_latest_and_the_minimum_version():
    jobs = re.findall(r"- name: (.*)\n +packages: .*\n +prerelease: .*\n +coverage: (\w+)", TESTS)
    assert [gated for _, gated in jobs] == ["true", "true", "false"]  # latest, minimum, beta


@pytest.mark.parametrize(
    ("requirements", "audit", "code"), [("", 1, 0), ("acme==1.0\n", 0, 0), ("acme==1.0\n", 1, 1)]
)
def test_a_known_vulnerability_fails_the_audit(tmp_path, requirements, audit, code):
    (tmp_path / "requirements-manifest.txt").write_text(requirements)
    (tmp_path / "pip-audit").write_text(f'#!/bin/sh\n[ "$1" = --strict ] && exit {audit}\nexit 9\n')
    (tmp_path / "pip-audit").chmod(0o755)
    step = re.search(r"Known vulnerabilities in.*\n +run: \|\n((?:          .*\n)+)", TESTS)[1]
    path = f"{tmp_path}:{os.environ['PATH']}"
    result = _run(textwrap.dedent(step), tmp_path, RUNNER_TEMP=str(tmp_path), PATH=path)
    assert result.returncode == code, result.stderr


def test_a_job_that_checks_out_can_read_the_repository():
    """A job's own permissions replace the workflow's, and a private repository needs them."""
    for folder in ("template", "maintainer", "."):
        for path in (ROOT / folder / ".github/workflows").iterdir():
            jobs = re.split(r"(?m)^  (?=\w[\w-]*:$)", path.read_text(encoding="utf-8"))
            for job in jobs[1:]:
                if "actions/checkout@" in job and "    permissions:" in job:
                    assert re.search(r"(?m)^      contents: (read|write)\b", job), path


def test_the_tests_run_daily_and_on_the_beta():
    assert re.search(r'cron: "\d+ \d+ \* \* \*"', TESTS)
    assert TESTS.count('if [ "$PRERELEASE" = "allow" ]; then pre="--pre"; fi') == 2
    assert "pip install $pre $PACKAGES" in TESTS


def test_the_release_runs_the_same_tests_as_a_pull_request():
    for name in ("tests.yml.jinja", "validate.yml"):
        text = (ROOT / "template/.github/workflows" / name).read_text(encoding="utf-8")
        assert re.search(r"(?m)^  workflow_call:", text), name
    tests = (ROOT / "template/.github/workflows/tests.yml.jinja").read_text(encoding="utf-8")
    for command in (
        r"ruff check \.",
        r"ruff format --check \.",
        r"mypy",
        r"python scripts/check_coverage\.py coverage\.json 95",
        r"pytest -q --cov=custom_components .*",
    ):
        assert re.search(rf"(?m)^\s+(- )?run: {command}$", tests), command
    # Only the run against a beta may fail without failing the workflow.
    allowed = re.findall(r"continue-on-error: (.*)", tests)
    assert allowed == ["${{ matrix.prerelease == 'allow' }}"]


@pytest.fixture
def project(tmp_path: Path) -> Path:
    folder = tmp_path / "custom_components/acme_heater"
    folder.mkdir(parents=True)
    (folder / "manifest.json").write_text('{"version": "0.2.0"}')
    for args in (
        ["init", "-q"],
        ["-c", "user.name=x", "-c", "user.email=x@x.test", "commit", "-qm", "x", "--allow-empty"],
    ):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)
    return tmp_path


@pytest.mark.parametrize(
    ("tags", "version", "passes"),
    [
        ([], "0.2.0", True),
        (["v0.1.9", "v0.2.0b3"], "0.2.0", True),
        (["v0.2.0"], "0.2.0", False),
        # Tags from before the standard count too, in whatever form.
        (["v1.4.0"], "0.2.0", False),
        (["v2024.5.1"], "0.2.0", False),
        (["v0.5.0-beta.1"], "0.2.0", False),
        (["v0.2.0-beta.1"], "0.2.0", True),
        (["v0.2.0rc1"], "0.2.0", True),
        (["v0.2.0.1"], "0.2.0", False),
        (["v0.2.0-hotfix"], "0.2.0", False),
        (["v0.9"], "0.2.0", False),
        (["v0.2"], "0.2.0", False),
        (["0.9.0"], "0.2.0", False),  # a tag from before the standard, without the v
        (["nightly", "v1"], "0.2.0", True),
        (["v0.10.0"], "0.2.0", False),
        (["v0.2.1b1"], "0.2.0", False),
        ([], "0.3.0", False),  # not the manifest's
        ([], "0.2.0-beta", False),
    ],
)
def test_only_a_newer_version_is_released(project, tags, version, passes):
    for tag in tags:
        subprocess.run(["git", "tag", tag], cwd=project, check=True)
    script = _step(RELEASE["version"], "Version matches")["run"]
    result = _run(script, project, VERSION=version)
    assert (result.returncode == 0) is passes, result.stdout + result.stderr


@pytest.mark.parametrize(("version", "beta"), [("0.2.0", False), ("0.2.0b1", True)])
def test_a_beta_is_a_pre_release_with_the_checked_notes(project, tmp_path, version, beta):
    tools = tmp_path / "bin"
    tools.mkdir()
    (tools / "gh").write_text('#!/bin/sh\necho "$@"\n')
    (tools / "gh").chmod(0o755)
    script = _step(RELEASE["release"], "Create the tag")["run"]
    result = _run(
        script,
        project,
        VERSION=version,
        GITHUB_REPOSITORY="o/r",
        GITHUB_SHA="abc",
        PATH=f"{tools}:{os.environ['PATH']}",
    )
    assert result.returncode == 0, result.stderr
    expected = (
        f"release create v{version} acme_heater.zip --repo o/r --target abc "
        f"--title {version} --notes-file release-notes/notes.md"
    )
    assert result.stdout.strip() == expected + (" --prerelease" if beta else "")


@pytest.mark.parametrize(("release", "code"), [("false", 0), ("true", 0), ("true", 1)])
def test_the_check_step_passes_its_arguments_and_result(tmp_path, release, code):
    script = tmp_path / ".standard/check/check_standard.py"
    script.parent.mkdir(parents=True)
    script.write_text(f"import sys\nprint(sys.argv[1:])\nsys.exit({code})\n")
    step = _step(CHECK, "Check")
    result = _run(step["run"], tmp_path, RELEASE=release, REPOSITORY="o/r", RUNNER_TEMP="/runner")
    assert result.returncode == code
    assert "'--repository', 'o/r'" in result.stdout
    assert ("'--release', '--notes', '/runner/notes.md'" in result.stdout) is (release == "true")


def test_the_checkouts_bring_what_the_steps_read():
    project, standard = CHECK["steps"][:2]
    assert project["with"]["fetch-depth"] == 0  # every commit, and the base branch
    assert standard["with"]["repository"] == "${{ job.workflow_repository }}"
    assert standard["with"]["ref"] == "${{ job.workflow_sha }}"
    assert RELEASE["version"]["steps"][0]["with"]["fetch-depth"] == 0  # every tag
    upload = _step(CHECK, "Release notes")
    assert upload["if"] == "inputs.release" and upload["uses"].startswith(
        "actions/upload-artifact@"
    )


def test_a_fork_isnt_compared_with_its_own_address():
    expression = _step(CHECK, "Check")["env"]["REPOSITORY"]
    assert expression == "${{ !github.event.repository.fork && github.repository || '' }}"


@pytest.mark.parametrize(("new", "passes"), [("0.2.0", True), ("0.3.0", True), ("0.1.0", False)])
def test_a_pull_request_cant_lower_the_standard_version(project, new, passes):
    step = _step(CHECK, "A pull request")
    assert step["if"] == "github.event_name == 'pull_request'"
    (project / ".standard-version").write_text("0.2.0\n")
    identity = ["-c", "user.name=x", "-c", "user.email=x@x.test"]
    subprocess.run(["git", "add", ".standard-version"], cwd=project, check=True)
    subprocess.run(["git", *identity, "commit", "-qm", "y"], cwd=project, check=True)
    subprocess.run(
        ["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=project, check=True
    )
    (project / ".standard-version").write_text(f"{new}\n")
    result = _run(step["run"], project, BASE="main")
    assert (result.returncode == 0) is passes, result.stdout
