#!/bin/sh
# Install the workbench hooks in a working copy, so every commit is pushed there.
# Usage: [WORKBENCH_IDENTIFIERS=/path/outside/repos/list] scripts/setup.sh /path/to/project [project-name]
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
repo=$(cd "$1" && git rev-parse --show-toplevel)
project=${2:-$(basename "$repo")}
here=$(cd "$(dirname "$0")/.." && pwd)
if [ "$repo" = "$here" ]; then
  echo "workbench: this is the workbench itself; set up a project's working copy instead." >&2
  exit 1
fi
hooks=$(git -C "$repo" rev-parse --git-path hooks)
case $hooks in /*) ;; *) hooks="$repo/$hooks" ;; esac
for hook in pre-commit post-commit post-rewrite post-merge; do
  if [ -e "$hooks/$hook" ] && ! grep -q workbench "$hooks/$hook"; then
    echo "workbench: $hooks/$hook already exists and isn't the workbench's." >&2
    echo "workbench:   Nothing was changed. Move it away, or add its commands elsewhere." >&2
    exit 1
  fi
done
git -C "$repo" remote get-url workbench >/dev/null 2>&1 \
  && git -C "$repo" remote set-url workbench "$url" \
  || git -C "$repo" remote add workbench "$url"
git -C "$repo" config workbench.project "$project"
mkdir -p "$hooks"
cp "$here/scripts/hooks/pre-commit" "$here/scripts/hooks/workbench-push" "$hooks/"
for hook in post-commit post-rewrite post-merge; do
  printf '#!/bin/sh\nexec "$(dirname "$0")/workbench-push"\n' >"$hooks/$hook"
done
chmod +x "$hooks/pre-commit" "$hooks/workbench-push" "$hooks/post-commit" "$hooks/post-rewrite" "$hooks/post-merge"
echo "workbench: $repo pushes to $url as $project/<branch> after every commit"
# Push every branch now, so the workbench has them from the start.
for branch in $(git -C "$repo" for-each-ref --format='%(refname:short)' refs/heads); do
  (cd "$repo" && "$hooks/workbench-push" "$branch")
done
# The private identifier list (6.1.4), kept outside every repository.
if [ -n "${WORKBENCH_IDENTIFIERS:-}" ]; then
  if [ -r "$WORKBENCH_IDENTIFIERS" ]; then
    git -C "$repo" config workbench.identifiers "$WORKBENCH_IDENTIFIERS"
    echo "workbench: identifiers are checked against $WORKBENCH_IDENTIFIERS"
  else
    echo "workbench: WARNING: $WORKBENCH_IDENTIFIERS can't be read; identifiers aren't checked." >&2
  fi
elif [ -z "$(git -C "$repo" config workbench.identifiers || true)" ]; then
  echo "workbench: WARNING: identifiers aren't checked: set WORKBENCH_IDENTIFIERS to the list's path" >&2
  echo "workbench:   and run setup again, or: git -C $repo config workbench.identifiers <path>" >&2
fi
