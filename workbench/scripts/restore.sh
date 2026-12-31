#!/bin/sh
# Restore a project's working copy from the workbench, with every branch and its hooks.
# Usage: [WORKBENCH_IDENTIFIERS=/path/outside/repos/list] scripts/restore.sh project [branch] [path]
# Without WORKBENCH_IDENTIFIERS, setup warns that identifiers aren't checked.
set -eu
# This workbench's own address, unless told otherwise; never another repository's.
url=${WORKBENCH_URL:-}
if [ -z "$url" ]; then
  url=$(git -C "$(dirname "$0")" remote get-url origin 2>/dev/null || true)
  case ${url%/} in
    */workbench | */workbench.git) ;;
    *) url= ;;
  esac
  # An address or a full path: a relative one means another place from another folder.
  case $url in
    /* | *://*) ;;
    *:*) case ${url%%:*} in */*) url= ;; esac ;;
    *) url= ;;
  esac
  if [ -z "$url" ]; then
    echo "workbench: run this from a clone of your workbench, or set WORKBENCH_URL." >&2
    exit 1
  fi
fi
project=$1
branch=${2:-main}
path=${3:-$HOME/$project}
here=$(cd "$(dirname "$0")" && pwd)
git clone --quiet --branch "$project/$branch" "$url" "$path"
git -C "$path" branch -m "$project/$branch" "$branch"
for ref in $(git ls-remote --heads "$url" "refs/heads/$project/*" | awk '{print $2}'); do
  other=${ref#refs/heads/"$project"/}
  [ "$other" = "$branch" ] || git -C "$path" fetch -q origin "$ref:refs/heads/$other"
done
git -C "$path" remote rename origin workbench
# No upstream: pushes go only where the hooks send them (<project>/<branch>).
git -C "$path" branch --unset-upstream "$branch" 2>/dev/null || true
"$here/setup.sh" "$path" "$project"
