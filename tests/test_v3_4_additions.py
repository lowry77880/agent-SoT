"""Contract tests for v3.4.0 additions A (cross-input-set calc reads), B (calc-qual help),
C (irreversible store test mode, INV-26), and D (view export --external).

Exercises real CLI and real MCP with assert_rejected_result on every rejection.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.rejection_helpers import assert_rejected_result

ROOT = Path(__file__).resolve().parent.parent
SOT = str(ROOT / "sot.py")


class TestV34Additions(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.root = self.base / "store"
        self.pfile = self.base / "principals.json"
        self.tokens = {
            "admin": "tok-admin-34",
            "approver": "tok-app-34",
            "agent_author": "tok-ag-auth-34",
            "agent_qual": "tok-ag-qual-34",
            "agent_admin": "tok-ag-admin-34",
        }
        self.pfile.write_text(json.dumps({
            self.tokens["admin"]: {"actor": "alice.admin", "role": "admin", "principal_type": "human"},
            self.tokens["approver"]: {"actor": "bob.approver", "role": "approver", "principal_type": "human"},
            self.tokens["agent_author"]: {"actor": "author.agent", "role": "contributor", "principal_type": "agent"},
            self.tokens["agent_qual"]: {"actor": "qual.agent", "role": "qualifier", "principal_type": "agent"},
            self.tokens["agent_admin"]: {"actor": "bot.admin", "role": "admin", "principal_type": "agent"},
        }), encoding="utf-8")
        p = self.cli("init", str(self.root), "--name", "add34", "--v3", "--role", "admin", "--actor", "alice.admin")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.cli_json("store", "enable-experimental", "--feature", "multicase", "--rationale", "opt in", token_key="admin")
        self.cli_json("cases", "migrate", "--apply", "--rationale", "enable cases", token_key="admin")

    def tearDown(self):
        self._tmp.cleanup()

    def cli(self, *args, token_key=None, root=None):
        cmd = [sys.executable, SOT]
        if args and args[0] != "init":
            cmd += ["--root", str(root or self.root)]
        if token_key:
            cmd += ["--principals-file", str(self.pfile), "--principal-token", self.tokens[token_key]]
        cmd += list(args)
        return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)

    def cli_json(self, *args, token_key=None, root=None):
        p = self.cli(*args, token_key=token_key, root=root)
        self.assertEqual(p.returncode, 0, f"CLI failed ({args}):\n{p.stdout}\n{p.stderr}")
        return json.loads(p.stdout)

    def mcp(self, tool_name, arguments, token_key=None, root=None):
        cmd = [sys.executable, SOT, "--root", str(root or self.root)]
        if token_key:
            cmd += ["--principals-file", str(self.pfile), "--principal-token", self.tokens[token_key]]
        cmd += ["mcp"]
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool_name, "arguments": arguments}},
        ]
        p = subprocess.run(cmd, cwd=ROOT, input="\n".join(json.dumps(r) for r in reqs) + "\n", text=True, capture_output=True)
        lines = [ln for ln in p.stdout.splitlines() if ln.strip()]
        resp = json.loads(lines[-1]) if lines else {}
        return p, resp

    def test_A_cross_input_set_calc_reads_and_fail_closed(self):
        # Create second input set alt-set and bind a legacy calc in baseline-v1
        self.cli_json(
            "propose", "--type", "entity.created", "--subject", "eq.p1", "--kind", "equipment",
            "--title", "Pump 1", "--data", json.dumps({"flow": 10}),
            "--role", "admin", "--rationale", "seed pump", "--evidence", "note:p1",
        )
        self.cli_json(
            "propose", "--type", "input_set.defined", "--subject", "alt-set",
            "--payload", json.dumps({"kind": "scenario", "title": "Alt", "extends": "baseline-v1", "overrides": {}}),
            "--role", "admin", "--rationale", "second input set", "--evidence", "note:alt",
        )
        self.cli_json(
            "bind-calc", "--id", "b-leg", "-s", "baseline-v1", "--tool", "dummy", "--tool-version", "1.0",
            "--input", "id:eq.p1", "--result", json.dumps({"head_m": 25.0}),
            "--role", "admin", "--rationale", "legacy binding in baseline-v1",
        )
        # Consumer in alt-set reads baseline-v1/b-leg via explicit cross-input-set selector
        ok_cross = self.cli_json(
            "bind-calc", "--id", "b-down", "-s", "alt-set", "--tool", "down", "--tool-version", "1.0",
            "--input", "calc:baseline-v1/b-leg", "--role", "admin", "--rationale", "cross-set read",
        )
        self.assertTrue(ok_cross["appended"])

        # Unknown input_set fails closed
        bad_set = self.cli(
            "bind-calc", "--id", "b-bad1", "-s", "alt-set", "--tool", "down", "--tool-version", "1.0",
            "--input", "calc:no-such-set/b-leg", "--role", "admin", "--rationale", "bad set",
        )
        assert_rejected_result(self, bad_set, "INV-25.unknown_input_set")

        # Unknown binding in valid input_set fails closed
        bad_bnd = self.cli(
            "bind-calc", "--id", "b-bad2", "-s", "alt-set", "--tool", "down", "--tool-version", "1.0",
            "--input", "calc:baseline-v1/no-such-calc", "--role", "admin", "--rationale", "bad bnd",
        )
        assert_rejected_result(self, bad_bnd, "INV-25.unknown_calc_binding")

    def test_B_calc_qual_help_text(self):
        h_pub = self.cli("calc-qual", "publish", "--help")
        self.assertEqual(h_pub.returncode, 0, h_pub.stderr)
        for flag in ("--validity-envelope", "--reference-cases", "--known-limits"):
            self.assertIn(flag, h_pub.stdout)
        self.assertIn("@file", h_pub.stdout)
        self.assertIn("JSON", h_pub.stdout)

        h_reg = self.cli("calc-qual", "register", "--help")
        self.assertEqual(h_reg.returncode, 0, h_reg.stderr)
        self.assertIn("calculator:", h_reg.stdout)

    def test_C_and_D_test_mode_governance_and_external_export(self):
        # 1. Agent CANNOT flip a real store into test mode (CLI + MCP)
        r_ag = self.cli("store", "declare-test-mode", "--rationale", "bot try", token_key="agent_admin")
        assert_rejected_result(self, r_ag, "INV-26.test_mode_requires_human_admin")
        _, r_ag_mcp = self.mcp("store_declare_test_mode", {"rationale": "bot try"}, token_key="agent_admin")
        assert_rejected_result(self, r_ag_mcp, "INV-26.test_mode_requires_human_admin")

        # Real store (not in test mode) still rejects agent case activation
        self.cli_json("case", "define", "case.c1", "--category", "feedstock", "--role", "contributor", "--rationale", "c1")
        r_real = self.cli("case", "activate", "case.c1", "--reason", "agent try on real store", token_key="agent_admin")
        assert_rejected_result(self, r_real, "INV-25.case_governance_requires_human")

        # 2. Human admin with token irreversibly declares test mode
        self.cli_json("store", "declare-test-mode", "--rationale", "enable test mode", token_key="admin")
        # Cannot turn off or re-declare
        r_off = self.cli(
            "propose", "--type", "store.test_mode_declared", "--subject", "project.add34",
            "--payload", json.dumps({"enabled": False}), "--role", "admin", "--rationale", "turn off",
            token_key="admin",
        )
        assert_rejected_result(self, r_off, "INV-26.test_mode_irreversible")

        # 3. In test mode, agent CAN activate case & qualify another author's calc, with test_mode: true
        act = self.cli_json("case", "activate", "case.c1", "--reason", "agent ok in test mode", token_key="agent_admin")
        self.assertTrue(act["event"].get("test_mode"))
        self.assertEqual(act["event"].get("principal_type"), "agent")

        # Separation of duties STILL holds: author agent cannot qualify own calc, another agent qualifier CAN
        csha = hashlib.sha256(b"print(1)").hexdigest()
        self.cli_json("calc-qual", "register", "calculator:tm_calc", "--title", "TM Calc", token_key="agent_author")
        self.cli_json(
            "calc-qual", "publish", "calculator:tm_calc", "--version", "1.0", "--code-sha256", csha,
            "--method-basis", "basis", "--validity-envelope", json.dumps({"x": {"min": 0, "max": 10}}),
            "--reference-cases", json.dumps([{"name": "r1", "inputs": {"x": 5}, "expected": {"y": 5}, "passed": True}]),
            token_key="agent_author",
        )
        self.cli_json("calc-qual", "submit-review", "calculator:tm_calc", "--version", "1.0", token_key="agent_author")
        r_self = self.cli("calc-qual", "qualify", "calculator:tm_calc", "--version", "1.0", token_key="agent_author")
        assert_rejected_result(self, r_self, "INV-24.qualifier_authority_required")
        # Even an agent WITH qualifier role cannot self-qualify a version it authored
        self.cli_json("calc-qual", "register", "calculator:tm_self", "--title", "TM Self", token_key="agent_qual")
        self.cli_json("calc-qual", "publish", "calculator:tm_self", "--version", "1.0", "--code-sha256", csha, "--method-basis", "basis", "--validity-envelope", json.dumps({"x": {"min": 0, "max": 10}}), "--reference-cases", json.dumps([{"name": "r1", "inputs": {"x": 5}, "expected": {"y": 5}, "passed": True}]), token_key="agent_qual")
        self.cli_json("calc-qual", "submit-review", "calculator:tm_self", "--version", "1.0", token_key="agent_qual")
        r_self2 = self.cli("calc-qual", "qualify", "calculator:tm_self", "--version", "1.0", token_key="agent_qual")
        assert_rejected_result(self, r_self2, "INV-24.self_qualification_forbidden")
        q_ok = self.cli_json("calc-qual", "qualify", "calculator:tm_calc", "--version", "1.0", token_key="agent_qual")
        ev_lines = [json.loads(ln) for ln in (self.root / "events" / "events.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
        q_ev = ev_lines[-1]
        self.assertEqual(q_ev["type"], "calculator.qualified")
        self.assertTrue(q_ev.get("test_mode"))
        self.assertEqual(q_ev.get("principal_type"), "agent")

        # 4. Views and validate carry visible TEST MODE watermark / flag
        v_raw = self.cli("view", "view.agent_brief")
        self.assertEqual(v_raw.returncode, 0, v_raw.stderr)
        self.assertIn("TEST MODE", v_raw.stdout)
        val = self.cli_json("validate", "--json")
        self.assertTrue(val.get("test_mode"))

        # 5. External release path (D): agent REJECTED, human SUCCEEDS without watermark + manifest + event
        out_file = self.base / "external_brief.md"
        r_ext_ag = self.cli("view", "export", "view.agent_brief", "--external", "--output", str(out_file), token_key="agent_admin")
        assert_rejected_result(self, r_ext_ag, "INV-26.external_export_requires_human")
        _, r_ext_mcp_ag = self.mcp("view_export_external", {"view_id": "view.agent_brief"}, token_key="agent_admin")
        assert_rejected_result(self, r_ext_mcp_ag, "INV-26.external_export_requires_human")

        ext_ok = self.cli_json("view", "export", "view.agent_brief", "--external", "--output", str(out_file), token_key="admin")
        self.assertEqual(ext_ok["event"]["type"], "view.exported_external")
        self.assertNotIn("TEST MODE", ext_ok["body"])
        self.assertNotIn("TEST MODE", out_file.read_text(encoding="utf-8"))
        manifest = json.loads((self.base / "external_brief.md.manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(manifest["test_mode"])
        self.assertTrue(manifest["view_stamp_hash"])
        self.assertEqual(manifest["output_sha256"], hashlib.sha256(out_file.read_bytes()).hexdigest())
        self.assertGreaterEqual(manifest["signoffs"]["agent"], 2)

        # Also verify init --v3 --test-mode genesis flag
        tm_root = self.base / "tm_genesis"
        p_init = self.cli("init", str(tm_root), "--name", "tm-gen", "--v3", "--test-mode", "--role", "admin", "--actor", "alice.admin")
        self.assertEqual(p_init.returncode, 0, p_init.stdout + p_init.stderr)
        val_gen = self.cli_json("validate", "--json", root=tm_root)
        self.assertTrue(val_gen.get("test_mode"))
