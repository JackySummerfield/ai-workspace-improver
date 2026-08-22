# Capability Migration Matrix

This matrix prevents a migration from silently deleting user-visible behavior.
Every redesign must update both the decision and behavioral acceptance evidence.

| Legacy capability | Decision | Current replacement | Acceptance evidence |
| --- | --- | --- | --- |
| Review only unreviewed conversation segments | KEEP | Physical cursor ceilings plus logical-session identity mapping | Incremental and snapshot-ceiling tests |
| Reject a bad review without consuming conversations | RESTORE | Pending snapshots can be discarded without cursor advancement | Discard-state regression test |
| Copilot history review | KEEP | Noise-filtered, bounded Copilot parser and prioritized batches | Parser, redaction, noise-filter, and batching tests |
| Codex history review | REPLACE | Logical-session grouping with exact physical snapshot ceilings | Grouping, identity, incremental, and ceiling tests |
| Existing Skill trigger and workflow-gap analysis | RESTORE | Required semantic batch analysis plus current-asset reconciliation | Fixture with explicit Skill correction must produce an OPEN/RESOLVED classification |
| User correction and Skill failure detection | RESTORE | Prioritized `user-correction` and `explicit-pain` signals; model verifies meaning | Signal-priority tests plus end-to-end report acceptance |
| New Skill opportunity detection | RESTORE | Explicit and repeated-need analysis, reconciled against existing Todo | New-need fixture plus Todo de-duplication check |
| Knowledge nugget extraction | REPLACE | Create an accepted Todo follow-up before later knowledge admission | Report-to-Todo workflow check; no direct wiki edit during review |
| Cross-session project review | RESTORE | Cluster by project, outcome, reversal, and unfinished work | End-to-end review includes project findings when fixtures contain them |
| Memory health | REPLACE | Guidance, skills, personal wiki, and agent-asset health | Deep-audit report check |
| Wiki lint | REPLACE | `ai-workspace lint` plus targeted deep review | Lint fixtures and CLI tests |
| Token/cost review | REPLACE | Provider-neutral W3 with a current optional `ccusage` Codex adapter and an extensible source contract | Adapter, missing-provider, and cross-source contract tests |
| Copilot token estimate | DEPRECATE | Report missing exact coverage; never estimate cost | No-estimated-cost test |
| Immediate or automatic fixes | DEPRECATE | Accepted OPEN findings go to Todo Plan first | Report/Todo contract and explicit no-implementation rule |
| Full user-facing report | KEEP | Plain-language, decision-ready report rendered in the active conversation | Report quality validator plus user acceptance |
| Automatic asset edits or remote installation | DEPRECATE | Separate explicit authorization in a later task | Workflow and safety checks |
| Single monolithic review workflow | REPLACE | Main Skill routes focused W1–W5 workflows with explicit maturity | Router review plus workflow-specific validation |
| Multiple workflows in one review task | DEPRECATE | One task runs one workflow or one bounded batch; related work uses evidence-gated handoff into a later task | Orchestration contract and cross-task handoff tests |
| Deep asset audit after every five W1 reviews | DEPRECATE | Independent W2 `health_state.json`; explicit, substantial-asset-change, or user-configured cadence triggers only | Independent-state tests and rejection of legacy W1 cadence CLI |
| Skill-only improvement focus | EXPAND | W1 reviews collaboration gaps; W2 checks content health, asset drift, and repository hygiene across Skills, prompts, agents, guidance, workflows, and knowledge | Cross-asset, drift, and hygiene fixtures plus accepted Quick/Deep health checks |
| Token usage analysis as part of every review | REPLACE | W3 is an independent, provider-neutral beta workflow using reliable data only; Codex is the first adapter, not the scope boundary | Token adapter tests plus accepted cross-tool task-type report |
| Idea, experience, and AI bad-case capture | PLAN | W4 will compose personal knowledge and writing Skills after user admission | Roadmap design and future end-to-end acceptance |
| Improver's own continuous evolution | RESTORE | W5 maintains an evidence-backed roadmap without autonomous self-modification | Roadmap review acceptance and milestone checks |
