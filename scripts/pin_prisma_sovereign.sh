#!/usr/bin/env bash
# Recreate read-only Prisma SOVEREIGN worktree at pinned commit 57c5aa9.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PIN_COMMIT="57c5aa979d755a3119dc63cbc8a5bdafae018a78"
DEST="$ROOT/deps/prisma-sovereign-57c5aa9"
SRC="${PRISMA_SRC:-}"
if [[ -z "$SRC" ]]; then
  for cand in /Users/dangzihao/Veltrix-Prisma /Users/dangzihao/Veltrix-Universalis; do
    if [[ -d "$cand/.git" || -f "$cand/.git" ]]; then SRC="$cand"; break; fi
  done
fi
if [[ -z "$SRC" ]]; then
  echo "Set PRISMA_SRC to a git checkout containing $PIN_COMMIT" >&2
  exit 1
fi
if [[ -e "$DEST" ]]; then
  echo "already present: $DEST"
  git -C "$DEST" rev-parse HEAD
  exit 0
fi
mkdir -p "$ROOT/deps"
git -C "$SRC" worktree add --detach "$DEST" "$PIN_COMMIT"
git -C "$DEST" rev-parse HEAD
echo "PIN_OK $DEST @$PIN_COMMIT"
