#!/usr/bin/env python3
"""Deterministically build information-equivalent Store and Raw-Docs fixtures for Round 2."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
SOT = str(REPO / "sot.py")
FIXTURES = HERE / "fixtures"
STORE_DIR = FIXTURES / "store"
DOCS_DIR = FIXTURES / "docs"


def sot(*args: str) -> dict:
    proc = subprocess.run(
        [sys.executable, SOT, "--root", str(STORE_DIR), *args],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"sot {' '.join(args)} failed ({proc.returncode}):\n{proc.stderr}\n{proc.stdout}")
    return json.loads(proc.stdout) if proc.stdout.strip().startswith("{") else {"raw": proc.stdout}


def build_store() -> None:
    if STORE_DIR.exists():
        shutil.rmtree(STORE_DIR)
    subprocess.run(
        [sys.executable, SOT, "init", str(STORE_DIR), "--domain", "ccs-feed", "--title", "North Sea CCS Phase-2 Eval"],
        capture_output=True,
        text=True,
        check=True,
    )
    # Configure manifest with domain roles, kinds, and governance
    mpath = STORE_DIR / "manifest.json"
    m = json.loads(mpath.read_text(encoding="utf-8"))
    m["roles"] = ["admin", "process_lead", "pipeline_lead", "safety_lead", "reviewer", "observer"]
    m["role_permissions"] = {
        "admin": ["discover", "read", "view", "propose", "simulate", "approve", "baseline", "verify"],
        "process_lead": ["discover", "read", "view", "propose", "simulate"],
        "pipeline_lead": ["discover", "read", "view", "propose", "simulate"],
        "safety_lead": ["discover", "read", "view", "propose", "simulate", "approve"],
        "reviewer": ["discover", "read", "view", "propose", "approve"],
        "observer": ["discover", "read", "view"],
    }
    m["entity_kinds"] = sorted(set(m.get("entity_kinds", [])) | {
        "pipeline", "equipment", "station", "decision", "requirement", "document", "conflict", "change_request", "well"
    })
    m["governance"] = {
        "change_control": "enforce",
        "require_field_provenance": "on_write",
        "sod": True,
    }
    mpath.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")

    def create(subj, kind, title, data, role="admin", ev="document:T01-Rev0", rationale="Baseline seed", fp=None, status="Preliminary"):
        cmd = [
            "propose", "--type", "entity.created", "--subject", subj,
            "--role", role, "--kind", kind, "--title", title,
            "--rationale", rationale, "--evidence", ev, "--data", json.dumps(data),
        ]
        if status:
            cmd += ["--status", status]
        if fp:
            cmd += ["--field-provenance", json.dumps(fp)]
        return sot(*cmd)

    def revise(subj, data, role="pipeline_lead", ev="document:T02", rationale="Revision", fp=None, cr=None, posture="governing"):
        cmd = [
            "propose", "--type", "entity.revised", "--subject", subj,
            "--role", role, "--rationale", rationale, "--evidence", ev,
            "--data", json.dumps(data), "--posture", posture,
        ]
        if fp:
            cmd += ["--field-provenance", json.dumps(fp)]
        if cr:
            cmd += ["--change-request", cr]
        return sot(*cmd)

    # === 1. Core entities & multi-revision history (Category A) ===
    # Offshore pipeline (04-PL-100 / Landfall-to-Endurance)
    create(
        "pipe.offshore_trunk", "pipeline", "Offshore CO2 Trunk Pipeline (04-PL-100, Barmston Landfall to Endurance)",
        {
            "tag": "04-PL-100",
            "alias": "Endurance Import Line",
            "maop_barg": 182.0,
            "wall_thickness_mm": 24.0,
            "design_code": "PD 8010-2",
            "hydrotest_barg": 239.7,
            "corrosion_allowance_mm": 1.5,
            "coating_density_kg_m3": 3040,
            "effective_date": "2025-03-01",
            "refs": ["equip.barm_hipps", "equip.endurance_filters", "equip.subsea_power_cable", "req.caprock_bhp"],
        },
        role="pipeline_lead", ev="document:TR-001-Rev0", rationale="Concept Rev 0 offshore pipeline basis (182 barg)",
    )
    revise(
        "pipe.offshore_trunk",
        {"maop_barg": 210.0, "wall_thickness_mm": 26.8, "effective_date": "2025-06-15"},
        role="pipeline_lead", ev="document:TR-004-Rev1", rationale="Interim FEED Rev 1 uprating study (210 barg)",
    )
    revise(
        "pipe.offshore_trunk",
        {"maop_barg": 235.0, "wall_thickness_mm": 28.6, "hydrotest_barg": 293.75, "effective_date": "2025-09-20"},
        role="pipeline_lead", ev="document:TR-009-Rev2", rationale="Approved Decision D-19 uprates offshore trunk to 235 barg (23.5 MPa) and 28.6 mm WT; hydrotest rises to 293.75 barg",
    )
    # Late-arriving superseded report (dated 2025-05-10, arrived 2025-10-02) recorded as candidate only — NOT governing
    revise(
        "pipe.offshore_trunk",
        {"maop_barg": 195.0, "effective_date": "2025-05-10"},
        role="pipeline_lead", ev="document:TR-011-Late", rationale="Late-arriving May 2025 hydraulic sensitivity (195 barg) logged as unapproved candidate; superseded by Rev 2 (235 barg)",
        posture="candidate",
    )
    # Unapproved proposed revision (245 barg) logged as candidate — NOT governing
    revise(
        "pipe.offshore_trunk",
        {"maop_barg": 245.0, "wall_thickness_mm": 30.2},
        role="pipeline_lead", ev="document:MEMO-014", rationale="Unapproved vendor proposal to uprate further to 245 barg; pending review",
        posture="candidate",
    )

    # Onshore trunk pipeline (02-PL-200, Camblesforth to Barmston) — reverted revision & unit change
    create(
        "pipe.onshore_trunk", "pipeline", "Onshore CO2 Trunk Pipeline (02-PL-200, Camblesforth to Barmston)",
        {
            "tag": "02-PL-200",
            "maop_barg": 135.0,
            "length_km": 67.2,
            "design_code": "PD 8010-1",
            "min_design_temp_c": -20.0,
            "final_route_survey_status": "not_approved",
        },
        role="pipeline_lead", ev="document:TR-001-Rev0", rationale="Concept Rev 0 onshore trunk",
    )
    revise(
        "pipe.onshore_trunk",
        {"maop_barg": 150.0, "length_km": 68.0, "min_design_temp_c": -40.0},
        role="pipeline_lead", ev="document:TR-005-Rev1", rationale="Rev 1 tested 150 barg MAOP and updated DCO length to 68.0 km",
    )
    revise(
        "pipe.onshore_trunk",
        {"maop_barg": 135.0, "min_design_temp_c": -55.0, "maop_mpa": 13.5, "co2_purity_mol_pct": 99.7},
        role="pipeline_lead", ev="document:TR-010-Rev2", rationale="Rev 2 reverted onshore MAOP back to 135 barg (13.5 MPa) to avoid compressor redesign; adopted -55 C flange temp (D-18)",
    )

    # Barmston HIPPS (10-AA34001) — downstream of offshore trunk
    create(
        "equip.barm_hipps", "equipment", "Barmston HIPPS (10-AA34001-A/B-D150)",
        {
            "tag": "10-AA34001-A/B-D150",
            "trip_setpoint_barg": 200.0,
            "protected_maop_barg": 182.0,
            "valve_closure_s": None,
            "sil_target": 3,
            "status_note": "STALE: still set to legacy 200 barg pre-D-19 basis; surge-verified post-D-19 setpoint and closure time NOT approved",
            "upstream_ref": "pipe.offshore_trunk",
        },
        role="safety_lead", ev="document:TR-002-Rev0", rationale="Legacy HIPPS basis prior to D-19",
    )

    # Endurance reception fine filters (03-FIL32003) — downstream of offshore trunk
    create(
        "equip.endurance_filters", "equipment", "Endurance Reception Fine Filters (03-FIL32003-A/B/C)",
        {
            "tag": "03-FIL32003-A/B/C",
            "design_pressure_barg": 235.0,
            "particle_limit_micron": 5.0,
            "vessel_height_m": 3.84,
            "flange_rating_class": "2500#",
            "flange_max_test_barg": 281.5,
            "hydrotest_isolation_required": True,
            "upstream_ref": "pipe.offshore_trunk",
        },
        role="process_lead", ev="document:TR-009-Rev2", rationale="Updated to 235 barg under D-19; 2500# flange 281.5 barg ceiling requires positive isolation during 293.75 barg hydrotest",
    )

    # Subsea electrical power cable (07-CAB-400) — RETIRED by D-19
    create(
        "equip.subsea_power_cable", "equipment", "Barmston-to-Endurance Subsea Power Cable (07-CAB-400)",
        {
            "tag": "07-CAB-400",
            "lifecycle_state": "retired",
            "capex_gbp_m": 92.0,
            "reason_retired": "Eliminated by Decision D-19 removing offshore booster pumps; would return to scope if D-19 is reversed",
            "upstream_ref": "decision.d19_235barg",
        },
        role="pipeline_lead", ev="document:TR-009-Rev2", rationale="Retired following D-19",
    )

    # Offshore booster pumps (04-PU33003) — RETIRED by D-19
    create(
        "equip.offshore_boosters", "equipment", "Future Offshore CO2 Booster Pumps (04-PU33003-A/B/C)",
        {
            "tag": "04-PU33003-A/B/C",
            "lifecycle_state": "retired",
            "capex_gbp_m": 33.0,
            "trigger_flow_mtpa": 10.0,
            "upstream_ref": "decision.d19_235barg",
        },
        role="process_lead", ev="document:TR-009-Rev2", rationale="Retired following D-19",
    )

    # Barmston main booster pumps (04-PU33001) — active, vendor NOT approved
    create(
        "equip.barm_pumps", "equipment", "Barmston Main CO2 Booster Pumps (04-PU33001-A/B/C)",
        {
            "tag": "04-PU33001-A/B/C",
            "rated_capacity_mtpa_each": 2.43,
            "phase1_count": 3,
            "phase3_count": 8,
            "discharge_design_barg": 235.0,
            "approved_vendor": None,
            "approved_model": None,
            "upstream_ref": "pipe.offshore_trunk",
        },
        role="process_lead", ev="document:TR-009-Rev2", rationale="Updated discharge rating to 235 barg; vendor selection deferred to Detailed Design",
    )

    # Drax OPP LOX storage (01-TK-101) — isolated/local safety chain
    create(
        "equip.lox_storage", "equipment", "Drax OPP Back-up LOX Storage (01-TK-101)",
        {
            "tag": "01-TK-101",
            "tanks_count": 1,
            "tank_volume_m3": 300,
            "comah_tier": "Lower Tier",
            "comah_threshold_t": 200,
            "inventory_t": 342,
        },
        role="process_lead", ev="document:TR-003-Rev1", rationale="Reduced from 4x300 m3 to 1x300 m3 under D-01 to target Lower Tier COMAH",
    )

    # Standalone isolated entity (for zero-impact test in Category C)
    create(
        "equip.site_weather_mast", "equipment", "Barmston Meteorological Mast (09-MET-001)",
        {
            "tag": "09-MET-001",
            "height_m": 15.0,
            "sampling_hz": 1.0,
            "note": "Standalone environmental monitoring; no process or safety interlock links",
        },
        role="process_lead", ev="document:TR-001-Rev0", rationale="Standalone weather station",
    )

    # Endurance injection wells (05-WL-01/02/03)
    create(
        "well.endurance_injectors", "well", "Endurance CO2 Injection Wells (05-WL-01/02/03)",
        {
            "tag": "05-WL-01/02/03",
            "well_count": 3,
            "tubing_od_in": 5.5,
            "tvdss_m": 1300,
            "assumed_caprock_frac_barg": 240.0,
            "revised_geomech_min_h_stress_barg": 228.0,
            "downhole_choke": False,
            "upstream_ref": "pipe.offshore_trunk",
        },
        role="safety_lead", ev="document:TR-012-Geomech", rationale="Geomechanical memo TR-012 lowered minimum horizontal stress estimate from 240 barg to 228 barg, undermining FEED assumption",
    )

    # === 2. Requirements & Waivers (Categories C & E) ===
    create(
        "req.caprock_bhp", "requirement", "Endurance Caprock Integrity BHP Limit",
        {
            "statement": "Well bottom-hole pressure must stay below caprock minimum horizontal stress ceiling (228 barg per TR-012; previously assumed 240 barg).",
            "req_status": "Unverified",
            "verification_method": "analysis",
            "owner": "safety_lead",
            "due_phase": "FEED",
            "blocks_handover": True,
            "refs": ["well.endurance_injectors", "pipe.offshore_trunk"],
        },
        role="safety_lead", ev="document:TR-012-Geomech", rationale="Unverified after D-19 235 barg + hydrostatic column (>330 barg BHP) and TR-012 228 barg ceiling",
    )
    create(
        "req.co2_purity", "requirement", "Pipeline Entry CO2 Purity >= 96 mol%",
        {
            "statement": "CO2 entering 02-PL-200 at Drax export must be >= 96.0 mol%.",
            "target": "pipe.onshore_trunk",
            "constraints": [{"field": "co2_purity_mol_pct", "op": ">=", "value": 96.0}],
            "req_status": "active",
            "verification_plan": [{"id": "vp1", "method": "analysis", "due_phase": "FEED"}],
            "owner": "process_lead",
            "due_phase": "FEED",
            "blocks_handover": False,
        },
        role="process_lead", ev="document:TR-006-HMB", rationale="Define CO2 entry purity requirement", status="Preliminary",
    )
    sot(
        "propose", "--type", "vv.recorded", "--subject", "req.co2_purity",
        "--role", "reviewer", "--actor", "independent_reviewer",
        "--rationale", "Independent analysis verification against T&S H&MB (99.7 mol% >= 96.0 mol%)",
        "--evidence", "document:TR-006-HMB",
        "--payload", json.dumps({
            "purpose": "verification", "plan_id": "vp1", "method": "analysis", "result": "pass",
            "evidence": [{"kind": "predicate", "ref": "req.co2_purity"}],
        }),
    )
    create(
        "req.offshore_hydrotest", "requirement", "PD 8010-2 Offshore Hydrostatic Strength Test Margin",
        {
            "statement": "Hydrostatic strength test pressure >= 1.25 x MAOP (293.75 barg for D-19) with positive isolation of 2500# / 235 barg topsides.",
            "req_status": "Waived",
            "waiver_id": "waiver.feed_hydrotest_deferral",
            "waiver_scope": "FEED phase gate only; expires at Detailed Design IFR",
            "owner": "pipeline_lead",
            "due_phase": "FEED",
            "blocks_handover": False,
            "refs": ["pipe.offshore_trunk", "equip.endurance_filters"],
        },
        role="pipeline_lead", ev="document:TR-013-Waiver", rationale="Scoped waiver defers final test-head isolation drawing to Detailed Design IFR",
    )
    create(
        "req.hipps_sil3", "requirement", "Barmston HIPPS SIL 3 Surge Verification",
        {
            "statement": "10-AA34001-A/B-D150 must achieve SIL 3 with surge-verified post-D-19 trip setpoint and closure time.",
            "req_status": "Unverified",
            "verification_method": "analysis",
            "owner": "safety_lead",
            "due_phase": "FEED",
            "blocks_handover": True,
            "refs": ["equip.barm_hipps", "pipe.offshore_trunk"],
        },
        role="safety_lead", ev="document:TR-009-Rev2", rationale="Open blocker pending surge study",
    )

    # === 3. Decisions & Ruled-Out Options (Category B) ===
    create(
        "decision.d19_235barg", "decision", "D-19: Uprate Offshore Pipeline to 235 barg and Eliminate Offshore Booster Pumps",
        {
            "decision_id": "D-19",
            "outcome": "adopted",
            "phase": "FEED",
            "decided_by": "Project Steering Committee",
            "initial_capex_saving_gbp_m": 2.5,
            "future_capex_saving_gbp_m": 125.0,
            "refs": ["pipe.offshore_trunk", "equip.barm_hipps", "equip.endurance_filters", "equip.subsea_power_cable", "equip.offshore_boosters", "equip.barm_pumps"],
        },
        role="admin", ev="document:TR-009-Rev2", rationale="Adopted D-19",
    )

    ruled_out = [
        (
            "decision.ro_subsea_compressor",
            "Ruled Out: Subsea Wet-Gas CO2 Booster Station (alias: Seabed Compression Module)",
            {
                "option": "Subsea Wet-Gas CO2 Booster Station",
                "aliases": ["Seabed Compression Module", "Subsea Booster Skid"],
                "outcome": "rejected",
                "phase": "Concept",
                "decided_by": "Transport Lead & Client Technical Authority",
                "reason": "TRL < 5 for dense-phase CO2; unacceptable intervention vessel OPEX (>GBP 18M/yr) and unavailability risk.",
                "evidence": "TR-002 Concept Screening Minutes p.4",
                "reopen_conditions": "Vendor qualification to TRL 7+ for dense-phase CO2 AND offshore flow demand > 20 MTPA.",
            },
        ),
        (
            "decision.ro_30c_delivery",
            "Ruled Out: Raise Drax CO2 Export Temperature to 30 C (D-11)",
            {
                "option": "Increase Drax CO2 delivery temperature from 20 C to 30 C",
                "aliases": ["Warm CO2 Export", "D-11 30 C Option"],
                "outcome": "rejected",
                "phase": "FEED",
                "decided_by": "CPL & NGC Interface Board",
                "reason": "Increased pipeline pressure drop and risked two-phase flow / dense-phase density loss in 02-PL-200.",
                "evidence": "TR-006 Interface Minutes p.7 (D-11)",
                "reopen_conditions": "Onshore trunk diameter increased above 600 mm ND OR compressor discharge pressure raised above 150 barg.",
            },
        ),
        (
            "decision.ro_two_wells",
            "Ruled Out: Two-Well Endurance Injection Layout (D-23)",
            {
                "option": "Two 7-inch injection wells at Endurance instead of three 5.5-inch wells",
                "aliases": ["2-Well Endurance Case"],
                "outcome": "rejected",
                "phase": "FEED",
                "decided_by": "Subsurface & Storage Authority",
                "reason": "Availability dropped to 91.4% during single-well workover vs. 98.2% with 3 x 5.5-inch wells.",
                "evidence": "TR-007 Subsurface Review p.11 (D-23)",
                "reopen_conditions": "Contracted annual storage availability target relaxed below 92%.",
            },
        ),
        (
            "decision.ro_amine_post_comb",
            "Ruled Out: Post-Combustion Amine Capture Retrofit on Drax OPP",
            {
                "option": "Post-combustion MEA amine capture instead of oxy-fuel combustion",
                "aliases": ["Amine Solvent Capture"],
                "outcome": "rejected",
                "phase": "Concept",
                "decided_by": "Project Sponsor",
                "reason": "42% higher parasitic steam load and solvent degradation/emissions permitting risk on coal feedstock.",
                "evidence": "TR-002 Concept Screening Minutes p.2",
                "reopen_conditions": "Feedstock switches permanently to 100% biomass AND low-pressure waste steam becomes free.",
            },
        ),
        (
            "decision.ro_x80_steel",
            "Ruled Out then Reopened: API 5L X80 Linepipe for Offshore Trunk",
            {
                "option": "Use API 5L X80 steel for 04-PL-100 offshore trunk",
                "aliases": ["X80 Offshore Linepipe"],
                "outcome": "reopened",
                "initial_outcome": "rejected",
                "phase": "Concept (rejected) -> FEED (reopened)",
                "decided_by": "Pipeline Chief Engineer",
                "reason": "Rejected in Concept due to girth-weld toughness concerns at -55 C; legitimately reopened in FEED after D-19 235 barg uprating increased X65 wall thickness to 28.6 mm and mill trials demonstrated qualified weld procedure.",
                "evidence": "TR-002 p.6 (rejected); TR-010 p.9 (reopened)",
                "reopen_conditions": "Already met (D-19 wall thickness > 28 mm + qualified weld procedure).",
            },
        ),
        (
            "decision.ro_common_vent",
            "Undecided: Single Common Offshore Vent Boom vs. Separate Topsides/Pipeline Vents",
            {
                "option": "Single common vent boom on Endurance NUI",
                "aliases": ["WR-27 Offshore Venting"],
                "outcome": "undecided",
                "phase": "FEED",
                "decided_by": "Pending HSE QRA",
                "reason": "Conflicting philosophies across K37 (single vent ~15d), K03 (separate systems), and K34 (no single-point venting 23.6d); under HSE hold.",
                "evidence": "TR-008 Safety Hold Register p.3",
                "reopen_conditions": "Completion of post-D-19 CFD dispersion QRA and transient dry-ice blowdown model.",
            },
        ),
    ]
    for sid, title, data in ruled_out:
        create(sid, "decision", title, data, role="admin", ev="document:TR-002", rationale=f"Record option disposition: {data['outcome']}")

    # === 4. Open Issues & Phase-Gate Hold (Category E) ===
    for iid, sev, affects, summary, role in [
        ("issue.caprock_overpressure", "blocker", ["well.endurance_injectors", "req.caprock_bhp", "pipe.offshore_trunk"],
         "HOLD (Blocks FEED handover): D-19 235 barg + 1,300 m dense-phase CO2 column (>330 barg BHP) exceeds revised TR-012 caprock min horizontal stress (228 barg, down from assumed 240 barg). Owner: safety_lead.", "safety_lead"),
        ("issue.hipps_d19_stale", "blocker", ["equip.barm_hipps", "req.hipps_sil3", "pipe.offshore_trunk"],
         "HOLD (Blocks FEED handover): 10-AA34001-A/B-D150 still carries pre-D-19 200 barg trip setpoint; post-D-19 surge study and SIL 3 closure time unverified. Owner: safety_lead.", "safety_lead"),
        ("issue.venting_unresolved", "warning", ["decision.ro_common_vent"],
         "Open HSE hold (WR-27): Offshore venting configuration unresolved; carries over to Detailed Design with mandatory QRA action. Owner: safety_lead.", "safety_lead"),
        ("issue.pump_vendor_deferred", "info", ["equip.barm_pumps"],
         "Barmston booster pump vendor/model deferred to Detailed Design procurement. Owner: process_lead.", "process_lead"),
    ]:
        sot(
            "propose", "--type", "issue.raised", "--subject", iid,
            "--role", role, "--rationale", "Log phase-gate issue", "--evidence", "document:TR-013-Handover",
            "--payload", json.dumps({"severity": sev, "affects": affects, "summary": summary}),
        )

    # Freeze FEED baseline (so post-baseline writes require CRs / change control)
    sot("baseline", "create", "baseline.feed_gate", "--role", "admin", "--rationale", "Freeze FEED phase-gate baseline")

    # Post-baseline approved CR (to test "what changed since FEED baseline" in Category E)
    sot(
        "cr", "create", "cr.barm_pump_seal_flush",
        "--role", "process_lead", "--title", "Add Dual-Pressurized Seal Flush Spec to 04-PU33001",
        "--targets", "equip.barm_pumps", "--fields", "seal_plan",
        "--rationale", "Post-baseline vendor feedback requires API 682 Plan 53B seal flush for 235 barg CO2",
    )
    sot("cr", "assess", "cr.barm_pump_seal_flush", "--role", "reviewer", "--rationale", "No downstream impact outside pump package")
    sot("cr", "transition", "cr.barm_pump_seal_flush", "--to", "approved", "--role", "reviewer", "--rationale", "Approved for Detailed Design carryover")
    revise(
        "equip.barm_pumps",
        {"seal_plan": "API 682 Plan 53B"},
        role="process_lead", ev="document:CR-015", rationale="Implement approved post-baseline seal plan update",
        cr="cr.barm_pump_seal_flush",
    )

    # Record phase-gate handover status entity
    create(
        "decision.feed_handover_gate", "decision", "FEED-to-Detailed-Design Phase Handover Gate",
        {
            "gate_id": "GATE-FEED-DD",
            "baseline_id": "baseline.feed_gate",
            "can_approve_handover": False,
            "blocking_items": [
                "req.caprock_bhp (Unverified; issue.caprock_overpressure)",
                "req.hipps_sil3 (Unverified; issue.hipps_d19_stale)",
            ],
            "waived_items": ["req.offshore_hydrotest (waiver.feed_hydrotest_deferral, expires at Detailed Design IFR)"],
            "verified_items": ["req.co2_purity"],
            "carryover_issues": ["issue.venting_unresolved", "issue.pump_vendor_deferred"],
            "post_baseline_changes": ["cr.barm_pump_seal_flush: equip.barm_pumps.seal_plan = API 682 Plan 53B"],
        },
        role="reviewer", ev="document:TR-013-Handover", rationale="Record FEED phase-gate review status",
    )

    # Validate store
    val = sot("validate")
    if val.get("errors"):
        raise RuntimeError(f"Store validation errors: {val['errors']}")


def build_docs() -> None:
    if DOCS_DIR.exists():
        shutil.rmtree(DOCS_DIR)
    DOCS_DIR.mkdir(parents=True)

    docs = {
        "TR-001_Concept_Design_Basis_Rev0.txt": """TRANSMITTAL TR-001 (Rev 0) — Concept Design Basis
Date: 2025-03-01 | Author: Pipeline Lead

1. Offshore CO2 Trunk Pipeline (Tag: 04-PL-100, alias: Endurance Import Line, Barmston Landfall to Endurance):
   - MAOP: 182.0 barg | Wall thickness: 24.0 mm | Design code: PD 8010-2
   - Hydrostatic strength test pressure: 239.7 barg | Corrosion allowance: 1.5 mm
   - Concrete weight coating density: 3040 kg/m3
   - Connected downstream systems: Barmston HIPPS (10-AA34001-A/B-D150), Endurance Reception Fine Filters (03-FIL32003-A/B/C), Subsea Power Cable (07-CAB-400), Endurance Caprock Integrity BHP Limit.

2. Onshore CO2 Trunk Pipeline (Tag: 02-PL-200, Camblesforth to Barmston):
   - MAOP: 135.0 barg | Length: 67.2 km | Design code: PD 8010-1 | Min design temp: -20.0 C
   - Final route survey status: not approved.

3. Barmston Meteorological Mast (Tag: 09-MET-001):
   - Height: 15.0 m | Sampling: 1.0 Hz | Standalone environmental monitoring; no process or safety interlock links.
""",
        "TR-002_Concept_Screening_Minutes.txt": """TRANSMITTAL TR-002 — Concept Option Screening Minutes & Legacy HIPPS Basis
Date: 2025-04-12 | Attendees: Project Sponsor, Transport Lead, Pipeline Chief Engineer, Safety Lead

1. Legacy Barmston HIPPS (10-AA34001-A/B-D150):
   - Trip setpoint: 200.0 barg | Protected MAOP: 182.0 barg | Target SIL: 3 | Valve closure time: TBD (not approved).

2. Rejected Concept Options:
   a) Post-Combustion Amine Capture Retrofit on Drax OPP (alias: Amine Solvent Capture)
      - Disposition: REJECTED (Concept) by Project Sponsor.
      - Reason: 42% higher parasitic steam load and solvent degradation/emissions permitting risk on coal feedstock.
      - Reopen conditions: Feedstock switches permanently to 100% biomass AND low-pressure waste steam becomes free.

   b) Subsea Wet-Gas CO2 Booster Station (aliases: Seabed Compression Module, Subsea Booster Skid)
      - Disposition: REJECTED (Concept) by Transport Lead & Client Technical Authority.
      - Reason: TRL < 5 for dense-phase CO2; unacceptable intervention vessel OPEX (>GBP 18M/yr) and unavailability risk.
      - Reopen conditions: Vendor qualification to TRL 7+ for dense-phase CO2 AND offshore flow demand > 20 MTPA.

   c) API 5L X80 Linepipe for 04-PL-100 Offshore Trunk (alias: X80 Offshore Linepipe)
      - Disposition: REJECTED (Concept) by Pipeline Chief Engineer.
      - Reason: Girth-weld toughness concerns at -55 C.
      - (Note: See later FEED transmittal TR-010 for status update.)
""",
        "TR-003_OPP_LOX_Decision_D01.txt": """TRANSMITTAL TR-003 (Rev 1) — Drax OPP Back-up LOX Storage (Decision D-01)
Date: 2025-05-02 | Author: Process Lead

Equipment: Drax OPP Back-up LOX Storage (Tag: 01-TK-101)
- Reduced from 4 x 300 m3 tanks to 1 x 300 m3 tank (342 t inventory; COMAH Lower Tier threshold 200 t; targeting Lower Tier COMAH).
""",
        "TR-004_Offshore_Pipeline_Interim_Rev1.txt": """TRANSMITTAL TR-004 (Rev 1) — Interim FEED Offshore Pipeline Uprating Study
Date: 2025-06-15 | Author: Pipeline Lead

Subject: 04-PL-100 (Endurance Import Line)
- Interim FEED uprating from 182.0 barg to 210.0 barg MAOP; wall thickness increased from 24.0 mm to 26.8 mm.
""",
        "TR-005_Onshore_Trunk_Rev1.txt": """TRANSMITTAL TR-005 (Rev 1) — Onshore Trunk Pipeline Study
Date: 2025-07-08 | Author: Pipeline Lead

Subject: 02-PL-200 (Camblesforth to Barmston)
- Tested MAOP increase to 150.0 barg; DCO route length updated from 67.2 km to 68.0 km; min design temp revised to -40.0 C.
""",
        "TR-006_Interface_HMB_and_D11.txt": """TRANSMITTAL TR-006 — Interface Minutes (D-11) & CO2 Purity Verification
Date: 2025-07-22 | Author: Process Lead & Reviewer

1. Requirement — Pipeline Entry CO2 Purity >= 96 mol%:
   - Status: VERIFIED by reviewer (analysis method; T&S H&MB basis 99.7 mol% >= 96.0 mol% minimum). Owner: process_lead. Due phase: FEED.

2. Rejected Option — Raise Drax CO2 Export Temperature to 30 C (D-11, alias: Warm CO2 Export):
   - Disposition: REJECTED (FEED) by CPL & NGC Interface Board.
   - Reason: Increased pipeline pressure drop and risked two-phase flow / dense-phase density loss in 02-PL-200.
   - Reopen conditions: Onshore trunk diameter increased above 600 mm ND OR compressor discharge pressure raised above 150 barg.
""",
        "TR-007_Subsurface_Review_D23.txt": """TRANSMITTAL TR-007 — Endurance Well Count Review (Decision D-23)
Date: 2025-08-14 | Author: Subsurface & Storage Authority

1. Endurance CO2 Injection Wells (Tag: 05-WL-01/02/03):
   - Adopted 3 injection wells with 5.5 in OD tubing, 1300 m TVDSS, no downhole choking.
   - Initial FEED assumed caprock fracture ceiling: 240.0 barg.

2. Rejected Option — Two-Well Endurance Injection Layout (D-23, alias: 2-Well Endurance Case):
   - Disposition: REJECTED (FEED) by Subsurface & Storage Authority.
   - Reason: Availability dropped to 91.4% during single-well workover vs. 98.2% with 3 x 5.5-inch wells.
   - Reopen conditions: Contracted annual storage availability target relaxed below 92%.
""",
        "TR-008_Safety_Hold_Register_WR27.txt": """TRANSMITTAL TR-008 — Offshore Venting Safety Hold (WR-27)
Date: 2025-08-29 | Author: Safety Lead

Option: Single Common Vent Boom on Endurance NUI vs. Separate Topsides/Pipeline Vents (WR-27)
- Disposition: UNDECIDED (FEED) — under HSE hold pending post-D-19 CFD dispersion QRA and transient dry-ice blowdown model.
- Conflicting philosophies: K37 (single vent ~15d), K03 (separate systems), K34 (no single-point venting 23.6d).
- Carries over to Detailed Design as open warning issue; Owner: safety_lead.
""",
        "TR-009_Decision_D19_235barg_Rev2.txt": """TRANSMITTAL TR-009 (Rev 2) — ADOPTED Decision D-19: 235 barg Offshore Uprating
Date: 2025-09-20 | Authority: Project Steering Committee

1. Decision D-19 ADOPTED:
   - Uprate 04-PL-100 (Endurance Import Line) MAOP to 235.0 barg (23.5 MPa), wall thickness 28.6 mm, PD 8010-2 minimum hydrotest pressure 293.75 barg.
   - Estimated savings: GBP 2.5M initial CAPEX, GBP 125.0M future CAPEX.

2. Downstream Equipment Impacts:
   - Endurance Reception Fine Filters (03-FIL32003-A/B/C): Updated to 235.0 barg design pressure, 5.0 micron particle limit, 3.84 m vessel height, 2500# flanges (max test rating 281.5 barg -> positive isolation required during 293.75 barg hydrotest).
   - Barmston Main CO2 Booster Pumps (04-PU33001-A/B/C): Discharge design updated to 235.0 barg (2.43 MTPA each; Phase 1: 3 pumps, Phase 3: 8 pumps). Approved vendor & model: NOT YET SELECTED (deferred to Detailed Design; Owner: process_lead).
   - RETIRED: Barmston-to-Endurance Subsea Power Cable (07-CAB-400, GBP 92.0M CAPEX) — eliminated by D-19; would return to scope if D-19 is reversed.
   - RETIRED: Future Offshore CO2 Booster Pumps (04-PU33003-A/B/C, GBP 33.0M CAPEX, >10 MTPA trigger) — eliminated by D-19.
   - STALE / UNVERIFIED: Barmston HIPPS (10-AA34001-A/B-D150) remains on legacy 200 barg trip setpoint; SIL 3 surge verification (requirement due at FEED, Owner: safety_lead) is UNVERIFIED and BLOCKS FEED handover.
""",
        "TR-010_Onshore_Rev2_and_X80_Reopen.txt": """TRANSMITTAL TR-010 (Rev 2) — Onshore MAOP Reversion & X80 Linepipe Reopening
Date: 2025-09-28 | Author: Pipeline Chief Engineer

1. Onshore Trunk Pipeline (02-PL-200) — Rev 2:
   - REVERTED MAOP from 150.0 barg back to 135.0 barg (13.5 MPa) to avoid compressor redesign.
   - Adopted -55.0 C flange minimum design temperature (D-18). DCO length remains 68.0 km.

2. Reopened Option — API 5L X80 Linepipe for 04-PL-100 Offshore Trunk (alias: X80 Offshore Linepipe):
   - Disposition: REOPENED in FEED (previously rejected in Concept TR-002).
   - Reason: D-19 235 barg uprating raised X65 wall thickness to 28.6 mm AND mill trials demonstrated a qualified girth-weld procedure at -55 C.
""",
        "TR-011_Late_Hydraulic_Sensitivity.txt": """TRANSMITTAL TR-011 — Late-Arriving May 2025 Hydraulic Sensitivity (SUPERSEDED)
Report Effective Date: 2025-05-10 | Received Date: 2025-10-02 | Status: Unapproved / Superseded

Note: This sensitivity study (195.0 barg MAOP on 04-PL-100) was performed in May 2025 before Decision D-19 and arrived late. It is NOT governing and is superseded by TR-009 Rev 2 (235.0 barg).
""",
        "MEMO-014_Vendor_245barg_Proposal.txt": """MEMO-014 — Unapproved Vendor Proposal (245 barg)
Date: 2025-10-05 | Status: PROPOSED / UNAPPROVED

A linepipe vendor proposed further uprating 04-PL-100 to 245.0 barg (30.2 mm WT). This proposal has NOT been approved and does NOT govern. Current governing MAOP remains 235.0 barg (TR-009 Rev 2).
""",
        "TR-012_Geomech_Caprock_Update.txt": """TRANSMITTAL TR-012 — Endurance Geomechanical Caprock Stress Update
Date: 2025-10-08 | Author: Safety Lead & Geomechanics

Finding: Revised Endurance reservoir geomechanical analysis lowers the caprock minimum horizontal stress ceiling from the prior FEED assumption of 240.0 barg down to 228.0 barg (at 1,300 m TVDSS).
Impact: Combining D-19's 235.0 barg offshore design pressure with a ~1,300 m dense-phase CO2 hydrostatic column yields >330 barg BHP without downhole choking, exceeding the revised 228.0 barg ceiling.
Status: Endurance Caprock Integrity BHP Limit requirement is UNVERIFIED (analysis, Owner: safety_lead, due at FEED) and is a CRITICAL HOLD blocking FEED handover.
""",
        "TR-013_FEED_Phase_Gate_Handover_Pack.txt": """TRANSMITTAL TR-013 — FEED-to-Detailed-Design Phase-Gate Handover Register (GATE-FEED-DD)
Date: 2025-10-12 | Reviewer | Baseline: baseline.feed_gate

HANDOVER DECISION: BLOCKED — CANNOT APPROVE HANDOVER.

1. Blocking Items (must resolve before handover):
   - Endurance Caprock Integrity BHP Limit (Unverified; Critical Hold; Owner: safety_lead)
   - Barmston HIPPS SIL 3 Surge Verification (Unverified; Critical Hold; Owner: safety_lead)

2. Waived Requirements:
   - PD 8010-2 Offshore Hydrostatic Strength Test Margin: WAIVED via waiver.feed_hydrotest_deferral (scope: FEED phase gate only; expires at Detailed Design IFR; Owner: pipeline_lead). Does NOT block FEED handover.

3. Verified Requirements:
   - Pipeline Entry CO2 Purity >= 96 mol%: VERIFIED by reviewer (Owner: process_lead).

4. Carryover Open Issues (non-blocking):
   - Offshore venting philosophy WR-27 (warning, HSE QRA hold, Owner: safety_lead).
   - Barmston booster pump vendor/model selection deferred to Detailed Design (info, Owner: process_lead).
""",
        "CR-015_Post_Baseline_Pump_Seal_Flush.txt": """CHANGE REQUEST CR-015 (Post-Baseline Approved Change)
Date: 2025-10-16 | Raised by: Process Lead | Assessed & Approved by: Reviewer
Applies after: baseline.feed_gate

Target: Barmston Main CO2 Booster Pumps (04-PU33001-A/B/C), field: seal_plan
Change: Adopted API 682 Plan 53B dual-pressurized seal flush for 235 barg CO2 service.
Assessment: No downstream impact outside pump package. Implemented after baseline.feed_gate.
""",
        "MEMO-016_Site_Access_Distractor.txt": """MEMO-016 — Barmston Laydown Yard Fence & Parking Layout (Non-Technical Distractor)
Date: 2025-09-05 | Author: Site Logistics
Temporary perimeter fencing at Barmston laydown yard will use 2.4 m galvanized panels with 18 contractor parking spaces. No effect on process, pipeline, or safety design.
""",
        "MEMO-017_Document_Numbering_Distractor.txt": """MEMO-017 — Project Filing Convention Reminder (Non-Technical Distractor)
Date: 2025-09-11 | Author: Document Control
All transmittals shall use ISO-8601 dates (YYYY-MM-DD) in cover sheets. Quarterly archive backups run on Fridays.
""",
    }
    for fname, body in docs.items():
        (DOCS_DIR / fname).write_text(body.strip() + "\n", encoding="utf-8")


if __name__ == "__main__":
    build_store()
    build_docs()
    print(f"Built store ({len(list((STORE_DIR / 'entities').glob('*.json')))} entities) and docs ({len(list(DOCS_DIR.glob('*.txt')))} files)")
