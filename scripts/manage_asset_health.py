"""Manage minimal local state for accepted W2 asset health checks.

This module never starts a health check. It stores only accepted-check metadata
and an optional user-approved cadence; findings and scanned asset content do not
belong in this state file.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


STATE_VERSION = 1
MAX_ACCEPTED_CHECKS = 20
MODES = ("quick", "deep")
TRIGGERS = ("explicit", "asset-change", "cadence")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def default_state() -> dict[str, Any]:
    return {"schema_version": STATE_VERSION, "cadence_days": None, "accepted_checks": []}


def normalize_state(raw: Any) -> dict[str, Any]:
    state = default_state()
    if not isinstance(raw, dict):
        return state
    cadence = raw.get("cadence_days")
    if isinstance(cadence, int) and cadence > 0:
        state["cadence_days"] = cadence
    checks = raw.get("accepted_checks")
    if isinstance(checks, list):
        state["accepted_checks"] = [item for item in checks if isinstance(item, dict)][-MAX_ACCEPTED_CHECKS:]
    return state


def load_state(path: str | Path) -> dict[str, Any]:
    try:
        return normalize_state(json.loads(Path(path).read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        return default_state()


def save_state(path: str | Path, state: dict[str, Any]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    state["schema_version"] = STATE_VERSION
    target.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def status(state: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    checks = state.get("accepted_checks", [])
    latest = checks[-1] if checks else None
    cadence = state.get("cadence_days")
    due: bool | None = None
    next_due_at: str | None = None
    if isinstance(cadence, int) and cadence > 0:
        accepted_at = parse_time(latest.get("accepted_at")) if isinstance(latest, dict) else None
        if accepted_at is None:
            due = True
        else:
            next_due = accepted_at + timedelta(days=cadence)
            current = (now or utc_now()).astimezone(timezone.utc)
            due = current >= next_due
            next_due_at = next_due.isoformat()
    return {
        "cadence_configured": isinstance(cadence, int) and cadence > 0,
        "cadence_days": cadence,
        "due": due,
        "next_due_at": next_due_at,
        "accepted_check_count": len(checks),
        "latest_accepted_check": latest,
    }


def record_accepted(
    state: dict[str, Any], mode: str, scope: str, trigger: str, accepted_at: datetime | None = None
) -> None:
    clean_scope = scope.strip()
    if mode not in MODES or trigger not in TRIGGERS or not clean_scope:
        raise ValueError("mode, trigger, and a non-empty scope are required")
    checks = state.setdefault("accepted_checks", [])
    checks.append(
        {
            "accepted_at": (accepted_at or utc_now()).astimezone(timezone.utc).isoformat(),
            "mode": mode,
            "scope": clean_scope,
            "trigger": trigger,
        }
    )
    del checks[:-MAX_ACCEPTED_CHECKS]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage accepted W2 asset health check metadata")
    parser.add_argument(
        "--state-file",
        default=str(Path(__file__).resolve().parents[1] / "health_state.json"),
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status", help="Show cadence and latest accepted check metadata")

    record = commands.add_parser("record-accepted", help="Record a W2 report only after user acceptance")
    record.add_argument("--mode", choices=MODES, required=True)
    record.add_argument("--scope", required=True)
    record.add_argument("--trigger", choices=TRIGGERS, required=True)

    cadence = commands.add_parser("set-cadence", help="Set a user-approved review interval")
    cadence.add_argument("--days", type=int, required=True)
    commands.add_parser("clear-cadence", help="Remove the review interval")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    state = load_state(args.state_file)
    if args.command == "status":
        print(json.dumps(status(state), ensure_ascii=False))
        return 0
    if args.command == "record-accepted":
        record_accepted(state, args.mode, args.scope, args.trigger)
    elif args.command == "set-cadence":
        if args.days < 1:
            parser.error("cadence days must be positive")
        state["cadence_days"] = args.days
    elif args.command == "clear-cadence":
        state["cadence_days"] = None
    save_state(args.state_file, state)
    print(json.dumps(status(state), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
