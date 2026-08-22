# W3 — Token Efficiency Review

## Maturity

Beta. W3 is provider-neutral by design, but the current implementation only
ships a Codex adapter backed by an already-installed local `ccusage`. Additional
adapters, including Hermes when it enters the workspace, are roadmap work.
Automatic cross-tool task aggregation is not yet supported.

## Goal

Explain which real task types across the user's AI tools consume the most
reliably measured token volume, why they are expensive, and which model,
context, Skill, prompt, agent, or harness change could reduce waste without
materially reducing output quality.

## Guardrails

- Never install `ccusage` or another telemetry tool automatically.
- Never estimate tokens or cost for any uncovered tool from message counts,
  characters, or another tool's usage profile.
- Never expose raw prompts, chat text, credentials, or private content in the
  report.
- Do not recommend a cheaper model from price alone. Consider task risk,
  reasoning difficulty, tool use, validation needs, and context reuse.
- Separate measured facts from inferred causes and proposed experiments.

## Steps

### 1. Establish coverage

```bash
python "{{SKILL_FOLDER}}/scripts/collect_token_usage.py" --json
```

The current collector checks Codex only. Report that implementation boundary,
whether exact Codex session records are available, how many records are
unattributed, and the represented time range when known. List every requested
but unsupported tool, such as Hermes, as a coverage gap. Do not imply that the
analysis method itself is Codex-only. If no requested tool has reliable session
data, stop and explain the manual prerequisite; do not fabricate an analysis.

Keep collection behind a source-adapter boundary. Future adapters should emit a
shared contract containing tool, session ID, model, time range, token metrics,
optional cost, and attribution confidence so the remaining W3 steps do not need
to be rewritten for each AI tool.

### 2. Identify decision-relevant sessions

Within each covered tool, start with a small set: highest total volume, highest
output or reasoning share, and any session the user explicitly names. Preserve
the tool identity when comparing or aggregating sessions. Do not dump all token
fields.

Use bounded conversation evidence to understand the task behind those session
IDs. Keep this analysis independent from W1 review state: do not finalize,
discard, or otherwise consume conversation-review snapshots for a token-only
request.

### 3. Classify task patterns manually and conservatively

Use user-visible categories such as:

- large repository or file audit;
- long planning or requirement interview;
- web research and fact verification;
- implementation plus repeated test/fix cycles;
- document, image, or media generation;
- multi-agent or multi-tool coordination;
- repeated environment, network, or permission recovery.

Aggregate only sessions whose task can be identified with confidence. Put
unknown sessions in `Unclassified`; never force every record into a category.

### 4. Diagnose the cause before recommending savings

Check whether high use came from:

- unnecessarily broad context or repeated rereading;
- a workflow that mixed planning, implementation, and review in one task;
- repeated tool failures or permission recovery;
- missing scripts, templates, Skills, or indexes;
- verbose output that did not improve decisions;
- using a high-capability model for mechanical work;
- poor task boundaries that prevented cache or context reuse;
- legitimate complexity where reducing tokens would reduce quality.

### 5. Recommend harness changes as experiments

Possible changes include bounded batching, index-first retrieval, smaller
focused tasks, model routing, concise report contracts, reusable scripts,
dedicated Skills, role isolation, subagents with narrow context, explicit stop
conditions, and separating review from implementation.

For each recommendation, state:

- which measured task pattern it addresses;
- expected quality tradeoff;
- smallest experiment;
- success metric, such as lower median session tokens at unchanged acceptance
  quality;
- when to stop or revert.

Do not promise a savings percentage without a controlled before/after test.

## Output

Use this user-facing structure:

1. One-sentence conclusion.
2. Coverage and limitations by AI tool.
3. Top token-consuming task types, with examples and confidence.
4. Why those tasks are expensive.
5. Ranked harness or AI-usage experiments.
6. Already-efficient or legitimately expensive work that should not be cut.
7. Accepted follow-up Todo destinations.

Save accepted experiments to Todo; do not rewrite Skills, prompts, agents, or
guidance during the token review itself. If the expensive sessions cannot be
explained without a broader collaboration review, offer a bounded W1 follow-up
as a new task. Suggest W4 only when the user has accepted a specific experiment,
lesson, or bad case worth preserving; never continue into either workflow
automatically.
