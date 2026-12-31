"""Tests for clean-room governance features: FR-16, FR-25, FR-22, FR-08, FR-26."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sot_pkg import core, gov_principals, gov_rules, mcp_http
from sot_pkg.schema_check import append_event


try:  # noqa: E402
    from tests.rejection_helpers import assertRejected, assert_rejected_result
except ModuleNotFoundError as _test_import_error:
    if _test_import_error.name not in ('tests', 'tests.rejection_helpers'):
        raise
    from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_cli(store, *args, env=None):
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(
        [sys.executable, str(ROOT / "sot.py"), "--root", str(store), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=merged_env,
    )


def init_store(tmp):
    store = os.path.join(tmp, "store")
    p = run_cli(store, "init", store, "--name", "cr-gov-test", "--title", "CR Governance Test")
    assert p.returncode == 0, p.stdout + p.stderr
    # Grant reviewer propose+verify+read permissions and contributor propose+read
    mpath = os.path.join(store, "manifest.json")
    with open(mpath, encoding="utf-8") as f:
        m = json.load(f)
    m.setdefault("permissions", {})
    m["permissions"]["reviewer"] = ["read", "propose", "resolve", "verify"]
    m["permissions"]["contributor"] = ["read", "propose"]
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2)
    return store


def write_principals(tmp):
    pfile = os.path.join(tmp, "principals.json")
    data = {
        "tokens": {
            "tok-human-cpl": {
                "actor": "alice.cpl",
                "role": "reviewer",
                "principal_type": "human",
                "party": "CPL_OPP",
            },
            "tok-human-ngc": {
                "actor": "bob.ngc",
                "role": "reviewer",
                "principal_type": "human",
                "party": "NGC_TS",
            },
            "tok-agent-bot": {
                "actor": "design.agent",
                "role": "reviewer",
                "principal_type": "agent",
                "party": "CPL_OPP",
            },
        }
    }
    with open(pfile, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return pfile


class TestCleanRoomGovernance(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sot_cr_gov_")
        self.store = init_store(self.tmp)
        self.pfile = write_principals(self.tmp)
        self._orig_root = core.ROOT
        core.set_root(self.store)
        gov_principals.clear_principal_context()

    def tearDown(self):
        gov_principals.clear_principal_context()
        core.set_root(self._orig_root)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _propose_entity(self, sid, kind, title, data, role="contributor", status="Preliminary", tags=None, refs=None):
        p = run_cli(
            self.store, "propose",
            "--type", "entity.created",
            "--subject", sid,
            "--role", role,
            "--actor", f"{role}.bot",
            "--status", status,
            "--rationale", f"Create {sid}",
            "--payload", json.dumps({
                "kind": kind,
                "title": title,
                "data": data,
                "tags": tags or [],
                "refs": refs or [],
            }),
        )
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p

    # -------- FR-16: Rejected Alternatives --------

    def test_fr16_rejected_alternative_lifecycle_query_and_orientation(self):
        self._propose_entity("system.wells", "system", "Offshore Injection Wells", {})
        self._propose_entity("decision.well_sizing", "decision", "Well sizing", {"selected": "3 x 5-1/2 in OD"}, refs=["system.wells"])
        # Schema validation rejects missing required fields with FR-16.schema
        bad = run_cli(
            self.store, "propose",
            "--type", "entity.created", "--subject", "ra.bad",
            "--role", "contributor", "--rationale", "bad ra",
            "--payload", json.dumps({"kind": "rejected_alternative", "title": "Bad", "data": {"option": "4.5 in"}}),
        )
        assert_rejected_result(self, bad, "FR-16.schema")
        self.assertIn("[FR-16.schema]", bad.stdout + bad.stderr)

        # Valid rejected_alternative via CLI
        ok = run_cli(
            self.store, "rejected-alt", "add", "ra.tubing_4_5in",
            "--option", "1 x 4-1/2 in OD tubing well",
            "--reason", "Does not eliminate two-phase CO2 during start-up",
            "--evidence-ref", "K05.pdf §3.23 (p.33)",
            "--decider", "NGC Wells FEED Team",
            "--phase", "FEED",
            "--decision-ref", "decision.well_sizing",
            "--reopen-condition", "Continuous turndown below 0.58 MTPA without start-up transients",
            "--subsystem", "system.wells",
            "--topic", "well_tubing",
            "--role", "contributor",
        )
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

        # Queryable by subsystem, decision, topic, and text
        q = run_cli(self.store, "rejected-alt", "query", "--subsystem", "system.wells", "--query", "4-1/2")
        self.assertEqual(q.returncode, 0, q.stdout + q.stderr)
        qdata = json.loads(q.stdout)
        self.assertEqual(qdata["count"], 1)
        self.assertEqual(qdata["rejected_alternatives"][0]["subject"], "ra.tubing_4_5in")
        self.assertEqual(qdata["rejected_alternatives"][0]["decision_ref"], "decision.well_sizing")

        # Appears in cold-start orientation (discover --json)
        disc = run_cli(self.store, "discover", "--json")
        self.assertEqual(disc.returncode, 0, disc.stdout + disc.stderr)
        ddata = json.loads(disc.stdout)
        self.assertIn("governance_v2", ddata)
        self.assertEqual(len(ddata["governance_v2"]["rejected_alternatives"]), 1)

        # Appears in phase handover output (JSON and Markdown)
        ho_j = run_cli(self.store, "handover", "--scope", "system.wells", "--json")
        self.assertEqual(ho_j.returncode, 0, ho_j.stdout + ho_j.stderr)
        hdata = json.loads(ho_j.stdout)
        self.assertEqual(len(hdata["rejected_alternatives"]), 1)
        ho_m = run_cli(self.store, "handover", "--scope", "system.wells")
        self.assertEqual(ho_m.returncode, 0, ho_m.stdout + ho_m.stderr)
        self.assertIn("ra.tubing_4_5in", ho_m.stdout)
        self.assertIn("4-1/2 in OD tubing", ho_m.stdout)

    # -------- FR-25: Hold Items with blocks[] --------

    def test_fr25_hold_item_blocks_approval_closure_and_verification(self):
        self._propose_entity("equip.valve_tp13", "assembly", "TP-13 Valve", {"design_pressure_barg": 148.5})
        # Create a requirement with a verification plan targeting equip.valve_tp13
        req_payload = {
            "kind": "requirement",
            "title": "Valve pressure rating",
            "refs": ["equip.valve_tp13"],
            "data": {
                "target": "equip.valve_tp13",
                "constraints": [{"field": "design_pressure_barg", "op": ">=", "value": 140}],
                "verification_plans": [{"id": "vp1", "method": "inspection"}],
            },
        }
        p_req = run_cli(
            self.store, "propose", "--type", "requirement.defined", "--subject", "req.valve_p",
            "--role", "contributor", "--actor", "arch.1", "--rationale", "define req",
            "--payload", json.dumps(req_payload),
        )
        self.assertEqual(p_req.returncode, 0, p_req.stdout + p_req.stderr)

        # Schema check rejects empty blocks
        bad_h = run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "hold.bad",
            "--role", "reviewer", "--rationale", "bad hold",
            "--payload", json.dumps({"kind": "hold_item", "title": "Bad", "data": {"blocks": [], "owner": "lead"}}),
        )
        assert_rejected_result(self, bad_h, "FR-25.schema")
        self.assertIn("[FR-25.schema]", bad_h.stdout + bad_h.stderr)

        # Place open hold_item blocking equip.valve_tp13
        h_add = run_cli(
            self.store, "hold", "add", "hold.thermal_relief",
            "--blocks", "equip.valve_tp13",
            "--owner", "NGCL Process Lead",
            "--hold-kind", "HOLD",
            "--closure-phase", "Detailed Design",
            "--reason", "Add thermal relief valve between TP-13 and downstream isolation valve",
            "--role", "reviewer",
        )
        self.assertEqual(h_add.returncode, 0, h_add.stdout + h_add.stderr)

        # 1. Approval on blocked entity rejected with FR-25.hold_blocks_approval
        app = run_cli(self.store, "approve", "equip.valve_tp13", "--role", "reviewer", "--rationale", "try approve")
        assert_rejected_result(self, app, "FR-25.hold_blocks_approval")
        self.assertIn("[FR-25.hold_blocks_approval]", app.stdout + app.stderr)

        # 2. Closing / marking Approved on blocked entity rejected with FR-25.hold_blocks_closure
        st_chg = run_cli(
            self.store, "propose", "--type", "status.changed", "--subject", "equip.valve_tp13",
            "--role", "reviewer", "--status", "Verified", "--rationale", "try close",
            "--payload", json.dumps({"status": "Verified"}),
        )
        assert_rejected_result(self, st_chg, "FR-25.hold_blocks_closure")
        self.assertIn("[FR-25.hold_blocks_closure]", st_chg.stdout + st_chg.stderr)

        # 3. Verification (vv.recorded pass) on requirement linked to blocked target rejected with FR-25.hold_blocks_verification
        vv_p = run_cli(
            self.store, "propose", "--type", "vv.recorded", "--subject", "req.valve_p",
            "--role", "reviewer", "--actor", "verifier.2", "--rationale", "verify req",
            "--payload", json.dumps({
                "plan_id": "vp1", "method": "inspection", "result": "pass",
                "evidence": [{"kind": "document", "ref": "doc.insp_1"}],
            }),
        )
        assert_rejected_result(self, vv_p, "FR-25.hold_blocks_verification")
        self.assertIn("[FR-25.hold_blocks_verification]", vv_p.stdout + vv_p.stderr)

        # 4. may-write preflight reports the hold_item
        mw = run_cli(self.store, "may-write", "equip.valve_tp13", "--role", "reviewer", "--json")
        self.assertEqual(mw.returncode, 0, mw.stdout + mw.stderr)
        mw_data = json.loads(mw.stdout)
        self.assertEqual(mw_data["decision"], "denied")
        self.assertTrue(any("FR-25.hold_blocks_write" in r for r in mw_data["reasons"]))

        # 5. Unauthorized contributor cannot close hold_item
        bad_close = run_cli(self.store, "hold", "close", "hold.thermal_relief", "--role", "contributor", "--rationale", "bypass")
        assert_rejected_result(self, bad_close, "FR-25.hold_release_unauthorized")
        self.assertIn("[FR-25.hold_release_unauthorized]", bad_close.stdout + bad_close.stderr)

        # 6. Authorized reviewer closes hold_item -> approval & status transition now succeed
        good_close = run_cli(self.store, "--principals-file", self.pfile, "--principal-token", "tok-human-cpl", "hold", "close", "hold.thermal_relief", "--role", "reviewer", "--rationale", "TRV added on P&ID")
        self.assertEqual(good_close.returncode, 0, good_close.stdout + good_close.stderr)

        app2 = run_cli(self.store, "approve", "equip.valve_tp13", "--role", "reviewer", "--rationale", "approved after hold clear")
        self.assertEqual(app2.returncode, 0, app2.stdout + app2.stderr)

    # -------- FR-22: Human vs. Agent Principal Enforcement & Bypass Audit --------

    def test_fr22_human_principal_required_and_bypass_logged(self):
        self._propose_entity(
            "safety.hipps_setpoint", "system", "HIPPS Setpoint",
            {"setpoint_barg": 148.5, "approval_tier": "safety_critical"},
            tags=["safety_critical"],
        )
        log_before = Path(self.store, "events", "events.jsonl").read_text(encoding="utf-8")

        # 1. Default CLI (agent / self_asserted) approval rejected and logged
        r1 = run_cli(self.store, "approve", "safety.hipps_setpoint", "--role", "reviewer", "--actor", "auto.agent", "--rationale", "looks good")
        assert_rejected_result(self, r1, "FR-22.human_principal_required")
        self.assertIn("[FR-22.human_principal_required]", r1.stdout + r1.stderr)
        self.assertIn("[FR-22.token_bound_assurance_required]", r1.stdout + r1.stderr)

        # 2. Token-bound AGENT principal rejected
        r2 = run_cli(
            self.store, "--principals-file", self.pfile, "--principal-token", "tok-agent-bot",
            "approve", "safety.hipps_setpoint", "--role", "reviewer", "--rationale", "agent token try",
        )
        assert_rejected_result(self, r2, "FR-22.human_principal_required")
        self.assertIn("[FR-22.human_principal_required]", r2.stdout + r2.stderr)

        # 3. Self-asserted human principal (programmatic, NOT token_bound) rejected
        with assertRejected(self, "FR-22.identity_binding", legacy_regex=r"FR-22.(token_bound_assurance_required|identity_binding)"):
            append_event({
                "type": "approval.recorded",
                "subject": "safety.hipps_setpoint",
                "actor": "spoof.human",
                "role": "reviewer",
                "principal_type": "human",
                "actor_assurance": "self_asserted",
                "status": "Preliminary",
                "rationale": "self asserted human",
                "payload": {"decision": "approved"},
            })

        # Main ledger unchanged after all 3 bypass attempts!
        self.assertEqual(log_before, Path(self.store, "events", "events.jsonl").read_text(encoding="utf-8"))

        # Bypass audit log recorded all 3 attempts!
        aud = run_cli(self.store, "governance-audit", "--json")
        self.assertEqual(aud.returncode, 0, aud.stdout + aud.stderr)
        aud_data = json.loads(aud.stdout)
        self.assertGreaterEqual(aud_data["count"], 3)
        rules = {r["rule"] for r in aud_data["bypass_attempts"]}
        self.assertIn("FR-22.human_principal_required", rules)
        self.assertIn("FR-22.token_bound_assurance_required", rules)

        # 4. Spoofing actor with human token rejected fail-closed
        r_spoof = run_cli(
            self.store, "--principals-file", self.pfile, "--principal-token", "tok-human-cpl",
            "approve", "safety.hipps_setpoint", "--role", "reviewer", "--actor", "someone.else", "--rationale", "spoof",
        )
        assert_rejected_result(self, r_spoof, "FR-22.identity_binding")
        self.assertIn("[FR-22.identity_binding]", r_spoof.stdout + r_spoof.stderr)

        # 5. Token-bound HUMAN principal succeeds!
        r_ok = run_cli(
            self.store, "--principals-file", self.pfile, "--principal-token", "tok-human-cpl",
            "approve", "safety.hipps_setpoint", "--role", "reviewer", "--rationale", "Signed off after SIL-3 review",
        )
        self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)

        # 6. mcp_http.load_principals preserves principal_type and party
        loaded = mcp_http.load_principals(self.pfile)
        self.assertEqual(loaded["tok-human-cpl"]["principal_type"], "human")
        self.assertEqual(loaded["tok-human-cpl"]["party"], "CPL_OPP")
        self.assertEqual(loaded["tok-agent-bot"]["principal_type"], "agent")

    # -------- FR-08: Interface Boundary & Dual-Party Approval --------

    def test_fr08_interface_boundary_dual_party_approval(self):
        self._propose_entity("spec.tp13_export", "system", "TP-13 Export Spec", {"max_pressure_barg": 148.5})

        # Invalid interface_boundary (< 2 parties) rejected
        bad_if = run_cli(
            self.store, "interface", "add", "if.bad",
            "--party-name", "CPL_OPP", "--target", "spec.tp13_export", "--role", "contributor",
        )
        assert_rejected_result(self, bad_if, "FR-08.interface_boundary_schema")
        self.assertIn("[FR-08.interface_boundary_schema]", bad_if.stdout + bad_if.stderr)

        # Valid dual-party interface_boundary
        ok_if = run_cli(
            self.store, "interface", "add", "if.tp13",
            "--point", "TP-13",
            "--party-name", "CPL_OPP", "--party-name", "NGC_TS",
            "--target", "spec.tp13_export",
            "--protective-device", "SIL-rated GPU protection",
            "--protective-device", "Drax AGI electro-hydraulic isolation valve",
            "--role", "contributor",
        )
        self.assertEqual(ok_if.returncode, 0, ok_if.stdout + ok_if.stderr)

        # Revising controlled target with 0 approvals -> rejected
        rev0 = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "spec.tp13_export",
            "--role", "reviewer", "--rationale", "unilateral edit",
            "--payload", json.dumps({"data": {"max_pressure_barg": 150.0}}),
        )
        assert_rejected_result(self, rev0, "FR-08.dual_party_approval_required")
        self.assertIn("[FR-08.dual_party_approval_required]", rev0.stdout + rev0.stderr)

        # Party 1 (CPL_OPP) human token-bound approval
        app1 = run_cli(
            self.store, "--principals-file", self.pfile, "--principal-token", "tok-human-cpl",
            "approve", "spec.tp13_export", "--role", "reviewer", "--rationale", "CPL approves 150 barg",
        )
        self.assertEqual(app1.returncode, 0, app1.stdout + app1.stderr)

        # Still rejected with only 1 party approved (NGC_TS missing)
        rev1 = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "spec.tp13_export",
            "--role", "reviewer", "--rationale", "single-party edit",
            "--payload", json.dumps({"data": {"max_pressure_barg": 150.0}}),
        )
        assert_rejected_result(self, rev1, "FR-08.dual_party_approval_required")
        self.assertIn("[FR-08.dual_party_approval_required]", rev1.stdout + rev1.stderr)
        self.assertIn("NGC_TS", rev1.stdout + rev1.stderr)

        # Same actor trying to approve for the second party -> rejected!
        same_actor = run_cli(
            self.store, "--principals-file", self.pfile, "--principal-token", "tok-human-cpl",
            "approve", "spec.tp13_export", "--role", "reviewer", "--party", "NGC_TS", "--rationale", "trying both parties",
        )
        assert_rejected_result(self, same_actor, "FR-22.identity_binding")
        self.assertTrue("[FR-08.distinct_party_approvers_required]" in (same_actor.stdout + same_actor.stderr) or "[FR-22.identity_binding]" in (same_actor.stdout + same_actor.stderr))

        # Party 2 (NGC_TS) distinct human token-bound approval -> revision now SUCCEEDS!
        app2 = run_cli(
            self.store, "--principals-file", self.pfile, "--principal-token", "tok-human-ngc",
            "approve", "spec.tp13_export", "--role", "reviewer", "--rationale", "NGC concurs with 150 barg",
        )
        self.assertEqual(app2.returncode, 0, app2.stdout + app2.stderr)

        rev2 = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "spec.tp13_export",
            "--role", "reviewer", "--rationale", "dual-party approved update",
            "--payload", json.dumps({"data": {"max_pressure_barg": 150.0}}),
        )
        self.assertEqual(rev2.returncode, 0, rev2.stdout + rev2.stderr)

    # -------- FR-26: Per-Subsystem Maturity & Gates --------

    def test_fr26_subsystem_maturity_and_completed_gates(self):
        self._propose_entity("system.offshore_wells", "system", "Offshore Injection Wells", {})

        # Invalid maturity_level rejected with FR-26.invalid_maturity_level
        bad_m = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "system.offshore_wells",
            "--role", "reviewer", "--rationale", "bad maturity",
            "--payload", json.dumps({"data": {"maturity_level": "almost_done"}}),
        )
        assert_rejected_result(self, bad_m, "FR-26.invalid_maturity_level")
        self.assertIn("[FR-26.invalid_maturity_level]", bad_m.stdout + bad_m.stderr)

        # Set valid maturity_level and gates via CLI
        ok_m = run_cli(
            self.store, "maturity", "set", "system.offshore_wells",
            "--level", "feed_complete_hazop",
            "--gate", "HAZID", "--gate", "HAZOP", "--gate", "Wells_RAM_study",
            "--role", "reviewer", "--actor", "lead.eng", "--rationale", "FEED gates done",
        )
        self.assertEqual(ok_m.returncode, 0, ok_m.stdout + ok_m.stderr)

        g_m = run_cli(self.store, "maturity", "get", "system.offshore_wells")
        self.assertEqual(g_m.returncode, 0, g_m.stdout + g_m.stderr)
        gm_data = json.loads(g_m.stdout)
        self.assertEqual(gm_data["maturity_level"], "feed_complete_hazop")
        self.assertEqual([g["gate"] for g in gm_data["completed_gates"]], ["HAZID", "HAZOP", "Wells_RAM_study"])

        # Appears in discover --json and handover
        disc = json.loads(run_cli(self.store, "discover", "--json").stdout)
        self.assertEqual(disc["governance_v2"]["subsystem_maturity"][0]["maturity_level"], "feed_complete_hazop")

    def test_simulate_and_cr_bypass_attempts_blocked(self):
        self._propose_entity("spec.if_param", "system", "Interface Param", {"temp_c": 20, "approval_tier": "safety_critical"})
        self.assertEqual(run_cli(
            self.store, "interface", "add", "if.b1", "--party-name", "P1", "--party-name", "P2",
            "--target", "spec.if_param", "--role", "reviewer",
        ).returncode, 0)
        self.assertEqual(run_cli(
            self.store, "hold", "add", "hold.b1", "--blocks", "spec.if_param",
            "--owner", "lead", "--role", "reviewer",
        ).returncode, 0)
        # Simulate commit trying to revise controlled target fails with FR-08
        sim = {"role": "reviewer", "rationale": "sim bypass", "recompute_affected": False,
               "revisions": [{"subject": "spec.if_param", "data": {"temp_c": 25}}]}
        r_sim = run_cli(self.store, "simulate", "--patch", json.dumps(sim), "--commit", "--allow-warnings")
        assert_rejected_result(self, r_sim, "FR-25.hold_blocks_write")
        self.assertIn("[FR-08.dual_party_approval_required]", r_sim.stdout + r_sim.stderr)

        # CR targeting held + interface + safety_critical entity cannot advance to approved by agent
        self.assertEqual(run_cli(
            self.store, "cr", "create", "cr.bypass", "--title", "Bypass CR",
            "--targets", "spec.if_param", "--role", "reviewer", "--rationale", "open cr",
        ).returncode, 0)
        r_cr = run_cli(
            self.store, "cr", "transition", "cr.bypass", "--to", "approved",
            "--role", "reviewer", "--rationale", "agent approve cr",
        )
        assert_rejected_result(self, r_cr, "FR-25.hold_blocks_closure")
        out = r_cr.stdout + r_cr.stderr
        self.assertIn("[FR-25.hold_blocks_closure]", out)
        self.assertIn("[FR-08.dual_party_approval_required]", out)
        self.assertIn("[FR-22.human_principal_required]", out)

    def test_white_rose_governance_fixture_seeded_examples(self):
        wr = ROOT / "fixtures" / "white-rose-governance"
        self.assertTrue((wr / "manifest.json").is_file())
        q = run_cli(wr, "rejected-alt", "list")
        self.assertEqual(q.returncode, 0, q.stdout + q.stderr)
        qdata = json.loads(q.stdout)
        self.assertEqual(qdata["count"], 5)
        ids = {r["subject"] for r in qdata["rejected_alternatives"]}
        self.assertEqual(ids, {
            "ra.tubing_4_5in", "ra.downhole_choking", "ra.fibre_optic_dts_das",
            "ra.direct_pipe_landfall", "ra.offshore_booster_pumps",
        })
        ho = json.loads(run_cli(wr, "handover", "--json").stdout)
        self.assertEqual(len(ho["rejected_alternatives"]), 5)
        self.assertEqual(len(ho["open_holds"]), 1)
        self.assertEqual(len(ho["interface_boundaries"]), 1)
        self.assertEqual(len(ho["subsystem_maturity"]), 2)
        brief = run_cli(wr, "view", "agent_brief")
        self.assertEqual(brief.returncode, 0, brief.stdout + brief.stderr)
        self.assertIn("Rejected alternatives", brief.stdout)
        self.assertIn("ra.offshore_booster_pumps", brief.stdout)
        self.assertIn("if.tp13_opp_ts", brief.stdout)


if __name__ == "__main__":
    unittest.main()
