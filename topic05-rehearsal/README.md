# Topic 05 - One Voice, Many Hands: The Chief of Staff

> ## SCAFFOLD / WIP - not built yet
> This folder only mirrors the *structure* of the finished topic package (`../01-day56/`). It holds **no application code, no data, no deploy files and no lab steps yet.**
> Every `TODO` below must be filled in by the facilitator team from the use-case write-up before attendees can pick this topic for real.
> The topic picker (`./start.sh`) marks it **WIP** and asks you to confirm before staging it.

## What this topic is
Source write-up: `../../facilitator/use-case-writeups-v1.md` (section 5).

**Pitch:** Talk to one Chief of Staff; it triages, delegates to specialist agents, keeps score on a task board, and asks you before anything leaves the building.

**What the app does.** A chat window with **one** agent: the Chief of Staff. The user says what they need ("Prepare a one-page brief on this week's storm response using these documents, and draft an update to the council liaison"). The Chief of Staff triages the request, creates tasks on a visible board, delegates to specialists (Researcher, Drafter, Analyst, Reviewer), tracks progress, enforces budgets, and reports back. Anything outbound (an email, a posted notice, an exported file) stops at an **approval gate**. Every message, delegation, tool call and decision is written to an audit log.

## What the finished package will contain (mirrors 01-day56)
| Path | Status | What goes here |
|---|---|---|
| AGENTS.md | skeleton | project rules every OpenCode agent reads |
| opencode.jsonc, compat/opencode-v1/opencode.json | copied from 01-day56 (generic) | private-endpoint provider + guard-rail permissions |
| .opencode/agents/ | filled by `agents/tools/apply-pack.sh` at staging | the six pack agents |
| .opencode/skills/ | TODO: topic skills | domain skills (01-day56 has 9; pack skills are added at staging) |
| .opencode/commands/ | TODO | /write-spec, /build-task, /run-evals, /pentest equivalents |
| pack-config/topic-skills.map | skeleton (empty) | which topic skills each pack agent may load |
| app/, tests/, Dockerfile, requirements.txt | TODO | Lab 0 hello app and tests |
| .github/workflows/ | TODO | test -> build -> push to GHCR |
| deploy/base, deploy/overlays/{dev,qa,prod}, deploy/flux/ | TODO | Kustomize + Flux objects |
| scripts/ | catch-up.sh, stage-personalize.sh, use-opencode-v1.sh copied (generic); promote.sh, smoke.sh, run-queue.sh TODO | see scripts/README.md |
| data/ | TODO | SYNTHETIC data only |
| evals/, findings/, queue/, labs/, docs/ | TODO | Lab 4-6 materials |
| checkpoint branches cp1-cp6 | TODO | built by the facilitator from a dry run |

## Tokens replaced at staging
Double-underscore tokens (written as two underscores, the name, two underscores) are replaced by `scripts/stage-personalize.sh`: `GRP` (grp01..grp04), `GITHUB_ORG` (lowercased), `NAI_MODEL`, `METALLB_POOL`, `SEED_TAG`.

## TODO checklist
- [ ] Lab guide for this topic (no lab steps have been written; do not infer them from 01-day56)
- [ ] Spec skeleton and acceptance checks
- [ ] Synthetic data set
- [ ] Reference app + checkpoint branches
- [ ] Review by Daemon / facilitators
