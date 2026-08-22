"""Validate the public workflow router and roadmap structure."""

from __future__ import annotations

import re
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = SKILL_ROOT.parents[1]


class WorkflowArchitectureTests(unittest.TestCase):
    def test_router_links_existing_active_workflows(self) -> None:
        skill_text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        linked = re.findall(r"\]\((workflows/[^)]+\.md)\)", skill_text)
        self.assertEqual(
            linked,
            [
                "workflows/w1-conversation-review.md",
                "workflows/w2-asset-audit.md",
                "workflows/w3-token-efficiency.md",
                "workflows/w5-improver-evolution.md",
            ],
        )
        for relative in linked:
            self.assertTrue((SKILL_ROOT / relative).is_file(), relative)

    def test_planned_workflow_is_not_presented_as_implemented(self) -> None:
        skill_text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("W4 Knowledge & Content Distillation | Planned", skill_text)
        self.assertIn("Do not claim an integrated workflow yet", skill_text)

    def test_roadmap_covers_every_routed_workflow(self) -> None:
        roadmap = (SKILL_ROOT / "docs" / "roadmap.md").read_text(encoding="utf-8")
        for workflow_id in ("W1", "W2", "W3", "W4", "W5"):
            self.assertIn(workflow_id, roadmap)
        self.assertIn("明确不做", roadmap)

    def test_roadmap_uses_the_same_structure_for_every_workflow(self) -> None:
        roadmap = (SKILL_ROOT / "docs" / "roadmap.md").read_text(encoding="utf-8")
        self.assertEqual(roadmap.count("#### 定位"), 5)
        self.assertEqual(roadmap.count("#### 当前能力"), 5)
        self.assertEqual(roadmap.count("#### 下一步"), 5)
        self.assertEqual(roadmap.count("#### 升级条件"), 5)
        self.assertIn("## Workflow 总览", roadmap)
        self.assertIn("## 整体优先级", roadmap)

    def test_orchestration_keeps_workflows_separate_and_handoffs_evidence_gated(self) -> None:
        skill_text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        roadmap = (SKILL_ROOT / "docs" / "roadmap.md").read_text(encoding="utf-8")
        self.assertIn("Run exactly one workflow per task", skill_text)
        self.assertNotIn("run them as separate sections", skill_text)
        self.assertIn("Never let one workflow advance another workflow's review state", skill_text)
        self.assertIn("suggest at most two related workflows", skill_text)
        self.assertIn("evidence-gated handoff", roadmap)
        self.assertIn("一个任务只执行一个 Workflow", roadmap)
        self.assertIn("workflow-local state", roadmap)

    def test_roadmap_keeps_the_canonical_workflow_relationship_diagram(self) -> None:
        roadmap = (SKILL_ROOT / "docs" / "roadmap.md").read_text(encoding="utf-8")
        self.assertIn("```mermaid\nflowchart LR", roadmap)
        for relationship in (
            'H["近期历史会话"] --> W1["W1 协作复盘"]',
            'H --> W3["W3 Token 效率"]',
            'H --> W4["W4 知识与内容整理"]',
            'T["Token telemetry"] --> W3',
            'A["当前 AI 资产"] --> W2["W2 资产健康检查"]',
            'W1 --> R["已验收报告与 Todo"]',
            "W2 --> R",
            "W3 --> R",
            "W4 --> R",
            'R --> W5["W5 Improver 演进评审"]',
        ):
            self.assertIn(relationship, roadmap)
        self.assertIn("不表示这些 Workflow 会在同一任务中自动串联执行", roadmap)

    def test_w5_is_downstream_governance_not_an_automatic_chain(self) -> None:
        workflow = (SKILL_ROOT / "workflows" / "w5-improver-evolution.md").read_text(encoding="utf-8")
        roadmap = (SKILL_ROOT / "docs" / "roadmap.md").read_text(encoding="utf-8")
        self.assertIn("not an\nautomatic W5 invocation", workflow)
        self.assertIn("不在每次完成后自动运行", roadmap)

    def test_review_lifecycle_has_explicit_acceptance_and_w5_boundary(self) -> None:
        skill_text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        w1 = (SKILL_ROOT / "workflows" / "w1-conversation-review.md").read_text(encoding="utf-8")
        w5 = (SKILL_ROOT / "workflows" / "w5-improver-evolution.md").read_text(encoding="utf-8")
        lifecycle = (SKILL_ROOT / "docs" / "review-lifecycle.md").read_text(encoding="utf-8")
        self.assertIn("docs/review-lifecycle.md", skill_text)
        self.assertIn("--accept-review REVIEW_ID --todo-ref TODO_REF", w1)
        self.assertIn("reviews/index.json", w1)
        self.assertIn("explicitly `accepted`", w5)
        for state in ("pending", "accepted", "rejected"):
            self.assertIn(f"`{state}`", lifecycle)
        self.assertIn("--report-path", lifecycle)
        self.assertIn("Unindexed files are not accepted evidence", lifecycle)

    def test_w2_health_model_covers_conflict_drift_and_hygiene(self) -> None:
        roadmap = (SKILL_ROOT / "docs" / "roadmap.md").read_text(encoding="utf-8")
        workflow = (SKILL_ROOT / "workflows" / "w2-asset-audit.md").read_text(encoding="utf-8")
        for concept in ("内容健康", "同步一致性", "仓库卫生"):
            self.assertIn(concept, roadmap)
        for concept in ("Content health", "Synchronization and drift health", "Repository hygiene"):
            self.assertIn(concept, workflow)
        self.assertIn("does not mean\ngarbage", workflow)
        self.assertIn("不直接删除或批量修复", roadmap)

    def test_w2_cadence_is_independent_from_w1_review_counts(self) -> None:
        skill_text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        workflow = (SKILL_ROOT / "workflows" / "w2-asset-audit.md").read_text(encoding="utf-8")
        roadmap = (SKILL_ROOT / "docs" / "roadmap.md").read_text(encoding="utf-8")
        readme = (SKILL_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("health_state.json", skill_text)
        self.assertIn("W1\n`review_state.json` must never determine or record W2 cadence", workflow)
        self.assertIn("explicit", workflow)
        self.assertIn("asset-change", workflow)
        self.assertIn("cadence", workflow)
        self.assertIn("不再由 W1 review 次数触发 W2", roadmap)
        self.assertNotIn("five-review cadence", workflow)
        self.assertNotIn("每五次已验收复盘", readme)

    def test_w3_keeps_a_provider_neutral_expansion_path(self) -> None:
        roadmap = (SKILL_ROOT / "docs" / "roadmap.md").read_text(encoding="utf-8")
        workflow = (SKILL_ROOT / "workflows" / "w3-token-efficiency.md").read_text(encoding="utf-8")
        self.assertIn("Codex 是当前首个实现的数据源，不是 W3 的长期能力边界", roadmap)
        self.assertIn("Hermes adapter", roadmap)
        self.assertIn("provider-neutral by design", workflow)
        self.assertIn("shared contract", workflow)
        self.assertIn("coverage gap", workflow)

    def test_bilingual_readmes_are_concise_user_facing_product_guides(self) -> None:
        chinese = (SKILL_ROOT / "README.md").read_text(encoding="utf-8")
        english = (SKILL_ROOT / "README.en.md").read_text(encoding="utf-8")
        for workflow_id in ("W1", "W2", "W3", "W4", "W5"):
            self.assertIn(workflow_id, chinese)
            self.assertIn(workflow_id, english)
        self.assertIn("## 📋 选择 Workflow", chinese)
        self.assertIn("## 📋 Choose a Workflow", english)
        self.assertIn("不需要历史会话", chinese)
        self.assertIn("does not require conversation history", english)
        self.assertIn("W4 仍在规划中", chinese)
        self.assertIn("W4 remains Planned", english)
        self.assertIn("W2 Targeted Deep Health Check", chinese)
        self.assertIn("W2 Targeted Deep Health Check", english)
        self.assertNotIn("copilot-self-improving", chinese)
        self.assertNotIn("copilot-self-improving", english)
        self.assertLessEqual(len(chinese.splitlines()), 120)
        self.assertLessEqual(len(english.splitlines()), 120)

    @unittest.skipUnless(
        (WORKSPACE_ROOT / "workspace.toml").is_file(),
        "requires the canonical ai-workspace checkout",
    )
    def test_public_export_includes_workflows_and_roadmap(self) -> None:
        manifest = (WORKSPACE_ROOT / "workspace.toml").read_text(encoding="utf-8")
        export_start = manifest.index('id = "ai-workspace-improver-public"')
        export_end = manifest.find("\n[[exports]]", export_start + 1)
        block = manifest[export_start:] if export_end == -1 else manifest[export_start:export_end]
        self.assertIn('"docs/**"', block)
        self.assertIn('"workflows/**"', block)

    @unittest.skipUnless(
        (WORKSPACE_ROOT / "vault" / "policies" / "readme-conventions.md").is_file(),
        "requires the canonical ai-workspace checkout",
    )
    def test_readme_standard_has_workspace_scope_and_skill_layering(self) -> None:
        policy = (WORKSPACE_ROOT / "vault" / "policies" / "readme-conventions.md").read_text(encoding="utf-8")
        repository = (WORKSPACE_ROOT / "vault" / "policies" / "repository-conventions.md").read_text(encoding="utf-8")
        conventions = (SKILL_ROOT / "references" / "skill-creation-conventions.md").read_text(encoding="utf-8")
        skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")

        for project_type in ("Skills", "custom Agents", "CLI tools", "Vibe Coding"):
            self.assertIn(project_type, policy)
        for section in ("Title and project-relevant badges", "About and value", "Capabilities and workflow", "Prerequisites, installation, and first use", "Usage examples", "Output and acceptance expectations", "Limitations, privacy, and safety", "Roadmap and project status", "License and contribution information"):
            self.assertIn(section, policy)
        self.assertIn("readme-conventions.md", repository)
        self.assertIn("Skill-specific supplement", conventions)
        self.assertIn("system `skill-creator`", conventions)
        self.assertIn("VS Code may be one", conventions)
        self.assertNotIn("VS Code version, language, license", conventions)
        self.assertIn("Workspace-wide README standard", skill)


if __name__ == "__main__":
    unittest.main()
