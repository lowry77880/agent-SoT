"""Dedicated v1.1 pivot regression tests (covering all 7 Phase 1 findings)."""
import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOT = os.path.join(ROOT, "sot.py")
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_sot(*args):
    return subprocess.run(
        [sys.executable, SOT, *args],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )


class TestV11Pivot(unittest.TestCase):
    def _init_cloud_store(self, td):
        dst = os.path.join(td, "cloud-sot")
        p = run_sot("init", dst, "--name", "cloud-migration", "--domain", "cloud", "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        mp = os.path.join(dst, "manifest.json")
        with open(mp, encoding="utf-8") as f:
            m = json.load(f)
        m["roles"] = ["admin", "infra_architect", "security_auditor", "release_manager", "observer", "lease_only"]
        m["role_permissions"] = {
            "infra_architect": ["discover", "read", "propose", "bind-calc", "view", "verify", "promote"],
            "security_auditor": ["discover", "read", "propose", "view", "verify"],
            "release_manager": ["discover", "read", "propose", "view", "promote"],
            "observer": ["discover", "read", "view"],
            "lease_only": ["discover", "read", "view", "lease"],
        }
        m["requirement_layers"] = ["security_policy", "owner"]
        m["floor_layers"] = ["security_policy"]
        m["entity_kinds"] = ["service", "policy", "dataset", "runbook"]
        with open(mp, "w", encoding="utf-8") as f:
            json.dump(m, f, indent=2)
        return dst

    # 1. [P0] Lease RBAC enforcement
    def test_v11_lease_rbac_blocks_readonly_and_undeclared_roles(self):
        import sot
        orig = sot._core.ROOT
        with tempfile.TemporaryDirectory() as td:
            dst = self._init_cloud_store(td)
            # Undeclared role cannot lease
            p_bad1 = run_sot("--root", dst, "lease", "--subject", "project.cloud_migration",
                             "--role", "external_observer", "--actor", "ext.agent", "--json")
            assert_rejected_result(self, p_bad1, "RULE.unknown_role_known_roles", expected_exit=2)
            # Declared read-only role cannot lease
            p_bad2 = run_sot("--root", dst, "lease", "--subject", "project.cloud_migration",
                             "--role", "observer", "--actor", "obs.agent", "--json")
            assert_rejected_result(self, p_bad2, "RULE.role_not_permitted_acquire_release_leases_requires", expected_exit=2)
            # Listing leases is still allowed for observer
            p_list = run_sot("--root", dst, "lease", "--list", "--role", "observer", "--json")
            self.assertEqual(p_list.returncode, 0, p_list.stderr)
            self.assertEqual(json.loads(p_list.stdout)["count"], 0)
            # Role with explicit 'lease' permission can acquire and release
            p_lo = run_sot("--root", dst, "lease", "--subject", "project.cloud_migration",
                           "--role", "lease_only", "--actor", "lo.agent", "--json")
            self.assertEqual(p_lo.returncode, 0, p_lo.stderr)
            # Read-only role cannot release
            p_rel_bad = run_sot("--root", dst, "release", "--subject", "project.cloud_migration",
                                "--role", "observer", "--force", "--json")
            assert_rejected_result(self, p_rel_bad, "RULE.role_not_permitted_acquire_release_leases_requires", expected_exit=2)
            # Undeclared role cannot release via MCP
            try:
                sot.set_root(dst)
                mcp_res = sot.handle_mcp_message({
                    "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                    "params": {"name": "release", "arguments": {
                        "subject": "project.cloud_migration", "role": "external_observer", "force": True,
                    }},
                })
                assert_rejected_result(self, mcp_res["result"], "RULE.unknown_role_known_roles")
                body = json.loads(mcp_res["result"]["content"][0]["text"])
                assert_rejected_result(self, body, "RULE.unknown_role_known_roles", expected_exit=2, returncode=body["exit_code"])
            finally:
                sot.set_root(orig)
            # Authorized holder can release
            p_rel_ok = run_sot("--root", dst, "release", "--subject", "project.cloud_migration",
                               "--role", "lease_only", "--actor", "lo.agent", "--json")
            self.assertEqual(p_rel_ok.returncode, 0, p_rel_ok.stderr)
            self.assertTrue(json.loads(p_rel_ok.stdout)["released"])

    # 2. [P1 Pivot #1] Machine-enforced requirement-to-entity predicates
    def test_v11_requirement_entity_predicates_simulate_propose_validate(self):
        with tempfile.TemporaryDirectory() as td:
            dst = self._init_cloud_store(td)
            # Create target entity
            p_ent = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "system.primary_db",
                "--kind", "system", "--title", "Primary DB", "--role", "infra_architect",
                "--data", json.dumps({"rpo_seconds": 30, "audit_logging": True, "backup": {"tier": "gold"}, "env": "prod"}),
                "--rationale", "Create primary DB", "--evidence", "statement:initial spec",
            )
            self.assertEqual(p_ent.returncode, 0, p_ent.stderr)

            # Define floor-layer requirement with declarative constraints (incl. dotted path & multiple ops)
            req_data = {
                "target": "system.primary_db",
                "layer": "security_policy",
                "constraints": [
                    {"field": "rpo_seconds", "op": "<=", "value": 60, "message": "Max 60s RPO"},
                    {"field": "audit_logging", "op": "==", "value": True},
                    {"field": "backup.tier", "op": "in", "value": ["gold", "platinum"]},
                    {"field": "env", "op": "not_in", "value": ["dev", "scratch"]},
                    {"field": "rpo_seconds", "op": ">", "value": 0},
                ],
            }
            p_req = run_sot(
                "--root", dst, "propose", "--type", "requirement.defined", "--subject", "requirement.db_rpo_60s_max",
                "--title", "DB Security Floor", "--role", "security_auditor",
                "--data", json.dumps(req_data),
                "--rationale", "Enforce security policy floor", "--evidence", "statement:secpol-1",
            )
            self.assertEqual(p_req.returncode, 0, p_req.stderr)

            # Store validates cleanly when compliant
            p_val_ok = run_sot("--root", dst, "validate", "--strict", "--json")
            self.assertEqual(p_val_ok.returncode, 0, p_val_ok.stdout + p_val_ok.stderr)

            # simulate with violating rpo_seconds=120 must return ok=False and populate entity_violations
            bad_sim = {
                "role": "infra_architect",
                "rationale": "Test relaxing RPO to 120s",
                "evidence": [{"kind": "assumption", "ref": "sim:rpo-120"}],
                "revisions": [{"subject": "system.primary_db", "data": {"rpo_seconds": 120, "backup": {"tier": "bronze"}}}],
            }
            p_sim = run_sot("--root", dst, "simulate", "--patch", json.dumps(bad_sim))
            assert_rejected_result(self, p_sim, "GATE.requirement_predicate_violation")
            sim_res = json.loads(p_sim.stdout)
            self.assertFalse(sim_res["ok"])
            rchk = next(c for c in sim_res["requirement_checks"] if c["id"] == "requirement.db_rpo_60s_max")
            self.assertFalse(rchk["ok"])
            viol_fields = {v["field"] for v in rchk["entity_violations"]}
            self.assertIn("rpo_seconds", viol_fields)
            self.assertIn("backup.tier", viol_fields)

            # propose violating floor requirement must fail with exit 2 and structured requirement_violation
            p_prop_bad = run_sot(
                "--root", dst, "propose", "--type", "entity.revised", "--subject", "system.primary_db",
                "--role", "infra_architect", "--data", json.dumps({"rpo_seconds": 120}),
                "--rationale", "Relax RPO", "--evidence", "statement:cost-cut",
            )
            assert_rejected_result(self, p_prop_bad, "RULE.requirement_violation", expected_exit=2)
            err = json.loads(p_prop_bad.stderr)
            self.assertEqual(err["error"], "requirement_violation")
            self.assertEqual(err["subject"], "system.primary_db")
            self.assertEqual(err["violations"][0]["requirement_id"], "requirement.db_rpo_60s_max")
            self.assertEqual(err["violations"][0]["layer"], "security_policy")
            self.assertEqual(err["violations"][0]["actual"], 120)

            # Non-floor requirement produces warnings without hard-blocking propose (unless --strict)
            non_floor_req = {
                "target": "system.primary_db",
                "layer": "owner",
                "constraints": [{"field": "rpo_seconds", "op": "<=", "value": 15}],
            }
            p_nf = run_sot(
                "--root", dst, "propose", "--type", "requirement.defined", "--subject", "requirement.owner_rpo_15s",
                "--title", "Owner Stretch Goal", "--role", "release_manager",
                "--data", json.dumps(non_floor_req),
                "--rationale", "Stretch target", "--evidence", "statement:owner-goal",
            )
            self.assertEqual(p_nf.returncode, 0, p_nf.stderr)
            p_prop_warn = run_sot(
                "--root", dst, "propose", "--type", "entity.revised", "--subject", "system.primary_db",
                "--role", "infra_architect", "--data", json.dumps({"rpo_seconds": 45}),
                "--rationale", "Update within floor but above stretch", "--evidence", "statement:ops",
            )
            self.assertEqual(p_prop_warn.returncode, 0, p_prop_warn.stderr)
            self.assertEqual(len(json.loads(p_prop_warn.stdout).get("requirement_warnings", [])), 1)
            # validate passes (0 errors) with warning; validate --strict fails
            p_val_w = run_sot("--root", dst, "validate", "--json")
            self.assertEqual(p_val_w.returncode, 0, p_val_w.stdout)
            vdata = json.loads(p_val_w.stdout)
            self.assertEqual(vdata["errors"], [])
            self.assertTrue(any("requirement.owner_rpo_15s" in w for w in vdata["warnings"]))
            self.assertEqual(run_sot("--root", dst, "validate", "--strict", "--json").returncode, 1)  # diagnostic findings

            # schema --event requirement.defined exposes target & constraints
            sch = json.loads(run_sot("--root", dst, "schema", "--event", "requirement.defined", "--json").stdout)
            dprops = sch["payload_schema"]["properties"]["data"]["properties"]
            self.assertIn("target", dprops)
            self.assertIn("constraints", dprops)

    # 3. [P1 Contract Fix] Strict manifest.json validation + role_permissions clarity
    def test_v11_strict_manifest_validation_and_role_permissions(self):
        with tempfile.TemporaryDirectory() as td:
            dst = self._init_cloud_store(td)
            # discover exposes role_permissions and permissions_by_role
            disc = json.loads(run_sot("--root", dst, "discover", "--json").stdout)
            self.assertIn("role_permissions", disc)
            self.assertIn("permissions_by_role", disc)
            self.assertEqual(disc["role_permissions"], disc["permissions_by_role"])

            # Inject typo key permissions_by_role and unknown key into manifest.json
            mp = os.path.join(dst, "manifest.json")
            with open(mp, encoding="utf-8") as f:
                m = json.load(f)
            m["permissions_by_role"] = {"observer": ["read"]}
            m["unexpected_typo_key"] = True
            with open(mp, "w", encoding="utf-8") as f:
                json.dump(m, f, indent=2)

            p_val = run_sot("--root", dst, "validate", "--json")
            self.assertEqual(p_val.returncode, 0)
            v = json.loads(p_val.stdout)
            self.assertTrue(any("permissions_by_role" in w and "role_permissions" in w for w in v["warnings"]), v["warnings"])
            self.assertTrue(any("unexpected_typo_key" in w for w in v["warnings"]), v["warnings"])
            p_strict = run_sot("--root", dst, "validate", "--strict", "--json")
            self.assertEqual(p_strict.returncode, 1)  # diagnostic findings

    # 4. [P1 Design Fix] Read-only simulate(commit=false)
    def test_v11_readonly_simulate_allowed_commit_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            dst = self._init_cloud_store(td)
            patch = {
                "role": "observer",
                "rationale": "Read-only counterfactual preview",
                "evidence": [{"kind": "assumption", "ref": "review:preview"}],
                "entities": [{
                    "subject": "service.preview_api",
                    "kind": "service",
                    "title": "Preview API",
                    "data": {"replicas": 2},
                }],
            }
            # commit=False succeeds for observer
            p_ro = run_sot("--root", dst, "simulate", "--patch", json.dumps(patch))
            self.assertEqual(p_ro.returncode, 0, p_ro.stdout + p_ro.stderr)
            res = json.loads(p_ro.stdout)
            self.assertTrue(res["ok"])
            self.assertFalse(res["committed"])
            # commit=True is strictly rejected for observer
            p_rw = run_sot("--root", dst, "simulate", "--patch", json.dumps(patch), "--commit")
            assert_rejected_result(self, p_rw, "RULE.role_not_permitted", expected_exit=2)

    # 5. [P2 Pivot #2] Default reads, queries, and simulations to @head
    def test_v11_default_head_for_read_query_simulate(self):
        with tempfile.TemporaryDirectory() as td:
            dst = self._init_cloud_store(td)
            # Pin baseline-v1 to only project.cloud_migration by creating a new named set with explicit members
            p_is = run_sot(
                "--root", dst, "propose", "--type", "input_set.defined", "--subject", "pinned-v1",
                "--role", "infra_architect", "--title", "Pinned v1",
                "--payload", json.dumps({"kind": "baseline", "members": {"project.cloud_migration": 1}, "overrides": {}}),
                "--rationale", "Create pinned set", "--evidence", "statement:pin",
            )
            self.assertEqual(p_is.returncode, 0, p_is.stderr)
            p_prom = run_sot(
                "--root", dst, "propose", "--type", "input_set.promoted", "--subject", "pinned-v1",
                "--role", "infra_architect", "--rationale", "Make pinned-v1 default",
                "--evidence", "decision:promote",
            )
            self.assertEqual(p_prom.returncode, 0, p_prom.stderr)
            # Create a new entity NOT in pinned-v1
            p_ent = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "service.auth",
                "--kind", "service", "--title", "Auth Service", "--role", "infra_architect",
                "--data", json.dumps({"port": 8443}),
                "--rationale", "Add auth service", "--evidence", "statement:auth",
            )
            self.assertEqual(p_ent.returncode, 0, p_ent.stderr)

            # read without -s defaults to @head and finds service.auth
            p_read = run_sot("--root", dst, "read", "service.auth", "--role", "observer", "--purpose", "check head default")
            self.assertEqual(p_read.returncode, 0, p_read.stderr)
            rbody = json.loads(p_read.stdout)
            self.assertEqual(rbody["read_receipt"]["input_set"], "@head")
            self.assertEqual(rbody["result"]["data"]["port"], 8443)

            # explicit -s default still resolves pinned-v1 (where service.auth is absent)
            p_read_def = run_sot("--root", dst, "read", "service.auth", "-s", "default", "--role", "observer", "--purpose", "check explicit default")
            assert_rejected_result(self, p_read_def, "RULE.exists_but_not_member_input_set", expected_exit=2)

            # query --kind entity without -s defaults to @head and includes service.auth
            qbody = json.loads(run_sot("--root", dst, "query", "--kind", "entity").stdout)
            self.assertEqual(qbody["input_set"], "@head")
            self.assertIn("service.auth", [it["id"] for it in qbody["items"]])

            # simulate without base_input_set defaults to @head and can revise service.auth
            sim_p = {
                "role": "infra_architect",
                "rationale": "Revise @head entity",
                "evidence": [{"kind": "assumption", "ref": "sim:head"}],
                "revisions": [{"subject": "service.auth", "data": {"port": 9443}}],
            }
            p_sim = run_sot("--root", dst, "simulate", "--patch", json.dumps(sim_p))
            self.assertEqual(p_sim.returncode, 0, p_sim.stdout + p_sim.stderr)
            sres = json.loads(p_sim.stdout)
            self.assertEqual(sres["base_input_set"], "@head")
            self.assertTrue(sres["ok"])

    # 6. [P2 Domain Generality] Manifest-extensible entity_kinds
    def test_v11_manifest_extensible_entity_kinds(self):
        with tempfile.TemporaryDirectory() as td:
            dst = self._init_cloud_store(td)
            sch = json.loads(run_sot("--root", dst, "schema", "--json").stdout)
            for k in ("service", "policy", "dataset", "runbook"):
                self.assertIn(k, sch["store_capabilities"]["entity_kinds"])
            p_ok = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "runbook.db_failover",
                "--kind", "runbook", "--title", "DB Failover Runbook", "--role", "release_manager",
                "--data", json.dumps({"steps": 5}),
                "--rationale", "Add runbook", "--evidence", "statement:ops",
            )
            self.assertEqual(p_ok.returncode, 0, p_ok.stderr)
            self.assertEqual(run_sot("--root", dst, "validate", "--strict").returncode, 0)
            # Undeclared kind still rejected
            p_bad = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "alien.x",
                "--kind", "alien_kind", "--title", "Bad", "--role", "release_manager",
                "--data", json.dumps({}), "--rationale", "Bad kind", "--evidence", "statement:bad",
            )
            assert_rejected_result(self, p_bad, "FR-22.authority_table_denied", expected_exit=2)

    # 7. [P2/P3 Polish] Context-pack scoping/forms/since-events, MCP lease_conflict, Server header
    def test_v11_context_pack_and_mcp_ergonomics(self):
        import sot
        from sot_pkg.mcp_http import make_http_server
        orig = sot._core.ROOT
        with tempfile.TemporaryDirectory() as td:
            mg = os.path.join(td, "mg")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), mg)
            # Create an unrelated entity with no refs to system.microgrid
            p_u = run_sot(
                "--root", mg, "propose", "--type", "entity.created", "--subject", "decision.unrelated",
                "--kind", "decision", "--title", "Unrelated", "--role", "architect",
                "--data", json.dumps({"note": "isolated"}),
                "--rationale", "Isolated decision", "--evidence", "statement:iso",
            )
            self.assertEqual(p_u.returncode, 0, p_u.stderr)
            base = json.loads(run_sot("--root", mg, "discover", "--json").stdout)["head_event"]

            # Acquire leases on both system.microgrid and decision.unrelated
            self.assertEqual(run_sot("--root", mg, "lease", "--subject", "system.microgrid",
                                     "--role", "architect", "--actor", "a1", "--json").returncode, 0)
            self.assertEqual(run_sot("--root", mg, "lease", "--subject", "decision.unrelated",
                                     "--role", "architect", "--actor", "a2", "--json").returncode, 0)

            # Context-pack for system.microgrid must NOT include unrelated lease
            pk = json.loads(run_sot("--root", mg, "context-pack", "system.microgrid", "--budget", "4000").stdout)
            lease_subs = [l["subject"] for l in pk["leases"]]
            self.assertIn("system.microgrid", lease_subs)
            self.assertNotIn("decision.unrelated", lease_subs)

            # Incremental context-pack at unchanged head counts unchanged_stub in truncation.forms.stub
            p0 = json.loads(run_sot("--root", mg, "context-pack", "system.microgrid", "--since", base).stdout)
            self.assertEqual(p0["truncation"]["subject_form"], "unchanged_stub")
            self.assertGreaterEqual(p0["truncation"]["forms"]["stub"], 1)

            # Mutate neighbor site.remote_outpost -> ?since=base pack for system.microgrid includes neighbor mutation event!
            self.assertEqual(run_sot(
                "--root", mg, "propose", "--type", "entity.revised", "--subject", "site.remote_outpost",
                "--role", "architect", "--data", json.dumps({"notes": "v1.1 event test"}),
                "--rationale", "neighbor update", "--evidence", "statement:nbr",
            ).returncode, 0)
            p1 = json.loads(run_sot("--root", mg, "context-pack", "system.microgrid", "--since", base).stdout)
            self.assertEqual(len(p1["events"]), 1)
            self.assertEqual(p1["events"][0]["subject"], "site.remote_outpost")

            # MCP lease_conflict returns clean non-double-encoded JSON with MCP-friendly hint
            try:
                sot.set_root(mg)
                mc = sot.handle_mcp_message({
                    "jsonrpc": "2.0", "id": 7, "method": "tools/call",
                    "params": {"name": "lease", "arguments": {
                        "subject": "system.microgrid", "role": "architect", "actor": "other.agent",
                    }},
                })
                assert_rejected_result(self, mc["result"], "GATE.lease_conflict")
                err_obj = json.loads(mc["result"]["content"][0]["text"])
                self.assertEqual(err_obj["error"], "lease_conflict")
                assert_rejected_result(self, err_obj, "GATE.lease_conflict", expected_exit=3, returncode=err_obj["exit_code"])
                self.assertFalse(err_obj["ok"])
                self.assertIn("force=true", err_obj["hint"])

                # HTTP Server header is agent-sot-mcp (not house-sot-mcp)
                srv = make_http_server(host="127.0.0.1", port=0)
                port = srv.server_address[1]
                t = threading.Thread(target=srv.serve_forever, daemon=True)
                t.start()
                try:
                    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                    c.request("GET", "/health")
                    resp = c.getresponse()
                    resp.read()
                    srv_hdr = resp.getheader("Server") or ""
                    c.close()
                    self.assertTrue(srv_hdr.startswith("agent-sot-mcp"), f"got Server={srv_hdr!r}")
                    self.assertNotIn("house-sot-mcp", srv_hdr)
                finally:
                    srv.hub.stop.set()
                    srv.shutdown()
                    srv.server_close()
            finally:
                sot.set_root(orig)



    def test_manifest_role_permissions_undeclared_role_warning(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._init_cloud_store(td)
            mp = os.path.join(root, "manifest.json")
            with open(mp, "r", encoding="utf-8") as fh:
                m = json.load(fh)
            m["role_permissions"]["ghost_role"] = ["discover", "read", "propose"]
            with open(mp, "w", encoding="utf-8") as fh:
                json.dump(m, fh, indent=2)
            p = run_sot("--root", root, "validate", "--strict", "--json")
            self.assertEqual(p.returncode, 1)  # diagnostic findings
            res = json.loads(p.stdout)
            self.assertTrue(
                any("ghost_role" in w and "manifest.roles" in w for w in res.get("warnings", [])),
                f"Expected undeclared role warning, got: {res.get('warnings')}",
            )

if __name__ == "__main__":
    unittest.main()
