"""Contract tests for Blind Run 4 (Alderbrook) structural fixes (v3/multi-case)."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOT = str(ROOT / "sot.py")
sys.path.insert(0, str(ROOT))
from tests.rejection_helpers import assertRejected, assert_rejected_result


def run_sot(*args, cwd=None):
    return subprocess.run(
        [sys.executable, SOT, *args],
        cwd=cwd or str(ROOT),
        text=True,
        capture_output=True,
    )


def jrun(tc, *args):
    p = run_sot(*args)
    tc.assertEqual(p.returncode, 0, f"CLI failed: {args}\nSTDOUT: {p.stdout}\nSTDERR: {p.stderr}")
    return json.loads(p.stdout)


def mcp_call(root, tool_name, arguments, *, pfile=None, token=None):
    cmd = [sys.executable, SOT, "--root", str(root)]
    if pfile:
        cmd += ["--principals-file", str(pfile)]
    if token:
        cmd += ["--principal-token", str(token)]
    cmd += ["mcp"]
    req = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool_name, "arguments": arguments}}
    p = subprocess.run(cmd, input=json.dumps(req) + "\n", text=True, capture_output=True, cwd=str(ROOT))
    if not p.stdout.strip():
        return True, {"error": p.stderr.strip(), "returncode": p.returncode}
    resp = json.loads(p.stdout.strip().splitlines()[-1])
    if "error" in resp:
        return True, resp["error"]
    res = resp.get("result") or {}
    txt = ((res.get("content") or [{}])[0]).get("text", "")
    try:
        parsed = json.loads(txt)
    except Exception:
        parsed = {"text": txt}
    return bool(res.get("isError")), parsed


def write_principals(tmp_dir):
    pf = Path(tmp_dir) / "principals.json"
    pf.write_text(json.dumps({
        "tok-admin": {"actor": "claire.admin", "principal_type": "human", "role": "admin", "roles": ["admin", "approver", "reviewer", "qualifier", "contributor"]},
        "tok-hcheck": {"actor": "helen.checker", "principal_type": "human", "role": "reviewer", "roles": ["reviewer", "approver"]},
        "tok-alder": {"actor": "alder", "principal_type": "agent", "role": "contributor", "roles": ["contributor"]},
        "tok-crane": {"actor": "crane", "principal_type": "agent", "role": "reviewer", "roles": ["reviewer", "contributor"]},
        "tok-bison": {"actor": "bison", "principal_type": "agent", "role": "approver", "roles": ["approver", "reviewer", "contributor"]},
    }), encoding="utf-8")
    return str(pf)


def init_v3_store(tc, store_dir, pf, *, with_cases=True):
    p_init = run_sot("init", str(store_dir), "--name", "run4-test", "--v3")
    tc.assertEqual(p_init.returncode, 0, p_init.stderr)
    jrun(tc, "--root", str(store_dir), "--principals-file", pf, "--principal-token", "tok-admin",
         "propose", "--type", "store.governance_enabled", "--subject", "store",
         "--role", "admin", "--actor", "claire.admin", "--rationale", "enable governance",
         "--payload", json.dumps({"mode": "enforce"}))
    jrun(tc, "--root", str(store_dir), "--principals-file", pf, "--principal-token", "tok-admin",
         "governed-reads", "migrate", "--apply", "--role", "admin", "--actor", "claire.admin", "--rationale", "enable gr")
    jrun(tc, "--root", str(store_dir), "--principals-file", pf, "--principal-token", "tok-admin",
         "calc-qual", "migrate", "--apply", "--role", "admin", "--actor", "claire.admin", "--rationale", "enable cq")
    if with_cases:
        jrun(tc, "--root", str(store_dir), "--principals-file", pf, "--principal-token", "tok-admin",
             "store", "enable-experimental", "--feature", "multicase", "--role", "admin", "--actor", "claire.admin", "--rationale", "opt in")
        jrun(tc, "--root", str(store_dir), "--principals-file", pf, "--principal-token", "tok-admin",
             "cases", "migrate", "--apply", "--role", "admin", "--actor", "claire.admin", "--rationale", "enable cases")


def write_calc_script(store_dir, name, code):
    cdir = Path(store_dir) / "calcs"
    cdir.mkdir(parents=True, exist_ok=True)
    sp = cdir / f"{name}.py"
    sp.write_text(code, encoding="utf-8")
    return str(sp), hashlib.sha256(code.encode("utf-8")).hexdigest()


class TestV34Run4StructuralFixes(unittest.TestCase):

    def test_1_envelope_acceptance_bound_to_case_set_membership_hash(self):
        """[SECURITY] Retiring or adding a case invalidates earlier envelope runs via membership_hash until rerun."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = write_principals(tmp)
            proj = Path(tmp) / "proj"
            init_v3_store(self, proj, pf, with_cases=True)

            calc_code = (
                "import json, sys\n"
                "inp = json.load(sys.stdin)\n"
                "v = list(inp['inputs'].values())[0]['data']['rate']\n"
                "print(json.dumps({'nh3_rate': {'value': float(v), 'unit': 'kg/h'}}))\n"
            )
            _, csha = write_calc_script(proj, "nh3_rate", calc_code)

            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "calc-qual", "register", "calculator:nh3_rate", "--title", "NH3 Rate", "--role", "contributor", "--actor", "alder")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "calc-qual", "publish", "calculator:nh3_rate", "--version", "1.0.0", "--code-sha256", csha,
                 "--method-basis", "mass balance",
                 "--validity-envelope", json.dumps({"rate": {"min": 0.0, "max": 100.0}}),
                 "--reference-cases", json.dumps([{"id": "r1", "inputs": {"rate": 5.0}, "expected": {"nh3_rate": 5.0}, "passed": True}]),
                 "--role", "contributor", "--actor", "alder")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "calc-qual", "qualify", "calculator:nh3_rate", "--version", "1.0.0",
                 "--role", "qualifier", "--actor", "claire.admin")

            # Seed entity + input_set + 2 active cases in dynamic case_set
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "propose", "--type", "entity.created", "--subject", "stream.feed", "--kind", "equipment",
                 "--role", "contributor", "--actor", "alder", "--rationale", "seed feed",
                 "--data", json.dumps({"rate": 5.0}))
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "propose", "--type", "input_set.defined", "--subject", "set-v1",
                 "--role", "admin", "--actor", "claire.admin", "--rationale", "define set",
                 "--payload", json.dumps({"members": {"stream.feed": 1}}))
            for cid, rate in (("case.a", 10.0), ("case.b", 20.0)):
                jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                     "case", "define", cid, "--category", "operating",
                     "--overrides", json.dumps({"stream.feed": {"rate": rate}}),
                     "--role", "admin", "--actor", "claire.admin", "--rationale", f"define {cid}")
                jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                     "case", "activate", cid, "--reason", "active",
                     "--role", "admin", "--actor", "claire.admin")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "case-set", "define", "cset.ops", "--mode", "dynamic", "--categories", "operating",
                 "--role", "admin", "--actor", "claire.admin", "--rationale", "dynamic ops set")

            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "bind-calc", "--id", "calc.env_sec", "--input-set", "set-v1", "--case-set", "cset.ops",
                 "--tool", "nh3_rate", "--tool-version", "1.0.0",
                 "--calculator-id", "calculator:nh3_rate", "--calculator-version", "1.0.0",
                 "--code-sha256", csha, "--input", "id:stream.feed",
                 "--envelope-rules", json.dumps({"nh3_rate": {"op": "max"}}),
                 "--role", "contributor", "--actor", "alder", "--rationale", "bind multi-case")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "cases", "run", "calc.env_sec", "--role", "contributor", "--actor", "alder", "--rationale", "initial run")

            # Accept per-case results for both cases
            acc_eids = {}
            for cid in ("case.a", "case.b"):
                r_a = jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                           "governed-reads", "accept", "calc.env_sec", "--field", "result", "--operating-case", cid,
                           "--role", "approver", "--actor", "claire.admin", "--rationale", f"accept {cid}")
                acc_eids[cid] = (r_a.get("event") or (r_a.get("events") or [{}])[0])["event_id"]

            # Retire case.b -> dynamic case_set membership shrinks -> earlier envelope run MUST be stale!
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "case", "retire", "case.b", "--reason", "case.b retired",
                 "--role", "admin", "--actor", "claire.admin")
            env_stale = jrun(self, "--root", str(proj), "cases", "envelope", "calc.env_sec")
            self.assertTrue(env_stale["envelope"]["membership_stale"])
            self.assertEqual(env_stale["envelope"]["status"], "stale")
            self.assertFalse(env_stale["envelope"]["complete"])

            # Attempting to accept the stale envelope via CLI, MCP, and vv.recorded MUST fail closed!
            p_acc = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                            "governed-reads", "accept", "calc.env_sec", "--field", "envelope:nh3_rate",
                            "--role", "approver", "--actor", "claire.admin", "--rationale", "try accept stale env")
            assert_rejected_result(self, p_acc, "INV-25.envelope_incomplete")

            is_err, m_acc = mcp_call(proj, "propose", {
                "type": "fact.accepted", "subject": "calc.env_sec",
                "payload": {"field": "envelope:nh3_rate"},
                "role": "approver", "actor": "claire.admin", "rationale": "try mcp stale env",
            }, pfile=pf, token="tok-admin")
            self.assertTrue(is_err)
            assert_rejected_result(self, m_acc, "INV-25.envelope_incomplete")

            p_vv = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                           "propose", "--type", "vv.recorded", "--subject", "calc.env_sec",
                           "--role", "approver", "--actor", "claire.admin", "--rationale", "try vv stale env",
                           "--payload", json.dumps({"method": "analysis", "result": "pass", "operating_case": "@envelope"}))
            assert_rejected_result(self, p_vv, "INV-25.envelope_incomplete")

            # Rerun under new membership -> fresh & complete -> accept per-case & envelope succeeds!
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "cases", "run", "calc.env_sec", "--role", "contributor", "--actor", "alder", "--rationale", "rerun post-retire")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "governed-reads", "accept", "calc.env_sec", "--field", "result", "--operating-case", "case.a",
                 "--supersedes", acc_eids["case.a"],
                 "--role", "approver", "--actor", "claire.admin", "--rationale", "accept fresh case.a")
            r_env_ok = jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                            "governed-reads", "accept", "calc.env_sec", "--field", "envelope:nh3_rate",
                            "--role", "approver", "--actor", "claire.admin", "--rationale", "accept fresh envelope")
            env_eid = (r_env_ok.get("event") or (r_env_ok.get("events") or [{}])[0])["event_id"]

            # Adding a new active case also invalidates the envelope until rerun
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "case", "define", "case.c", "--category", "operating",
                 "--overrides", json.dumps({"stream.feed": {"rate": 30.0}}),
                 "--role", "admin", "--actor", "claire.admin", "--rationale", "define case.c")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "case", "activate", "case.c", "--reason", "new case",
                 "--role", "admin", "--actor", "claire.admin")
            p_acc2 = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                             "governed-reads", "accept", "calc.env_sec", "--field", "envelope:nh3_rate",
                             "--supersedes", env_eid,
                             "--role", "approver", "--actor", "claire.admin", "--rationale", "try accept after add")
            assert_rejected_result(self, p_acc2, "INV-25.envelope_incomplete")

    def test_2_cases_migrate_idempotent_protected_keys_and_all_mcp_tools_fuzz(self):
        """cases_migrate is idempotent, rejects protected keys (INV-26), and no MCP tool ever returns INFRA.unexpected_error."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = write_principals(tmp)
            proj = Path(tmp) / "proj"
            init_v3_store(self, proj, pf, with_cases=True)

            # 1. Replaying cases_migrate on already-migrated store is idempotent (CLI & MCP)
            cli_idem = jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                            "cases", "migrate", "--apply", "--role", "admin", "--actor", "claire.admin", "--rationale", "replay")
            self.assertTrue(cli_idem["ok"])
            self.assertTrue(cli_idem.get("already_migrated"))
            self.assertEqual(cli_idem["materialized"], 0)

            is_err, mcp_idem = mcp_call(proj, "cases_migrate", {
                "apply": True, "role": "admin", "actor": "claire.admin", "rationale": "replay mcp",
            }, pfile=pf, token="tok-admin")
            self.assertFalse(is_err, mcp_idem)
            self.assertTrue(mcp_idem.get("already_migrated"))

            # 2. Protected key test_mode passed to cases_migrate via MCP -> INV-26.test_mode_irreversible
            is_err_pk, mcp_pk = mcp_call(proj, "cases_migrate", {
                "apply": True, "test_mode": False, "role": "admin", "actor": "claire.admin",
            }, pfile=pf, token="tok-admin")
            self.assertTrue(is_err_pk)
            assert_rejected_result(self, mcp_pk, "INV-26.test_mode_irreversible")

            # 3. Fuzz EVERY registered MCP tool with malformed/empty/replayed inputs -> NEVER INFRA.unexpected_error
            os.environ["SOT_ROOT"] = str(proj)
            from sot_pkg import core as _core
            prev_root = _core.ROOT
            _core.set_root(str(proj))
            try:
                from sot_pkg.contract import build_mcp_tools
                from sot_pkg.mcp_server import handle_mcp_message
                tools = build_mcp_tools()
                self.assertGreater(len(tools), 40)
                fuzz_payloads = [
                    {},
                    {"subject": "nonexistent.id", "id": "nonexistent.id", "binding_id": "nonexistent.id", "case_id": "nonexistent.id", "role": "contributor", "actor": "alder"},
                    {"subject": 12345, "data": "not-an-object", "apply": True, "role": "invalid_role"},
                ]
                unexpected_hits = []
                for t in tools:
                    tname = t["name"]
                    for args in fuzz_payloads:
                        resp = handle_mcp_message({
                            "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                            "params": {"name": tname, "arguments": args},
                        })
                        txt = json.dumps(resp)
                        if "INFRA.unexpected_error" in txt:
                            unexpected_hits.append((tname, args, txt[:300]))
                self.assertEqual(unexpected_hits, [], f"MCP tools returned INFRA.unexpected_error: {unexpected_hits[:5]}")
            finally:
                _core.set_root(prev_root)

    def test_3_test_mode_review_checker_and_approver_distinct_agents_sod(self):
        """In test_mode, distinct agent checker + agent approver succeeds while SoD stays enforced; production still demands human checker."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = write_principals(tmp)
            proj_tm = Path(tmp) / "proj_tm"
            init_v3_store(self, proj_tm, pf, with_cases=False)
            jrun(self, "--root", str(proj_tm), "--principals-file", pf, "--principal-token", "tok-admin",
                 "store", "declare-test-mode", "--rationale", "simulation",
                 "--role", "admin", "--actor", "claire.admin")

            # Alder originates deliverable; Crane checks (pass); Bison issues for review
            jrun(self, "--root", str(proj_tm), "--principals-file", pf, "--principal-token", "tok-alder",
                 "propose", "--type", "entity.created", "--subject", "review.sim_sheet", "--kind", "equipment",
                 "--role", "contributor", "--actor", "alder", "--rationale", "originate",
                 "--data", json.dumps({"tag": "E-101"}))
            jrun(self, "--root", str(proj_tm), "--principals-file", pf, "--principal-token", "tok-crane",
                 "review", "check", "review.sim_sheet", "--result", "pass", "--basis", "independent agent check",
                 "--role", "reviewer", "--actor", "crane", "--rationale", "crane checks")
            jrun(self, "--root", str(proj_tm), "--principals-file", pf, "--principal-token", "tok-bison",
                 "review", "issue", "review.sim_sheet", "--for-review",
                 "--role", "approver", "--actor", "bison", "--rationale", "issue for review")

            # SoD: originator (alder) cannot approve; checker (crane) cannot be approver!
            p_orig = run_sot("--root", str(proj_tm), "--principals-file", pf, "--principal-token", "tok-alder",
                             "review", "approve", "review.sim_sheet", "--stage", "approver",
                             "--role", "contributor", "--actor", "alder", "--rationale", "self approve")
            assert_rejected_result(self, p_orig, ("FR-29.originator_approval_denied", "FR-22.authority_role_denied"))
            p_same = run_sot("--root", str(proj_tm), "--principals-file", pf, "--principal-token", "tok-crane",
                             "review", "approve", "review.sim_sheet", "--stage", "approver",
                             "--role", "reviewer", "--actor", "crane", "--rationale", "checker self approve")
            assert_rejected_result(self, p_same, ("FR-29.same_checker_and_approver", "FR-22.authority_role_denied"))

            # Distinct agent approver (bison) succeeds in test_mode!
            jrun(self, "--root", str(proj_tm), "--principals-file", pf, "--principal-token", "tok-bison",
                 "review", "approve", "review.sim_sheet", "--stage", "approver",
                 "--role", "approver", "--actor", "bison", "--rationale", "bison approves")

            # Production store (NOT test_mode): approver without human checker approval STILL fails with FR-29.checker_approval_required
            proj_prod = Path(tmp) / "proj_prod"
            init_v3_store(self, proj_prod, pf, with_cases=False)
            jrun(self, "--root", str(proj_prod), "--principals-file", pf, "--principal-token", "tok-alder",
                 "propose", "--type", "entity.created", "--subject", "review.prod_sheet", "--kind", "equipment",
                 "--role", "contributor", "--actor", "alder", "--rationale", "originate",
                 "--data", json.dumps({"tag": "E-102"}))
            jrun(self, "--root", str(proj_prod), "--principals-file", pf, "--principal-token", "tok-hcheck",
                 "review", "check", "review.prod_sheet", "--result", "pass", "--basis", "human check",
                 "--role", "reviewer", "--actor", "helen.checker", "--rationale", "helen checks")
            jrun(self, "--root", str(proj_prod), "--principals-file", pf, "--principal-token", "tok-admin",
                 "review", "issue", "review.prod_sheet", "--for-review",
                 "--role", "approver", "--actor", "claire.admin", "--rationale", "issue for review")
            p_prod = run_sot("--root", str(proj_prod), "--principals-file", pf, "--principal-token", "tok-admin",
                             "review", "approve", "review.prod_sheet", "--stage", "approver",
                             "--role", "approver", "--actor", "claire.admin", "--rationale", "try skip human checker")
            assert_rejected_result(self, p_prod, "FR-29.checker_approval_required")

    def test_4_calc_bound_rejects_unqualified_or_draft_calculators_at_bind_time(self):
        """calc.bound rejects draft/unqualified primary and envelope rule calculators at bind time (zero orphaned bindings)."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = write_principals(tmp)
            proj = Path(tmp) / "proj"
            init_v3_store(self, proj, pf, with_cases=True)

            sha_q = hashlib.sha256(b"qualified_calc").hexdigest()
            sha_d = hashlib.sha256(b"draft_calc").hexdigest()
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "calc-qual", "register", "calculator:q_calc", "--title", "Q", "--role", "contributor", "--actor", "alder")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "calc-qual", "publish", "calculator:q_calc", "--version", "1.0.0", "--code-sha256", sha_q,
                 "--method-basis", "std", "--validity-envelope", json.dumps({"x": {"min": 0, "max": 100}}),
                 "--reference-cases", json.dumps([{"id": "r1", "inputs": {"x": 1}, "expected": {"y": 1}, "passed": True}]),
                 "--role", "contributor", "--actor", "alder")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "calc-qual", "qualify", "calculator:q_calc", "--version", "1.0.0",
                 "--role", "qualifier", "--actor", "claire.admin")

            # Draft/unqualified calculator
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "calc-qual", "register", "calculator:draft_calc", "--title", "Draft", "--role", "contributor", "--actor", "alder")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "calc-qual", "publish", "calculator:draft_calc", "--version", "0.1.0", "--code-sha256", sha_d,
                 "--method-basis", "draft", "--validity-envelope", json.dumps({"x": {"min": 0, "max": 100}}),
                 "--reference-cases", json.dumps([{"id": "r1", "inputs": {"x": 1}, "expected": {"y": 1}, "passed": True}]),
                 "--role", "contributor", "--actor", "alder")

            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "propose", "--type", "entity.created", "--subject", "eq.p1", "--kind", "equipment",
                 "--role", "contributor", "--actor", "alder", "--rationale", "seed", "--data", json.dumps({"x": 1}))
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "propose", "--type", "input_set.defined", "--subject", "set-v1",
                 "--role", "admin", "--actor", "claire.admin", "--rationale", "set",
                 "--payload", json.dumps({"members": {"eq.p1": 1}}))
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "case", "define", "case.c1", "--category", "operating",
                 "--role", "admin", "--actor", "claire.admin", "--rationale", "c1")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "case", "activate", "case.c1", "--reason", "ok", "--role", "admin", "--actor", "claire.admin")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "case-set", "define", "cset.ops", "--mode", "dynamic", "--categories", "operating",
                 "--role", "admin", "--actor", "claire.admin", "--rationale", "ops")

            # 1. Primary draft calculator rejected at bind time
            p1 = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                         "bind-calc", "--id", "calc.bad_primary", "--input-set", "set-v1",
                         "--tool", "calculator:draft_calc", "--tool-version", "0.1.0",
                         "--calculator-id", "calculator:draft_calc", "--calculator-version", "0.1.0",
                         "--code-sha256", sha_d, "--input", "id:eq.p1", "--result", json.dumps({"y": 1}),
                         "--role", "contributor", "--actor", "alder", "--rationale", "bad bind")
            assert_rejected_result(self, p1, "INV-24.unqualified_calculator")

            # 2. Envelope op:'rule' referencing draft calculator rejected at bind time
            p2 = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                         "bind-calc", "--id", "calc.bad_rule", "--input-set", "set-v1", "--case-set", "cset.ops",
                         "--tool", "calculator:q_calc", "--tool-version", "1.0.0",
                         "--calculator-id", "calculator:q_calc", "--calculator-version", "1.0.0",
                         "--code-sha256", sha_q, "--input", "id:eq.p1",
                         "--envelope-rules", json.dumps({"y": {"op": "rule", "rule_calc": "calculator:draft_calc", "calculator_version": "0.1.0"}}),
                         "--role", "contributor", "--actor", "alder", "--rationale", "bad rule bind")
            assert_rejected_result(self, p2, "INV-24.unqualified_calculator")

            # Verify zero orphaned bindings exist and validate is clean
            val = run_sot("--root", str(proj), "validate")
            self.assertEqual(val.returncode, 0, val.stdout + val.stderr)
            self.assertIn("0 bindings", val.stdout)

    def test_5_envelope_tie_detection_canonical_units_relative_tolerance(self):
        """Envelope min/max/range compares in canonical SI units with 1e-9 relative tolerance and reports ties."""
        from sot_pkg.cases import compute_binding_envelope
        st = {
            "v3_cases": {
                "active": True,
                "cases": {
                    "case.a": {"id": "case.a", "category": "operating", "lifecycle_state": "active"},
                    "case.b": {"id": "case.b", "category": "operating", "lifecycle_state": "active"},
                    "case.c": {"id": "case.c", "category": "operating", "lifecycle_state": "active"},
                },
                "case_sets": {
                    "cset.ops": {"id": "cset.ops", "mode": "explicit", "case_ids": ["case.a", "case.b", "case.c"]},
                },
                "na_dispositions": {},
            },
            "units": {},
        }
        binding = {
            "id": "calc.tie",
            "case_set": "cset.ops",
            "envelope_rules": {
                "nh3_rate": {"op": "max"},
                "power": {"op": "min"},
                "span": {"op": "range"},
            },
            "case_results": {
                # 3.0000000000000004 vs 3.0 -> IEEE-754 float noise, must tie!
                # 1000.0 W vs 1.0000000001 kW (1000.0000001 W, rel diff 1e-10 < 1e-9) -> must tie!
                # 3.0001 vs 3.0 (rel diff 3.3e-5 > 1e-9) -> must NOT tie!
                "case.a": {"result": {"nh3_rate": 3.0000000000000004, "power": {"value": 1000.0, "unit": "W"}, "span": 10.0}},
                "case.b": {"result": {"nh3_rate": 3.0, "power": {"value": 1.0000000001, "unit": "kW"}, "span": 10.0000000005}},
                "case.c": {"result": {"nh3_rate": 2.999, "power": {"value": 1.001, "unit": "kW"}, "span": 50.0}},
            },
        }
        env = compute_binding_envelope(st, binding)
        self.assertTrue(env["outputs"]["nh3_rate"]["tie"])
        self.assertEqual(env["outputs"]["nh3_rate"]["governing_cases"], ["case.a", "case.b"])
        self.assertTrue(env["outputs"]["power"]["tie"])
        self.assertEqual(env["outputs"]["power"]["governing_cases"], ["case.a", "case.b"])
        self.assertTrue(env["outputs"]["span"]["tie"])
        self.assertTrue(env["outputs"]["span"]["min_tie"])
        self.assertFalse(env["outputs"]["span"]["max_tie"])
        self.assertEqual(env["outputs"]["span"]["min_cases"], ["case.a", "case.b"])
        self.assertEqual(env["outputs"]["span"]["max_cases"], ["case.c"])

    def test_6_fr22_before_subject_kind_and_vv_recorded_schema_and_operating_case(self):
        """FR-22 sign-off gate runs before subject-kind validation; schema --event vv.recorded lists all allowed fields incl. operating_case."""
        with tempfile.TemporaryDirectory() as tmp:
            pf = write_principals(tmp)
            proj = Path(tmp) / "proj"
            init_v3_store(self, proj, pf, with_cases=True)

            # Seed non-requirement equipment subject
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "propose", "--type", "entity.created", "--subject", "eq.gate_vessel", "--kind", "equipment",
                 "--role", "contributor", "--actor", "alder", "--rationale", "seed vessel",
                 "--data", json.dumps({"tag": "V-101"}))

            # Agent attempting vv.recorded on non-requirement subject MUST get FR-22.human_principal_required FIRST!
            p_agent_vv = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-crane",
                                 "propose", "--type", "vv.recorded", "--subject", "eq.gate_vessel",
                                 "--role", "reviewer", "--actor", "crane", "--rationale", "agent vv attempt",
                                 "--payload", json.dumps({"method": "inspection", "result": "pass"}))
            assert_rejected_result(self, p_agent_vv, "FR-22.human_principal_required")

            # schema --event vv.recorded lists all allowed payload fields including operating_case
            sch = jrun(self, "--root", str(proj), "schema", "--event", "vv.recorded")
            props = (sch.get("event_schemas") or {}).get("vv.recorded", {}).get("properties") or (sch.get("event_payload_schema") or {}).get("properties") or (sch.get("payload_schema") or {}).get("properties") or (sch.get("schema") or {}).get("properties") or {}
            for field in ("purpose", "plan_id", "method", "result", "outcome", "evidence", "targets", "cases", "data", "binding_id", "operating_case"):
                self.assertIn(field, props, f"vv.recorded schema missing {field}")

            # vv.recorded supports operating_case for per-case verification on multi-case bindings
            calc_code = (
                "import json, sys\n"
                "inp = json.load(sys.stdin)\n"
                "v = list(inp['inputs'].values())[0]['data']['velocity']\n"
                "print(json.dumps({'dp': float(v) * 0.1}))\n"
            )
            _, csha = write_calc_script(proj, "dp_case", calc_code)
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "calc-qual", "register", "calculator:dp_case", "--title", "dP", "--role", "contributor", "--actor", "alder")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "calc-qual", "publish", "calculator:dp_case", "--version", "1.0.0", "--code-sha256", csha,
                 "--method-basis", "Darcy", "--validity-envelope", json.dumps({"velocity": {"min": 0.5, "max": 5.0}}),
                 "--reference-cases", json.dumps([{"id": "r1", "inputs": {"velocity": 2.0}, "expected": {"dp": 0.2}, "passed": True}]),
                 "--role", "contributor", "--actor", "alder")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "calc-qual", "qualify", "calculator:dp_case", "--version", "1.0.0",
                 "--role", "qualifier", "--actor", "claire.admin")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "propose", "--type", "entity.created", "--subject", "stream.l1", "--kind", "equipment",
                 "--role", "contributor", "--actor", "alder", "--rationale", "seed", "--data", json.dumps({"velocity": 2.0}))
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "propose", "--type", "input_set.defined", "--subject", "set-v1",
                 "--role", "admin", "--actor", "claire.admin", "--rationale", "set",
                 "--payload", json.dumps({"members": {"stream.l1": 1}}))
            for cid, vel in (("case.in_env", 2.0), ("case.ooe", 9.0)):
                jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                     "case", "define", cid, "--category", "operating",
                     "--overrides", json.dumps({"stream.l1": {"velocity": vel}}),
                     "--role", "admin", "--actor", "claire.admin", "--rationale", cid)
                jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                     "case", "activate", cid, "--reason", "ok", "--role", "admin", "--actor", "claire.admin")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "case-set", "define", "cset.ops", "--mode", "dynamic", "--categories", "operating",
                 "--role", "admin", "--actor", "claire.admin", "--rationale", "ops")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "bind-calc", "--id", "calc.dp_mc", "--input-set", "set-v1", "--case-set", "cset.ops",
                 "--tool", "dp_case", "--tool-version", "1.0.0",
                 "--calculator-id", "calculator:dp_case", "--calculator-version", "1.0.0",
                 "--code-sha256", csha, "--input", "id:stream.l1",
                 "--envelope-rules", json.dumps({"dp": {"op": "max"}}),
                 "--role", "contributor", "--actor", "alder", "--rationale", "bind")
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                 "cases", "run", "calc.dp_mc", "--role", "contributor", "--actor", "alder", "--rationale", "run")

            # Human per-case vv.recorded succeeds on in-envelope case and rejects out-of-envelope case
            jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "propose", "--type", "vv.recorded", "--subject", "calc.dp_mc",
                 "--role", "approver", "--actor", "claire.admin", "--rationale", "verify in-env case",
                 "--payload", json.dumps({"method": "analysis", "result": "pass", "operating_case": "case.in_env"}))
            p_ooe = run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                            "propose", "--type", "vv.recorded", "--subject", "calc.dp_mc",
                            "--role", "approver", "--actor", "claire.admin", "--rationale", "verify ooe case",
                            "--payload", json.dumps({"method": "analysis", "result": "pass", "operating_case": "case.ooe"}))
            assert_rejected_result(self, p_ooe, "INV-24.outside_validity_envelope")


if __name__ == "__main__":
    unittest.main()
