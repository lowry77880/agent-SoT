"""Contract & regression tests for Blind Run 7 (Clearwater) product fixes (2a, 2b, 2c, 2d)."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rejection_helpers import assert_rejected_result

ROOT = Path(__file__).resolve().parent.parent
SOT = str(ROOT / "sot.py")


class TestRun7ProductFixes(unittest.TestCase):
    def _write_principals(self, td):
        pfile = Path(td) / "principals.json"
        pfile.write_text(json.dumps({
            "tok-admin": {"principal_id": "human:admin", "actor": "helen.park", "principal_type": "human",
                          "roles": ["admin", "approver", "reviewer", "qualifier", "contributor", "engineer"]},
            "tok-approver": {"principal_id": "human:approver", "actor": "marcus.vance", "principal_type": "human",
                             "roles": ["approver", "reviewer", "qualifier", "contributor", "engineer"]},
            "tok-contractor": {"principal_id": "human:contractor", "actor": "devon.brooks", "principal_type": "human",
                               "roles": ["contributor", "reviewer"]},
            "tok-agent-contrib": {"principal_id": "agent:contrib", "actor": "rowan", "principal_type": "agent",
                                  "roles": ["contributor"]},
            "tok-agent-reviewer": {"principal_id": "agent:reviewer", "actor": "quartz", "principal_type": "agent",
                                   "roles": ["reviewer"]},
            "tok-agent-approver": {"principal_id": "agent:approver", "actor": "cobalt", "principal_type": "agent",
                                   "roles": ["approver"]},
        }), encoding="utf-8")
        return str(pfile)

    def _cli(self, store, pfile, token, *args):
        cmd = [sys.executable, SOT]
        if args and args[0] != "init":
            cmd += ["--root", str(store)]
        if pfile and token:
            cmd += ["--principals-file", pfile, "--principal-token", token]
        cmd += list(args)
        return subprocess.run(cmd, cwd=str(ROOT), text=True, capture_output=True)

    def _mcp(self, store, pfile, token, tool, arguments):
        cmd = [sys.executable, SOT, "--root", str(store),
               "--principals-file", pfile, "--principal-token", token, "mcp"]
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool, "arguments": arguments}},
        ]
        p = subprocess.run(cmd, cwd=str(ROOT), input="\n".join(json.dumps(r) for r in reqs) + "\n",
                           text=True, capture_output=True)
        lines = [ln for ln in p.stdout.splitlines() if ln.strip()]
        return json.loads(lines[-1])

    def _init_store(self, store, pfile, name="RUN7-TEST", test_mode=False):
        cmd = ["init", str(store), "--name", name, "--v3"]
        if test_mode:
            cmd.append("--test-mode")
        r = self._cli(store, None, None, *cmd)
        self.assertEqual(r.returncode, 0, r.stderr)
        for subcmd in [
            ("governed-reads", "migrate", "--apply", "--role", "admin", "--actor", "helen.park", "--rationale", "enable gr"),
            ("calc-qual", "migrate", "--apply", "--role", "admin", "--actor", "helen.park", "--rationale", "enable cq"),
            ("store", "enable-experimental", "--feature", "multicase", "--role", "admin", "--actor", "helen.park", "--rationale", "opt in"),
            ("cases", "migrate", "--apply", "--role", "admin", "--actor", "helen.park", "--rationale", "migrate cases"),
        ]:
            r = self._cli(store, pfile, "tok-admin", *subcmd)
            self.assertEqual(r.returncode, 0, r.stderr)
        r = self._cli(store, pfile, "tok-admin", "propose", "--type", "input_set.defined", "--subject", "set-main",
                      "--payload", json.dumps({"title": "Main Set"}), "--role", "admin", "--actor", "helen.park",
                      "--rationale", "create set-main")
        self.assertEqual(r.returncode, 0, r.stderr)

    # ---- 2a: op:"rule" envelope evaluation regression test ----
    def test_2a_op_rule_envelope_evaluates_motor_rule(self):
        """Regression for Blind Run 7: op:'rule' must pass per-case values and unwrap single-field rule outputs."""
        with tempfile.TemporaryDirectory() as td:
            pfile = self._write_principals(td)
            store = Path(td) / "s_rule"
            self._init_store(store, pfile, "RULE-TEST")

            r = self._cli(store, pfile, "tok-admin", "propose", "--type", "entity.created", "--subject", "eq.pump_01",
                          "--kind", "equipment", "--title", "Booster Pump",
                          "--data", json.dumps({"flow_m3h": 500.0, "head_m": 60.0}),
                          "--role", "admin", "--actor", "helen.park", "--rationale", "seed pump")
            self.assertEqual(r.returncode, 0, r.stderr)

            cdir = store / "calcs"
            cdir.mkdir(parents=True, exist_ok=True)
            pump_code = (
                "import json, sys\n"
                "req = json.loads(sys.stdin.read())\n"
                "d = ((req.get('inputs') or {}).get('eq.pump_01') or {}).get('data') or {}\n"
                "q = float(d.get('flow_m3h', 500.0))\n"
                "h = float(d.get('head_m', 60.0))\n"
                "kw = round(q * h * 9.81 / (3600.0 * 0.78), 3)\n"
                "print(json.dumps({'shaft_power': {'v': kw, 'unit': 'kW'}}))\n"
            )
            # Run 7 exact motor_rule shape: reads values/per_case_values and returns motor_frame_kw (not shaft_power!)
            motor_code = (
                "import json, sys\n"
                "req = json.loads(sys.stdin.read())\n"
                "vals = req.get('values') or list((req.get('per_case_values') or {}).values())\n"
                "nums = [float(v['v']) if isinstance(v, dict) else float(v) for v in vals]\n"
                "peak = max(nums)\n"
                "print(json.dumps({'motor_frame_kw': {'v': round(peak * 1.15, 3), 'unit': 'kW'}}))\n"
            )
            (cdir / "pump_hyd.py").write_text(pump_code, encoding="utf-8")
            (cdir / "motor_rule.py").write_text(motor_code, encoding="utf-8")
            pump_sha = hashlib.sha256(pump_code.encode()).hexdigest()
            motor_sha = hashlib.sha256(motor_code.encode()).hexdigest()

            for cid, sha in [("calculator:pump_hyd", pump_sha), ("calculator:motor_rule", motor_sha)]:
                self.assertEqual(self._cli(store, pfile, "tok-agent-contrib", "calc-qual", "register", cid,
                                           "--title", cid, "--role", "contributor", "--actor", "rowan").returncode, 0)
                self.assertEqual(self._cli(store, pfile, "tok-agent-contrib", "calc-qual", "publish", cid,
                                           "--version", "1.0.0", "--code-sha256", sha, "--method-basis", "test",
                                           "--validity-envelope", json.dumps({"flow_m3h": {"min": 100, "max": 1200}}),
                                           "--reference-cases", json.dumps([{"name": "ref", "inputs": {"flow_m3h": 500}, "expected": {"ok": True}, "passed": True}]),
                                           "--role", "contributor", "--actor", "rowan").returncode, 0)
                self.assertEqual(self._cli(store, pfile, "tok-agent-contrib", "calc-qual", "submit-review", cid,
                                           "--version", "1.0.0", "--role", "contributor", "--actor", "rowan").returncode, 0)
                rq = self._cli(store, pfile, "tok-approver", "calc-qual", "qualify", cid,
                               "--version", "1.0.0", "--role", "qualifier", "--actor", "marcus.vance")
                self.assertEqual(rq.returncode, 0, rq.stderr)

            for case_id, q in [("case.normal", 500.0), ("case.fire", 900.0)]:
                if case_id != "case.normal":
                    self.assertEqual(self._cli(store, pfile, "tok-agent-contrib", "case", "define", case_id,
                                               "--category", "normal", "--overrides", json.dumps({"eq.pump_01": {"flow_m3h": q}}),
                                               "--role", "contributor", "--actor", "rowan", "--rationale", "define fire").returncode, 0)
                    self.assertEqual(self._cli(store, pfile, "tok-approver", "case", "activate", case_id,
                                               "--reason", "approved", "--role", "approver", "--actor", "marcus.vance").returncode, 0)
            self.assertEqual(self._cli(store, pfile, "tok-agent-contrib", "case-set", "define", "cset.main",
                                       "--mode", "dynamic", "--categories", "normal",
                                       "--role", "contributor", "--actor", "rowan", "--rationale", "cset").returncode, 0)

            env_rules = {
                "shaft_power": {
                    "op": "rule", "calculator_id": "calculator:motor_rule",
                    "calculator_version": "1.0.0", "unit": "kW",
                }
            }
            r = self._cli(store, pfile, "tok-agent-contrib", "bind-calc", "--id", "calc.pump", "--input-set", "set-main",
                          "--case-set", "cset.main", "--tool", "pump_hyd", "--tool-version", "1.0.0",
                          "--calculator-id", "calculator:pump_hyd", "--calculator-version", "1.0.0",
                          "--code-sha256", pump_sha, "--input", "id:eq.pump_01",
                          "--envelope-rules", json.dumps(env_rules),
                          "--role", "contributor", "--actor", "rowan", "--rationale", "bind rule calc")
            self.assertEqual(r.returncode, 0, r.stderr)

            run_r = self._cli(store, pfile, "tok-agent-contrib", "cases", "run", "calc.pump",
                              "--role", "contributor", "--actor", "rowan", "--rationale", "run pump")
            self.assertEqual(run_r.returncode, 0, run_r.stderr)
            doc = json.loads(run_r.stdout)
            out = doc["envelope"]["outputs"]["shaft_power"]
            expected_peak = round(900.0 * 60.0 * 9.81 / (3600.0 * 0.78), 3)
            expected_motor = round(expected_peak * 1.15, 3)
            self.assertAlmostEqual(out["value"]["v"], expected_motor, places=3)
            self.assertEqual(out["value"]["unit"], "kW")

    # ---- 2b: mixed-case selector rationale plumbing (CLI & MCP) ----
    def test_2b_mixed_case_selector_rationale_cli_and_mcp(self):
        with tempfile.TemporaryDirectory() as td:
            pfile = self._write_principals(td)
            store = Path(td) / "s_mix"
            self._init_store(store, pfile, "MIX-TEST")

            self.assertEqual(self._cli(store, pfile, "tok-admin", "propose", "--type", "entity.created",
                                       "--subject", "eq.p1", "--kind", "equipment", "--title", "P1",
                                       "--data", json.dumps({"x": 10.0}),
                                       "--role", "admin", "--actor", "helen.park", "--rationale", "seed").returncode, 0)
            cdir = store / "calcs"
            cdir.mkdir(parents=True, exist_ok=True)
            code = "import json, sys\nprint(json.dumps({'y': {'v': 10.0, 'unit': 'kW'}}))\n"
            (cdir / "c1.py").write_text(code, encoding="utf-8")
            sha = hashlib.sha256(code.encode()).hexdigest()
            self.assertEqual(self._cli(store, pfile, "tok-agent-contrib", "calc-qual", "register", "calculator:c1",
                                       "--title", "c1", "--role", "contributor", "--actor", "rowan").returncode, 0)
            self.assertEqual(self._cli(store, pfile, "tok-agent-contrib", "calc-qual", "publish", "calculator:c1",
                                       "--version", "1.0.0", "--code-sha256", sha, "--method-basis", "t",
                                       "--validity-envelope", json.dumps({"x": {"min": 0, "max": 100}}),
                                       "--reference-cases", json.dumps([{"name": "r", "inputs": {"x": 10}, "expected": {"y": 10}, "passed": True}]),
                                       "--role", "contributor", "--actor", "rowan").returncode, 0)
            self.assertEqual(self._cli(store, pfile, "tok-agent-contrib", "calc-qual", "submit-review", "calculator:c1",
                                       "--version", "1.0.0", "--role", "contributor", "--actor", "rowan").returncode, 0)
            rq = self._cli(store, pfile, "tok-approver", "calc-qual", "qualify", "calculator:c1",
                           "--version", "1.0.0", "--role", "qualifier", "--actor", "marcus.vance")
            self.assertEqual(rq.returncode, 0, rq.stderr)
            self.assertEqual(self._cli(store, pfile, "tok-agent-contrib", "case-set", "define", "cset.main",
                                       "--mode", "dynamic", "--categories", "normal",
                                       "--role", "contributor", "--actor", "rowan", "--rationale", "cset").returncode, 0)
            self.assertEqual(self._cli(store, pfile, "tok-agent-contrib", "bind-calc", "--id", "calc.base",
                                       "--input-set", "set-main", "--case-set", "cset.main", "--tool", "c1",
                                       "--tool-version", "1.0.0", "--calculator-id", "calculator:c1",
                                       "--calculator-version", "1.0.0", "--code-sha256", sha, "--input", "id:eq.p1",
                                       "--envelope-rules", json.dumps({"y": {"op": "max", "unit": "kW"}}),
                                       "--role", "contributor", "--actor", "rowan", "--rationale", "base").returncode, 0)

            # CLI with empty/whitespace rationale -> rejected with INV-25.mixed_case_undeclared
            rej_cli = self._cli(store, pfile, "tok-agent-contrib", "bind-calc", "--id", "calc.mix_no_rat",
                                "--input-set", "set-main", "--case-set", "cset.main", "--tool", "c1",
                                "--tool-version", "1.0.0", "--calculator-id", "calculator:c1",
                                "--calculator-version", "1.0.0", "--code-sha256", sha,
                                "--input", "calc:calc.base@case:case.normal",
                                "--envelope-rules", json.dumps({"y": {"op": "max", "unit": "kW"}}),
                                "--role", "contributor", "--actor", "rowan", "--rationale", "   ")
            assert_rejected_result(self, rej_cli, ("INV-25.mixed_case_undeclared",))

            # CLI with non-empty --rationale -> accepted
            ok_cli = self._cli(store, pfile, "tok-agent-contrib", "bind-calc", "--id", "calc.mix_cli",
                               "--input-set", "set-main", "--case-set", "cset.main", "--tool", "c1",
                               "--tool-version", "1.0.0", "--calculator-id", "calculator:c1",
                               "--calculator-version", "1.0.0", "--code-sha256", sha,
                               "--input", "calc:calc.base@case:case.normal",
                               "--envelope-rules", json.dumps({"y": {"op": "max", "unit": "kW"}}),
                               "--role", "contributor", "--actor", "rowan",
                               "--rationale", "pin normal case intentionally")
            self.assertEqual(ok_cli.returncode, 0, ok_cli.stderr)

            # MCP without rationale -> rejected
            rej_mcp = self._mcp(store, pfile, "tok-agent-contrib", "bind-calc", {
                "id": "calc.mix_mcp_no_rat", "input_set": "set-main", "case_set": "cset.main",
                "tool": "c1", "tool_version": "1.0.0", "calculator_id": "calculator:c1",
                "calculator_version": "1.0.0", "code_sha256": sha,
                "input": ["calc:calc.base@case:case.normal"],
                "envelope_rules": {"y": {"op": "max", "unit": "kW"}},
                "role": "contributor", "actor": "rowan", "rationale": "   ",
            })
            assert_rejected_result(self, rej_mcp, ("INV-25.mixed_case_undeclared",))

            # MCP with non-empty rationale -> accepted
            ok_mcp = self._mcp(store, pfile, "tok-agent-contrib", "bind-calc", {
                "id": "calc.mix_mcp", "input_set": "set-main", "case_set": "cset.main",
                "tool": "c1", "tool_version": "1.0.0", "calculator_id": "calculator:c1",
                "calculator_version": "1.0.0", "code_sha256": sha,
                "input": ["calc:calc.base@case:case.normal"],
                "envelope_rules": {"y": {"op": "max", "unit": "kW"}},
                "role": "contributor", "actor": "rowan",
                "rationale": "explicit cross-case basis",
            })
            self.assertFalse((ok_mcp.get("result") or {}).get("isError"), ok_mcp)

    # ---- 2c: [SECURITY default] handover freeze defaults to enforce once fully signed ----
    def test_2c_handover_freeze_defaults_enforce_and_explicit_off_warns(self):
        with tempfile.TemporaryDirectory() as td:
            pfile = self._write_principals(td)
            # Store A: default handover (no --change-control) enforces once fully signed
            s_a = Path(td) / "s_ho_default"
            self._init_store(s_a, pfile, "HO-DEFAULT")
            self.assertEqual(self._cli(s_a, pfile, "tok-admin", "baseline", "create", "baseline.ho1",
                                       "--input-set", "set-main", "--freeze-kind", "handover",
                                       "--required-parties", "owner,contractor",
                                       "--role", "admin", "--actor", "helen.park", "--rationale", "handover").returncode, 0)
            # Partial sign (owner only): not yet fully signed, edit still allowed
            self.assertEqual(self._cli(s_a, pfile, "tok-admin", "baseline", "sign", "baseline.ho1",
                                       "--party", "owner", "--role", "admin", "--actor", "helen.park",
                                       "--rationale", "owner sign").returncode, 0)
            self.assertEqual(self._cli(s_a, pfile, "tok-agent-contrib", "case", "define", "case.pre_sign",
                                       "--category", "normal", "--role", "contributor", "--actor", "rowan",
                                       "--rationale", "before second sig").returncode, 0)
            # Second signature completes handover -> change control now enforces automatically!
            self.assertEqual(self._cli(s_a, pfile, "tok-contractor", "baseline", "sign", "baseline.ho1",
                                       "--party", "contractor", "--role", "contributor", "--actor", "devon.brooks",
                                       "--rationale", "contractor sign").returncode, 0)
            rej_post = self._cli(s_a, pfile, "tok-agent-contrib", "case", "define", "case.post_sign",
                                 "--category", "normal", "--role", "contributor", "--actor", "rowan",
                                 "--rationale", "after full sign")
            assert_rejected_result(self, rej_post, (
                "INV-06.frozen_store_requires_change_order",
                "INV-25.post_freeze_requires_change_order",
                "INV-23.change_order_required_after_handover",
            ))

            # Store B: explicit --change-control off requires rationale and triggers validate --strict warning
            s_b = Path(td) / "s_ho_off"
            self._init_store(s_b, pfile, "HO-OFF")
            rej_no_rat = self._cli(s_b, pfile, "tok-admin", "baseline", "create", "baseline.ho_bad",
                                   "--input-set", "set-main", "--freeze-kind", "handover",
                                   "--change-control", "off", "--required-parties", "owner",
                                   "--role", "admin", "--actor", "helen.park", "--rationale", "   ")
            assert_rejected_result(self, rej_no_rat, ("INV-06.handover_change_control_off_requires_rationale",))

            ok_off = self._cli(s_b, pfile, "tok-admin", "baseline", "create", "baseline.ho_off",
                               "--input-set", "set-main", "--freeze-kind", "handover",
                               "--change-control", "off", "--required-parties", "owner",
                               "--role", "admin", "--actor", "helen.park",
                               "--rationale", "archive-only sandbox handover")
            self.assertEqual(ok_off.returncode, 0, ok_off.stderr)
            self.assertEqual(self._cli(s_b, pfile, "tok-admin", "baseline", "sign", "baseline.ho_off",
                                       "--party", "owner", "--role", "admin", "--actor", "helen.park",
                                       "--rationale", "owner sign").returncode, 0)
            # validate --strict must warn with INV-06.handover_change_control_off
            val = self._cli(s_b, pfile, "tok-admin", "validate", "--strict", "--json")
            self.assertEqual(val.returncode, 1, val.stdout)
            vdoc = json.loads(val.stdout)
            self.assertTrue(any("INV-06.handover_change_control_off" in w for w in vdoc.get("warnings", [])), vdoc)

    # ---- 2d: Review-stage gate order (SoD before role_denied / invalid_transition) ----
    def test_2d_review_stage_sod_fires_before_role_and_transition(self):
        with tempfile.TemporaryDirectory() as td:
            pfile = self._write_principals(td)
            store = Path(td) / "s_rev"
            self._init_store(store, pfile, "REV-ORDER", test_mode=True)

            self.assertEqual(self._cli(store, pfile, "tok-agent-contrib", "propose", "--type", "entity.created",
                                       "--subject", "doc.sheet_1", "--kind", "deliverable", "--title", "Sheet 1",
                                       "--data", json.dumps({"rev": 1}), "--role", "contributor", "--actor", "rowan",
                                       "--rationale", "originate").returncode, 0)

            # Originator with role=contributor attempting check -> MUST get FR-29.self_check_denied (not FR-22.authority_role_denied)
            r_self = self._cli(store, pfile, "tok-agent-contrib", "review", "check", "doc.sheet_1",
                               "--result", "pass", "--basis", "self", "--role", "contributor", "--actor", "rowan",
                               "--rationale", "self check")
            assert_rejected_result(self, r_self, ("FR-29.self_check_denied",))

            # Independent checker passes and issues for review
            self.assertEqual(self._cli(store, pfile, "tok-agent-reviewer", "review", "check", "doc.sheet_1",
                                       "--result", "pass", "--basis", "checked", "--role", "reviewer", "--actor", "quartz",
                                       "--rationale", "check").returncode, 0)
            self.assertEqual(self._cli(store, pfile, "tok-agent-reviewer", "review", "issue", "doc.sheet_1",
                                       "--for-review", "--role", "reviewer", "--actor", "quartz",
                                       "--rationale", "issue").returncode, 0)

            # Checker with role=reviewer attempting approve -> MUST get FR-29.same_checker_and_approver
            r_same = self._cli(store, pfile, "tok-agent-reviewer", "review", "approve", "doc.sheet_1",
                               "--stage", "approver", "--role", "reviewer", "--actor", "quartz",
                               "--rationale", "checker approve")
            assert_rejected_result(self, r_same, ("FR-29.same_checker_and_approver",))

            # Originator with role=contributor attempting approve -> MUST get FR-29.originator_approval_denied
            r_orig = self._cli(store, pfile, "tok-agent-contrib", "review", "approve", "doc.sheet_1",
                               "--stage", "approver", "--role", "contributor", "--actor", "rowan",
                               "--rationale", "originator approve")
            assert_rejected_result(self, r_orig, ("FR-29.originator_approval_denied",))

            # Independent approver succeeds
            r_ok = self._cli(store, pfile, "tok-agent-approver", "review", "approve", "doc.sheet_1",
                             "--stage", "approver", "--role", "approver", "--actor", "cobalt",
                             "--rationale", "approve")
            self.assertEqual(r_ok.returncode, 0, r_ok.stderr)


if __name__ == "__main__":
    unittest.main()
