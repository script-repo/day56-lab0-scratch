# Five acceptance stories
1. One synthetic request decomposes into named specialist tasks.
2. The live board shows queue, running, needs approval, done and blocked, with a source per output.
3. An outbound-style draft enters the local mock outbox only after browser review. Rejection records manual rework.
4. The report lists completed and blocked tasks, source IDs and decisions, and enforces step, wall-time, depth and output limits.
5. An append-only audit has actor, action, task, result and time. No external sends or arbitrary tools.
