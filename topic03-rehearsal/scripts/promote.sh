#!/usr/bin/env bash
# One City promotion helper. Git is the only door: every QA/Prod change is a pull request.
#   scripts/promote.sh status            show the tag in each overlay (and live, if kubectl works)
#   scripts/promote.sh dev qa            open a PR that copies Dev's tag into QA
#   scripts/promote.sh qa prod           open a PR that copies QA's tag into Prod
#   scripts/promote.sh set <env> <tag>   open a PR that pins <env> to <tag> (rollback / hold)
set -euo pipefail
cd "$(dirname "$0")/.."
GRP="$(grep -m1 -o 'one-city-[a-z0-9]*-dev' deploy/overlays/dev/kustomization.yaml | sed 's/^one-city-//; s/-dev$//')"
file() { echo "deploy/overlays/$1/kustomization.yaml"; }
tag_of() { grep -m1 'newTag:' "$(file "$1")" | awk '{print $2}'; }
valid_env() { case "$1" in dev|qa|prod) ;; *) echo "env must be dev, qa or prod"; exit 2;; esac; }

sync() { git switch -q main && git pull -q --rebase origin main; }

open_pr() {   # $1=env $2=tag $3=reason
  local env="$1" tag="$2" reason="$3" branch
  [ "$env" = dev ] && { echo "Dev is automated by Flux; promote to qa or prod only."; exit 2; }
  [ -n "$tag" ] || { echo "No tag found"; exit 2; }
  [[ "$tag" =~ ^main-[0-9a-f]{7}-[0-9]+$ ]] || { echo "Invalid image tag"; exit 2; }
  branch="promote/${env}-${tag}"
  git switch -q -c "$branch"
  sed -i -E "s|^(\s*newTag:).*|\1 ${tag}|" "$(file "$env")"
  git add "$(file "$env")"
  git commit -q -m "promote ${env} -> ${tag} (${reason})"
  git push -q -u origin "$branch"
  gh pr create --base main --head "$branch" --title "Promote ${env} to ${tag}" --body "Reason: ${reason}; target: one-city-${GRP}-${env}. Verify source image and manual approval."
  git switch -q main
  echo "PR opened. Proof Owner: review the gates, then merge (or close for NO-GO). Log it in docs/promotion-log.md."
}

case "${1:-status}" in
  status)
    git pull -q --rebase origin main 2>/dev/null || true
    for e in dev qa prod; do
      live="$(kubectl -n "one-city-${GRP}-${e}" get deploy one-city -o jsonpath='{.spec.template.spec.containers[0].image}' 2>/dev/null || echo '?')"
      printf '%-5s git: %-32s live: %s\n' "$e" "$(tag_of "$e")" "$live"
    done ;;
  dev|qa)
    from="$1"; to="${2:?target env}"; valid_env "$to"
    [[ "$from:$to" == dev:qa || "$from:$to" == qa:prod ]] || { echo "Use dev qa or qa prod"; exit 2; }
    sync; open_pr "$to" "$(tag_of "$from")" "promote ${from} -> ${to}" ;;
  set)
    env="${2:?env}"; tag="${3:?tag}"; valid_env "$env"
    sync; open_pr "$env" "$tag" "pin/rollback" ;;
  *) sed -n '2,7p' "$0"; exit 2 ;;
esac
