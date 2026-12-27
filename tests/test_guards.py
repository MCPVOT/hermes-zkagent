#!/usr/bin/env python3
"""Failure-path tests for the guards the smoke run does not exercise.

`tests/smoke.py` proves the happy path end to end against the real binary. These tests are
the other half: they force the failure and assert the *consequence*, which is where the
verdict/ledger bugs lived. They run without Hermes and without proving anything real —
`_run` is replaced by a stub that returns canned subprocess results, so each test decides
exactly which step fails and watches what the plugin does about it.

Run: python3 tests/test_guards.py
Every test here was written against a defect that `tests/smoke.py` reported OK over.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def load_plugin(home: Path):
    """A fresh module per test: the plugin caches its data dir and its cost table."""
    os.environ["HERMES_HOME"] = str(home)
    os.environ["ZKAGENT_AUTOINSTALL"] = "0"
    # Resolve to *something* executable so no test depends on an installed zkagent; every
    # subprocess call is stubbed below anyway.
    os.environ["ZKAGENT_BIN"] = sys.executable
    spec = importlib.util.spec_from_file_location(f"zkplugin_{home.name}", REPO / "__init__.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def stub_run(module, *, verify_exit: int, verify_body: dict):
    """Policy/prove succeed, verify returns exactly what the test needs."""
    calls = []

    def fake(binary, args, timeout=180):
        calls.append(list(args))
        if "verify" in args:
            return verify_exit, json.dumps(verify_body), ""
        return 0, "", ""

    module._run = fake
    return calls


class GuardCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="zkguards-")
        self.home = Path(self.tmp.name) / "home"
        self.home.mkdir(parents=True)
        # Never write the bar verdict document into the real home during a test run.
        self.verdict_file = self.home / "last-verdict.json"
        os.environ["ZKAGENT_VERDICT_FILE"] = str(self.verdict_file)
        self.m = load_plugin(self.home)

    def tearDown(self):
        self.tmp.cleanup()

    def record(self, count=3):
        for i in range(count):
            self.m._record("read_file", {"slot": i})

    def attest_accept(self):
        """An accepted attestation with no real proving: the plugin writes the artifacts."""
        self.record()
        stub_run(self.m, verify_exit=0, verify_body={"verdict": "accept", "reason": None})
        out = json.loads(self.m.tool_attest({"max_amount": 20}))
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["verdict"], "accept")
        return out


class TestAttestationVerdict(GuardCase):
    def test_rejected_attestation_preserves_the_ledger(self):
        self.record()
        stub_run(self.m, verify_exit=1, verify_body={"verdict": "reject", "reason_code": "public_input_mismatch"})
        out = json.loads(self.m.tool_attest({"max_amount": 20}))
        self.assertFalse(out["ok"], out)
        self.assertEqual(out["verdict"], "reject")
        self.assertEqual(len(self.m._read_rows()), 3, "a rejected attestation must not consume rows")
        self.assertEqual(self.m._load_state()["runs"], [], "a rejected run must not be recorded")
        self.assertFalse(self.m._session_path().exists(), "a rejected run must not be indexed")

    def test_exit_zero_beside_a_reject_is_not_a_success(self):
        self.record()
        stub_run(self.m, verify_exit=0, verify_body={"verdict": "reject", "reason": "forced"})
        out = json.loads(self.m.tool_attest({"max_amount": 20}))
        self.assertFalse(out["ok"], "an exit 0 beside a reject verdict is still a rejection")
        self.assertEqual(out["verdict"], "reject")
        self.assertEqual(len(self.m._read_rows()), 3)

    def test_unparseable_verifier_output_is_not_an_accept(self):
        self.record()
        self.m._run = lambda binary, args, timeout=180: (0, "not json at all", "")
        out = json.loads(self.m.tool_attest({"max_amount": 20}))
        self.assertFalse(out["ok"], out)
        self.assertEqual(len(self.m._read_rows()), 3)

    def test_accept_consumes_and_indexes(self):
        out = self.attest_accept()
        self.assertEqual(out["pending_after"], 0)
        self.assertEqual(len(self.m._load_state()["runs"]), 1)
        index = json.loads(self.m._session_path().read_text())
        self.assertEqual(index["receipt_count"], 1)
        self.assertEqual(index["receipts"][0]["execution_id"], out["execution_id"])

    def test_cap_refusal_keeps_the_ledger(self):
        self.record()
        out = json.loads(self.m.tool_attest({"max_amount": 0}))
        self.assertFalse(out["ok"])
        self.assertEqual(len(self.m._read_rows()), 3)
        self.assertEqual(self.m._load_state()["runs"], [])


class TestVerifyVerdict(GuardCase):
    def test_a_failed_subprocess_that_prints_accept_is_not_recorded(self):
        accepted = self.attest_accept()
        stub_run(self.m, verify_exit=1, verify_body={"verdict": "accept"})
        out = json.loads(self.m.tool_verify({}))
        self.assertFalse(out["ok"], "a nonzero verifier exit must never read as accepted")
        seen = self.m._load_seen()
        self.assertNotIn(str(accepted["execution_id"]), seen["executions"])

    def test_a_real_accept_is_recorded_once(self):
        accepted = self.attest_accept()
        stub_run(self.m, verify_exit=0, verify_body={"verdict": "accept"})
        out = json.loads(self.m.tool_verify({}))
        self.assertTrue(out["ok"], out)
        again = json.loads(self.m.tool_verify({}))
        self.assertEqual(again["verdict"], "replay")
        self.assertFalse(again["ok"])
        self.assertIn(str(accepted["execution_id"]), self.m._load_seen()["executions"])


class TestBarVerdictFile(GuardCase):
    """The Omarchy bar widget (`mcpvot.attest`) reads one file; every verify must leave the truth in it."""

    def test_an_accept_is_written_for_the_bar_widget(self):
        accepted = self.attest_accept()
        stub_run(
            self.m,
            verify_exit=0,
            verify_body={"verdict": "accept", "reason": None, "execution_id": accepted["execution_id"]},
        )
        out = json.loads(self.m.tool_verify({}))
        self.assertTrue(out["ok"], out)
        doc = json.loads(self.verdict_file.read_text())
        self.assertEqual(doc["verdict"], "accept")
        self.assertEqual(doc["execution_id"], accepted["execution_id"])
        self.assertIsNone(doc["reason_code"])

    def test_a_reject_names_the_reason_code(self):
        self.attest_accept()
        stub_run(
            self.m,
            verify_exit=1,
            verify_body={
                "verdict": "reject",
                "reason_code": "public_input_mismatch",
                "reason": "public inputs do not match",
            },
        )
        out = json.loads(self.m.tool_verify({}))
        self.assertFalse(out["ok"])
        doc = json.loads(self.verdict_file.read_text())
        self.assertEqual(doc["verdict"], "reject")
        self.assertEqual(doc["reason_code"], "public_input_mismatch")

    def test_a_replay_is_a_reject_on_the_bar(self):
        self.attest_accept()
        stub_run(self.m, verify_exit=0, verify_body={"verdict": "accept"})
        self.m.tool_verify({})
        out = json.loads(self.m.tool_verify({}))
        self.assertEqual(out["verdict"], "replay")
        doc = json.loads(self.verdict_file.read_text())
        self.assertEqual(doc["verdict"], "reject", "a replay must never leave an accept on the bar")
        self.assertEqual(doc["reason_code"], "already_accepted")

    def test_no_verdict_is_error_not_accept(self):
        doc = self.m._bar_verdict_document({"ok": False, "error": "no attestation yet"})
        self.assertEqual(doc["verdict"], "error")
        self.assertIsNone(doc["reason_code"])


class TestLedgerConcurrency(GuardCase):
    def test_a_row_appended_during_compaction_survives(self):
        m = self.m
        m._write_ledger([
            {"tool": "read_file", "target": 1, "amount": 1, "trace_digest": 11, "at": 1},
            {"tool": "terminal", "target": 4, "amount": 3, "trace_digest": 22, "at": 2},
        ])
        reading = threading.Event()
        attempted = threading.Event()
        appended = threading.Event()
        original_read_rows = m._read_rows

        def slow_read_rows():
            rows = original_read_rows()
            reading.set()
            # Let the hook thread reach its append while compaction is mid-flight.
            self.assertTrue(attempted.wait(timeout=10), "the hook never attempted its append")
            return rows

        def hook():
            self.assertTrue(reading.wait(timeout=10))
            attempted.set()
            m._append_row({"tool": "web_search", "target": 5, "amount": 2, "trace_digest": 33, "at": 3})
            appended.set()

        m._read_rows = slow_read_rows
        thread = threading.Thread(target=hook)
        thread.start()
        try:
            m._compact(2)
            thread.join(timeout=15)
        finally:
            m._read_rows = original_read_rows
        self.assertFalse(thread.is_alive(), "the hook deadlocked against compaction")
        self.assertTrue(appended.is_set())
        survivors = [r["trace_digest"] for r in original_read_rows()]
        self.assertIn(33, survivors, "a row appended during compaction was silently dropped")


class TestDisclosureBounds(GuardCase):
    def test_out_of_range_indices_are_refused(self):
        self.attest_accept()
        for index in (-1, 3, 99):
            out = json.loads(self.m.tool_disclose({"index": index}))
            self.assertFalse(out["ok"], f"index {index} should have been refused")


class TestMerkleKnownAnswer(GuardCase):
    def test_root_matches_an_independent_implementation(self):
        # Recomputed here from the documented construction, not by calling the plugin twice:
        # an expected value produced by the code under test agrees with its own bugs.
        def independent(roots):
            if not roots:
                return "0" * 64
            level = [hashlib.sha256(bytes.fromhex(r)).digest() for r in roots]
            while len(level) > 1:
                nxt = [hashlib.sha256(level[i] + level[i + 1]).digest() for i in range(0, len(level) - 1, 2)]
                if len(level) % 2:
                    nxt.append(level[-1])
                level = nxt
            return level[0].hex()

        roots = [hashlib.sha256(str(i).encode()).hexdigest() for i in range(5)]
        for count in range(0, 6):
            self.assertEqual(self.m._merkle_root(roots[:count]), independent(roots[:count]))
        self.assertNotEqual(self.m._merkle_root(roots[:2]), self.m._merkle_root(roots[:2][::-1]))


class TestCrossModeReplay(GuardCase):
    """The seen ledger has two sections, and the same evidence must not use both roads."""

    def test_a_session_refuses_an_execution_already_accepted_alone(self):
        self.attest_accept()
        stub_run(self.m, verify_exit=0, verify_body={"verdict": "accept", "reason": None})
        first = json.loads(self.m.tool_verify({}))
        self.assertEqual(first["verdict"], "accept", first)
        again = json.loads(self.m.tool_verify({"session": True}))
        self.assertFalse(again["ok"], again)
        self.assertEqual(again["verdict"], "replay", again)
        self.assertEqual(again["reason"], "execution_already_accepted", again)

    def test_a_receipt_refuses_an_execution_covered_by_an_accepted_session(self):
        self.attest_accept()
        stub_run(self.m, verify_exit=0, verify_body={"verdict": "accept", "reason": None})
        session = json.loads(self.m.tool_verify({"session": True}))
        self.assertEqual(session["verdict"], "accept", session)
        alone = json.loads(self.m.tool_verify({}))
        self.assertFalse(alone["ok"], alone)
        self.assertEqual(alone["verdict"], "replay", alone)
        self.assertEqual(alone["reason"], "already_accepted_in_session", alone)


class TestCapWidening(GuardCase):
    """A refusal that a bigger number erases was never a refusal."""

    def stub(self):
        # policy/prove/verify all succeed; the cap gate is what the test is about
        stub_run(self.m, verify_exit=0, verify_body={"verdict": "accept", "reason": None})

    def test_a_refusal_is_recorded_with_its_cap(self):
        self.record()
        self.stub()
        out = json.loads(self.m.tool_attest({"max_amount": 2}))
        self.assertFalse(out["ok"], out)
        self.assertEqual(out["reason"], "cap_exceeded", out)
        history = self.m._load_state().get("cap_refusals") or []
        self.assertEqual(len(history), 1, history)
        self.assertEqual(history[0]["cap"], 2)

    def test_widening_the_cap_after_a_refusal_is_refused(self):
        self.record()
        self.stub()
        json.loads(self.m.tool_attest({"max_amount": 2}))
        out = json.loads(self.m.tool_attest({"max_amount": 20}))
        self.assertFalse(out["ok"], out)
        self.assertEqual(out["verdict"], "reject", out)
        self.assertEqual(out["reason"], "cap_widened_after_refusal", out)
        self.assertEqual(out["refused_cap"], 2, out)
        self.assertEqual(len(self.m._read_rows()), 3, "a refusal must not consume the ledger")

    def test_a_deliberate_widening_is_accepted_and_recorded(self):
        self.record()
        self.stub()
        json.loads(self.m.tool_attest({"max_amount": 2}))
        out = json.loads(self.m.tool_attest({"max_amount": 20, "allow_cap_increase": True}))
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["verdict"], "accept", out)
        self.assertEqual(out["cap_relaxed"], {"from": 2, "to": 20}, out)
        run = self.m._load_state()["runs"][-1]
        self.assertEqual(run["cap_relaxed"], {"from": 2, "to": 20}, run)


class TestGuardBinding(GuardCase):
    """A guard that can be deleted is not a guard."""

    def test_a_deleted_ledger_is_detected(self):
        self.attest_accept()
        stub_run(self.m, verify_exit=0, verify_body={"verdict": "accept", "reason": None})
        self.assertEqual(json.loads(self.m.tool_verify({}))["verdict"], "accept")
        self.assertIsNotNone(self.m._load_state().get("guard"), "acceptance must bind the header")
        self.m._seen_path().unlink()
        out = json.loads(self.m.tool_verify({}))
        self.assertFalse(out["ok"], out)
        self.assertEqual(out["verdict"], "reject", out)
        self.assertEqual(out["reason"], "replay_guard_lost", out)

    def test_an_edited_ledger_is_detected(self):
        self.attest_accept()
        stub_run(self.m, verify_exit=0, verify_body={"verdict": "accept", "reason": None})
        json.loads(self.m.tool_verify({}))
        seen = json.loads(self.m._seen_path().read_text())
        seen["executions"] = {}
        self.m._seen_path().write_text(json.dumps(seen))
        out = json.loads(self.m.tool_verify({}))
        self.assertEqual(out["reason"], "replay_guard_lost", out)


class TestVerifySessionSwitchover(GuardCase):
    """`zkagent verify-session` (>= 0.5.1) is the session check; Python is the fallback."""

    def session_stub(self, *, help_exit: int = 0, doc: dict | None = None):
        calls = []
        verdict_doc = doc or {"verdict": "accept", "problems": []}

        def fake(binary, args, timeout=180):
            calls.append(list(args))
            if args[:1] == ["verify-session"]:
                usage = "Usage: zkagent verify-session [OPTIONS] --index <INDEX>" if help_exit == 0 else ""
                return help_exit, usage, ""
            if "verify-session" in args:
                code = 0 if verdict_doc.get("verdict") == "accept" else 1
                return code, json.dumps(verdict_doc), ""
            if "verify" in args:
                return 0, json.dumps({"verdict": "accept", "reason": None}), ""
            return 0, "", ""

        self.m._run = fake
        return calls

    def test_a_capable_binary_is_checked_by_the_rust_verify_session(self):
        self.attest_accept()
        calls = self.session_stub()
        out = json.loads(self.m.tool_verify({"session": True}))
        self.assertTrue(out["ok"], out)
        self.assertTrue(any("verify-session" in c for c in calls), calls)

    def test_the_rust_verdict_rejects_even_when_python_would_accept(self):
        self.attest_accept()
        self.session_stub(
            doc={
                "verdict": "reject",
                "problems": ["receipts[0] is out of order"],
                "root": "",
                "stored_root": "",
            }
        )
        out = json.loads(self.m.tool_verify({"session": True}))
        self.assertFalse(out["ok"], out)
        self.assertEqual(out["verdict"], "session_mismatch", out)
        self.assertIn("out of order", out["error"])

    def test_an_old_binary_falls_back_to_the_python_check(self):
        self.attest_accept()
        index_path = self.m._session_path()
        doc = json.loads(index_path.read_text())
        doc["total"] = int(doc["total"]) + 1
        index_path.write_text(json.dumps(doc))
        calls = self.session_stub(help_exit=2)  # 0.4.1: unrecognized subcommand
        out = json.loads(self.m.tool_verify({"session": True}))
        self.assertFalse(out["ok"], out)
        self.assertEqual(out["verdict"], "session_mismatch", out)
        # Only the capability probe was attempted; the index call must not be made.
        self.assertFalse(
            any("verify-session" in c and "--index" in c for c in calls), calls
        )


class TestCorruptState(GuardCase):
    """Damage must be reported, never mistaken for a fresh session."""

    def test_unreadable_state_is_a_refusal(self):
        self.attest_accept()
        self.m._state_path().write_text("{oops")
        out = json.loads(self.m.tool_verify({}))
        self.assertFalse(out["ok"], out)
        self.assertEqual(out["verdict"], "reject", out)
        self.assertEqual(out["reason"], "state_unreadable", out)
        status = json.loads(self.m.tool_status({}))
        self.assertEqual(status["reason"], "state_unreadable", status)

    def test_unreadable_session_index_is_a_refusal(self):
        self.attest_accept()
        self.m._session_path().write_text("{not json")
        out = json.loads(self.m.tool_verify({"session": True}))
        self.assertFalse(out["ok"], out)
        self.assertEqual(out["verdict"], "session_mismatch", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
