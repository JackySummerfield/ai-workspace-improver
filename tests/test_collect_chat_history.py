import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "collect_chat_history.py"
SPEC = importlib.util.spec_from_file_location("collect_chat_history", SCRIPT)
COLLECTOR = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = COLLECTOR
SPEC.loader.exec_module(COLLECTOR)


def write_jsonl(path: Path, events: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")


def codex_segment(session_id: str, timestamp: str, text: str, tool: str = "") -> list[dict]:
    events = [
        {"type": "session_meta", "timestamp": timestamp, "payload": {"session_id": session_id, "cwd": "/project", "timestamp": timestamp}},
        {"type": "response_item", "timestamp": timestamp, "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": text}]}},
    ]
    if tool:
        events.append({"type": "response_item", "timestamp": timestamp, "payload": {"type": "function_call", "name": tool}})
    return events


class CollectorTests(unittest.TestCase):
    def test_copilot_parser_bounds_redacts_and_collects_tools(self):
        with tempfile.TemporaryDirectory() as directory:
            transcript = Path(directory) / "session.jsonl"
            write_jsonl(transcript, [
                {"type": "session.start", "timestamp": "2026-07-01T10:00:00Z", "data": {"startTime": "2026-07-01T10:00:00Z"}},
                {"type": "user.message", "timestamp": "2026-07-01T10:01:00Z", "data": {"content": "api_key=super-secret-value", "toolRequests": [{"toolName": "search"}]}},
                {"type": "assistant.message", "timestamp": "2026-07-01T10:02:00Z", "data": {"content": "x" * 300}},
            ])
            segment = COLLECTOR.parse_copilot_transcript(transcript, 100)
            self.assertIsNotNone(segment)
            assert segment
            self.assertIn("[REDACTED]", segment.messages[0].content)
            self.assertNotIn("super-secret-value", segment.messages[0].content)
            self.assertTrue(segment.messages[1].content.endswith("chars total)"))
            self.assertEqual(segment.tools_used, {"search"})

    def test_codex_parser_reads_message_items_and_ignores_tool_output(self):
        with tempfile.TemporaryDirectory() as directory:
            transcript = Path(directory) / "rollout.jsonl"
            write_jsonl(transcript, [
                {"type": "session_meta", "timestamp": "2026-07-01T10:00:00Z", "payload": {"session_id": "codex-1", "cwd": "/project", "timestamp": "2026-07-01T10:00:00Z"}},
                {"type": "response_item", "timestamp": "2026-07-01T10:01:00Z", "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "sk-abcdefghijklmnopqrstuvwxyz"}]}},
                {"type": "response_item", "timestamp": "2026-07-01T10:02:00Z", "payload": {"type": "function_call", "name": "exec_command"}},
                {"type": "response_item", "timestamp": "2026-07-01T10:03:00Z", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "Done"}]}},
                {"type": "response_item", "timestamp": "2026-07-01T10:04:00Z", "payload": {"type": "function_call_output", "output": "must not be collected"}},
            ])
            segment = COLLECTOR.parse_codex_transcript(transcript, 300)
            self.assertIsNotNone(segment)
            assert segment
            self.assertEqual(segment.session_id, "codex-1")
            self.assertTrue(segment.identity_known)
            self.assertEqual(segment.workspace, "/project")
            self.assertEqual([item.content for item in segment.messages], ["[REDACTED_OPENAI_KEY]", "Done"])
            self.assertEqual(segment.tools_used, {"exec_command"})

    def test_same_codex_identity_merges_segments_once(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "part-one.jsonl"
            second = Path(directory) / "part-two.jsonl"
            write_jsonl(first, codex_segment("codex-1", "2026-07-01T10:00:00Z", "first", "search"))
            write_jsonl(second, codex_segment("codex-1", "2026-07-01T10:01:00Z", "second", "exec"))
            reviews = COLLECTOR.collect_sessions("codex", COLLECTOR.default_state(), 90, 300, codex_files=[second, first])
            self.assertEqual(len(reviews), 1)
            review = reviews[0]
            self.assertEqual(review.session_id, "codex-1")
            self.assertEqual(review.segment_count, 2)
            self.assertEqual([item.content for item in review.messages], ["first", "second"])
            self.assertEqual(review.tools_used, {"search", "exec"})
            self.assertEqual(review.start_time, "2026-07-01T10:00:00Z")
            self.assertEqual(review.end_time, "2026-07-01T10:01:00Z")

    def test_marking_reviewed_advances_each_segment_without_chat_content(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "part-one.jsonl"
            second = Path(directory) / "part-two.jsonl"
            write_jsonl(first, codex_segment("codex-1", "2026-07-01T10:00:00Z", "private first"))
            write_jsonl(second, codex_segment("codex-1", "2026-07-01T10:01:00Z", "private second"))
            state = COLLECTOR.default_state()
            reviews = COLLECTOR.collect_sessions("codex", state, 90, 300, codex_files=[first, second])
            COLLECTOR.mark_reviewed(state, reviews)
            source_state = state["sources"]["codex"]
            self.assertEqual(set(source_state["reviewed_segments"]), {"part-one", "part-two"})
            self.assertEqual(set(source_state["segment_sessions"].values()), {"codex-1"})
            state_file = Path(directory) / "state.json"
            COLLECTOR.save_review_state(state_file, state)
            saved = state_file.read_text(encoding="utf-8")
            self.assertNotIn("private first", saved)
            self.assertNotIn("private second", saved)

    def test_incremental_codex_segment_recovers_persisted_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            transcript = Path(directory) / "rollout.jsonl"
            write_jsonl(transcript, codex_segment("codex-1", "2026-07-01T10:00:00Z", "original"))
            initial_state = COLLECTOR.default_state()
            initial_review = COLLECTOR.collect_sessions("codex", initial_state, 90, 300, codex_files=[transcript])
            COLLECTOR.mark_reviewed(initial_state, initial_review)
            with transcript.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps({"type": "response_item", "timestamp": "2026-07-01T10:02:00Z", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "incremental"}]}}) + "\n")
            incremental = COLLECTOR.collect_sessions("codex", initial_state, 90, 300, codex_files=[transcript])
            self.assertEqual(len(incremental), 1)
            self.assertTrue(incremental[0].identity_known)
            self.assertEqual(incremental[0].session_id, "codex-1")
            self.assertEqual([item.content for item in incremental[0].messages], ["incremental"])

    def test_incremental_codex_segment_without_mapping_stays_unknown(self):
        with tempfile.TemporaryDirectory() as directory:
            transcript = Path(directory) / "rollout.jsonl"
            write_jsonl(transcript, [
                {"type": "session_meta", "timestamp": "2026-07-01T10:00:00Z", "payload": {"session_id": "codex-1"}},
                {"type": "response_item", "timestamp": "2026-07-01T10:01:00Z", "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "new"}]}},
            ])
            state = COLLECTOR.default_state()
            state["sources"]["codex"]["reviewed_segments"]["rollout"] = 1
            review = COLLECTOR.collect_sessions("codex", state, 90, 300, codex_files=[transcript])[0]
            self.assertFalse(review.identity_known)
            self.assertEqual(review.session_id, "unknown:rollout")

    def test_v2_and_legacy_state_migrate_to_segment_cursors(self):
        v2 = COLLECTOR.normalize_state({"schema_version": 2, "sources": {"codex": {"reviewed_sessions": {"old": 12}}}})
        legacy = COLLECTOR.normalize_state({"reviewed_sessions": {"legacy": 8}, "last_review": "then"})
        self.assertEqual(v2["schema_version"], 9)
        self.assertEqual(v2["sources"]["codex"]["reviewed_segments"], {"old": 12})
        self.assertEqual(v2["sources"]["codex"]["segment_sessions"], {})
        self.assertEqual(legacy["sources"]["copilot"]["reviewed_segments"], {"legacy": 8})
        self.assertEqual(legacy["last_review"], "then")

    def test_collect_sessions_honors_explicit_empty_codex_files(self):
        self.assertEqual(COLLECTOR.collect_sessions("codex", COLLECTOR.default_state(), 90, 300, codex_files=[]), [])

    def test_copilot_discovery_deduplicates_session_id(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = root / "workspaceStorage" / "a" / "GitHub.copilot-chat" / "transcripts" / "same.jsonl"
            second = root / "workspaceStorage" / "b" / "GitHub.copilot-chat" / "transcripts" / "same.jsonl"
            write_jsonl(first, [])
            write_jsonl(second, [])
            os.utime(second, (second.stat().st_atime + 5, second.stat().st_mtime + 5))
            self.assertEqual(COLLECTOR.discover_copilot_files([root]), [second])

    def test_accept_snapshot_records_todo_and_advances_only_captured_cursor_ceiling(self):
        with tempfile.TemporaryDirectory() as directory:
            transcript = Path(directory) / "rollout.jsonl"
            write_jsonl(transcript, codex_segment("codex-1", "2026-07-01T10:00:00Z", "private first"))
            state = COLLECTOR.default_state()
            reviews = COLLECTOR.collect_sessions("codex", state, 90, 300, codex_files=[transcript])
            review_id = COLLECTOR.create_review_snapshot(state, reviews)
            self.assertEqual(state["sources"]["codex"]["reviewed_segments"], {})
            with transcript.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps({"type": "response_item", "timestamp": "2026-07-01T10:03:00Z", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "later"}]}}) + "\n")
            self.assertTrue(COLLECTOR.accept_review_snapshot(state, review_id, "P-07 / projects/review", state_file=None))
            self.assertEqual(state["sources"]["codex"]["reviewed_segments"]["rollout"], 2)
            incremental = COLLECTOR.collect_sessions("codex", state, 90, 300, codex_files=[transcript])
            self.assertEqual([item.content for item in incremental[0].messages], ["later"])

    def test_finalize_without_explicit_acceptance_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            transcript = Path(directory) / "rollout.jsonl"
            write_jsonl(transcript, codex_segment("codex-1", "2026-07-01T10:00:00Z", "needs approval"))
            state = COLLECTOR.default_state()
            sessions = COLLECTOR.collect_sessions("codex", state, 90, 300, codex_files=[transcript])
            review_id = COLLECTOR.create_review_snapshot(state, sessions)
            self.assertFalse(COLLECTOR.finalize_review_snapshot(state, review_id))
            self.assertEqual(state["sources"]["codex"]["reviewed_segments"], {})
            self.assertIn(review_id, state["pending_reviews"])

    def test_accept_non_pending_snapshot_does_not_remove_it(self):
        state = COLLECTOR.default_state()
        snapshot = {"status": "accepted", "todo_ref": "P-07"}
        state["pending_reviews"]["review-1"] = snapshot

        self.assertFalse(COLLECTOR.accept_review_snapshot(state, "review-1", "P-07"))
        self.assertIs(state["pending_reviews"]["review-1"], snapshot)

    def test_lifecycle_index_exposes_only_accepted_reports(self):
        with tempfile.TemporaryDirectory() as directory:
            state_file = Path(directory) / "review_state.json"
            transcript = Path(directory) / "rollout.jsonl"
            write_jsonl(transcript, codex_segment("codex-1", "2026-07-01T10:00:00Z", "one"))
            state = COLLECTOR.default_state()
            sessions = COLLECTOR.collect_sessions("codex", state, 90, 300, codex_files=[transcript])
            accepted_id = COLLECTOR.create_review_snapshot(state, sessions, state_file)
            self.assertEqual(COLLECTOR.accepted_review_records(state_file), [])
            audit_path = state["pending_reviews"][accepted_id]["audit_report_path"]
            self.assertTrue(COLLECTOR.accept_review_snapshot(state, accepted_id, "P-07", state_file, audit_path))
            self.assertEqual([item["review_id"] for item in COLLECTOR.accepted_review_records(state_file)], [accepted_id])
            self.assertEqual(COLLECTOR.load_review_index(COLLECTOR.review_index_path(state_file))["reviews"][0]["todo_ref"], "P-07")

    def test_rejected_snapshot_is_indexed_but_not_downstream_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            state_file = Path(directory) / "review_state.json"
            transcript = Path(directory) / "rollout.jsonl"
            write_jsonl(transcript, codex_segment("codex-1", "2026-07-01T10:00:00Z", "reject me"))
            state = COLLECTOR.default_state()
            sessions = COLLECTOR.collect_sessions("codex", state, 90, 300, codex_files=[transcript])
            review_id = COLLECTOR.create_review_snapshot(state, sessions, state_file)
            self.assertTrue(COLLECTOR.discard_review_snapshot(state, review_id, state_file))
            records = COLLECTOR.load_review_index(COLLECTOR.review_index_path(state_file))["reviews"]
            self.assertEqual(records[0]["status"], "rejected")
            self.assertEqual(COLLECTOR.accepted_review_records(state_file), [])
            self.assertEqual(state["sources"]["codex"]["reviewed_segments"], {})

    def test_runtime_incidents_are_classified_without_tool_output(self):
        with tempfile.TemporaryDirectory() as directory:
            transcript = Path(directory) / "rollout.jsonl"
            write_jsonl(transcript, codex_segment("codex-1", "2026-07-01T10:00:00Z", "review") + [
                {"type": "response_item", "timestamp": "2026-07-01T10:01:00Z", "payload": {"type": "function_call_output", "output": "Operation not permitted: sandbox"}},
            ])
            segment = COLLECTOR.parse_codex_transcript(transcript, 300)
            assert segment
            self.assertEqual([item.category for item in segment.runtime_incidents], ["sandbox_permission"])
            self.assertEqual(segment.runtime_incidents[0].outcome, "unresolved")
            self.assertNotIn("Operation not permitted", repr(segment.runtime_incidents))

    def test_metadata_uses_only_explicit_skill_and_conservative_category(self):
        messages = [
            COLLECTOR.Message("user", "[$ai-workspace-improver](/tmp/skills/ai-workspace-improver/SKILL.md) token review"),
            COLLECTOR.Message("assistant", "No additional metadata."),
        ]
        category, confidence, skills = COLLECTOR.derive_review_metadata(messages)
        self.assertEqual(category, "token-analysis")
        self.assertEqual(confidence, "heuristic")
        self.assertEqual(skills, {"ai-workspace-improver"})

    def test_snapshot_writes_metadata_only_local_audit_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            transcript = Path(directory) / "rollout.jsonl"
            write_jsonl(transcript, codex_segment("codex-1", "2026-07-01T10:00:00Z", "private first"))
            state = COLLECTOR.default_state()
            reviews = COLLECTOR.collect_sessions("codex", state, 90, 300, codex_files=[transcript])
            state_file = Path(directory) / "review_state.json"
            review_id = COLLECTOR.create_review_snapshot(state, reviews, state_file)
            report = COLLECTOR.review_copy_path(state_file, review_id)
            content = report.read_text(encoding="utf-8")
            self.assertIn("metadata only", content)
            self.assertNotIn("private first", content)
            audit_path = state["pending_reviews"][review_id]["audit_report_path"]
            self.assertTrue(COLLECTOR.accept_review_snapshot(state, review_id, "P-07", state_file, audit_path))
            self.assertIn("Todo follow-up captured", report.read_text(encoding="utf-8"))
            self.assertIn("Todo reference: `P-07`", report.read_text(encoding="utf-8"))

    def test_injected_context_is_removed_before_bounding(self):
        text = """<recommended_plugins>many plugins</recommended_plugins>
<environment_context>large environment</environment_context>
# AGENTS.md instructions
<INSTRUCTIONS>rules</INSTRUCTIONS>
我最近用 grill-me 很痛苦，希望减少重复问题。"""
        cleaned = COLLECTOR.bound_message_text(text, 300)
        self.assertEqual(cleaned, "我最近用 grill-me 很痛苦，希望减少重复问题。")

    def test_review_priority_surfaces_pain_and_user_correction(self):
        routine = COLLECTOR.ReviewSession(
            "codex", "routine", True, [], "2026-07-01T00:00:00Z", "", "/project",
            [COLLECTOR.Message("user", "please update docs")], set(), [],
        )
        pain = COLLECTOR.ReviewSession(
            "codex", "pain", True, [], "2026-07-02T00:00:00Z", "", "/project",
            [COLLECTOR.Message("user", "不对，这个 skill 反复提问而且全是黑话，我很痛苦")], set(), [],
        )
        routine.review_signals = COLLECTOR.derive_review_signals(routine.messages)
        pain.review_signals = COLLECTOR.derive_review_signals(pain.messages)
        self.assertEqual(COLLECTOR.prioritize_sessions([routine, pain])[0].session_id, "pain")
        self.assertIn("explicit-pain", pain.review_signals)
        self.assertIn("user-correction", pain.review_signals)

    def test_long_session_render_keeps_signal_context_and_message_cap(self):
        messages = [COLLECTOR.Message("assistant", f"routine {index}") for index in range(30)]
        messages[12] = COLLECTOR.Message("user", "不对，这个流程反复走错，是一个明确痛点")
        messages[13] = COLLECTOR.Message("assistant", "I will correct the workflow")
        session = COLLECTOR.ReviewSession(
            "codex", "long", True, [], "2026-07-01T00:00:00Z", "", "/project",
            messages, set(), [],
        )
        selected = COLLECTOR.select_review_messages(session, max_messages=8)
        self.assertLessEqual(len(selected), 8)
        self.assertTrue(any("明确痛点" in item.content for item in selected))
        self.assertTrue(any("correct the workflow" in item.content for item in selected))

    def test_snapshot_render_honors_captured_line_ceiling(self):
        with tempfile.TemporaryDirectory() as directory:
            transcript = Path(directory) / "rollout.jsonl"
            write_jsonl(transcript, codex_segment("codex-1", "2026-07-01T10:00:00Z", "captured"))
            state = COLLECTOR.default_state()
            sessions = COLLECTOR.collect_sessions("codex", state, 90, 300, codex_files=[transcript])
            review_id = COLLECTOR.create_review_snapshot(state, sessions)
            with transcript.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps({"type": "response_item", "timestamp": "2026-07-01T10:02:00Z", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "arrived later"}]}}) + "\n")
            rendered = COLLECTOR.collect_snapshot_sessions(state["pending_reviews"][review_id], 300, codex_files=[transcript])
            self.assertEqual([item.content for item in rendered[0].messages], ["captured"])

    def test_discard_snapshot_keeps_sessions_unreviewed(self):
        with tempfile.TemporaryDirectory() as directory:
            transcript = Path(directory) / "rollout.jsonl"
            write_jsonl(transcript, codex_segment("codex-1", "2026-07-01T10:00:00Z", "needs another review"))
            state = COLLECTOR.default_state()
            sessions = COLLECTOR.collect_sessions("codex", state, 90, 300, codex_files=[transcript])
            review_id = COLLECTOR.create_review_snapshot(state, sessions)
            self.assertTrue(COLLECTOR.discard_review_snapshot(state, review_id))
            self.assertEqual(state["sources"]["codex"]["reviewed_segments"], {})
            self.assertEqual(state["completed_reviews"], 0)
            self.assertEqual(len(COLLECTOR.collect_sessions("codex", state, 90, 300, codex_files=[transcript])), 1)

    def test_discard_non_pending_snapshot_does_not_remove_it(self):
        state = COLLECTOR.default_state()
        snapshot = {"status": "rejected"}
        state["pending_reviews"]["review-1"] = snapshot

        self.assertFalse(COLLECTOR.discard_review_snapshot(state, "review-1"))
        self.assertIs(state["pending_reviews"]["review-1"], snapshot)

    def test_legacy_w2_cadence_cli_is_rejected_without_changing_w1_state(self):
        with tempfile.TemporaryDirectory() as directory:
            state_file = Path(directory) / "review_state.json"
            state_file.write_text(json.dumps({"completed_reviews": 4, "last_deep_audit_review": 0}), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--state-file", str(state_file), "--record-deep-audit"],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("manage_asset_health.py", result.stderr)
            self.assertEqual(json.loads(state_file.read_text(encoding="utf-8"))["last_deep_audit_review"], 0)
            self.assertNotIn("last_deep_audit_review", COLLECTOR.load_review_state(state_file))


if __name__ == "__main__":
    unittest.main()
