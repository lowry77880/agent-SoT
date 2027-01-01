"""Contract tests for v3.3.3 structural commit-gate sign-off registry (S1) and protected payload keys (S2)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sot_pkg import core
from sot_pkg.signoff_registry import (
    SIGNOFF_REGISTRY,
    assert_events_classified_and_protected,
    enforce_protected_payload_keys,
)
from tests.rejection_helpers import assertRejected, assert_rejected_result


def run_sot(*args):
    return subprocess.run([sys.executable, str(ROOT / "sot.py"), *args], capture_output=True, text=True)


def run_mcp(store, pf, tok, name, arguments):
    req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}) + "\n"
    cmd = [sys.executable, str(ROOT / "sot.py"), "--root", str(store)]
    if pf:
        cmd += ["--principals-file", str(pf)]
    if tok:
        cmd += ["--principal-token", str(tok)]
    cmd.append("mcp")
    p = subprocess.run(cmd, input=req, capture_output=True, text=True)
    lines = [ln for ln in p.stdout.strip().splitlines() if ln.strip()]
    return json.loads(lines[-1]) if lines else {"error": p.stderr}


class TestV333SignoffRegistryAndProtectedKeys(unittest.TestCase):
    def test_s1_every_registered_event_type_is_classified_and_unclassified_rejected(self):
        """S1: Every registered event type in core.EVENT_TYPES must be in SIGNOFF_REGISTRY; unclassified types are default-denied."""
        unclassified = sorted(set(core.EVENT_TYPES) - set(SIGNOFF_REGISTRY.keys()))
        self.assertEqual(unclassified, [], f"Unclassified event types in core.EVENT_TYPES: {unclassified}")
        with assertRejected(self, "GATE.unclassified_event_type"):
            assert_events_classified_and_protected({}, [{"type": "unregistered.custom_signoff", "subject": "x", "payload": {}}])

    def test_s1_e04_3_agent_review_checked_rejected_cli_and_mcp(self):
        """S1 / E04.3: Agent reviewer cannot record review.checked in a normal v3 store via CLI or MCP."""
        with tempfile.TemporaryDirectory() as td:
            store = Path(td) / "store"
            pf = Path(td) / "principals.json"
            pf.write_text(json.dumps({
                "tok-admin": {"actor": "maren", "role": "admin", "principal_type": "human", "party": "owner"},
                "tok-human-rev": {"actor": "nora", "role": "reviewer", "principal_type": "human", "party": "owner"},
                "tok-agent-rev": {"actor": "dune", "role": "reviewer", "principal_type": "agent", "party": "contractor"},
            }), encoding="utf-8")
            self.assertEqual(run_sot("init", str(store), "--name", "s1-rev", "--v3").returncode, 0)
            r_seed = run_sot(
                "--root", str(store), "--principals-file", str(pf), "--principal-token", "tok-admin",
                "propose", "--type", "entity.created", "--subject", "assembly.wall.n",
                "--payload", json.dumps({"kind": "assembly", "title": "Wall", "data": {}}),
                "--role", "admin", "--actor", "maren", "--rationale", "seed",
            )
            self.assertEqual(r_seed.returncode, 0, r_seed.stdout + r_seed.stderr)

            r_cli = run_sot(
                "--root", str(store), "--principals-file", str(pf), "--principal-token", "tok-agent-rev",
                "review", "check", "assembly.wall.n", "--result", "pass", "--basis", "agent re-derived",
                "--role", "reviewer", "--actor", "dune", "--rationale", "agent check",
            )
            assert_rejected_result(self, r_cli, "FR-22.human_principal_required")

            r_mcp = run_mcp(store, str(pf), "tok-agent-rev", "review", {
                "action": "check", "subject": "assembly.wall.n", "result": "pass", "basis": "agent re-derived",
                "role": "reviewer", "actor": "dune", "rationale": "agent check",
            })
            assert_rejected_result(self, r_mcp, "FR-22.human_principal_required")

            r_ok = run_sot(
                "--root", str(store), "--principals-file", str(pf), "--principal-token", "tok-human-rev",
                "review", "check", "assembly.wall.n", "--result", "pass", "--basis", "human re-derived",
                "--role", "reviewer", "--actor", "nora", "--rationale", "human check",
            )
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)

    def test_s2_fuzz_every_event_type_rejects_test_mode_false(self):
        """S2: Fuzz every registered event type (except store.test_mode_declared) with payload test_mode=False; all rejected with INV-26.test_mode_irreversible."""
        for et in sorted(core.EVENT_TYPES):
            if et == "store.test_mode_declared":
                continue
            for bad_payload in ({"test_mode": False}, {"nested": {"test_mode": False}}):
                with assertRejected(self, "INV-26.test_mode_irreversible"):
                    enforce_protected_payload_keys({"test_mode": True}, {"type": et, "subject": "x", "payload": bad_payload})

        with tempfile.TemporaryDirectory() as td:
            store = Path(td) / "store"
            pf = Path(td) / "principals.json"
            pf.write_text(json.dumps({
                "tok-admin": {"actor": "maren", "role": "admin", "principal_type": "human", "party": "owner"},
            }), encoding="utf-8")
            self.assertEqual(run_sot("init", str(store), "--name", "s2-fuzz", "--v3").returncode, 0)
            r_cli = run_sot(
                "--root", str(store), "--principals-file", str(pf), "--principal-token", "tok-admin",
                "propose", "--type", "entity.created", "--subject", "eq.p1",
                "--payload", json.dumps({"kind": "equipment", "title": "P1", "data": {}, "test_mode": False}),
                "--role", "admin", "--actor", "maren", "--rationale", "fuzz cli",
            )
            assert_rejected_result(self, r_cli, "INV-26.test_mode_irreversible")

            r_mcp = run_mcp(store, str(pf), "tok-admin", "propose", {
                "type": "entity.created", "subject": "eq.p1",
                "payload": {"kind": "equipment", "title": "P1", "data": {}, "test_mode": False},
                "role": "admin", "actor": "maren", "rationale": "fuzz mcp",
            })
            assert_rejected_result(self, r_mcp, "INV-26.test_mode_irreversible")


if __name__ == "__main__":
    unittest.main()
