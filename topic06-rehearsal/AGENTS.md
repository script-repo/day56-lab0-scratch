# AGENTS.md: project instructions for OpenCode ([name])

> **[VERIFY]** Confirm the file name, where OpenCode looks for project instructions, and how any memory feature persists information against the lab's OpenCode version. If it is not picked up automatically, paste this file at the start of each session.

## What this project is
[One sentence from problem.md.] Source of truth: `spec.md`.

## How to work
- One task at a time; one commit per task. Run the acceptance checks after every task and report honestly.
- Simplest thing that satisfies the spec. No extra features or dependencies without saying why.
- Never edit `acceptance/` or `evals/` to make a failing check pass.
- Never commit secrets or real data. Work on a branch and open a pull request; do not push to `main`.

## Service conventions
- JSON over HTTP, `PORT` (default 8080), `GET /health` returns 200.
- Stack: [team decides]. Run command: [fill in].

## Decisions log
- (empty)

## Safety
- Security testing only against the team's own QA namespace and URL, as written in the Lab 5 prompt. If unsure, stop and ask.
