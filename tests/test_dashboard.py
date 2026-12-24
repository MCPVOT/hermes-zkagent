#!/usr/bin/env python3
"""Tests for the Desktop pane's backend (dashboard/plugin_api.py).

No zkagent binary and no Hermes install are needed: `_run_verify` is the one subprocess, so
it is replaced by a counter that returns a canned verdict. What the tests pin down:

- the verify memo runs the binary once over unchanged artifacts, and again when an input
  changes (the pane polls `/latest` on a timer — before the memo, every poll spawned it);
- an unavailable/failed spawn is NOT cached, because the next poll must be allowed to retry;
- `/latest` returns the paste-able verify command and no absolute path.

Run: python3 tests/test_dashboard.py
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DASHBOARD = REPO / "dashboard" / "plugin_api.py"


def _ensure_fastapi() -> None:
    """CI installs no third-party package for this stdlib-only plugin. The route decorators
    are evaluated at import time, so a minimal stub is enough to import the module."""
    try:
        import fastapi  # noqa: F401  (present in the gateway's venv)
        return
    except ImportError:
        pass

    stub = types.ModuleType("fastapi")

    class APIRouter:  # pragma: no cover - import shim
        def get(self, *_a, **_k):
            return lambda fn: fn

    stub.APIRouter = APIRouter
    sys.modules["fastapi"] = stub


def load_dashboard(home: Path):
    os.environ["HERMES_HOME"] = str(home)
    _ensure_fastapi()
    spec = importlib.util.spec_from_file_location(f"zkapi_{home.name}", DASHBOARD)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module._VERIFY_CACHE.clear()
    return module


class DashboardCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="zkdash-")
        self.home = Path(self.tmp.name) / "home"
        self.plugin_dir = self.home / "plugin-data" / "zkagent-attest"
        self.run_dir = self.plugin_dir / "runs" / "run-1001"
        (self.run_dir).mkdir(parents=True)
        (self.plugin_dir / "keys").mkdir(parents=True)
        (self.run_dir / "receipt.json").write_text(json.dumps({"action_count": 2, "total_amount": 4, "completed_at": 1700000000, "trace_root": "ab" * 32}))
        (self.run_dir / "proof.json").write_text(json.dumps({"proof": "stub"}))
        (self.run_dir / "policy.json").write_text(json.dumps({"policy": {"max_amount": 20}}))
        state = {"runs": [{"run_id": 1001, "dir": str(self.run_dir), "actions": 2, "total": 4, "cap": 20, "verdict": "accept", "reason": None, "at": 1700000000}]}
        (self.plugin_dir / "state.json").write_text(json.dumps(state))
        (self.plugin_dir / "pending.jsonl").write_text(json.dumps({"tool": "read_file"}) + "\n")
        self.m = load_dashboard(self.home)

    def tearDown(self):
        self.tmp.cleanup()

    def stub(self, result=None):
        calls = []
        payload = result if result is not None else {"available": True, "exit": 0, "ok": True, "verdict": "accept", "disclosure": None}

        def fake(run_dir, disclosure=None):
            calls.append((str(run_dir), None if disclosure is None else str(disclosure)))
            return dict(payload)

        self.m._run_verify = fake
        return calls


class TestVerifyMemo(DashboardCase):
    def test_unchanged_artifacts_run_once(self):
        calls = self.stub()
        first = self.m._verify(self.run_dir)
        second = self.m._verify(self.run_dir)
        self.assertEqual(len(calls), 1, "the second call must come from the memo")
        self.assertEqual(first, second)

    def test_changed_input_misses_the_memo(self):
        calls = self.stub()
        self.m._verify(self.run_dir)
        # Rewrite the receipt with different content: the signature is (mtime_ns, size).
        (self.run_dir / "receipt.json").write_text(json.dumps({"action_count": 3, "total_amount": 5, "completed_at": 1700000001, "trace_root": "cd" * 32}))
        self.m._verify(self.run_dir)
        self.assertEqual(len(calls), 2)

    def test_new_disclosure_is_its_own_key(self):
        calls = self.stub()
        self.m._verify(self.run_dir)
        disclosure = self.run_dir / "disclosure-0.json"
        disclosure.write_text(json.dumps({"leaf_digest": "00", "path": []}))
        self.m._verify(self.run_dir, disclosure=disclosure)
        self.m._verify(self.run_dir, disclosure=disclosure)
        self.assertEqual(len(calls), 2, "main verify + one disclosure verify, then memo")

    def test_unavailable_result_is_not_cached(self):
        calls = self.stub({"available": False, "error": "zkagent binary not found"})
        self.m._verify(self.run_dir)
        self.m._verify(self.run_dir)
        self.assertEqual(len(calls), 2, "a missing binary must be retried on the next poll")

    def test_cached_result_is_a_copy(self):
        self.stub()
        first = self.m._verify(self.run_dir)
        first["tampered"] = True
        self.assertNotIn("tampered", self.m._verify(self.run_dir))


class TestLatestPayload(DashboardCase):
    def test_latest_exposes_a_relative_verify_command(self):
        self.stub()
        payload = self.m.latest()
        self.assertTrue(payload["attested"])
        self.assertEqual(payload["run_name"], "run-1001")
        command = payload["verify_command"]
        self.assertIn("$HERMES_HOME/plugin-data/zkagent-attest/keys", command)
        self.assertIn("runs/run-1001/receipt.json", command)
        self.assertNotIn(str(self.home), command, "an absolute path must not leave the module")
        self.assertNotIn(str(self.home), json.dumps(payload))
        self.assertEqual(payload["recheck"]["verdict"], "accept")
        self.assertEqual(payload["pending_actions"], 1)

    def test_no_runs_means_no_command(self):
        self.stub()
        (self.plugin_dir / "state.json").write_text(json.dumps({"runs": []}))
        payload = self.m.latest()
        self.assertFalse(payload["attested"])
        self.assertIsNone(payload["verify_command"])
        self.assertIsNone(payload["run_name"])


class TestFileMemo(DashboardCase):
    def test_state_is_read_once_until_its_signature_moves(self):
        reads = []
        real = self.m._read_json

        def counting(path):
            reads.append(path.name)
            return real(path)

        self.m._read_json = counting
        self.m._state()
        self.m._state()
        self.assertEqual(reads.count("state.json"), 1, "a poll must not re-parse an unchanged state.json")
        state = json.loads((self.plugin_dir / "state.json").read_text())
        state["note"] = "changed"
        (self.plugin_dir / "state.json").write_text(json.dumps(state))
        self.m._state()
        self.assertEqual(reads.count("state.json"), 2, "a rewritten state.json must be re-read")

    def test_pending_count_tracks_appends(self):
        self.assertEqual(self.m._pending_count(), 1)
        with open(self.plugin_dir / "pending.jsonl", "a") as handle:
            handle.write(json.dumps({"tool": "terminal"}) + "\n")
        self.assertEqual(self.m._pending_count(), 2, "an appended row must change the count")

    def test_missing_state_returns_empty_and_recovers(self):
        (self.plugin_dir / "state.json").unlink()
        self.assertEqual(self.m._state(), {})
        (self.plugin_dir / "state.json").write_text(json.dumps({"runs": []}))
        self.assertEqual(self.m._state(), {"runs": []})


if __name__ == "__main__":
    unittest.main(verbosity=2)
