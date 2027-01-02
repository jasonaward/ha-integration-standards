"""The workbench scripts: every commit is pushed, secrets are refused, restores work."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

WORKBENCH = Path(__file__).resolve().parent.parent / "workbench"

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="needs git")


def _git(cwd: Path, *args: str, env: dict[str, str] | None = None) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True
    ).stdout


@pytest.fixture
def env(tmp_path: Path) -> dict[str, str]:
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    return {
        **os.environ,
        "WORKBENCH_URL": str(remote),
        "HOME": str(tmp_path),
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
        "GIT_CONFIG_GLOBAL": str(tmp_path / "gitconfig"),
    }


@pytest.fixture
def project(tmp_path: Path, env: dict[str, str]) -> Path:
    path = tmp_path / "ha-acme-heater"
    path.mkdir()
    _git(path, "init", "-q", "-b", "main", env=env)
    (path / "README.md").write_text("# Acme Heater\n")
    _git(path, "add", "README.md", env=env)
    _git(path, "commit", "-q", "-m", "First", env=env)
    _git(path, "branch", "wip", env=env)
    return path


def _setup(project: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["sh", str(WORKBENCH / "scripts/setup.sh"), str(project)],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )


def _remote_branches(env: dict[str, str]) -> dict[str, str]:
    out = subprocess.run(
        ["git", "ls-remote", "--heads", env["WORKBENCH_URL"]],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return {
        ref.removeprefix("refs/heads/"): sha
        for sha, ref in (line.split() for line in out.splitlines())
    }


def test_setup_pushes_every_branch(project: Path, env: dict[str, str]) -> None:
    _setup(project, env)
    assert set(_remote_branches(env)) == {"ha-acme-heater/main", "ha-acme-heater/wip"}


def test_every_commit_is_pushed(project: Path, env: dict[str, str]) -> None:
    _setup(project, env)
    (project / "CHANGELOG.md").write_text("# Changelog\n")
    _git(project, "add", "CHANGELOG.md", env=env)
    _git(project, "commit", "-q", "-m", "Second", env=env)
    head = _git(project, "rev-parse", "HEAD", env=env).strip()
    assert _remote_branches(env)["ha-acme-heater/main"] == head


@pytest.mark.parametrize(
    "name", [".env", "config/secrets.yaml", "id_ed25519", "private-identifiers.txt"]
)
def test_secrets_are_refused(project: Path, env: dict[str, str], name: str) -> None:
    _setup(project, env)
    (project / name).parent.mkdir(parents=True, exist_ok=True)
    (project / name).write_text("x\n")
    _git(project, "add", name, env=env)
    result = subprocess.run(
        ["git", "commit", "-q", "-m", "Oops"], cwd=project, env=env, capture_output=True, text=True
    )
    assert result.returncode != 0
    assert "refusing to commit" in result.stderr


def test_setup_refuses_the_workbench_itself(tmp_path: Path, env: dict[str, str]) -> None:
    copy = tmp_path / "workbench"
    shutil.copytree(WORKBENCH, copy)
    _git(copy, "init", "-q", env=env)
    result = subprocess.run(
        ["sh", str(copy / "scripts/setup.sh"), str(copy)], env=env, capture_output=True, text=True
    )
    assert result.returncode != 0
    assert "the workbench itself" in result.stderr


def test_restore_brings_back_every_branch(
    tmp_path: Path, project: Path, env: dict[str, str]
) -> None:
    _setup(project, env)
    restored = tmp_path / "restored"
    subprocess.run(
        ["sh", str(WORKBENCH / "scripts/restore.sh"), "ha-acme-heater", "main", str(restored)],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    branches = _git(restored, "for-each-ref", "--format=%(refname:short)", "refs/heads", env=env)
    assert set(branches.split()) == {"main", "wip"}
    assert _git(restored, "config", "workbench.project", env=env).strip() == "ha-acme-heater"
    for hook in ("pre-commit", "post-commit", "post-rewrite", "post-merge"):
        assert (restored / ".git/hooks" / hook).exists(), hook
    # No upstream, so nothing pushes anywhere the hooks don't send it.
    upstream = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "main@{upstream}"],
        cwd=restored,
        env=env,
        capture_output=True,
        text=True,
    )
    assert upstream.returncode != 0


def _commit(project: Path, env: dict[str, str], name: str, text: str, *args: str):
    (project / name).write_text(text)
    _git(project, "add", name, env=env)
    return subprocess.run(
        ["git", "commit", "-q", "-m", f"Add {name}", *args],
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
    )


def _head(project: Path, env: dict[str, str]) -> str:
    return _git(project, "rev-parse", "HEAD", env=env).strip()


def test_amend_and_rebase_are_pushed(project: Path, env: dict[str, str]) -> None:
    _setup(project, env)
    _commit(project, env, "a.txt", "a\n")
    _git(project, "commit", "-q", "--amend", "-m", "Amended", env=env)
    assert _remote_branches(env)["ha-acme-heater/main"] == _head(project, env)
    _git(project, "switch", "-q", "wip", env=env)
    _commit(project, env, "b.txt", "b\n")
    _git(project, "rebase", "-q", "main", env=env)
    assert _remote_branches(env)["ha-acme-heater/wip"] == _head(project, env)


def test_detached_head_warns(project: Path, env: dict[str, str]) -> None:
    _setup(project, env)
    _git(project, "switch", "-q", "--detach", env=env)
    result = _commit(project, env, "c.txt", "c\n")
    assert result.returncode == 0
    assert "isn't pushed" in result.stderr


def test_a_failed_push_is_unconfirmed(project: Path, env: dict[str, str]) -> None:
    _setup(project, env)
    _git(project, "remote", "set-url", "workbench", str(project.parent / "gone.git"), env=env)
    result = _commit(project, env, "d.txt", "d\n")
    assert result.returncode == 0  # a hook can't undo the commit
    assert "UNCONFIRMED" in result.stderr
    status = subprocess.run(
        ["sh", str(WORKBENCH / "scripts/status.sh"), str(project)],
        env=env,
        capture_output=True,
        text=True,
    )
    assert status.returncode != 0


def test_status_confirms_and_flags(project: Path, env: dict[str, str]) -> None:
    _setup(project, env)
    status = [
        "sh",
        str(WORKBENCH / "scripts/status.sh"),
        str(project),
    ]
    ok = subprocess.run(status, env=env, capture_output=True, text=True)
    assert ok.returncode == 0 and "UNCONFIRMED" not in ok.stdout
    _git(project, "branch", "later", env=env)  # never pushed: no commit since
    flagged = subprocess.run(status, env=env, capture_output=True, text=True)
    assert flagged.returncode == 1
    assert "UNCONFIRMED  later" in flagged.stdout


@pytest.mark.parametrize(
    "text",
    [
        "-----BEGIN OPENSSH " + "PRIVATE KEY-----\nabc\n",  # split, so this file passes
        "token = ghp_" + "a1B2" * 9 + "\n",
        "key = github_pat_" + "x" * 50 + "\n",
        "aws = AKIA" + "ABCDEFGHIJKLMNOP" + "\n",
    ],
    ids=["private-key", "github-token", "github-pat", "aws"],
)
def test_secret_content_is_refused(project: Path, env: dict[str, str], text: str) -> None:
    _setup(project, env)
    result = _commit(project, env, "notes.md", "# Notes\n" + text)
    assert result.returncode != 0
    assert "notes.md:2" in result.stderr


def test_private_identifiers_are_refused_without_printing_them(
    tmp_path: Path, project: Path, env: dict[str, str]
) -> None:
    _setup(project, env)
    identifiers = tmp_path / "private-identifiers.txt"
    identifiers.write_text("Zebulon Quux\nAA:BB:CC:00:11:22\n")
    _git(project, "config", "workbench.identifiers", str(identifiers), env=env)
    result = _commit(project, env, "report.md", "# Report\n\nOwner: zebulon quux\n")
    assert result.returncode != 0
    assert "report.md:3" in result.stderr
    assert "zebulon" not in result.stderr.lower()
    _git(project, "restore", "--staged", "report.md", env=env)
    clean = _commit(project, env, "readme2.md", "# Nothing private\n")
    assert clean.returncode == 0, clean.stderr


def _status(project: Path, env: dict[str, str], *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["sh", str(WORKBENCH / "scripts/status.sh"), str(project), *args],
        env=env,
        capture_output=True,
        text=True,
    )


def test_status_flags_uncommitted_work(project: Path, env: dict[str, str]) -> None:
    _setup(project, env)
    (project / "draft.md").write_text("not committed\n")
    result = _status(project, env)
    assert result.returncode == 1
    assert "UNCOMMITTED  1 file(s)" in result.stdout


def test_status_lists_and_prunes_branches_only_in_the_workbench(
    project: Path, env: dict[str, str]
) -> None:
    _setup(project, env)
    _git(project, "branch", "-D", "wip", env=env)
    listed = _status(project, env)
    assert listed.returncode == 0  # nothing local is at risk
    assert "extra        wip" in listed.stdout
    pruned = _status(project, env, "--prune")
    assert "pruned       wip" in pruned.stdout
    assert "ha-acme-heater/wip" not in _remote_branches(env)


def test_status_says_when_the_workbench_cant_be_reached(project: Path, env: dict[str, str]) -> None:
    _setup(project, env)
    _git(project, "remote", "set-url", "workbench", str(project.parent / "gone.git"), env=env)
    result = _status(project, env)
    assert result.returncode == 2
    assert "can't reach the workbench" in result.stderr


def test_identifier_list_is_plain_text_and_skips_blanks(
    tmp_path: Path, project: Path, env: dict[str, str]
) -> None:
    _setup(project, env)
    identifiers = tmp_path / "private-identifiers.txt"
    identifiers.write_text("# my list\n\n   \n  Zebulon Quux  \nq.u+u(x)*\n")
    _git(project, "config", "workbench.identifiers", str(identifiers), env=env)
    # Blank lines and comments match nothing, so ordinary text passes.
    clean = _commit(project, env, "plain.md", "# Plain\n\nNothing here.\nqXuux\n")
    assert clean.returncode == 0, clean.stderr
    # Punctuation is matched literally, not as a pattern; several values, several hunks.
    (project / "plain.md").write_text("# Plain\n\nq.u+u(x)* here\nNothing here.\nqXuux\n")
    _git(project, "add", "plain.md", env=env)
    result = _commit(project, env, "other.md", "a\nb\nZEBULON QUUX\n")
    assert result.returncode != 0
    assert "plain.md:3" in result.stderr and "other.md:3" in result.stderr
    assert "zebulon" not in result.stderr.lower() and "q.u+u" not in result.stderr


def test_restore_keeps_identifier_screening(
    tmp_path: Path, project: Path, env: dict[str, str]
) -> None:
    _setup(project, env)
    identifiers = tmp_path / "private-identifiers.txt"
    identifiers.write_text("Zebulon Quux\n")
    restored = tmp_path / "restored"
    run = subprocess.run(
        ["sh", str(WORKBENCH / "scripts/restore.sh"), "ha-acme-heater", "main", str(restored)],
        env={**env, "WORKBENCH_IDENTIFIERS": str(identifiers)},
        check=True,
        capture_output=True,
        text=True,
    )
    assert "identifiers are checked" in run.stdout
    assert _git(restored, "config", "workbench.identifiers", env=env).strip() == str(identifiers)


def test_setup_warns_when_identifiers_arent_checked(project: Path, env: dict[str, str]) -> None:
    assert "identifiers aren't checked" in _setup(project, env).stderr


def test_a_failed_prune_is_reported(project: Path, env: dict[str, str]) -> None:
    _setup(project, env)
    _git(project, "branch", "-D", "wip", env=env)
    hook = Path(env["WORKBENCH_URL"]) / "hooks/pre-receive"
    hook.write_text("#!/bin/sh\necho 'deletes refused' >&2\nexit 1\n")
    hook.chmod(0o755)
    result = _status(project, env, "--prune")
    assert result.returncode == 1
    assert "FAILED       wip" in result.stderr
    assert "ha-acme-heater/wip" in _remote_branches(env)


def test_save_keeps_files_that_belong_to_no_project(tmp_path: Path, env: dict[str, str]) -> None:
    clone = tmp_path / "workbench"
    shutil.copytree(WORKBENCH, clone)
    _git(clone, "init", "-q", "-b", "main", env=env)
    _git(clone, "remote", "add", "origin", env["WORKBENCH_URL"], env=env)
    note = tmp_path / "note.md"
    note.write_text("# Note\n")
    subprocess.run(["sh", str(clone / "scripts/save.sh"), str(note)], env=env, check=True)
    remote = Path(env["WORKBENCH_URL"])
    assert _git(remote, "show", "main:files/note.md", env=env) == "# Note\n"


@pytest.fixture
def clone(tmp_path: Path, env: dict[str, str]) -> Path:
    """A clone of the workbench itself."""
    path = tmp_path / "workbench"
    shutil.copytree(WORKBENCH, path)
    _git(path, "init", "-q", "-b", "main", env=env)
    _git(path, "remote", "add", "origin", env["WORKBENCH_URL"], env=env)
    return path


def _save(clone: Path, env: dict[str, str], *files: Path) -> subprocess.CompletedProcess[str]:
    command = ["sh", str(clone / "scripts/save.sh"), *map(str, files)]
    return subprocess.run(command, env=env, check=False, capture_output=True, text=True)


def test_save_never_claims_what_it_didnt_do(tmp_path, clone, env) -> None:
    note, secret, log = tmp_path / "a/note.md", tmp_path / "a/token.txt", tmp_path / "a/x.log"
    other = tmp_path / "b/note.md"
    for path, text in ((note, "1"), (other, "2"), (secret, "ghp_" + "a1B2" * 9), (log, "3")):
        path.parent.mkdir(exist_ok=True)
        path.write_text(text + "\n")
    (clone / ".gitignore").write_text("*.log\n")
    for files, said in (
        ((note, other), "more than one"),
        ((secret,), "refus"),
        ((log,), "ignored"),
    ):
        result = _save(clone, env, *files)
        assert result.returncode != 0 and said in result.stderr, files
        assert "files/ on main" not in result.stdout
        assert _remote_branches(env) == {}
    assert _save(clone, env, note).returncode == 0
    assert "already saved" in _save(clone, env, note).stdout
    anonymous = {k: v for k, v in env.items() if "AUTHOR" not in k and "COMMITTER" not in k}
    anonymous |= {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "user.useConfigOnly"}
    anonymous |= {"GIT_CONFIG_VALUE_0": "true"}
    assert _save(clone, anonymous, other).returncode != 0


def test_a_second_clone_never_overwrites_the_firsts_work(project, env, tmp_path) -> None:
    second = tmp_path / "second"
    _git(tmp_path, "clone", "-q", str(project), str(second), env=env)
    _setup(project, env)
    _commit(project, env, "a.txt", "only in the workbench\n")
    first = _head(project, env)
    command = ["sh", str(WORKBENCH / "scripts/setup.sh"), str(second), "ha-acme-heater"]
    result = subprocess.run(command, env=env, check=True, capture_output=True, text=True)
    assert "UNCONFIRMED" in result.stderr
    assert _remote_branches(env)["ha-acme-heater/main"] == first
    # Nor by a later commit there, even once it has fetched.
    _git(second, "fetch", "-q", "--all", env=env)
    assert "UNCONFIRMED" in _commit(second, env, "b.txt", "b\n").stderr
    assert _remote_branches(env)["ha-acme-heater/main"] == first
    # Merged, as the message says, both are kept.
    _git(second, "fetch", "-q", "workbench", "ha-acme-heater/main", env=env)
    _git(second, "merge", "-q", "--no-edit", "FETCH_HEAD", env=env)
    assert _remote_branches(env)["ha-acme-heater/main"] == _head(second, env)
    _git(project, "commit", "-q", "--amend", "-m", "Amended", env=env)  # now the first is behind
    assert _remote_branches(env)["ha-acme-heater/main"] == _head(second, env)


def test_setup_keeps_a_projects_own_hooks(project: Path, env: dict[str, str]) -> None:
    hook = project / ".git/hooks/pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\nmake lint\n")
    command = ["sh", str(WORKBENCH / "scripts/setup.sh"), str(project)]
    result = subprocess.run(command, env=env, check=False, capture_output=True, text=True)
    assert result.returncode == 1 and "Nothing was changed" in result.stderr
    assert hook.read_text() == "#!/bin/sh\nmake lint\n"
    assert "workbench" not in _git(project, "remote", env=env)
    hook.unlink()
    _setup(project, env)
    _setup(project, env)  # again, over its own hooks


def test_status_flags_a_stash(project: Path, env: dict[str, str]) -> None:
    _setup(project, env)
    (project / "README.md").write_text("changed\n")
    _git(project, "stash", "-q", env=env)
    command = ["sh", str(WORKBENCH / "scripts/status.sh"), str(project)]
    result = subprocess.run(command, env=env, check=False, capture_output=True, text=True)
    assert result.returncode == 1 and "STASHED" in result.stdout


def test_scripts_only_use_a_workbench_of_their_own(project: Path, env, tmp_path) -> None:
    """Without WORKBENCH_URL they use their clone's address, if it's a workbench's."""
    clone = tmp_path / "clone"
    shutil.copytree(WORKBENCH, clone)
    _git(clone, "init", "-q", env=env)
    private = tmp_path / "workbench.git"
    subprocess.run(["git", "init", "-q", "--bare", str(private)], check=True)
    env = {k: v for k, v in env.items() if k != "WORKBENCH_URL"}
    command = ["sh", str(clone / "scripts/setup.sh"), str(project)]

    def setup() -> int:
        return subprocess.run(command, env=env, check=False, capture_output=True).returncode

    assert setup() != 0  # no address
    _git(clone, "remote", "add", "origin", "x", env=env)
    # Another repository, which may be public, or a path that means another from elsewhere.
    for other in (str(tmp_path / "public-project.git"), "settings.git", "../workbench.git"):
        _git(clone, "remote", "set-url", "origin", other, env=env)
        assert setup() != 0, other
    _git(clone, "remote", "set-url", "origin", str(private), env=env)
    assert setup() == 0
    assert set(_remote_branches({**env, "WORKBENCH_URL": str(private)})) == {
        "ha-acme-heater/main",
        "ha-acme-heater/wip",
    }


@pytest.mark.parametrize("name", ["setup", "restore"])
@pytest.mark.parametrize(
    ("origin", "accepted"),
    [
        ("https://github.com/me/workbench", True),
        ("https://github.com/me/workbench.git", True),
        ("https://github.com/me/workbench/", True),
        ("git@github.com:me/workbench.git", True),
        ("github-work:me/workbench.git", True),
        ("https://github.com/me/project", False),
        ("settings.git", False),
        ("../a:b/workbench.git", False),
    ],
)
def test_which_addresses_are_a_workbenchs(tmp_path, name, origin, accepted) -> None:
    clone = tmp_path / "clone"
    shutil.copytree(WORKBENCH, clone)
    _git(clone, "init", "-q")
    _git(clone, "remote", "add", "origin", origin)
    script = (clone / f"scripts/{name}.sh").read_text()
    guard = script[: script.index("\nfi\n") + 4] + "echo accepted\n"
    (clone / "scripts/guard.sh").write_text(guard)
    env = {k: v for k, v in os.environ.items() if k != "WORKBENCH_URL"}
    result = subprocess.run(
        ["sh", str(clone / "scripts/guard.sh")],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert ("accepted" in result.stdout) is accepted, result.stderr
