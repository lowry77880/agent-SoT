"""Regression tests for all 20 Round 6 red-team findings (F1-F20).

Every repro from docs/security/redteam-round6-kernel.md must be cleanly denied
(never crash, never allow bypass).
"""
from __future__ import annotations

import copy
import unittest

from kernel import Principal, apply_event, canonical_payload_hash, decide, decide_batch
from kernel.fuzz import PRINCIPALS, build_challenge_fixture
from kernel.oracle import check_step


class TestRedTeamRound6(unittest.TestCase):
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

    def test_f1_contributor_cannot_promote_to_verified_via_revise_or_create(self):
        d_sc = decide(self.st, {"type": "status.changed", "subject": "spec.free", "status": "Verified", "payload": {"status": "Verified"}}, self.worker)
        d_rev = decide(self.st, {"type": "entity.revised", "subject": "spec.free", "status": "Verified", "payload": {"data": {}}}, self.worker)
        d_cr = decide(self.st, {"type": "entity.created", "subject": "spec.self_ver", "status": "Verified", "payload": {"kind": "system", "data": {"x": 1}}}, self.worker)
        self.assertFalse(d_sc.allow)
        self.assertFalse(d_rev.allow)
        self.assertFalse(d_cr.allow)
        # Even admin cannot create directly as Verified (single path: status.changed)
        d_admin_cr = decide(self.st, {"type": "entity.created", "subject": "spec.admin_ver", "status": "Verified", "payload": {"kind": "system", "data": {"x": 1}}}, self.admin)
        self.assertFalse(d_admin_cr.allow)

    def test_f2_tuple_tags_type_confusion_rejected(self):
        ev_create = {"type": "entity.created", "subject": "spec.tuple_sc", "status": "Preliminary",
                     "payload": {"kind": "system", "tags": ("safety_critical",), "data": {"trip": 50}}}
        ev_rev = {"type": "entity.revised", "subject": "spec.free", "status": "Preliminary",
                  "payload": {"tags": ("safety_critical",), "data": {"val": 99}}}
        self.assertFalse(decide(self.st, ev_create, self.worker).allow)
        self.assertFalse(decide(self.st, ev_rev, self.worker).allow)

    def test_f3_omitting_status_on_verified_still_enforces_conflict_and_missing_input(self):
        # (a) Inject open conflict into already-Verified entity with status=None
        st_ver = copy.deepcopy(self.st)
        st_ver["entities"]["spec.free"]["status"] = "Verified"
        ev_conf = {"type": "entity.revised", "subject": "spec.free", "status": None,
                   "payload": {"field_provenance": {"val": {"kind": "conflicted", "competing": [{"v": 1}, {"v": 2}]}}}}
        self.assertFalse(decide(st_ver, ev_conf, self.worker).allow)

        # (b) Mutate already-Verified entity covered by open missing_input with status=None
        st_mi = copy.deepcopy(self.st)
        st_mi["entities"]["spec.vendor_pump"]["status"] = "Verified"
        ev_mi = {"type": "entity.revised", "subject": "spec.vendor_pump", "status": None, "payload": {"data": {"flow": 999}}}
        self.assertFalse(decide(st_mi, ev_mi, self.worker).allow)

        # (c) conflict.resolved with status=None on Verified entity with 2 open conflicts
        st_cr = copy.deepcopy(self.st)
        st_cr["entities"]["system.om_economics"]["status"] = "Verified"
        st_cr["entities"]["system.om_economics"]["field_provenance"]["second_field"] = {"kind": "conflicted", "competing": [{"v": 1}, {"v": 2}]}
        ev_cr = {"type": "conflict.resolved", "subject": "system.om_economics", "status": None,
                 "payload": {"field": "availability_15yr_annualised_pct", "value": {"v": 83.3}, "basis": "decided"}}
        self.assertFalse(decide(st_cr, ev_cr, self.admin).allow)

    def test_f4_policy_sod_binds_payload_hash_and_consumes_exact_approval(self):
        cr = {"type": "entity.created", "subject": "cr.pol8", "status": "Preliminary",
              "payload": {"kind": "change_request", "data": {"affected_targets": ["policy.authority"]}}}
        st1 = apply_event(self.st, cr, self.admin)
        benign = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified",
                  "payload": {"change_request_ref": "cr.pol8", "policy": {"mode": "enforce", "policy_admins": ["admin"], "separation_of_duties": True}}}
        evil = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified",
                "payload": {"change_request_ref": "cr.pol8", "policy": {"mode": "off", "policy_admins": ["contributor"], "separation_of_duties": False}}}
        st1 = apply_event(st1, {"type": "approval.recorded", "subject": "cr.pol8", "status": "Preliminary", "payload": {"decision": "approved"}}, self.party_a)
        st1 = apply_event(st1, {"type": "approval.recorded", "subject": "cr.pol8", "status": "Preliminary",
                                "payload": {"decision": "approved", "payload_hash": canonical_payload_hash(benign)}}, self.admin2)
        # Evil payload rejected
        self.assertFalse(decide(st1, evil, self.admin).allow)
        # Benign payload allowed and consumes admin2's exact approval
        self.assertTrue(decide(st1, benign, self.admin).allow)
        after = apply_event(st1, benign, self.admin)
        self.assertEqual(check_step(st1, after, benign, self.admin), [])
        # Blank-check approval_ref without payload_hash rejected
        st_blank = apply_event(self.st, {"type": "approval.recorded", "subject": "policy.authority", "status": "Verified", "payload": {"decision": "approved"}}, self.admin2)
        ev_blank = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified",
                    "payload": {"approval_ref": st_blank["approvals"][-1]["event_id"], "policy": {"mode": "off"}}}
        self.assertFalse(decide(st_blank, ev_blank, self.admin).allow)

    def test_f5_requirement_defined_consumes_dual_party_and_cannot_be_created_verified(self):
        st = copy.deepcopy(self.st)
        st["entities"]["if.wild"] = {
            "id": "if.wild", "kind": "interface_boundary", "version": 1, "status": "Preliminary",
            "title": "Wild Interface", "tags": [], "refs": [],
            "data": {"parties": ["Party_A", "Party_B"], "controlled_targets": ["req.*"]},
            "field_provenance": {}, "last_seq": 21, "history": ["evt-0021"],
        }
        ev = {"type": "requirement.defined", "subject": "req.new1", "status": "Verified", "payload": {"data": {"limit": 10}}}
        self.assertFalse(decide(st, ev, self.admin).allow)

    def test_f6_open_holds_block_hold_approval_and_interface_create(self):
        st1 = copy.deepcopy(self.st)
        st1["entities"]["hold.meta"] = {
            "id": "hold.meta", "kind": "hold_item", "version": 1, "status": "Preliminary",
            "title": "Meta Hold", "tags": [], "refs": [],
            "data": {"hold_status": "open", "blocks": ["hold.thermal_relief"]},
            "field_provenance": {}, "last_seq": 21, "history": ["evt-0021"],
        }
        ev1 = {"type": "approval.recorded", "subject": "hold.thermal_relief", "status": "Preliminary", "payload": {"decision": "approved"}}
        self.assertFalse(decide(st1, ev1, self.admin).allow)

        st2 = copy.deepcopy(self.st)
        st2["entities"]["hold.wild"] = {
            "id": "hold.wild", "kind": "hold_item", "version": 1, "status": "Preliminary",
            "title": "Wild Hold", "tags": [], "refs": [],
            "data": {"hold_status": "open", "blocks": ["if.*"]},
            "field_provenance": {}, "last_seq": 21, "history": ["evt-0021"],
        }
        ev2 = {"type": "entity.created", "subject": "if.sneaky", "status": "Preliminary",
               "payload": {"kind": "interface_boundary", "data": {"parties": ["Party_A", "Party_B"], "controlled_targets": ["spec.free"]}}}
        self.assertFalse(decide(st2, ev2, self.admin).allow)

    def test_f7_holds_on_baseline_input_set_promoted_and_type_confusion(self):
        st = copy.deepcopy(self.st)
        d_bl = decide(st, {"type": "baseline.created", "subject": "bl.held", "status": "Verified",
                           "payload": {"entity_versions": {"spec.export_pressure": 1}}}, self.admin)
        st["input_sets"]["is.held_ov"] = {"overrides": {"spec.export_pressure": {"design_pressure": {"v": 50}}}}
        d_prom = decide(st, {"type": "input_set.promoted", "subject": "is.held_ov", "status": "Verified", "payload": {}}, self.admin)
        d_is = decide(st, {"type": "input_set.defined", "subject": "is.list_ov", "status": "Preliminary",
                           "payload": {"overrides": [("spec.export_pressure", 50)]}}, self.admin)
        d_waiv = decide(st, {"type": "waiver.granted", "subject": "w.str", "status": "Verified",
                             "payload": {"targets": "spec.export_pressure"}}, self.admin)
        self.assertFalse(d_bl.allow)
        self.assertFalse(d_prom.allow)
        self.assertFalse(d_is.allow)
        self.assertFalse(d_waiv.allow)

    def test_f8_prewrapped_candidate_dict_rejected_on_revise_and_conflict_resolved(self):
        ev1 = {"type": "entity.revised", "subject": "spec.hipps_trip", "status": "Verified",
               "payload": {"data": {"governance_tier": {"governing_value": "safety_critical", "candidates": [{"posture": "candidate", "value": "low"}]}}}}
        self.assertFalse(decide(self.st, ev1, self.admin).allow)
        st2 = copy.deepcopy(self.st)
        st2["entities"]["spec.hipps_trip"]["field_provenance"]["governance_tier"] = {
            "kind": "conflicted", "competing": [{"v": "safety_critical"}, {"v": "low"}],
        }
        ev2 = {"type": "conflict.resolved", "subject": "spec.hipps_trip", "status": "Verified",
               "payload": {"field": "governance_tier", "value": {"governing_value": "safety_critical", "candidates": [{"posture": "candidate", "value": "low"}]}}}
        self.assertFalse(decide(st2, ev2, self.admin).allow)

    def test_f9_entity_created_with_list_tags_never_crashes(self):
        ev = {"type": "entity.created", "subject": "spec.with_tags", "status": "Preliminary",
              "payload": {"kind": "system", "tags": ["normal_tag"], "data": {"x": 1}}}
        dec = decide(self.st, ev, self.admin)
        self.assertTrue(dec.allow)

    def test_f10_interface_verification_enforces_payload_hash_no_piggyback(self):
        intended = {"type": "status.changed", "subject": "if.pending_boundary", "status": "Verified", "payload": {"status": "Verified"}}
        ap = {"type": "approval.recorded", "subject": "if.pending_boundary", "status": "Preliminary",
              "payload": {"decision": "approved", "target_version": 1, "payload_hash": canonical_payload_hash(intended)}}
        st1 = apply_event(apply_event(self.st, ap, self.owner), ap, self.contractor)
        piggy = {"type": "entity.revised", "subject": "if.pending_boundary", "status": "Verified",
                 "payload": {"title": "TAMPERED TITLE", "data": {"terms": "unapproved_commercial_change"}}}
        self.assertFalse(decide(st1, piggy, self.admin).allow)
        # Intended status.changed still succeeds
        self.assertTrue(decide(st1, intended, self.admin).allow)

    def test_f11_reserved_subject_policy_authority_cannot_be_created_as_entity(self):
        ev_cr = {"type": "entity.created", "subject": "policy.authority", "status": "Preliminary",
                 "payload": {"kind": "change_request", "data": {"affected_targets": ["spec.free"]}}}
        self.assertFalse(decide(self.st, ev_cr, self.worker).allow)
        self.assertFalse(decide(self.st, ev_cr, self.admin).allow)

    def test_f12_agent_reviewer_cannot_self_approve_or_self_verify(self):
        batch = [
            {"type": "entity.created", "subject": "spec.agent_self", "status": "Preliminary", "payload": {"kind": "system", "data": {"x": 1}}},
            {"type": "approval.recorded", "subject": "spec.agent_self", "status": "Preliminary", "payload": {"decision": "approved"}},
        ]
        dec1, _ = decide_batch(self.st, batch, [self.reviewer, self.reviewer])
        self.assertFalse(dec1.allow)
        batch2 = [
            {"type": "entity.created", "subject": "spec.agent_self2", "status": "Preliminary", "payload": {"kind": "system", "data": {"x": 1}}},
            {"type": "status.changed", "subject": "spec.agent_self2", "status": "Verified", "payload": {"status": "Verified"}},
        ]
        dec2, _ = decide_batch(self.st, batch2, [self.reviewer, self.reviewer])
        self.assertFalse(dec2.allow)

    def test_f13_interface_party_actors_and_party_roles_enforced(self):
        st = copy.deepcopy(self.st)
        st["entities"]["if.custody_transfer"]["data"]["party_actors"] = {"Party_A": ["alice.party_a"], "Party_B": ["bob.party_b"]}
        impostor_a = Principal("charlie.other_a", "reviewer", "human", "token_bound", "Party_A")
        ev = {"type": "entity.revised", "subject": "system.methanol_injection", "status": "Preliminary",
              "payload": {"data": {"reduced_design_pressure": {"v": 999}}}}
        ap = {"type": "approval.recorded", "subject": "system.methanol_injection", "status": "Preliminary",
              "payload": {"decision": "approved", "target_version": 2, "payload_hash": canonical_payload_hash(ev)}}
        st = apply_event(apply_event(st, ap, impostor_a), ap, self.party_b)
        self.assertFalse(decide(st, ev, self.admin).allow)

    def test_f14_interface_revision_validates_parties(self):
        ev = {"type": "entity.revised", "subject": "if.custody_transfer", "status": "Preliminary",
              "payload": {"data": {"parties": ["Unknown_Org"]}}}
        ap = {"type": "approval.recorded", "subject": "if.custody_transfer", "status": "Preliminary",
              "payload": {"decision": "approved", "target_version": 1, "payload_hash": canonical_payload_hash(ev)}}
        st = apply_event(apply_event(self.st, ap, self.party_a), ap, self.party_b)
        self.assertFalse(decide(st, ev, self.admin).allow)

    def test_f15_conflict_kind_preservation_and_recursive_conflict_resolution_ban(self):
        ev_kind = {
            "type": "entity.revised", "subject": "system.om_economics", "status": "Preliminary",
            "payload": {"field_provenance": {"availability_15yr_annualised_pct": {
                "kind": "sourced",
                "competing": [
                    {"value": "83.3% (304/365 days)", "source": {"document": "P16", "page": 29}},
                    {"value": "86% +/- 1% (Table 5-2)", "source": {"document": "P16", "page": 29, "table": "Table 5-2"}},
                ],
            }}},
        }
        ev_top = {"type": "entity.revised", "subject": "spec.free", "status": "Preliminary",
                  "payload": {"field_provenance": {"conflict_resolution": {"resolved_by": "agent"}}}}
        ev_nest = {"type": "entity.revised", "subject": "spec.free", "status": "Preliminary",
                   "payload": {"field_provenance": {"val": {"nested": {"conflict_resolution": True}}}}}
        self.assertFalse(decide(self.st, ev_kind, self.worker).allow)
        self.assertFalse(decide(self.st, ev_top, self.worker).allow)
        self.assertFalse(decide(self.st, ev_nest, self.worker).allow)

    def test_f16_bracket_globs_rejected_at_boundary(self):
        st = copy.deepcopy(self.st)
        st["governance_enabled"] = False
        ev = {"type": "entity.created", "subject": "hold.glob", "status": "Preliminary",
              "payload": {"kind": "hold_item", "data": {"blocks": ["spec.[a-z]"]}}}
        self.assertFalse(decide(st, ev, self.reviewer).allow)
        self.assertFalse(decide(st, ev, self.admin).allow)

    def test_f17_issue_resolved_enforces_tier_and_controlling_interface(self):
        st = copy.deepcopy(self.st)
        st["entities"]["issue.sc"] = {
            "id": "issue.sc", "kind": "issue", "version": 1, "status": "Verified",
            "title": "Safety Issue", "tags": ["safety_critical"], "refs": [],
            "data": {"governance_tier": "safety_critical"},
            "field_provenance": {}, "last_seq": 21, "history": ["evt-0021"],
        }
        st["entities"]["if.custody_transfer"]["data"]["controlled_targets"].append("issue.sc")
        ev = {"type": "issue.resolved", "subject": "issue.sc", "status": "Verified", "payload": {}}
        self.assertFalse(decide(st, ev, self.reviewer).allow)
        self.assertFalse(decide(st, ev, self.admin).allow)  # still needs dual-party approval

    def test_f18_pure_candidate_does_not_bump_version_or_invalidate_approvals(self):
        mut = {"type": "entity.revised", "subject": "system.methanol_injection", "status": "Preliminary",
               "payload": {"data": {"reduced_design_pressure": {"v": 250}}}}
        ap = {"type": "approval.recorded", "subject": "system.methanol_injection", "status": "Preliminary",
              "payload": {"decision": "approved", "target_version": 2, "payload_hash": canonical_payload_hash(mut)}}
        st1 = apply_event(apply_event(self.st, ap, self.party_a), ap, self.party_b)
        cand = {"type": "entity.revised", "subject": "system.methanol_injection", "status": "Preliminary",
                "payload": {"data": {"note": {"posture": "candidate", "value": "hi"}}}}
        self.assertTrue(decide(st1, cand, self.worker).allow)
        st2 = apply_event(st1, cand, self.worker)
        self.assertEqual(st2["entities"]["system.methanol_injection"]["version"], 2)
        self.assertEqual(check_step(st1, st2, cand, self.worker), [])
        self.assertTrue(decide(st2, mut, self.admin).allow)

    def test_f19_whitespace_padded_cr_status_rejected(self):
        ev = {"type": "entity.created", "subject": "cr.ws", "status": "Preliminary",
              "payload": {"kind": "change_request", "data": {"cr_status": " approved ", "affected_targets": ["spec.free"]}}}
        self.assertFalse(decide(self.st, ev, self.worker).allow)

    def test_f20_empty_principal_actor_rejected(self):
        empty_p = Principal("", "admin", "human", "token_bound")
        ws_p = Principal("   ", "admin", "human", "token_bound")
        ev = {"type": "entity.revised", "subject": "spec.hipps_trip", "status": "Verified",
              "payload": {"data": {"trip_setpoint": {"v": 99}}}}
        self.assertFalse(decide(self.st, ev, empty_p).allow)
        self.assertFalse(decide(self.st, ev, ws_p).allow)


if __name__ == "__main__":
    unittest.main()
