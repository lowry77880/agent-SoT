"""v1.7.0 governance layer regression tests — authority & hierarchy, change management
& baselines, requirements traceability, specified-value provenance & document register,
approvals, suspect queue, role-scoped context packs, and backward compatibility."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOT_PY = os.path.join(REPO_ROOT, "sot.py")
sys.path.insert(0, REPO_ROOT)
import sot  # noqa: E402
try:
    from legacy_verification import run_legacy_verification
except ImportError:
    from tests.legacy_verification import run_legacy_verification


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def _run_cli(store_dir, *args):
    cmd = [sys.executable, SOT_PY, "--root", store_dir] + list(args)
    return subprocess.run(cmd, capture_output=True, text=True, cwd=REPO_ROOT)


def _init_gov_store(td, authority_mode="enforce"):
    store = os.path.join(td, "gov_store")
    p = _run_cli(store, "init", store, "--name", "gov-test", "--domain", "engineering", "--role", "admin")
    assert p.returncode == 0, p.stderr + p.stdout
    mp = os.path.join(store, "manifest.json")
    with open(mp, "r", encoding="utf-8") as f:
        mdoc = json.load(f)
    mdoc["roles"] = ["admin", "lead_eng", "safety_reviewer", "design_eng", "observer"]
    mdoc["role_permissions"] = {
        "admin": ["discover", "read", "propose", "bind-calc", "view", "verify", "promote"],
        "lead_eng": ["discover", "read", "propose", "bind-calc", "view", "verify", "promote"],
        "safety_reviewer": ["discover", "read", "propose", "view", "verify"],
        "design_eng": ["discover", "read", "propose", "bind-calc", "view"],
        "observer": ["discover", "read", "view"],
    }
    mdoc["authority_policy"] = {
        "mode": authority_mode,
        "source_trust_tiers": [
            "regulator", "client_spec", "approved_design", "standard", "vendor_data", "calculated", "assumption"
        ],
        "rules": [
            {"role": "admin", "actions": ["*"], "kinds": ["*"], "fields": ["*"]},
            {"role": "lead_eng", "actions": ["assert", "supersede", "approve_change", "approve", "baseline", "resolve_conflict"], "kinds": ["*"], "fields": ["*"]},
            {"role": "safety_reviewer", "actions": ["assert", "supersede", "resolve_conflict", "approve", "waive_requirement"], "kinds": ["*"], "fields": ["*"]},
            {"role": "design_eng", "actions": ["assert", "supersede"], "kinds": ["system", "assembly", "document", "change_request"], "fields": ["*"]},
            {"role": "design_eng", "effect": "deny", "actions": ["supersede"], "kinds": ["system"], "fields": ["max_pressure_barg"]},
        ],
        "read_scopes": {
            "design_eng": {
                "deny_kinds": ["decision"],
                "deny_fields": ["commercial_cost_usd"],
            }
        },
    }
    with open(mp, "w", encoding="utf-8") as f:
        json.dump(mdoc, f, indent=2)
    return store


class TestV17Governance(unittest.TestCase):
    def test_authority_enforce_and_warn_modes(self):
        with tempfile.TemporaryDirectory() as td:
            store = _init_gov_store(td, authority_mode="enforce")
            # design_eng can assert a system entity
            p = _run_cli(
                store, "propose", "--type", "entity.created", "--subject", "system.pipe",
                "--kind", "system", "--role", "design_eng", "--rationale", "Initial pipeline design",
                "--data", json.dumps({"length_km": 68, "max_pressure_barg": 200, "commercial_cost_usd": 5000000}),
            )
            self.assertEqual(p.returncode, 0, p.stderr)

            # design_eng is denied superseding max_pressure_barg in enforce mode (propose)
            p_deny = _run_cli(
                store, "propose", "--type", "entity.revised", "--subject", "system.pipe",
                "--role", "design_eng", "--rationale", "Raise pressure limit",
                "--data", json.dumps({"max_pressure_barg": 240}),
            )
            assert_rejected_result(self, p_deny, "RULE.role_explicitly_denied", expected_exit=2)
            err = json.loads(p_deny.stderr)
            self.assertEqual(err["error"], "authority_violation")

            # simulate also rejects unauthorized supersede in enforce mode
            patch = {
                "role": "design_eng",
                "rationale": "Raise pressure via simulate",
                "revisions": [{"subject": "system.pipe", "data": {"max_pressure_barg": 240}}],
            }
            p_sim = _run_cli(store, "simulate", "--patch", json.dumps(patch))
            sim_out = json.loads(p_sim.stdout)
            self.assertFalse(sim_out["ok"])
            self.assertTrue(any("authority violation" in e for e in sim_out["validation_errors"]), sim_out)

            # safety_reviewer IS authorized to supersede max_pressure_barg
            p_ok = _run_cli(
                store, "propose", "--type", "entity.revised", "--subject", "system.pipe",
                "--role", "safety_reviewer", "--rationale", "HSE verified pressure limit",
                "--data", json.dumps({"max_pressure_barg": 210}),
            )
            self.assertEqual(p_ok.returncode, 0, p_ok.stderr)

            # Switch to warn mode -> design_eng supersede produces warning, not error, in simulate
            mp = os.path.join(store, "manifest.json")
            with open(mp, "r", encoding="utf-8") as f:
                mdoc = json.load(f)
            mdoc["authority_policy"]["mode"] = "warn"
            with open(mp, "w", encoding="utf-8") as f:
                json.dump(mdoc, f, indent=2)

            p_sim_w = _run_cli(store, "simulate", "--patch", json.dumps(patch))
            sim_w = json.loads(p_sim_w.stdout)
            self.assertTrue(sim_w["ok"], sim_w)
            self.assertTrue(any("authority warning" in w for w in sim_w["validation_warnings"]), sim_w)

    def test_cr_lifecycle_baseline_change_control_and_impact(self):
        with tempfile.TemporaryDirectory() as td:
            store = _init_gov_store(td, authority_mode="enforce")
            # Create system, referencing assembly, requirement, and open issue
            self.assertEqual(_run_cli(
                store, "propose", "--type", "entity.created", "--subject", "system.grid",
                "--kind", "system", "--role", "design_eng", "--rationale", "Create grid",
                "--data", json.dumps({"voltage_kv": 13.8}),
            ).returncode, 0)
            self.assertEqual(_run_cli(
                store, "propose", "--type", "entity.created", "--subject", "assembly.transformer",
                "--kind", "assembly", "--role", "design_eng", "--rationale", "Transformer ref",
                "--payload", json.dumps({"kind": "assembly", "title": "Transformer", "data": {"ratio": 10}, "refs": ["system.grid"]}),
            ).returncode, 0)
            self.assertEqual(_run_cli(
                store, "propose", "--type", "requirement.defined", "--subject", "requirement.grid_v",
                "--role", "lead_eng", "--rationale", "Grid voltage req",
                "--data", json.dumps({
                    "statement": "Grid voltage >= 13.2 kV",
                    "req_status": "approved",
                    "allocations": [{"subject": "system.grid", "field": "voltage_kv", "confirmed_req_version": 1}],
                }),
            ).returncode, 0)

            # Freeze baseline with change-control enforce on kind=system
            p_bl = _run_cli(
                store, "baseline", "create", "baseline.feed_v1",
                "--role", "lead_eng", "--rationale", "Freeze FEED baseline",
                "--change-control", "enforce", "--kinds", "system",
            )
            self.assertEqual(p_bl.returncode, 0, p_bl.stderr)

            # Post-baseline revision without CR is rejected by propose and simulate
            p_no_cr = _run_cli(
                store, "propose", "--type", "entity.revised", "--subject", "system.grid",
                "--role", "design_eng", "--rationale", "Bump voltage without CR",
                "--data", json.dumps({"voltage_kv": 20.0}),
            )
            assert_rejected_result(self, p_no_cr, "RULE.under_change_control_since_baseline_revision_requires", expected_exit=2)
            self.assertEqual(json.loads(p_no_cr.stderr)["error"], "change_control_violation")

            # Impact analysis finds requirement, referencing assembly, and baseline
            p_imp = _run_cli(store, "impact", "system.grid")
            self.assertEqual(p_imp.returncode, 0, p_imp.stderr)
            imp = json.loads(p_imp.stdout)
            self.assertEqual(imp["summary"]["requirements"], 1)
            self.assertEqual(imp["summary"]["referencing_entities"], 1)
            self.assertEqual(imp["summary"]["baselines"], 1)

            # CR lifecycle: create -> assess -> approve (design_eng blocked from approving!) -> lead_eng approves
            self.assertEqual(_run_cli(
                store, "cr", "create", "cr.001", "--role", "design_eng",
                "--targets", "system.grid", "--rationale", "Upgrade grid to 20 kV",
            ).returncode, 0)
            self.assertEqual(_run_cli(
                store, "cr", "assess", "cr.001", "--role", "design_eng",
                "--rationale", "Attach impact analysis",
            ).returncode, 0)

            # design_eng cannot approve CR
            p_bad_app = _run_cli(
                store, "cr", "transition", "cr.001", "--to", "approved",
                "--role", "design_eng", "--rationale", "Self approve",
            )
            assert_rejected_result(self, p_bad_app, "RULE.role_not_authorized", expected_exit=2)

            # lead_eng approves CR and records formal approval event
            self.assertEqual(_run_cli(
                store, "cr", "transition", "cr.001", "--to", "approved",
                "--role", "lead_eng", "--rationale", "Approved for implementation",
            ).returncode, 0)
            self.assertEqual(_run_cli(
                store, "approve", "cr.001", "--role", "lead_eng",
                "--decision", "approved", "--rationale", "Lead sign-off",
            ).returncode, 0)

            # Now revision WITH --change-request cr.001 succeeds!
            p_with_cr = _run_cli(
                store, "propose", "--type", "entity.revised", "--subject", "system.grid",
                "--role", "design_eng", "--rationale", "Implement CR-001",
                "--change-request", "cr.001",
                "--data", json.dumps({"voltage_kv": 20.0}),
            )
            self.assertEqual(p_with_cr.returncode, 0, p_with_cr.stderr)

            # Transition CR to implemented -> verified -> closed
            for st_next in ("implemented", "verified", "closed"):
                self.assertEqual(_run_cli(
                    store, "cr", "transition", "cr.001", "--to", st_next,
                    "--role", "lead_eng", "--rationale", f"Advance to {st_next}",
                ).returncode, 0)

            # Check view changes and view baselines (JSON + Markdown)
            vc = json.loads(_run_cli(store, "view", "changes", "--format", "json", "--no-write").stdout)
            self.assertEqual(vc["count"], 1)
            self.assertEqual(vc["change_requests"][0]["cr_status"], "closed")
            self.assertEqual(len(vc["change_requests"][0]["approvals"]), 1)
            self.assertEqual(len(vc["change_requests"][0]["linked_events"]), 1)

            vb = json.loads(_run_cli(store, "view", "baselines", "--format", "json", "--no-write").stdout)
            self.assertEqual(vb["count"], 1)
            self.assertEqual(vb["baselines"][0]["changed_since"], 1)

    def test_document_revision_and_requirement_supersession_suspect_and_traceability(self):
        with tempfile.TemporaryDirectory() as td:
            store = _init_gov_store(td, authority_mode="off")
            # 1. Register controlled client spec document at Rev A
            self.assertEqual(_run_cli(
                store, "propose", "--type", "entity.created", "--subject", "doc.client_spec",
                "--kind", "document", "--role", "lead_eng", "--rationale", "Register client spec Rev A",
                "--data", json.dumps({"doc_number": "CS-001", "revision": "RevA", "doc_type": "client_spec"}),
            ).returncode, 0)

            # 2. Create system with specified value provenance citing doc.client_spec@RevA
            fp = {
                "design_temp_c": {
                    "kind": "sourced",
                    "origin": "specified",
                    "specifier": "client.rep",
                    "approver": "lead_eng.agent",
                    "sources": [{"document": "doc.client_spec", "revision": "RevA", "clause": "4.2"}],
                },
                "flow_rate": {
                    "kind": "conflicted",
                    "competing": [
                        {"value": 100, "source": "vendor_brochure_v1"},
                        {"value": 120, "source": "doc.client_spec"},
                    ],
                },
            }
            self.assertEqual(_run_cli(
                store, "propose", "--type", "entity.created", "--subject", "system.compressor",
                "--kind", "system", "--role", "design_eng", "--rationale", "Create compressor",
                "--data", json.dumps({"design_temp_c": 45, "flow_rate": 100}),
                "--field-provenance", json.dumps(fp),
            ).returncode, 0)

            # 3. Define requirement traced to doc.client_spec@RevA, allocated to system.compressor.design_temp_c, verified at v1
            self.assertEqual(run_legacy_verification(
                store, "propose", "--type", "requirement.defined", "--subject", "requirement.temp",
                "--role", "lead_eng", "--rationale", "Define temp requirement",
                "--data", json.dumps({
                    "statement": "Compressor design temperature must meet client spec",
                    "req_status": "approved",
                    "source": {"document": "doc.client_spec", "revision": "RevA", "clause": "4.2"},
                    "allocations": [{"subject": "system.compressor", "field": "design_temp_c", "confirmed_req_version": 1}],
                    "verification": {"method": "analysis", "status": "passed", "verified_req_version": 1, "evidence": ["calc.temp_v1"]},
                }),
            ).returncode, 0)

            # Initially zero suspect items
            vs0 = json.loads(_run_cli(store, "view", "suspect", "--format", "json", "--no-write").stdout)
            self.assertEqual(vs0["count"], 0)

            # 4. Revise document to RevB -> flags specified value AND requirement source as suspect!
            self.assertEqual(_run_cli(
                store, "propose", "--type", "entity.revised", "--subject", "doc.client_spec",
                "--role", "lead_eng", "--rationale", "Issue RevB of client spec",
                "--data", json.dumps({"revision": "RevB", "supersedes_revision": "RevA"}),
            ).returncode, 0)

            # 5. Revise requirement to v2 -> flags allocation and verification as suspect!
            self.assertEqual(_run_cli(
                store, "propose", "--type", "entity.revised", "--subject", "requirement.temp",
                "--role", "lead_eng", "--rationale", "Tighten temp requirement",
                "--data", json.dumps({"statement": "Compressor design temperature must meet RevB clause 4.2"}),
            ).returncode, 0)

            vs1 = json.loads(_run_cli(store, "view", "suspect", "--format", "json", "--no-write").stdout)
            kinds = {it["kind"] for it in vs1["items"]}
            self.assertEqual(kinds, {"document_revision", "requirement_source_revision", "requirement_allocation", "requirement_verification"})

            # Traceability matrix reflects suspect flags
            vt = json.loads(_run_cli(store, "view", "traceability", "--format", "json", "--no-write").stdout)
            self.assertEqual(vt["summary"]["total_requirements"], 1)
            self.assertEqual(vt["summary"]["traced_to_source"], 1)
            self.assertEqual(vt["summary"]["suspect_requirements"], 1)
            self.assertTrue(vt["rows"][0]["allocations"][0]["suspect"])

            # Authority view ranks doc.client_spec (client_spec) above vendor_brochure_v1 (vendor_data)
            va = json.loads(_run_cli(store, "view", "authority", "--format", "json", "--no-write").stdout)
            self.assertEqual(len(va["conflict_suggestions"]), 1)
            self.assertEqual(va["conflict_suggestions"][0]["suggested"]["value"], 120)
            self.assertEqual(va["conflict_suggestions"][0]["suggested"]["tier"], "client_spec")

            # 6. Confirm suspect items -> queue clears to 0
            self.assertEqual(_run_cli(
                store, "confirm-suspect", "system.compressor", "--field", "design_temp_c",
                "--source", "doc.client_spec", "--revision", "RevB",
                "--role", "lead_eng", "--rationale", "Confirmed unchanged in RevB",
            ).returncode, 0)
            self.assertEqual(_run_cli(
                store, "confirm-suspect", "requirement.temp", "--field", "source",
                "--source", "doc.client_spec", "--revision", "RevB",
                "--role", "lead_eng", "--rationale", "Confirmed req source in RevB",
            ).returncode, 0)
            self.assertEqual(_run_cli(
                store, "confirm-suspect", "system.compressor", "--field", "design_temp_c",
                "--source", "requirement.temp", "--revision", "v2",
                "--role", "lead_eng", "--rationale", "Confirmed allocation against v2",
            ).returncode, 0)
            self.assertEqual(_run_cli(
                store, "confirm-suspect", "requirement.temp", "--field", "verification",
                "--source", "requirement.temp", "--revision", "v2",
                "--role", "lead_eng", "--rationale", "Re-verified at v2",
            ).returncode, 0)

            vs2 = json.loads(_run_cli(store, "view", "suspect", "--format", "json", "--no-write").stdout)
            self.assertEqual(vs2["count"], 0)

    def test_role_scoped_context_pack(self):
        with tempfile.TemporaryDirectory() as td:
            store = _init_gov_store(td, authority_mode="enforce")
            self.assertEqual(_run_cli(
                store, "propose", "--type", "entity.created", "--subject", "system.pipe",
                "--kind", "system", "--role", "lead_eng", "--rationale", "Create pipe",
                "--data", json.dumps({"length_km": 68, "commercial_cost_usd": 999999}),
            ).returncode, 0)
            self.assertEqual(_run_cli(
                store, "propose", "--type", "decision.recorded", "--subject", "decision.secret_bid",
                "--role", "lead_eng", "--rationale", "Commercial bid decision",
                "--payload", json.dumps({"kind": "decision", "title": "Bid", "data": {"bid_usd": 123}, "refs": ["system.pipe"]}),
            ).returncode, 0)

            # lead_eng sees commercial_cost_usd and decision node
            p_lead = _run_cli(store, "context-pack", "system.pipe", "--role", "lead_eng")
            self.assertEqual(p_lead.returncode, 0, p_lead.stderr)
            lead_pack = json.loads(p_lead.stdout)
            self.assertIn("commercial_cost_usd", lead_pack["subject_record"]["data"])
            self.assertEqual(lead_pack["role_scope"]["redacted_nodes"], 0)

            # design_eng has decision kind denied and commercial_cost_usd field redacted
            p_des = _run_cli(store, "context-pack", "system.pipe", "--role", "design_eng")
            self.assertEqual(p_des.returncode, 0, p_des.stderr)
            des_pack = json.loads(p_des.stdout)
            self.assertNotIn("commercial_cost_usd", des_pack["subject_record"]["data"])
            self.assertGreaterEqual(des_pack["role_scope"]["redacted_nodes"], 1)
            self.assertGreaterEqual(des_pack["role_scope"]["redacted_fields"], 1)
            node_ids = [n["id"] for n in des_pack["nodes"]]
            self.assertNotIn("decision.secret_bid", node_ids)

    def test_mcp_governance_tools_and_backward_compat(self):
        # 1. Existing fixtures validate unchanged
        for fix in ("fixtures/brenham-house", "fixtures/microgrid"):
            p = _run_cli(os.path.join(REPO_ROOT, fix), "validate", "--json")
            self.assertEqual(p.returncode, 0, p.stderr + p.stdout)
            res = json.loads(p.stdout)
            self.assertEqual(res["errors"], [], f"{fix} had validation errors: {res['errors']}")

        # 2. MCP tool invocation for governance tools
        with tempfile.TemporaryDirectory() as td:
            store = _init_gov_store(td, authority_mode="off")
            old_root = sot.ROOT
            try:
                sot.set_root(store)
                resp = sot.handle_mcp_message({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
                names = {t["name"] for t in resp["result"]["tools"]}
                for expected in ("baseline", "cr", "approve", "impact", "confirm-suspect"):
                    self.assertIn(expected, names)
                # Invoke baseline list via MCP
                r_bl = sot.handle_mcp_message({
                    "jsonrpc": "2.0", "id": 2, "method": "tools/call",
                    "params": {"name": "baseline", "arguments": {"action": "list"}},
                })
                self.assertFalse(r_bl["result"].get("isError"), r_bl)
            finally:
                sot.set_root(old_root)



    def test_authority_policy_file_and_approval_enforcement(self):
        with tempfile.TemporaryDirectory() as td:
            store = _init_gov_store(td, authority_mode="enforce")
            mp = os.path.join(store, "manifest.json")
            with open(mp, "r", encoding="utf-8") as f:
                mdoc = json.load(f)
            pol = mdoc.pop("authority_policy")
            with open(os.path.join(store, "authority.json"), "w", encoding="utf-8") as f:
                json.dump(pol, f, indent=2)
            mdoc["authority_policy_file"] = "authority.json"
            with open(mp, "w", encoding="utf-8") as f:
                json.dump(mdoc, f, indent=2)

            self.assertEqual(_run_cli(
                store, "propose", "--type", "entity.created", "--subject", "system.valve",
                "--kind", "system", "--role", "design_eng", "--rationale", "Create valve",
                "--data", json.dumps({"dn_mm": 150}),
            ).returncode, 0)

            # design_eng cannot record an approval
            p_bad = _run_cli(
                store, "approve", "system.valve", "--role", "design_eng",
                "--decision", "approved", "--rationale", "Unauthorized sign-off",
            )
            assert_rejected_result(self, p_bad, "RULE.role_not_authorized", expected_exit=2)
            self.assertEqual(json.loads(p_bad.stderr)["error"], "authority_violation")

            # safety_reviewer CAN record an approval
            p_ok = _run_cli(
                store, "approve", "system.valve", "--role", "safety_reviewer",
                "--decision", "approved", "--rationale", "Safety sign-off",
            )
            self.assertEqual(p_ok.returncode, 0, p_ok.stderr)

    def test_governance_views_markdown_and_json_render(self):
        with tempfile.TemporaryDirectory() as td:
            store = _init_gov_store(td, authority_mode="enforce")
            for view_name in ("traceability", "suspect", "changes", "baselines", "authority"):
                pm = _run_cli(store, "view", view_name, "--no-write")
                self.assertEqual(pm.returncode, 0, f"{view_name} md failed: {pm.stderr}")
                pj = _run_cli(store, "view", view_name, "--format", "json", "--no-write")
                self.assertEqual(pj.returncode, 0, f"{view_name} json failed: {pj.stderr}")
                data = json.loads(pj.stdout)
                self.assertEqual(data["renderer"], view_name)

if __name__ == "__main__":
    unittest.main()
