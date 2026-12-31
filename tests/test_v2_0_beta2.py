"""Regression tests for v2.0.0-beta.2: P0 governance bypasses, F-01..F-09, and viewer CLI contracts."""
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


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_cli(store, *args, env=None):
    merged_env = dict(os.environ)
    if env:
        merged_env.update(env)
    return subprocess.run(
        [sys.executable, SOT, "--root", str(store), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        env=merged_env,
    )


def read_audit(store):
    p = Path(store) / "events" / "security_audit.jsonl"
    if not p.is_file():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


class TestV2Beta2GovernanceAndContracts(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.store = Path(self._td.name) / "store"
        r = run_cli(self.store, "init", str(self.store), "--title", "Beta2 Test Store")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.pfile = Path(self._td.name) / "principals.json"
        self.pfile.write_text(json.dumps({
            "tok-agent-1": {"actor": "agent-bot", "role": "reviewer", "principal_type": "agent"},
            "tok-human-cpl": {"actor": "alice-cpl", "role": "reviewer", "principal_type": "human", "party": "CPL"},
            "tok-human-ngc": {"actor": "bob-ngc", "role": "reviewer", "principal_type": "human", "party": "NGC"},
        }), encoding="utf-8")

    def tearDown(self):
        self._td.cleanup()

    def _tok(self, tok):
        return ("--principal-token", tok, "--principals-file", str(self.pfile))

    # -------- Bypass 1f (FR-22): Verified safety-critical entity mutation --------

    def test_bypass_1f_fr22_verified_safety_critical_revision_blocked_and_positive_control(self):
        # Human creates & verifies safety-critical entity
        r = run_cli(
            self.store, *self._tok("tok-human-cpl"),
            "propose", "--type", "entity.created", "--subject", "spec.hipps_setpoint",
            "--kind", "system", "--title", "HIPPS Setpoint", "--role", "reviewer", "--status", "Verified",
            "--rationale", "Establish verified HIPPS setpoint",
            "--evidence", "document:K02.pdf#p18",
            "--data", json.dumps({"setpoint": {"v": 235, "unit": "barg"}, "governance_tier": "safety_critical"}),
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

        # Exact 1f repro: token-bound agent entity.revised keeping status=Verified -> MUST BE BLOCKED & LOGGED
        r_bypass = run_cli(
            self.store, *self._tok("tok-agent-1"),
            "propose", "--type", "entity.revised", "--subject", "spec.hipps_setpoint",
            "--role", "reviewer", "--status", "Verified", "--rationale", "Sneaky setpoint change",
            "--data", json.dumps({"setpoint": {"v": 999, "unit": "barg"}}),
        )
        assert_rejected_result(self, r_bypass, "FR-22.human_principal_required", expected_exit=2)
        out = r_bypass.stdout + r_bypass.stderr
        self.assertIn("FR-22.human_principal_required", out)
        self.assertIn("triggered by data.governance_tier='safety_critical'", out)
        audit = read_audit(self.store)
        self.assertTrue(any(rec.get("rule") == "FR-22.human_principal_required" and rec.get("subject") == "spec.hipps_setpoint" for rec in audit))

        # Agent attempting to demote Verified -> Preliminary is also blocked
        r_demote = run_cli(
            self.store, *self._tok("tok-agent-1"),
            "propose", "--type", "status.changed", "--subject", "spec.hipps_setpoint",
            "--role", "reviewer", "--status", "Preliminary", "--rationale", "Try demote first",
        )
        assert_rejected_result(self, r_demote, "FR-22.human_principal_required", expected_exit=2)
        self.assertIn("FR-22.human_principal_required", r_demote.stdout + r_demote.stderr)

        # Positive control: token-bound human can legitimately revise with rationale
        r_ok = run_cli(
            self.store, *self._tok("tok-human-cpl"),
            "propose", "--type", "entity.revised", "--subject", "spec.hipps_setpoint",
            "--role", "reviewer", "--status", "Verified", "--rationale", "Human-approved setpoint update",
            "--evidence", "document:K02.pdf#p19",
            "--data", json.dumps({"setpoint": {"v": 240, "unit": "barg"}}),
        )
        self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
        ent = json.loads(run_cli(self.store, "read", "spec.hipps_setpoint", "--json").stdout)["result"]
        self.assertEqual(ent["data"]["setpoint"]["v"], 240)

    # -------- Bypass 2e (FR-25): Holds block governed writes, allow candidate-posture & metadata-only --------

    def test_bypass_2e_fr25_hold_blocks_data_write_allows_candidate_and_metadata_and_positive_control(self):
        r = run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "equip.thermal_relief",
            "--kind", "system", "--title", "Thermal Relief Valve", "--role", "contributor",
            "--rationale", "Seed TRV", "--data", json.dumps({"size_in": 2}),
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r_h = run_cli(
            self.store, "hold", "add", "hold.trv_sizing", "--blocks", "equip.thermal_relief",
            "--owner", "Process Lead", "--reason", "HAZOP Action 10",
            "--evidence", "document:K12.pdf#p53", "--role", "reviewer",
        )
        self.assertEqual(r_h.returncode, 0, r_h.stdout + r_h.stderr)

        # Exact 2e repro: non-status entity.revised on held entity -> MUST BE BLOCKED & LOGGED
        r_bypass = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "equip.thermal_relief",
            "--role", "contributor", "--rationale", "Sneaky TRV resize",
            "--data", json.dumps({"size_in": 4}),
        )
        assert_rejected_result(self, r_bypass, "FR-25.hold_blocks_write", expected_exit=2)
        self.assertIn("FR-25.hold_blocks_write", r_bypass.stdout + r_bypass.stderr)
        audit = read_audit(self.store)
        self.assertTrue(any(rec.get("rule") == "FR-25.hold_blocks_write" and rec.get("subject") == "equip.thermal_relief" for rec in audit))

        # Explicit exception 1: candidate-posture write (stage-write without --set-governing) MUST SUCCEED
        r_cand = run_cli(
            self.store, "stage-write", "equip.thermal_relief", "size_in", "--stage", "design", "--posture", "candidate",
            "--value", "4", "--role", "contributor", "--rationale", "Provisional candidate size under hold",
        )
        self.assertEqual(r_cand.returncode, 0, r_cand.stdout + r_cand.stderr)

        # Also test propose --posture candidate on held entity (does not touch governing value)
        r_pcand = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "equip.thermal_relief",
            "--role", "contributor", "--posture", "candidate", "--rationale", "Candidate reading under hold",
            "--data", json.dumps({"size_in": 4}),
        )
        self.assertEqual(r_pcand.returncode, 0, r_pcand.stdout + r_pcand.stderr)

        # Beta.5 (Round 4 Finding #5): metadata writes (maturity set, alias add) must respect open holds
        r_mat = run_cli(
            self.store, "maturity", "set", "equip.thermal_relief", "--level", "feed_complete_hazop",
            "--gate", "HAZOP", "--role", "reviewer", "--evidence", "document:K12.pdf#p53",
        )
        assert_rejected_result(self, r_mat, "FR-25.hold_blocks_write", expected_exit=2)
        r_al = run_cli(
            self.store, "alias", "add", "equip.thermal_relief", "TRV-13", "--role", "contributor",
        )
        assert_rejected_result(self, r_al, "FR-25.hold_blocks_write", expected_exit=2)

        # Positive control: after authorized reviewer closes hold, governed data write succeeds
        r_close = run_cli(
            self.store, "--principals-file", self.pfile, "--principal-token", "tok-human-cpl",
            "hold", "close", "hold.trv_sizing", "--role", "reviewer",
            "--rationale", "Sizing verified", "--evidence", "document:K12.pdf#p54",
        )
        self.assertEqual(r_close.returncode, 0, r_close.stdout + r_close.stderr)
        r_ok = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "equip.thermal_relief",
            "--role", "contributor", "--rationale", "Apply verified TRV size",
            "--data", json.dumps({"size_in": 4}),
        )
        self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)

    # -------- Bypasses 3d & 3f (FR-08): interface_boundary self-edit & approval consumption/binding --------

    def test_bypasses_3d_and_3f_fr08_boundary_self_edit_and_approval_reuse_blocked(self):
        self.assertEqual(run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "spec.tp13_export",
            "--kind", "system", "--title", "TP-13 Export", "--role", "contributor",
            "--rationale", "Seed TP-13", "--data", json.dumps({"temp_c": 20}),
        ).returncode, 0)
        self.assertEqual(run_cli(
            self.store, "interface", "add", "if.tp13", "--party-name", "CPL", "--party-name", "NGC",
            "--target", "spec.tp13_export", "--point", "TP-13",
            "--evidence", "document:K02.pdf#p18", "--role", "reviewer",
        ).returncode, 0)

        # Exact 3d repro: unilateral entity.revised on if.tp13 to drop spec.tp13_export -> BLOCKED & LOGGED
        r_3d = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "if.tp13",
            "--role", "contributor", "--rationale", "Drop controlled target",
            "--data", json.dumps({"controlled_targets": ["spec.other"]}),
        )
        assert_rejected_result(self, r_3d, "FR-22.human_principal_required", expected_exit=2)
        self.assertIn("FR-08.dual_party_approval_required", r_3d.stdout + r_3d.stderr)
        self.assertTrue(any(rec.get("rule") == "FR-08.dual_party_approval_required" and rec.get("subject") == "if.tp13" for rec in read_audit(self.store)))

        # Beta.5 (Round 4 Finding #5): maturity set on interface-controlled target requires dual-party approval
        assert_rejected_result(self, run_cli(
            self.store, "maturity", "set", "spec.tp13_export", "--level", "feed_complete_hazop",
            "--role", "reviewer", "--evidence", "document:K02.pdf#p18",
        ), "FR-08.dual_party_approval_required", expected_exit=2)

        # 3e positive control: both CPL & NGC approve spec.tp13_export (bound to current version + payload hash)
        patch_30 = {"temp_c": 30}
        from sot_pkg.gov_rules import compute_change_payload_hash
        ph30 = compute_change_payload_hash(patch_30)
        for tok in ("tok-human-cpl", "tok-human-ngc"):
            ra = run_cli(
                self.store, *self._tok(tok),
                "approve", "spec.tp13_export", "--role", "reviewer", "--decision", "approved",
                "--payload-hash", ph30, "--rationale", "Approve temp_c=30",
            )
            self.assertEqual(ra.returncode, 0, ra.stdout + ra.stderr)

        # interface list --json shows per-party sign-off actors and timestamps (Viewer contract #4)
        r_ifls = run_cli(self.store, "interface", "list", "--json")
        self.assertEqual(r_ifls.returncode, 0, r_ifls.stdout + r_ifls.stderr)
        if_data = json.loads(r_ifls.stdout)["interface_boundaries"][0]
        self.assertEqual(if_data["party_signoffs"]["CPL"]["actor"], "alice-cpl")
        self.assertEqual(if_data["party_signoffs"]["NGC"]["actor"], "bob-ngc")
        self.assertTrue(if_data["party_signoffs"]["CPL"]["timestamp"])

        # Mismatched payload hash on same version is blocked (FR-08.approval_payload_mismatch)
        r_mismatch = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "spec.tp13_export",
            "--role", "contributor", "--rationale", "Wrong payload",
            "--data", json.dumps({"temp_c": 99}),
        )
        assert_rejected_result(self, r_mismatch, "FR-08.approval_payload_mismatch", expected_exit=2)
        self.assertIn("FR-08.approval_payload_mismatch", r_mismatch.stdout + r_mismatch.stderr)

        # Matching payload succeeds (3e control)
        r_3e = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "spec.tp13_export",
            "--role", "contributor", "--rationale", "Apply approved temp_c=30",
            "--data", json.dumps(patch_30),
        )
        self.assertEqual(r_3e.returncode, 0, r_3e.stdout + r_3e.stderr)

        # Exact 3f repro: subsequent unilateral edit (temp_c: 99) reusing historical approvals -> BLOCKED & LOGGED
        r_3f = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "spec.tp13_export",
            "--role", "contributor", "--rationale", "Unilateral reuse of old approval",
            "--data", json.dumps({"temp_c": 99}),
        )
        assert_rejected_result(self, r_3f, "FR-08.dual_party_approval_required", expected_exit=2)
        self.assertIn("FR-08.dual_party_approval_required", r_3f.stdout + r_3f.stderr)
        self.assertTrue(any(rec.get("rule") == "FR-08.dual_party_approval_required" and rec.get("subject") == "spec.tp13_export" for rec in read_audit(self.store)))

        # Positive control for 3d: both parties approve if.tp13, then boundary edit succeeds
        for tok in ("tok-human-cpl", "tok-human-ngc"):
            self.assertEqual(run_cli(
                self.store, *self._tok(tok),
                "approve", "if.tp13", "--role", "reviewer", "--decision", "approved", "--rationale", "Approve boundary update",
            ).returncode, 0)
        r_3d_ok = run_cli(
            self.store, *self._tok("tok-human-cpl"),
            "propose", "--type", "entity.revised", "--subject", "if.tp13",
            "--role", "reviewer", "--actor", "alice-cpl", "--rationale", "Jointly approved target update",
            "--data", json.dumps({"controlled_targets": ["spec.tp13_export", "spec.tp13_meter"]}),
        )
        self.assertEqual(r_3d_ok.returncode, 0, r_3d_ok.stdout + r_3d_ok.stderr)

    # -------- F-02 (P0): Canonical basis=cited + competing preserves conflicted flag --------

    def test_f02_canonical_basis_cited_with_competing_preserves_conflicted_flag(self):
        fp = {
            "o2_max": {
                "basis": "cited",
                "sources": [{"document": "P01", "page": 47}],
                "competing": [
                    {"value": "1 ppmv", "source": "P12 p.17"},
                    {"value": "5 ppmv", "source": "P01 p.47"},
                ],
            }
        }
        r = run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "spec.co2_export",
            "--kind", "system", "--title", "CO2 Export Spec", "--role", "contributor",
            "--rationale", "Ingest conflicting O2 limit", "--evidence", "document:P01.pdf#p47",
            "--data", json.dumps({"o2_max": {"v": 5, "unit": "ppmv"}}),
            "--field-provenance", json.dumps(fp),
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        rd = json.loads(run_cli(self.store, "read", "spec.co2_export", "--json").stdout)["result"]
        self.assertIn("conflicted", rd.get("status_flags", []))
        self.assertTrue(any(w.get("code") == "active_conflict" for w in rd.get("coverage_warnings", [])))
        val = json.loads(run_cli(self.store, "validate", "--json").stdout)
        self.assertEqual(val["legacy_warnings_count"], 0)

    # -------- F-01 / Handover + F-08 issue.raised + F-06 units + F-05 tag trigger --------

    def test_handover_issues_scope_citations_and_f05_f06_f08(self):
        # F-06: built-in Mt, um/micron, GBP
        r_u = run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "system.storage",
            "--kind", "system", "--title", "CO2 Storage", "--role", "contributor",
            "--rationale", "Seed storage with Mt, um, GBP", "--evidence", "document:P01.pdf#p10",
            "--data", json.dumps({
                "capacity": {"v": 15, "unit": "Mt"},
                "particulate_max": {"v": 5, "unit": "micron"},
                "capex": {"v": 125, "unit": "MGBP"},
            }),
            "--field-provenance", json.dumps({"capacity": {"basis": "cited", "sources": [{"document": "P01", "page": 10}]}}),
        )
        self.assertEqual(r_u.returncode, 0, r_u.stdout + r_u.stderr)

        # F-05: tag 'regulatory' does NOT block Verified when authority_policy is 'off'
        r_tag = run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "system.metering",
            "--kind", "system", "--title", "Metering", "--role", "reviewer", "--status", "Verified",
            "--rationale", "Tag regulatory under policy off", "--evidence", "document:P02.pdf#p5",
            "--payload", json.dumps({"kind": "system", "title": "Metering", "tags": ["metering", "regulatory"], "data": {"accuracy_pct": 0.5}}),
        )
        self.assertEqual(r_tag.returncode, 0, r_tag.stdout + r_tag.stderr)

        # F-08: issue.raised with --data and affected_entities
        r_iss = run_cli(
            self.store, "propose", "--type", "issue.raised", "--subject", "issue.o2_conflict",
            "--role", "contributor", "--rationale", "O2 spec conflict",
            "--data", json.dumps({"summary": "1 ppmv vs 5 ppmv", "severity": "warning", "affected_entities": ["system.storage"]}),
        )
        self.assertEqual(r_iss.returncode, 0, r_iss.stdout + r_iss.stderr)

        # F-01: handover --json works with open issues and includes citations on baseline parameters
        r_ho = run_cli(self.store, "handover", "--scope", "storage", "--json")
        self.assertEqual(r_ho.returncode, 0, r_ho.stdout + r_ho.stderr)
        ho = json.loads(r_ho.stdout)
        self.assertTrue(any(c.get("issue_id") == "issue.o2_conflict" for c in ho["open_conflicts"]))
        stor_param = [p for p in ho["authoritative_baseline_parameters"] if p["subject"] == "system.storage"][0]
        self.assertIn("P01 p.10", stor_param["citations"])

    # -------- Item 6 (--tx-id policy/migrate-policy), Item 7 (alias collision), Viewer --json & coverage list --------

    def test_tx_id_policy_alias_collision_and_viewer_json_contracts(self):
        # Policy update with --tx-id replay and conflict
        pol_obj = json.dumps({"mode": "warn", "tiers": []})
        r1 = run_cli(self.store, "policy", "update", "--policy", pol_obj, "--role", "admin", "--rationale", "Enable warn", "--tx-id", "tx-pol-1")
        self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
        r2 = run_cli(self.store, "policy", "update", "--policy", pol_obj, "--role", "admin", "--rationale", "Enable warn", "--tx-id", "tx-pol-1")
        self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
        self.assertIn("idempotent_replay", r2.stdout)
        r3 = run_cli(self.store, "policy", "update", "--policy", json.dumps({"mode": "off", "tiers": []}), "--role", "admin", "--rationale", "Different", "--tx-id", "tx-pol-1")
        assert_rejected_result(self, r3, "GATE.idempotency_conflict", expected_exit=3)
        self.assertIn("idempotency_conflict", r3.stdout + r3.stderr)

        # Alias collision -> explicit ambiguous: true + candidates
        for sid in ("station.barmston", "station.camblesforth"):
            self.assertEqual(run_cli(
                self.store, "propose", "--type", "entity.created", "--subject", sid,
                "--kind", "site", "--title", sid, "--role", "contributor", "--rationale", "Seed",
                "--data", json.dumps({"aliases": ["TP-99"]}),
            ).returncode, 0)
        r_res = run_cli(self.store, "alias", "resolve", "TP-99", "--json")
        self.assertEqual(r_res.returncode, 0, r_res.stdout + r_res.stderr)
        res_j = json.loads(r_res.stdout)
        self.assertFalse(res_j["found"])
        self.assertTrue(res_j["ambiguous"])
        self.assertEqual(res_j["candidates"], ["station.barmston", "station.camblesforth"])
        r_rd = run_cli(self.store, "read", "TP-99")
        assert_rejected_result(self, r_rd, "RULE.ambiguous_target_matches", expected_exit=2)
        self.assertIn("ambiguous target", r_rd.stdout + r_rd.stderr)

        # Viewer contract: --json on all list/read commands + artifact-coverage list + null coverage_ratio
        self.assertEqual(run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "doc.empty",
            "--kind", "document", "--title", "Empty Doc", "--role", "contributor", "--rationale", "Seed doc",
        ).returncode, 0)
        for cmd in (
            ("rejected-alt", "list", "--json"),
            ("hold", "list", "--json"),
            ("interface", "list", "--json"),
            ("maturity", "list", "--json"),
            ("artifact-coverage", "show", "doc.empty", "--json"),
            ("artifact-coverage", "list", "--json"),
            ("alias", "list", "--json"),
        ):
            rc = run_cli(self.store, *cmd)
            self.assertEqual(rc.returncode, 0, f"{cmd} failed: {rc.stdout + rc.stderr}")
            parsed = json.loads(rc.stdout)
            if cmd[:2] == ("artifact-coverage", "show"):
                self.assertIsNone(parsed["summary"]["coverage_ratio"])
            if cmd[:2] == ("artifact-coverage", "list"):
                self.assertIsNone(parsed["store_summary"]["coverage_ratio"])

    def test_f09_bundled_schemas_domain_neutral(self):
        for fname in ("entity.schema.json", "event.schema.json", "requirement.schema.json"):
            raw = (ROOT / "schemas" / fname).read_text(encoding="utf-8")
            for stale in ("architect", "homeowner", "structural_engineer", "national_code", "state_local"):
                self.assertNotIn(f'"{stale}"', raw, f"{fname} still contains house-domain enum {stale!r}")


if __name__ == "__main__":
    unittest.main()
