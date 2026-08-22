---
name: ai-workspace-improver
description: 'Continuous-improvement workflow hub for a personal AI workspace: review unreviewed Copilot and Codex conversations; audit Skills, prompts, custom agents, global guidance, and knowledge structure; analyze token-heavy task patterns and AI harness efficiency; organize accepted ideas, lessons, and AI bad cases; and review the improver roadmap. Use for daily review, conversation review, skill review, prompt review, agent audit, token analysis, AI usage optimization, knowledge capture, bad-case review, workspace health, roadmap review, 每日回顾, 对话复盘, 自我改进, 技能优化, prompt优化, agent复盘, token分析, 省token, 经验整理, AI bad case, 工作区诊断, or AI 资产复盘.'
---

# AI Workspace Improver

Route each request to one focused improvement workflow. Keep conversation review
as the primary feedback loop, but do not treat it as the entire product.

## Workflow routing

| User intent | Workflow | Maturity | Instructions |
| --- | --- | --- | --- |
| Daily review, conversation review, project or Skill pain | W1 Conversation & Collaboration Review | Stable core | [w1-conversation-review.md](workflows/w1-conversation-review.md) |
| Check AI asset quality, conflicts, drift, synchronization, or workspace hygiene | W2 AI Asset Health Check | Beta | [w2-asset-audit.md](workflows/w2-asset-audit.md) |
| Token use, expensive task types, model/context/harness efficiency | W3 Token Efficiency Review | Beta | [w3-token-efficiency.md](workflows/w3-token-efficiency.md) |
| Organize an accepted idea, lesson, AI bad case, note, or post | W4 Knowledge & Content Distillation | Planned | Do not claim an integrated workflow yet; follow the roadmap and compose existing knowledge/writing Skills when explicitly requested |
| Review this Skill's quality, gaps, priorities, or roadmap | W5 Improver Evolution Review | Beta | [w5-improver-evolution.md](workflows/w5-improver-evolution.md) |

## Workflow orchestration

- Run exactly one workflow per task. Read only that workflow file; never execute
  multiple workflows as sections of one report.
- Route a broad `daily review` to W1. If the user requests several workflows,
  explain the proposed order, run only the first one, and leave the others as
  optional follow-up tasks.
- Process one bounded batch when a workflow's source is too large for one task.
  Resume in a later task only through that workflow's persisted checkpoint. If
  resumable state is not implemented, narrow the scope and state what remains.
- Treat W1, W3, and W4 as independent lenses over related recent conversations:
  W1 reviews collaboration, W3 starts from reliable token telemetry and uses
  bounded chat evidence for attribution, and W4 distills only user-selected
  material. Never let one workflow advance another workflow's review state.
- Run W2 independently on explicit request, after substantial asset change, or
  at an agreed cadence. Do not run it automatically after W1.
- Run W5 only from accepted workflow outputs, meaningful user corrections,
  milestone evidence, or an agreed review threshold. Do not run W5 after every
  workflow completion.
- At completion, suggest at most two related workflows only when current
  evidence makes them useful. Explain the signal, proposed scope, and expected
  decision; require a new task and user confirmation instead of continuing
  automatically.
- Store accepted outcomes and future work in Todo. Keep operational cursors and
  batch checkpoints in workflow-local state, never in Todo or raw chat archives.

If a request targets W4, explain that the integrated workflow is planned. Use
`personal-knowledge` for admitted ideas, notes, and Todo; use `article-writer`
for user-confirmed personal material; and use `article-curator` for external
sources. Do not bulk-mine conversations into publishable content.

## Shared rules

- Match the user's language and lead with user-visible outcomes.
- Use plain language. Translate internal implementation terms into practical
  consequences.
- Ground findings in conversation evidence, current assets, or reliable usage
  data. Distinguish direct evidence from inference.
- Inspect only the context required by the selected workflow. Never preload
  full knowledge corpora or all historical chats.
- Never persist raw chats, commands, tool output, credentials, tokens, or
  vendor-internal memory in reports, Todo, wiki, or Git.
- Never turn a count into a recommendation without explaining the task and the
  user impact behind it.
- During a review, do not immediately fix every discovered asset. Save accepted
  unresolved work to Todo first, then implement it in a later focused task.
- Do not install tools, start services, schedule work, modify unrelated assets,
  commit, push, publish, or export unless the user authorizes that action.
- Preserve unrelated edits and current review state. Never reset, clean,
  rebase, force-push, or overwrite ambiguous user data.

## Shared workspace locations

- Managed components: `workspace.toml`
- Global guidance source: `guidance/global.md`
- Workspace-wide README standard: `vault/policies/readme-conventions.md`
- Repository lifecycle rules: `vault/policies/repository-conventions.md`
- Todo index: `vault/todos/todos.md`
- Todo project checklists: `vault/todos/projects/`
- Skill roadmap: [docs/roadmap.md](docs/roadmap.md)
- Review lifecycle: [docs/review-lifecycle.md](docs/review-lifecycle.md)
- Conversation review state: `review_state.json` and `reviews/`
- Accepted review index: `reviews/index.json`
- Accepted W2 check metadata and optional cadence: `health_state.json`

When creating or reviewing a user-facing README, read the Workspace-wide README
standard. When creating a new Skill, also read
[skill-creation-conventions.md](references/skill-creation-conventions.md); it
adds Skill-specific mature open-source requirements and does not replace the
workspace-wide standard.

## Capability integrity

Before changing a workflow, read
[migration-matrix.md](references/migration-matrix.md) and the relevant workflow
file. Preserve, replace, or explicitly deprecate every user-visible behavior,
then validate behavior rather than only file parsing.

No scheduler, daemon, external service, automatic install, automatic fix,
auto-commit, or auto-publish is part of this Skill.
