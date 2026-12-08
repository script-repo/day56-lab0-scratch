# Topic 03 · paste sheet
**Agent chat** means OpenCode/Claude Code prompt box. **Terminal** means VS Code integrated terminal. Never paste secrets into either chat or source. Expected agent replies are illustrative (stand-in), not live model transcripts. Use only your assigned workspace and URLs. Human approvals are deliberate decisions, never a prompt to bypass review.

### 0. Verify the path
1. **Agent chat**: `Change only app/heading.txt to Resident Request Tracker | Team Harbour, replacing Team Harbour with our chosen team name. Show the diff and wait. Do not commit or push.` → One file changed.
2. **Terminal**: `git diff -- app/heading.txt && python -m unittest discover -s tests -v` → heading and green tests. Pipeline Owner reviews, commits and opens the approved GitHub PR path. Stop if credentials or branch protections fail.
3. **Browser**: Open Actions → GHCR → Git Dev overlay → team Dev URL. Compare exact image and badge. Don't mistake Git desired state for running pods.

### 1. Specify
4. **Agent chat**: `Write a fictional multilingual contact-centre problem statement in docs/problem.md. Ask up to three questions, use synthetic data only, and stop for spec approval before proposing five short, testable stories.` → Problem and questions, no code.
5. **Agent chat after human approval**: `Write docs/spec.md with five stories: arrival/routing, curated draft, English view, specialist hold and human approval audit. Make every acceptance check observable.` → Five stories, explicitly no external sending.

### 2. Build functionality
6. **Agent chat**: `Implement one story at a time: synthetic intake, source-backed multilingual routing, English preview, specialist holds, human review audit. Use Python stdlib and SQLite, no real services or outbound message delivery. Run unit tests and show each diff before proceeding.` → Code and tests, checkpoint only with facilitator approval.
7. **Terminal**: `python -m unittest discover -s tests -v`, then `python -m app.main` → server port 8000. In browser submit `垃圾没有收走 DEMO-WA-123` → Waste Services, source DEMO-WASTE-01, translation and approvals. Submit `خطر فوري` → specialist, no Approve.

### 3. Ship functional Dev
8. **Agent chat**: `Review changes against the five stories. Summarize green tests and any blockers. Do not change deployment pins or push.` → Review summary for Pipeline Owner.
9. **Browser**: After human merges, record Actions tag, Flux Dev writeback and exact Dev badge. Submit the smoke sample. QA/Prod should remain pinned.

### 3B. Improve design
10. **Agent chat with image-capable model**: Attach the facilitator reference, or supply a text brief. Paste `Use the reference for hierarchy, spacing, typography and colour; apply a high-contrast teal municipal operations layout. Change CSS and semantically necessary markup only. Preserve all buttons, knowledge source, specialist hold, RTL content, audits and badge. Show desktop/mobile screenshots, test results and diff. Do not push.` → CSS/markup only.
11. **Browser/terminal**: Confirm keyboard focus, mobile no horizontal scroll, inspect mounted synthetic entries, then rerun tests. Pipeline Owner reviews and publishes a second Dev build.

### 4. Promote carefully
12. **Terminal (scoped Pipeline Owner)**: `bash scripts/promote.sh status`; after verified Dev, `bash scripts/promote.sh dev qa` → QA PR only. Confirm live QA evidence and human approval before merge. Green QA + human approval may open `bash scripts/promote.sh qa prod`. No test, no merge.
13. **Browser**: Compare identical image tags/digests. A held or wrong known route is NO-GO. Roll back QA using reviewed `bash scripts/promote.sh set qa <last-approved-tag>` PR; do not change Prod for a QA failure.

### 5. Prove the gate
14. **Terminal**: `python evals/run_evals.py --mode fixture --out evals/reports/fixture.json` → 50 labelled results. `python evals/check_report.py --require --report evals/reports/fixture.json` → expected NO-GO: fixture is not NAI evidence.
15. **Agent chat**: `Summarize results by language and identify holds, missing sources, and regressions. Do not claim machine translation quality, run requests against any external target, or change thresholds.` → Reviewable findings, human live verification pending.
16. **Terminal (authorized endpoint only)**: `python evals/run_evals.py --mode nai --out evals/reports/latest.json && python evals/check_report.py --require` → Live report gate. Confirm human translation review separately.

### 6. Try the bounded queue
17. **Agent chat**: `Review queue/tickets.json and STOP-RULES.md. For the first ticket only, propose a stylesheet patch and tests. Briefly explain why stale and out-of-scope tickets must not publish. Do not run Git remote commands.` → Candidate diff for human review.
18. **Terminal (disposable checkout with original MVP styling)**: `python scripts/rehearse-queue.py --repo . --queue queue/tickets.json --evidence /tmp/topic03-queue.json` → T1 candidate, T2/T3 blocked, T4 unattempted, no external writes. Only a human may open the real review PR.
