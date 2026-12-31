"""Comprehensive v1.8 governance hardening regression tests (M1-M5, C1-C3, C5-C7, C9, W1-W8, V3-V4, K5, R3-R4)."""

import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOT = os.path.join(REPO, "sot.py")
sys.path.insert(0, REPO)
import sot_pkg.core as core  # noqa: E402
from sot_pkg.mcp_http import make_http_server  # noqa: E402
try:
    from legacy_verification import run_legacy_verification
except ImportError:
    from tests.legacy_verification import run_legacy_verification


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_sot(root, *args, check=True):
    cmd = [sys.executable, SOT, "--root", root, *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if check and res.returncode != 0:
        raise AssertionError(
            f"command failed ({res.returncode}): {' '.join(cmd)}\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )
    return res


def _init_gov_store(td, extra_manifest=None):
    root = os.path.join(td, "store")
    run_sot(root, "init", root, "--name", "v18-test", "--title", "v1.8 Test", "--domain", "engineering", "--role", "admin")
    mp = os.path.join(root, "manifest.json")
    with open(mp, encoding="utf-8") as f:
        m = json.load(f)
    m["roles"] = ["admin", "lead_eng", "designer", "safety_reviewer", "procurement"]
    m["role_permissions"] = {r: ["discover", "read", "propose", "bind-calc", "view", "verify", "promote"] for r in m["roles"]}
    m["authority_policy"] = {
        "mode": "enforce",
        "separation_of_duties": True,
        "allow_floor_waivers": False,
        "rules": [
            {"role": "admin", "actions": ["*"], "kinds": ["*"], "fields": ["*"]},
            {"role": "lead_eng", "actions": ["assert", "supersede", "approve_change", "approve", "baseline", "resolve_conflict"], "kinds": ["*"], "fields": ["*"]},
            {"role": "safety_reviewer", "actions": ["assert", "supersede", "approve", "waive_requirement", "resolve_conflict"], "kinds": ["*"], "fields": ["*"]},
            {"role": "designer", "actions": ["assert", "supersede"], "kinds": ["system", "assembly", "change_request", "document", "requirement"], "fields": ["*"]},
            {"role": "designer", "effect": "deny", "actions": ["supersede"], "kinds": ["system"], "fields": ["safety_class"]},
            {"role": "procurement", "actions": ["assert", "supersede"], "kinds": ["assembly", "document"], "fields": ["*"]},
        ],
    }
    if extra_manifest:
        m.update(extra_manifest)
    with open(mp, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2)
    return root


class TestV18GovernanceHardening(unittest.TestCase):
    def test_01_authority_bypasses_sod_and_fail_closed(self):
        """M3, M4, M5, W4, C7: close reproduced bypasses, enforce SoD, fail closed on missing policy."""
        with tempfile.TemporaryDirectory() as td:
            root = _init_gov_store(td)
            # Create a system entity with safety_class and normal field
            run_sot(
                root, "propose", "--type", "entity.created", "--subject", "system.loop",
                "--kind", "system", "--title", "Cooling Loop", "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"max_pressure_bar": 16, "safety_class": "SIL-2"}),
                "--field-provenance", json.dumps({
                    "max_pressure_bar": {"kind": "conflicted", "competing": [{"value": 16, "source": "docA"}, {"value": 18, "source": "docB"}]},
                    "safety_class": {"kind": "sourced", "sources": [{"document": "docA"}]},
                }),
                "--rationale", "Seed loop", "--evidence", "document:docA",
            )

            # M3 bypass 1: designer cannot create an already-approved CR
            bad_cr = run_sot(
                root, "propose", "--type", "entity.created", "--subject", "cr.spoof",
                "--kind", "change_request", "--title", "Spoofed CR", "--role", "designer", "--actor", "des.1",
                "--data", json.dumps({"cr_status": "approved", "affected_targets": ["system.loop"]}),
                "--rationale", "Try bypass", "--evidence", "statement:bypass", check=False,
            )
            assert_rejected_result(self, bad_cr, "RULE.role_not_authorized")
            self.assertIn("authority", bad_cr.stderr.lower())

            # M3 bypass 2: designer cannot edit field_provenance of denied field (safety_class) alongside allowed data field
            bad_fp = run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "system.loop",
                "--role", "designer", "--actor", "des.1",
                "--data", json.dumps({"max_pressure_bar": 17}),
                "--field-provenance", json.dumps({"safety_class": {"kind": "assumed", "rationale": "downgrade"}}),
                "--rationale", "Sneak provenance edit", "--evidence", "statement:test", check=False,
            )
            assert_rejected_result(self, bad_fp, "RULE.role_explicitly_denied")
            self.assertIn("safety_class", bad_fp.stderr)

            # M5 SoD: lead.a cannot resolve conflict they introduced on system.loop.max_pressure_bar
            bad_sod_conf = run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "system.loop",
                "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"max_pressure_bar": 16}),
                "--field-provenance", json.dumps({"max_pressure_bar": {"kind": "sourced", "sources": [{"document": "docA"}]}}),
                "--rationale", "Self resolve", "--evidence", "document:docA", check=False,
            )
            assert_rejected_result(self, bad_sod_conf, "RULE.authority_violation")
            self.assertIn("separation of duties", bad_sod_conf.stderr.lower())

            # Independent actor lead.b CAN resolve the conflict with an explicit conflict_resolution record & human token (beta.3 FR-12)
            pfile_18 = os.path.join(td, "principals_18.json")
            with open(pfile_18, "w", encoding="utf-8") as _pf: json.dump({"tokens": {"tok-lead-b": {"actor": "lead.b", "role": "lead_eng", "principal_type": "human"}}}, _pf)
            run_sot(
                root, "--principals-file", str(pfile_18), "--principal-token", "tok-lead-b",
                "propose", "--type", "conflict.resolved", "--subject", "system.loop",
                "--role", "lead_eng", "--actor", "lead.b",
                "--payload", json.dumps({"field": "max_pressure_bar", "value": 16, "resolved_by": "lead.b", "basis": "Independent resolution", "source": "docA"}),
                "--rationale", "Independent resolution", "--evidence", "document:docA",
            )

            # M5 SoD: lead.a creates CR -> lead.a cannot approve own CR; lead.b can
            run_sot(
                root, "cr", "create", "cr.001", "--targets", "system.loop",
                "--role", "lead_eng", "--actor", "lead.a", "--rationale", "Request pressure change",
            )
            bad_self_app = run_sot(
                root, "cr", "transition", "cr.001", "--to", "approved",
                "--role", "lead_eng", "--actor", "lead.a", "--rationale", "Self approve", check=False,
            )
            assert_rejected_result(self, bad_self_app, "RULE.authority_violation")
            self.assertIn("separation of duties", bad_self_app.stderr.lower())

            run_sot(
                root, "cr", "transition", "cr.001", "--to", "approved",
                "--role", "lead_eng", "--actor", "lead.b", "--rationale", "Independent approve",
            )

            # C1 bypass: designer cannot widen affected_targets on approved CR
            bad_widen = run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "cr.001",
                "--role", "designer", "--actor", "des.1",
                "--data", json.dumps({"affected_targets": ["*"]}),
                "--rationale", "Widen approved CR", "--evidence", "statement:test", check=False,
            )
            assert_rejected_result(self, bad_widen, "RULE.role_not_authorized")

            # C7 bypass: close CR, then generic propose cannot reopen closed CR
            run_sot(root, "cr", "transition", "cr.001", "--to", "closed", "--role", "lead_eng", "--actor", "lead.b", "--rationale", "Close CR")
            bad_reopen = run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "cr.001",
                "--role", "lead_eng", "--actor", "lead.b",
                "--data", json.dumps({"cr_status": "approved"}),
                "--rationale", "Reopen closed CR", "--evidence", "statement:test", check=False,
            )
            assert_rejected_result(self, bad_reopen, "RULE.authority_violation")
            self.assertIn("transition", bad_reopen.stderr.lower())

            # W4 bypasses: lead_eng (no waive_requirement) cannot create waived req, set verification waived, or relax constraints
            bad_w1 = run_sot(
                root, "propose", "--type", "requirement.defined", "--subject", "requirement.r1",
                "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"req_status": "waived", "target": "system.loop", "constraints": []}),
                "--rationale", "Create waived", "--evidence", "statement:test", check=False,
            )
            assert_rejected_result(self, bad_w1, "RULE.role_not_authorized")

            run_sot(
                root, "propose", "--type", "requirement.defined", "--subject", "requirement.r2",
                "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({
                    "req_status": "approved",
                    "target": "system.loop",
                    "constraints": [{"field": "max_pressure_bar", "op": ">=", "value": 15}],
                }),
                "--rationale", "Define req", "--evidence", "statement:test",
            )
            bad_w2 = run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "requirement.r2",
                "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"verification": {"method": "analysis", "status": "waived"}}),
                "--rationale", "Mark verif waived", "--evidence", "statement:test", check=False,
            )
            assert_rejected_result(self, bad_w2, "RULE.role_not_authorized")
            bad_w3 = run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "requirement.r2",
                "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"constraints": [{"field": "max_pressure_bar", "op": ">=", "value": 10}]}),
                "--rationale", "Relax constraint", "--evidence", "statement:test", check=False,
            )
            assert_rejected_result(self, bad_w3, "RULE.role_not_authorized")

            # M4 fail-closed: configured but missing authority_policy_file blocks writes & fails validate
            mp = os.path.join(root, "manifest.json")
            with open(mp, encoding="utf-8") as f:
                m = json.load(f)
            m.pop("authority_policy", None)
            m["authority_policy_file"] = "missing_policy.json"
            with open(mp, "w", encoding="utf-8") as f:
                json.dump(m, f, indent=2)

            fc_write = run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "system.loop",
                "--role", "designer", "--actor", "des.1",
                "--data", json.dumps({"max_pressure_bar": 17}),
                "--rationale", "Should fail closed", "--evidence", "statement:test", check=False,
            )
            self.assertEqual(fc_write.returncode, 4, fc_write.stderr)
            self.assertEqual(json.loads(fc_write.stderr)["error_class"], "infrastructure")
            self.assertIn("fail-closed", fc_write.stderr.lower())

            fc_val = json.loads(run_sot(root, "validate", "--json", check=False).stdout)
            self.assertFalse(fc_val["ok"])

    def test_02_http_identity_binding_actor_assurance_and_audit_log(self):
        """M2: HTTP bearer token binds principal (actor, role), sets token_bound, rejects spoofing, writes audit log."""
        with tempfile.TemporaryDirectory() as td:
            root = _init_gov_store(td)
            pfile = os.path.join(td, "principals.json")
            alog = os.path.join(td, "audit.jsonl")
            with open(pfile, "w", encoding="utf-8") as f:
                json.dump({
                    "tokens": {
                        "tok-designer": {"actor": "bob.design", "role": "designer"},
                        "tok-safety": {"actor": "alice.hse", "role": "safety_reviewer"},
                    }
                }, f)

            old_root = core.ROOT
            core.set_root(root)
            srv = make_http_server("127.0.0.1", 0, principals_file=pfile, audit_log=alog)
            port = srv.server_address[1]
            th = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
            th.start()
            try:
                def post(tok, body, sid=None):
                    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                    hdrs = {"Content-Type": "application/json", "Authorization": f"Bearer {tok}"}
                    if sid:
                        hdrs["Mcp-Session-Id"] = sid
                    conn.request("POST", "/mcp", json.dumps(body).encode(), hdrs)
                    resp = conn.getresponse()
                    data = json.loads(resp.read().decode())
                    rsid = resp.getheader("Mcp-Session-Id")
                    conn.close()
                    return resp.status, data, rsid

                st0, _, sid = post("tok-designer", {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
                self.assertEqual(st0, 200)

                # Spoofing role='safety_reviewer' with designer token -> rejected (-32003)
                st_sp, resp_sp, _ = post("tok-designer", {
                    "jsonrpc": "2.0", "id": 2, "method": "tools/call",
                    "params": {"name": "propose", "arguments": {
                        "type": "entity.created", "subject": "assembly.p1", "kind": "assembly", "title": "P1",
                        "role": "safety_reviewer", "data": {"x": 1}, "rationale": "spoof", "evidence": ["statement:x"],
                    }},
                }, sid=sid)
                self.assertEqual(st_sp, 200)
                self.assertEqual(resp_sp["error"]["code"], -32003)

                # Valid call omitting role/actor -> automatically bound to bob.design / designer + actor_assurance=token_bound
                st_ok, resp_ok, _ = post("tok-designer", {
                    "jsonrpc": "2.0", "id": 3, "method": "tools/call",
                    "params": {"name": "propose", "arguments": {
                        "type": "entity.created", "subject": "assembly.p1", "kind": "assembly", "title": "P1",
                        "data": {"x": 1}, "rationale": "legit", "evidence": ["statement:x"],
                    }},
                }, sid=sid)
                self.assertEqual(st_ok, 200)
                self.assertFalse(resp_ok["result"].get("isError"), resp_ok)

                # Read call also logged in audit log
                post("tok-designer", {
                    "jsonrpc": "2.0", "id": 4, "method": "tools/call",
                    "params": {"name": "discover", "arguments": {}},
                }, sid=sid)

                evs = core.load_events()
                p1_ev = [e for e in evs if e.get("subject") == "assembly.p1"][-1]
                self.assertEqual(p1_ev["actor"], "bob.design")
                self.assertEqual(p1_ev["role"], "designer")
                self.assertEqual(p1_ev["actor_assurance"], "token_bound")
                # Genesis CLI event was self_asserted
                self.assertEqual(evs[0]["actor_assurance"], "self_asserted")

                with open(alog, encoding="utf-8") as af:
                    audit_lines = [json.loads(line) for line in af if line.strip()]
                self.assertTrue(any(a["tool"] == "discover" and a["actor"] == "bob.design" for a in audit_lines))
                self.assertTrue(any(a["tool"] == "propose" and a["status"] == 403 for a in audit_lines))
            finally:
                srv.hub.stop.set()
                srv.shutdown()
                srv.server_close()
                core.set_root(old_root)

    def test_03_composable_baselines_scoped_cr_overlap_partial_reject_and_stale_read(self):
        """C1, C2, C3, C6, M1: composable discipline baselines, field-scoped CRs, overlap detection, rejected partial CR, stale-read guard."""
        with tempfile.TemporaryDirectory() as td:
            root = _init_gov_store(td, extra_manifest={"require_expected_version": "enforce"})
            run_sot(
                root, "propose", "--type", "entity.created", "--subject", "system.onshore",
                "--kind", "system", "--title", "Onshore", "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"maop_bar": 150, "temp_c": 40}),
                "--rationale", "Seed onshore", "--evidence", "statement:seed",
            )
            run_sot(
                root, "propose", "--type", "entity.created", "--subject", "assembly.offshore_pipe",
                "--kind", "assembly", "--title", "Offshore Pipe", "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"id_in": 12.0}),
                "--rationale", "Seed offshore", "--evidence", "statement:seed",
            )

            # C6: Freeze baseline A for systems, then baseline B for assemblies -> A must STAY enforced!
            run_sot(
                root, "baseline", "create", "baseline.onshore_v1", "--role", "lead_eng", "--actor", "lead.a",
                "--rationale", "Freeze onshore systems", "--change-control", "enforce", "--kinds", "system", "--discipline", "onshore",
            )
            run_sot(
                root, "baseline", "create", "baseline.offshore_v1", "--role", "lead_eng", "--actor", "lead.a",
                "--rationale", "Freeze offshore assemblies", "--change-control", "enforce", "--kinds", "assembly", "--discipline", "offshore",
            )

            # M1: unguarded revision (missing --expected-version/--if-match) fails
            no_guard = run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "system.onshore",
                "--role", "designer", "--actor", "des.1",
                "--data", json.dumps({"maop_bar": 155}),
                "--rationale", "Unguarded write", "--evidence", "statement:test", check=False,
            )
            assert_rejected_result(self, no_guard, "RULE.stale_read_protection_revision_requires_expected_version")
            self.assertIn("stale-read", no_guard.stderr.lower())

            # C6: revising system.onshore without CR is STILL blocked even after baseline.offshore_v1!
            no_cr = run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "system.onshore",
                "--role", "designer", "--actor", "des.1", "--if-match", "1",
                "--data", json.dumps({"maop_bar": 155}),
                "--rationale", "No CR", "--evidence", "statement:test", check=False,
            )
            assert_rejected_result(self, no_cr, "RULE.under_change_control_since_baseline_revision_requires")
            self.assertIn("baseline.onshore_v1", no_cr.stderr)

            # C1: CR scoped ONLY to field maop_bar
            run_sot(
                root, "cr", "create", "cr.maop", "--targets", "system.onshore", "--fields", "maop_bar",
                "--role", "designer", "--actor", "des.1", "--rationale", "Update MAOP only",
            )
            run_sot(
                root, "cr", "transition", "cr.maop", "--to", "approved",
                "--role", "lead_eng", "--actor", "lead.b", "--rationale", "Approve MAOP CR",
            )

            # Editing temp_c under cr.maop -> BLOCKED (field not in CR scope!)
            bad_fld = run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "system.onshore",
                "--role", "designer", "--actor", "des.1", "--expected-version", "1",
                "--change-request", "cr.maop",
                "--data", json.dumps({"temp_c": 55}),
                "--rationale", "Sneak temp_c edit", "--evidence", "change_request:cr.maop", check=False,
            )
            assert_rejected_result(self, bad_fld, "RULE.change_request")
            self.assertIn("temp_c", bad_fld.stderr)

            # Editing maop_bar under cr.maop with --expected-version 1 -> SUCCEEDS
            run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "system.onshore",
                "--role", "designer", "--actor", "des.1", "--expected-version", "1",
                "--change-request", "cr.maop",
                "--data", json.dumps({"maop_bar": 155}),
                "--rationale", "Apply approved MAOP", "--evidence", "change_request:cr.maop",
            )

            # C2: create overlapping open CR on system.onshore.maop_bar -> detected in view changes & view suspect!
            run_sot(
                root, "cr", "create", "cr.maop_overlap", "--targets", "system.onshore", "--fields", "maop_bar",
                "--role", "designer", "--actor", "des.2", "--rationale", "Competing MAOP change",
            )
            ch = json.loads(run_sot(root, "view", "changes", "--format", "json").stdout)
            self.assertTrue(len(ch["overlapping_crs"]) >= 1)
            susp_ov = json.loads(run_sot(root, "view", "suspect", "--format", "json").stdout)
            self.assertIn("overlapping_change_request", {it["kind"] for it in susp_ov["items"]})

            # C3: reject cr.maop after partial implementation -> flagged in view suspect & view changes!
            run_sot(
                root, "cr", "transition", "cr.maop", "--to", "rejected",
                "--role", "lead_eng", "--actor", "lead.b", "--rationale", "Reject after partial impl",
            )
            susp = json.loads(run_sot(root, "view", "suspect", "--format", "json").stdout)
            kinds = {it["kind"] for it in susp["items"]}
            self.assertIn("cr_partial_implementation_rejected", kinds)

    def test_04_owners_pipe_waiver_scenario_end_to_end(self):
        """W1-W8, C5: owner's pipe sizing scenario (normal passes, max waived with condition, calc grows, expires, CR fixes & closes)."""
        with tempfile.TemporaryDirectory() as td:
            root = _init_gov_store(td)
            calcs_dir = os.path.join(root, "calcs")
            os.makedirs(calcs_dir, exist_ok=True)
            with open(os.path.join(calcs_dir, "pipe_sizing.py"), "w", encoding="utf-8") as f:
                f.write(
                    "import json, sys\n"
                    "inp = json.load(sys.stdin)\n"
                    "ent = inp['entities']['system.flow_basis']['data']\n"
                    "norm_id = ent.get('norm_min_id_in', 1.75)\n"
                    "max_id = ent.get('max_min_id_in', 1.90)\n"
                    "json.dump({'status': 'ok', 'normal_min_id_in': norm_id, 'max_min_id_in': max_id}, sys.stdout)\n"
                )

            # Seed flow basis & purchased pipe (1.80 in ID): meets normal (1.75), fails max (1.90)
            run_sot(
                root, "propose", "--type", "entity.created", "--subject", "system.flow_basis",
                "--kind", "system", "--title", "Flow Basis", "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"norm_min_id_in": 1.75, "max_min_id_in": 1.90}),
                "--rationale", "Initial flow basis", "--evidence", "statement:bod",
            )
            run_sot(
                root, "propose", "--type", "entity.created", "--subject", "assembly.pipe",
                "--kind", "assembly", "--title", "Supply Pipe", "--role", "procurement", "--actor", "proc.1",
                "--data", json.dumps({"id_in": 1.80, "max_flow_m3_h": 115}),
                "--rationale", "Purchased pipe PO-101", "--evidence", "document:PO-101",
            )
            run_sot(
                root, "propose", "--type", "input_set.defined", "--subject", "live-all",
                "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"kind": "baseline", "members": "*"}),
                "--rationale", "Live input set", "--evidence", "statement:live",
            )
            run_sot(
                root, "bind-calc", "--id", "calc.pipe_sizing", "--input-set", "live-all",
                "--tool", "pipe_sizing", "--tool-version", "1.0", "--input", "id:system.flow_basis",
                "--role", "lead_eng", "--actor", "lead.a", "--rationale", "Bind pipe sizing",
            )
            run_sot(root, "recompute", "--input-set", "live-all", "--binding", "calc.pipe_sizing", "--role", "lead_eng", "--actor", "lead.a", "--rationale", "Initial run")

            # Requirement with TWO operating cases: normal & max
            run_legacy_verification(
                root, "propose", "--type", "requirement.defined", "--subject", "requirement.pipe_id",
                "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({
                    "statement": "Purchased pipe ID must meet calculated minimum for normal and max flow",
                    "req_status": "approved",
                    "target": "assembly.pipe",
                    "allocations": [{"subject": "assembly.pipe", "field": "id_in"}],
                    "verification": {"method": "analysis", "status": "passed", "verified_req_version": 1},
                    "constraints": [
                        {"field": "id_in", "op": "gte_ref", "value": "calc:calc.pipe_sizing:normal_min_id_in", "case": "normal"},
                        {"field": "id_in", "op": "gte_ref", "value": "calc:calc.pipe_sizing:max_min_id_in", "case": "max"},
                    ],
                }),
                "--rationale", "Pipe sizing requirement", "--evidence", "statement:bod",
            )

            # Condition requirement: max_flow_m3_h <= 120
            run_sot(
                root, "propose", "--type", "requirement.defined", "--subject", "requirement.limit_max_flow",
                "--role", "safety_reviewer", "--actor", "hse.1",
                "--data", json.dumps({
                    "statement": "Waiver operating condition: limit max flow <= 120 m3/h",
                    "req_status": "approved",
                    "target": "assembly.pipe",
                    "constraints": [{"field": "max_flow_m3_h", "op": "<=", "value": 120}],
                }),
                "--rationale", "Waiver condition", "--evidence", "statement:waiver-cond",
            )

            # Without waiver: validate flags max case only
            v_pre = json.loads(run_sot(root, "validate", "--json", check=False).stdout)
            all_pre = (v_pre.get("errors") or []) + (v_pre.get("warnings") or [])
            self.assertTrue(any("requirement.pipe_id" in m for m in all_pre), f"v_pre={v_pre}")

            # Grant scoped waiver for max case only (by safety_reviewer, requested_by proc.1)
            run_sot(
                root, "waiver", "grant", "waiver.pipe_max_flow",
                "--requirement", "requirement.pipe_id",
                "--subject", "assembly.pipe", "--field", "id_in", "--cases", "max",
                "--basis", json.dumps({
                    "calc_binding": "calc.pipe_sizing",
                    "output": "max_min_id_in",
                    "required": 1.90,
                    "actual": 1.80,
                }),
                "--conditions", "requirement.limit_max_flow",
                "--residual-risk", "Reduced capacity if flow limiter fails",
                "--expires-at", "2027-03-31",
                "--requested-by", "proc.1",
                "--role", "safety_reviewer", "--actor", "hse.1",
                "--rationale", "Accept 1.80 in pipe for max flow with flow limiter <= 120 m3/h",
            )

            # Active waiver: validate has 0 requirement warnings; traceability shows waiver & never counts as verified_clean!
            v_act = json.loads(run_sot(root, "validate", "--json").stdout)
            self.assertFalse(any("requirement.pipe_id" in w for w in v_act["warnings"]), v_act["warnings"])
            w_list = json.loads(run_sot(root, "waiver", "list", "--eval-time", "2026-12-29T12:00:00+00:00").stdout)
            self.assertEqual(w_list["waivers"][0]["state"], "active")
            tr = json.loads(run_sot(root, "view", "traceability", "--format", "json").stdout)
            pipe_row = [r for r in tr["rows"] if r["requirement_id"] == "requirement.pipe_id"][0]
            self.assertEqual(pipe_row["waivers"][0]["state"], "active")
            self.assertEqual(tr["summary"]["verified_clean"], 0)

            # Break condition (max_flow_m3_h = 140 > 120) -> needs_reapproval + waiver_condition_violated!
            run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "assembly.pipe",
                "--role", "designer", "--actor", "des.1",
                "--data", json.dumps({"max_flow_m3_h": 140}),
                "--rationale", "Flow exceeds limiter", "--evidence", "statement:ops",
            )
            susp_cond = json.loads(run_sot(root, "view", "suspect", "--format", "json").stdout)
            self.assertIn("waiver_condition_violated", {it["kind"] for it in susp_cond["items"]})

            # Restore flow to 115, then worsen calc min from 1.90 -> 2.10 -> needs_reapproval + waiver_basis_changed!
            run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "assembly.pipe",
                "--role", "designer", "--actor", "des.1",
                "--data", json.dumps({"max_flow_m3_h": 115}),
                "--rationale", "Restore flow within limiter", "--evidence", "statement:ops",
            )
            run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "system.flow_basis",
                "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"max_min_id_in": 2.10}),
                "--rationale", "Max flow calc grew to 2.10 in", "--evidence", "statement:calc",
            )
            run_sot(root, "propose", "--type", "input_set.defined", "--subject", "live-v2", "--role", "lead_eng", "--actor", "lead.a", "--data", json.dumps({"kind": "baseline", "members": "*"}), "--rationale", "Updated live input set", "--evidence", "statement:calc")
            run_sot(root, "bind-calc", "--id", "calc.pipe_sizing", "--input-set", "live-v2", "--tool", "pipe_sizing", "--tool-version", "1.0", "--input", "id:system.flow_basis", "--rebind", "--role", "lead_eng", "--actor", "lead.a", "--rationale", "Rebind to live-v2")
            run_sot(root, "recompute", "--input-set", "live-v2", "--binding", "calc.pipe_sizing", "--role", "lead_eng", "--actor", "lead.a", "--rationale", "Recompute at 2.10")
            w_grow = json.loads(run_sot(root, "waiver", "list", "--eval-time", "2026-12-29T12:00:00+00:00").stdout)
            self.assertEqual(w_grow["waivers"][0]["state"], "needs_reapproval")
            susp_grow = json.loads(run_sot(root, "view", "suspect", "--format", "json").stdout)
            self.assertIn("waiver_basis_changed", {it["kind"] for it in susp_grow["items"]})

            # Expiry check at 2027-04-15 -> expired!
            w_exp = json.loads(run_sot(root, "waiver", "list", "--eval-time", "2027-04-15T00:00:00+00:00").stdout)
            self.assertEqual(w_exp["waivers"][0]["state"], "expired")

            # CR upsizes pipe to 2.20 in (>= 2.10) -> ready_to_close!
            run_sot(root, "cr", "create", "cr.upsize", "--targets", "assembly.pipe", "--role", "designer", "--actor", "des.1", "--rationale", "Upsize pipe to 2.20 in")
            run_sot(root, "cr", "transition", "cr.upsize", "--to", "approved", "--role", "lead_eng", "--actor", "lead.b", "--rationale", "Approve upsize")
            run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "assembly.pipe",
                "--role", "procurement", "--actor", "proc.1", "--change-request", "cr.upsize",
                "--data", json.dumps({"id_in": 2.20}),
                "--rationale", "Ordered 2.20 in pipe", "--evidence", "change_request:cr.upsize",
            )
            w_ready = json.loads(run_sot(root, "waiver", "list", "--eval-time", "2026-12-29T12:00:00+00:00").stdout)
            self.assertEqual(w_ready["waivers"][0]["state"], "ready_to_close", f"w_ready={w_ready}, val={run_sot(root, 'validate', '--json', check=False).stdout}")

            # Close waiver linking cr.upsize -> closed!
            run_sot(
                root, "waiver", "close", "waiver.pipe_max_flow", "--fixing-cr", "cr.upsize",
                "--role", "safety_reviewer", "--actor", "hse.1", "--rationale", "Upsized pipe resolves max-flow violation",
            )
            w_closed = json.loads(run_sot(root, "waiver", "list").stdout)
            self.assertEqual(w_closed["waivers"][0]["state"], "closed")
            self.assertEqual(w_closed["waivers"][0]["fixing_cr"], "cr.upsize")

            # view waivers renders cleanly in both JSON and Markdown
            vw = json.loads(run_sot(root, "view", "waivers", "--format", "json").stdout)
            self.assertEqual(vw["summary"]["closed"], 1)
            self.assertIn("Scoped Waivers", run_sot(root, "view", "waivers").stdout)

    def test_05_fresh_provenance_and_protect_sourced_fields(self):
        """V3, V4: fresh provenance required on value change in strict mode; nonexistent decision_ref & provenance downgrade blocked."""
        with tempfile.TemporaryDirectory() as td:
            root = _init_gov_store(td, extra_manifest={
                "require_field_provenance": "strict",
                "protect_sourced_fields": "require_decision_ref",
            })
            run_sot(
                root, "propose", "--type", "entity.created", "--subject", "system.p1",
                "--kind", "system", "--title", "P1", "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"pressure_bar": 16, "temp_c": 40}),
                "--field-provenance", json.dumps({
                    "pressure_bar": {"kind": "sourced", "origin": "specified", "approver": "lead.a", "sources": [{"document": "doc.bod", "revision": "A"}]},
                    "temp_c": {"kind": "assumed", "rationale": "Initial estimate", "specifier": "lead.a"},
                }),
                "--rationale", "Seed", "--evidence", "document:doc.bod",
            )

            # V3: changing temp_c without refreshing provenance -> rejected in strict mode!
            stale_p = run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "system.p1",
                "--role", "designer", "--actor", "des.1",
                "--data", json.dumps({"temp_c": 50}),
                "--rationale", "Change temp without provenance", "--evidence", "statement:test", check=False,
            )
            assert_rejected_result(self, stale_p, "RULE.field_value_changed_without_refreshing_field_provenance_provide")
            self.assertIn("refreshing field_provenance", stale_p.stderr)

            # V4a: overwriting sourced field with nonexistent decision_ref -> rejected!
            bad_dref = run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "system.p1",
                "--role", "lead_eng", "--actor", "lead.b",
                "--data", json.dumps({"pressure_bar": 18}),
                "--field-provenance", json.dumps({
                    "pressure_bar": {"kind": "sourced", "sources": [{"document": "doc.bod", "revision": "B"}], "decision_ref": "decision.does_not_exist"}
                }),
                "--rationale", "Fake decision ref", "--evidence", "statement:test", check=False,
            )
            assert_rejected_result(self, bad_dref, "RULE.decision_ref_does_not_reference_existing_entity_event")
            self.assertIn("does not reference an existing", bad_dref.stderr)

            # V4b: provenance-only downgrade (sourced -> assumed without changing value) without decision_ref -> rejected!
            bad_dg = run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "system.p1",
                "--role", "lead_eng", "--actor", "lead.b",
                "--data", json.dumps({}),
                "--field-provenance", json.dumps({
                    "pressure_bar": {"kind": "assumed", "rationale": "Downgrade to assumed"}
                }),
                "--rationale", "Sneak downgrade", "--evidence", "statement:test", check=False,
            )
            assert_rejected_result(self, bad_dg, "RULE.cannot_sourced_field_without_non_empty_decision_ref")
            self.assertIn("downgrade provenance", bad_dg.stderr)

    def test_06_calc_live_currency_r3_r4_and_transitive_impact(self):
        """K5, R3, R4, C9: pinned vs live calc currency, verification suspect on design change, parent->child propagation & cycle check, multi-hop impact."""
        with tempfile.TemporaryDirectory() as td:
            root = _init_gov_store(td)
            calcs_dir = os.path.join(root, "calcs")
            os.makedirs(calcs_dir, exist_ok=True)
            with open(os.path.join(calcs_dir, "k5_calc.py"), "w", encoding="utf-8") as f:
                f.write(
                    "import json, sys\n"
                    "inp = json.load(sys.stdin)\n"
                    "q = inp['entities']['system.s1']['data']['flow']\n"
                    "json.dump({'status': 'ok', 'outputs': {'min_d': round(q * 0.1, 3)}}, sys.stdout)\n"
                )
            run_sot(
                root, "propose", "--type", "entity.created", "--subject", "system.s1",
                "--kind", "system", "--title", "S1", "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"flow": 10, "d": 1.5}),
                "--rationale", "Seed S1", "--evidence", "statement:s1",
            )
            run_sot(
                root, "propose", "--type", "entity.created", "--subject", "assembly.a2",
                "--role", "lead_eng", "--actor", "lead.a",
                "--payload", json.dumps({"kind": "assembly", "title": "A2", "refs": ["system.s1"], "data": {"x": 1}}),
                "--rationale", "Hop 1", "--evidence", "statement:a2",
            )
            run_sot(
                root, "propose", "--type", "entity.created", "--subject", "assembly.a3",
                "--role", "lead_eng", "--actor", "lead.a",
                "--payload", json.dumps({"kind": "assembly", "title": "A3", "refs": ["assembly.a2"], "data": {"y": 2}}),
                "--rationale", "Hop 2", "--evidence", "statement:a3",
            )

            # C9: transitive impact from system.s1 reaches 2-hop assembly.a3!
            imp = json.loads(run_sot(root, "impact", "system.s1", "--json").stdout)
            ref_ids = {r["id"] for r in imp["referencing_entities"]}
            self.assertIn("assembly.a2", ref_ids)
            self.assertIn("assembly.a3", ref_ids)
            self.assertGreaterEqual(imp["max_depth"], 2)

            # K5: bind calc to PINNED input set (system.s1@v1), run, then revise live system.s1 -> pinned fresh, live not_current!
            run_sot(
                root, "propose", "--type", "input_set.defined", "--subject", "pinned-v1",
                "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"kind": "baseline", "members": {"system.s1": 1}}),
                "--rationale", "Pinned input set", "--evidence", "statement:pin",
            )
            run_sot(
                root, "bind-calc", "--id", "calc.k5", "--input-set", "pinned-v1",
                "--tool", "k5_calc", "--tool-version", "1.0", "--input", "id:system.s1",
                "--role", "lead_eng", "--actor", "lead.a", "--rationale", "Bind K5",
            )
            run_sot(root, "recompute", "--input-set", "pinned-v1", "--binding", "calc.k5", "--role", "lead_eng", "--actor", "lead.a", "--rationale", "Run K5")
            run_legacy_verification(
                root, "propose", "--type", "requirement.defined", "--subject", "requirement.parent",
                "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({
                    "req_status": "approved",
                    "target": "system.s1",
                    "allocations": [{"subject": "system.s1", "field": "d"}],
                    "verification": {"method": "analysis", "status": "passed", "verified_req_version": 1},
                    "constraints": [{"field": "d", "op": "gte_ref", "value": "calc:calc.k5:min_d"}],
                }),
                "--rationale", "Parent req", "--evidence", "statement:p",
            )
            run_sot(
                root, "propose", "--type", "requirement.defined", "--subject", "requirement.child",
                "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"req_status": "approved", "parent_id": "requirement.parent"}),
                "--rationale", "Child req", "--evidence", "statement:c",
            )

            # Revise live system.s1.flow -> calc.k5 is pinned=fresh, live=not_current; requirement.parent verification becomes suspect (R4)!
            run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "system.s1",
                "--role", "designer", "--actor", "des.1",
                "--data", json.dumps({"flow": 20}),
                "--rationale", "Live flow doubled", "--evidence", "statement:live",
            )
            stale_out = json.loads(run_sot(root, "check-stale", "--json").stdout)
            k5_st = [b for b in stale_out["bindings"] if b["binding"] == "calc.k5"][0]
            self.assertEqual(k5_st["pinned_freshness"], "fresh")
            self.assertEqual(k5_st["live_freshness"], "not_current")

            val_k5 = json.loads(run_sot(root, "validate", "--json").stdout)
            self.assertTrue(any("unverified (calc not current)" in w for w in val_k5["warnings"]), val_k5["warnings"])

            # R3: revise parent requirement -> child flagged with parent_requirement_changed
            run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "requirement.parent",
                "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"statement": "Updated parent statement"}),
                "--rationale", "Update parent", "--evidence", "statement:p2",
            )
            susp = json.loads(run_sot(root, "view", "suspect", "--format", "json").stdout)
            skinds = {it["kind"] for it in susp["items"]}
            self.assertIn("requirement_verification", skinds)
            self.assertIn("parent_requirement_changed", skinds)

            # R3: parent_id cycle fails validate
            cyc_res = run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "requirement.parent",
                "--role", "lead_eng", "--actor", "lead.a",
                "--data", json.dumps({"parent_id": "requirement.child"}),
                "--rationale", "Create cycle", "--evidence", "statement:cyc", check=False,
            )
            assert_rejected_result(self, cyc_res, "RULE.requirement_parent_id_cycle_detected")
            self.assertIn("cycle", cyc_res.stderr.lower())


if __name__ == "__main__":
    unittest.main()
