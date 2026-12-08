# Topic 03 · One City, Many Voices
Also titled **Resident Request Tracker**. A fictional multilingual municipal contact centre, with synthetic requests and a human-reviewed outbox that never transmits anything.

**Status: rehearsal candidate.** Local staging, functional HTTP and browser, quality fixtures and queue controls verified. Live NKP, MetalLB, NAI, deployment credentials and real workshop agents still need facilitator validation. See [facilitator runbook](docs/facilitator-runbook.md) and [numbered prompt sheet](labs/prompt-sheet.md).

- Starter root: heading and build badge for Lab 0.
- `checkpoints/cp1-spec/`: five acceptance stories.
- `checkpoints/cp2-mvp/`: working Python/SQLite application with optional NAI adapter and deterministic fixture mode.
- `checkpoints/cp3b-design/`: CSS-only reference design, with unchanged app controls.
- `deploy/`: isolated dev, qa and prod; only Dev tracks image tags automatically.
- `evals/`: 50 labelled cases, separate fixture/live reports, strict live-only gate.
- `queue/`: local bounded development rehearsal, no remote writes.
