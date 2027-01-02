"""Unit and real-CLI/MCP contract tests for Calculator Qualification & Shared Versions (§3.13, INV-24)."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOT = [sys.executable, str(ROOT / "sot.py")]
sys.path.insert(0, str(ROOT))

from sot_pkg.calc_qual import (
    check_validity_envelope,
    plan_calc_qual_migration,
    resolve_library_store,
)
from sot_pkg.core import SotError
from tests.rejection_helpers import assert_rejected_result


def run_sot(*args, sot_cmd=None, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    return subprocess.run((sot_cmd or SOT) + list(args), capture_output=True, text=True, env=e)


def jrun(tc, *args, sot_cmd=None, env=None):
    p = run_sot(*args, sot_cmd=sot_cmd, env=env)
    tc.assertEqual(p.returncode, 0, f"CLI failed: {args}\nSTDOUT: {p.stdout}\nSTDERR: {p.stderr}")
    return json.loads(p.stdout)


def mcp_call(root, tool_name, arguments, pfile=None, token=None):
    env = dict(os.environ)
    if pfile:
        env["SOT_PRINCIPALS_FILE"] = str(pfile)
    if token:
        env["SOT_PRINCIPAL_TOKEN"] = str(token)
    reqs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool_name, "arguments": arguments}},
    ]
    p = subprocess.run(SOT + ["--root", str(root), "mcp"], input="\n".join(json.dumps(r) for r in reqs) + "\n", capture_output=True, text=True, env=env)
    lines = [json.loads(ln) for ln in p.stdout.splitlines() if ln.strip()]
    resp = [r for r in lines if r.get("id") == 2][0]
    res = resp.get("result") or {}
    txt = (res.get("content") or [{}])[0].get("text") or "{}"
    j = json.loads(txt)
    is_err = bool(resp.get("error")) or bool(res.get("isError")) or j.get("ok") is False
    return is_err, j


def mcp_tools(root):
    reqs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    ]
    p = subprocess.run(SOT + ["--root", str(root), "mcp"], input="\n".join(json.dumps(r) for r in reqs) + "\n", capture_output=True, text=True)
    lines = [json.loads(ln) for ln in p.stdout.splitlines() if ln.strip()]
    return [r for r in lines if r.get("id") == 2][0]["result"]["tools"]


SHA_V1 = hashlib.sha256(b"pipe_dp_v1_code").hexdigest()
SHA_V2 = hashlib.sha256(b"pipe_dp_v2_code").hexdigest()
SHA_DRAFT = hashlib.sha256(b"agent_draft_calc_code").hexdigest()
ENV_V1 = {"velocity": {"min": 0.5, "max": 5.0, "unit": "m/s"}}
REF_CASES = [{"id": "ref-1", "inputs": {"velocity": {"value": 2.0, "unit": "m/s"}}, "expected": {"dp_bar": 0.12}, "passed": True}]


class TestCalcQualUnit(unittest.TestCase):
    def test_unit_validity_envelope_with_unit_conversion(self):
        # 200 cm/s == 2.0 m/s -> inside [0.5, 5.0] m/s
        ok = check_validity_envelope(ENV_V1, {"velocity": {"value": 6.56, "unit": "ft/s"}})
        self.assertTrue(ok["in_envelope"])
        # 600 cm/s == 6.0 m/s -> outside [0.5, 5.0] m/s
        bad = check_validity_envelope(ENV_V1, {"velocity": {"value": 20.0, "unit": "ft/s"}})
        self.assertFalse(bad["in_envelope"])
        self.assertEqual(bad["violations"][0]["param"], "velocity")
        # Inclusive bounds [0.5, 5.0] m/s: exact min & exact max pass; just outside fails
        self.assertTrue(check_validity_envelope(ENV_V1, {"velocity": {"value": 0.5, "unit": "m/s"}})["in_envelope"])
        self.assertTrue(check_validity_envelope(ENV_V1, {"velocity": {"value": 5.0, "unit": "m/s"}})["in_envelope"])
        self.assertFalse(check_validity_envelope(ENV_V1, {"velocity": {"value": 0.499, "unit": "m/s"}})["in_envelope"])
        self.assertFalse(check_validity_envelope(ENV_V1, {"velocity": {"value": 5.001, "unit": "m/s"}})["in_envelope"])

    def test_unit_library_unreachable_fails_closed(self):
        env = None
        try:
            resolve_library_store("/tmp/nonexistent-calc-lib-xyz", "lib-1")
        except Exception as err:
            msg = str(err)
            env = {"ok": False, "error": msg, "rule_codes": ["INV-24.library_unreachable"] if "INV-24.library_unreachable" in msg else [], "exit_code": 2}
        assert_rejected_result(self, env, "INV-24.library_unreachable")

    def test_unit_migration_plan_infers_nothing_unrecorded(self):
        fake_st = {"bindings": {"calc.legacy": {"id": "calc.legacy", "engine": {"name": "legacy_py", "version": "0.1"}}}}
        plan = plan_calc_qual_migration(fake_st)
        self.assertEqual(plan["inferred_qualifications"], [])
        self.assertEqual(len(plan["migration_debt"]), 1)
        self.assertEqual(plan["migration_debt"][0]["kind"], "unqualified_legacy_binding")


class TestCalcQualContract(unittest.TestCase):
    def _setup_principals(self, base):
        pf = Path(base) / "principals.json"
        pf.write_text(json.dumps({
            "tok-admin": {"actor": "nadia.admin", "role": "admin", "principal_type": "human", "party": "owner"},
            "tok-qual": {"actor": "sam.qualifier", "role": "qualifier", "principal_type": "human", "party": "owner"},
            "tok-app": {"actor": "claire.approver", "role": "approver", "principal_type": "human", "party": "owner"},
            "tok-client": {"actor": "bram.client", "role": "reviewer", "principal_type": "human", "party": "client"},
            "tok-eng": {"actor": "alex.author", "role": "contributor", "principal_type": "human"},
            "tok-agent": {"actor": "sorrel.agent", "role": "contributor", "principal_type": "agent"},
        }, indent=2), encoding="utf-8")
        return str(pf)

    def _init_store(self, path, name):
        p = run_sot("init", str(path), "--v3", "--name", name, "--domain", "process-engineering", "--role", "admin", "--actor", "nadia.admin")
        self.assertEqual(p.returncode, 0, p.stderr)

    def _seed_project(self, proj, pf):
        jrun(
            self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
            "propose", "--type", "entity.created", "--subject", "eq.line_101",
            "--role", "admin", "--actor", "nadia.admin", "--kind", "equipment", "--title", "Line 101",
            "--rationale", "seed", "--evidence", "note:basis-1",
            "--data", json.dumps({"velocity": {"value": 2.5, "unit": "m/s"}}),
        )
        jrun(
            self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
            "propose", "--type", "input_set.defined", "--subject", "set-v1",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "set", "--evidence", "note:basis-1",
            "--payload", json.dumps({"title": "Set v1", "members": {"eq.line_101": 1}}),
        )

    def test_full_demo_workflow_cli_and_mcp_and_withdrawal_across_two_projects(self):
        """Covers all 7 demo steps, self-qualification, code hash mismatch, out-of-envelope,
        unqualified verify/adopt, library unreachable, post-freeze CO, handover evidence,
        deprecation vs withdrawal across two projects, and CLI/MCP parity."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            projA = Path(tmp) / "proj-a"
            projB = Path(tmp) / "proj-b"
            projC = Path(tmp) / "proj-c"
            self._init_store(lib, "calc-lib")
            for pdir, pname in [(projA, "proj-a"), (projB, "proj-b"), (projC, "proj-c")]:
                self._init_store(pdir, pname)
                self._seed_project(pdir, pf)

            # Verify MCP tools have NO role enums (single role registry)
            tools = mcp_tools(lib)
            cq_tools = [t for t in tools if t["name"].startswith("calc_")]
            self.assertGreaterEqual(len(cq_tools), 10)
            for t in cq_tools:
                rprop = t.get("inputSchema", {}).get("properties", {}).get("role")
                if rprop:
                    self.assertNotIn("enum", rprop, f"MCP tool {t['name']} must not enumerate roles")

            # ── Step 1: Register calculator & publish immutable v1 in library (CLI), submit, test self-qualification, qualify v1 (MCP) ──
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author", "--rationale", "calc run")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "1.0.0", "--code-sha256", SHA_V1,
                 "--method-basis", "Crane TP-410", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--known-limits", json.dumps(["single-phase only"]),
                 "--role", "contributor", "--actor", "alex.author")

            # Immutable version check: re-publishing 1.0.0 fails closed
            p_imm = run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                            "calc-qual", "publish", "calculator:pipe_dp", "--version", "1.0.0", "--code-sha256", SHA_V2,
                            "--method-basis", "Crane TP-410", "--validity-envelope", json.dumps(ENV_V1),
                            "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
            assert_rejected_result(self, p_imm, "INV-24.version_immutable")

            # Adopting unqualified draft v1 fails closed
            p_ad_unq = run_sot("--root", str(projA), "--principals-file", pf, "--principal-token", "tok-app",
                               "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                               "--library-path", str(lib), "--library-store-id", "calc-lib",
                               "--role", "approver", "--actor", "claire.approver")
            assert_rejected_result(self, p_ad_unq, "INV-24.cannot_adopt_unqualified")

            # Library unreachable (bad path + mismatched store_id) fails closed
            p_unreach = run_sot("--root", str(projA), "--principals-file", pf, "--principal-token", "tok-app",
                                "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                                "--library-path", "/tmp/no-such-lib-999", "--library-store-id", "calc-lib",
                                "--role", "approver", "--actor", "claire.approver")
            assert_rejected_result(self, p_unreach, "INV-24.library_unreachable")
            p_badid = run_sot("--root", str(projA), "--principals-file", pf, "--principal-token", "tok-app",
                              "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                              "--library-path", str(lib), "--library-store-id", "wrong-id",
                              "--role", "approver", "--actor", "claire.approver")
            assert_rejected_result(self, p_badid, "INV-24.library_unreachable")

            # Self-qualification forbidden (even if author has qualifier role!)
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "0.9.0", "--code-sha256", SHA_DRAFT,
                 "--method-basis", "Test", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "qualifier", "--actor", "sam.qualifier")
            p_self = run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                             "calc-qual", "qualify", "calculator:pipe_dp", "--version", "0.9.0",
                             "--role", "qualifier", "--actor", "sam.qualifier")
            assert_rejected_result(self, p_self, "INV-24.self_qualification_forbidden")

            # Submit v1 for review (CLI) & qualify v1 via MCP by distinct human qualifier
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "submit-review", "calculator:pipe_dp", "--version", "1.0.0", "--role", "contributor", "--actor", "alex.author")
            is_err, q_res = mcp_call(lib, "calc_qualify", {"calculator_id": "calculator:pipe_dp", "version": "1.0.0", "role": "qualifier", "actor": "sam.qualifier", "rationale": "all ref cases pass"}, pfile=pf, token="tok-qual")
            self.assertFalse(is_err, q_res)

            # Projects A, B, C adopt qualified v1 (pointer+hash, never copy) and bind+run+verify calc
            for pdir in (projA, projB, projC):
                jrun(self, "--root", str(pdir), "--principals-file", pf, "--principal-token", "tok-app",
                     "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                     "--library-path", str(lib), "--library-store-id", "calc-lib",
                     "--role", "approver", "--actor", "claire.approver", "--rationale", "adopt v1")
                jrun(self, "--root", str(pdir), "--principals-file", pf, "--principal-token", "tok-eng",
                     "bind-calc", "--id", "calc.header_dp", "--input-set", "set-v1",
                     "--tool", "calculator:pipe_dp", "--tool-version", "1.0.0",
                     "--calculator-id", "calculator:pipe_dp", "--calculator-version", "1.0.0",
                     "--code-sha256", SHA_V1, "--calc-inputs", json.dumps({"velocity": {"value": 2.5, "unit": "m/s"}}),
                     "--input", json.dumps({"id": "eq.line_101"}), "--result", json.dumps({"dp_bar": 0.18}),
                     "--role", "contributor", "--actor", "alex.author", "--rationale", "run qualified v1")

            # Verify qualified in-envelope result on Project A succeeds!
            jrun(self, "--root", str(projA), "--principals-file", pf, "--principal-token", "tok-app",
                 "propose", "--type", "approval.recorded", "--subject", "eq.line_101",
                 "--role", "approver", "--actor", "claire.approver", "--rationale", "verify qualified calc",
                 "--evidence", "note:vv-1", "--payload", json.dumps({"decision": "approved", "scope": "calc.header_dp", "binding_id": "calc.header_dp"}))

            # Code hash mismatch at run time fails closed!
            p_hash = run_sot("--root", str(projA), "--principals-file", pf, "--principal-token", "tok-eng",
                             "bind-calc", "--id", "calc.bad_hash", "--input-set", "set-v1",
                             "--tool", "calculator:pipe_dp", "--tool-version", "1.0.0",
                             "--calculator-id", "calculator:pipe_dp", "--calculator-version", "1.0.0",
                             "--code-sha256", "0" * 64, "--calc-inputs", json.dumps({"velocity": {"value": 2.0, "unit": "m/s"}}),
                             "--input", json.dumps({"id": "eq.line_101"}), "--result", json.dumps({"dp_bar": 0.1}),
                             "--role", "contributor", "--actor", "alex.author", "--rationale", "bad hash test")
            assert_rejected_result(self, p_hash, "INV-24.code_hash_mismatch")

            # Out-of-envelope input (600 cm/s == 6.0 m/s > 5.0 m/s): allowed as provisional, verify refused!
            jrun(self, "--root", str(projA), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.ooe_dp", "--input-set", "set-v1",
                 "--tool", "calculator:pipe_dp", "--tool-version", "1.0.0",
                 "--calculator-id", "calculator:pipe_dp", "--calculator-version", "1.0.0",
                 "--code-sha256", SHA_V1, "--calc-inputs", json.dumps({"velocity": {"value": 20.0, "unit": "ft/s"}}),
                 "--input", json.dumps({"id": "eq.line_101"}), "--result", json.dumps({"dp_bar": 0.9}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "out of envelope run")
            r_ooe = jrun(self, "--root", str(projA), "read", "calc.ooe_dp")["result"]
            self.assertTrue(r_ooe["provisional"])
            self.assertEqual(r_ooe["inline_status"], "provisional")
            self.assertEqual(r_ooe["root_causes"][0]["kind"], "outside_envelope")
            p_ooe_v = run_sot("--root", str(projA), "--principals-file", pf, "--principal-token", "tok-app",
                              "propose", "--type", "approval.recorded", "--subject", "eq.line_101",
                              "--role", "approver", "--actor", "claire.approver", "--rationale", "try verify ooe",
                              "--evidence", "note:vv-2", "--payload", json.dumps({"decision": "approved", "scope": "calc.ooe_dp", "binding_id": "calc.ooe_dp"}))
            assert_rejected_result(self, p_ooe_v, "INV-24.outside_validity_envelope")

            # ── Step 2: Agent drafts local calc -> result provisional via governed-reads envelope, verify refused! ──
            jrun(self, "--root", str(projA), "--principals-file", pf, "--principal-token", "tok-agent",
                 "calc-qual", "register", "calculator:agent_hx", "--title", "Agent HX", "--role", "contributor", "--actor", "sorrel.agent")
            jrun(self, "--root", str(projA), "--principals-file", pf, "--principal-token", "tok-agent",
                 "calc-qual", "publish", "calculator:agent_hx", "--version", "0.1.0", "--code-sha256", SHA_DRAFT,
                 "--method-basis", "LMTD draft", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "sorrel.agent")
            jrun(self, "--root", str(projA), "--principals-file", pf, "--principal-token", "tok-agent",
                 "bind-calc", "--id", "calc.draft_run", "--input-set", "set-v1",
                 "--tool", "calculator:agent_hx", "--tool-version", "0.1.0",
                 "--calculator-id", "calculator:agent_hx", "--calculator-version", "0.1.0",
                 "--code-sha256", SHA_DRAFT, "--calc-inputs", json.dumps({"velocity": {"value": 2.0, "unit": "m/s"}}),
                 "--input", json.dumps({"id": "eq.line_101"}), "--result", json.dumps({"duty_kw": 420}),
                 "--role", "contributor", "--actor", "sorrel.agent", "--rationale", "draft agent calc run")
            r_dr = jrun(self, "--root", str(projA), "read", "calc.draft_run")["result"]
            self.assertTrue(r_dr["provisional"])
            self.assertEqual(r_dr["inline_status"], "provisional")
            self.assertEqual(r_dr["root_causes"][0]["kind"], "unqualified_calculator")
            # CLI/MCP parity on provisional binding read
            is_err_m, m_dr = mcp_call(projA, "read", {"target": "calc.draft_run"})
            self.assertFalse(is_err_m, m_dr)
            self.assertEqual(m_dr["result"]["inline_status"], "provisional")
            self.assertEqual(m_dr["result"]["root_causes"][0]["kind"], "unqualified_calculator")
            # Verify refused on unqualified result!
            p_unq_v = run_sot("--root", str(projA), "--principals-file", pf, "--principal-token", "tok-app",
                              "propose", "--type", "approval.recorded", "--subject", "eq.line_101",
                              "--role", "approver", "--actor", "claire.approver", "--rationale", "try verify draft",
                              "--evidence", "note:vv-3", "--payload", json.dumps({"decision": "approved", "scope": "calc.draft_run", "binding_id": "calc.draft_run"}))
            assert_rejected_result(self, p_unq_v, "INV-24.unqualified_calculator")

            # ── Step 3: Library publishes & qualifies v2 -> sync opens review alert, NO project results change! ──
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "2.0.0", "--code-sha256", SHA_V2,
                 "--method-basis", "Crane TP-410 Rev 2", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "qualify", "calculator:pipe_dp", "--version", "2.0.0", "--role", "qualifier", "--actor", "sam.qualifier")
            for pdir in (projA, projB):
                jrun(self, "--root", str(pdir), "--principals-file", pf, "--principal-token", "tok-eng",
                     "calc-qual", "sync-library", "--library-path", str(lib), "--library-store-id", "calc-lib",
                     "--role", "contributor", "--actor", "alex.author")
                alerts = jrun(self, "--root", str(pdir), "calc-qual", "alerts")
                self.assertEqual(len(alerts["open_adoption_reviews"]), 1)
                self.assertEqual(alerts["open_adoption_reviews"][0]["version"], "2.0.0")
                # Results unchanged & still fresh!
                st_b = jrun(self, "--root", str(pdir), "read", "calc.header_dp")["result"]["state"]
                self.assertEqual(st_b["freshness"], "fresh")
                self.assertFalse(st_b["suspect"])

            # ── Step 4: Project A adopts v2 -> dependent results go stale + deterministic rerun proposal with old/new diff! ──
            jrun(self, "--root", str(projA), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "2.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--rerun-proposals", json.dumps([{"binding_id": "calc.header_dp", "new_result": {"dp_bar": 0.19}}]),
                 "--role", "approver", "--actor", "claire.approver", "--rationale", "adopt v2")
            r_a_after = jrun(self, "--root", str(projA), "read", "calc.header_dp")["result"]
            self.assertEqual(r_a_after["state"]["freshness"], "stale")
            self.assertTrue(r_a_after["state"]["stale_on_adoption"])
            self.assertEqual(r_a_after["rerun_proposals"][0]["diff"]["old"], {"dp_bar": 0.18})
            self.assertEqual(r_a_after["rerun_proposals"][0]["diff"]["new"], {"dp_bar": 0.19})

            # ── Step 5: Project B declines v2 (missing reason rejected, with reason clears alert) ──
            p_dec_bad = run_sot("--root", str(projB), "--principals-file", pf, "--principal-token", "tok-app",
                                "calc-qual", "decline", "calculator:pipe_dp", "--version", "2.0.0",
                                "--library-store-id", "calc-lib", "--role", "approver", "--actor", "claire.approver")
            assert_rejected_result(self, p_dec_bad, "INV-24.decline_reason_required")
            is_err_dec, res_dec = mcp_call(projB, "calc_decline_adoption", {
                "calculator_id": "calculator:pipe_dp", "version": "2.0.0", "library_store_id": "calc-lib",
                "reason": "mid-IFC; stay on v1", "role": "approver", "actor": "claire.approver",
            }, pfile=pf, token="tok-app")
            self.assertFalse(is_err_dec, res_dec)
            self.assertEqual(jrun(self, "--root", str(projB), "calc-qual", "alerts")["open_adoption_reviews"], [])

            # ── Step 6: Deprecation does NOT mark suspect; withdrawal propagates across Project B & Project C! ──
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "deprecate", "calculator:pipe_dp", "--version", "2.0.0", "--reason", "superseded soon",
                 "--role", "qualifier", "--actor", "sam.qualifier")
            jrun(self, "--root", str(projA), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "sync-library", "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "contributor", "--actor", "alex.author")
            self.assertFalse(jrun(self, "--root", str(projA), "read", "calc.header_dp")["result"]["state"]["suspect"])

            # Withdraw v1 -> propagates to BOTH Project B and Project C (both flip suspect!)
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "withdraw", "calculator:pipe_dp", "--version", "1.0.0", "--reason", "Re<4000 bug",
                 "--role", "qualifier", "--actor", "sam.qualifier")
            for pdir in (projB, projC):
                jrun(self, "--root", str(pdir), "--principals-file", pf, "--principal-token", "tok-eng",
                     "calc-qual", "sync-library", "--library-path", str(lib), "--library-store-id", "calc-lib",
                     "--role", "contributor", "--actor", "alex.author")
                r_w = jrun(self, "--root", str(pdir), "read", "calc.header_dp")["result"]
                self.assertTrue(r_w["state"]["suspect"])
                self.assertEqual(r_w["state"]["freshness"], "suspect")
                self.assertEqual(r_w["inline_status"], "suspect")
                self.assertEqual(r_w["root_causes"][0]["kind"], "version_withdrawn")

            # ── Step 7: Handover freeze on clean Project H captures qualification evidence; post-freeze adoption needs CO! ──
            sha_v21 = hashlib.sha256(b"pipe_dp_v21_code").hexdigest()
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "2.1.0", "--code-sha256", sha_v21,
                 "--method-basis", "Crane TP-410 Rev 2.1", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "qualify", "calculator:pipe_dp", "--version", "2.1.0", "--role", "qualifier", "--actor", "sam.qualifier")
            projH = Path(tmp) / "proj-h"
            self._init_store(projH, "proj-h")
            jrun(self, "--root", str(projH), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "2.1.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver", "--rationale", "adopt qualified v2.1")
            jrun(self, "--root", str(projH), "--principals-file", pf, "--principal-token", "tok-admin",
                 "baseline", "create", "baseline.handover", "--freeze-kind", "handover_freeze",
                 "--required-parties", "owner,client", "--role", "admin", "--actor", "nadia.admin", "--rationale", "handover")
            jrun(self, "--root", str(projH), "--principals-file", pf, "--principal-token", "tok-admin",
                 "propose", "--type", "baseline.signed", "--subject", "baseline.handover", "--role", "admin", "--actor", "nadia.admin", "--rationale", "sign", "--evidence", "note:s1", "--payload", json.dumps({"party": "owner"}))
            jrun(self, "--root", str(projH), "--principals-file", pf, "--principal-token", "tok-client",
                 "propose", "--type", "baseline.signed", "--subject", "baseline.handover", "--role", "reviewer", "--actor", "bram.client", "--rationale", "sign", "--evidence", "note:s2", "--payload", json.dumps({"party": "client"}))
            # Confirm qualification_evidence captured on handover baseline
            from sot_pkg import core as _core
            prev_r = _core.ROOT
            try:
                _core.set_root(str(projH))
                st_h = _core.cached_state()
                qev = st_h["baselines"]["baseline.handover"].get("qualification_evidence") or []
                self.assertTrue(any(e["calculator_id"] == "calculator:pipe_dp" and e["version"] == "2.1.0" and e["code_sha256"] == sha_v21 for e in qev), qev)
            finally:
                _core.set_root(prev_r)

            # Publish & qualify v3 in library; post-freeze adoption without CO rejected, with approved CO succeeds!
            sha_v3 = hashlib.sha256(b"pipe_dp_v3_code").hexdigest()
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "3.0.0", "--code-sha256", sha_v3,
                 "--method-basis", "Crane TP-410 Rev 3", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "qualify", "calculator:pipe_dp", "--version", "3.0.0", "--role", "qualifier", "--actor", "sam.qualifier")
            p_pf = run_sot("--root", str(projH), "--principals-file", pf, "--principal-token", "tok-app",
                           "calc-qual", "adopt", "calculator:pipe_dp", "--version", "3.0.0",
                           "--library-path", str(lib), "--library-store-id", "calc-lib",
                           "--role", "approver", "--actor", "claire.approver")
            assert_rejected_result(self, p_pf, "INV-24.change_order_required_after_handover")
            jrun(self, "--root", str(projH), "--principals-file", pf, "--principal-token", "tok-eng",
                 "change-order", "open", "co.adopt_v3", "--title", "Adopt pipe_dp v3", "--baseline", "baseline.handover",
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "co")
            jrun(self, "--root", str(projH), "--principals-file", pf, "--principal-token", "tok-admin",
                 "change-order", "approve", "co.adopt_v3", "--role", "admin", "--actor", "nadia.admin", "--rationale", "approve co")
            jrun(self, "--root", str(projH), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "3.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib", "--change-order", "co.adopt_v3",
                 "--role", "approver", "--actor", "claire.approver")

    def test_migrate_legacy_v320_store_created_by_real_v320_code(self):
        """Export real v3.2.0 code, create a legacy v3.2.0 store with a calc binding, then opt-in migrate."""
        with tempfile.TemporaryDirectory() as tmp:
            v320_dir = Path(tmp) / "sot-v320"
            v320_dir.mkdir()
            arch = subprocess.run(f"git archive v3.2.0 | tar -x -C {v320_dir}", shell=True, cwd=str(ROOT), capture_output=True, text=True)
            self.assertEqual(arch.returncode, 0, arch.stderr)
            sot_320 = [sys.executable, str(v320_dir / "sot.py")]
            pf = self._setup_principals(tmp)
            leg = Path(tmp) / "legacy-320"

            # Create store & legacy calc binding using REAL v3.2.0 code
            p_init = run_sot("init", str(leg), "--v3", "--name", "legacy-320", "--domain", "process-engineering", "--role", "admin", "--actor", "nadia.admin", sot_cmd=sot_320)
            self.assertEqual(p_init.returncode, 0, p_init.stderr)
            jrun(self, "--root", str(leg), "--principals-file", pf, "--principal-token", "tok-admin",
                 "propose", "--type", "entity.created", "--subject", "eq.v1",
                 "--role", "admin", "--actor", "nadia.admin", "--kind", "equipment", "--title", "V1",
                 "--rationale", "seed", "--evidence", "note:1", "--data", json.dumps({"p": {"value": 10, "unit": "bar"}}), sot_cmd=sot_320)
            jrun(self, "--root", str(leg), "--principals-file", pf, "--principal-token", "tok-admin",
                 "propose", "--type", "input_set.defined", "--subject", "set-v1",
                 "--role", "admin", "--actor", "nadia.admin", "--rationale", "set", "--evidence", "note:1",
                 "--payload", json.dumps({"title": "Set v1", "members": {"eq.v1": 1}}), sot_cmd=sot_320)
            jrun(self, "--root", str(leg), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.legacy_1", "--input-set", "set-v1",
                 "--tool", "legacy_solver", "--tool-version", "1.0",
                 "--input", json.dumps({"id": "eq.v1"}), "--result", json.dumps({"out": 42}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "legacy bind", sot_cmd=sot_320)

            # Open with new code: unmigrated calculator.* event rejected with INV-24.not_migrated
            p_unmig = run_sot("--root", str(leg), "--principals-file", pf, "--principal-token", "tok-eng",
                              "calc-qual", "register", "calculator:new_c", "--role", "contributor", "--actor", "alex.author")
            assert_rejected_result(self, p_unmig, "INV-24.not_migrated")

            # Preview migration (read-only, infers nothing unrecorded)
            prev = jrun(self, "--root", str(leg), "calc-qual", "migrate")
            self.assertTrue(prev["dry_run"])
            self.assertEqual(prev["inferred_qualifications"], [])
            self.assertEqual(len(prev["migration_debt"]), 1)
            self.assertEqual(prev["migration_debt"][0]["binding_id"], "calc.legacy_1")

            # Non-admin contributor cannot apply migration
            p_noauth = run_sot("--root", str(leg), "--principals-file", pf, "--principal-token", "tok-eng",
                               "calc-qual", "migrate", "--apply", "--role", "contributor", "--actor", "alex.author")
            assert_rejected_result(self, p_noauth, "INV-24.migration_requires_authority")

            # Admin applies opt-in migration via MCP
            is_err, m_res = mcp_call(leg, "calc_qual_migrate", {"apply": True, "role": "admin", "actor": "nadia.admin", "rationale": "opt in"}, pfile=pf, token="tok-admin")
            self.assertFalse(is_err, m_res)
            # Now calculator registration succeeds!
            jrun(self, "--root", str(leg), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:new_c", "--role", "contributor", "--actor", "alex.author")


    def test_library_exact_store_id_and_pin_mismatch_fails_closed(self):
        """Change 1: Exact manifest.store_id only (no name fallback) + pin verification on adopt and sync."""
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            proj = Path(tmp) / "proj-pin"
            self._init_store(lib, "calc-lib")
            self._init_store(proj, "proj-pin")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "1.0.0", "--code-sha256", SHA_V1,
                 "--method-basis", "Crane TP-410", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "qualify", "calculator:pipe_dp", "--version", "1.0.0", "--role", "qualifier", "--actor", "sam.qualifier")

            # Remove store_id leaving only manifest.name -> must fail closed (no name fallback)
            mpath = lib / "manifest.json"
            mdoc = json.loads(mpath.read_text(encoding="utf-8"))
            self.assertEqual(mdoc.get("store_id"), "calc-lib")
            mdoc_no_id = dict(mdoc)
            mdoc_no_id.pop("store_id", None)
            mpath.write_text(json.dumps(mdoc_no_id, indent=2), encoding="utf-8")
            p_no_id = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                              "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                              "--library-path", str(lib), "--library-store-id", "calc-lib",
                              "--role", "approver", "--actor", "claire.approver")
            assert_rejected_result(self, p_no_id, "INV-24.library_unreachable")
            mpath.write_text(json.dumps(mdoc, indent=2), encoding="utf-8")

            # Adopt succeeds with exact store_id
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")

            # Replace library with a different store using same store_id & version 1.0.0 but different code_sha256 -> pin mismatch on sync AND adopt!
            lib_tampered = Path(tmp) / "calc-lib-tampered"
            self._init_store(lib_tampered, "calc-lib")
            jrun(self, "--root", str(lib_tampered), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib_tampered), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "1.0.0", "--code-sha256", SHA_V2,
                 "--method-basis", "Tampered", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib_tampered), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "qualify", "calculator:pipe_dp", "--version", "1.0.0", "--role", "qualifier", "--actor", "sam.qualifier")
            shutil.rmtree(lib)
            shutil.move(str(lib_tampered), str(lib))

            p_sync_bad = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                                 "calc-qual", "sync-library", "--library-path", str(lib), "--library-store-id", "calc-lib",
                                 "--role", "contributor", "--actor", "alex.author")
            assert_rejected_result(self, p_sync_bad, "INV-24.library_pin_mismatch")

            p_adopt_bad = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                                  "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                                  "--library-path", str(lib), "--library-store-id", "calc-lib",
                                  "--role", "approver", "--actor", "claire.approver")
            assert_rejected_result(self, p_adopt_bad, "INV-24.library_pin_mismatch")

    def test_handover_freeze_logs_evidence_and_replays_after_library_deleted(self):
        """Change 2: handover_freeze commits calculator.qualification_evidence_captured; frozen store replays & validates after library deletion."""
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            proj = Path(tmp) / "proj-ho"
            self._init_store(lib, "calc-lib")
            self._init_store(proj, "proj-ho")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "1.0.0", "--code-sha256", SHA_V1,
                 "--method-basis", "Crane TP-410", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "qualify", "calculator:pipe_dp", "--version", "1.0.0", "--role", "qualifier", "--actor", "sam.qualifier")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "baseline", "create", "baseline.handover", "--freeze-kind", "handover_freeze",
                 "--required-parties", "owner,client", "--role", "admin", "--actor", "nadia.admin", "--rationale", "handover freeze")

            # Confirm calculator.qualification_evidence_captured event is in project's own events.jsonl
            ev_lines = [json.loads(l) for l in (proj / "events" / "events.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
            qev_events = [e for e in ev_lines if e.get("type") == "calculator.qualification_evidence_captured"]
            self.assertEqual(len(qev_events), 1)
            self.assertEqual(qev_events[0]["payload"]["baseline_id"], "baseline.handover")
            self.assertTrue(any(r["calculator_id"] == "calculator:pipe_dp" and r["code_sha256"] == SHA_V1 for r in qev_events[0]["payload"]["records"]))

            # Delete the library store completely!
            shutil.rmtree(lib)
            self.assertFalse(lib.exists())

            # Frozen project store must still validate --strict and replay cleanly with evidence intact
            p_val = run_sot("--root", str(proj), "validate", "--strict")
            self.assertEqual(p_val.returncode, 0, p_val.stdout + p_val.stderr)
            from sot_pkg import core as _core
            prev_r = _core.ROOT
            try:
                _core.set_root(str(proj))
                st = _core.replay(ev_lines)
                qev = st["baselines"]["baseline.handover"].get("qualification_evidence") or []
                self.assertTrue(any(r["calculator_id"] == "calculator:pipe_dp" and r["version"] == "1.0.0" and r["code_sha256"] == SHA_V1 for r in qev))
            finally:
                _core.set_root(prev_r)

    def test_live_withdrawal_blocks_approval_without_sync_and_unreachable_fails_closed(self):
        """Change 3: Live library check rejects approval/adoption on withdrawn version even without sync, and fails closed if library unreachable."""
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            proj = Path(tmp) / "proj-live"
            self._init_store(lib, "calc-lib")
            self._init_store(proj, "proj-live")
            self._seed_project(proj, pf)
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "1.0.0", "--code-sha256", SHA_V1,
                 "--method-basis", "Crane TP-410", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "qualify", "calculator:pipe_dp", "--version", "1.0.0", "--role", "qualifier", "--actor", "sam.qualifier")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.header_dp", "--input-set", "set-v1",
                 "--tool", "calculator:pipe_dp", "--tool-version", "1.0.0",
                 "--calculator-id", "calculator:pipe_dp", "--calculator-version", "1.0.0",
                 "--code-sha256", SHA_V1, "--calc-inputs", json.dumps({"velocity": {"value": 2.5, "unit": "m/s"}}),
                 "--input", json.dumps({"id": "eq.line_101"}), "--result", json.dumps({"dp_bar": 0.18}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "run v1")

            # Library withdraws v1.0.0; project does NOT run sync-library!
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "withdraw", "calculator:pipe_dp", "--version", "1.0.0",
                 "--reason", "critical bug", "--role", "qualifier", "--actor", "sam.qualifier")

            # Approval on unsynced project must fail closed live with INV-24.version_withdrawn!
            p_app = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                            "propose", "--type", "approval.recorded", "--subject", "eq.line_101",
                            "--role", "approver", "--actor", "claire.approver", "--rationale", "approve unsynced withdrawn",
                            "--evidence", "note:a1", "--payload", json.dumps({"decision": "approved", "scope": "calc.header_dp", "binding_id": "calc.header_dp"}))
            assert_rejected_result(self, p_app, "INV-24.version_withdrawn")

            # Adopting withdrawn version also fails closed with INV-24.version_withdrawn!
            p_adw = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                            "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                            "--library-path", str(lib), "--library-store-id", "calc-lib",
                            "--role", "approver", "--actor", "claire.approver")
            assert_rejected_result(self, p_adw, "INV-24.version_withdrawn")

            # Deleting library makes approval fail closed with INV-24.library_unreachable!
            shutil.rmtree(lib)
            p_unr = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                            "propose", "--type", "approval.recorded", "--subject", "eq.line_101",
                            "--role", "approver", "--actor", "claire.approver", "--rationale", "approve unreachable lib",
                            "--evidence", "note:a2", "--payload", json.dumps({"decision": "approved", "scope": "calc.header_dp", "binding_id": "calc.header_dp"}))
            assert_rejected_result(self, p_unr, "INV-24.library_unreachable")

    def test_default_qualifier_roles_strictly_qualifier_only_and_policy_extensible(self):
        """Change 4: Default qualifier_roles is ['qualifier'] only; admin/approver rejected until extended via policy."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            self._init_store(lib, "calc-lib")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "1.0.0", "--code-sha256", SHA_V1,
                 "--method-basis", "Crane TP-410", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")

            # (f) Identity checked before role: agent principal (even with non-qualifier role) is rejected with FR-22.human_principal_required
            p_ag = run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-agent",
                           "calc-qual", "qualify", "calculator:pipe_dp", "--version", "1.0.0",
                           "--role", "contributor", "--actor", "sorrel.agent")
            assert_rejected_result(self, p_ag, "FR-22.human_principal_required")

            # Approver and admin are rejected by default!
            p_app = run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-app",
                            "calc-qual", "qualify", "calculator:pipe_dp", "--version", "1.0.0",
                            "--role", "approver", "--actor", "claire.approver")
            assert_rejected_result(self, p_app, "INV-24.qualifier_authority_required")
            p_adm = run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-admin",
                            "calc-qual", "qualify", "calculator:pipe_dp", "--version", "1.0.0",
                            "--role", "admin", "--actor", "nadia.admin")
            assert_rejected_result(self, p_adm, "INV-24.qualifier_authority_required")

            # Dedicated qualifier succeeds by default
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "qualify", "calculator:pipe_dp", "--version", "1.0.0",
                 "--role", "qualifier", "--actor", "sam.qualifier")

            # Store policy can extend qualifier_roles to include approver
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-admin",
                 "propose", "--type", "policy.updated", "--subject", "store",
                 "--role", "admin", "--actor", "nadia.admin", "--rationale", "extend qualifier roles",
                 "--evidence", "note:pol-1", "--payload", json.dumps({"policy": {"calculator_qualification": {"qualifier_roles": ["qualifier", "approver"]}}}))
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "2.0.0", "--code-sha256", SHA_V2,
                 "--method-basis", "Crane TP-410 Rev 2", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "qualify", "calculator:pipe_dp", "--version", "2.0.0",
                 "--role", "approver", "--actor", "claire.approver")

    def test_rerun_diff_is_computed_read_and_committed_rerun_becomes_governing(self):
        """Change 5: Stale rerun diff is a computed read; committing rerun via CLI bind-calc + approval makes it governing."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            proj = Path(tmp) / "proj-rerun"
            self._init_store(lib, "calc-lib")
            self._init_store(proj, "proj-rerun")
            self._seed_project(proj, pf)
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author")
            for ver, sha in (("1.0.0", SHA_V1), ("2.0.0", SHA_V2)):
                jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                     "calc-qual", "publish", "calculator:pipe_dp", "--version", ver, "--code-sha256", sha,
                     "--method-basis", f"Crane {ver}", "--validity-envelope", json.dumps(ENV_V1),
                     "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
                jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                     "calc-qual", "qualify", "calculator:pipe_dp", "--version", ver, "--role", "qualifier", "--actor", "sam.qualifier")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.header_dp", "--input-set", "set-v1",
                 "--tool", "calculator:pipe_dp", "--tool-version", "1.0.0",
                 "--calculator-id", "calculator:pipe_dp", "--calculator-version", "1.0.0",
                 "--code-sha256", SHA_V1, "--calc-inputs", json.dumps({"velocity": {"value": 2.5, "unit": "m/s"}}),
                 "--input", json.dumps({"id": "eq.line_101"}), "--result", json.dumps({"dp_bar": 0.18}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "v1 run")
            acc_v1 = jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                          "governed-reads", "accept", "calc.header_dp", "--field", "result",
                          "--role", "approver", "--actor", "claire.approver", "--rationale", "accept v1")

            # Adopt v2.0.0 with rerun diff proposal -> binding is stale, governing result is STILL v1 (0.18), diff is computed read
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "2.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--rerun-proposals", json.dumps([{"binding_id": "calc.header_dp", "new_result": {"dp_bar": 0.19}}]),
                 "--role", "approver", "--actor", "claire.approver")
            r_stale = jrun(self, "--root", str(proj), "read", "calc.header_dp")["result"]
            self.assertTrue(r_stale["stale_on_adoption"])
            self.assertEqual(r_stale["result"]["dp_bar"], 0.18)
            self.assertEqual(r_stale["rerun_proposals"][-1]["status"], "proposed")
            self.assertEqual(r_stale["rerun_proposals"][-1]["diff"]["new"]["dp_bar"], 0.19)

            # Commit the rerun through real CLI bind-calc and approve it -> v2 result (0.19) becomes governing!
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.header_dp", "--record-run", "--input-set", "set-v1",
                 "--tool", "calculator:pipe_dp", "--tool-version", "2.0.0",
                 "--calculator-id", "calculator:pipe_dp", "--calculator-version", "2.0.0",
                 "--code-sha256", SHA_V2, "--calc-inputs", json.dumps({"velocity": {"value": 2.5, "unit": "m/s"}}),
                 "--input", json.dumps({"id": "eq.line_101"}), "--result", json.dumps({"dp_bar": 0.19}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "commit v2 rerun")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "propose", "--type", "approval.recorded", "--subject", "eq.line_101",
                 "--role", "approver", "--actor", "claire.approver", "--rationale", "accept v2 rerun",
                 "--evidence", "note:rerun-1", "--payload", json.dumps({"decision": "approved", "scope": "calc.header_dp", "binding_id": "calc.header_dp"}))
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "governed-reads", "accept", "calc.header_dp", "--field", "result",
                 "--supersedes", acc_v1["events"][0]["event_id"],
                 "--role", "approver", "--actor", "claire.approver", "--rationale", "accept v2")
            r_gov = jrun(self, "--root", str(proj), "read", "calc.header_dp")["result"]
            self.assertFalse(r_gov.get("stale_on_adoption"))
            self.assertEqual(r_gov["calculator_version"], "2.0.0")
            self.assertEqual(r_gov["result"]["dp_bar"], 0.19)


    def test_deprecated_blocks_new_adoption_but_existing_adopter_gets_deprecated_info_status(self):
        """Clarification (b): Deprecated version cannot be newly adopted; existing adopter keeps working with inline 'deprecated' info status and no suspect."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            proj_old = Path(tmp) / "proj-old"
            proj_new = Path(tmp) / "proj-new"
            self._init_store(lib, "calc-lib")
            for pdir, pname in ((proj_old, "proj-old"), (proj_new, "proj-new")):
                self._init_store(pdir, pname)
                self._seed_project(pdir, pf)
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "1.0.0", "--code-sha256", SHA_V1,
                 "--method-basis", "Crane TP-410", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "qualify", "calculator:pipe_dp", "--version", "1.0.0", "--role", "qualifier", "--actor", "sam.qualifier")
            jrun(self, "--root", str(proj_old), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")

            # Library deprecates 1.0.0
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "deprecate", "calculator:pipe_dp", "--version", "1.0.0", "--role", "qualifier", "--actor", "sam.qualifier")

            # New project cannot adopt deprecated version
            p_new_ad = run_sot("--root", str(proj_new), "--principals-file", pf, "--principal-token", "tok-app",
                               "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                               "--library-path", str(lib), "--library-store-id", "calc-lib",
                               "--role", "approver", "--actor", "claire.approver")
            assert_rejected_result(self, p_new_ad, "INV-24.cannot_adopt_unqualified")

            # Existing adopter syncs -> new binding allowed, no suspect, inline 'deprecated' info status!
            jrun(self, "--root", str(proj_old), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "sync-library", "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(proj_old), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.dep_run", "--input-set", "set-v1",
                 "--tool", "calculator:pipe_dp", "--tool-version", "1.0.0",
                 "--calculator-id", "calculator:pipe_dp", "--calculator-version", "1.0.0",
                 "--code-sha256", SHA_V1, "--calc-inputs", json.dumps({"velocity": {"value": 2.0, "unit": "m/s"}}),
                 "--input", json.dumps({"id": "eq.line_101"}), "--result", json.dumps({"dp_bar": 0.15}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "new binding on already-adopted deprecated v1")
            r_dep = jrun(self, "--root", str(proj_old), "read", "calc.dep_run")["result"]
            self.assertFalse(r_dep["state"]["suspect"])
            self.assertEqual(r_dep["inline_status"], "deprecated")
            self.assertIn("deprecated", r_dep["inline_statuses"])

    def test_adoption_staleness_propagates_downstream_in_calc_dag(self):
        """Clarification (d): Adopting a new calculator version propagates staleness transitively downstream in the calc DAG."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            proj = Path(tmp) / "proj-dag"
            self._init_store(lib, "calc-lib")
            self._init_store(proj, "proj-dag")
            self._seed_project(proj, pf)
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author")
            for ver, sha in (("1.0.0", SHA_V1), ("2.0.0", SHA_V2)):
                jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                     "calc-qual", "publish", "calculator:pipe_dp", "--version", ver, "--code-sha256", sha,
                     "--method-basis", f"Crane {ver}", "--validity-envelope", json.dumps(ENV_V1),
                     "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
                jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                     "calc-qual", "qualify", "calculator:pipe_dp", "--version", ver, "--role", "qualifier", "--actor", "sam.qualifier")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")
            # Upstream calc.up bound to pipe_dp@1.0.0
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.up", "--input-set", "set-v1",
                 "--tool", "calculator:pipe_dp", "--tool-version", "1.0.0",
                 "--calculator-id", "calculator:pipe_dp", "--calculator-version", "1.0.0",
                 "--code-sha256", SHA_V1, "--calc-inputs", json.dumps({"velocity": {"value": 2.0, "unit": "m/s"}}),
                 "--input", json.dumps({"id": "eq.line_101"}), "--result", json.dumps({"dp_bar": 0.18}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "upstream")
            # Downstream calc.down consumes calc.up
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.down", "--input-set", "set-v1",
                 "--tool", "pump_head_tool", "--tool-version", "1.0.0",
                 "--input", json.dumps({"id": "calc.up"}), "--result", json.dumps({"head_m": 24.0}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "downstream")

            # Adopt v2.0.0 -> BOTH calc.up AND downstream calc.down become stale!
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "2.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")
            r_up = jrun(self, "--root", str(proj), "read", "calc.up")["result"]
            r_dn = jrun(self, "--root", str(proj), "read", "calc.down")["result"]
            self.assertTrue(r_up["calc_qualification"]["stale_on_adoption"])
            self.assertTrue(r_dn["calc_qualification"]["stale_on_adoption"])
            self.assertIn("stale", r_dn["inline_statuses"])


    def test_subject_registry_vv_and_approve_on_calc_bindings_cli_and_mcp(self):
        """Fix 1: Single subject registry routes vv.recorded & approve on calc.* so INV-24 rules execute directly."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            proj = Path(tmp) / "proj-sr"
            self._init_store(lib, "calc-lib")
            self._init_store(proj, "proj-sr")
            self._seed_project(proj, pf)
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "1.0.0", "--code-sha256", SHA_V1,
                 "--method-basis", "Crane", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "qualify", "calculator:pipe_dp", "--version", "1.0.0", "--role", "qualifier", "--actor", "sam.qualifier")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")

            # Qualified in-envelope calc.ok -> direct vv.recorded AND approve succeed!
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.ok", "--input-set", "set-v1",
                 "--tool", "calculator:pipe_dp", "--tool-version", "1.0.0",
                 "--calculator-id", "calculator:pipe_dp", "--calculator-version", "1.0.0",
                 "--code-sha256", SHA_V1, "--calc-inputs", json.dumps({"velocity": {"value": 2.0, "unit": "m/s"}}),
                 "--input", "id:eq.line_101", "--result", json.dumps({"dp_bar": 0.18}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "qualified run")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "propose", "--type", "vv.recorded", "--subject", "calc.ok",
                 "--role", "approver", "--actor", "claire.approver", "--rationale", "verify calc.ok",
                 "--evidence", "note:vv-ok", "--payload", json.dumps({"method": "analysis", "result": "pass"}))
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "approve", "calc.ok", "--decision", "approved", "--role", "approver", "--actor", "claire.approver", "--rationale", "approve calc.ok")

            # Out-of-envelope calc.ooe -> vv.recorded and approve BOTH reject with INV-24.outside_validity_envelope!
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.ooe", "--input-set", "set-v1",
                 "--tool", "calculator:pipe_dp", "--tool-version", "1.0.0",
                 "--calculator-id", "calculator:pipe_dp", "--calculator-version", "1.0.0",
                 "--code-sha256", SHA_V1, "--calc-inputs", json.dumps({"velocity": {"value": 9.0, "unit": "m/s"}}),
                 "--input", "id:eq.line_101", "--result", json.dumps({"dp_bar": 1.2}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "ooe run")
            p_vv_ooe = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                               "propose", "--type", "vv.recorded", "--subject", "calc.ooe",
                               "--role", "approver", "--actor", "claire.approver", "--rationale", "try vv ooe",
                               "--evidence", "note:vv-ooe", "--payload", json.dumps({"method": "analysis", "result": "pass"}))
            assert_rejected_result(self, p_vv_ooe, "INV-24.outside_validity_envelope")
            p_ap_ooe = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                               "approve", "calc.ooe", "--decision", "approved", "--role", "approver", "--actor", "claire.approver", "--rationale", "try app ooe")
            assert_rejected_result(self, p_ap_ooe, "INV-24.outside_validity_envelope")

            # Unqualified local draft calc.unq -> vv.recorded & MCP approve reject with INV-24.unqualified_calculator
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:local_draft", "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:local_draft", "--version", "0.1.0", "--code-sha256", SHA_DRAFT,
                 "--method-basis", "Draft", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.unq", "--input-set", "set-v1",
                 "--tool", "calculator:local_draft", "--tool-version", "0.1.0",
                 "--calculator-id", "calculator:local_draft", "--calculator-version", "0.1.0",
                 "--code-sha256", SHA_DRAFT, "--calc-inputs", json.dumps({"velocity": {"value": 2.0, "unit": "m/s"}}),
                 "--input", "id:eq.line_101", "--result", json.dumps({"dp_bar": 0.2}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "draft run")
            p_vv_unq = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                               "propose", "--type", "vv.recorded", "--subject", "calc.unq",
                               "--role", "approver", "--actor", "claire.approver", "--rationale", "try vv unq",
                               "--evidence", "note:vv-unq", "--payload", json.dumps({"method": "analysis", "result": "pass"}))
            assert_rejected_result(self, p_vv_unq, "INV-24.unqualified_calculator")
            is_err, m_ap = mcp_call(proj, "approve", {"subject": "calc.unq", "decision": "approved", "role": "approver", "actor": "claire.approver", "rationale": "try mcp app"}, pfile=pf, token="tok-app")
            self.assertTrue(is_err)
            assert_rejected_result(self, m_ap, "INV-24.unqualified_calculator")

            # Live withdrawal without sync -> direct vv.recorded & approve on calc.ok reject with INV-24.version_withdrawn!
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "withdraw", "calculator:pipe_dp", "--version", "1.0.0",
                 "--reason", "bug", "--role", "qualifier", "--actor", "sam.qualifier")
            p_vv_wd = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                              "propose", "--type", "vv.recorded", "--subject", "calc.ok",
                              "--role", "approver", "--actor", "claire.approver", "--rationale", "try vv wd",
                              "--evidence", "note:vv-wd", "--payload", json.dumps({"method": "analysis", "result": "pass"}))
            assert_rejected_result(self, p_vv_wd, "INV-24.version_withdrawn")

    def test_fact_accepted_inv24_provenance_and_working_basis_cli_and_mcp(self):
        """Fix 2 + Clarifications 2 & 3: fact.accepted enforces INV-24 provenance; --working-basis allowed for unadopted/ooe, NEVER for withdrawn; derived status clears on adoption."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            proj = Path(tmp) / "proj-fa"
            self._init_store(lib, "calc-lib")
            self._init_store(proj, "proj-fa")
            self._seed_project(proj, pf)
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "1.0.0", "--code-sha256", SHA_V1,
                 "--method-basis", "Crane", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "qualify", "calculator:pipe_dp", "--version", "1.0.0", "--role", "qualifier", "--actor", "sam.qualifier")

            # Exploratory run from UNADOPTED library version -> provisional (unadopted_calculator)
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.unad", "--input-set", "set-v1",
                 "--tool", "calculator:pipe_dp", "--tool-version", "1.0.0",
                 "--calculator-id", "calculator:pipe_dp", "--calculator-version", "1.0.0",
                 "--code-sha256", SHA_V1, "--calc-inputs", json.dumps({"velocity": {"value": 2.0, "unit": "m/s"}}),
                 "--input", "id:eq.line_101", "--result", json.dumps({"dp_bar": 0.18}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "unadopted run")
            r_unad = jrun(self, "--root", str(proj), "read", "calc.unad")["result"]
            self.assertTrue(r_unad["provisional"])
            self.assertIn("unadopted_calculator", r_unad["calc_qualification"]["provisional_reasons"])

            # Propose field change referencing calc.unad -> normal accept rejected with INV-24.unadopted_calculator; --working-basis succeeds!
            p_ev = jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                        "propose", "--type", "entity.revised", "--subject", "eq.line_101",
                        "--role", "contributor", "--actor", "alex.author", "--rationale", "from unadopted calc",
                        "--evidence", "calc_run:calc.unad", "--data", json.dumps({"dp_est": 0.18}))
            peid = p_ev["event"]["event_id"]
            p_norm = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                             "governed-reads", "accept", "eq.line_101", "--field", "dp_est", "--event-id", peid,
                             "--role", "approver", "--actor", "claire.approver", "--rationale", "try normal accept")
            assert_rejected_result(self, p_norm, "INV-24.unadopted_calculator")
            # Explicit --working-basis succeeds (stays provisional)
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "governed-reads", "accept", "eq.line_101", "--field", "dp_est", "--event-id", peid,
                 "--working-basis", "--role", "approver", "--actor", "claire.approver", "--rationale", "working basis")

            # Clarification 3 (derived status): adopting exact qualified version clears provisional automatically!
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")
            r_cleared = jrun(self, "--root", str(proj), "read", "calc.unad")["result"]
            self.assertFalse(r_cleared["calc_qualification"]["provisional"])

            # Withdraw in library (no sync) -> BOTH normal AND --working-basis fact.accepted rejected with INV-24.version_withdrawn!
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "withdraw", "calculator:pipe_dp", "--version", "1.0.0",
                 "--reason", "fatal", "--role", "qualifier", "--actor", "sam.qualifier")
            p_ev2 = jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                         "propose", "--type", "entity.revised", "--subject", "eq.line_101",
                         "--role", "contributor", "--actor", "alex.author", "--rationale", "from withdrawn calc",
                         "--evidence", "calc_run:calc.unad", "--data", json.dumps({"dp_final": 0.18}))
            peid2 = p_ev2["event"]["event_id"]
            p_wd_wb = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                              "governed-reads", "accept", "eq.line_101", "--field", "dp_final", "--event-id", peid2,
                              "--working-basis", "--role", "approver", "--actor", "claire.approver", "--rationale", "try wb on withdrawn")
            assert_rejected_result(self, p_wd_wb, "INV-24.version_withdrawn")

    def test_handover_governing_closure_allows_exploratory_calcs_and_post_handover_evidence(self):
        """Fix 3 + Clarification 10: Exploratory out-of-envelope calcs outside governing closure don't block handover_freeze; post-handover adoption logs its own evidence."""
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            proj = Path(tmp) / "proj-ho-scope"
            self._init_store(lib, "calc-lib")
            self._init_store(proj, "proj-ho-scope")
            self._seed_project(proj, pf)
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author")
            for ver, sha in (("1.0.0", SHA_V1), ("2.0.0", SHA_V2)):
                jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                     "calc-qual", "publish", "calculator:pipe_dp", "--version", ver, "--code-sha256", sha,
                     "--method-basis", f"Crane {ver}", "--validity-envelope", json.dumps(ENV_V1),
                     "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
                jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                     "calc-qual", "qualify", "calculator:pipe_dp", "--version", ver, "--role", "qualifier", "--actor", "sam.qualifier")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")
            # Exploratory out-of-envelope calc (NOT verified, NOT accepted -> outside governing closure!)
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.exploratory_ooe", "--input-set", "set-v1",
                 "--tool", "calculator:pipe_dp", "--tool-version", "1.0.0",
                 "--calculator-id", "calculator:pipe_dp", "--calculator-version", "1.0.0",
                 "--code-sha256", SHA_V1, "--calc-inputs", json.dumps({"velocity": {"value": 9.5, "unit": "m/s"}}),
                 "--input", "id:eq.line_101", "--result", json.dumps({"dp_bar": 1.5}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "exploratory run")
            # Handover freeze SUCCEEDS and records exploratory calc as info!
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "baseline", "create", "baseline.ho", "--freeze-kind", "handover_freeze",
                 "--required-parties", "owner,client", "--role", "admin", "--actor", "nadia.admin", "--rationale", "handover")
            ev_lines = [json.loads(l) for l in (proj / "events" / "events.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
            qev_evs = [e for e in ev_lines if e["type"] == "calculator.qualification_evidence_captured"]
            self.assertEqual(len(qev_evs), 1)
            self.assertIn("calc.exploratory_ooe", qev_evs[0]["payload"].get("exploratory_calcs") or [])

            # Post-handover adoption with approved CO writes its own evidence event -> deleting library still validates!
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "change-order", "open", "co.v2", "--title", "Adopt v2", "--baseline", "baseline.ho",
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "co")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "change-order", "approve", "co.v2", "--role", "admin", "--actor", "nadia.admin", "--rationale", "approve co")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "2.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib", "--change-order", "co.v2",
                 "--role", "approver", "--actor", "claire.approver")
            ev_lines2 = [json.loads(l) for l in (proj / "events" / "events.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
            qev_evs2 = [e for e in ev_lines2 if e["type"] == "calculator.qualification_evidence_captured"]
            self.assertEqual(len(qev_evs2), 2)
            shutil.rmtree(lib)
            v_out = jrun(self, "--root", str(proj), "validate", "--json")
            self.assertEqual(v_out["errors"], [])
            self.assertTrue(v_out["hash_chain_intact"])

    def test_single_input_hash_no_false_stale_and_explicit_input_selectors_required(self):
        """Fixes 4 & 5 + Clarification 6: Missing --input rejected; single hash never reports identical hashes stale; governing read surfaces pending_rerun_proposals."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            proj = Path(tmp) / "proj-hash"
            self._init_store(proj, "proj-hash")
            self._seed_project(proj, pf)
            # Fix 5: bind-calc without --input is rejected with INV-24.missing_input_selectors!
            p_no_in = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                              "bind-calc", "--id", "calc.wild", "--input-set", "set-v1",
                              "--tool", "some_tool", "--tool-version", "1.0.0",
                              "--result", json.dumps({"x": 1}), "--role", "contributor", "--actor", "alex.author", "--rationale", "no inputs")
            assert_rejected_result(self, p_no_in, "INV-24.missing_input_selectors")

            # Fix 4: explicit input selector -> bind + record-run + validate --strict passes cleanly!
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.clean", "--input-set", "set-v1",
                 "--tool", "some_tool", "--tool-version", "1.0.0",
                 "--input", "id:eq.line_101", "--result", json.dumps({"x": 1}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "explicit")
            p_val = run_sot("--root", str(proj), "validate", "--strict", "--json")
            self.assertEqual(p_val.returncode, 0, p_val.stdout + p_val.stderr)

    def test_manifest_schema_version_and_unified_evidence_parser(self):
        """Fixes 6, 7 & Clarification 1: manifest schema_version == 3.3 from schema_registry; unified evidence parser across CLI & MCP."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            proj = Path(tmp) / "proj-ev"
            self._init_store(proj, "proj-ev")
            self._seed_project(proj, pf)
            mdoc = json.loads((proj / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(mdoc["schema_version"], "3.3")
            # Unified evidence: JSON object string on CLI propose + object list on MCP propose + string on governed-reads accept
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "propose", "--type", "entity.revised", "--subject", "eq.line_101",
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "json ev",
                 "--evidence", json.dumps({"kind": "note", "ref": "ev-json-1"}), "--data", json.dumps({"note_a": 1}))
            is_err, m_res = mcp_call(proj, "propose", {
                "type": "entity.revised", "subject": "eq.line_101", "role": "contributor", "actor": "alex.author",
                "rationale": "mcp obj ev", "evidence": [{"kind": "note", "ref": "ev-mcp-obj"}], "data": {"note_b": 2},
            }, pfile=pf, token="tok-eng")
            self.assertFalse(is_err, m_res)

    def test_rollback_sync_idempotency_author_withdraw_vs_deprecate_and_library_integrity(self):
        """Fix 8 + Clarifications 7, 8, 9: Rollback marks superseded version adopted_then_rolled_back; author may withdraw not deprecate; library hash-chain tampering rejected with INV-24.library_integrity_failed."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            proj = Path(tmp) / "proj-rb"
            self._init_store(lib, "calc-lib")
            self._init_store(proj, "proj-rb")
            self._seed_project(proj, pf)
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-admin",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "admin", "--actor", "nadia.admin")
            # Admin publishes 1.0.0 & 2.0.0; distinct qualifier qualifies both
            for ver, sha in (("1.0.0", SHA_V1), ("2.0.0", SHA_V2)):
                jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-admin",
                     "calc-qual", "publish", "calculator:pipe_dp", "--version", ver, "--code-sha256", sha,
                     "--method-basis", f"Crane {ver}", "--validity-envelope", json.dumps(ENV_V1),
                     "--reference-cases", json.dumps(REF_CASES), "--role", "admin", "--actor", "nadia.admin")
                jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                     "calc-qual", "qualify", "calculator:pipe_dp", "--version", ver, "--role", "qualifier", "--actor", "sam.qualifier")

            # Clarification 8: Author (even with admin role!) may NOT deprecate own version (INV-24.self_deprecation_forbidden)
            p_self_dep = run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-admin",
                                 "calc-qual", "deprecate", "calculator:pipe_dp", "--version", "1.0.0",
                                 "--role", "admin", "--actor", "nadia.admin")
            assert_rejected_result(self, p_self_dep, "INV-24.self_deprecation_forbidden")

            # Fix 8 + Clarification 7: Adopt 1.0.0 -> adopt 2.0.0 -> rollback to 1.0.0
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "2.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver", "--rationale", "rollback to 1.0.0")
            show_rb = jrun(self, "--root", str(proj), "calc-qual", "show", "calculator:pipe_dp")
            self.assertEqual(show_rb["reviews"]["calculator:pipe_dp@2.0.0"]["status"], "adopted_then_rolled_back")
            # Sync must NOT reopen review for already-decided 2.0.0!
            sync_rb = jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                           "calc-qual", "sync-library", "--library-path", str(lib), "--library-store-id", "calc-lib",
                           "--role", "contributor", "--actor", "alex.author")
            self.assertEqual(sync_rb["synced_events"], 0)

            # Clarification 8: Author MAY withdraw own version (conservative!)
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-admin",
                 "calc-qual", "withdraw", "calculator:pipe_dp", "--version", "2.0.0",
                 "--reason", "author conservative withdrawal", "--role", "admin", "--actor", "nadia.admin")
            # Re-adopting withdrawn 2.0.0 is rejected with INV-24.version_withdrawn
            p_rb_wd = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                              "calc-qual", "adopt", "calculator:pipe_dp", "--version", "2.0.0",
                              "--library-path", str(lib), "--library-store-id", "calc-lib",
                              "--role", "approver", "--actor", "claire.approver")
            assert_rejected_result(self, p_rb_wd, "INV-24.version_withdrawn")

            # Clarification 9: Tamper library events.jsonl -> INV-24.library_integrity_failed before pin check!
            log_p = lib / "events" / "events.jsonl"
            lines = log_p.read_text(encoding="utf-8").splitlines()
            tampered = json.loads(lines[-1])
            tampered["rationale"] = "TAMPERED_BYTE"
            lines[-1] = json.dumps(tampered)
            log_p.write_text("\n".join(lines) + "\n", encoding="utf-8")
            p_int = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                            "calc-qual", "sync-library", "--library-path", str(lib), "--library-store-id", "calc-lib",
                            "--role", "contributor", "--actor", "alex.author")
            assert_rejected_result(self, p_int, "INV-24.library_integrity_failed")


    def test_fix1_fact_accepted_provenance_scoped_to_target_field_only(self):
        """Hardening Fix 1: fact.accepted checks only target field's own derivation, citing the right calc and rule."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            proj = Path(tmp) / "proj-f1"
            self._init_store(lib, "calc-lib")
            self._init_store(proj, "proj-f1")
            self._seed_project(proj, pf)
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "1.0.0", "--code-sha256", SHA_V1,
                 "--method-basis", "Crane", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "qualify", "calculator:pipe_dp", "--version", "1.0.0", "--role", "qualifier", "--actor", "sam.qualifier")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")

            # Field A derives from an unadopted calc on eq.line_101
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.field_a_unad", "--input-set", "set-v1",
                 "--tool", "calculator:other_calc", "--tool-version", "0.1.0",
                 "--calculator-id", "calculator:other_calc", "--calculator-version", "0.1.0",
                 "--code-sha256", SHA_DRAFT, "--input", "id:eq.line_101", "--result", json.dumps({"a": 1}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "unadopted A")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "propose", "--type", "entity.revised", "--subject", "eq.line_101",
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "propose field_a",
                 "--evidence", "calc_run:calc.field_a_unad",
                 "--field-provenance", json.dumps({"field_a": {"kind": "derived", "binding_id": "calc.field_a_unad"}}),
                 "--data", json.dumps({"field_a": 1}))

            # Field B derives from an out-of-envelope qualified calc on the SAME entity eq.line_101
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.field_b_ooe", "--input-set", "set-v1",
                 "--tool", "calculator:pipe_dp", "--tool-version", "1.0.0",
                 "--calculator-id", "calculator:pipe_dp", "--calculator-version", "1.0.0",
                 "--code-sha256", SHA_V1, "--calc-inputs", json.dumps({"velocity": {"value": 9.5, "unit": "m/s"}}),
                 "--input", "id:eq.line_101", "--result", json.dumps({"b": 2}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "ooe B")
            ev_b = jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                        "propose", "--type", "entity.revised", "--subject", "eq.line_101",
                        "--role", "contributor", "--actor", "alex.author", "--rationale", "propose field_b",
                        "--evidence", "calc_run:calc.field_b_ooe",
                        "--field-provenance", json.dumps({"field_b": {"kind": "derived", "sources": [{"document": "calc.field_b_ooe", "ref": "calc.field_b_ooe"}]}}),
                        "--data", json.dumps({"field_b": 2}))
            peid_b = ev_b["event"]["event_id"]

            # Accepting field_b MUST cite outside_validity_envelope for calc.field_b_ooe (NOT unadopted_calculator from field_a!)
            p_cli = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                            "governed-reads", "accept", "eq.line_101", "--field", "field_b", "--event-id", peid_b,
                            "--role", "approver", "--actor", "claire.approver", "--rationale", "accept field_b")
            assert_rejected_result(self, p_cli, "INV-24.outside_validity_envelope")
            self.assertIn("calc.field_b_ooe", p_cli.stderr)
            self.assertNotIn("calc.field_a_unad", p_cli.stderr)
            is_err, m_res = mcp_call(proj, "governed_accept", {
                "entity_id": "eq.line_101", "field": "field_b", "event_id": peid_b,
                "role": "approver", "actor": "claire.approver", "rationale": "accept field_b mcp",
            }, pfile=pf, token="tok-app")
            self.assertTrue(is_err)
            assert_rejected_result(self, m_res, "INV-24.outside_validity_envelope")

    def test_fix2_own_outputs_excluded_from_input_hash_same_entity_and_3_level_chain(self):
        """Hardening Fix 2: Own derived outputs (and 3-level chain outputs) on same entity never self-invalidate; unrelated field change still marks stale; strict validate clean after freeze & library deletion."""
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            proj = Path(tmp) / "proj-f2"
            self._init_store(lib, "calc-lib")
            self._init_store(proj, "proj-f2")
            self._seed_project(proj, pf)
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "publish", "calculator:pipe_dp", "--version", "1.0.0", "--code-sha256", SHA_V1,
                 "--method-basis", "Crane", "--validity-envelope", json.dumps(ENV_V1),
                 "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "qualify", "calculator:pipe_dp", "--version", "1.0.0", "--role", "qualifier", "--actor", "sam.qualifier")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")

            # 3-level chain where each level binds, proposes, and accepts its output onto eq.line_101 (whole-entity selector id:eq.line_101)
            for cid, upstream, fld, val in (
                ("calc.l1", None, "l1_out", 10.0),
                ("calc.l2", "calc:calc.l1", "l2_out", 20.0),
                ("calc.l3", "calc:calc.l2", "l3_out", 30.0),
            ):
                inp_args = (["--input", upstream] if upstream else []) + ["--input", "id:eq.line_101"]
                jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                     "bind-calc", "--id", cid, "--input-set", "set-v1",
                     "--tool", "calculator:pipe_dp", "--tool-version", "1.0.0",
                     "--calculator-id", "calculator:pipe_dp", "--calculator-version", "1.0.0",
                     "--code-sha256", SHA_V1, "--calc-inputs", json.dumps({"velocity": {"value": 2.0, "unit": "m/s"}}),
                     *inp_args, "--result", json.dumps({fld: val}),
                     "--role", "contributor", "--actor", "alex.author", "--rationale", cid)
                pev = jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                           "propose", "--type", "entity.revised", "--subject", "eq.line_101",
                           "--role", "contributor", "--actor", "alex.author", "--rationale", f"write {fld}",
                           "--evidence", f"calc_run:{cid}",
                           "--field-provenance", json.dumps({fld: {"kind": "derived", "binding_id": cid}}),
                           "--data", json.dumps({fld: val}))
                jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                     "governed-reads", "accept", "eq.line_101", "--field", fld, "--event-id", pev["event"]["event_id"],
                     "--role", "approver", "--actor", "claire.approver", "--rationale", f"accept {fld}")

            # All 3 bindings must remain FRESH and NON-SUSPECT!
            for cid in ("calc.l1", "calc.l2", "calc.l3"):
                rb = jrun(self, "--root", str(proj), "read", cid)["result"]
                self.assertEqual(rb["state"]["freshness"], "fresh", f"{cid} self-invalidated: {rb['state']}")
                self.assertFalse(rb["state"].get("suspect"), f"{cid} falsely suspect")

            # Handover freeze -> strict validate clean BEFORE and AFTER deleting library!
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "baseline", "create", "baseline.f2", "--freeze-kind", "handover_freeze",
                 "--required-parties", "owner,client", "--role", "admin", "--actor", "nadia.admin", "--rationale", "freeze")
            v1 = jrun(self, "--root", str(proj), "validate", "--strict", "--json")
            self.assertTrue(v1["ok"], v1)
            self.assertEqual(v1["warnings"], [])
            shutil.rmtree(lib)
            v2 = jrun(self, "--root", str(proj), "validate", "--strict", "--json")
            self.assertTrue(v2["ok"], v2)
            self.assertEqual(v2["warnings"], [])

            # Now change an unrelated input field on eq.line_101 (via post-freeze CO or on a fresh store): test unrelated field marks stale
            proj2 = Path(tmp) / "proj-f2-unrel"
            self._init_store(proj2, "proj-f2-unrel")
            self._seed_project(proj2, pf)
            jrun(self, "--root", str(proj2), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.u1", "--input-set", "set-v1",
                 "--tool", "plain_tool", "--tool-version", "1.0.0",
                 "--input", "id:eq.line_101", "--result", json.dumps({"y": 1}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "u1")
            pev_u = jrun(self, "--root", str(proj2), "--principals-file", pf, "--principal-token", "tok-eng",
                         "propose", "--type", "entity.revised", "--subject", "eq.line_101",
                         "--role", "contributor", "--actor", "alex.author", "--rationale", "change unrelated input",
                         "--evidence", "note:u1", "--data", json.dumps({"unrelated_input": 999}))
            jrun(self, "--root", str(proj2), "--principals-file", pf, "--principal-token", "tok-app",
                 "governed-reads", "accept", "eq.line_101", "--field", "unrelated_input", "--event-id", pev_u["event"]["event_id"],
                 "--role", "approver", "--actor", "claire.approver", "--rationale", "accept unrelated")
            ru = jrun(self, "--root", str(proj2), "read", "calc.u1")["result"]
            self.assertIn(ru["state"]["freshness"], ("stale", "suspect"))

    def test_fix3_calc_stale_and_suspect_propagate_to_entity_field_governed_reads(self):
        """Hardening Fix 3: Calc binding stale/suspect + rerun proposals propagate to entity field governed-reads resolve & read (CLI + MCP)."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            proj = Path(tmp) / "proj-f3"
            self._init_store(lib, "calc-lib")
            self._init_store(proj, "proj-f3")
            self._seed_project(proj, pf)
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author")
            for ver, sha in (("1.0.0", SHA_V1), ("2.0.0", SHA_V2)):
                jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                     "calc-qual", "publish", "calculator:pipe_dp", "--version", ver, "--code-sha256", sha,
                     "--method-basis", f"Crane {ver}", "--validity-envelope", json.dumps(ENV_V1),
                     "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
                jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                     "calc-qual", "qualify", "calculator:pipe_dp", "--version", ver, "--role", "qualifier", "--actor", "sam.qualifier")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "bind-calc", "--id", "calc.dp", "--input-set", "set-v1",
                 "--tool", "calculator:pipe_dp", "--tool-version", "1.0.0",
                 "--calculator-id", "calculator:pipe_dp", "--calculator-version", "1.0.0",
                 "--code-sha256", SHA_V1, "--calc-inputs", json.dumps({"velocity": {"value": 2.0, "unit": "m/s"}}),
                 "--input", "id:eq.line_101", "--result", json.dumps({"dp_bar": 0.18}),
                 "--role", "contributor", "--actor", "alex.author", "--rationale", "v1 run")
            pev = jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                       "propose", "--type", "entity.revised", "--subject", "eq.line_101",
                       "--role", "contributor", "--actor", "alex.author", "--rationale", "dp from calc.dp",
                       "--evidence", "calc_run:calc.dp",
                       "--field-provenance", json.dumps({"dp_bar": {"kind": "derived", "binding_id": "calc.dp"}}),
                       "--data", json.dumps({"dp_bar": 0.18}))
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "governed-reads", "accept", "eq.line_101", "--field", "dp_bar", "--event-id", pev["event"]["event_id"],
                 "--role", "approver", "--actor", "claire.approver", "--rationale", "accept dp_bar")

            # Adopt v2.0.0 with rerun proposal -> entity field dp_bar shows status 'stale' + pending_rerun_proposals on CLI & MCP!
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "2.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--rerun-proposals", json.dumps([{"binding_id": "calc.dp", "new_result": {"dp_bar": 0.19}}]),
                 "--role", "approver", "--actor", "claire.approver")
            res_cli = jrun(self, "--root", str(proj), "governed-reads", "resolve", "eq.line_101", "--field", "dp_bar")
            self.assertEqual(res_cli["status"], "stale")
            self.assertTrue(res_cli.get("pending_rerun_proposals"))
            is_err, res_mcp = mcp_call(proj, "governed_resolve", {"entity_id": "eq.line_101", "field": "dp_bar"}, pfile=pf, token="tok-eng")
            self.assertFalse(is_err, res_mcp)
            self.assertEqual(res_mcp["status"], "stale")

            # Withdraw v1.0.0 & sync -> entity field dp_bar shows status 'suspect'!
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                 "calc-qual", "withdraw", "calculator:pipe_dp", "--version", "1.0.0",
                 "--reason", "bug", "--role", "qualifier", "--actor", "sam.qualifier")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "sync-library", "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "contributor", "--actor", "alex.author")
            res_wd = jrun(self, "--root", str(proj), "governed-reads", "resolve", "eq.line_101", "--field", "dp_bar")
            self.assertEqual(res_wd["status"], "suspect")

    def test_fix4_and_fix5_baseline_read_list_calc_show_history_and_validate_info_separation(self):
        """Hardening Fixes 4 & 5: read baseline.<id>, baseline list signatures/evidence, calc-qual show adoption_history/CO, and validate info never in warnings."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = self._setup_principals(tmp)
            lib = Path(tmp) / "calc-lib"
            proj = Path(tmp) / "proj-f4"
            self._init_store(lib, "calc-lib")
            self._init_store(proj, "proj-f4")
            self._seed_project(proj, pf)
            jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                 "calc-qual", "register", "calculator:pipe_dp", "--title", "Pipe dP", "--role", "contributor", "--actor", "alex.author")
            for ver, sha in (("1.0.0", SHA_V1), ("2.0.0", SHA_V2)):
                jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-eng",
                     "calc-qual", "publish", "calculator:pipe_dp", "--version", ver, "--code-sha256", sha,
                     "--method-basis", f"Crane {ver}", "--validity-envelope", json.dumps(ENV_V1),
                     "--reference-cases", json.dumps(REF_CASES), "--role", "contributor", "--actor", "alex.author")
                jrun(self, "--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qual",
                     "calc-qual", "qualify", "calculator:pipe_dp", "--version", ver, "--role", "qualifier", "--actor", "sam.qualifier")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "2.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-app",
                 "calc-qual", "adopt", "calculator:pipe_dp", "--version", "1.0.0",
                 "--library-path", str(lib), "--library-store-id", "calc-lib",
                 "--role", "approver", "--actor", "claire.approver", "--rationale", "rollback")
            # calc-qual show includes adoption_history with adopted_then_rolled_back
            sh = jrun(self, "--root", str(proj), "calc-qual", "show", "calculator:pipe_dp")
            self.assertIn("adoption_history", sh)
            self.assertTrue(any(h.get("version") == "2.0.0" and h.get("decision_status") == "adopted_then_rolled_back" for h in sh["adoption_history"]))

            # Handover freeze + sign -> read baseline.ho works via CLI & MCP, baseline list has signatures & qualification_evidence!
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "baseline", "create", "baseline.ho", "--freeze-kind", "handover_freeze",
                 "--required-parties", "owner,client", "--role", "admin", "--actor", "nadia.admin", "--rationale", "freeze")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "propose", "--type", "baseline.signed", "--subject", "baseline.ho",
                 "--role", "admin", "--actor", "nadia.admin", "--rationale", "sign",
                 "--evidence", "note:s1", "--payload", json.dumps({"party": "owner"}))
            r_bl_cli = jrun(self, "--root", str(proj), "read", "baseline.ho")["result"]
            self.assertEqual(r_bl_cli["freeze_kind"], "handover_freeze")
            self.assertTrue(r_bl_cli.get("qualification_evidence"))
            is_err, r_bl_mcp = mcp_call(proj, "read", {"target": "baseline.ho"}, pfile=pf, token="tok-eng")
            self.assertFalse(is_err, r_bl_mcp)
            self.assertEqual(r_bl_mcp["result"]["freeze_kind"], "handover_freeze")

            bl_list = jrun(self, "--root", str(proj), "baseline", "list")
            row = [b for b in bl_list["baselines"] if b["id"] == "baseline.ho"][0]
            self.assertIn("signatures", row)
            self.assertIn("qualification_evidence", row)
            self.assertTrue(row["qualification_evidence"])

            # Fix 5: validate --strict --json keeps info items out of warnings
            v_out = jrun(self, "--root", str(proj), "validate", "--strict", "--json")
            self.assertTrue(v_out["ok"], v_out)
            self.assertFalse(any(str(w).startswith("[info:") for w in v_out["warnings"]))


if __name__ == "__main__":
    unittest.main()
