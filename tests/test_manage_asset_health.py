import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "manage_asset_health.py"
SPEC = importlib.util.spec_from_file_location("manage_asset_health", SCRIPT)
HEALTH = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = HEALTH
SPEC.loader.exec_module(HEALTH)


class AssetHealthStateTests(unittest.TestCase):
    def test_unconfigured_state_never_claims_a_check_is_due(self):
        result = HEALTH.status(HEALTH.default_state())
        self.assertFalse(result["cadence_configured"])
        self.assertIsNone(result["due"])
        self.assertIsNone(result["latest_accepted_check"])

    def test_cadence_is_based_on_accepted_w2_checks_not_w1_reviews(self):
        state = HEALTH.default_state()
        state["cadence_days"] = 30
        HEALTH.record_accepted(
            state,
            "deep",
            "ai-workspace-improver",
            "explicit",
            datetime(2026, 8, 1, tzinfo=timezone.utc),
        )
        before = HEALTH.status(state, datetime(2026, 8, 20, tzinfo=timezone.utc))
        after = HEALTH.status(state, datetime(2026, 9, 1, tzinfo=timezone.utc))
        self.assertFalse(before["due"])
        self.assertTrue(after["due"])
        self.assertNotIn("completed_reviews", json.dumps(state))

    def test_record_contains_only_minimal_accepted_metadata(self):
        state = HEALTH.default_state()
        HEALTH.record_accepted(state, "quick", "workspace", "asset-change")
        self.assertEqual(
            set(state["accepted_checks"][0]),
            {"accepted_at", "mode", "scope", "trigger"},
        )

    def test_state_round_trip_and_clear_cadence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "health_state.json"
            state = HEALTH.default_state()
            state["cadence_days"] = 14
            HEALTH.record_accepted(state, "deep", "skill-x", "cadence")
            HEALTH.save_state(path, state)
            loaded = HEALTH.load_state(path)
            self.assertEqual(loaded["cadence_days"], 14)
            self.assertEqual(loaded["accepted_checks"][0]["scope"], "skill-x")


if __name__ == "__main__":
    unittest.main()
