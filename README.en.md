<div align="center">

# 🔄 AI Workspace Improver

#### Learn from real usage and continuously improve a personal AI workspace

![GitHub Copilot](https://img.shields.io/badge/GitHub_Copilot-Compatible-000?style=for-the-badge&logo=githubcopilot&logoColor=white)
![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-Compatible-111?style=for-the-badge&logo=openai&logoColor=white)
![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

[Choose a Workflow](#-choose-a-workflow) · [Quick Start](#-quick-start) · [Reports and Acceptance](#-reports-and-acceptance) · [Roadmap](#-roadmap)

[中文](README.md) · English

</div>

---

`ai-workspace-improver` is the continuous-improvement entry point for a personal AI workspace. It learns from conversation history and current assets, identifies real friction, analyzes token use, and routes reusable lessons to the right knowledge or content workflow.

Its operating model is simple: handle one problem domain at a time, deliver a decision-ready report, and save accepted unresolved work to Todo. Review and implementation stay separate so long tasks do not end half-finished when context runs short.

## 📋 Choose a Workflow

| Workflow | Use it when you need to | Outcome | Maturity |
|----------|-------------------------|---------|----------|
| **W1 Conversation & Collaboration Review** | Review recent conversations, projects, or Skill usage | User friction, repeated corrections, asset gaps, and new needs | **Stable core** |
| **W2 AI Asset Health Check** | Inspect Skills, prompts, agents, guidance, docs, and repository state | Conflicts, redundancy, synchronization drift, and hygiene issues | **Beta** |
| **W3 Token Efficiency Review** | Find expensive tasks and testable ways to reduce token use | Usage patterns, likely causes, and optimization experiments | **Beta** |
| **W4 Knowledge & Content Distillation** | Organize selected ideas, lessons, or AI bad cases | Todo, durable notes, or content drafts | **Planned** |
| **W5 Improver Evolution Review** | Review this Skill's capabilities, priorities, and Roadmap | Maturity decisions and future work | **Beta** |

Each task runs one Workflow. W1, W3, and W4 may inspect conversations from the same period, but keep independent state. W2 can run independently or on an agreed cadence. W5 runs after meaningful feedback or milestones. Another Workflow is suggested only when current evidence supports a useful follow-up in a new task.

See the [Roadmap](docs/roadmap.md#workflow-关系与执行模型) for the full relationship model.

## 🚀 Quick Start

### Install

```bash
# Windows
git clone https://github.com/JackySummerfield/ai-workspace-improver.git "%USERPROFILE%\.agents\skills\ai-workspace-improver"

# macOS / Linux
git clone https://github.com/JackySummerfield/ai-workspace-improver.git ~/.agents/skills/ai-workspace-improver
```

Requirements are Python 3.10+ and an AI assistant that can read the local conversations or workspace files in scope. W3 also needs reliable token telemetry; the current adapter can use a user-installed `ccusage` to read Codex sessions. W2 does not require conversation history.

### Describe the outcome you want

```text
Daily review

Run a W2 Targeted Deep Health Check on ai-workspace-improver; report only

Analyze which recent tasks used the most tokens and propose testable experiments

Organize the lessons and AI bad cases from this project
```

`Daily review` routes to W1. W4 remains Planned; for now, the Skill explicitly composes existing knowledge and writing Skills instead of pretending that an integrated Workflow exists.

## ✅ Reports and Acceptance

A useful report explains what happened, why it matters, whether the issue still exists, what to do next, and the practical cost of doing nothing. Counts and internal terminology never replace the conclusion.

- **Accept**: save unresolved work to Todo, then advance that Workflow's state.
- **Revise**: keep the current analysis range and improve the report from feedback.
- **Reject**: do not consume pending conversations or record acceptance.

W1 reviews only conversations not covered by an accepted report and splits long sources into bounded batches. Every Workflow owns its state and never advances another Workflow's cursor. Review tasks do not quietly edit other assets; implementation happens later, one Todo item at a time.

## 🔐 Privacy and Boundaries

- Raw chats, commands, tool output, credentials, and tokens never enter reports, Todo, or Git.
- Missing reliable telemetry is stated directly; character counts are never presented as tokens.
- No automatic installs, services, asset fixes, commits, pushes, or publishing.
- Workspace health becomes a main finding only when it affects real work or requires a decision.

## 🗺️ Roadmap

The current goal is to make five focused Workflows reliable and interoperable: broaden W1's asset-gap detection; validate W2 content, synchronization, and hygiene checks; make W3 extensible across Codex, Hermes, and other adapters; build W4 by composing existing knowledge and writing Skills; and use W5 to keep priorities evidence-based.

See the [AI Workspace Improver Roadmap](docs/roadmap.md) for milestones, acceptance criteria, and deliberate non-goals.

## 🛠️ Development and Validation

```bash
python -m unittest discover -s tests -v
python scripts/validate_review_report.py reviews/review_YYYY-MM-DD.md
python scripts/collect_chat_history.py --state-summary
```

Core compatibility decisions and project history remain in the [capability migration matrix](references/migration-matrix.md) instead of interrupting the user guide.

## License

MIT License. See [LICENSE](LICENSE).
