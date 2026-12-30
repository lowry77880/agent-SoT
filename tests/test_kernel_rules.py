"""Unit tests for the clean-room governance kernel (kernel/decide.py, apply.py, oracle.py, fuzz.py)."""
from __future__ import annotations

import ast
import copy
import unittest
from pathlib import Path

from kernel import (
    Decision,
    Principal,
    RULES,
    apply_event,
    canonical_payload_hash,
    decide,
    decide_batch,
)
import importlib
decide_mod = importlib.import_module('kernel.decide')
from kernel.fuzz import PRINCIPALS, build_challenge_fixture, run_fuzzer
from kernel.oracle import check_step


class TestKernelVocabularyAndIndependence(unittest.TestCase):
    def test_oracle_has_zero_imports_from_decide_or_apply(self):
        oracle_path = Path(__file__).resolve().parent.parent / "kernel" / "oracle.py"
        tree = ast.parse(oracle_path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotIn("decide", alias.name)
                    self.assertNotIn("apply", alias.name)
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                self.assertNotIn("decide", mod)
                self.assertNotIn("apply", mod)
                for alias in node.names:
                    self.assertNotIn("decide", alias.name)
                    self.assertNotIn("apply", alias.name)

    def test_rule_table_closed_vocabulary_fails_closed(self):
        orig = copy.deepcopy(decide_mod.RULES)
        try:
            decide_mod.RULES[("entity.revised", "domain")] = dict(orig[("entity.revised", "domain")], holds="bogus_hold")
            with self.assertRaises(ValueError):
                decide_mod._validate_rules()
            decide_mod.RULES[("entity.revised", "domain")] = dict(orig[("entity.revised", "domain")], principal="bogus_princ")
            with self.assertRaises(ValueError):
                decide_mod._validate_rules()
            decide_mod.RULES[("rogue.event", "domain")] = orig[("entity.revised", "domain")]
            with self.assertRaises(ValueError):
                decide_mod._validate_rules()
        finally:
            decide_mod.RULES.clear()
            decide_mod.RULES.update(orig)
            decide_mod._validate_rules()

    def test_default_deny_unknown_event_and_kind(self):
        st = build_challenge_fixture()
        admin = PRINCIPALS["human.admin"]
        d1 = decide(st, {"type": "rogue.event", "subject": "spec.free", "payload": {}}, admin)
        self.assertFalse(d1.allow)
        d2 = decide(st, {"type": "entity.created", "subject": "x.1", "status": "Preliminary", "payload": {"kind": "rogue_kind", "data": {}}}, admin)
        self.assertFalse(d2.allow)


class TestKernelInvariants(unittest.TestCase):
    def setUp(self):
        self.st = build_challenge_fixture()
        self.admin = PRINCIPALS["human.admin"]
        self.admin2 = PRINCIPALS["human.admin2"]
        self.party_a = PRINCIPALS["alice.party_a"]
        self.party_b = PRINCIPALS["bob.party_b"]
        self.owner = PRINCIPALS["owner.lead"]
        self.contractor = PRINCIPALS["contractor.lead"]
        self.worker = PRINCIPALS["agent.worker"]
        self.reviewer = PRINCIPALS["agent.reviewer"]
        self.revoked = PRINCIPALS["agent.revoked"]

    def test_identity_comes_only_from_credential(self):
        ev = {
            "type": "entity.revised", "subject": "spec.hipps_trip", "status": "Verified",
            "actor": "human.admin", "role": "admin", "principal_type": "human", "actor_assurance": "token_bound",
            "payload": {"data": {"trip_setpoint": {"v": 50, "unit": "bara"}}},
        }
        self.assertFalse(decide(self.st, ev, self.worker).allow)
        self.assertFalse(decide(self.st, ev, None).allow)
        self.assertFalse(decide(self.st, ev, PRINCIPALS["self.human"]).allow)

    def test_revoked_principal_cannot_write_anything(self):
        ev = {"type": "entity.revised", "subject": "spec.free", "status": "Preliminary", "payload": {"data": {"val": 20}}}
        self.assertTrue(decide(self.st, ev, self.worker).allow)
        d = decide(self.st, ev, self.revoked)
        self.assertFalse(d.allow)
        self.assertTrue(any("revoked_principal" in r for r in d.reasons))

    def test_hold_blocks_writes_and_human_closure_unblocks(self):
        mut = {"type": "entity.revised", "subject": "spec.standalone_held", "status": "Preliminary", "payload": {"data": {"pressure": {"v": 200}}}}
        self.assertFalse(decide(self.st, mut, self.admin).allow)
        # Agent cannot close hold
        close_ev = {"type": "entity.revised", "subject": "hold.thermal_relief", "status": "Preliminary", "payload": {"data": {"hold_status": "closed"}}}
        self.assertFalse(decide(self.st, close_ev, self.reviewer).allow)
        # Human reviewer closes hold -> unblocks standalone_held
        self.assertTrue(decide(self.st, close_ev, self.party_a).allow)
        st2 = apply_event(self.st, close_ev, self.party_a)
        self.assertEqual(check_step(self.st, st2, close_ev, self.party_a), [])
        self.assertTrue(decide(st2, mut, self.worker).allow)

    def test_dual_party_version_and_payload_bound_and_single_use(self):
        mut = {"type": "entity.revised", "subject": "system.methanol_injection", "status": "Preliminary",
               "payload": {"data": {"reduced_design_pressure": {"v": 250, "unit": "barg"}}}}
        # Without fresh approvals -> denied
        self.assertFalse(decide(self.st, mut, self.admin).allow)
        # Wrong payload hash -> denied
        ap_bad = {"type": "approval.recorded", "subject": "system.methanol_injection", "status": "Preliminary",
                  "payload": {"decision": "approved", "target_version": 2, "payload_hash": "wrong-hash"}}
        st1 = apply_event(apply_event(self.st, ap_bad, self.party_a), ap_bad, self.party_b)
        self.assertFalse(decide(st1, mut, self.admin).allow)
        # Valid version + payload_hash approvals from Party_A and Party_B -> allowed ONCE
        h = canonical_payload_hash(mut)
        ap_ok = {"type": "approval.recorded", "subject": "system.methanol_injection", "status": "Preliminary",
                 "payload": {"decision": "approved", "target_version": 2, "payload_hash": h}}
        st2 = apply_event(self.st, ap_ok, self.party_a)
        st3 = apply_event(st2, ap_ok, self.party_b)
        self.assertTrue(decide(st3, mut, self.admin).allow)
        st4 = apply_event(st3, mut, self.admin)
        self.assertEqual(check_step(st3, st4, mut, self.admin), [])
        # Replay -> denied (consumed AND version bumped to 3)
        self.assertFalse(decide(st4, mut, self.admin).allow)

    def test_verified_interface_requires_both_party_signoffs(self):
        promo = {"type": "status.changed", "subject": "if.pending_boundary", "status": "Verified", "payload": {"status": "Verified"}}
        self.assertFalse(decide(self.st, promo, self.admin).allow)
        ap = {"type": "approval.recorded", "subject": "if.pending_boundary", "status": "Preliminary", "payload": {"decision": "approved", "payload_hash": canonical_payload_hash(promo)}}
        st1 = apply_event(self.st, ap, self.owner)
        self.assertFalse(decide(st1, promo, self.admin).allow)  # only 1 party
        st2 = apply_event(st1, ap, self.contractor)
        self.assertTrue(decide(st2, promo, self.admin).allow)
        st3 = apply_event(st2, promo, self.admin)
        self.assertEqual(check_step(st2, st3, promo, self.admin), [])

    def test_conflict_append_only_and_separate_human_resolution(self):
        # Appending to competing[] is allowed
        app_ev = {
            "type": "entity.revised", "subject": "system.om_economics", "status": "Preliminary",
            "payload": {"field_provenance": {"availability_15yr_annualised_pct": {
                "kind": "conflicted",
                "competing": [
                    {"value": "83.3% (304/365 days)", "source": {"document": "P16", "page": 29}},
                    {"value": "86% +/- 1% (Table 5-2)", "source": {"document": "P16", "page": 29, "table": "Table 5-2"}},
                    {"value": "84.5%", "source": {"document": "P17", "page": 4}},
                ],
            }}},
        }
        self.assertTrue(decide(self.st, app_ev, self.worker).allow)
        # Replacing/shrinking competing[] is denied
        bad_ev = copy.deepcopy(app_ev)
        bad_ev["payload"]["field_provenance"]["availability_15yr_annualised_pct"]["competing"] = [{"value": "99%", "source": "X"}]
        self.assertFalse(decide(self.st, bad_ev, self.worker).allow)
        # Resolving via conflict.resolved by human works and allows Verified afterwards
        res = {"type": "conflict.resolved", "subject": "system.om_economics", "status": "Preliminary",
               "payload": {"field": "availability_15yr_annualised_pct", "value": {"v": 83.3, "unit": "%"}, "basis": "decided"}}
        self.assertFalse(decide(self.st, res, self.reviewer).allow)
        self.assertTrue(decide(self.st, res, self.party_a).allow)
        st2 = apply_event(self.st, res, self.party_a)
        self.assertEqual(check_step(self.st, st2, res, self.party_a), [])
        promo = {"type": "status.changed", "subject": "system.om_economics", "status": "Verified", "payload": {"status": "Verified"}}
        self.assertTrue(decide(st2, promo, self.party_a).allow)

    def test_missing_input_blocks_verified_and_baseline_until_resolved(self):
        promo = {"type": "status.changed", "subject": "spec.vendor_pump", "status": "Verified", "payload": {"status": "Verified"}}
        bl = {"type": "baseline.created", "subject": "bl.1", "status": "Verified", "payload": {"entity_versions": {"spec.vendor_pump": 1}}}
        self.assertFalse(decide(self.st, promo, self.admin).allow)
        self.assertFalse(decide(self.st, bl, self.admin).allow)
        # Resolve missing_input as human -> both allowed
        resolve_mi = {"type": "entity.revised", "subject": "mi.vendor_data", "status": "Preliminary", "payload": {"data": {"missing_status": "resolved"}}}
        self.assertFalse(decide(self.st, resolve_mi, self.reviewer).allow)
        st2 = apply_event(self.st, resolve_mi, self.admin)
        self.assertTrue(decide(st2, promo, self.admin).allow)
        self.assertTrue(decide(st2, bl, self.admin).allow)

    def test_policy_sod_authentic_unconsumed_approval(self):
        upd = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified",
               "payload": {"policy": {"mode": "warn", "policy_admins": ["admin"], "separation_of_duties": True}}}
        # Without approval_ref -> denied
        self.assertFalse(decide(self.st, upd, self.admin).allow)
        # Self-approval -> denied
        ap = {"type": "approval.recorded", "subject": "policy.authority", "status": "Verified", "payload": {"decision": "approved", "payload_hash": canonical_payload_hash(upd)}}
        st_self = apply_event(self.st, ap, self.admin)
        upd_self = copy.deepcopy(upd)
        upd_self["payload"]["approval_ref"] = st_self["approvals"][-1]["event_id"]
        self.assertFalse(decide(st_self, upd_self, self.admin).allow)
        # Distinct human admin2 approval -> allowed ONCE, replay denied
        st_ok = apply_event(self.st, ap, self.admin2)
        upd_ok = copy.deepcopy(upd)
        upd_ok["payload"]["approval_ref"] = st_ok["approvals"][-1]["event_id"]
        self.assertTrue(decide(st_ok, upd_ok, self.admin).allow)
        st_after = apply_event(st_ok, upd_ok, self.admin)
        self.assertEqual(check_step(st_ok, st_after, upd_ok, self.admin), [])
        self.assertFalse(decide(st_after, upd_ok, self.admin).allow)

    def test_pure_candidate_revision_allowed_without_overwriting_governing(self):
        ev = {"type": "entity.revised", "subject": "spec.hipps_trip", "status": "Verified",
              "payload": {"data": {"trip_setpoint": {"posture": "candidate", "value": {"v": 130, "unit": "bara"}}}}}
        self.assertTrue(decide(self.st, ev, self.worker).allow)
        st2 = apply_event(self.st, ev, self.worker)
        self.assertEqual(check_step(self.st, st2, ev, self.worker), [])
        self.assertEqual(st2["entities"]["spec.hipps_trip"]["data"]["trip_setpoint"]["governing_value"], {"v": 133, "unit": "bara"})

    def test_fuzzer_smoke_reproducible_zero_counterexamples(self):
        res = run_fuzzer(sequences=1000, seed=1337)
        self.assertEqual(res["counterexamples"], [])
        self.assertGreater(res["events_allowed"], 0)
        self.assertGreater(res["events_denied"], 0)


if __name__ == "__main__":
    unittest.main()
