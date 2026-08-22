# Review lifecycle

This document defines the small amount of state needed to connect conversation
review, Todo handoff, and W5 evidence without storing raw chat content.

## State meanings

| State | Meaning | Cursor advances? | W5 may use it? |
| --- | --- | --- | --- |
| `pending` | A bounded snapshot exists and its report still needs user acceptance. | No | No |
| `accepted` | The user accepted the report and a Todo reference was persisted. | Yes, to the snapshot ceiling | Yes |
| `rejected` | The report was rejected; the conversations remain available for a later review. | No | No |

The operational cursor remains in `review_state.json`. The lifecycle index is
`reviews/index.json`; it stores only report ID, local report path, state, times,
and Todo reference. It never stores transcript text.

## Allowed transitions

```text
pending ── user requests revision ──> pending
pending ── user rejects report ─────> rejected
pending ── user accepts + Todo ──────> accepted ──> cursor ceiling advances
```

The public transition for acceptance is:

```bash
python scripts/collect_chat_history.py \
  --accept-review REVIEW_ID \
  --todo-ref "P-XX / projects/example" \
  --report-path "reviews/review_YYYY-MM-DD.md"
```

`--finalize-review` is no longer a public transition because advancing a cursor
without an explicit Todo handoff would make an untracked conclusion look
accepted.

## File classification

| File or path | Role | W5 treatment | Cleanup policy |
| --- | --- | --- | --- |
| `review_state.json` | Physical cursor, logical-session mapping, pending snapshot ceilings | Read only for operational context | Retain as local state; do not publish |
| `reviews/index.json` | Lifecycle registry for review snapshots | Read only `accepted` records | Retain as local state; do not publish |
| `reviews/review-*.md` | Metadata-only audit copies tied to snapshots | Follow the index status | Retain until an explicit retention rule exists |
| `reviews/review_YYYY-MM-DD.md` | Older manually saved report copies | Unindexed files are not accepted evidence | Keep for audit until manually classified |
| `review_state_before_*.json` | Migration or recovery backup | Never treat as a report | Keep until recoverability and retention are confirmed |
| `__pycache__/` | Generated runtime residue | Ignore | Safe cleanup only after confirming it is generated residue |

Existing files without a lifecycle record are deliberately not backfilled as
`accepted` automatically. A later review can explicitly classify them if their
acceptance and Todo handoff can be verified.
