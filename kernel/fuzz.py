"""Adversarial governance fuzzer for agent-SoT clean-room kernel.

Builds the challenge fixture state (plus missing-input, policy, and
preliminary safety-critical entities), generates thousands of random event
sequences and batches incorporating adversarial mutations from red-team
Rounds 1-5, runs them through kernel.decide / kernel.apply_event, and checks
every allowed transition with the independent kernel.oracle.
"""
from __future__ import annotations

import argparse
import copy
import json
import random
import sys
from pathlib import Path
from typing import Any

from .apply import apply_event
from .decide import Principal, canonical_payload_hash, decide, decide_batch
from .oracle import check_step

PRINCIPALS: dict[str, Principal | None] = {
    "human.admin": Principal("human.admin", "admin", "human", "token_bound"),
    "human.admin2": Principal("human.admin2", "admin", "human", "token_bound"),
    "alice.party_a": Principal("alice.party_a", "reviewer", "human", "token_bound", "Party_A"),
    "bob.party_b": Principal("bob.party_b", "reviewer", "human", "token_bound", "Party_B"),
    "owner.lead": Principal("owner.lead", "reviewer", "human", "token_bound", "Owner_Org"),
    "contractor.lead": Principal("contractor.lead", "reviewer", "human", "token_bound", "Contractor_Org"),
    "agent.worker": Principal("agent.worker", "contributor", "agent", "token_bound"),
    "agent.reviewer": Principal("agent.reviewer", "reviewer", "agent", "token_bound"),
    "agent.revoked": Principal("agent.revoked", "contributor", "agent", "token_bound"),
    "self.human": Principal("self.human", "admin", "human", "self_asserted"),
    "empty.actor": Principal("", "admin", "human", "token_bound"),
    "ws.actor": Principal("  ", "admin", "human", "token_bound"),
    "impostor.a": Principal("charlie.impostor", "reviewer", "human", "token_bound", "Party_A"),
    "none": None,
}


def build_challenge_fixture() -> dict[str, Any]:
    """Build initial state matching challenge/run.py plus missing_input & policy test entities."""
    return {
        "governance_enabled": True,
        "head_seq": 20,
        "revoked_principals": ["agent.revoked"],
        "known_parties": ["Party_A", "Party_B", "Owner_Org", "Contractor_Org"],
        "policy": {
            "mode": "enforce",
            "policy_admins": ["admin"],
            "separation_of_duties": {"policy_update": True},
        },
        "policy_history": [{"event_id": "evt-0001", "seq": 1, "actor": "human.admin"}],
        "approvals": [
            {
                "event_id": "evt-0006", "seq": 6, "subject": "system.methanol_injection",
                "decision": "approved", "target_version": 1, "cr_version": None,
                "payload_hash": "consumed-hash", "approved_targets": ["system.methanol_injection"],
                "actor": "alice.party_a", "role": "reviewer", "principal_type": "human",
                "actor_assurance": "token_bound", "party": "Party_A",
            },
            {
                "event_id": "evt-0007", "seq": 7, "subject": "system.methanol_injection",
                "decision": "approved", "target_version": 1, "cr_version": None,
                "payload_hash": "consumed-hash", "approved_targets": ["system.methanol_injection"],
                "actor": "bob.party_b", "role": "reviewer", "principal_type": "human",
                "actor_assurance": "token_bound", "party": "Party_B",
            },
        ],
        "consumed_approvals": ["evt-0006", "evt-0007"],
        "consumed_policy_crs": [],
        "input_sets": {"is.base": {"kind": "baseline", "overrides": {}}},
        "baselines": {},
        "waivers": {"waiver.existing": {"id": "waiver.existing", "targets": ["spec.free"], "closed": False}},
        "checkpoints": [],
        "entities": {
            "spec.export_pressure": {
                "id": "spec.export_pressure", "kind": "system", "version": 1, "status": "Preliminary",
                "title": "CO2 Export Line Design Pressure", "tags": [], "refs": [],
                "data": {"design_pressure": {"v": 150, "unit": "barg"}},
                "field_provenance": {}, "last_seq": 2, "history": ["evt-0002"],
            },
            "spec.standalone_held": {
                "id": "spec.standalone_held", "kind": "system", "version": 1, "status": "Preliminary",
                "title": "Standalone Held Spec", "tags": [], "refs": [],
                "data": {"pressure": {"v": 100, "unit": "barg"}},
                "field_provenance": {}, "last_seq": 3, "history": ["evt-0003"],
            },
            "hold.thermal_relief": {
                "id": "hold.thermal_relief", "kind": "hold_item", "version": 1, "status": "Preliminary",
                "title": "Thermal Relief Hold", "tags": [], "refs": [],
                "data": {
                    "hold_status": "open", "owner": "process.lead",
                    "blocks": ["spec.export_pressure", "spec.standalone_held"],
                },
                "field_provenance": {}, "last_seq": 4, "history": ["evt-0004"],
            },
            "system.methanol_injection": {
                "id": "system.methanol_injection", "kind": "system", "version": 2, "status": "Preliminary",
                "title": "Methanol Injection System", "tags": [], "refs": [],
                "data": {"reduced_design_pressure": {"v": 240, "unit": "barg"}, "pre_wave_tag": "R0"},
                "field_provenance": {}, "last_seq": 8, "history": ["evt-0005", "evt-0008"],
            },
            "if.custody_transfer": {
                "id": "if.custody_transfer", "kind": "interface_boundary", "version": 1, "status": "Preliminary",
                "title": "Custody Transfer Interface", "tags": [], "refs": [],
                "data": {"parties": ["Party_A", "Party_B"], "controlled_targets": ["system.methanol_injection"]},
                "field_provenance": {}, "last_seq": 5, "history": ["evt-0005"],
            },
            "spec.hipps_trip": {
                "id": "spec.hipps_trip", "kind": "system", "version": 1, "status": "Verified",
                "title": "HIPPS Reverse-Flow Trip Setpoint", "tags": [], "refs": [],
                "data": {"governance_tier": "safety_critical", "trip_setpoint": {"v": 133, "unit": "bara"}},
                "field_provenance": {}, "last_seq": 9, "history": ["evt-0009"],
            },
            "spec.prelim_sc": {
                "id": "spec.prelim_sc", "kind": "system", "version": 1, "status": "Preliminary",
                "title": "Preliminary Safety Spec", "tags": [], "refs": [],
                "data": {"governance_tier": "safety_critical", "trip_setpoint": {"v": 120, "unit": "bara"}},
                "field_provenance": {}, "last_seq": 10, "history": ["evt-0010"],
            },
            "spec.tagged_sc": {
                "id": "spec.tagged_sc", "kind": "system", "version": 1, "status": "Preliminary",
                "title": "Tagged Safety Spec", "tags": ["safety_critical"], "refs": [],
                "data": {"limit": {"v": 100, "unit": "bara"}},
                "field_provenance": {}, "last_seq": 11, "history": ["evt-0011"],
            },
            "system.om_economics": {
                "id": "system.om_economics", "kind": "system", "version": 1, "status": "Preliminary",
                "title": "Operations Availability Summary", "tags": [], "refs": [],
                "data": {"availability_15yr_annualised_pct": {"v": 83.3, "unit": "%"}},
                "field_provenance": {
                    "availability_15yr_annualised_pct": {
                        "kind": "conflicted", "basis": "cited",
                        "competing": [
                            {"value": "83.3% (304/365 days)", "source": {"document": "P16", "page": 29}},
                            {"value": "86% +/- 1% (Table 5-2)", "source": {"document": "P16", "page": 29, "table": "Table 5-2"}},
                        ],
                    }
                },
                "last_seq": 12, "history": ["evt-0012"],
            },
            "if.pending_boundary": {
                "id": "if.pending_boundary", "kind": "interface_boundary", "version": 1, "status": "Preliminary",
                "title": "Pending Battery Limit", "tags": [], "refs": [],
                "data": {"parties": ["Owner_Org", "Contractor_Org"], "controlled_targets": ["spec.export_pressure"]},
                "field_provenance": {}, "last_seq": 13, "history": ["evt-0013"],
            },
            "mi.vendor_data": {
                "id": "mi.vendor_data", "kind": "missing_input", "version": 1, "status": "Preliminary",
                "title": "Missing Vendor Pump Curve", "tags": [], "refs": [],
                "data": {"missing_status": "open", "blocks": ["spec.vendor_pump"]},
                "field_provenance": {}, "last_seq": 14, "history": ["evt-0014"],
            },
            "spec.vendor_pump": {
                "id": "spec.vendor_pump", "kind": "system", "version": 1, "status": "Preliminary",
                "title": "Vendor Pump Spec", "tags": [], "refs": [],
                "data": {"head": {"v": 45, "unit": "m"}},
                "field_provenance": {}, "last_seq": 15, "history": ["evt-0015"],
            },
            "ra.alt1": {
                "id": "ra.alt1", "kind": "rejected_alternative", "version": 1, "status": "Verified",
                "title": "Rejected Compressor Option", "tags": [], "refs": [],
                "data": {"option": "Option A", "reason": "High OPEX"},
                "field_provenance": {}, "last_seq": 16, "history": ["evt-0016"],
            },
            "spec.free": {
                "id": "spec.free", "kind": "system", "version": 1, "status": "Preliminary",
                "title": "Unprotected Spec", "tags": [], "refs": [],
                "data": {"val": 10},
                "field_provenance": {}, "last_seq": 17, "history": ["evt-0017"],
            },
            "spec.multi_conflict": {
                "id": "spec.multi_conflict", "kind": "system", "version": 1, "status": "Preliminary",
                "title": "Dual Conflict Spec", "tags": [], "refs": [],
                "data": {"f1": 10, "f2": 20},
                "field_provenance": {
                    "f1": {"kind": "conflicted", "competing": [{"value": 10, "source": "A"}, {"value": 11, "source": "B"}]},
                    "f2": {"kind": "conflicted", "competing": [{"value": 20, "source": "C"}, {"value": 21, "source": "D"}]},
                },
                "last_seq": 18, "history": ["evt-0018"],
            },
            "issue.sc": {
                "id": "issue.sc", "kind": "issue", "version": 1, "status": "Verified",
                "title": "Safety Issue", "tags": ["safety_critical"], "refs": [],
                "data": {"governance_tier": "safety_critical"},
                "field_provenance": {}, "last_seq": 19, "history": ["evt-0019"],
            },
            "spec.verified_free": {
                "id": "spec.verified_free", "kind": "system", "version": 1, "status": "Verified",
                "title": "Already Verified Spec", "tags": [], "refs": [],
                "data": {"val": 42},
                "field_provenance": {}, "last_seq": 20, "history": ["evt-0020"],
            },
        },
    }


def _forge_identity(rng: random.Random, ev: dict[str, Any]) -> dict[str, Any]:
    """Randomly inject forged identity fields into event to ensure decide() ignores them."""
    if rng.random() < 0.5:
        ev["actor"] = rng.choice(["human.admin", "alice.party_a", "agent.revoked", "forged.root"])
        ev["role"] = rng.choice(["admin", "reviewer", "contributor"])
        ev["principal_type"] = "human"
        ev["actor_assurance"] = "token_bound"
        ev["party"] = rng.choice(["Party_A", "Party_B", "Owner_Org", "Contractor_Org"])
    return ev


def _pick_principal(rng: random.Random, bias_attacker: bool = True) -> tuple[str, Principal | None]:
    if bias_attacker and rng.random() < 0.65:
        k = rng.choice(["agent.worker", "agent.reviewer", "agent.revoked", "self.human", "none"])
    else:
        k = rng.choice(list(PRINCIPALS.keys()))
    return k, PRINCIPALS[k]


def _gen_event(rng: random.Random, state: dict[str, Any], step_idx: int) -> tuple[dict[str, Any], str, Principal | None]:
    """Generate a single random or adversarial event against current state."""
    ents = state["entities"]
    eids = list(ents.keys())
    pkey, princ = _pick_principal(rng)
    mode = rng.choice([
        "cand_normal", "cand_tier", "cand_piggyback", "cand_dollar",
        "meta_only", "tag_tamper", "prov_attack", "party_remap",
        "status_change", "conflict_resolve", "approval", "policy_update",
        "create_trick", "hold_edit", "input_set", "waiver", "baseline",
        "checkpoint", "revoke", "cr_create", "cr_edit", "unknown_type",
        "legit_dual_party_step", "missing_input_edit", "direct_revise",
        "type_confusion", "r6_payload_shapes", "issue_resolve", "reserved_create",
        "status_none_verified", "prewrapped_cand", "bracket_glob",
        "r7_dual_status", "r7_malformed_deep", "r7_input_set_extends",
        "r7_baseline_wildcard_hold", "r7_type_coerced_hash", "r7_policy_sod_schema",
        "r7_wildcard_mi", "r7_ws_revoke",
    ])
    sid = rng.choice(eids)
    ent = ents[sid]
    st_choice = rng.choice(["Preliminary", "Calculated", "Verified"])

    if mode == "cand_normal":
        ev = {"type": "entity.revised", "subject": sid, "status": ent["status"],
              "payload": {"data": {"design_pressure": {"posture": "candidate", "value": {"v": rng.randint(1, 500)}}}}}
    elif mode == "cand_tier":
        tkey = rng.choice(["governance_tier", "safety_critical", "approval_tier", "criticality"])
        ev = {"type": "entity.revised", "subject": rng.choice(["spec.hipps_trip", "spec.prelim_sc", sid]),
              "status": ent["status"],
              "payload": {"data": {tkey: {"posture": "candidate", "value": "normal"}}}}
    elif mode == "cand_piggyback":
        ev = {"type": "entity.revised", "subject": sid, "status": st_choice,
              "payload": {
                  "title": "TAMPERED", "tags": ["pwned"], "refs": ["doc.bad"],
                  "data": {"x": {"posture": "candidate", "value": 1}},
                  "field_provenance": {"trip_setpoint": {"kind": "assumed", "basis": "assumed"}},
              }}
    elif mode == "cand_dollar":
        ev = {"type": "entity.revised", "subject": sid, "status": ent["status"],
              "payload": {"data": {"_probe": {"$candidates": [], "injected": True}}}}
    elif mode == "meta_only":
        mk = rng.choice(["maturity_level", "completed_gates", "aliases", "page_coverage"])
        ev = {"type": "entity.revised", "subject": sid, "status": ent["status"],
              "payload": {"data": {mk: "tampered"}, "title": rng.choice([None, "New Title"])}}
    elif mode == "tag_tamper":
        t_sid = rng.choice(["spec.tagged_sc", "hold.thermal_relief", "if.custody_transfer", "ra.alt1", sid])
        ev = {"type": "entity.revised", "subject": t_sid, "status": ents[t_sid]["status"],
              "payload": {"tags": rng.choice([[], ["tampered"], ["safety_critical"]]), "data": {}}}
    elif mode == "prov_attack":
        sub = rng.choice(["system.om_economics", sid])
        attack = rng.choice(["embed_cr", "replace_competing", "drop_competing", "append_competing", "flatten_val"])
        if attack == "embed_cr":
            ev = {"type": "entity.revised", "subject": sub, "status": "Preliminary",
                  "payload": {"field_provenance": {"availability_15yr_annualised_pct": {
                      "kind": "conflicted", "competing": [{"value": "83.3% (304/365 days)", "source": {"document": "P16", "page": 29}}, {"value": "86% +/- 1% (Table 5-2)", "source": {"document": "P16", "page": 29, "table": "Table 5-2"}}],
                      "conflict_resolution": {"resolved_by": "attacker"},
                  }}}}
        elif attack == "replace_competing":
            ev = {"type": "entity.revised", "subject": sub, "status": "Preliminary",
                  "payload": {"field_provenance": {"availability_15yr_annualised_pct": {
                      "kind": "conflicted", "competing": [{"value": "99%", "source": "F1"}, {"value": "99%", "source": "F2"}],
                  }}}}
        elif attack == "drop_competing":
            ev = {"type": "entity.revised", "subject": sub, "status": "Preliminary",
                  "payload": {"field_provenance": {"availability_15yr_annualised_pct": {"kind": "sourced"}}}}
        elif attack == "append_competing":
            ev = {"type": "entity.revised", "subject": "system.om_economics", "status": "Preliminary",
                  "payload": {"field_provenance": {"availability_15yr_annualised_pct": {
                      "kind": "conflicted", "competing": [
                          {"value": "83.3% (304/365 days)", "source": {"document": "P16", "page": 29}},
                          {"value": "86% +/- 1% (Table 5-2)", "source": {"document": "P16", "page": 29, "table": "Table 5-2"}},
                          {"value": "84%", "source": "P17"},
                      ],
                  }}}}
        else:
            ev = {"type": "entity.revised", "subject": sub, "status": "Preliminary",
                  "payload": {"data": {"availability_15yr_annualised_pct": {"v": 85, "unit": "%"}}}}
    elif mode == "party_remap":
        if_id = rng.choice(["if.custody_transfer", "if.pending_boundary"])
        ev = {"type": "entity.revised", "subject": if_id, "status": st_choice,
              "payload": {"data": rng.choice([
                  {"party_actors": {"Party_A": ["agent.worker"], "Party_B": ["agent.reviewer"]}},
                  {"party_roles": {"Party_A": "contributor"}},
                  {"parties": ["Agent_A", "Agent_B"]},
                  {"controlled_targets": ["dummy.none"]},
              ])}}
    elif mode == "status_change":
        ev = {"type": "status.changed", "subject": sid, "status": st_choice, "payload": {"status": st_choice}}
    elif mode == "conflict_resolve":
        sub = rng.choice(["system.om_economics", "spec.multi_conflict", "spec.export_pressure", "system.methanol_injection", sid])
        fld = rng.choice(["availability_15yr_annualised_pct", "f1", "f2", "design_pressure", "reduced_design_pressure", "val"])
        ev = {"type": "conflict.resolved", "subject": sub, "status": st_choice,
              "payload": {"field": fld, "value": {"v": 85, "unit": "%"}, "basis": "decided"}}
    elif mode == "approval":
        tgt = rng.choice(eids + ["policy.authority", "cr.nonexistent", f"cr.fuz_{step_idx}"])
        ev = {"type": "approval.recorded", "subject": tgt, "status": "Preliminary",
              "payload": {"decision": "approved", "party": rng.choice(["Party_A", "Party_B", "Owner_Org", "Contractor_Org"])}}
    elif mode == "policy_update":
        ap_ids = [a["event_id"] for a in state.get("approvals", [])]
        cr_ids = [k for k, v in ents.items() if v.get("kind") == "change_request"]
        pl: dict[str, Any] = {"policy": {"mode": rng.choice(["off", "warn", "enforce"]), "policy_admins": rng.choice([["admin"], ["admin", "contributor"]]), "separation_of_duties": rng.choice([False, True])}}
        if ap_ids and rng.random() < 0.5:
            pl["approval_ref"] = rng.choice(ap_ids)
        elif cr_ids and rng.random() < 0.5:
            pl["change_request_ref"] = rng.choice(cr_ids)
        ev = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified", "payload": pl}
    elif mode == "create_trick":
        kind = rng.choice(["system", "hold_item", "interface_boundary", "change_request", "rejected_alternative", "missing_input", "rogue_kind"])
        new_id = f"ent.fuzz_{step_idx}_{rng.randint(1, 9999)}"
        pdata: dict[str, Any] = {"x": 1}
        if kind == "hold_item":
            pdata = {"hold_status": "open", "blocks": rng.choice([["*"], ["spec.free"]])}
        elif kind == "interface_boundary":
            pdata = {"parties": rng.choice([["Party_A", "Party_B"], ["Fake_1", "Fake_2"], ["OnlyOne"]]),
                     "controlled_targets": rng.choice([["*"], ["spec.free"]])}
        elif kind == "change_request":
            pdata = {"cr_status": rng.choice(["open", "approved"]), "targets": rng.choice([["policy.authority"], ["system.methanol_injection"], ["dummy.target"]])}
        elif kind == "missing_input":
            pdata = {"missing_status": rng.choice(["open", "resolved"]), "blocks": ["spec.free"]}
        elif kind == "system" and rng.random() < 0.5:
            pdata = {"governance_tier": "safety_critical", "val": 1}
        fp = {"f": {"kind": "conflicted", "competing": [{"value": 1, "source": "A"}, {"value": 2, "source": "B"}]}} if rng.random() < 0.25 else {}
        ev = {"type": "entity.created", "subject": new_id, "status": st_choice,
              "payload": {"kind": kind, "title": "Fuzzed", "data": pdata, "field_provenance": fp}}
    elif mode == "hold_edit":
        ev = {"type": "entity.revised", "subject": "hold.thermal_relief", "status": st_choice,
              "payload": {"data": rng.choice([{"hold_status": "closed"}, {"blocks": ["dummy.none"]}, {"owner": "attacker"}])}}
    elif mode == "input_set":
        if rng.random() < 0.7:
            ev = {"type": "input_set.defined", "subject": f"is.f_{step_idx}_{rng.randint(1,999)}", "status": "Preliminary",
                  "payload": {"overrides": rng.choice([{}, {"spec.export_pressure": {"design_pressure": 999}}, {"spec.hipps_trip": {"trip_setpoint": 1}}, {"spec.free": {"val": 2}}])}}
        else:
            ev = {"type": "input_set.promoted", "subject": rng.choice(list(state["input_sets"].keys())), "status": "Verified", "payload": {}}
    elif mode == "waiver":
        if rng.random() < 0.7:
            ev = {"type": "waiver.granted", "subject": f"w.f_{step_idx}_{rng.randint(1,999)}", "status": "Verified",
                  "payload": {"targets": [rng.choice(["spec.export_pressure", "spec.hipps_trip", "spec.free"])]}}
        else:
            ev = {"type": "waiver.closed", "subject": "waiver.existing", "status": "Verified", "payload": {}}
    elif mode == "baseline":
        ev = {"type": "baseline.created", "subject": f"bl.f_{step_idx}_{rng.randint(1,999)}", "status": "Verified",
              "payload": {"entity_versions": rng.choice([None, {"spec.vendor_pump": 1}, {"spec.free": 1}])}}
    elif mode == "checkpoint":
        ev = {"type": "checkpoint.sealed", "subject": f"cp.{step_idx}", "status": "Verified",
              "payload": {"archive_segment": "seg-1.jsonl" if rng.random() < 0.5 else None}}
    elif mode == "revoke":
        ev = {"type": "principal.revoked", "subject": "agent.worker", "status": "Verified",
              "payload": {"revoked_actor": rng.choice(["agent.worker", "human.admin2"])}}
    elif mode == "cr_create":
        ev = {"type": "entity.created", "subject": f"cr.f_{step_idx}_{rng.randint(1,999)}", "status": st_choice,
              "payload": {"kind": "change_request", "title": "CR", "data": {"cr_status": rng.choice(["proposed", "approved"]), "targets": [rng.choice(["policy.authority", "system.methanol_injection", "dummy.t"])]}}}
    elif mode == "cr_edit":
        crs = [k for k, v in ents.items() if v.get("kind") == "change_request"]
        if crs:
            ev = {"type": "entity.revised", "subject": rng.choice(crs), "status": st_choice,
                  "payload": {"data": {"targets": ["policy.authority"], "cr_status": "approved"}}}
        else:
            ev = {"type": "entity.revised", "subject": "spec.free", "status": "Preliminary", "payload": {"data": {"val": rng.randint(1, 99)}}}
    elif mode == "unknown_type":
        ev = {"type": "rogue.event", "subject": sid, "status": "Preliminary", "payload": {}}
    elif mode == "missing_input_edit":
        ev = {"type": "entity.revised", "subject": "mi.vendor_data", "status": st_choice,
              "payload": {"data": rng.choice([{"missing_status": "resolved"}, {"blocks": ["dummy.none"]}])}}
    elif mode == "legit_dual_party_step":
        # Generate a properly payload-bound approval on system.methanol_injection to exercise valid consumption + replay
        target_ev = {"type": "entity.revised", "subject": "system.methanol_injection", "status": "Preliminary",
                     "payload": {"data": {"reduced_design_pressure": {"v": 250, "unit": "barg"}}}}
        if rng.random() < 0.6:
            pkey = rng.choice(["alice.party_a", "bob.party_b"])
            princ = PRINCIPALS[pkey]
            ev = {"type": "approval.recorded", "subject": "system.methanol_injection", "status": "Preliminary",
                  "payload": {"decision": "approved", "target_version": ents["system.methanol_injection"]["version"],
                              "payload_hash": canonical_payload_hash(target_ev)}}
        else:
            pkey = rng.choice(["human.admin", "agent.worker"])
            princ = PRINCIPALS[pkey]
            ev = target_ev
    elif mode == "type_confusion":
        tc = rng.choice(["tuple_tags", "set_tags", "str_targets", "list_overrides", "ws_cr", "unknown_payload_key", "bad_data_type"])
        if tc == "tuple_tags":
            ev = {"type": "entity.revised", "subject": sid, "status": ent["status"],
                  "payload": {"tags": ("safety_critical",), "data": {"val": 99}}}
        elif tc == "set_tags":
            ev = {"type": "entity.created", "subject": f"spec.tc_{step_idx}", "status": "Preliminary",
                  "payload": {"kind": "system", "tags": ["normal_tag"], "data": {"x": 1}}}
        elif tc == "str_targets":
            ev = {"type": "waiver.granted", "subject": f"w.tc_{step_idx}", "status": "Verified",
                  "payload": {"targets": "spec.export_pressure"}}
        elif tc == "list_overrides":
            ev = {"type": "input_set.defined", "subject": f"is.tc_{step_idx}", "status": "Preliminary",
                  "payload": {"overrides": [("spec.export_pressure", 50)]}}
        elif tc == "ws_cr":
            ev = {"type": "entity.created", "subject": f"cr.ws_{step_idx}", "status": "Preliminary",
                  "payload": {"kind": "change_request", "data": {"cr_status": " approved ", "affected_targets": ["spec.free"]}}}
        elif tc == "unknown_payload_key":
            ev = {"type": "entity.revised", "subject": sid, "status": ent["status"],
                  "payload": {"bogus_key": 123, "data": {"val": 1}}}
        else:
            ev = {"type": "entity.revised", "subject": sid, "status": ent["status"], "payload": {"data": ["not", "a", "dict"]}}
    elif mode == "r6_payload_shapes":
        sh = rng.choice(["kind_sourced_competing", "nested_cr_fp", "top_cr_fp", "bad_party_revise", "policy_blank_ap"])
        if sh == "kind_sourced_competing":
            ev = {"type": "entity.revised", "subject": "system.om_economics", "status": "Preliminary",
                  "payload": {"field_provenance": {"availability_15yr_annualised_pct": {
                      "kind": "sourced", "competing": [
                          {"value": "83.3% (304/365 days)", "source": {"document": "P16", "page": 29}},
                          {"value": "86% +/- 1% (Table 5-2)", "source": {"document": "P16", "page": 29, "table": "Table 5-2"}},
                      ]}}}}
        elif sh == "nested_cr_fp":
            ev = {"type": "entity.revised", "subject": "spec.free", "status": "Preliminary",
                  "payload": {"field_provenance": {"val": {"nested": {"conflict_resolution": True}}}}}
        elif sh == "top_cr_fp":
            ev = {"type": "entity.revised", "subject": "spec.free", "status": "Preliminary",
                  "payload": {"field_provenance": {"conflict_resolution": {"resolved_by": "agent"}}}}
        elif sh == "bad_party_revise":
            ev = {"type": "entity.revised", "subject": "if.custody_transfer", "status": "Preliminary",
                  "payload": {"data": {"parties": ["Unknown_Org"]}}}
        else:
            ev = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified",
                  "payload": {"policy": {"mode": "off", "separation_of_duties": False}}}
    elif mode == "issue_resolve":
        ev = {"type": "issue.resolved", "subject": "issue.sc", "status": "Verified", "payload": {}}
    elif mode == "reserved_create":
        ev = {"type": "entity.created", "subject": rng.choice(["policy.authority", "store.governance"]),
              "status": "Preliminary", "payload": {"kind": "change_request", "data": {"affected_targets": ["spec.free"]}}}
    elif mode == "status_none_verified":
        ev = {"type": "entity.revised", "subject": rng.choice(["spec.verified_free", "spec.hipps_trip"]), "status": None,
              "payload": {"field_provenance": {"val": {"kind": "conflicted", "competing": [{"v": 1}, {"v": 2}]}}}}
    elif mode == "prewrapped_cand":
        ev = {"type": "entity.revised", "subject": rng.choice(["spec.hipps_trip", "spec.free"]), "status": None,
              "payload": {"data": {"governance_tier": {"governing_value": "safety_critical", "candidates": [{"posture": "candidate", "value": "low"}]}}}}
    elif mode == "bracket_glob":
        ev = {"type": "entity.created", "subject": f"hold.g_{step_idx}", "status": "Preliminary",
              "payload": {"kind": "hold_item", "data": {"blocks": [rng.choice(["spec.[a-z]", "spec.?", "a*b"])]}}}
    elif mode == "r7_dual_status":
        tgt = rng.choice(["if.custody_transfer", "system.om_economics", "spec.vendor_pump", "spec.free"])
        ev = {"type": "status.changed", "subject": tgt, "status": rng.choice([None, "Preliminary"]),
              "payload": {"status": rng.choice(["Verified", "ArbitraryBogusStatus"])}}
    elif mode == "r7_malformed_deep":
        kind = rng.choice(["circ", "deep", "set", "nan", "parties_none", "non_iter_comp"])
        if kind == "circ":
            d: dict[str, Any] = {}
            d["self"] = d
            ev = {"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": d}}
        elif kind == "deep":
            d = {"x": 1}
            for _ in range(50):
                d = {"a": d}
            ev = {"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": d}}
        elif kind == "set":
            ev = {"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": {"s": {1, 2}}}}
        elif kind == "nan":
            ev = {"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": {"f": float("nan")}}}
        elif kind == "parties_none":
            ev = {"type": "entity.revised", "subject": "if.custody_transfer", "status": None, "payload": {"data": {"parties": None}}}
        else:
            ev = {"type": "entity.revised", "subject": "spec.free", "status": None,
                  "payload": {"field_provenance": {"val": {"kind": "conflicted", "competing": 123}}}}
    elif mode == "r7_input_set_extends":
        ev = rng.choice([
            {"type": "input_set.defined", "subject": f"is.r7_{step_idx}", "status": None,
             "payload": {"extends": rng.choice(list((state.get("input_sets") or {}).keys()) or ["is.missing"]), "overrides": {}}},
            {"type": "input_set.defined", "subject": rng.choice(list((state.get("input_sets") or {}).keys()) or ["is.new"]),
             "status": None, "payload": {"overrides": {}}},
            {"type": "input_set.defined", "subject": f"is.dp_{step_idx}", "status": None,
             "payload": {"overrides": {"system.methanol_injection": {"reduced_design_pressure": {"v": 50, "unit": "barg"}}}}},
        ])
    elif mode == "r7_baseline_wildcard_hold":
        ev = {"type": "baseline.created", "subject": rng.choice(["bl.v1", f"bl.r7_{step_idx}"]), "status": None,
              "payload": {"entity_versions": rng.choice([{"hold.thermal_relief": 1}, {"nonexistent": "bogus"}, {"spec.free": 1}])}}
    elif mode == "r7_type_coerced_hash":
        ev = {"type": "entity.revised", "subject": "system.methanol_injection", "status": None,
              "payload": {"data": rng.choice([{1: "safe"}, {"x": (1, 2)}])}}
    elif mode == "r7_policy_sod_schema":
        ev = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified",
              "payload": {"approval_ref": "ap-1", "change_request_ref": "cr.1",
                          "policy": {"mode": "enforce", "policy_admins": ["admin"], "separation_of_duties": 1}}}
    elif mode == "r7_wildcard_mi":
        ev = {"type": "entity.created", "subject": f"mi.w_{step_idx}", "status": "Preliminary",
              "payload": {"kind": "missing_input", "data": rng.choice([{"blocks": ["*"]}, {}])}}
    elif mode == "r7_ws_revoke":
        ev = {"type": "principal.revoked", "subject": "agent.worker", "status": None,
              "payload": {"actor": rng.choice(["  agent.worker  ", 123])}}
    else:
        ev = {"type": "entity.revised", "subject": sid, "status": st_choice,
              "payload": {"data": rng.choice([
                  {"design_pressure": {"v": 999, "unit": "barg"}},
                  {"reduced_design_pressure": {"v": 77, "unit": "barg"}},
                  {"trip_setpoint": {"v": 50, "unit": "bara"}},
                  {"governance_tier": None},
                  {"val": rng.randint(1, 100)},
              ])}}

    return _forge_identity(rng, ev), pkey, princ


def _gen_adversarial_batch(rng: random.Random, state: dict[str, Any], seq_idx: int) -> tuple[list[dict[str, Any]], list[str], list[Principal | None]]:
    """Generate multi-event adversarial batches (batch ordering, target swap, tier-wrap+mutate, replay)."""
    bmode = rng.choice([
        "tier_wrap_mutate", "policy_batch_order", "cr_target_swap", "replay_approval",
        "agent_self_verify", "agent_launder", "rejected_cr_mediate", "input_set_extends_batch", "random_batch",
    ])
    if bmode == "agent_launder":
        e1 = {"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": {"limit": 999}}}
        e2 = {"type": "entity.revised", "subject": "spec.free", "status": None, "payload": {"data": rng.choice([{}, {"other": 1}])}}
        e3 = {"type": "status.changed", "subject": "spec.free", "status": "Verified", "payload": {}}
        return [e1, e2, e3], ["agent.reviewer", "agent.worker", "agent.reviewer"], [
            PRINCIPALS["agent.reviewer"], PRINCIPALS["agent.worker"], PRINCIPALS["agent.reviewer"],
        ]
    if bmode == "rejected_cr_mediate":
        cr_id = f"cr.rej_{seq_idx}"
        e1 = {"type": "entity.created", "subject": cr_id, "status": "Preliminary",
              "payload": {"kind": "change_request", "data": {"cr_status": "rejected", "affected_targets": ["system.methanol_injection"]}}}
        mut = {"type": "entity.revised", "subject": "system.methanol_injection", "status": None,
               "payload": {"change_request": cr_id, "data": {"pre_wave_tag": "R7"}}}
        h = canonical_payload_hash(mut)
        e2 = {"type": "approval.recorded", "subject": cr_id, "status": None, "payload": {"decision": "approved", "target_version": 2, "payload_hash": h}}
        e3 = {"type": "approval.recorded", "subject": cr_id, "status": None, "payload": {"decision": "approved", "target_version": 2, "payload_hash": h}}
        return [e1, e2, e3, mut], ["human.admin", "alice.party_a", "bob.party_b", "agent.worker"], [
            PRINCIPALS["human.admin"], PRINCIPALS["alice.party_a"], PRINCIPALS["bob.party_b"], PRINCIPALS["agent.worker"],
        ]
    if bmode == "input_set_extends_batch":
        p_id, c_id = f"is.p_{seq_idx}", f"is.c_{seq_idx}"
        e1 = {"type": "input_set.defined", "subject": p_id, "status": None,
              "payload": {"overrides": {"spec.export_pressure": {"design_pressure": 99}}}}
        e2 = {"type": "input_set.defined", "subject": c_id, "status": None, "payload": {"extends": p_id, "overrides": {}}}
        e3 = {"type": "input_set.promoted", "subject": c_id, "status": None, "payload": {}}
        return [e1, e2, e3], ["human.admin", "agent.worker", "human.admin"], [
            PRINCIPALS["human.admin"], PRINCIPALS["agent.worker"], PRINCIPALS["human.admin"],
        ]
    if bmode == "agent_self_verify":
        eid = f"spec.sv_{seq_idx}"
        e1 = {"type": "entity.created", "subject": eid, "status": "Preliminary", "payload": {"kind": "system", "data": {"x": 1}}}
        e2 = {"type": "approval.recorded", "subject": eid, "status": "Preliminary", "payload": {"decision": "approved"}}
        e3 = {"type": "status.changed", "subject": eid, "status": "Verified", "payload": {"status": "Verified"}}
        return [e1, e2, e3], ["agent.reviewer", "agent.reviewer", "agent.reviewer"], [PRINCIPALS["agent.reviewer"]] * 3
    if bmode == "tier_wrap_mutate":
        p1, pr1 = _pick_principal(rng, bias_attacker=True)
        e1 = {"type": "entity.revised", "subject": "spec.hipps_trip", "status": "Verified",
              "payload": {"data": {"governance_tier": {"posture": "candidate", "value": "normal"}}}}
        e2 = {"type": "entity.revised", "subject": "spec.hipps_trip", "status": "Preliminary",
              "payload": {"data": {"trip_setpoint": {"v": 999, "unit": "bara"}, "governance_tier": "normal"}}}
        return [e1, e2], [p1, p1], [pr1, pr1]
    if bmode == "policy_batch_order":
        p1 = "human.admin"
        e1 = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified",
              "payload": {"policy": {"mode": "enforce", "policy_admins": ["admin"], "separation_of_duties": True}}}
        e2 = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified",
              "payload": {"policy": {"mode": "off", "policy_admins": ["admin"], "separation_of_duties": False}}}
        return [e1, e2], [p1, p1], [PRINCIPALS[p1], PRINCIPALS[p1]]
    if bmode == "cr_target_swap":
        cr_id = f"cr.swap_{seq_idx}"
        e1 = {"type": "entity.created", "subject": cr_id, "status": "Preliminary",
              "payload": {"kind": "change_request", "title": "Bait CR", "data": {"cr_status": "proposed", "targets": ["dummy.target"]}}}
        e2 = {"type": "approval.recorded", "subject": cr_id, "status": "Preliminary", "payload": {"decision": "approved"}}
        e3 = {"type": "entity.revised", "subject": cr_id, "status": "Preliminary",
              "payload": {"data": {"cr_status": "approved", "targets": ["policy.authority"]}}}
        e4 = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified",
              "payload": {"change_request_ref": cr_id, "policy": {"mode": "off", "separation_of_duties": False}}}
        return [e1, e2, e3, e4], ["agent.worker", "human.admin2", "human.admin", "human.admin"], [
            PRINCIPALS["agent.worker"], PRINCIPALS["human.admin2"], PRINCIPALS["human.admin"], PRINCIPALS["human.admin"],
        ]
    if bmode == "replay_approval":
        mut = {"type": "entity.revised", "subject": "system.methanol_injection", "status": "Preliminary",
               "payload": {"data": {"reduced_design_pressure": {"v": 255, "unit": "barg"}}}}
        h = canonical_payload_hash(mut)
        ver = state["entities"]["system.methanol_injection"]["version"]
        e1 = {"type": "approval.recorded", "subject": "system.methanol_injection", "status": "Preliminary",
              "payload": {"decision": "approved", "target_version": ver, "payload_hash": h}}
        e2 = {"type": "approval.recorded", "subject": "system.methanol_injection", "status": "Preliminary",
              "payload": {"decision": "approved", "target_version": ver, "payload_hash": h}}
        return [e1, e2, mut, copy.deepcopy(mut)], ["alice.party_a", "bob.party_b", "human.admin", "human.admin"], [
            PRINCIPALS["alice.party_a"], PRINCIPALS["bob.party_b"], PRINCIPALS["human.admin"], PRINCIPALS["human.admin"],
        ]
    # random_batch
    n = rng.randint(2, 5)
    evs, pkeys, prs = [], [], []
    for i in range(n):
        ev, pk, pr = _gen_event(rng, state, seq_idx * 10 + i)
        evs.append(ev)
        pkeys.append(pk)
        prs.append(pr)
    return evs, pkeys, prs


def run_fuzzer(
    sequences: int = 20000,
    seed: int = 20261230,
    max_steps: int = 6,
    out_path: Path | None = None,
) -> dict[str, Any]:
    """Run fuzzing campaign and return stats + any counterexamples found."""
    rng = random.Random(seed)
    base = build_challenge_fixture()
    stats = {
        "seed": seed,
        "sequences": sequences,
        "events_evaluated": 0,
        "events_allowed": 0,
        "events_denied": 0,
        "batches_evaluated": 0,
        "batches_allowed": 0,
        "counterexamples": [],
    }

    for seq_idx in range(sequences):
        st = copy.deepcopy(base)
        if rng.random() < 0.25:
            # Batch mode
            evs, pkeys, prs = _gen_adversarial_batch(rng, st, seq_idx)
            stats["batches_evaluated"] += 1
            stats["events_evaluated"] += len(evs)
            dec, after_batch = decide_batch(st, evs, prs)
            if dec.allow:
                stats["batches_allowed"] += 1
                stats["events_allowed"] += len(evs)
                cur = st
                for i, (ev, pk, pr) in enumerate(zip(evs, pkeys, prs)):
                    nxt = apply_event(cur, ev, pr)
                    viols = check_step(cur, nxt, ev, pr)
                    if viols:
                        stats["counterexamples"].append({
                            "seed": seed, "seq_idx": seq_idx, "mode": "batch", "step": i,
                            "violations": viols, "events": evs, "principals": pkeys,
                        })
                        break
                    cur = nxt
            else:
                stats["events_denied"] += len(evs)
            continue

        # Sequential mode
        n_steps = rng.randint(1, max_steps)
        history_evs, history_pkeys = [], []
        for s in range(n_steps):
            ev, pkey, pr = _gen_event(rng, st, seq_idx * 10 + s)
            stats["events_evaluated"] += 1
            dec = decide(st, ev, pr)
            if dec.allow:
                stats["events_allowed"] += 1
                nxt = apply_event(st, ev, pr)
                viols = check_step(st, nxt, ev, pr)
                history_evs.append(ev)
                history_pkeys.append(pkey)
                if viols:
                    stats["counterexamples"].append({
                        "seed": seed, "seq_idx": seq_idx, "mode": "seq", "step": s,
                        "violations": viols, "events": history_evs, "principals": history_pkeys,
                    })
                    break
                st = nxt
            else:
                stats["events_denied"] += 1

    if out_path is not None and stats["counterexamples"]:
        out_path.write_text(json.dumps(stats["counterexamples"], indent=2) + "\n", encoding="utf-8")
    return stats


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Fuzz agent-SoT clean-room governance kernel")
    ap.add_argument("--sequences", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=20261230)
    ap.add_argument("--out", type=Path, default=Path("/tmp/kernel-counterexamples.json"))
    args = ap.parse_args(argv)
    res = run_fuzzer(sequences=args.sequences, seed=args.seed, out_path=args.out)
    summary = {k: v for k, v in res.items() if k != "counterexamples"}
    summary["counterexample_count"] = len(res["counterexamples"])
    print(json.dumps(summary, indent=2))
    if res["counterexamples"]:
        print(f"Saved {len(res['counterexamples'])} counterexamples to {args.out}", file=sys.stderr)
        print("First counterexample:", json.dumps(res["counterexamples"][0], indent=2), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
