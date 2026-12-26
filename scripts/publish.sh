#!/usr/bin/env bash
set -euo pipefail

remote="$1"
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

test -s "$root/out/live.gif"
git init -q -b live "$work"
cd "$work"

if git fetch -q --depth 1 "$remote" live 2>/dev/null; then
  git show FETCH_HEAD:live.gif > old.gif
  if cmp -s old.gif "$root/out/live.gif"; then
    echo "unchanged"
    exit 0
  fi
  rm old.gif
fi

cp "$root/out/live.gif" live.gif
git add live.gif
git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" commit -qm "Update live gif"
git push -q --force "$remote" live:live
echo "published"
