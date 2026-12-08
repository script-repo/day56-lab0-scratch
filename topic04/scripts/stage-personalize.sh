#!/usr/bin/env bash
# Replace package tokens with this team's values. Called by the workshop TUI when it stages the VM.
# Usage: scripts/stage-personalize.sh <grpNN> <github_org> <nai_model> [metallb_pool] [seed_tag]
set -euo pipefail
GRP="${1:?grp, e.g. grp01}"; ORG="${2:?github org}"; MODEL="${3:?model name}"
POOL="${4:-default}"; SEED="${5:-__SEED_TAG__}"
ORG_LC="$(printf '%s' "$ORG" | tr '[:upper:]' '[:lower:]')"   # GHCR names must be lowercase
cd "$(dirname "$0")/.."
grep -rIl --exclude-dir=.git --exclude=stage-personalize.sh -e '__GRP__' -e '__GITHUB_ORG__' -e '__NAI_MODEL__' -e '__METALLB_POOL__' -e '__SEED_TAG__' . |
while IFS= read -r f; do
  sed -i -e "s/__GRP__/${GRP}/g" -e "s/__GITHUB_ORG__/${ORG_LC}/g" -e "s|__NAI_MODEL__|${MODEL}|g" \
         -e "s/__METALLB_POOL__/${POOL}/g" -e "s/__SEED_TAG__/${SEED}/g" "$f"
done
echo "Personalized for ${GRP} / ${ORG_LC} (model ${MODEL}, pool ${POOL}, seed tag ${SEED})"
grep -rIn --exclude-dir=.git --exclude=stage-personalize.sh -e '__[A-Z][A-Z_]*__' . || echo "No tokens left."
