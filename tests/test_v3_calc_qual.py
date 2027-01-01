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


if __name__ == "__main__":
    unittest.main()
