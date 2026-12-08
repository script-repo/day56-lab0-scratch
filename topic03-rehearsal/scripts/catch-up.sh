#!/usr/bin/env bash
# Copy only a named checkpoint; no commit, remote, deploy manifests or team heading changes.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "${2:-}" = APPLY ]] || { echo "Usage: scripts/catch-up.sh cp1-spec|cp2-mvp|cp3b-design APPLY"; exit 2; }
test -z "$(git status --porcelain)" || { echo "Start from a clean worktree"; exit 2; }
case "${1:-}" in
  cp1-spec)
    for p in docs/{problem,spec}.md; do test ! -e "$p" || { echo "Refusing to overwrite $p"; exit 2; }; done
    mkdir -p docs; cp checkpoints/cp1-spec/*.md docs/ ;;
  cp2-mvp)
    test ! -e app/router.py || { echo "MVP already exists; review and copy changes manually"; exit 2; }
    git diff --quiet "$(git rev-list --max-parents=0 HEAD | head -1)" -- app/main.py || { echo "Existing app edits; compare checkpoint manually"; exit 2; }
    cp -r checkpoints/cp2-mvp/app/. app/
    cp -r checkpoints/cp2-mvp/tests/. tests/ ;;
  cp3b-design)
    test -f app/style.css || { echo "Apply MVP first"; exit 2; }
    cmp -s app/style.css checkpoints/cp2-mvp/app/style.css || { echo "Existing design differs; review and apply manually"; exit 2; }
    cp checkpoints/cp3b-design/style.css app/ ;;
  *) echo "Unknown checkpoint"; exit 2 ;;
esac
git status --short
echo "Copied locally. Review diffs and run tests before choosing to commit."
