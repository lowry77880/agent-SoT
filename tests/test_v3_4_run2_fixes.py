"""Dedicated CLI + MCP contract tests for v3.4.0 Run 2 structural fixes (S1, S2, E01.5, E01.6, E08.1, E10.4, E11.2/E11.3, E07, E30, polish)."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sot_pkg import core
from sot_pkg.signoff_registry import SIGNOFF_REGISTRY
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


def write_principals(td, extra=None):
    pf = Path(td) / "principals.json"
    doc = {
        "tok-admin": {"actor": "maren", "role": "admin", "principal_type": "human", "party": "owner"},
        "tok-approver": {"actor": "ivo", "role": "approver", "principal_type": "human", "party": "owner"},
        "tok-qualifier": {"actor": "petra", "role": "qualifier", "principal_type": "human", "party": "qa"},
        "tok-reviewer": {"actor": "nora", "role": "reviewer", "principal_type": "human", "party": "owner"},
        "tok-agent-rev": {"actor": "dune", "role": "reviewer", "principal_type": "agent", "party": "contractor"},
        "tok-agent-contrib": {"actor": "lark", "role": "contributor", "principal_type": "agent", "party": "contractor"},
        "tok-dual": {"actor": "nora.dual", "roles": ["qualifier", "reviewer"], "principal_type": "human", "party": "owner"},
    }
    if extra:
        doc.update(extra)
    pf.write_text(json.dumps(doc), encoding="utf-8")
    return str(pf)


def setup_qualified_multicase_project(td, pf):
    """Helper creating a library + v3 project with qualified calculator:loop_heat (validity flow 10..90 m3/h)."""
    lib = Path(td) / "lib"
    proj = Path(td) / "proj"
    assert run_sot("init", str(lib), "--name", "lib", "--v3").returncode == 0
    mp = lib / "manifest.json"
    md = json.loads(mp.read_text(encoding="utf-8"))
    md["store_id"] = "calc-lib"
    mp.write_text(json.dumps(md, indent=2), encoding="utf-8")
    assert run_sot("init", str(proj), "--name", "proj", "--v3").returncode == 0
    assert run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin", "store", "enable-experimental", "--feature", "multicase", "--role", "admin", "--actor", "maren", "--rationale", "opt in").returncode == 0
    assert run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin", "cases", "migrate", "--apply", "--role", "admin", "--actor", "maren", "--rationale", "enable cases").returncode == 0
    calcs_dir = lib / "calcs"
    calcs_dir.mkdir(exist_ok=True)
    script = calcs_dir / "loop_heat.py"
    script.write_text(
        "import sys, json\n"
        "d = json.loads(sys.stdin.read())\n"
        "f = next(v['data']['flow'] for v in d['inputs'].values() if 'flow' in (v.get('data') or {}))\n"
        "fv = f['v'] if isinstance(f, dict) and 'v' in f else f['value']\n"
        "print(json.dumps({'heat_duty': {'v': round(fv * 5.0, 2), 'unit': 'kW'}}))\n",
        encoding="utf-8",
    )
    sha_s = hashlib.sha256(script.read_bytes()).hexdigest()
    venv = {"flow": {"min": 10, "max": 90, "unit": "m3/h"}}
    refs = [{"name": "r1", "inputs": {"flow": {"v": 50, "unit": "m3/h"}}, "expected": {"heat_duty": {"v": 250, "unit": "kW"}}, "passed": True}]
    assert run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                   "calc-qual", "register", "calculator:loop_heat", "--role", "contributor", "--actor", "lark").returncode == 0
    assert run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                   "calc-qual", "publish", "calculator:loop_heat", "--version", "1.0.0", "--code-sha256", sha_s,
                   "--method-basis", "First principles", "--validity-envelope", json.dumps(venv),
                   "--reference-cases", json.dumps(refs), "--role", "contributor", "--actor", "lark").returncode == 0
    assert run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                   "calc-qual", "submit-review", "calculator:loop_heat", "--version", "1.0.0",
                   "--role", "contributor", "--actor", "lark", "--rationale", "sub").returncode == 0
    assert run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qualifier",
                   "calc-qual", "qualify", "calculator:loop_heat", "--version", "1.0.0",
                   "--role", "qualifier", "--actor", "petra", "--rationale", "qual").returncode == 0
    assert run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                   "calc-qual", "adopt", "calculator:loop_heat", "--version", "1.0.0",
                   "--library-path", str(lib), "--library-store-id", "calc-lib",
                   "--role", "approver", "--actor", "ivo", "--rationale", "adopt").returncode == 0
    assert run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                   "propose", "--type", "entity.created", "--subject", "eq.loop",
                   "--role", "contributor", "--actor", "lark", "--rationale", "base",
                   "--payload", json.dumps({"kind": "equipment", "title": "Loop", "data": {"flow": {"v": 50, "unit": "m3/h"}}})).returncode == 0
    return lib, proj, sha_s


class TestV34Run2StructuralFixes(unittest.TestCase):
    def test_s1_all_v34_events_classified_and_test_mode_vs_human_only_cli_and_mcp(self):
        """S1: Every v3.4 event type is classified; test_mode allows agent review.checked, while view.exported_external stays human-only."""
        unclassified = sorted(set(core.EVENT_TYPES) - set(SIGNOFF_REGISTRY.keys()))
        self.assertEqual(unclassified, [])
        with tempfile.TemporaryDirectory() as td:
            store = Path(td) / "store"
            pf = write_principals(td)
            self.assertEqual(run_sot("init", str(store), "--name", "tm", "--v3", "--test-mode").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin",
                                     "propose", "--type", "entity.created", "--subject", "assembly.w1",
                                     "--payload", json.dumps({"kind": "assembly", "title": "W1", "data": {}}),
                                     "--role", "admin", "--actor", "maren", "--rationale", "seed").returncode, 0)
            # In test mode, agent reviewer CAN perform review.checked
            r_ok = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-rev",
                           "review", "check", "assembly.w1", "--result", "pass", "--basis", "test-mode check",
                           "--role", "reviewer", "--actor", "dune", "--rationale", "tm check")
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
            # Even in test mode, human-only view.exported_external rejects agent via CLI & MCP
            r_exp_cli = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-rev",
                                "view", "export", "view.agent_brief", "--external", "--role", "reviewer", "--actor", "dune")
            assert_rejected_result(self, r_exp_cli, "FR-22.human_principal_required")
            r_exp_mcp = run_mcp(store, pf, "tok-agent-rev", "view_export_external",
                                {"view_id": "view.agent_brief", "role": "reviewer", "actor": "dune"})
            assert_rejected_result(self, r_exp_mcp, "FR-22.human_principal_required")

    def test_s2_e25_3_cases_migrated_rejects_test_mode_false_cli_and_mcp(self):
        """S2 / E25.3: propose --type cases.migrated with payload test_mode=false is rejected with INV-26.test_mode_irreversible via CLI & MCP."""
        with tempfile.TemporaryDirectory() as td:
            store = Path(td) / "store"
            pf = write_principals(td)
            self.assertEqual(run_sot("init", str(store), "--name", "e253", "--v3", "--test-mode").returncode, 0)
            r_cli = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin",
                            "propose", "--type", "cases.migrated", "--subject", "e253",
                            "--payload", json.dumps({"mode": "explicit", "test_mode": False}),
                            "--role", "admin", "--actor", "maren", "--rationale", "try disable")
            assert_rejected_result(self, r_cli, "INV-26.test_mode_irreversible")
            r_mcp = run_mcp(store, pf, "tok-admin", "propose", {
                "type": "cases.migrated", "subject": "e253",
                "payload": {"mode": "explicit", "test_mode": False},
                "role": "admin", "actor": "maren", "rationale": "try disable mcp",
            })
            assert_rejected_result(self, r_mcp, "INV-26.test_mode_irreversible")

    def test_e01_5_allowed_categories_enforced_cli_and_mcp(self):
        """E01.5: policy.operating_cases.allowed_categories rejects unlisted categories via CLI & MCP."""
        with tempfile.TemporaryDirectory() as td:
            store = Path(td) / "store"
            pf = write_principals(td)
            self.assertEqual(run_sot("init", str(store), "--name", "e015", "--v3").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin", "store", "enable-experimental", "--feature", "multicase", "--role", "admin", "--actor", "maren", "--rationale", "opt in").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin", "cases", "migrate", "--apply", "--role", "admin", "--actor", "maren", "--rationale", "enable cases").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin",
                                     "policy", "update", "--role", "admin", "--actor", "maren", "--rationale", "set cats",
                                     "--policy", json.dumps({"mode": "off", "operating_cases": {"allowed_categories": ["drying", "trial", "standby"]}})).returncode, 0)
            r_cli = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-approver",
                            "case", "define", "case.unlisted", "--category", "maintenance-trial",
                            "--role", "approver", "--actor", "ivo", "--rationale", "bad cat")
            assert_rejected_result(self, r_cli, "INV-25.invalid_case_category")
            r_mcp = run_mcp(store, pf, "tok-approver", "case_define", {
                "case_id": "case.unlisted_mcp", "category": "maintenance-trial",
                "role": "approver", "actor": "ivo", "rationale": "bad cat mcp",
            })
            assert_rejected_result(self, r_mcp, "INV-25.invalid_case_category")
            r_ok = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-approver",
                           "case", "define", "case.ok", "--category", "drying",
                           "--role", "approver", "--actor", "ivo", "--rationale", "ok cat")
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)

    def test_e01_6_case_override_updated_cycle_detection_cli_and_mcp(self):
        """E01.6: case.override_updated introducing an extends cycle is rejected with INV-25.case_cycle via CLI & MCP."""
        with tempfile.TemporaryDirectory() as td:
            store = Path(td) / "store"
            pf = write_principals(td)
            self.assertEqual(run_sot("init", str(store), "--name", "e016", "--v3").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin", "store", "enable-experimental", "--feature", "multicase", "--role", "admin", "--actor", "maren", "--rationale", "opt in").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin", "cases", "migrate", "--apply", "--role", "admin", "--actor", "maren", "--rationale", "enable cases").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-approver",
                                     "case", "define", "case.spring", "--category", "drying", "--activate",
                                     "--role", "approver", "--actor", "ivo", "--rationale", "spring").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-approver",
                                     "case", "define", "case.spring-hot", "--category", "drying", "--extends", "case.spring", "--activate",
                                     "--role", "approver", "--actor", "ivo", "--rationale", "spring-hot").returncode, 0)
            r_cli = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-approver",
                            "propose", "--type", "case.override_updated", "--subject", "case.spring",
                            "--payload", json.dumps({"extends": "case.spring-hot", "overrides": {}}),
                            "--role", "approver", "--actor", "ivo", "--rationale", "cycle cli")
            assert_rejected_result(self, r_cli, "INV-25.case_cycle")
            r_mcp = run_mcp(store, pf, "tok-approver", "propose", {
                "type": "case.override_updated", "subject": "case.spring",
                "payload": {"extends": "case.spring-hot", "overrides": {}},
                "role": "approver", "actor": "ivo", "rationale": "cycle mcp",
            })
            assert_rejected_result(self, r_mcp, "INV-25.case_cycle")

    def test_e08_1_non_member_case_selector_rejected_cli_and_mcp(self):
        """E08.1: @case selector referencing a case outside the target binding's case_set is rejected with INV-25.unknown_case via CLI & MCP."""
        with tempfile.TemporaryDirectory() as td:
            pf = write_principals(td)
            _, proj, sha_s = setup_qualified_multicase_project(td, pf)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                                     "case", "define", "case.in", "--category", "main", "--activate",
                                     "--overrides", json.dumps({"eq.loop": {"flow": {"v": 40, "unit": "m3/h"}}}),
                                     "--role", "approver", "--actor", "ivo", "--rationale", "in").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                                     "case", "define", "case.out", "--category", "other", "--activate",
                                     "--overrides", json.dumps({"eq.loop": {"flow": {"v": 55, "unit": "m3/h"}}}),
                                     "--role", "approver", "--actor", "ivo", "--rationale", "out").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                                     "case-set", "define", "cset.main", "--mode", "dynamic", "--categories", "main",
                                     "--role", "approver", "--actor", "ivo", "--rationale", "cset").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                                     "bind-calc", "--id", "calc.mc", "--input-set", "baseline-v1",
                                     "--tool", "calculator:loop_heat", "--tool-version", "1.0.0",
                                     "--calculator-id", "calculator:loop_heat", "--calculator-version", "1.0.0",
                                     "--code-sha256", sha_s, "--input", "id:eq.loop",
                                     "--case-set", "cset.main", "--envelope-rules", json.dumps({"heat_duty": {"op": "max", "unit": "kW"}}),
                                     "--role", "contributor", "--actor", "lark", "--rationale", "mc").returncode, 0)
            # CLI: non-member @case:case.out rejected
            r_cli = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                            "bind-calc", "--id", "calc.bad_cli", "--input-set", "baseline-v1",
                            "--tool", "down", "--tool-version", "1.0",
                            "--input", "calc:calc.mc@case:case.out:heat_duty",
                            "--role", "contributor", "--actor", "lark", "--rationale", "non-member cli")
            assert_rejected_result(self, r_cli, "INV-25.unknown_case")
            # MCP: non-member @case:case.out rejected
            r_mcp = run_mcp(proj, pf, "tok-agent-contrib", "propose", {
                "type": "calc.bound", "subject": "calc.bad_mcp",
                "payload": {"input_set": "baseline-v1", "engine": {"name": "down", "version": "1.0"},
                            "inputs": ["calc:calc.mc@case:case.out:heat_duty"]},
                "role": "contributor", "actor": "lark", "rationale": "non-member mcp",
            })
            assert_rejected_result(self, r_mcp, "INV-25.unknown_case")

    def test_e10_4_envelope_acceptance_requires_current_case_run_cli_and_mcp(self):
        """E10.4: Envelope acceptance fails if a participating case was re-run after its prior acceptance, via CLI & MCP."""
        with tempfile.TemporaryDirectory() as td:
            pf = write_principals(td)
            _, proj, sha_s = setup_qualified_multicase_project(td, pf)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                                     "case", "define", "case.idle", "--category", "mill", "--activate",
                                     "--overrides", json.dumps({"eq.loop": {"flow": {"v": 30, "unit": "m3/h"}}}),
                                     "--role", "approver", "--actor", "ivo", "--rationale", "idle").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                                     "case-set", "define", "cset.mill", "--mode", "dynamic", "--categories", "mill",
                                     "--role", "approver", "--actor", "ivo", "--rationale", "cset").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                                     "bind-calc", "--id", "calc.mill", "--input-set", "baseline-v1",
                                     "--tool", "calculator:loop_heat", "--tool-version", "1.0.0",
                                     "--calculator-id", "calculator:loop_heat", "--calculator-version", "1.0.0",
                                     "--code-sha256", sha_s, "--input", "id:eq.loop",
                                     "--case-set", "cset.mill", "--envelope-rules", json.dumps({"heat_duty": {"op": "max", "unit": "kW"}}),
                                     "--role", "contributor", "--actor", "lark", "--rationale", "mc").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                                     "cases", "run", "calc.mill", "--role", "contributor", "--actor", "lark", "--rationale", "run1").returncode, 0)
            # Accept case.idle run1
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                                     "governed-reads", "accept", "calc.mill", "--field", "result",
                                     "--operating-case", "case.idle", "--role", "approver", "--actor", "ivo", "--rationale", "acc1").returncode, 0)
            # Update case.idle override and re-run (run2) WITHOUT accepting run2
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                                     "case", "override", "case.idle",
                                     "--overrides", json.dumps({"eq.loop": {"flow": {"v": 35, "unit": "m3/h"}}}),
                                     "--role", "approver", "--actor", "ivo", "--rationale", "upd idle").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                                     "cases", "run", "calc.mill", "--role", "contributor", "--actor", "lark", "--rationale", "run2").returncode, 0)
            # CLI & MCP envelope acceptance MUST be rejected because case.idle's current run is unaccepted
            r_cli = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                            "governed-reads", "accept", "calc.mill", "--field", "envelope", "--operating-case", "@envelope",
                            "--role", "approver", "--actor", "ivo", "--rationale", "premature env cli")
            assert_rejected_result(self, r_cli, "INV-25.envelope_incomplete")
            r_mcp = run_mcp(proj, pf, "tok-approver", "governed_accept", {
                "entity_id": "calc.mill", "field": "envelope", "operating_case": "@envelope",
                "role": "approver", "actor": "ivo", "rationale": "premature env mcp",
            })
            assert_rejected_result(self, r_mcp, "INV-25.envelope_incomplete")

    def test_e11_2_e11_3_vv_and_approval_check_per_case_validity_envelope_cli_and_mcp(self):
        """E11.2 & E11.3: vv.recorded and approval.recorded reject out-of-validity-envelope multi-case binding via CLI & MCP."""
        with tempfile.TemporaryDirectory() as td:
            pf = write_principals(td)
            _, proj, sha_s = setup_qualified_multicase_project(td, pf)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                                     "case", "define", "case.surge", "--category", "surge", "--activate",
                                     "--overrides", json.dumps({"eq.loop": {"flow": {"v": 95, "unit": "m3/h"}}}),
                                     "--role", "approver", "--actor", "ivo", "--rationale", "surge").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                                     "case-set", "define", "cset.surge", "--mode", "dynamic", "--categories", "surge",
                                     "--role", "approver", "--actor", "ivo", "--rationale", "cset").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                                     "bind-calc", "--id", "calc.surge", "--input-set", "baseline-v1",
                                     "--tool", "calculator:loop_heat", "--tool-version", "1.0.0",
                                     "--calculator-id", "calculator:loop_heat", "--calculator-version", "1.0.0",
                                     "--code-sha256", sha_s, "--input", "id:eq.loop",
                                     "--case-set", "cset.surge", "--envelope-rules", json.dumps({"heat_duty": {"op": "max", "unit": "kW"}}),
                                     "--role", "contributor", "--actor", "lark", "--rationale", "mc").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                                     "cases", "run", "calc.surge", "--role", "contributor", "--actor", "lark", "--rationale", "run").returncode, 0)

            # E11.2: vv.recorded rejected via CLI & MCP
            r_vv_cli = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-qualifier",
                               "propose", "--type", "vv.recorded", "--subject", "calc.surge",
                               "--payload", json.dumps({"method": "check", "result": "pass"}),
                               "--role", "qualifier", "--actor", "petra", "--rationale", "vv ooe")
            assert_rejected_result(self, r_vv_cli, "INV-24.outside_validity_envelope")
            r_vv_mcp = run_mcp(proj, pf, "tok-qualifier", "propose", {
                "type": "vv.recorded", "subject": "calc.surge",
                "payload": {"method": "inspection", "result": "fail"},
                "role": "qualifier", "actor": "petra", "rationale": "vv ooe mcp",
            })
            assert_rejected_result(self, r_vv_mcp, "INV-24.outside_validity_envelope")

            # E11.3: approval.recorded rejected via CLI & MCP
            r_app_cli = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                                "approve", "calc.surge", "--decision", "approved",
                                "--role", "approver", "--actor", "ivo", "--rationale", "approve ooe")
            assert_rejected_result(self, r_app_cli, "INV-24.outside_validity_envelope")
            r_app_mcp = run_mcp(proj, pf, "tok-approver", "approve", {
                "subject": "calc.surge", "decision": "approved",
                "role": "approver", "actor": "ivo", "rationale": "approve ooe mcp",
            })
            assert_rejected_result(self, r_app_mcp, "INV-24.outside_validity_envelope")

    def test_e07_recompute_handles_string_and_multicase_selectors_cli_and_mcp(self):
        """E07: recompute on an input set with string and @envelope selectors runs without AttributeError via CLI & MCP."""
        with tempfile.TemporaryDirectory() as td:
            pf = write_principals(td)
            _, proj, sha_s = setup_qualified_multicase_project(td, pf)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                                     "case", "define", "case.d1", "--category", "g", "--activate",
                                     "--overrides", json.dumps({"eq.loop": {"flow": {"v": 40, "unit": "m3/h"}}}),
                                     "--role", "approver", "--actor", "ivo", "--rationale", "d1").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                                     "case-set", "define", "cset.g", "--mode", "dynamic", "--categories", "g",
                                     "--role", "approver", "--actor", "ivo", "--rationale", "cs").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                                     "bind-calc", "--id", "calc.src", "--input-set", "baseline-v1",
                                     "--tool", "calculator:loop_heat", "--tool-version", "1.0.0",
                                     "--calculator-id", "calculator:loop_heat", "--calculator-version", "1.0.0",
                                     "--code-sha256", sha_s, "--input", "id:eq.loop",
                                     "--case-set", "cset.g", "--envelope-rules", json.dumps({"heat_duty": {"op": "max", "unit": "kW"}}),
                                     "--role", "contributor", "--actor", "lark", "--rationale", "src").returncode, 0)
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                                     "cases", "run", "calc.src", "--role", "contributor", "--actor", "lark", "--rationale", "run").returncode, 0)
            # Create downstream calc with raw string selector in calc.bound payload
            self.assertEqual(run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                                     "propose", "--type", "calc.bound", "--subject", "calc.down",
                                     "--input-set", "baseline-v1",
                                     "--payload", json.dumps({
                                         "engine": {"name": "down", "version": "1.0"},
                                         "inputs": ["calc:calc.src@envelope:heat_duty"],
                                         "expects": [], "run_state": "pending_run", "result": None,
                                     }),
                                     "--role", "contributor", "--actor", "lark", "--rationale", "str sel").returncode, 0)
            r_cli = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                            "recompute", "-s", "baseline-v1", "--role", "contributor", "--actor", "lark", "--rationale", "recomp")
            self.assertEqual(r_cli.returncode, 0, r_cli.stdout + r_cli.stderr)
            r_mcp = run_mcp(proj, pf, "tok-agent-contrib", "recompute", {
                "input_set": "baseline-v1", "role": "contributor", "actor": "lark", "rationale": "recomp mcp",
            })
            self.assertFalse(r_mcp.get("result", {}).get("isError"), f"MCP recompute failed: {r_mcp}")

    def test_e30_cases_migrate_creates_active_runnable_cases_cli_and_mcp(self):
        """E30: cases migrate --apply creates active cases inside case_set case_ids so cases run executes them."""
        with tempfile.TemporaryDirectory() as td:
            store = Path(td) / "old"
            pf = write_principals(td)
            self.assertEqual(run_sot("init", str(store), "--name", "old", "--v3").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin", "store", "enable-experimental", "--feature", "multicase", "--role", "admin", "--actor", "maren", "--rationale", "opt in").returncode, 0)
            calcs = store / "calcs"
            calcs.mkdir(exist_ok=True)
            (calcs / "hx_tool.py").write_text(
                "import sys, json\n"
                "d = json.loads(sys.stdin.read())\n"
                "f = next(v['data']['flow'] for v in d['inputs'].values() if 'flow' in (v.get('data') or {}))\n"
                "print(json.dumps({'duty': {'v': f['v'] * 2.0, 'unit': 'kW'}}))\n",
                encoding="utf-8",
            )
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                                     "propose", "--type", "entity.created", "--subject", "eq.hx",
                                     "--payload", json.dumps({"kind": "equipment", "title": "HX", "data": {"flow": {"v": 10, "unit": "m3/h"}}}),
                                     "--role", "contributor", "--actor", "lark", "--rationale", "hx").returncode, 0)
            for iset, fv in [("old-s", 12), ("old-w", 8)]:
                self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin",
                                         "propose", "--type", "input_set.defined", "--subject", iset,
                                         "--payload", json.dumps({"extends": "baseline-v1", "members": "*", "overrides": {"eq.hx": {"flow": {"v": fv, "unit": "m3/h"}}}}),
                                         "--role", "admin", "--actor", "maren", "--rationale", iset).returncode, 0)
                self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                                         "bind-calc", "--id", f"calc.hx_{iset}", "--input-set", iset,
                                         "--tool", "hx_tool", "--tool-version", "1.0", "--input", "id:eq.hx",
                                         "--result", json.dumps({"duty": {"v": fv * 2, "unit": "kW"}}),
                                         "--role", "contributor", "--actor", "lark", "--rationale", "leg").returncode, 0)
            r_mig = run_mcp(store, pf, "tok-approver", "cases_migrate", {
                "apply": True,
                "case_map": {"old-s": "case.old_s", "old-w": "case.old_w"},
                "case_set": "cset.old", "binding_id": "calc.old_mc",
                "envelope_rules": {"duty": {"op": "max", "unit": "kW"}},
                "role": "approver", "actor": "ivo", "rationale": "migrate mcp",
            })
            self.assertFalse(r_mig.get("result", {}).get("isError"), f"MCP cases_migrate failed: {r_mig}")
            r_run = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                            "cases", "run", "calc.old_mc", "--role", "contributor", "--actor", "lark", "--rationale", "run mig")
            self.assertEqual(r_run.returncode, 0, r_run.stdout + r_run.stderr)
            doc = json.loads(r_run.stdout)
            self.assertEqual(sorted(doc["executed"]), ["case.old_s", "case.old_w"])

    def test_polish_dual_role_principals_cli_and_mcp(self):
        """Polish 1: A single principals.json token with roles:['qualifier','reviewer'] can exercise both roles and rejects unbound roles."""
        with tempfile.TemporaryDirectory() as td:
            store = Path(td) / "store"
            pf = write_principals(td)
            self.assertEqual(run_sot("init", str(store), "--name", "dual", "--v3").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin",
                                     "propose", "--type", "entity.created", "--subject", "assembly.d1",
                                     "--payload", json.dumps({"kind": "assembly", "title": "D1", "data": {}}),
                                     "--role", "admin", "--actor", "maren", "--rationale", "seed").returncode, 0)
            # Exercise reviewer role via CLI
            r_rev = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-dual",
                            "review", "check", "assembly.d1", "--result", "pass", "--basis", "dual check",
                            "--role", "reviewer", "--actor", "nora.dual", "--rationale", "rev")
            self.assertEqual(r_rev.returncode, 0, r_rev.stdout + r_rev.stderr)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin",
                                     "propose", "--type", "requirement.defined", "--subject", "req.r1",
                                     "--payload", json.dumps({"title": "R1", "data": {"statement": "Must hold", "verification_method": "inspection", "acceptance_criterion": "Pass", "rationale": "Test"}}),
                                     "--role", "admin", "--actor", "maren", "--rationale", "req").returncode, 0)
            # Exercise qualifier role via MCP
            r_qual = run_mcp(store, pf, "tok-dual", "propose", {
                "type": "vv.recorded", "subject": "req.r1",
                "payload": {"method": "inspection", "result": "fail"},
                "role": "qualifier", "actor": "nora.dual", "rationale": "vv dual",
            })
            self.assertFalse(r_qual.get("result", {}).get("isError"), f"dual qualifier failed: {r_qual}")
            # Unbound role 'admin' rejected via CLI & MCP
            r_bad_cli = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-dual",
                                "policy", "update", "--policy", json.dumps({"mode": "off"}),
                                "--role", "admin", "--actor", "nora.dual", "--rationale", "spoof")
            assert_rejected_result(self, r_bad_cli, "FR-22.identity_binding")
            r_bad_mcp = run_mcp(store, pf, "tok-dual", "propose", {
                "type": "policy.updated", "subject": "policy", "payload": {"policy": {"mode": "off"}},
                "role": "admin", "actor": "nora.dual", "rationale": "spoof mcp",
            })
            assert_rejected_result(self, r_bad_mcp, "FR-22.identity_binding")

    def test_polish_legacy_approval_disposition_cli_and_mcp(self):
        """Polish 2: approval.dispositioned accepts legacy approval.recorded event IDs/subjects and rejects unknown IDs."""
        with tempfile.TemporaryDirectory() as td:
            store = Path(td) / "store"
            pf = write_principals(td)
            self.assertEqual(run_sot("init", str(store), "--name", "disp", "--v3").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                                     "propose", "--type", "entity.created", "--subject", "eq.p1",
                                     "--payload", json.dumps({"kind": "equipment", "title": "P1", "data": {}}),
                                     "--role", "contributor", "--actor", "lark", "--rationale", "seed").returncode, 0)
            r_app = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-approver",
                            "approve", "eq.p1", "--decision", "conditional",
                            "--role", "approver", "--actor", "ivo", "--rationale", "cond")
            self.assertEqual(r_app.returncode, 0, r_app.stdout + r_app.stderr)
            app_eid = json.loads(r_app.stdout)["event"]["event_id"]

            # CLI disposition against legacy approval event ID succeeds
            r_disp_cli = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-approver",
                                 "propose", "--type", "approval.dispositioned", "--subject", app_eid,
                                 "--payload", json.dumps({"disposition": "still_covered", "rationale": "condition met"}),
                                 "--role", "approver", "--actor", "ivo", "--rationale", "condition met")
            self.assertEqual(r_disp_cli.returncode, 0, r_disp_cli.stdout + r_disp_cli.stderr)

            # MCP disposition against unknown approval ID rejected
            r_bad = run_mcp(store, pf, "tok-approver", "propose", {
                "type": "approval.dispositioned", "subject": "evt-9999",
                "payload": {"disposition": "still_covered", "rationale": "bogus"},
                "role": "approver", "actor": "ivo", "rationale": "bogus",
            })
            assert_rejected_result(self, r_bad, "INV-09.unknown_approval")


if __name__ == "__main__":
    unittest.main()
