# W1 — Conversation and Collaboration Review

## Goal

Review only unaccepted Copilot and Codex conversation ranges. Explain what they
reveal about projects, user friction, managed AI assets, unmet needs, and
reusable lessons. Treat health and token data as supporting evidence, not the
main deliverable.

## Review scope

Look for evidence about all relevant AI workspace asset types, not only Skills:

- Skills: triggers, instructions, missing steps, unsafe or wasteful behavior;
- prompts and reusable instructions: missing patterns, duplication, or unclear
  input/output contracts;
- custom agents: role gaps, wrong permissions, weak handoffs, or unnecessary
  duplication;
- global guidance: repeated user corrections that should become stable
  cross-project behavior;
- projects: interruptions, reversals, over-expansion, unmet decisions, and
  useful stopping choices;
- new opportunities: repeated needs that may justify a Skill, prompt, agent,
  workflow, or knowledge entry.

Do not recommend a new asset merely because an idea appeared once. Apply the
workspace reuse and non-overengineering rules.

## Review state contract

`review_state.json` stores only physical transcript positions, logical-session
identity mappings, pending snapshot ceilings, and review counters.

- `--prepare-review` creates a pending snapshot without consuming sessions.
- `--render-review REVIEW_ID` reads only lines captured by that snapshot.
- `--accept-review REVIEW_ID --todo-ref TODO_REF` records acceptance, the Todo
  handoff, and captured cursor advancement as one transition.
- `--discard-review REVIEW_ID` rejects a poor report without advancing state.
- Never reset review state to simplify implementation. Inspect
  `--state-summary` before any recovery action.

Ignored local state may contain metadata and redacted conclusions only:

- `review_state.json`
- `reviews/`
- `reviews/index.json` — lifecycle index; only records marked `accepted` are
  valid downstream evidence for W5.
- `deferred_opportunities.md`
- `skill_change_log.md`

## Steps

### 1. Inspect state and prepare a prioritized index

```bash
python "{{SKILL_FOLDER}}/scripts/collect_chat_history.py" --state-summary
python "{{SKILL_FOLDER}}/scripts/collect_chat_history.py" \
  --source all --lookback-days 90 --max-message-chars 500 \
  --batch-size 6 --prepare-review
```

Resume a relevant pending snapshot instead of creating a duplicate. Discard a
stale or failed report without advancing its conversations.

### 2. Analyze every bounded batch

Read [review-analysis.md](../references/review-analysis.md) completely, then
render batches in order:

```bash
python "{{SKILL_FOLDER}}/scripts/collect_chat_history.py" \
  --render-review REVIEW_ID --batch N --batch-size 6 \
  --max-message-chars 500
```

For each logical session, determine only what evidence supports:

- the user's goal and final outcome;
- corrections, dissatisfaction, repetition, or abandoned work;
- which Skill, prompt, agent, or guidance behavior helped or failed;
- project decisions, reversals, risks, and unfinished follow-up;
- repeated work that may justify a reusable AI asset;
- durable lessons worth a later knowledge-admission decision.

Review every batch before claiming complete coverage. Cluster evidence across
sessions; explicit corrections outrank inferred friction and raw counts.

If the snapshot is too large for one task, analyze one bounded batch, save only
a redacted checkpoint, and stop without finalizing the snapshot. Continue the
same pending snapshot in a later task. Do not carry raw batch content through
Todo or claim full coverage from a partial batch.

### 3. Reconcile with current reality

Inspect only the relevant current asset and Todo entry. Classify candidates as:

- `OPEN`: still unresolved and suitable for Todo;
- `PLANNED`: already present in Todo;
- `RESOLVED`: later sessions or current assets show a verified fix;
- `MONITOR`: useful but too weak or one-off for action;
- `REJECTED`: stale, duplicate, or not worth retaining.

For AI asset opportunities, explicitly name the proposed type—Skill, prompt,
custom agent, guidance, or knowledge—and explain why that type is lighter and
more reusable than the alternatives.

### 4. Run supporting checks

```bash
bin/ai-workspace status
bin/ai-workspace doctor
bin/ai-workspace lint --json
bin/ai-workspace apply --dry-run
```

Put successful checks in one appendix sentence. Promote a health issue only
when it affects real work or requires a decision.

Do not turn W1 into a full token review. If repeated retries, broad context, or
another costly pattern materially affects a finding, offer a bounded W3 review
as a new task and explain which sessions or task types it would examine.

If an accepted finding contains a durable idea, lesson, or AI bad case, offer a
bounded W4 handoff as a new task. Suggest W2 only when current evidence points
to asset drift or when an independent health-check cadence is due. Do not run
any related workflow automatically.

### 5. Deliver and validate the report

Use the exact contract in
[review-analysis.md](../references/review-analysis.md). Default to three to five
important findings and render the complete report in the active conversation.

Save a redacted copy under `reviews/review_YYYY-MM-DD.md`, then run:

```bash
python "{{SKILL_FOLDER}}/scripts/validate_review_report.py" \
  "{{SKILL_FOLDER}}/reviews/review_YYYY-MM-DD.md"
```

### 6. Save accepted follow-up before finalizing

After acceptance:

1. Read the Todo index and only relevant linked project notes.
2. Link existing Plans instead of duplicating them.
3. For multiple new findings, add one dated review follow-up Plan and one
   project checklist.
4. Store redacted conclusions, evidence references, next actions, and
   acceptance criteria—not chat excerpts.
5. Do not implement findings in this review task.
6. Verify Todo formatting and workspace status.
7. Accept the snapshot only after Todo capture succeeds:

   ```bash
   python "{{SKILL_FOLDER}}/scripts/collect_chat_history.py" \
     --accept-review REVIEW_ID \
     --todo-ref "P-XX / projects/example" \
     --report-path "reviews/review_YYYY-MM-DD.md"
   ```

   This records the accepted status and advances the cursor ceiling together.

If the user requests revision, keep the same pending snapshot. If the report is
rejected, discard it without advancing state.

## Compatibility

Keep `--mark-reviewed`, `--state-file`, `--max-assistant-chars`, and
`parse_transcript` for legacy callers until the roadmap explicitly removes
them.
