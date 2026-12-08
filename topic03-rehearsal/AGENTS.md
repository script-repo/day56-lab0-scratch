# Topic 03: One City, Many Voices (team __GRP__)
Synthetic-only workshop app. A fictional contact centre reviews classifications, suggested departmental routes, and source-grounded draft replies. No real names, addresses, resident information, official notices, external messages, dispatch, fees, policy or guarantees. Unknown, ambiguous, safety, legal and sensitive requests go to a human specialist without a draft or approval control.

Python stdlib HTTP + SQLite, Docker, GHCR, Kustomize and Flux. `python -m app.main` serves / and /health. `python -m unittest discover -s tests -v` uses no network by default.
- Starter is only the build badge and heading; avoid copying checkpoint solutions until the facilitator approves catch-up.
- `data/knowledge.json` is authored fictional service text. Inference, where enabled, proposes labels and an English translation; only curated reply text may enter any draft.
- Machine-assisted translation always labelled; own-language accuracy requires human review.
- Keep credentials out of files, outputs, prompts, and Git. No model-generated commands, no auto-merge or cluster access. Only the Pipeline Owner publishes and only the Proof Owner records promotion approval.

## Decisions log
- (empty)
