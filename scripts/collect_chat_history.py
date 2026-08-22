"""Collect bounded local Copilot and Codex history for review.

The collector separates physical JSONL transcript segments from logical review
sessions. State stores only per-segment cursors and Codex identity mappings; it
never stores chat content.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable


STATE_VERSION = 9
REVIEW_INDEX_VERSION = 1
SOURCES = ("copilot", "codex")
DEFAULT_MAX_MESSAGE_CHARS = 300
DEFAULT_BATCH_SIZE = 6
DEFAULT_MAX_MESSAGES_PER_SESSION = 24


@dataclass
class Message:
    role: str
    content: str
    timestamp: str = ""


@dataclass(frozen=True)
class RuntimeIncident:
    """A privacy-safe classification of tool friction, never raw tool output."""

    category: str
    outcome: str = "unknown"

    @property
    def recovered(self) -> bool:
        """Compatibility view for callers that require confirmed recovery."""
        return self.outcome == "recovered"


@dataclass
class Session:
    """One physical JSONL transcript segment and its bounded contents."""

    source: str
    session_id: str
    file_path: Path
    identity_known: bool
    start_time: str = ""
    end_time: str = ""
    workspace: str = ""
    messages: list[Message] = field(default_factory=list)
    tools_used: set[str] = field(default_factory=set)
    runtime_incidents: list[RuntimeIncident] = field(default_factory=list)
    total_lines: int = 0
    skip_lines: int = 0

    @property
    def state_key(self) -> str:
        """Stable cursor key for the physical segment, not its logical session."""
        return self.file_path.stem

    @property
    def is_incremental(self) -> bool:
        return self.skip_lines > 0


@dataclass
class ReviewSession:
    """One logical review unit formed from one or more transcript segments."""

    source: str
    session_id: str
    identity_known: bool
    segments: list[Session]
    start_time: str
    end_time: str
    workspace: str
    messages: list[Message]
    tools_used: set[str]
    runtime_incidents: list[RuntimeIncident]
    task_category: str = "unknown"
    task_category_confidence: str = "unknown"
    explicit_skills: set[str] = field(default_factory=set)
    review_signals: dict[str, int] = field(default_factory=dict)

    @property
    def segment_count(self) -> int:
        return len(self.segments)

    @property
    def is_incremental(self) -> bool:
        return any(segment.is_incremental for segment in self.segments)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse_time(value: str) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def timestamp_sort_key(value: str) -> tuple[int, datetime]:
    parsed = parse_time(value)
    return (0, parsed) if parsed else (1, datetime.max.replace(tzinfo=timezone.utc))


def redact_text(value: str) -> str:
    """Remove common credentials before transcript text reaches an LLM or report."""
    value = re.sub(
        r"(?i)(\b(?:api[_-]?key|access[_-]?token|secret|password)\s*[=:]\s*)([^\s'\"]+)",
        r"\1[REDACTED]",
        value,
    )
    value = re.sub(r"\bsk-[A-Za-z0-9_-]{16,}\b", "[REDACTED_OPENAI_KEY]", value)
    value = re.sub(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b", "[REDACTED_GITHUB_TOKEN]", value)
    value = re.sub(r"\bAKIA[0-9A-Z]{16}\b", "[REDACTED_AWS_KEY]", value)
    return value


def bound_text(value: Any, limit: int) -> str:
    text = redact_text(str(value or "")).strip()
    return text if len(text) <= limit else text[:limit] + f"... ({len(text)} chars total)"


NOISE_BLOCK_PATTERNS = (
    re.compile(r"<recommended_plugins>.*?</recommended_plugins>", re.IGNORECASE | re.DOTALL),
    re.compile(r"<environment_context>.*?</environment_context>", re.IGNORECASE | re.DOTALL),
    re.compile(r"<skill>.*?</skill>", re.IGNORECASE | re.DOTALL),
    re.compile(r"<in-app-browser-context[^>]*>.*?</in-app-browser-context>", re.IGNORECASE | re.DOTALL),
    re.compile(r"# AGENTS\.md instructions.*?</INSTRUCTIONS>", re.IGNORECASE | re.DOTALL),
)
INTERNAL_REVIEW_PREFIXES = (
    "The following is the Codex agent history whose request action you are assessing.",
    "The following is the Codex agent history added since your last approval assessment.",
)


def clean_review_text(value: Any) -> str:
    """Remove injected client context while preserving the user's actual request."""
    text = str(value or "")
    if text.lstrip().startswith(INTERNAL_REVIEW_PREFIXES):
        return ""
    for pattern in NOISE_BLOCK_PATTERNS:
        text = pattern.sub("", text)
    if "## My request for Codex:" in text:
        text = text.split("## My request for Codex:", 1)[1]
    text = re.sub(r"<turn_aborted>.*?</turn_aborted>", "", text, flags=re.IGNORECASE | re.DOTALL)
    return text.strip()


def bound_message_text(value: Any, limit: int) -> str:
    return bound_text(clean_review_text(value), limit)


def content_to_text(content: Any) -> str:
    """Extract Codex message text without retaining tool output."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(filter(None, (content_to_text(item) for item in content)))
    if isinstance(content, dict):
        for key in ("text", "input_text", "output_text", "output", "error", "message", "result"):
            if isinstance(content.get(key), str):
                return content[key]
    return ""


def classify_runtime_incidents(value: Any) -> list[RuntimeIncident]:
    """Classify known tool failures without retaining commands or error text."""
    if not isinstance(value, (str, dict, list)):
        return []
    text = redact_text(content_to_text(value) if isinstance(value, dict) else str(value)).lower()
    if not text:
        return []
    incidents: list[RuntimeIncident] = []
    if any(marker in text for marker in ("operation not permitted", "permission denied", "sandbox")):
        incidents.append(RuntimeIncident("sandbox_permission", "unresolved"))
    if any(marker in text for marker in ("fetch failed", "dns", "network is unreachable", "could not resolve", "connection refused")):
        incidents.append(RuntimeIncident("network", "unresolved"))
    if "require_escalated" in text or ("approval" in text and "permission" in text):
        incidents.append(RuntimeIncident("permission_escalation", "escalated"))
    if any(marker in text for marker in ("exit code", "non-zero", "command failed")):
        incidents.append(RuntimeIncident("tool_failure", "unresolved"))
    return incidents


EXPLICIT_SKILL_PATTERNS = (
    re.compile(r"\$([a-z][a-z0-9-]{1,63})\b", re.IGNORECASE),
    re.compile(r"\[\$?([a-z][a-z0-9-]{1,63})\]\([^)]*/skills/[a-z0-9-]+/SKILL\.md[^)]*\)", re.IGNORECASE),
)
TASK_CATEGORY_PATTERNS = (
    ("token-analysis", re.compile(r"\btoken(?:s)?\b|token分析|用量分析", re.IGNORECASE)),
    ("workspace-governance", re.compile(r"ai[ -]?workspace|workspace health|asset audit|daily review|self[- ]improv|自我改进|每日回顾|工作区诊断|资产审计", re.IGNORECASE)),
    ("skill-development", re.compile(r"\bskill\b|技能优化|skill开发", re.IGNORECASE)),
    ("documentation", re.compile(r"\breadme\b|\bdocs?\b|文档", re.IGNORECASE)),
    ("setup-installation", re.compile(r"\binstall(?:ation)?\b|\bsetup\b|安装|配置", re.IGNORECASE)),
    ("software-development", re.compile(r"\bimplement\b|\bdebug\b|\bfix\b|\btest\b|实现|修复|测试", re.IGNORECASE)),
)
REVIEW_SIGNAL_PATTERNS = {
    "user-correction": re.compile(r"不对|不是有|我说的是|等等|你说.{0,30}但|怎么.{0,30}没有|遗漏|漏了|重新来", re.IGNORECASE),
    "explicit-pain": re.compile(r"痛点|痛苦|体验.{0,12}(?:差|问题)|不友好|黑话|过度工程|反复.{0,12}(?:问|做)|浪费", re.IGNORECASE),
    "new-need": re.compile(r"想做一个.{0,40}skill|新(?:建|增).{0,20}skill|有没有.{0,30}(?:skill|工具)|希望.{0,40}(?:支持|实现|增加)", re.IGNORECASE),
    "unfinished": re.compile(r"还没|未完成|没有完成|下一步|继续任务|中断|终止|没做", re.IGNORECASE),
    "project-decision": re.compile(r"决定终止|停止.{0,20}(?:迁移|计划|任务)|回滚|底线是|改变方向|改成.{0,30}方案|下一步应该", re.IGNORECASE),
}


def derive_review_metadata(messages: Iterable[Message]) -> tuple[str, str, set[str]]:
    """Use explicit user text only; never infer a skill from timing or context."""
    user_text = "\n".join(item.content for item in messages if item.role == "user")
    skills = {
        match.group(1).lower()
        for pattern in EXPLICIT_SKILL_PATTERNS
        for match in pattern.finditer(user_text)
    }
    matched_categories = [category for category, pattern in TASK_CATEGORY_PATTERNS if pattern.search(user_text)]
    if not matched_categories:
        return "unknown", "unknown", skills
    return matched_categories[0], "heuristic", skills


def derive_review_signals(messages: Iterable[Message]) -> dict[str, int]:
    user_texts = [item.content for item in messages if item.role == "user"]
    return {
        name: sum(1 for text in user_texts if pattern.search(text))
        for name, pattern in REVIEW_SIGNAL_PATTERNS.items()
        if any(pattern.search(text) for text in user_texts)
    }


def review_priority(session: ReviewSession) -> int:
    weights = {"user-correction": 5, "explicit-pain": 5, "new-need": 4, "unfinished": 2, "project-decision": 3}
    signal_score = sum(weights.get(name, 1) * count for name, count in session.review_signals.items())
    return signal_score + min(3, len(session.explicit_skills)) + min(3, sum(item.role == "user" for item in session.messages) // 5)


def prioritize_sessions(sessions: Iterable[ReviewSession]) -> list[ReviewSession]:
    return sorted(
        sessions,
        key=lambda item: (-review_priority(item), timestamp_sort_key(item.start_time), item.source, item.session_id),
    )


def summarize_runtime_incidents(incidents: Iterable[RuntimeIncident]) -> str:
    counts: dict[str, Counter[str]] = {}
    for incident in incidents:
        counts.setdefault(incident.category, Counter())[incident.outcome] += 1
    return ", ".join(
        f"{category} ×{sum(outcomes.values())} ({', '.join(f'{outcome} ×{count}' for outcome, count in sorted(outcomes.items()))})"
        for category, outcomes in sorted(counts.items())
    )


def default_source_state() -> dict[str, dict[str, int] | dict[str, str]]:
    return {"reviewed_segments": {}, "segment_sessions": {}}


def default_state() -> dict[str, Any]:
    return {
        "schema_version": STATE_VERSION,
        "sources": {source: default_source_state() for source in SOURCES},
        "last_review": None,
        "pending_reviews": {},
        "completed_reviews": 0,
    }


def normalize_state(raw: dict[str, Any] | None) -> dict[str, Any]:
    """Migrate legacy cursor state to the current physical-segment state."""
    state = default_state()
    raw = raw or {}
    if isinstance(raw.get("sources"), dict):
        for source in SOURCES:
            source_state = raw["sources"].get(source, {})
            if not isinstance(source_state, dict):
                continue
            reviewed = source_state.get("reviewed_segments", source_state.get("reviewed_sessions", {}))
            if isinstance(reviewed, dict):
                state["sources"][source]["reviewed_segments"] = reviewed
            identities = source_state.get("segment_sessions", {})
            if isinstance(identities, dict):
                state["sources"][source]["segment_sessions"] = identities
    else:
        reviewed = raw.get("reviewed_sessions", {})
        if isinstance(reviewed, list):
            reviewed = {session_id: 0 for session_id in reviewed}
        if isinstance(reviewed, dict):
            state["sources"]["copilot"]["reviewed_segments"] = reviewed
    state["last_review"] = raw.get("last_review")
    if isinstance(raw.get("pending_reviews"), dict):
        state["pending_reviews"] = {
            review_id: {
                **snapshot,
                "status": snapshot.get("status", "pending"),
            }
            for review_id, snapshot in raw["pending_reviews"].items()
            if isinstance(snapshot, dict)
        }
    if isinstance(raw.get("completed_reviews"), int):
        state["completed_reviews"] = raw["completed_reviews"]
    return state


def load_review_state(state_file: str | Path) -> dict[str, Any]:
    try:
        with Path(state_file).open(encoding="utf-8") as handle:
            return normalize_state(json.load(handle))
    except (OSError, json.JSONDecodeError):
        return default_state()


def save_review_state(state_file: str | Path, state: dict[str, Any]) -> None:
    path = Path(state_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    state["schema_version"] = STATE_VERSION
    state["last_review"] = utc_now().isoformat()
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def review_index_path(state_file: str | Path) -> Path:
    return Path(state_file).parent / "reviews" / "index.json"


def default_review_index() -> dict[str, Any]:
    return {"schema_version": REVIEW_INDEX_VERSION, "reviews": []}


def load_review_index(index_file: str | Path) -> dict[str, Any]:
    try:
        with Path(index_file).open(encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return default_review_index()
    if not isinstance(raw, dict):
        return default_review_index()
    records = raw.get("reviews")
    return {
        "schema_version": REVIEW_INDEX_VERSION,
        "reviews": [record for record in records if isinstance(record, dict)] if isinstance(records, list) else [],
    }


def save_review_index(index_file: str | Path, index: dict[str, Any]) -> None:
    path = Path(index_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    index["schema_version"] = REVIEW_INDEX_VERSION
    path.write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _review_index_record(snapshot: dict[str, Any], review_id: str, status: str) -> dict[str, Any]:
    return {
        "review_id": review_id,
        "report_path": snapshot.get("report_path"),
        "audit_report_path": snapshot.get("audit_report_path"),
        "status": status,
        "created_at": snapshot.get("created_at"),
        "accepted_at": snapshot.get("accepted_at"),
        "rejected_at": snapshot.get("rejected_at"),
        "todo_ref": snapshot.get("todo_ref"),
    }


def _upsert_review_index_record(index: dict[str, Any], record: dict[str, Any]) -> None:
    records = index.setdefault("reviews", [])
    for index_record, existing in enumerate(records):
        if isinstance(existing, dict) and existing.get("review_id") == record.get("review_id"):
            records[index_record] = record
            return
    records.append(record)


def record_review_lifecycle(state_file: str | Path, snapshot: dict[str, Any], review_id: str, status: str) -> None:
    index_file = review_index_path(state_file)
    index = load_review_index(index_file)
    _upsert_review_index_record(index, _review_index_record(snapshot, review_id, status))
    save_review_index(index_file, index)


def accepted_review_records(state_file: str | Path) -> list[dict[str, Any]]:
    """Return only explicitly accepted reports for downstream W5 evidence."""
    index = load_review_index(review_index_path(state_file))
    return [
        record
        for record in index["reviews"]
        if record.get("status") == "accepted" and isinstance(record.get("report_path"), str)
    ]


def copilot_storage_roots(home: Path | None = None) -> list[Path]:
    home = home or Path.home()
    roots = [
        home / "Library" / "Application Support" / "Code" / "User",
        home / ".config" / "Code" / "User",
    ]
    if appdata := os.environ.get("APPDATA"):
        roots.append(Path(appdata) / "Code" / "User")
    return [root for root in roots if root.exists()]


def get_default_paths() -> tuple[str, str]:
    """Compatibility helper retained for former Copilot-only callers."""
    root = next(iter(copilot_storage_roots()), Path(os.environ.get("APPDATA", "")) / "Code" / "User")
    return str(root / "workspaceStorage"), str(root / "globalStorage")


def load_workspace_mapping(global_storage: Path) -> dict[str, str]:
    mapping: dict[str, str] = {}
    workspace_storage = global_storage.parent / "workspaceStorage"
    if not workspace_storage.exists():
        return mapping
    for workspace_json in workspace_storage.glob("*/workspace.json"):
        try:
            data = json.loads(workspace_json.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        folder = data.get("folder", "")
        if folder.startswith("file://"):
            folder = folder.removeprefix("file://")
            if len(folder) > 2 and folder[0] == "/" and folder[2:3] == ":":
                folder = folder[1:]
        if folder:
            mapping[workspace_json.parent.name] = folder
    return mapping


def discover_copilot_files(roots: Iterable[Path]) -> list[Path]:
    candidates: dict[str, Path] = {}
    for root in roots:
        for path in (root / "workspaceStorage").glob("*/GitHub.copilot-chat/transcripts/*.jsonl"):
            previous = candidates.get(path.stem)
            if previous is None or path.stat().st_mtime > previous.stat().st_mtime:
                candidates[path.stem] = path
    return sorted(candidates.values())


def discover_codex_files(home: Path | None = None) -> list[Path]:
    home = home or Path.home()
    roots = [home / ".codex" / "sessions", home / ".codex" / "archived_sessions"]
    candidates: dict[str, Path] = {}
    for root in roots:
        if not root.exists():
            continue
        for path in root.rglob("*.jsonl"):
            key = str(path.relative_to(root))
            previous = candidates.get(key)
            if previous is None or path.stat().st_mtime > previous.stat().st_mtime:
                candidates[key] = path
    return sorted(candidates.values())


def read_jsonl(path: Path, skip_lines: int = 0, max_lines: int | None = None) -> tuple[list[dict[str, Any]], int]:
    events: list[dict[str, Any]] = []
    total_lines = 0
    try:
        with path.open(encoding="utf-8") as handle:
            for total_lines, line in enumerate(handle, 1):
                if max_lines is not None and total_lines > max_lines:
                    total_lines = max_lines
                    break
                if total_lines <= skip_lines or not line.strip():
                    continue
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except (OSError, UnicodeDecodeError):
        return [], 0
    return events, total_lines


def parse_copilot_transcript(
    path: Path,
    max_message_chars: int,
    skip_lines: int = 0,
    workspace: str = "",
    max_lines: int | None = None,
) -> Session | None:
    events, total_lines = read_jsonl(path, skip_lines, max_lines)
    if not events:
        return None
    segment = Session("copilot", path.stem, path, True, workspace=workspace, total_lines=total_lines, skip_lines=skip_lines)
    for event in events:
        data = event.get("data", {})
        event_type = event.get("type", "")
        timestamp = str(event.get("timestamp", ""))
        if event_type == "session.start":
            segment.start_time = str(data.get("startTime", timestamp))
        elif event_type in {"user.message", "assistant.message"}:
            content = bound_message_text(data.get("content", ""), max_message_chars)
            if content:
                segment.messages.append(Message("user" if event_type == "user.message" else "assistant", content, timestamp))
            for request in data.get("toolRequests", []):
                if request.get("toolName"):
                    segment.tools_used.add(str(request["toolName"]))
        elif event_type == "tool.execution_complete" and data.get("toolName"):
            segment.tools_used.add(str(data["toolName"]))
            segment.runtime_incidents.extend(classify_runtime_incidents(data.get("result", data.get("error", ""))))
        segment.end_time = timestamp or segment.end_time
    return segment if segment.messages else None


def parse_codex_transcript(
    path: Path,
    max_message_chars: int,
    skip_lines: int = 0,
    max_lines: int | None = None,
) -> Session | None:
    events, total_lines = read_jsonl(path, skip_lines, max_lines)
    if not events:
        return None
    segment = Session("codex", "", path, False, total_lines=total_lines, skip_lines=skip_lines)
    primary_messages: list[Message] = []
    fallback_messages: list[Message] = []
    for event in events:
        payload = event.get("payload", {})
        if not isinstance(payload, dict):
            continue
        event_type = event.get("type", "")
        timestamp = str(event.get("timestamp", ""))
        if event_type == "session_meta":
            session_id = payload.get("session_id")
            if session_id:
                segment.session_id = str(session_id)
                segment.identity_known = True
            segment.start_time = str(payload.get("timestamp", timestamp))
            segment.workspace = str(payload.get("cwd", ""))
        elif event_type == "response_item":
            item_type = payload.get("type")
            if item_type == "message" and payload.get("role") in {"user", "assistant"}:
                content = bound_message_text(content_to_text(payload.get("content")), max_message_chars)
                if content:
                    primary_messages.append(Message(str(payload["role"]), content, timestamp))
            elif item_type in {"function_call", "custom_tool_call"} and payload.get("name"):
                segment.tools_used.add(str(payload["name"]))
            elif item_type in {"function_call_output", "custom_tool_call_output"}:
                segment.runtime_incidents.extend(classify_runtime_incidents(payload.get("output", payload.get("content", ""))))
        elif event_type == "event_msg":
            item_type = payload.get("type")
            if item_type in {"user_message", "agent_message"}:
                content = bound_message_text(payload.get("message", ""), max_message_chars)
                if content:
                    fallback_messages.append(Message("user" if item_type == "user_message" else "assistant", content, timestamp))
            elif isinstance(item_type, str) and item_type.endswith("_tool_call"):
                segment.tools_used.add(item_type)
            elif item_type in {"tool_result", "tool_error", "command_error"}:
                segment.runtime_incidents.extend(classify_runtime_incidents(payload.get("message", payload.get("output", payload.get("error", "")))))
        segment.end_time = timestamp or segment.end_time
    segment.messages = primary_messages or fallback_messages
    return segment if segment.messages else None


def parse_transcript(filepath: str, max_assistant_chars: int = DEFAULT_MAX_MESSAGE_CHARS, skip_lines: int = 0) -> dict[str, Any] | None:
    """Backward-compatible Copilot parser used by older integrations."""
    segment = parse_copilot_transcript(Path(filepath), max_assistant_chars, skip_lines)
    return session_to_legacy_dict(segment) if segment else None


def session_to_legacy_dict(segment: Session) -> dict[str, Any]:
    return {
        "session_id": segment.session_id,
        "file_path": str(segment.file_path),
        "start_time": segment.start_time,
        "end_time": segment.end_time,
        "messages": [{"role": item.role, "content": item.content, "timestamp": item.timestamp} for item in segment.messages],
        "tools_used": sorted(segment.tools_used),
        "total_lines": segment.total_lines,
        "is_incremental": segment.is_incremental,
    }


def in_lookback_window(path: Path, lookback_days: int) -> bool:
    return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc) >= utc_now() - timedelta(days=lookback_days)


def hydrate_segment_identity(segment: Session, identities: dict[str, str]) -> None:
    """Recover a Codex logical identity when an incremental read skipped metadata."""
    if not segment.identity_known and (session_id := identities.get(segment.state_key)):
        segment.session_id = session_id
        segment.identity_known = True


def aggregate_segments(segments: Iterable[Session]) -> list[ReviewSession]:
    """Group physical segments into logical sessions without joining unknown IDs."""
    groups: dict[tuple[str, str], list[Session]] = {}
    for segment in segments:
        identity = segment.session_id if segment.identity_known else f"unknown:{segment.state_key}"
        groups.setdefault((segment.source, identity), []).append(segment)

    reviews: list[ReviewSession] = []
    for (source, identity), group in groups.items():
        ordered_segments = sorted(group, key=lambda item: timestamp_sort_key(item.start_time or item.end_time))
        ordered_messages = sorted(
            (message for segment in ordered_segments for message in segment.messages),
            key=lambda item: timestamp_sort_key(item.timestamp),
        )
        messages: list[Message] = []
        seen_messages: set[tuple[str, str, str]] = set()
        for message in ordered_messages:
            fingerprint = (message.role, message.timestamp, message.content)
            if fingerprint not in seen_messages:
                seen_messages.add(fingerprint)
                messages.append(message)
        start_values = [segment.start_time for segment in ordered_segments if segment.start_time]
        end_values = [segment.end_time for segment in ordered_segments if segment.end_time]
        task_category, task_category_confidence, explicit_skills = derive_review_metadata(messages)
        review_signals = derive_review_signals(messages)
        reviews.append(ReviewSession(
            source=source,
            session_id=identity,
            identity_known=not identity.startswith("unknown:"),
            segments=ordered_segments,
            start_time=min(start_values, key=timestamp_sort_key) if start_values else "",
            end_time=max(end_values, key=timestamp_sort_key) if end_values else "",
            workspace=next((segment.workspace for segment in ordered_segments if segment.workspace), ""),
            messages=messages,
            tools_used=set().union(*(segment.tools_used for segment in ordered_segments)),
            runtime_incidents=[incident for segment in ordered_segments for incident in segment.runtime_incidents],
            task_category=task_category,
            task_category_confidence=task_category_confidence,
            explicit_skills=explicit_skills,
            review_signals=review_signals,
        ))
    return sorted(reviews, key=lambda item: (timestamp_sort_key(item.start_time), item.source, item.session_id))


def collect_sessions(
    source: str,
    state: dict[str, Any],
    lookback_days: int,
    max_message_chars: int,
    copilot_roots: Iterable[Path] | None = None,
    codex_files: Iterable[Path] | None = None,
) -> list[ReviewSession]:
    selected = SOURCES if source == "all" else (source,)
    segments: list[Session] = []
    roots = list(copilot_roots) if copilot_roots is not None else copilot_storage_roots()
    workspace_maps = {root: load_workspace_mapping(root / "globalStorage") for root in roots}
    for provider in selected:
        files = discover_copilot_files(roots) if provider == "copilot" else list(codex_files if codex_files is not None else discover_codex_files())
        source_state = state["sources"][provider]
        reviewed = source_state["reviewed_segments"]
        identities = source_state["segment_sessions"]
        for path in files:
            skip_lines = int(reviewed.get(path.stem, 0))
            if not skip_lines and not in_lookback_window(path, lookback_days):
                continue
            if provider == "copilot":
                try:
                    workspace_id = path.parents[2].name
                    workspace = next((mapping.get(workspace_id, "") for mapping in workspace_maps.values()), "")
                except IndexError:
                    workspace = ""
                segment = parse_copilot_transcript(path, max_message_chars, skip_lines, workspace)
            else:
                segment = parse_codex_transcript(path, max_message_chars, skip_lines)
            if segment:
                hydrate_segment_identity(segment, identities)
                segments.append(segment)
    return aggregate_segments(segments)


def mark_reviewed(state: dict[str, Any], sessions: Iterable[ReviewSession]) -> None:
    for review in sessions:
        source_state = state["sources"][review.source]
        for segment in review.segments:
            source_state["reviewed_segments"][segment.state_key] = segment.total_lines
            if segment.identity_known:
                source_state["segment_sessions"][segment.state_key] = segment.session_id


def review_copy_path(state_file: str | Path, review_id: str) -> Path:
    return Path(state_file).parent / "reviews" / f"{review_id}.md"


def write_review_copy(state_file: str | Path, review_id: str, sessions: Iterable[ReviewSession]) -> Path:
    """Write a metadata-only local audit copy without transcript content."""
    session_list = list(sessions)
    source_counts = Counter(review.source for review in session_list)
    incidents = [incident for review in session_list for incident in review.runtime_incidents]
    path = review_copy_path(state_file, review_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# AI Workspace Review Snapshot",
        "",
        f"- Snapshot: `{review_id}`",
        f"- Prepared: {utc_now().isoformat()}",
        f"- Logical sessions: {len(session_list)}",
        f"- Physical transcript segments: {sum(review.segment_count for review in session_list)}",
        f"- Sources: {', '.join(f'{source} {source_counts[source]}' for source in sorted(source_counts)) or 'none'}",
        "- Privacy: metadata only; no messages, commands, or tool output are stored.",
        "- Delivery: the complete review is rendered in the active conversation; this is its local audit copy.",
        "",
        "## Runtime incidents",
        "",
        f"- {summarize_runtime_incidents(incidents) if incidents else 'None observed'}",
        "",
        "## Attribution coverage",
        "",
        "- Task category and explicitly invoked skill are metadata fields. `unknown` means no explicit evidence was found.",
        "",
        "## Completion",
        "",
        "- Status: pending; report acceptance and Todo capture are still required; cursors have not advanced.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def append_review_copy_status(
    state_file: str | Path,
    snapshot: dict[str, Any],
    status: str,
    todo_ref: str | None = None,
) -> None:
    report_path = snapshot.get("audit_report_path") or snapshot.get("report_path")
    path = Path(state_file).parent / report_path if isinstance(report_path, str) else None
    if not path or not path.exists():
        return
    content = path.read_text(encoding="utf-8")
    status_line = f"- Status: {status}"
    if re.search(r"^- Status: .*?$", content, flags=re.MULTILINE):
        content = re.sub(r"^- Status: .*?$", status_line, content, count=1, flags=re.MULTILINE)
    else:
        content = content.rstrip() + f"\n{status_line}\n"
    if todo_ref:
        todo_line = f"- Todo reference: `{todo_ref}`"
        if re.search(r"^- Todo reference: .*?$", content, flags=re.MULTILINE):
            content = re.sub(r"^- Todo reference: .*?$", todo_line, content, count=1, flags=re.MULTILINE)
        else:
            content = content.rstrip() + f"\n{todo_line}\n"
    path.write_text(content, encoding="utf-8")


def create_review_snapshot(state: dict[str, Any], sessions: Iterable[ReviewSession], state_file: str | Path | None = None) -> str:
    """Store cursor ceilings and create a redacted local audit copy when requested."""
    session_list = prioritize_sessions(sessions)
    captured = [
        {
            "source": review.source,
            "session_id": review.session_id if review.identity_known else "",
            "segments": [
                {
                    "key": segment.state_key,
                    "start_line": segment.skip_lines,
                    "lines": segment.total_lines,
                    "session_id": segment.session_id if segment.identity_known else "",
                }
                for segment in review.segments
            ],
        }
        for review in session_list
    ]
    digest = hashlib.sha256(json.dumps(captured, sort_keys=True).encode()).hexdigest()[:12]
    review_id = f"review-{utc_now().strftime('%Y%m%d%H%M%S')}-{digest}"
    snapshot: dict[str, Any] = {
        "created_at": utc_now().isoformat(),
        "status": "pending",
        "sessions": captured,
    }
    if state_file is not None:
        report_path = write_review_copy(state_file, review_id, session_list)
        snapshot["audit_report_path"] = str(report_path.relative_to(Path(state_file).parent))
    state["pending_reviews"][review_id] = snapshot
    if state_file is not None:
        record_review_lifecycle(state_file, snapshot, review_id, "pending")
    return review_id


def discard_review_snapshot(state: dict[str, Any], review_id: str, state_file: str | Path | None = None) -> bool:
    """Reject a pending report without advancing any transcript cursor."""
    snapshot = state["pending_reviews"].get(review_id)
    if not isinstance(snapshot, dict) or snapshot.get("status", "pending") != "pending":
        return False
    state["pending_reviews"].pop(review_id)
    snapshot["status"] = "rejected"
    snapshot["rejected_at"] = utc_now().isoformat()
    if state_file is not None:
        record_review_lifecycle(state_file, snapshot, review_id, "rejected")
        append_review_copy_status(state_file, snapshot, "rejected; cursors were not advanced and sessions remain unreviewed.")
    return True


def _advance_review_snapshot(state: dict[str, Any], snapshot: dict[str, Any]) -> None:
    for review in snapshot.get("sessions", []):
        if not isinstance(review, dict) or review.get("source") not in SOURCES:
            continue
        source_state = state["sources"][review["source"]]
        for segment in review.get("segments", []):
            if not isinstance(segment, dict) or not isinstance(segment.get("key"), str):
                continue
            previous = int(source_state["reviewed_segments"].get(segment["key"], 0))
            source_state["reviewed_segments"][segment["key"]] = max(previous, int(segment.get("lines", 0)))
            if segment.get("session_id"):
                source_state["segment_sessions"][segment["key"]] = segment["session_id"]
    state["completed_reviews"] += 1


def accept_review_snapshot(
    state: dict[str, Any],
    review_id: str,
    todo_ref: str,
    state_file: str | Path | None = None,
    report_path: str | Path | None = None,
) -> bool:
    """Accept a report only after the caller has persisted its Todo reference."""
    todo_ref = todo_ref.strip()
    if not todo_ref:
        return False
    if state_file is not None:
        if report_path is None:
            return False
        candidate = Path(report_path)
        if not candidate.is_absolute():
            candidate = Path(state_file).parent / candidate
        try:
            relative_report = candidate.resolve().relative_to(Path(state_file).parent.resolve())
        except ValueError:
            return False
        if not candidate.is_file() or not relative_report.as_posix().startswith("reviews/"):
            return False
    else:
        relative_report = Path(report_path) if report_path is not None else None
    snapshot = state["pending_reviews"].get(review_id)
    if not isinstance(snapshot, dict) or snapshot.get("status", "pending") != "pending":
        return False
    state["pending_reviews"].pop(review_id)
    snapshot["status"] = "accepted"
    snapshot["accepted_at"] = utc_now().isoformat()
    snapshot["todo_ref"] = todo_ref
    if relative_report is not None:
        snapshot["report_path"] = str(relative_report)
    _advance_review_snapshot(state, snapshot)
    if state_file is not None:
        record_review_lifecycle(state_file, snapshot, review_id, "accepted")
        append_review_copy_status(
            state_file,
            snapshot,
            "accepted, Todo follow-up captured, and finalized; cursors advanced only to the snapshot ceiling.",
            todo_ref,
        )
    return True


def finalize_review_snapshot(state: dict[str, Any], review_id: str, state_file: str | Path | None = None) -> bool:
    """Compatibility guard: finalization now requires explicit acceptance first."""
    snapshot = state["pending_reviews"].get(review_id)
    if isinstance(snapshot, dict) and snapshot.get("status") == "accepted" and snapshot.get("todo_ref"):
        return accept_review_snapshot(state, review_id, str(snapshot["todo_ref"]), state_file)
    return False


def collect_snapshot_sessions(
    snapshot: dict[str, Any],
    max_message_chars: int,
    copilot_roots: Iterable[Path] | None = None,
    codex_files: Iterable[Path] | None = None,
) -> list[ReviewSession]:
    """Re-read only the physical line ranges captured by a pending snapshot."""
    targets: dict[str, dict[str, dict[str, Any]]] = {source: {} for source in SOURCES}
    for review in snapshot.get("sessions", []):
        if not isinstance(review, dict) or review.get("source") not in SOURCES:
            continue
        for segment in review.get("segments", []):
            if not isinstance(segment, dict) or not segment.get("key"):
                continue
            targets[review["source"]][str(segment["key"])] = {
                "start_line": int(segment.get("start_line", 0)),
                "lines": int(segment.get("lines", 0)),
                "session_id": str(segment.get("session_id") or review.get("session_id") or ""),
            }

    roots = list(copilot_roots) if copilot_roots is not None else copilot_storage_roots()
    workspace_maps = {root: load_workspace_mapping(root / "globalStorage") for root in roots}
    available = {
        "copilot": discover_copilot_files(roots),
        "codex": list(codex_files if codex_files is not None else discover_codex_files()),
    }
    segments: list[Session] = []
    for source in SOURCES:
        files_by_key = {path.stem: path for path in available[source]}
        for key, target in targets[source].items():
            path = files_by_key.get(key)
            if path is None:
                continue
            if source == "copilot":
                try:
                    workspace_id = path.parents[2].name
                    workspace = next((mapping.get(workspace_id, "") for mapping in workspace_maps.values()), "")
                except IndexError:
                    workspace = ""
                segment = parse_copilot_transcript(
                    path,
                    max_message_chars,
                    target["start_line"],
                    workspace,
                    target["lines"],
                )
            else:
                segment = parse_codex_transcript(path, max_message_chars, target["start_line"], target["lines"])
            if not segment:
                continue
            if not segment.identity_known and target["session_id"]:
                segment.session_id = target["session_id"]
                segment.identity_known = True
            segments.append(segment)
    return aggregate_segments(segments)


def review_state_summary(state: dict[str, Any], state_file: str | Path | None = None) -> dict[str, Any]:
    summary = {
        "completed_reviews": int(state.get("completed_reviews", 0)),
        "pending_reviews": len(state.get("pending_reviews", {})),
        "reviewed_segments": {
            source: len(state["sources"][source]["reviewed_segments"])
            for source in SOURCES
        },
    }
    if state_file is not None:
        records = load_review_index(review_index_path(state_file))["reviews"]
        summary["review_lifecycle"] = {
            status: sum(record.get("status") == status for record in records)
            for status in ("pending", "accepted", "rejected")
        }
        summary["accepted_reports"] = sum(record.get("status") == "accepted" for record in records)
    return summary


def select_review_messages(session: ReviewSession, max_messages: int = DEFAULT_MAX_MESSAGES_PER_SESSION) -> list[Message]:
    """Select signal-centered context from long sessions without persisting it."""
    if len(session.messages) <= max_messages:
        return session.messages
    scores: dict[int, int] = {}
    user_indices = [index for index, item in enumerate(session.messages) if item.role == "user"]
    anchors = user_indices[:1] + user_indices[-1:]
    for index in anchors:
        for neighbor, score in ((index - 1, 3), (index, 5), (index + 1, 4)):
            if 0 <= neighbor < len(session.messages):
                scores[neighbor] = max(scores.get(neighbor, 0), score)
    for index, item in enumerate(session.messages):
        if item.role != "user" or not any(pattern.search(item.content) for pattern in REVIEW_SIGNAL_PATTERNS.values()):
            continue
        for offset, score in ((-1, 7), (0, 10), (1, 9), (2, 6)):
            neighbor = index + offset
            if 0 <= neighbor < len(session.messages):
                scores[neighbor] = max(scores.get(neighbor, 0), score)
    selected = sorted(sorted(scores, key=lambda index: (-scores[index], index))[:max_messages])
    return [session.messages[index] for index in selected]


def format_session_markdown(
    session: ReviewSession,
    workspace_name: str | None = None,
    max_messages: int = DEFAULT_MAX_MESSAGES_PER_SESSION,
) -> str:
    start = parse_time(session.start_time)
    formatted = start.strftime("%Y-%m-%d %H:%M") if start else (session.start_time or "Unknown")
    incremental = " (incremental)" if session.is_incremental else ""
    identity = f"{session.session_id[:8]}..." if session.identity_known else "identity unavailable"
    selected_messages = select_review_messages(session, max_messages)
    lines = [
        f"### {session.source.title()} session: {identity}{incremental}",
        f"- **Time**: {formatted}",
        f"- **Workspace**: {workspace_name or session.workspace or 'Unknown'}",
        f"- **Transcript segments**: {session.segment_count}",
        f"- **Messages**: {len(session.messages)} total ({sum(item.role == 'user' for item in session.messages)} user)",
        f"- **Messages shown for analysis**: {len(selected_messages)} signal-centered messages",
    ]
    if session.tools_used:
        lines.append(f"- **Tools Used**: {', '.join(sorted(session.tools_used))}")
    if session.runtime_incidents:
        lines.append("- **Runtime incidents**: " + summarize_runtime_incidents(session.runtime_incidents))
    lines.append(f"- **Task category**: {session.task_category} ({session.task_category_confidence})")
    lines.append(f"- **Explicit skills**: {', '.join(sorted(session.explicit_skills)) or 'unknown'}")
    if session.review_signals:
        lines.append("- **Review signals**: " + ", ".join(f"{name} ×{count}" for name, count in sorted(session.review_signals.items())))
    lines.extend(["", "#### Bounded transcript excerpt", ""])
    for item in selected_messages:
        label = "User" if item.role == "user" else "Assistant"
        lines.extend([f"> **{label}**: {item.content.replace(chr(10), chr(10) + '  > ')}", ""])
    return "\n".join(lines)


def format_session_index(session: ReviewSession) -> str:
    start = parse_time(session.start_time)
    formatted = start.strftime("%Y-%m-%d") if start else (session.start_time or "Unknown")
    identity = session.session_id[:8] + "..." if session.identity_known else "identity unavailable"
    signals = ", ".join(f"{name} ×{count}" for name, count in sorted(session.review_signals.items())) or "none"
    return (
        f"- {session.source}:{identity} | {formatted} | {session.workspace or 'Unknown'} | "
        f"priority {review_priority(session)} | signals: {signals} | skills: "
        f"{', '.join(sorted(session.explicit_skills)) or 'unknown'}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect bounded logical Copilot and Codex review sessions")
    parser.add_argument("--state-file", default=str(Path(__file__).resolve().parents[1] / "review_state.json"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--mark-reviewed", action="store_true", help="Legacy: immediately advance cursors for collected segments")
    mode.add_argument("--prepare-review", action="store_true", help="Create a delivery snapshot without advancing cursors")
    mode.add_argument("--accept-review", metavar="REVIEW_ID", help="Accept a report after its Todo follow-up has been persisted")
    mode.add_argument("--finalize-review", metavar="REVIEW_ID", help="Deprecated: use --accept-review with --todo-ref")
    mode.add_argument("--discard-review", metavar="REVIEW_ID", help="Reject a pending snapshot without advancing cursors")
    mode.add_argument("--render-review", metavar="REVIEW_ID", help="Render one bounded analysis batch from a pending snapshot")
    mode.add_argument("--state-summary", action="store_true", help="Print cursor and pending-review counts without chat content")
    parser.add_argument("--deep-audit-status", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--record-deep-audit", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--source", choices=("all", *SOURCES), default="all")
    parser.add_argument("--lookback-days", type=int, default=90, help="Initial-history window; later runs are incremental")
    parser.add_argument("--max-message-chars", type=int, default=DEFAULT_MAX_MESSAGE_CHARS)
    parser.add_argument("--max-assistant-chars", type=int, dest="legacy_message_chars", help="Compatibility alias for --max-message-chars")
    parser.add_argument("--todo-ref", help="Todo or project reference required by --accept-review")
    parser.add_argument("--report-path", help="Final redacted report under reviews/ required by --accept-review")
    parser.add_argument("--batch", type=int, default=1, help="1-based batch number for --render-review")
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE, help="Sessions per analysis batch")
    parser.add_argument(
        "--max-messages-per-session",
        type=int,
        default=DEFAULT_MAX_MESSAGES_PER_SESSION,
        help="Signal-centered messages shown for each session in an analysis batch",
    )
    args = parser.parse_args()
    if args.deep_audit_status or args.record_deep_audit:
        parser.error(
            "W2 cadence is no longer derived from W1 review counts; "
            "use manage_asset_health.py status or record-accepted"
        )
    if args.finalize_review:
        parser.error("--finalize-review is no longer a public transition; use --accept-review REVIEW_ID --todo-ref TODO_REF")
    if args.todo_ref and not args.accept_review:
        parser.error("--todo-ref requires --accept-review")
    if args.report_path and not args.accept_review:
        parser.error("--report-path requires --accept-review")
    if any(value < 1 for value in (args.lookback_days, args.max_message_chars, args.batch, args.batch_size, args.max_messages_per_session)):
        parser.error("lookback, message, and batch limits must be positive")
    state = load_review_state(args.state_file)
    if args.state_summary:
        print(json.dumps(review_state_summary(state, args.state_file), ensure_ascii=False))
        return 0
    if args.accept_review:
        if not args.todo_ref:
            parser.error("--accept-review requires --todo-ref so accepted evidence has a persisted follow-up reference")
        if not args.report_path:
            parser.error("--accept-review requires --report-path so W5 can identify the accepted final report")
        if not accept_review_snapshot(state, args.accept_review, args.todo_ref, args.state_file, args.report_path):
            parser.error(f"unknown or non-pending review snapshot: {args.accept_review}")
        save_review_state(args.state_file, state)
        print(f"<!-- Accepted review snapshot {args.accept_review}; Todo: {args.todo_ref} -->")
        return 0
    if args.discard_review:
        if not discard_review_snapshot(state, args.discard_review, args.state_file):
            parser.error(f"unknown review snapshot: {args.discard_review}")
        save_review_state(args.state_file, state)
        print(f"<!-- Rejected review snapshot {args.discard_review}; cursors unchanged -->")
        return 0
    if args.render_review:
        snapshot = state["pending_reviews"].get(args.render_review)
        if not isinstance(snapshot, dict):
            parser.error(f"unknown review snapshot: {args.render_review}")
        captured_sessions = list(snapshot.get("sessions", []))
        total_batches = max(1, (len(captured_sessions) + args.batch_size - 1) // args.batch_size)
        if args.batch > total_batches:
            parser.error(f"batch {args.batch} exceeds available batches: {total_batches}")
        start = (args.batch - 1) * args.batch_size
        batch_snapshot = {"sessions": captured_sessions[start:start + args.batch_size]}
        selected = collect_snapshot_sessions(batch_snapshot, args.legacy_message_chars or args.max_message_chars)
        captured_order = {
            (item.get("source"), item.get("session_id")): index
            for index, item in enumerate(batch_snapshot["sessions"])
        }
        selected.sort(key=lambda item: captured_order.get((item.source, item.session_id), len(captured_order)))
        print(f"# Review analysis batch {args.batch}/{total_batches}\n")
        print(f"- Snapshot: `{args.render_review}`")
        print(f"- Sessions in batch: {len(selected)}")
        print("- Ordering: user corrections, explicit pain, new needs, and unfinished work first.\n")
        for session in selected:
            print(format_session_markdown(session, max_messages=args.max_messages_per_session))
            print("---\n")
        return 0
    sessions = collect_sessions(args.source, state, args.lookback_days, args.legacy_message_chars or args.max_message_chars)
    if not sessions:
        print("# No New Chat History\n\nNo unreviewed Copilot or Codex sessions were found in the selected window.")
        return 0
    if args.prepare_review:
        review_id = create_review_snapshot(state, sessions, args.state_file)
        save_review_state(args.state_file, state)
        ordered = prioritize_sessions(sessions)
        total_batches = max(1, (len(ordered) + args.batch_size - 1) // args.batch_size)
        print("# Chat History Review Index\n")
        print(f"- **Date**: {utc_now().strftime('%Y-%m-%d %H:%M UTC')}")
        print(f"- **Snapshot**: `{review_id}`; cursors have not advanced")
        print(f"- **Sources**: {', '.join(sorted({item.source for item in sessions}))}")
        print(f"- **Logical sessions**: {len(sessions)}")
        print(f"- **Transcript segments**: {sum(item.segment_count for item in sessions)}")
        print(f"- **Messages after noise filtering**: {sum(len(item.messages) for item in sessions)}")
        print(f"- **Analysis batches**: {total_batches} × up to {args.batch_size} sessions")
        print("- **Privacy**: this index stores no message content; use bounded batches for analysis.\n")
        print("## Prioritized session index\n")
        for session in ordered:
            print(format_session_index(session))
        print(f"\n<!-- Prepared review snapshot {review_id}; finalize only after report acceptance and Todo capture -->")
        return 0

    print("# Chat History Review Summary\n")
    print(f"- **Date**: {utc_now().strftime('%Y-%m-%d %H:%M UTC')}")
    print(f"- **Sources**: {', '.join(sorted({item.source for item in sessions}))}")
    print(f"- **Logical sessions**: {len(sessions)}")
    print(f"- **Transcript segments**: {sum(item.segment_count for item in sessions)}")
    print(f"- **Messages**: {sum(len(item.messages) for item in sessions)}")
    print("- **Privacy**: bounded and redacted excerpts; raw transcripts are not persisted\n")
    for session in sessions:
        print(format_session_markdown(session))
        print("---\n")
    if args.mark_reviewed:
        mark_reviewed(state, sessions)
        save_review_state(args.state_file, state)
        print("<!-- Marked collected transcript segments as reviewed -->")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
