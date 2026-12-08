#!/usr/bin/env bash
# Intentionally NOT called by topic picker, seed VM or attendee lab prompts.
set -euo pipefail
[ "${1:-}" = --illustrative ] || { echo "Usage: scripts/stage-example.sh --illustrative NEW_DIRECTORY"; exit 2; }
dest="${2:?Provide new directory}"
root=$(cd "$(dirname "$0")/.." && pwd)
mkdir "$dest"     # refuses entire operation if destination exists
sample="$root/rehearsals/resource-desk"
cp -r "$root/app" "$root/tests" "$root/data" "$root/scripts" "$root/deploy" "$root/Dockerfile" "$root/requirements.txt" "$root/.gitignore" "$dest/"
cp -r "$sample"/cp2-mvp/{app,tests}/ "$dest/"
cp -r "$sample"/{cp3b-design,evals,queue} "$dest/"
cp "$sample"/cp1-spec/*.md "$dest/"
cp "$sample"/http-smoke.py "$dest/scripts/"
printf '%s\n' 'Resource Desk | Illustrative BYO Rehearsal' > "$dest/app/heading.txt"
printf 'Illustrative copy only: %s. No original workspace or Git remote changed.\n' "$dest"
