"""Regression tests for all 14 Red-Team Round 7 kernel findings (F1-F14) + internal_error fail-closed test."""
from __future__ import annotations

import copy
import math
import unittest
from unittest.mock import patch

from kernel import apply_event, canonical_payload_hash, decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture


class TestRedTeamRound7(unittest.TestCase):
    def setUp(self) -> None:
        self.st = build_challenge_fixture()
        self.admin = PRINCIPALS["human.admin"]
        self.admin2 = PRINCIPALS["human.admin2"]
        self.party_a = PRINCIPALS["alice.party_a"]
        self.party_b = PRINCIPALS["bob.party_b"]
        self.reviewer = PRINCIPALS["agent.reviewer"]
        self.worker = PRINCIPALS["agent.worker"]

    def test_f1_status_changed_payload_status_dual_channel_denied(self) -> None:
        # 1. Interface Verified via payload.status with zero approvals
        ev_if = {"type": "status.changed", "subject": "if.custody_transfer", "status": None, "payload": {"status": "Verified"}}
        self.assertFalse(decide(self.st, ev_if, self.admin).allow)
        # 2. Open conflict Verified via payload.status
        ev_cf = {"type": "status.changed", "subject": "system.om_economics", "status": None, "payload": {"status": "Verified"}}
        self.assertFalse(decide(self.st, ev_cf, self.admin).allow)
        # 3. Open missing_input Verified via payload.status
        ev_mi = {"type": "status.changed", "subject": "spec.vendor_pump", "status": None, "payload": {"status": "Verified"}}
        self.assertFalse(decide(self.st, ev_mi, self.admin).allow)
        # 4. Agent self-verify via payload.status
        st_self = apply_event(self.st, {"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": {"x": 42}}}, self.reviewer)
        ev_sv = {"type": "status.changed", "subject": "spec.free", "status": None, "payload": {"status": "Verified"}}
        self.assertFalse(decide(st_self, ev_sv, self.reviewer).allow)
        # 5. Arbitrary invalid status outside VALID_STATUSES
        ev_bad = {"type": "status.changed", "subject": "spec.free", "status": None, "payload": {"status": "ArbitraryBogusStatus"}}
        self.assertFalse(decide(self.st, ev_bad, self.reviewer).allow)
        # 6. Conflicting event.status vs payload.status
        ev_conf = {"type": "status.changed", "subject": "spec.free", "status": "Preliminary", "payload": {"status": "Verified"}}
        self.assertFalse(decide(self.st, ev_conf, self.admin).allow)

    def test_f2_non_iterable_competing_field_provenance_poisoning_denied(self) -> None:
        ev_poison = {
            "type": "entity.revised", "subject": "spec.free", "status": None,
            "payload": {"field_provenance": {"val": {"kind": "conflicted", "competing": 123}}},
        }
        self.assertFalse(decide(self.st, ev_poison, self.worker).allow)
        ev_non_dict = {
            "type": "entity.revised", "subject": "spec.free", "status": None,
            "payload": {"field_provenance": {"val": "not-a-dict"}},
        }
        self.assertFalse(decide(self.st, ev_non_dict, self.worker).allow)

    def test_f3_malformed_boundary_inputs_never_crash_decide(self) -> None:
        circ: dict = {}
        circ["self"] = circ
        deep: dict = {"x": 1}
        for _ in range(1500):
            deep = {"a": deep}
        cases = [
            ({"type": "entity.created", "subject": "if.crash", "status": "Preliminary", "payload": {"kind": "interface_boundary", "data": {"parties": None}}}, self.admin),
            ({"type": "entity.revised", "subject": "if.custody_transfer", "status": None, "payload": {"data": {"parties": None}}}, self.admin),
            ({"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": {"s": {1, 2}}}}, self.worker),
            ({"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": {1: "a", "1": "b"}}}, self.worker),
            ({"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": circ}}, self.worker),
            ({"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": deep}}, self.worker),
            ({"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": {"n": math.nan}}}, self.worker),
            ({"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": {"i": math.inf}}}, self.worker),
        ]
        for ev, pr in cases:
            d = decide(self.st, ev, pr)
            self.assertFalse(d.allow)
            self.assertTrue(len(d.reasons) >= 1)

    def test_f4_agent_self_approval_and_verification_cannot_be_laundered(self) -> None:
        st1 = apply_event(self.st, {"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": {"limit": 999}}}, self.reviewer)
        self.assertFalse(decide(st1, {"type": "status.changed", "subject": "spec.free", "status": "Verified", "payload": {}}, self.reviewer).allow)
        self.assertFalse(decide(st1, {"type": "approval.recorded", "subject": "spec.free", "status": None, "payload": {"decision": "approved"}}, self.reviewer).allow)
        # Empty no-op revise by worker
        st2 = apply_event(st1, {"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": {}}}, self.worker)
        self.assertFalse(decide(st2, {"type": "status.changed", "subject": "spec.free", "status": "Verified", "payload": {}}, self.reviewer).allow)
        self.assertFalse(decide(st2, {"type": "approval.recorded", "subject": "spec.free", "status": None, "payload": {"decision": "approved"}}, self.reviewer).allow)
        # Substantive revise by second agent STILL keeps reviewer in unreviewed_actors!
        st3 = apply_event(st1, {"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": {"other": 1}}}, self.worker)
        self.assertFalse(decide(st3, {"type": "status.changed", "subject": "spec.free", "status": "Verified", "payload": {}}, self.reviewer).allow)
        self.assertFalse(decide(st3, {"type": "approval.recorded", "subject": "spec.free", "status": None, "payload": {"decision": "approved"}}, self.reviewer).allow)

    def test_f5_contributor_cannot_overwrite_or_wipe_existing_input_set(self) -> None:
        st1 = apply_event(self.st, {"type": "input_set.defined", "subject": "is.gov", "status": None,
                                    "payload": {"overrides": {"spec.hipps_trip": {"trip_setpoint": 130}}}}, self.admin)
        st2 = apply_event(st1, {"type": "input_set.promoted", "subject": "is.gov", "status": None, "payload": {}}, self.admin)
        ev_wipe = {"type": "input_set.defined", "subject": "is.gov", "status": None, "payload": {"overrides": {}}}
        self.assertFalse(decide(st2, ev_wipe, self.worker).allow)
        self.assertFalse(decide(st2, ev_wipe, self.admin).allow)

    def test_f6_input_set_extends_inherits_hold_and_tier_blocks(self) -> None:
        st = copy.deepcopy(self.st)
        st["input_sets"]["is.parent"] = {"kind": "override", "overrides": {"spec.export_pressure": {"design_pressure": 99}}}
        self.assertFalse(decide(st, {"type": "input_set.promoted", "subject": "is.parent", "status": None, "payload": {}}, self.admin).allow)
        ev_child = {"type": "input_set.defined", "subject": "is.child", "status": None, "payload": {"extends": "is.parent", "overrides": {}}}
        self.assertFalse(decide(st, ev_child, self.worker).allow)
        st2 = apply_event(st, ev_child, self.worker)
        self.assertFalse(decide(st2, {"type": "input_set.promoted", "subject": "is.child", "status": None, "payload": {}}, self.admin).allow)

    def test_f7_input_set_defined_and_promoted_enforce_dual_party_interface_control(self) -> None:
        ev_def = {
            "type": "input_set.defined", "subject": "is.override_dp", "status": None,
            "payload": {"overrides": {"system.methanol_injection": {"reduced_design_pressure": {"v": 50, "unit": "barg"}}}},
        }
        self.assertFalse(decide(self.st, ev_def, self.admin).allow)
        st2 = apply_event(self.st, ev_def, self.admin)
        ev_prom = {"type": "input_set.promoted", "subject": "is.override_dp", "status": None, "payload": {}}
        self.assertFalse(decide(st2, ev_prom, self.admin).allow)

    def test_f8_baseline_blocked_by_wildcard_hold_even_with_hold_id_and_baselines_immutable(self) -> None:
        st = copy.deepcopy(self.st)
        st["entities"]["hold.all"] = {
            "id": "hold.all", "kind": "hold_item", "version": 1, "status": "Preliminary",
            "title": "Store-Wide Hold", "tags": [], "refs": [],
            "data": {"hold_status": "open", "blocks": ["*"]},
            "field_provenance": {}, "last_seq": 21, "history": ["evt-0021"],
        }
        ev_bypass = {"type": "baseline.created", "subject": "bl.v1", "status": None, "payload": {"entity_versions": {"hold.all": 1}}}
        self.assertFalse(decide(st, ev_bypass, self.admin).allow)

        st_bl = apply_event(self.st, {"type": "baseline.created", "subject": "bl.v1", "status": None, "payload": {"entity_versions": {"spec.free": 1}}}, self.admin)
        ev_ow = {"type": "baseline.created", "subject": "bl.v1", "status": None, "payload": {"entity_versions": {"nonexistent": "bogus"}}}
        self.assertFalse(decide(st_bl, ev_ow, self.admin).allow)
        ev_ow_valid = {"type": "baseline.created", "subject": "bl.v1", "status": None, "payload": {"entity_versions": {"spec.free": 1}}}
        self.assertFalse(decide(st_bl, ev_ow_valid, self.admin).allow)

    def test_f9_type_coerced_payload_keys_and_tuples_rejected_no_hash_collision(self) -> None:
        ev_approved = {"type": "entity.revised", "subject": "system.methanol_injection", "status": None, "payload": {"data": {"1": "safe"}}}
        ev_forged = {"type": "entity.revised", "subject": "system.methanol_injection", "status": None, "payload": {"data": {1: "safe"}}}
        ev_tuple = {"type": "entity.revised", "subject": "system.methanol_injection", "status": None, "payload": {"data": {"x": (1, 2)}}}
        h = canonical_payload_hash(ev_approved)
        st1 = apply_event(self.st, {"type": "approval.recorded", "subject": "system.methanol_injection", "status": None, "payload": {"decision": "approved", "target_version": 2, "payload_hash": h}}, self.party_a)
        st2 = apply_event(st1, {"type": "approval.recorded", "subject": "system.methanol_injection", "status": None, "payload": {"decision": "approved", "target_version": 2, "payload_hash": h}}, self.party_b)
        self.assertFalse(decide(st2, ev_forged, self.worker).allow)
        self.assertFalse(decide(st2, ev_tuple, self.worker).allow)

    def test_f10_missing_input_unions_blocks_affects_and_scope_targets(self) -> None:
        st = copy.deepcopy(self.st)
        st["entities"]["mi.dual"] = {
            "id": "mi.dual", "kind": "missing_input", "version": 1, "status": "Preliminary",
            "title": "Dual Scope MI", "tags": [], "refs": [],
            "data": {"missing_status": "open", "blocks": ["spec.other"], "affects": ["spec.free"]},
            "field_provenance": {}, "last_seq": 21, "history": ["evt-0021"],
        }
        ev = {"type": "status.changed", "subject": "spec.free", "status": "Verified", "payload": {}}
        self.assertFalse(decide(st, ev, self.admin).allow)

    def test_f11_principal_revoked_validates_payload_actor_exact_str(self) -> None:
        ev_ws = {"type": "principal.revoked", "subject": "agent.worker", "status": None, "payload": {"actor": "  agent.worker  "}}
        ev_int = {"type": "principal.revoked", "subject": "agent.worker", "status": None, "payload": {"actor": 123}}
        self.assertFalse(decide(self.st, ev_ws, self.admin).allow)
        self.assertFalse(decide(self.st, ev_int, self.admin).allow)

    def test_f12_policy_schema_validated_and_dual_refs_rejected(self) -> None:
        st1 = apply_event(self.st, {"type": "entity.created", "subject": "cr.innocent", "status": "Preliminary",
                                    "payload": {"kind": "change_request", "data": {"affected_targets": ["policy.authority"]}}}, self.admin)
        ev_pol = {
            "type": "policy.updated", "subject": "policy.authority", "status": "Verified",
            "payload": {
                "approval_ref": "ap-pol-1",
                "change_request_ref": "cr.innocent",
                "policy": {"mode": "enforce", "policy_admins": ["admin"], "separation_of_duties": 1},
            },
        }
        st1 = apply_event(st1, {"type": "approval.recorded", "event_id": "ap-pol-1", "subject": "policy.authority", "status": "Verified",
                                "payload": {"decision": "approved", "payload_hash": canonical_payload_hash(ev_pol)}}, self.admin2)
        self.assertFalse(decide(st1, ev_pol, self.admin).allow)
        # Integer separation_of_duties alone also rejected
        ev_int_sod = {
            "type": "policy.updated", "subject": "policy.authority", "status": "Verified",
            "payload": {"approval_ref": "ap-pol-2", "policy": {"mode": "enforce", "policy_admins": ["admin"], "separation_of_duties": 1}},
        }
        st1 = apply_event(st1, {"type": "approval.recorded", "event_id": "ap-pol-2", "subject": "policy.authority", "status": "Verified",
                                "payload": {"decision": "approved", "payload_hash": canonical_payload_hash(ev_int_sod)}}, self.admin2)
        self.assertFalse(decide(st1, ev_int_sod, self.admin).allow)

    def test_f13_rejected_change_request_cannot_mediate_approvals(self) -> None:
        st1 = apply_event(self.st, {"type": "entity.created", "subject": "cr.rej", "status": "Preliminary",
                                    "payload": {"kind": "change_request", "data": {"cr_status": "rejected", "affected_targets": ["system.methanol_injection"]}}}, self.admin)
        ev_tgt = {"type": "entity.revised", "subject": "system.methanol_injection", "status": None,
                  "payload": {"change_request": "cr.rej", "data": {"pre_wave_tag": "R1"}}}
        h = canonical_payload_hash(ev_tgt)
        st1 = apply_event(st1, {"type": "approval.recorded", "subject": "cr.rej", "status": None, "payload": {"decision": "approved", "target_version": 2, "payload_hash": h}}, self.party_a)
        st1 = apply_event(st1, {"type": "approval.recorded", "subject": "cr.rej", "status": None, "payload": {"decision": "approved", "target_version": 2, "payload_hash": h}}, self.party_b)
        self.assertFalse(decide(st1, ev_tgt, self.worker).allow)

    def test_f14_contributor_cannot_create_wildcard_or_unscoped_missing_input(self) -> None:
        ev_wmi = {"type": "entity.created", "subject": "mi.dos", "status": "Preliminary",
                  "payload": {"kind": "missing_input", "data": {"blocks": ["*"]}}}
        ev_empty = {"type": "entity.created", "subject": "mi.dos2", "status": "Preliminary",
                    "payload": {"kind": "missing_input", "data": {}}}
        self.assertFalse(decide(self.st, ev_wmi, self.worker).allow)
        self.assertFalse(decide(self.st, ev_empty, self.worker).allow)

    def test_internal_error_fails_closed_without_raising(self) -> None:
        with patch("kernel.decide._decide_inner", side_effect=RuntimeError("boom")):
            d = decide(self.st, {"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": {"x": 1}}}, self.admin)
        self.assertFalse(d.allow)
        self.assertEqual(d.reasons, ["internal_error"])


if __name__ == "__main__":
    unittest.main()
