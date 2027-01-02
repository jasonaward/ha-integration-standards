#!/bin/sh
# Is all of a project's work in the workbench? Reports each branch, uncommitted
# changes, and workbench branches with no local branch.
# Exits 0 when everything is confirmed, 1 when something isn't, 2 when the workbench
# can't be reached. Usage: scripts/status.sh /path/to/project [--prune]
#   --prune  deletes workbench branches that have no local branch (after a check).
set -eu
repo=$(cd "${1:-.}" && git rev-parse --show-toplevel)
prune=${2:-}
project=$(git -C "$repo" config workbench.project) || {
  echo "workbench: $repo isn't set up; run scripts/setup.sh on it." >&2
  exit 1
}
if ! remote=$(git -C "$repo" ls-remote --heads workbench "refs/heads/$project/*" 2>/dev/null); then
  echo "workbench: can't reach the workbench, so nothing can be confirmed." >&2
  exit 2
fi
unconfirmed=0
locals=$(git -C "$repo" for-each-ref --format='%(refname:short)' refs/heads)
for branch in $locals; do
  local_sha=$(git -C "$repo" rev-parse "refs/heads/$branch")
  remote_sha=$(printf '%s\n' "$remote" | awk -v ref="refs/heads/$project/$branch" '$2 == ref { print $1 }')
  if [ "$local_sha" = "$remote_sha" ]; then
    echo "confirmed    $branch"
  else
    echo "UNCONFIRMED  $branch (the workbench has ${remote_sha:-nothing})"
    unconfirmed=1
  fi
done
if ! git -C "$repo" symbolic-ref -q HEAD >/dev/null; then
  echo "UNCONFIRMED  detached HEAD $(git -C "$repo" rev-parse --short HEAD)"
  unconfirmed=1
fi
changes=$(git -C "$repo" status --porcelain --untracked-files=normal | wc -l | tr -d ' ')
if [ "$changes" -gt 0 ]; then
  echo "UNCOMMITTED  $changes file(s) changed, staged or untracked: commit them to back them up"
  unconfirmed=1
fi
stashes=$(git -C "$repo" stash list | wc -l | tr -d ' ')
if [ "$stashes" -gt 0 ]; then
  echo "STASHED      $stashes stash(es) exist only here: commit them to a branch to back them up"
  unconfirmed=1
fi
for ref in $(printf '%s\n' "$remote" | awk '{print $2}'); do
  branch=${ref#refs/heads/"$project"/}
  if ! printf '%s\n' "$locals" | grep -qxF -- "$branch"; then
    if [ "$prune" = "--prune" ]; then
      if git -C "$repo" push --quiet workbench --delete "$ref"; then
        echo "pruned       $branch"
      else
        echo "FAILED       $branch (couldn't delete it from the workbench)" >&2
        unconfirmed=1
      fi
    else
      echo "extra        $branch (only in the workbench; --prune deletes it)"
    fi
  fi
done
exit $unconfirmed
