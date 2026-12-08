# Spec: [name]

**Service shape:** one HTTP service, JSON in and out, port from `PORT` (default 8080), `GET /health` returns 200, one simple data store.

## User stories and acceptance checks
### Story 1: [title]
As [who], I want to [what] so that [why].

Acceptance (runnable): [HTTP call and expected status/body, for example `POST /things` with `{...}` returns 201 and `status` equals `new`]
- [ ] 

### Story 2: [title]
As [who], I want to [what] so that [why].

Acceptance (runnable):
- [ ] 

### Story 3: [title]
As [who], I want to [what] so that [why].

Acceptance (runnable):
- [ ] 

(Add Story 4 and Story 5 only if the MVP still fits in about 90 minutes of agent time.)

## Data model sketch
```
[Thing]
  id, [field], [field]
```

## API / UI outline
| Method + path | Purpose | Success | Errors |
|---|---|---|---|
| `GET /health` | liveness | 200 | |
| | | | |

## Non-goals
- 
- 
- 

## Done means
- Every check passes against `BASE_URL`.
- Every `### Story N` has a matching `test_storyN_*` in `acceptance/`.
