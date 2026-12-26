#!/bin/sh
# Save files that belong to no project under files/ on main, and push.
# Usage: scripts/save.sh path/to/file ...
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$here/files"
for f in "$@"; do cp -p "$f" "$here/files/"; done
git -C "$here" add files
git -C "$here" commit -q -m "Save $(for f in "$@"; do basename "$f"; done | paste -sd, -)" || true
git -C "$here" push -q origin HEAD:main
echo "workbench: saved $# file(s)"
