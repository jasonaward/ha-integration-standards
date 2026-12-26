# Workbench

Private. Every project's work in progress, so that nothing exists only in one computer's
or one AI assistant's workspace (the integration standard's 7.8). Never made public.

- **Project branches**: `<project>/<branch>`, for example `ha-acme-heater/main` or
  `pyacme/wip`. Each working copy pushes here after every commit, amend, rebase and
  merge, through the hooks `scripts/setup.sh` installs. A hook can't undo a commit, so a
  failed push is a loud warning, and the commit is **unconfirmed** until
  `scripts/status.sh` shows it here. Pushes are forced: this is a mirror of the working
  copies, and their history (amends included) is the truth.
- **Files outside any project** (drafts, notes, checklists): `files/` on `main`, saved
  with `scripts/save.sh`.
- **GitHub Actions is off** in this repository: project branches carry their own
  workflows, which must never run here.
- **Never here**: secrets, tokens, `.env` files, keys, or the private list of the
  maintainer's own identifiers used by the privacy check (6.1.4). The pre-commit hook
  refuses the usual file names, common secret formats (private keys, GitHub, PyPI,
  AWS and Slack tokens), and any value from that list. The list is a text file outside
  every repository, one exact value per line, matched as plain text ignoring case;
  blank lines and lines starting with `#` are skipped. Give its path as
  `WORKBENCH_IDENTIFIERS` when running `setup.sh` or `restore.sh` (they warn when it's
  missing), or set it with `git config workbench.identifiers <path>`. The hook reports
  where, never the value. It's a safety net, not the privacy check.

## Requirements

`git` and a POSIX shell with the usual tools (`awk`, `grep`, `sed`, `mktemp`): macOS and
Linux have them; on Windows, use Git Bash or WSL.

## Setting it up

1. Create the private repository `jasonaward/workbench` with these files.
2. Turn GitHub Actions off in it: **Settings** > **Actions** > **General** > **Disable
   actions**.
3. Run `scripts/setup.sh` on each project's working copy. To use another repository,
   set `WORKBENCH_URL` for every script.

## Use

```sh
# Once per working copy (new clone or new project; restore.sh does it for you):
WORKBENCH_IDENTIFIERS=/path/to/list scripts/setup.sh /path/to/project [project-name]

# Restore a project after its working copy is lost:
WORKBENCH_IDENTIFIERS=/path/to/list scripts/restore.sh project-name [branch] [/path/to/put/it]

# Before saying work is done: every branch confirmed here, nothing uncommitted?
# (exits 1 if not, 2 if the workbench can't be reached; lists branches only here)
scripts/status.sh /path/to/project
# Delete workbench branches whose local branch was deleted:
scripts/status.sh /path/to/project --prune

# Save files that belong to no project:
scripts/save.sh path/to/file ...
```

Where pushing isn't possible at all, a `git bundle create <project>.bundle --all` saved
somewhere that outlasts the workspace is a stopgap, not a substitute: the work is
unconfirmed until it's pushed here.

A project goes public by pushing only its reviewed `main` to its own public repository,
after the privacy check of that history. Nothing in this repository is made public.
