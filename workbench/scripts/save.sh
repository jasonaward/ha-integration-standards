#!/bin/sh
# Save files that belong to no project under files/ on main, and push.
# Usage: scripts/save.sh path/to/file ...
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
twice=$(for f in "$@"; do basename "$f"; done | sort | uniq -d)
if [ -n "$twice" ]; then
  echo "workbench: nothing saved: more than one file is named $twice" >&2
  exit 1
fi
mkdir -p "$here/files"
for f in "$@"; do
  cp -p "$f" "$here/files/"
  git -C "$here" add -- "files/$(basename "$f")" # fails for a file Git ignores
done
# The same screening as a project's commits.
if ! (cd "$here" && sh scripts/hooks/pre-commit); then
  git -C "$here" reset -q -- files
  echo "workbench: nothing saved. Delete the refused file from $here/files." >&2
  exit 1
fi
if git -C "$here" diff --cached --quiet -- files; then
  echo "workbench: already saved, unchanged"
else
  git -C "$here" commit -q -m "Save $(for f in "$@"; do basename "$f"; done | paste -sd, -)" -- files
fi
git -C "$here" push -q origin HEAD:main
echo "workbench: $# file(s) are in files/ on main"
