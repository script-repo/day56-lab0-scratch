#!/usr/bin/env bash
set -euo pipefail
TOPIC="$RUNNER_TEMP/topic02-work"
SYNC="$RUNNER_TEMP/topic02-sync"
BRANCH="topic02-k3s-$GITHUB_RUN_ID"
IMAGE="ghcr.io/${GITHUB_REPOSITORY,,}/topic02-$GITHUB_RUN_ID"
EVIDENCE="$RUNNER_TEMP/topic02-evidence"
BUILD="$GITHUB_RUN_NUMBER"
if [[ "$GITHUB_RUN_ATTEMPT" != 1 ]]; then BUILD="$BUILD.$GITHUB_RUN_ATTEMPT"; fi
origin="https://github.com/$GITHUB_REPOSITORY.git"
auth="$(printf '%s' "x-access-token:$GH_TOKEN" | base64 -w0)"
echo "::add-mask::$auth"
git_auth(){ git -C "$SYNC" -c "http.https://github.com/.extraheader=AUTHORIZATION: basic $auth" "$@"; }
namespace(){ printf '%s' "right-of-way-grp01-$1"; }
actual(){ kubectl -n "$(namespace "$1")" get deploy/right-of-way -o jsonpath='{.spec.template.spec.containers[0].image}'; }
wait_tag(){
  local env="$1" tag="$2" actual_tag=""
  for n in $(seq 1 60); do
    actual_tag="$(actual "$env" 2>/dev/null || true)"
    [ "$actual_tag" = "$IMAGE:$tag" ] && break
    sleep 3
  done
  test "$actual_tag" = "$IMAGE:$tag"
  kubectl -n "$(namespace "$env")" rollout status deploy/right-of-way --timeout=120s
}
build(){
  local tag="$1"
  docker buildx build --provenance=false --sbom=false --push --build-arg "APP_VERSION=$tag" --build-arg "APP_BUILD_NUMBER=$GITHUB_RUN_NUMBER" --build-arg "APP_BUILD_ATTEMPT=$GITHUB_RUN_ATTEMPT" --tag "$IMAGE:$tag" "$TOPIC"
}
make_tag(){
  local sha="$1"
  printf 'main-%s-%s' "${sha:0:7}" "$(date +%s)"
}
forward(){
  local env="$1" port="$2" pidfile
  pidfile="$RUNNER_TEMP/topic02-$env.pid"
  if [ -f "$pidfile" ]; then kill "$(cat "$pidfile")" 2>/dev/null || true; fi
  kubectl -n "$(namespace "$env")" port-forward svc/right-of-way "$port:80" >"$EVIDENCE/$env-port-forward.log" 2>&1 &
  echo $! >"$pidfile"
  for n in $(seq 1 20); do curl -fsS "http://127.0.0.1:$port/health" && return; sleep 1; done
  cat "$EVIDENCE/$env-port-forward.log" >&2
  return 1
}
status(){
  for env in dev qa prod; do
    printf '%s %s clusterIP=%s\n' "$env" "$(actual "$env")" "$(kubectl -n "$(namespace "$env")" get svc/right-of-way -o jsonpath='{.spec.clusterIP}')"
  done
}
promote(){
  local env="$1" tag="$2" label="$3" pr=""
  git_auth fetch origin "$BRANCH"
  git_auth switch -C "$BRANCH-$label" FETCH_HEAD
  sed -i -E "s|^([[:space:]]*newTag:).*|\1 $tag|" "$SYNC/deploy/overlays/$env/kustomization.yaml"
  git_auth add "deploy/overlays/$env/kustomization.yaml"
  git_auth commit -qm "Topic 2: $label $tag"
  git_auth push origin "$BRANCH-$label"
  echo "Review and merge scratch PR: $BRANCH-$label -> $BRANCH"
  for n in $(seq 1 145); do
    pr="$(gh pr list -R "$GITHUB_REPOSITORY" --base "$BRANCH" --head "$BRANCH-$label" --state merged --json url --jq '.[0].url // empty')"
    [ -n "$pr" ] && break
    sleep 3
  done
  test -n "$pr"
  printf '%s %s %s %s\n' "$label" "$env" "$tag" "$pr" >> "$EVIDENCE/promotion.log"
  wait_tag "$env" "$tag"
}
case "${1:-}" in
seed)
  mkdir -p "$TOPIC" "$SYNC" "$EVIDENCE"
  cp -a "$GITHUB_WORKSPACE/topic02/." "$TOPIC/"
  baseline="$(make_tag "$GITHUB_SHA")"
  printf 'TOPIC02_BASE=%s\n' "$baseline" >> "$GITHUB_ENV"
  bash "$TOPIC/scripts/stage-personalize.sh" grp01 script-repo synthetic default "$baseline" >/dev/null
  python -c 'import yaml' || python -m pip install pyyaml
  IMAGE="$IMAGE" BRANCH="$BRANCH" TOPIC="$TOPIC" python - <<'PY'
import os, pathlib, yaml
t=pathlib.Path(os.environ["TOPIC"])
for p in (t/'deploy').rglob("*.yaml"):
    p.write_text(p.read_text().replace("ghcr.io/script-repo/agentic-workshop-grp01",os.environ["IMAGE"]))
s=t/'deploy/base/service.yaml'
d=yaml.safe_load(s.read_text())
d['metadata'].pop('annotations',None)
d['spec']['type']='ClusterIP'
s.write_text(yaml.safe_dump(d,sort_keys=False))
f=t/'deploy/flux'
src=yaml.safe_load((f/'gitrepository.yaml').read_text())
src['spec'].update(url=f"https://github.com/{os.environ['GITHUB_REPOSITORY']}.git",interval='10s')
src['spec']['ref']['branch']=os.environ['BRANCH']
src['spec']['secretRef']['name']='topic02-scratch-git'
envs=list(yaml.safe_load_all((f/'kustomizations.yaml').read_text()))
for env in envs: env['spec']['interval']='10s'
reflect,policy,auto=yaml.safe_load_all((f/'image-automation.yaml').read_text())
reflect['spec']['interval']=auto['spec']['interval']='10s'
for ref in (auto['spec']['git']['checkout']['ref'],auto['spec']['git']['push']):
    ref['branch']=os.environ['BRANCH']
pathlib.Path(os.environ['RUNNER_TEMP'],'topic02-flux.yaml').write_text(yaml.safe_dump_all([src,*envs,reflect,policy,auto],sort_keys=False))
PY
  git init -qb "$BRANCH" "$SYNC"
  git_auth config user.name 'Topic 2 rehearsal'
  git_auth config user.email 'topic02@example.invalid'
  git_auth remote add origin "$origin"
  cp -a "$TOPIC/deploy" "$TOPIC/app" "$SYNC/"
  git_auth add .
  git_auth commit -qm 'Stage Topic 2 baseline'
  git_auth push -u origin "$BRANCH"
  printf '%s' "$GH_TOKEN" | docker login ghcr.io -u "$GITHUB_ACTOR" --password-stdin
  build "$baseline"
  kubectl -n flux-system create secret generic topic02-scratch-git --from-literal=username=x-access-token --from-literal=password="$GH_TOKEN"
  kubectl -n flux-system create secret docker-registry ghcr-read --docker-server=ghcr.io --docker-username="$GITHUB_ACTOR" --docker-password="$GH_TOKEN"
  for env in dev qa prod; do kubectl -n "$(namespace "$env")" create secret docker-registry ghcr-pull --docker-server=ghcr.io --docker-username="$GITHUB_ACTOR" --docker-password="$GH_TOKEN"; done
  kubectl apply -f "$RUNNER_TEMP/topic02-flux.yaml"
  for env in dev qa prod; do wait_tag "$env" "$baseline"; done
  forward dev 18801
  python "$TOPIC/scripts/check-build.py" --url http://127.0.0.1:18801 --build "$BUILD" --tag "$baseline"
  status | tee "$EVIDENCE/01-baseline.txt"
  ;;
dev)
  cd "$TOPIC"
  cp -a checkpoints/cp2-mvp/app/. app/
  rm tests/test_starter.py
  cp checkpoints/cp2-mvp/tests/test_mvp.py tests/
  cp checkpoints/cp3b-design/static.css app/
  sed -i 's/GREETING = "Vegetation Triage"/GREETING = "Vegetation Triage | Team Evergreen"/' app/main.py
  python -m unittest discover -s tests -v 2>&1 | tee "$EVIDENCE/02-tests.txt"
  git_auth fetch origin "$BRANCH"
  git_auth switch -C "$BRANCH" FETCH_HEAD
  cp -a app/. "$SYNC/app/"
  git_auth add app
  git_auth commit -qm 'Apply reviewed Topic 2 MVP and design'
  sha="$(git_auth rev-parse HEAD)"
  git_auth push origin "$BRANCH"
  good="$(make_tag "$sha")"
  build "$good"
  wait_tag dev "$good"
  wait_tag qa "$TOPIC02_BASE"
  wait_tag prod "$TOPIC02_BASE"
  git_auth fetch origin "$BRANCH"
  test "$(git_auth show -s --format=%an FETCH_HEAD)" = fluxcdbot
  test "$(git_auth diff --name-only "$sha" FETCH_HEAD)" = deploy/overlays/dev/kustomization.yaml
  kubectl -n flux-system get imagepolicy/right-of-way-grp01-dev -o jsonpath='{.status.latestRef.tag}' | grep -Fx "$good"
  forward dev 18801
  python scripts/check-build.py --url http://127.0.0.1:18801 --build "$BUILD" --tag "$good"
  test "$(curl -fsS -o /dev/null -w '%{http_code}' --data-urlencode batch@data/patrol-notes.csv http://127.0.0.1:18801/intake)" = 303
  curl -fsS "http://127.0.0.1:18801/?hazard=danger+tree" >"$EVIDENCE/03-dev.html"
  for expected in 'Team Evergreen' SYN-001 SYN-002 SYN-003; do grep -Fq "$expected" "$EVIDENCE/03-dev.html"; done
  status | tee "$EVIDENCE/03-dev-only.txt"
  printf 'TOPIC02_GOOD=%s\n' "$good" >> "$GITHUB_ENV"
  ;;
promote)
  promote qa "$TOPIC02_GOOD" dev-to-qa
  test "$(actual prod)" = "$IMAGE:$TOPIC02_BASE"
  promote prod "$TOPIC02_GOOD" qa-to-prod
  status | tee "$EVIDENCE/04-approved.txt"
  for tuple in qa:18802 prod:18803; do
    env="${tuple%:*}"; port="${tuple#*:}"
    forward "$env" "$port"
    python "$TOPIC/scripts/check-build.py" --url "http://127.0.0.1:$port" --build "$BUILD" --tag "$TOPIC02_GOOD"
  done
  bad="$(make_tag "$GITHUB_SHA")"
  sed -i 's/DRAFT: proposed by AI, approved by a person/WORKSHOP DEFECT: draft label missing/' "$TOPIC/app/main.py"
  build "$bad"
  wait_tag dev "$bad"
  promote qa "$bad" held-to-qa
  test "$(actual prod)" = "$IMAGE:$TOPIC02_GOOD"
  forward qa 18802
  curl -fsS --data-urlencode "batch@$TOPIC/data/patrol-notes.csv" http://127.0.0.1:18802/intake >/dev/null
  curl -fsS --data 'id=1&action=approve' http://127.0.0.1:18802/decision >/dev/null
  curl -fsS http://127.0.0.1:18802/export > "$EVIDENCE/05-rejected-draft.csv"
  grep -Fq 'WORKSHOP DEFECT' "$EVIDENCE/05-rejected-draft.csv"
  ! grep -Fq 'DRAFT: proposed by AI, approved by a person' "$EVIDENCE/05-rejected-draft.csv"
  echo 'NO-GO: approved synthetic CSV missing mandatory DRAFT stamp. Prod not promoted.' | tee -a "$EVIDENCE/promotion.log"
  promote qa "$TOPIC02_GOOD" qa-rollback
  test "$(actual prod)" = "$IMAGE:$TOPIC02_GOOD"
  status | tee "$EVIDENCE/06-rollback.txt"
  ;;
*) exit 2;;
esac
