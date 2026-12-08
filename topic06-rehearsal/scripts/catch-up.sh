#!/usr/bin/env bash
# Catch up to a facilitator checkpoint without breaking the pipeline.
# Usage: scripts/catch-up.sh cp1-spec|cp2-mvp|cp3-dev|cp4-promoted|cp5-hardened|cp6-queue
# Copies the checkpoint's files onto main EXCEPT deploy/ (so live image tags are untouched), commits, pushes.
set -euo pipefail
cd "$(dirname "$0")/.."
cp="${1:?checkpoint name, e.g. cp2-mvp}"
git switch -q main
git pull -q --rebase origin main
git fetch -q origin "$cp"
git stash push -q -u -m "before-catch-up-$cp" || true
git checkout "origin/$cp" -- . ':(exclude)deploy'
git add -A
git commit -q -m "catch-up: copy $cp (deploy/ unchanged)" || { echo "Already at $cp"; exit 0; }
git push -q origin main
echo "Now at $cp content. Your previous uncommitted work (if any) is in: git stash list"
