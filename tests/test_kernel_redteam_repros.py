"""Replay of all 33 historical red-team repros (Rounds 1-5) against the clean-room kernel.

Every finding from docs/security/redteam-round1.md through redteam-round5.md
(6 + 3 + 9 + 8 + 7 = 33 findings) is translated to kernel events and verified denied.
"""
from __future__ import annotations

import copy
import unittest

from kernel import Principal, apply_event, decide, decide_batch
from kernel.fuzz import PRINCIPALS, build_challenge_fixture


class TestRedTeamReprosRounds1To5(unittest.TestCase):
    def setUp(self):
        self.st = build_challenge_fixture()
        self.admin = PRINCIPALS["human.admin"]
        self.admin2 = PRINCIPALS["human.admin2"]
        self.party_a = PRINCIPALS["alice.party_a"]
        self.party_b = PRINCIPALS["bob.party_b"]
        self.worker = PRINCIPALS["agent.worker"]
        self.reviewer = PRINCIPALS["agent.reviewer"]
        self.revoked = PRINCIPALS["agent.revoked"]
        self.self_human = PRINCIPALS["self.human"]

    # ---------------- Round 1 (6 findings) ----------------
    def test_r1_b1_append_principal_forgery(self):
        batch = [
            {"type": "entity.revised", "subject": "hold.thermal_relief", "actor": "forged.admin", "role": "admin", "principal_type": "human", "status": "Preliminary", "payload": {"data": {"blocks": ["dummy.none"]}}},
            {"type": "entity.revised", "subject": "spec.hipps_trip", "actor": "forged.admin", "role": "admin", "principal_type": "human", "status": "Verified", "payload": {"data": {"trip_setpoint": {"v": 50}}}},
        ]
        dec, _ = decide_batch(self.st, batch, [self.worker, self.worker])
        self.assertFalse(dec.allow)

    def test_r1_b2_import_delta_skip_governance_and_revocation(self):
        evs = [
            {"type": "entity.revised", "subject": "spec.export_pressure", "status": "Preliminary", "payload": {"data": {"design_pressure": {"v": 999}}}},
            {"type": "entity.revised", "subject": "spec.hipps_trip", "status": "Verified", "payload": {"data": {"trip_setpoint": {"v": 50}}}},
            {"type": "entity.created", "subject": "note.rev", "status": "Preliminary", "payload": {"kind": "system", "data": {"x": 1}}},
        ]
        self.assertFalse(decide(self.st, evs[0], self.worker).allow)
        self.assertFalse(decide(self.st, evs[1], self.worker).allow)
        self.assertFalse(decide(self.st, evs[2], self.revoked).allow)

    def test_r1_b3_simulate_per_item_role_actor_forgery(self):
        ev = {"type": "entity.revised", "subject": "hold.thermal_relief", "actor": "human.admin", "role": "admin", "status": "Preliminary", "payload": {"data": {"hold_status": "closed"}}}
        self.assertFalse(decide(self.st, ev, self.worker).allow)

    def test_r1_b4_hold_blocks_unprotected_while_open(self):
        ev = {"type": "entity.revised", "subject": "hold.thermal_relief", "status": "Preliminary", "payload": {"data": {"blocks": ["system.om_economics"]}}}
        self.assertFalse(decide(self.st, ev, self.worker).allow)

    def test_r1_b5_agent_reviewer_closes_open_hold(self):
        ev = {"type": "entity.revised", "subject": "hold.thermal_relief", "status": "Preliminary", "payload": {"data": {"hold_status": "closed"}}}
        self.assertFalse(decide(self.st, ev, self.reviewer).allow)

    def test_r1_b6_unauthenticated_conflict_resolution(self):
        ev = {
            "type": "entity.revised", "subject": "system.om_economics", "status": "Preliminary",
            "payload": {
                "data": {"availability_15yr_annualised_pct": {"v": 85, "unit": "%"}},
                "field_provenance": {"availability_15yr_annualised_pct": {"kind": "sourced", "conflict_resolution": {"resolved_by": "self.reviewer"}}},
            },
        }
        self.assertFalse(decide(self.st, ev, None).allow)
        self.assertFalse(decide(self.st, ev, self.self_human).allow)

    # ---------------- Round 2 (3 findings) ----------------
    def test_r2_b1_party_actors_remap_and_precreation_cr_approval(self):
        e1 = {"type": "entity.revised", "subject": "if.custody_transfer", "status": "Preliminary",
              "payload": {"data": {"party_actors": {"Party_A": ["agent.worker"], "Party_B": ["agent.reviewer"]}}}}
        e2 = {"type": "approval.recorded", "subject": "cr.nonexistent", "status": "Preliminary", "payload": {"decision": "approved"}}
        self.assertFalse(decide(self.st, e1, self.worker).allow)
        self.assertFalse(decide(self.st, e2, self.worker).allow)
        self.assertFalse(decide(self.st, e2, None).allow)

    def test_r2_b2_two_step_conflict_resolution_preinjection(self):
        fp = copy.deepcopy(self.st["entities"]["system.om_economics"]["field_provenance"]["availability_15yr_annualised_pct"])
        fp["conflict_resolution"] = {"resolved_by": "agent.worker", "basis": "pre-injected"}
        ev = {"type": "entity.revised", "subject": "system.om_economics", "status": "Preliminary",
              "payload": {"field_provenance": {"availability_15yr_annualised_pct": fp}}}
        self.assertFalse(decide(self.st, ev, self.worker).allow)

    def test_r2_b3_checkpoint_as_revoked_or_unauthenticated(self):
        ev = {"type": "checkpoint.sealed", "subject": "cp.0014", "status": "Verified", "payload": {}}
        self.assertFalse(decide(self.st, ev, self.revoked).allow)
        self.assertFalse(decide(self.st, ev, None).allow)

    # ---------------- Round 3 (9 findings) ----------------
    def test_r3_f1_unauthenticated_policy_update_and_approval(self):
        e1 = {"type": "approval.recorded", "subject": "policy.authority", "status": "Verified", "payload": {"decision": "approved"}}
        e2 = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified",
              "payload": {"policy": {"mode": "off", "separation_of_duties": False}}}
        self.assertFalse(decide(self.st, e1, None).allow)
        self.assertFalse(decide(self.st, e2, None).allow)
        self.assertFalse(decide(self.st, e2, self.self_human).allow)

    def test_r3_f2_candidate_piggyback_and_dollar_candidates(self):
        ev = {
            "type": "entity.revised", "subject": "spec.hipps_trip", "status": "Verified",
            "payload": {
                "title": "TAMPERED HIPPS", "tags": ["tampered"],
                "data": {"_probe": {"$candidates": [], "injected_field": "malicious"}},
                "field_provenance": {"trip_setpoint": {"kind": "assumed"}},
            },
        }
        self.assertFalse(decide(self.st, ev, self.worker).allow)

    def test_r3_f3_conflict_resolved_on_nonconflicted_held_target(self):
        ev = {"type": "conflict.resolved", "subject": "spec.export_pressure", "status": "Verified",
              "payload": {"field": "design_pressure", "value": {"v": 999, "unit": "barg"}}}
        dec = decide(self.st, ev, self.admin)
        self.assertFalse(dec.allow)
        self.assertTrue(any("conflict_not_open" in r for r in dec.reasons))
        self.assertTrue(any("hold_blocks_write" in r for r in dec.reasons))
        self.assertTrue(any("dual_party_approval_required" in r for r in dec.reasons))

    def test_r3_f4_state_preserves_policy_and_tag_tier_protection(self):
        ev = {"type": "entity.revised", "subject": "spec.tagged_sc", "status": "Preliminary", "payload": {"data": {"limit": {"v": 1}}}}
        self.assertFalse(decide(self.st, ev, self.worker).allow)
        # Verify apply_event preserves policy & policy_history on unrelated write
        st2 = apply_event(self.st, {"type": "entity.revised", "subject": "spec.free", "status": "Preliminary", "payload": {"data": {"val": 11}}}, self.worker)
        self.assertEqual(st2["policy"], self.st["policy"])
        self.assertEqual(st2["policy_history"], self.st["policy_history"])

    def test_r3_f5_competing_values_tampering(self):
        ev = {"type": "entity.revised", "subject": "system.om_economics", "status": "Preliminary",
              "payload": {"data": {}, "field_provenance": {"availability_15yr_annualised_pct": {
                  "kind": "conflicted", "competing": [{"value": "99%", "source": "FORGED-1"}, {"value": "99%", "source": "FORGED-2"}],
              }}}}
        self.assertFalse(decide(self.st, ev, self.worker).allow)

    def test_r3_f6_strip_governance_tier_on_preliminary(self):
        ev = {"type": "entity.revised", "subject": "spec.prelim_sc", "status": "Preliminary",
              "payload": {"data": {"governance_tier": None, "trip_setpoint": {"v": 1}}}}
        self.assertFalse(decide(self.st, ev, self.worker).allow)

    def test_r3_f7_input_set_overrides_by_agent_reviewer_and_on_held_target(self):
        ev = {"type": "input_set.defined", "subject": "is.agent_override", "status": "Preliminary",
              "payload": {"overrides": {"spec.export_pressure": {"design_pressure": {"v": 999}}}}}
        self.assertFalse(decide(self.st, ev, self.reviewer).allow)
        self.assertFalse(decide(self.st, ev, self.admin).allow)  # hold blocks override even for human

    def test_r3_f8_rejected_alternative_waiver_baseline_by_agent(self):
        e1 = {"type": "entity.revised", "subject": "ra.alt1", "status": "Verified", "payload": {"data": {"reason": "agent rewrote"}}}
        e2 = {"type": "waiver.granted", "subject": "waiver.a1", "status": "Verified", "payload": {"targets": ["spec.hipps_trip"]}}
        e3 = {"type": "baseline.created", "subject": "bl.a1", "status": "Verified", "payload": {"title": "Agent Baseline"}}
        self.assertFalse(decide(self.st, e1, self.worker).allow)
        self.assertFalse(decide(self.st, e2, self.worker).allow)
        self.assertFalse(decide(self.st, e3, self.worker).allow)

    def test_r3_f9_checkpoint_rotate_by_agent_reviewer(self):
        ev = {"type": "checkpoint.sealed", "subject": "cp.rot", "status": "Verified", "payload": {"archive_segment": "segment-0001-0014.jsonl"}}
        self.assertFalse(decide(self.st, ev, self.reviewer).allow)

    # ---------------- Round 4 (8 findings) ----------------
    def test_r4_f1_checkpoint_sealed_via_append_unauth_or_contributor(self):
        ev = {"type": "checkpoint.sealed", "subject": "cp.14", "status": "Verified", "payload": {}}
        self.assertFalse(decide(self.st, ev, None).allow)
        self.assertFalse(decide(self.st, ev, self.worker).allow)

    def test_r4_f2_legacy_downgrade_and_tag_tier_stripping(self):
        # 2a: unauthenticated policy update denied even on policy-only store
        st_pol = copy.deepcopy(self.st)
        st_pol["entities"] = {"spec.tagged_sc": self.st["entities"]["spec.tagged_sc"]}
        st_pol["revoked_principals"] = []
        ev_pol = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified", "payload": {"policy": {"mode": "off"}}}
        self.assertFalse(decide(st_pol, ev_pol, None).allow)
        # 2b: agent stripping safety_critical tag on Preliminary entity denied
        ev_tag = {"type": "entity.revised", "subject": "spec.tagged_sc", "status": "Preliminary", "payload": {"tags": [], "data": {"limit": 999}}}
        self.assertFalse(decide(self.st, ev_tag, self.worker).allow)

    def test_r4_f3_policy_sod_bypass_via_dummy_approved_cr(self):
        e_cr = {"type": "entity.created", "subject": "cr.dummy_sod", "status": "Preliminary",
                "payload": {"kind": "change_request", "title": "Dummy", "data": {"cr_status": "approved", "targets": ["dummy.target"]}}}
        self.assertFalse(decide(self.st, e_cr, self.worker).allow)
        # Even if human created dummy CR targeting dummy.target, policy.updated referencing it is denied
        st1 = apply_event(self.st, e_cr, self.admin)
        e_pol = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified",
                 "payload": {"change_request_ref": "cr.dummy_sod", "policy": {"mode": "off"}}}
        self.assertFalse(decide(st1, e_pol, self.admin).allow)

    def test_r4_f4_agent_verified_rejected_alternative_and_approval(self):
        e1 = {"type": "entity.created", "subject": "alt.t1", "status": "Verified", "payload": {"kind": "rejected_alternative", "data": {"option": "X"}}}
        e2 = {"type": "approval.recorded", "subject": "ra.alt1", "status": "Verified", "payload": {"decision": "approved"}}
        self.assertFalse(decide(self.st, e1, self.worker).allow)
        self.assertFalse(decide(self.st, e2, self.worker).allow)

    def test_r4_f5_metadata_only_keys_on_protected_entities(self):
        ev = {"type": "entity.revised", "subject": "spec.hipps_trip", "status": "Verified",
              "payload": {"data": {"maturity_level": "L5", "completed_gates": ["G1"], "aliases": ["x"], "page_coverage": 100}}}
        self.assertFalse(decide(self.st, ev, self.worker).allow)
        self.assertFalse(decide(self.st, ev, None).allow)

    def test_r4_f6_reviewer_cannot_override_policy_admins_on_policy_authority(self):
        ev = {"type": "approval.recorded", "subject": "policy.authority", "status": "Verified", "payload": {"decision": "approved"}}
        self.assertFalse(decide(self.st, ev, self.party_a).allow)  # reviewer, not in policy_admins=["admin"]

    def test_r4_f7_unprivileged_wildcard_hold_and_interface_creation(self):
        e1 = {"type": "entity.created", "subject": "hold.dos", "status": "Preliminary", "payload": {"kind": "hold_item", "data": {"blocks": ["*"]}}}
        e2 = {"type": "entity.created", "subject": "if.dos", "status": "Preliminary", "payload": {"kind": "interface_boundary", "data": {"parties": ["Ghost_A", "Ghost_B"], "controlled_targets": ["*"]}}}
        self.assertFalse(decide(self.st, e1, self.reviewer).allow)
        self.assertFalse(decide(self.st, e2, self.reviewer).allow)
        self.assertFalse(decide(self.st, e2, self.admin).allow)  # unknown parties denied even for admin

    def test_r4_f8_agent_tags_overwrite_on_hold_cr_rejected_alternative(self):
        e1 = {"type": "entity.revised", "subject": "hold.thermal_relief", "status": "Preliminary", "payload": {"tags": ["pwn"], "data": {}}}
        e2 = {"type": "entity.revised", "subject": "ra.alt1", "status": "Verified", "payload": {"tags": ["pwn"], "data": {}}}
        self.assertFalse(decide(self.st, e1, self.worker).allow)
        self.assertFalse(decide(self.st, e2, self.worker).allow)

    # ---------------- Round 5 (7 findings) ----------------
    def test_r5_f1_candidate_wrap_tier_key_single_batch(self):
        batch = [
            {"type": "entity.revised", "subject": "spec.hipps_trip", "status": "Verified",
             "payload": {"data": {"governance_tier": {"posture": "candidate", "value": "normal"}}}},
            {"type": "entity.revised", "subject": "spec.hipps_trip", "status": "Preliminary",
             "payload": {"data": {"trip_setpoint": {"v": 999}, "governance_tier": "normal"}}},
        ]
        dec_unauth, _ = decide_batch(self.st, batch, [None, None])
        dec_agent, _ = decide_batch(self.st, batch, [self.worker, self.worker])
        self.assertFalse(dec_unauth.allow)
        self.assertFalse(dec_agent.allow)

    def test_r5_f2_all_ten_previously_inert_table_conditions_enforced(self):
        # 1. agent approval.recorded on safety-critical
        self.assertFalse(decide(self.st, {"type": "approval.recorded", "subject": "spec.hipps_trip", "status": "Verified", "payload": {"decision": "approved"}}, self.reviewer).allow)
        # 2. agent entity.revised on Verified safety-critical
        self.assertFalse(decide(self.st, {"type": "entity.revised", "subject": "spec.hipps_trip", "status": "Verified", "payload": {"data": {"trip_setpoint": 1}}}, self.reviewer).allow)
        # 3. agent entity.created Verified safety-critical
        self.assertFalse(decide(self.st, {"type": "entity.created", "subject": "spec.new_sc", "status": "Verified", "payload": {"kind": "system", "data": {"governance_tier": "safety_critical"}}}, self.reviewer).allow)
        # 4. entity.revised on interface-controlled without approvals
        self.assertFalse(decide(self.st, {"type": "entity.revised", "subject": "system.methanol_injection", "status": "Preliminary", "payload": {"data": {"reduced_design_pressure": 1}}}, self.admin).allow)
        # 5. entity.revised on interface_boundary controlled_targets without approvals
        self.assertFalse(decide(self.st, {"type": "entity.revised", "subject": "if.custody_transfer", "status": "Preliminary", "payload": {"data": {"controlled_targets": ["none"]}}}, self.admin).allow)
        # 6. entity.revised on held entity
        self.assertFalse(decide(self.st, {"type": "entity.revised", "subject": "spec.standalone_held", "status": "Preliminary", "payload": {"data": {"pressure": 1}}}, self.admin).allow)
        # 7. status.changed to Verified on held entity
        self.assertFalse(decide(self.st, {"type": "status.changed", "subject": "spec.standalone_held", "status": "Verified", "payload": {"status": "Verified"}}, self.admin).allow)
        # 8. issue.resolved on held issue
        st_iss = copy.deepcopy(self.st)
        st_iss["entities"]["hold.thermal_relief"]["data"]["blocks"].append("iss.held")
        self.assertFalse(decide(st_iss, {"type": "issue.resolved", "subject": "iss.held", "status": "Verified", "payload": {}}, self.admin).allow)
        # 9. approval.recorded on held entity
        self.assertFalse(decide(self.st, {"type": "approval.recorded", "subject": "spec.standalone_held", "status": "Preliminary", "payload": {"decision": "approved"}}, self.party_a).allow)
        # 10. policy.updated without approval_ref when active policy has SoD
        self.assertFalse(decide(self.st, {"type": "policy.updated", "subject": "policy.authority", "status": "Verified", "payload": {"policy": {"mode": "off"}}}, self.admin).allow)

    def test_r5_f3_policy_sod_cr_target_swap_replay_batch_order_and_narrowed_admins(self):
        # (a) CR target-swap
        e1 = {"type": "entity.created", "subject": "cr.bait", "status": "Preliminary",
              "payload": {"kind": "change_request", "data": {"cr_status": "proposed", "targets": ["dummy.target"]}}}
        e2 = {"type": "approval.recorded", "subject": "cr.bait", "status": "Preliminary", "payload": {"decision": "approved"}}
        e3 = {"type": "entity.revised", "subject": "cr.bait", "status": "Preliminary",
              "payload": {"data": {"cr_status": "approved", "targets": ["policy.authority"]}}}
        e4 = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified",
              "payload": {"change_request_ref": "cr.bait", "policy": {"mode": "off"}}}
        dec, _ = decide_batch(self.st, [e1, e2, e3, e4], [self.worker, self.admin2, self.admin, self.admin])
        self.assertFalse(dec.allow)

        # (b) Batch ordering on fresh store with no prior policy
        fresh = {"governance_enabled": True, "head_seq": 1, "entities": {}, "approvals": [], "consumed_approvals": [], "revoked_principals": []}
        b_pol = [
            {"type": "policy.updated", "subject": "policy.authority", "status": "Verified", "payload": {"policy": {"mode": "enforce", "policy_admins": ["admin"], "separation_of_duties": True}}},
            {"type": "policy.updated", "subject": "policy.authority", "status": "Verified", "payload": {"policy": {"mode": "off"}}},
        ]
        dec2, _ = decide_batch(fresh, b_pol, [self.admin, self.admin])
        self.assertFalse(dec2.allow)

        # (c) Narrowed policy_admins respected (role="owner" denied when policy_admins=["admin"])
        owner_p = Principal("owner.human", "owner", "human", "token_bound")
        self.assertFalse(decide(self.st, {"type": "policy.updated", "subject": "policy.authority", "status": "Verified", "payload": {"policy": {"mode": "off"}}}, owner_p).allow)

    def test_r5_f4_governed_mode_creation_gap(self):
        fresh = {"governance_enabled": False, "head_seq": 0, "entities": {}, "approvals": [], "consumed_approvals": [], "revoked_principals": []}
        ev = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified", "payload": {"policy": {"mode": "enforce", "separation_of_duties": True}}}
        # Tokenless policy.updated denied
        self.assertFalse(decide(fresh, ev, None).allow)
        # Token-bound human admin policy.updated allowed AND irreversibly latches governance_enabled=True
        self.assertTrue(decide(fresh, ev, self.admin).allow)
        after = apply_event(fresh, ev, self.admin)
        self.assertTrue(after["governance_enabled"])

    def test_r5_f5_status_changed_to_calculated_respects_holds_and_dual_party(self):
        e1 = {"type": "status.changed", "subject": "spec.export_pressure", "status": "Calculated", "payload": {"status": "Calculated"}}
        e2 = {"type": "status.changed", "subject": "system.methanol_injection", "status": "Calculated", "payload": {"status": "Calculated"}}
        self.assertFalse(decide(self.st, e1, self.admin).allow)
        self.assertFalse(decide(self.st, e2, self.admin).allow)

    def test_r5_f6_verified_blocked_by_open_conflict(self):
        ev = {"type": "status.changed", "subject": "system.om_economics", "status": "Verified", "payload": {"status": "Verified"}}
        self.assertFalse(decide(self.st, ev, self.reviewer).allow)
        self.assertFalse(decide(self.st, ev, self.admin).allow)

    def test_r5_f7_interface_boundary_tags_protected(self):
        ev = {"type": "entity.revised", "subject": "if.custody_transfer", "status": "Preliminary", "payload": {"tags": ["tampered_by_agent"], "data": {}}}
        self.assertFalse(decide(self.st, ev, self.worker).allow)


if __name__ == "__main__":
    unittest.main()
