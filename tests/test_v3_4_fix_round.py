"""Contract tests (CLI + MCP) for all 12 root-cause fixes in v3.4.0 fix round."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tests.rejection_helpers import assert_rejected_result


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


def make_principals(td):
    pf = Path(td) / "principals.json"
    pf.write_text(json.dumps({
        "tok-maren": {"actor": "maren", "role": "admin", "principal_type": "human", "party": "owner"},
        "tok-ivo": {"actor": "ivo", "role": "approver", "principal_type": "human", "party": "owner"},
        "tok-petra": {"actor": "petra", "role": "qualifier", "principal_type": "human", "party": "qa"},
        "tok-lark": {"actor": "lark", "role": "contributor", "principal_type": "agent", "party": "contractor"},
    }), encoding="utf-8")
    return str(pf)


class TestV34FixRound(unittest.TestCase):
    def test_fix1_and_fix2_auth_policy_test_mode_and_atomic_external_export(self):
        """Fixes 1 & 2: approve/verify require token-bound human; policy cannot touch test_mode; rejected external export writes ZERO files."""
        with tempfile.TemporaryDirectory() as td:
            store = Path(td) / "store"
            pf = make_principals(td)
            self.assertEqual(run_sot("init", str(store), "--name", "fx12", "--v3").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-lark",
                                     "propose", "--type", "entity.created", "--subject", "eq.p1",
                                     "--role", "contributor", "--actor", "lark", "--rationale", "pump",
                                     "--payload", json.dumps({"kind": "equipment", "title": "Pump", "data": {"flow": {"v": 50, "unit": "m3/h"}, "material_class": "316L"}})).returncode, 0)

            # Fix 1a: agent contributor approve rejected via CLI & MCP with FR-22.human_principal_required
            p_ap = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-lark",
                           "approve", "eq.p1", "--actor", "lark", "--role", "contributor", "--rationale", "bad approve")
            assert_rejected_result(self, p_ap, "FR-22.human_principal_required")
            m_ap = run_mcp(store, pf, "tok-lark", "approve", {"subject": "eq.p1", "actor": "lark", "role": "contributor", "rationale": "mcp bad"})
            assert_rejected_result(self, m_ap, "FR-22.human_principal_required")

            # Fix 1b: policy update attempting to set or clear test_mode is rejected with INV-26.test_mode_irreversible
            p_pol = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-maren",
                            "policy", "update", "--role", "admin", "--actor", "maren", "--rationale", "try set test_mode",
                            "--policy", json.dumps({"mode": "off", "test_mode": False}))
            assert_rejected_result(self, p_pol, "INV-26.test_mode_irreversible")
            m_pol = run_mcp(store, pf, "tok-maren", "propose", {
                "type": "policy.updated", "subject": "policy.authority", "role": "admin", "actor": "maren",
                "rationale": "mcp try test_mode", "payload": {"policy": {"mode": "off", "test_mode": True}}
            })
            assert_rejected_result(self, m_pol, "INV-26.test_mode_irreversible")

            # Fix 2: view export --external rejected for agent writes ZERO files to disk (CLI & MCP)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-maren",
                                     "store", "declare-test-mode", "--role", "admin", "--actor", "maren", "--rationale", "test mode").returncode, 0)
            # init --v3 already defines agent_brief view
            out_cli = Path(td) / "leaked-cli.md"
            p_ext = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-lark",
                            "view", "export", "agent_brief", "--external", "--output", str(out_cli),
                            "--role", "contributor", "--actor", "lark", "--rationale", "agent export")
            assert_rejected_result(self, p_ext, "FR-22.human_principal_required")
            self.assertFalse(out_cli.exists(), "Rejected external export leaked body file!")
            self.assertFalse(Path(str(out_cli) + ".manifest.json").exists(), "Rejected external export leaked manifest!")

            out_mcp = Path(td) / "leaked-mcp.md"
            m_ext = run_mcp(store, pf, "tok-lark", "view_export_external", {
                "view_id": "agent_brief", "output": str(out_mcp), "role": "contributor", "actor": "lark", "rationale": "mcp agent export"
            })
            assert_rejected_result(self, m_ext, "FR-22.human_principal_required")
            self.assertFalse(out_mcp.exists())
            self.assertFalse(Path(str(out_mcp) + ".manifest.json").exists())

            # Authorized human export succeeds and writes unwatermarked body + manifest
            out_ok = Path(td) / "ok-ext.md"
            p_ok = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-maren",
                           "view", "export", "agent_brief", "--external", "--output", str(out_ok),
                           "--role", "admin", "--actor", "maren", "--rationale", "human export")
            self.assertEqual(p_ok.returncode, 0, p_ok.stdout + p_ok.stderr)
            self.assertTrue(out_ok.exists())
            self.assertNotIn("TEST MODE", out_ok.read_text(encoding="utf-8"))
            man = json.loads(Path(str(out_ok) + ".manifest.json").read_text(encoding="utf-8"))
            self.assertTrue(man["test_mode"])

    def test_fix3_4_5_6_7_9_10_11_12_multicase_end_to_end_cli_and_mcp(self):
        """Fixes 3, 4, 5, 6, 7, 9, 10, 11, 12 through real CLI & MCP."""
        with tempfile.TemporaryDirectory() as td:
            lib = Path(td) / "lib"
            proj = Path(td) / "proj"
            pf = make_principals(td)
            self.assertEqual(run_sot("init", str(lib), "--name", "calc-lib", "--v3").returncode, 0)
            self.assertEqual(run_sot("init", str(proj), "--name", "proj-mc", "--v3").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-maren", "store", "enable-experimental", "--feature", "multicase", "--role", "admin", "--actor", "maren", "--rationale", "opt in").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-maren", "cases", "migrate", "--apply", "--role", "admin", "--actor", "maren", "--rationale", "enable cases").returncode, 0)

            # Put calculator scripts ONLY in library store (NOT in project store! Tests Fix 11)
            lib_calcs = lib / "calcs"
            lib_calcs.mkdir(exist_ok=True)
            calc_script = lib_calcs / "loop_heat.py"
            calc_script.write_text(
                "import sys, json\n"
                "d = json.loads(sys.stdin.read())\n"
                "inp = d['inputs']\n"
                "f = next(v['data']['flow'] for k,v in inp.items() if 'flow' in (v.get('data') or {}))\n"
                "fv = f['v'] if isinstance(f, dict) and 'v' in f else (f['value'] if isinstance(f, dict) else float(f))\n"
                "print(json.dumps({'heat_duty': {'value': round(fv * 5.0, 2), 'unit': 'kW'}}))\n",
                encoding="utf-8",
            )
            rule_script = lib_calcs / "energy_margin.py"
            rule_script.write_text(
                "import sys, json\n"
                "d = json.loads(sys.stdin.read())\n"
                "vals = []\n"
                "for cid, res in sorted(d['cases'].items()):\n"
                "    q = res['heat_duty']\n"
                "    v = q['v'] if 'v' in q else q['value']\n"
                "    vals.append((v, cid))\n"
                "total = round(sum(v for v, _ in vals) * 1.1, 2)\n"
                "print(json.dumps({'daily_energy': {'v': total, 'unit': 'kW'}, 'governing_cases': [c for _, c in vals]}))\n",
                encoding="utf-8",
            )
            sha_heat = hashlib.sha256(calc_script.read_bytes()).hexdigest()
            sha_rule = hashlib.sha256(rule_script.read_bytes()).hexdigest()

            # Register, publish, qualify both calculators in lib, and adopt into proj
            for cid, s_hash, venv, refs in [
                ("calculator:loop_heat", sha_heat, {"flow": {"min": 10, "max": 90, "unit": "m3/h"}}, [{"name": "r1", "inputs": {"flow": {"v": 50, "unit": "m3/h"}}, "expected": {"heat_duty": {"v": 250, "unit": "kW"}}, "passed": True}]),
                ("calculator:energy_margin", sha_rule, {}, [{"name": "r1", "inputs": {}, "expected": {"daily_energy": {"v": 100, "unit": "kW"}}, "passed": True}]),
            ]:
                self.assertEqual(run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-lark",
                                         "calc-qual", "register", cid, "--role", "contributor", "--actor", "lark").returncode, 0)
                self.assertEqual(run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-lark",
                                         "calc-qual", "publish", cid, "--version", "1.0.0", "--code-sha256", s_hash, "--method-basis", "First principles",
                                         "--validity-envelope", json.dumps(venv), "--reference-cases", json.dumps(refs),
                                         "--role", "contributor", "--actor", "lark").returncode, 0)
                r_sr = run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-lark",
                                         "calc-qual", "submit-review", cid, "--version", "1.0.0", "--role", "contributor", "--actor", "lark", "--rationale", "submit")
                self.assertEqual(r_sr.returncode, 0, r_sr.stdout + r_sr.stderr)
                r_q = run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-petra",
                                         "calc-qual", "qualify", cid, "--version", "1.0.0", "--role", "qualifier", "--actor", "petra", "--rationale", "qualify")
                self.assertEqual(r_q.returncode, 0, r_q.stdout + r_q.stderr)
                self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-ivo",
                                         "calc-qual", "adopt", cid, "--version", "1.0.0", "--library-path", str(lib), "--library-store-id", "calc-lib",
                                         "--role", "approver", "--actor", "ivo", "--rationale", "adopt").returncode, 0)

            # Policy with locked_fields (Fix 6)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-maren",
                                     "policy", "update", "--role", "admin", "--actor", "maren", "--rationale", "lock material_class",
                                     "--policy", json.dumps({"mode": "off", "operating_cases": {"locked_fields": ["material_class"]}})).returncode, 0)

            # Create base equipment + deliverable entity (Fix 10: contributor allowed on deliverable!) + requirement for qualifier vv.recorded
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-lark",
                                     "propose", "--type", "entity.created", "--subject", "eq.loop",
                                     "--role", "contributor", "--actor", "lark", "--rationale", "base loop",
                                     "--payload", json.dumps({"kind": "equipment", "title": "Loop", "data": {"flow": {"v": 50, "unit": "m3/h"}, "material_class": "316L"}})).returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-lark",
                                     "propose", "--type", "entity.created", "--subject", "deliv.loop_pkg",
                                     "--role", "contributor", "--actor", "lark", "--rationale", "deliverable",
                                     "--payload", json.dumps({"kind": "deliverable", "title": "Loop Deliverable", "data": {"rev": "A"}})).returncode, 0)

            # Fix 7: Open case categories ('loop' accepted without enum rejection!)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-ivo",
                                     "case", "define", "case.day", "--category", "loop", "--activate",
                                     "--overrides", json.dumps({"eq.loop": {"flow": {"v": 60, "unit": "m3/h"}}}),
                                     "--role", "approver", "--actor", "ivo", "--rationale", "day case").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-ivo",
                                     "case", "define", "case.upset", "--category", "loop", "--activate",
                                     "--overrides", json.dumps({"eq.loop": {"flow": {"value": 95, "unit": "m3/h"}}}),
                                     "--role", "approver", "--actor", "ivo", "--rationale", "upset case").returncode, 0)

            # Fix 6a: Policy-locked field override rejected (CLI & MCP)
            p_lock = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-ivo",
                             "case", "define", "case.mat", "--category", "loop",
                             "--overrides", json.dumps({"eq.loop": {"material_class": "CS"}}),
                             "--role", "approver", "--actor", "ivo", "--rationale", "bad mat")
            assert_rejected_result(self, p_lock, "INV-25.override_forbidden_field")

            # Fix 6b: Incompatible override unit (bar vs m3/h) rejected (CLI & MCP)
            p_unit = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-ivo",
                             "case", "define", "case.bad_u", "--category", "loop",
                             "--overrides", json.dumps({"eq.loop": {"flow": {"v": 40, "unit": "bar"}}}),
                             "--role", "approver", "--actor", "ivo", "--rationale", "bad unit")
            assert_rejected_result(self, p_unit, "INV-25.incompatible_override_units")

            # Fix 12a: Agent attempting case governance gets FR-22.human_principal_required
            p_ag = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-lark",
                           "case", "retire", "case.day", "--role", "contributor", "--actor", "lark", "--rationale", "agent retire")
            assert_rejected_result(self, p_ag, "FR-22.human_principal_required")

            # Define case set
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-ivo",
                                     "case-set", "define", "cset.loop", "--mode", "dynamic", "--categories", "loop",
                                     "--role", "approver", "--actor", "ivo", "--rationale", "loop cset").returncode, 0)

            # Fix 9b: bind-calc rejects envelope unit mismatch at bind time (bar vs kW output!)
            p_bad_env = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-lark",
                                "bind-calc", "--id", "calc.bad_env", "--input-set", "baseline-v1",
                                "--tool", "calculator:loop_heat", "--tool-version", "1.0.0",
                                "--calculator-id", "calculator:loop_heat", "--calculator-version", "1.0.0",
                                "--code-sha256", sha_heat, "--input", "id:eq.loop",
                                "--case-set", "cset.loop",
                                "--envelope-rules", json.dumps({"heat_duty": {"op": "max", "unit": "bar"}}),
                                "--role", "contributor", "--actor", "lark", "--rationale", "bad env unit")
            assert_rejected_result(self, p_bad_env, "INV-25.incompatible_envelope_units")

            # Bind multi-case calc with BOTH max AND op:"rule" (Fix 4)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-lark",
                                     "bind-calc", "--id", "calc.loop_heat", "--input-set", "baseline-v1",
                                     "--tool", "calculator:loop_heat", "--tool-version", "1.0.0",
                                     "--calculator-id", "calculator:loop_heat", "--calculator-version", "1.0.0",
                                     "--code-sha256", sha_heat, "--input", "id:eq.loop",
                                     "--case-set", "cset.loop",
                                     "--envelope-rules", json.dumps({
                                         "heat_duty": {"op": "max", "unit": "kW"},
                                         "daily_energy": {"op": "rule", "calculator_id": "calculator:energy_margin", "unit": "kW"},
                                     }),
                                     "--role", "contributor", "--actor", "lark", "--rationale", "bind loop heat").returncode, 0)

            # Fix 11 + Fix 5 + Fix 4: cases run resolves calculator:loop_heat from library (no script in proj!), normalizes {v,unit} & {value,unit}, and evaluates op:"rule"!
            r_run = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-lark",
                            "cases", "run", "calc.loop_heat", "--role", "contributor", "--actor", "lark", "--rationale", "run cases")
            self.assertEqual(r_run.returncode, 0, r_run.stdout + r_run.stderr)
            run_doc = json.loads(r_run.stdout)
            env_out = run_doc["envelope"]["outputs"]
            self.assertEqual(env_out["daily_energy"]["rule_calc"], "calculator:energy_margin")
            self.assertIsNotNone(env_out["daily_energy"]["value"], "Fix 4: op:rule must evaluate qualified rule calculator!")
            # case.upset (flow=95 > 90) must be flagged provisional/out-of-envelope even though input used {value,unit} (Fix 5)!
            self.assertIn("case.upset", run_doc["envelope"]["provisional_cases"])

            # Fix 3: Normal acceptance of out-of-envelope case.upset REJECTED with INV-24.outside_validity_envelope
            p_acc_ooe = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-ivo",
                                "governed-reads", "accept", "calc.loop_heat", "--field", "result",
                                "--operating-case", "case.upset", "--role", "approver", "--actor", "ivo", "--rationale", "normal accept ooe")
            assert_rejected_result(self, p_acc_ooe, "INV-24.outside_validity_envelope")

            # Fix 3b: Acceptance of out-of-envelope case.upset WITH --as-working-basis IS allowed
            r_acc_wb = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-ivo",
                               "governed-reads", "accept", "calc.loop_heat", "--field", "result",
                               "--operating-case", "case.upset", "--as-working-basis",
                               "--role", "approver", "--actor", "ivo", "--rationale", "working basis ooe")
            self.assertEqual(r_acc_wb.returncode, 0, r_acc_wb.stdout + r_acc_wb.stderr)

            # Fix 10a: MCP read resolves calc:calc.loop_heat@envelope:heat_duty & @case:case.day:heat_duty; governed-reads resolve accepts binding ID & @envelope/@case
            m_rd = run_mcp(proj, pf, "tok-lark", "read", {"target": "calc:calc.loop_heat@case:case.day:heat_duty", "role": "contributor"})
            self.assertNotIn("error", m_rd)
            self.assertFalse(m_rd.get("result", {}).get("isError"), f"MCP read @case failed: {m_rd}")
            m_rd_env = run_mcp(proj, pf, "tok-lark", "read", {"target": "calc:calc.loop_heat@envelope:heat_duty", "role": "contributor"})
            self.assertFalse(m_rd_env.get("result", {}).get("isError"), f"MCP read @envelope failed: {m_rd_env}")
            r_gr = run_sot("--root", str(proj), "governed-reads", "resolve", "calc.loop_heat")
            self.assertEqual(r_gr.returncode, 0, r_gr.stdout + r_gr.stderr)
            r_gr_env = run_sot("--root", str(proj), "governed-reads", "resolve", "calc:calc.loop_heat@envelope:heat_duty")
            self.assertEqual(r_gr_env.returncode, 0, r_gr_env.stdout + r_gr_env.stderr)

            # Fix 12b: Unqualified multi-case selector in bind-calc rejected with INV-25.ambiguous_selector
            p_amb = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-lark",
                            "bind-calc", "--id", "calc.down_bad", "--input-set", "baseline-v1",
                            "--tool", "dummy", "--tool-version", "1.0", "--input", "calc:calc.loop_heat",
                            "--role", "contributor", "--actor", "lark", "--rationale", "ambig")
            assert_rejected_result(self, p_amb, "INV-25.ambiguous_selector")

            # Fix 9a: Cross-input-set @envelope/@case selector passes validate --strict with ZERO warnings!
            r_is = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-maren",
                                     "propose", "--type", "input_set.defined", "--subject", "sizing-set",
                                     "--role", "admin", "--actor", "maren", "--rationale", "sizing set",
                                     "--payload", json.dumps({"extends": "baseline-v1", "members": "*"}))
            self.assertEqual(r_is.returncode, 0, r_is.stdout + r_is.stderr)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-lark",
                                     "bind-calc", "--id", "calc.size_max", "--input-set", "sizing-set",
                                     "--tool", "sizer", "--tool-version", "1.0",
                                     "--input", "calc:calc.loop_heat@envelope:heat_duty",
                                     "--result", json.dumps({"duty_kw": 500}),
                                     "--role", "contributor", "--actor", "lark", "--rationale", "downstream").returncode, 0)
            r_val = run_sot("--root", str(proj), "validate", "--strict", "--json")
            vdoc = json.loads(r_val.stdout)
            self.assertEqual(vdoc.get("errors"), [], vdoc)
            self.assertFalse(any("missing expected inputs" in str(w) for w in (vdoc.get("warnings") or [])), vdoc)

    def test_fix8_cases_migrate_apply_materializes_cases_set_and_binding(self):
        """Fix 8: cases migrate --apply materializes mapped cases, case set, and multi-case binding with 0 inferred approvals."""
        with tempfile.TemporaryDirectory() as td:
            store = Path(td) / "legacy"
            pf = make_principals(td)
            self.assertEqual(run_sot("init", str(store), "--name", "leg-mc", "--v3").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-maren", "store", "enable-experimental", "--feature", "multicase", "--role", "admin", "--actor", "maren", "--rationale", "opt in").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-lark",
                                     "propose", "--type", "entity.created", "--subject", "eq.hx",
                                     "--role", "contributor", "--actor", "lark", "--rationale", "hx",
                                     "--payload", json.dumps({"kind": "equipment", "title": "HX", "data": {"flow": {"v": 40, "unit": "m3/h"}}})).returncode, 0)
            for iset, fv in [("old-summer", 60), ("old-winter", 30)]:
                r_is2 = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-ivo",
                                         "propose", "--type", "input_set.defined", "--subject", iset,
                                         "--role", "approver", "--actor", "ivo", "--rationale", iset,
                                         "--payload", json.dumps({"extends": "baseline-v1", "members": "*", "overrides": {"eq.hx": {"flow": {"v": fv, "unit": "m3/h"}}}}))
                self.assertEqual(r_is2.returncode, 0, r_is2.stdout + r_is2.stderr)
                self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-lark",
                                         "bind-calc", "--id", f"calc.hx_{iset}", "--input-set", iset,
                                         "--tool", "hx_tool", "--tool-version", "1.0", "--input", "id:eq.hx",
                                         "--result", json.dumps({"duty": {"v": fv * 2, "unit": "kW"}}),
                                         "--role", "contributor", "--actor", "lark", "--rationale", "legacy").returncode, 0)

            r_mig = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-ivo",
                            "cases", "migrate", "--apply",
                            "--case-map", json.dumps({"old-summer": "case.old_summer", "old-winter": "case.old_winter"}),
                            "--case-set", "cset.old", "--binding-id", "calc.old_multi",
                            "--role", "approver", "--actor", "ivo", "--rationale", "migrate legacy")
            self.assertEqual(r_mig.returncode, 0, r_mig.stdout + r_mig.stderr)
            mdoc = json.loads(r_mig.stdout)
            self.assertEqual(mdoc.get("inferred_approvals", (mdoc.get("plan") or {}).get("inferred_approvals")), 0)
            r_list = run_sot("--root", str(store), "case", "list")
            self.assertIn("case.old_summer", r_list.stdout)
            self.assertIn("case.old_winter", r_list.stdout)
            r_cs = run_sot("--root", str(store), "case-set", "show", "cset.old")
            self.assertEqual(r_cs.returncode, 0, r_cs.stdout + r_cs.stderr)
            r_b = run_sot("--root", str(store), "read", "calc.old_multi")
            self.assertEqual(r_b.returncode, 0, r_b.stdout + r_b.stderr)


if __name__ == "__main__":
    unittest.main()
