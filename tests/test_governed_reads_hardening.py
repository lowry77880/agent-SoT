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
from tests.rejection_helpers import assert_rejected_result


def run_sot(*args, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    return subprocess.run(SOT + list(args), capture_output=True, text=True, env=e)


def _eid(resp):
    return resp.get("event_id") or (resp.get("event") or {}).get("event_id") or resp.get("id")


def mcp_tools_list(root):
    reqs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    ]
    p = subprocess.run(SOT + ["--root", root, "mcp"], input="\n".join(json.dumps(r) for r in reqs) + "\n", capture_output=True, text=True)
    lines = [json.loads(ln) for ln in p.stdout.splitlines() if ln.strip()]
    return [r for r in lines if r.get("id") == 2][0]["result"]["tools"]


def jrun(test, *args, env=None):
    p = run_sot(*args, env=env)
    test.assertEqual(p.returncode, 0, f"cmd failed: {args}\nstdout={p.stdout}\nstderr={p.stderr}")
    return json.loads(p.stdout)


def mcp_call(root, tool_name, arguments, pfile=None, token=None):
    reqs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool_name, "arguments": arguments}},
    ]
    env = dict(os.environ)
    if pfile:
        env["SOT_PRINCIPALS_FILE"] = str(pfile)
    if token:
        env["SOT_PRINCIPAL_TOKEN"] = str(token)
    p = subprocess.run(
        SOT + ["--root", root, "mcp"],
        input="\n".join(json.dumps(r) for r in reqs) + "\n",
        capture_output=True,
        text=True,
        env=env,
    )
    lines = [json.loads(ln) for ln in p.stdout.splitlines() if ln.strip()]
    resp = [r for r in lines if r.get("id") == 2][0]
    res = resp.get("result") or {}
    txt = (res.get("content") or [{}])[0].get("text") or "{}"
    return bool(res.get("isError")), json.loads(txt)


class TestGovernedReadsHardening(unittest.TestCase):
    def _init_v3(self, d):
        pfile = Path(d) / "principals.json"
        pfile.write_text(json.dumps({
            "tok-admin": {"actor": "lead-eng", "role": "admin", "principal_type": "human", "party": "owner"},
            "tok-approver": {"actor": "chief-approver", "role": "approver", "principal_type": "human", "party": "owner"},
            "tok-reviewer": {"actor": "rev-1", "role": "reviewer", "principal_type": "human", "party": "client"},
            "tok-contrib": {"actor": "proc-eng", "role": "contributor", "principal_type": "agent"},
            "tok-observer": {"actor": "obs-1", "role": "observer", "principal_type": "agent"},
        }, indent=2), encoding="utf-8")
        p = run_sot("init", d, "--v3", "--domain", "process-engineering", "--role", "admin", "--actor", "lead-eng")
        self.assertEqual(p.returncode, 0, p.stderr)
        return str(pfile)

    # ── Fix 1: Single role registry; no role enums in JSON schema or MCP schemas ──
    def test_fix1_no_schema_role_enums_and_all_spec_roles_cli_and_mcp(self):
        es = json.loads((ROOT / "schemas" / "event.schema.json").read_text(encoding="utf-8"))
        self.assertNotIn("enum", es["properties"]["role"])

        with tempfile.TemporaryDirectory() as d:
            pfile = self._init_v3(d)
            tools = mcp_tools_list(d)
            mcp_role_enums = [
                t["name"]
                for t in tools
                if "enum" in t.get("inputSchema", {}).get("properties", {}).get("role", {})
            ]
            self.assertEqual(mcp_role_enums, [])

            # Admin creates entity via CLI
            ev1 = jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-admin",
                "propose", "--type", "entity.created",
                "--subject", "eq.k311", "--role", "admin", "--actor", "lead-eng",
                "--kind", "equipment", "--title", "Compressor K-311",
                "--rationale", "seed", "--evidence", "document:pfd-1",
                "--data", json.dumps({"discharge_pressure": {"value": 6.35, "unit": "MPa"}}),
            )
            # Approver accepts via CLI (proving approver passes schema & gate cleanly)
            jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-approver",
                "governed-reads", "accept", "eq.k311",
                "--field", "discharge_pressure", "--event-id", _eid(ev1),
                "--role", "approver", "--actor", "chief-approver",
                "--rationale", "approver CLI accept works",
            )

            # Contributor proposes via CLI; Approver accepts via MCP
            ev_c = jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-contrib",
                "propose", "--type", "entity.revised",
                "--subject", "eq.k311", "--role", "contributor", "--actor", "proc-eng",
                "--rationale", "bump pressure", "--evidence", "calculation:c1",
                "--data", json.dumps({"discharge_pressure": {"value": 6.8, "unit": "MPa"}}),
            )
            is_err, res_acc = mcp_call(d, "governed_accept", {
                "entity_id": "eq.k311",
                "field": "discharge_pressure",
                "event_id": _eid(ev_c),
                "base_version": 1,
                "role": "approver",
                "actor": "chief-approver",
                "rationale": "approver MCP accept works",
            }, pfile=pfile, token="tok-approver")
            self.assertFalse(is_err, f"approver MCP accept failed: {res_acc}")

            # Approver proposes via MCP
            is_err_p, res_p = mcp_call(d, "propose", {
                "type": "entity.revised",
                "subject": "eq.k311",
                "role": "approver",
                "actor": "chief-approver",
                "rationale": "approver MCP propose",
                "evidence": ["note:app-1"],
                "data": {"note": "checked"},
            }, pfile=pfile, token="tok-approver")
            self.assertFalse(is_err_p, f"approver MCP propose failed: {res_p}")

            # Reviewer proposes via MCP
            is_err_r, res_r = mcp_call(d, "propose", {
                "type": "entity.revised",
                "subject": "eq.k311",
                "role": "reviewer",
                "actor": "rev-1",
                "rationale": "reviewer MCP propose",
                "evidence": ["note:rev-1"],
                "data": {"review_note": "ok"},
            }, pfile=pfile, token="tok-reviewer")
            self.assertFalse(is_err_r, f"reviewer MCP propose failed: {res_r}")

            # Contributor and reviewer rejected on accept with INV-23/authority (NOT schema_validation_failed)
            p_rev_acc = run_sot(
                "--root", d, "--principals-file", pfile, "--principal-token", "tok-reviewer",
                "governed-reads", "accept", "eq.k311",
                "--field", "discharge_pressure", "--event-id", _eid(ev_c),
                "--role", "reviewer", "--actor", "rev-1", "--rationale", "try accept",
            )
            assert_rejected_result(self, p_rev_acc, "INV-23.acceptance_requires_authority")

            # Observer rejected on propose by RBAC (NOT schema_validation_failed)
            p_obs = run_sot(
                "--root", d, "--principals-file", pfile, "--principal-token", "tok-observer",
                "propose", "--type", "entity.revised",
                "--subject", "eq.k311", "--role", "observer", "--actor", "obs-1",
                "--rationale", "obs write", "--data", json.dumps({"note": "nope"}),
            )
            assert_rejected_result(self, p_obs, "GATE.role_not_permitted")

            # Unknown role rejected with specific unknown-role rule code (CLI + MCP)
            p_unk = run_sot(
                "--root", d, "propose", "--type", "entity.revised",
                "--subject", "eq.k311", "--role", "bogus_role", "--actor", "x",
                "--rationale", "unknown role", "--data", json.dumps({"note": "nope"}),
            )
            assert_rejected_result(self, p_unk, "RULE.unknown_role_known_roles")
            is_err_u, res_u = mcp_call(d, "governed_accept", {
                "entity_id": "eq.k311",
                "field": "discharge_pressure",
                "event_id": _eid(ev_c),
                "role": "bogus_role",
                "actor": "x",
                "rationale": "unknown role",
            })
            self.assertTrue(is_err_u)
            self.assertEqual(res_u.get("rule_code"), "GATE.unknown_role")

    # ── Fix 2: baseline:<id> reports post-baseline entities as absent on every read surface ──
    def test_fix2_baseline_read_reports_post_baseline_entity_absent_all_surfaces(self):
        with tempfile.TemporaryDirectory() as d:
            pfile = self._init_v3(d)
            ev1 = jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-admin",
                "propose", "--type", "entity.created",
                "--subject", "eq.k311", "--role", "admin", "--actor", "lead-eng",
                "--kind", "equipment", "--title", "K-311",
                "--rationale", "seed", "--evidence", "document:1",
                "--data", json.dumps({"discharge_pressure": {"value": 6.35, "unit": "MPa"}}),
            )
            jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-approver",
                "governed-reads", "accept", "eq.k311",
                "--field", "discharge_pressure", "--event-id", _eid(ev1),
                "--role", "approver", "--actor", "chief-approver", "--rationale", "accept",
            )
            jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-admin",
                "baseline", "create", "baseline-v1",
                "--role", "admin", "--actor", "lead-eng", "--rationale", "freeze v1",
            )

            # Create entity AFTER baseline-v1
            jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-admin",
                "propose", "--type", "entity.created",
                "--subject", "eq.post_pump", "--role", "admin", "--actor", "lead-eng",
                "--kind", "equipment", "--title", "Post-baseline Pump",
                "--rationale", "added after baseline", "--evidence", "document:2",
                "--data", json.dumps({"flow_rate": {"value": 120.0, "unit": "m3/h"}}),
            )

            # 1. CLI read --read-mode baseline:baseline-v1
            r_cli = jrun(self, "--root", d, "read", "eq.post_pump", "--read-mode", "baseline:baseline-v1")
            self.assertIs(r_cli["result"]["exists_in_baseline"], False)
            self.assertEqual(r_cli["result"]["status"], "absent_from_baseline")
            self.assertEqual(r_cli["result"]["data"], {})

            # 2. CLI governed-reads resolve (entity & field)
            r_gr = jrun(self, "--root", d, "governed-reads", "resolve", "eq.post_pump", "--read-mode", "baseline:baseline-v1")
            self.assertIs(r_gr["exists_in_baseline"], False)
            self.assertEqual(r_gr["status"], "absent_from_baseline")
            r_grf = jrun(self, "--root", d, "governed-reads", "resolve", "eq.post_pump", "--field", "flow_rate", "--read-mode", "baseline:baseline-v1")
            self.assertIs(r_grf["exists_in_baseline"], False)
            self.assertEqual(r_grf["status"], "absent_from_baseline")

            # 3. CLI context-pack --read-mode baseline:baseline-v1
            r_cp = jrun(self, "--root", d, "context-pack", "eq.post_pump", "--read-mode", "baseline:baseline-v1")
            self.assertIs(r_cp["exists_in_baseline"], False)
            self.assertEqual(r_cp["status"], "absent_from_baseline")

            # 4. CLI query --read-mode baseline:baseline-v1 omits post-baseline entity
            r_q = jrun(self, "--root", d, "query", "--kind", "equipment", "--read-mode", "baseline:baseline-v1")
            ids = [x["id"] for x in (r_q.get("entities") or r_q.get("items") or r_q.get("results") or [])]
            self.assertIn("eq.k311", ids)
            self.assertNotIn("eq.post_pump", ids)

            # 5. MCP read and governed_resolve
            is_err1, m_read = mcp_call(d, "read", {"target": "eq.post_pump", "read_mode": "baseline:baseline-v1"})
            self.assertFalse(is_err1, m_read)
            self.assertIs(m_read["result"]["exists_in_baseline"], False)
            self.assertEqual(m_read["result"]["status"], "absent_from_baseline")
            self.assertEqual(m_read["result"]["data"], {})

            is_err2, m_gr = mcp_call(d, "governed_resolve", {"entity_id": "eq.post_pump", "read_mode": "baseline:baseline-v1"})
            self.assertFalse(is_err2, m_gr)
            self.assertIs(m_gr["exists_in_baseline"], False)
            self.assertEqual(m_gr["status"], "absent_from_baseline")

    # ── Fix 3: Field-scoped and whole-entity calc bindings against an input set ──
    def test_fix3_field_scoped_and_whole_entity_calc_bindings_suspect_and_freshness(self):
        with tempfile.TemporaryDirectory() as d:
            pfile = self._init_v3(d)
            ev1 = jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-admin",
                "propose", "--type", "entity.created",
                "--subject", "eq.k311", "--role", "admin", "--actor", "lead-eng",
                "--kind", "equipment", "--title", "K-311",
                "--rationale", "seed", "--evidence", "document:1",
                "--data", json.dumps({
                    "discharge_pressure": {"value": 6.35, "unit": "MPa"},
                    "suction_temp": {"value": 40.0, "unit": "degC"},
                }),
            )
            for f in ("discharge_pressure", "suction_temp"):
                jrun(
                    self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-approver",
                    "governed-reads", "accept", "eq.k311",
                    "--field", f, "--event-id", _eid(ev1),
                    "--role", "approver", "--actor", "chief-approver", "--rationale", f"accept {f}",
                )
            jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-admin",
                "propose", "--type", "input_set.defined", "--subject", "set-v1", "--role", "admin", "--actor", "lead-eng", "--rationale", "pin v1", "--evidence", "document:1", "--payload", json.dumps({"title": "Set v1", "members": {"eq.k311": 1}}),
            )

            # Bind whole-entity AND field-scoped (using {"id": ..., "fields": [...]}) bindings against set-v1
            jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-admin",
                "bind-calc", "--id", "calc.whole_k311", "--tool", "python", "--tool-version", "1.0",
                "--input-set", "set-v1",
                "--input", json.dumps({"id": "eq.k311"}), "--result", json.dumps({"ok": True}),
                "--role", "admin", "--actor", "lead-eng", "--rationale", "whole entity binding",
            )
            jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-admin",
                "bind-calc", "--id", "calc.dp_only", "--tool", "python", "--tool-version", "1.0",
                "--input-set", "set-v1",
                "--input", json.dumps({"id": "eq.k311", "fields": ["discharge_pressure"]}), "--result", json.dumps({"ok": True}),
                "--role", "admin", "--actor", "lead-eng", "--rationale", "field-scoped binding",
            )
            # runs already recorded inline via --result

            # Change UNSELECTED field (suction_temp): field-scoped stays fresh & non-suspect; whole-entity becomes suspect!
            ev_t = jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-contrib",
                "propose", "--type", "entity.revised",
                "--subject", "eq.k311", "--role", "contributor", "--actor", "proc-eng",
                "--rationale", "update temp", "--evidence", "calculation:t1",
                "--data", json.dumps({"suction_temp": {"value": 45.0, "unit": "degC"}}),
            )
            jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-approver",
                "governed-reads", "accept", "eq.k311",
                "--field", "suction_temp", "--event-id", _eid(ev_t), "--base-version", "1",
                "--role", "approver", "--actor", "chief-approver", "--rationale", "accept temp",
            )

            dp_s1 = jrun(self, "--root", d, "read", "calc.dp_only")["result"]["state"]
            wh_s1 = jrun(self, "--root", d, "read", "calc.whole_k311")["result"]["state"]
            self.assertFalse(dp_s1["suspect"])
            self.assertEqual(dp_s1["freshness"], "fresh")
            self.assertEqual(dp_s1["live_freshness"], "current")
            self.assertTrue(wh_s1["suspect"])
            self.assertEqual(wh_s1["freshness"], "suspect")

            # Change SELECTED field (discharge_pressure): field-scoped flips to suspect & not_current (CLI + MCP)!
            ev_p = jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-contrib",
                "propose", "--type", "entity.revised",
                "--subject", "eq.k311", "--role", "contributor", "--actor", "proc-eng",
                "--rationale", "update dp", "--evidence", "calculation:p1",
                "--data", json.dumps({"discharge_pressure": {"value": 6.95, "unit": "MPa"}}),
            )
            jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-approver",
                "governed-reads", "accept", "eq.k311",
                "--field", "discharge_pressure", "--event-id", _eid(ev_p), "--base-version", "1",
                "--role", "approver", "--actor", "chief-approver", "--rationale", "accept dp",
            )

            dp_s2 = jrun(self, "--root", d, "read", "calc.dp_only")["result"]["state"]
            self.assertTrue(dp_s2["suspect"])
            self.assertEqual(dp_s2["freshness"], "suspect")
            self.assertEqual(dp_s2["live_freshness"], "not_current")

            is_err, m_dp = mcp_call(d, "read", {"target": "calc.dp_only"})
            self.assertFalse(is_err, m_dp)
            self.assertTrue(m_dp["result"]["state"]["suspect"])
            self.assertEqual(m_dp["result"]["state"]["freshness"], "suspect")

    # ── Polish 1 & 2: MCP propose names offending field; CLI read derives role from --principal-token ──
    def test_polish_mcp_propose_names_field_and_cli_read_derives_role_from_token(self):
        with tempfile.TemporaryDirectory() as d:
            pfile = self._init_v3(d)
            # Polish 1: MCP propose with invalid field names the offending field path
            is_err, res = mcp_call(d, "propose", {
                "type": "entity.created",
                "subject": "eq.bad",
                "role": "admin",
                "actor": "lead-eng",
                "kind": "equipment",
                "title": "Bad",
                "rationale": "",
                "data": {},
            })
            self.assertTrue(is_err)
            self.assertIn("rationale", res.get("error", ""))

            # Polish 2: CLI read with --principal-token and NO --role derives role from token identity
            jrun(
                self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-admin",
                "propose", "--type", "entity.created",
                "--subject", "eq.k311", "--role", "admin", "--actor", "lead-eng",
                "--kind", "equipment", "--title", "K-311",
                "--rationale", "seed", "--evidence", "document:1",
                "--data", json.dumps({"discharge_pressure": {"value": 6.35, "unit": "MPa"}}),
            )
            r_tok = jrun(self, "--root", d, "--principals-file", pfile, "--principal-token", "tok-approver", "read", "eq.k311")
            self.assertEqual((r_tok.get("read_receipt") or r_tok.get("receipt") or r_tok).get("role"), "approver")


if __name__ == "__main__":
    unittest.main()
