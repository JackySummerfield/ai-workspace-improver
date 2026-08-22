# Conversation Review Method and Report Contract

## Contents

1. Evidence hierarchy
2. Session analysis
3. Cross-session analysis
4. Current-state reconciliation
5. Report contract
6. Todo handoff

## Evidence hierarchy

Prioritize evidence in this order:

1. Explicit user correction, dissatisfaction, pain, or stated need.
2. Repeated behavior across independent sessions.
3. A session that ended without the requested outcome or required a reversal.
4. A current skill, project, guidance, or Todo file that confirms the issue.
5. Tool or health telemetry that explains a user-visible problem.

Do not promote raw counts, dirty files, token totals, or generic warnings unless
they change a real decision.

## Session analysis

For each session, answer briefly:

- What was the user trying to achieve?
- What was the final outcome?
- Did the user correct the assistant, repeat the request, or complain?
- Was a skill explicitly used? If so, did its documented workflow match what
  happened?
- Is there an unresolved project action, a reusable workflow, or a durable
  lesson?

Do not treat injected instructions, environment blocks, approval transcripts,
or tool output as user needs.

## Cross-session analysis

Cluster session notes by project and skill. Look for:

- the same correction appearing more than once;
- long or interrupted work caused by missing stop criteria;
- an explicit new-skill request;
- a workflow that users repeatedly have to remind the assistant to follow;
- a problem that was fixed later and should be marked resolved;
- a planned item that should be linked instead of recreated.

Prefer three strong findings over ten weak observations.

## Current-state reconciliation

Inspect the narrowest relevant current asset and classify each candidate:

- `OPEN`: current behavior still contains the problem.
- `PLANNED`: a Todo or project checklist already covers it.
- `RESOLVED`: current files or later sessions show a verified fix.
- `MONITOR`: keep only in the report; no Todo yet.
- `REJECTED`: duplicate, obsolete, or too speculative.

State what was inspected. Never infer that a historical complaint remains open
without checking the current asset.

## Report contract

Write in the user's language and use everyday wording. The default Chinese
structure is:

```markdown
## 一句话结论

[What matters most from this review, in one short paragraph.]

## 本期最值得关注

### R-01 — [Plain-language title]

- 发生了什么：[specific story, not a metric]
- 为什么重要：[effect on the user's work]
- 证据：[session IDs and inspected current asset]
- 当前状态：OPEN / PLANNED / RESOLVED / MONITOR
- 建议：[recommended next step]
- 不处理的影响：[concrete consequence]
- Todo 去向：[existing Plan or proposed review follow-up checklist]

## 项目与 Skill 进展

- [Important resolved progress, reversals, or linked existing plans.]

## 准备写入 Todo

- [Only OPEN findings; identify duplicates and existing Plans.]

## 技术附录

- [One-line source coverage and snapshot state.]
- [Only failed health checks or decision-relevant token information.]
```

Use at most five actionable `R-XX` items. Omit empty optional sections. Put
implementation details, raw counts, and provider terminology in the technical
appendix only when necessary.

Avoid unexplained terms such as `deterministic`, `exact-session`, `heuristic`,
`runtime incident`, or `unmanaged`. Translate them into plain consequences.

## Todo handoff

After report acceptance, create one review follow-up Plan for multiple OPEN
items. The linked project checklist should contain:

- finding title and status;
- redacted session references;
- current asset checked;
- recommended next action;
- acceptance criteria;
- dependencies or sequencing.

Link to an existing Plan instead of creating a duplicate. Do not add RESOLVED,
MONITOR, or REJECTED items to Todo. Do not implement the checklist during the
review conversation.
