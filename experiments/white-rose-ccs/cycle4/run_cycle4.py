#!/usr/bin/env python3
"""White Rose CCS Cycle 4: P&ID & HMB Ingestion Harness on agent-SoT v2.0.0-alpha.4.

Runs all 9 P&ID scenarios from pid-test-plan.md + connector direction fixtures + K23 HMB
verification on a temporary copy of the White Rose CCS store (never mutates committed store).
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path("/workspace/house-sot")
WR_ROOT = Path(__file__).resolve().parent.parent
PID_DIR = Path("/workspace/white-rose-pid")
PLUGIN_PATH = str((REPO_ROOT / "plugins" / "process_pid.py").resolve())

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from plugins.pid_ingest import confirm_field, identify_pdf, ingest_candidate_entity, run_sot, stable_id
from plugins.process_pid import (
    detect_tag_digit_mismatch,
    normalize_tag_alias,
    parse_equipment_tag,
    parse_instrument_tag,
    parse_line_tag,
)
from sot_pkg.claims import extract_candidates, resolve_value


def _fp(data: dict, src: str) -> dict:
    return {k: {"kind": "sourced", "basis": "cited", "sources": [{"document": src}]} for k in data}


def read_entity(store: Path, subject: str, role: str = "admin") -> dict:
    raw = run_sot(store, ["read", subject, "--role", role, "--purpose", "cycle4-check", "--json"])["out"]
    return raw.get("result") or raw.get("record") or raw.get("entity") or raw


def prepare_store(tmp: Path) -> Path:
    store = tmp / "store"
    shutil.copytree(WR_ROOT / "store", store)
    mpath = store / "manifest.json"
    m = json.loads(mpath.read_text(encoding="utf-8"))
    m["plugins"] = [PLUGIN_PATH]
    # Add transcriber role (can propose candidates, cannot confirm own) while keeping existing roles
    if "transcriber" not in m["roles"]:
        m["roles"].append("transcriber")
    m["role_permissions"]["transcriber"] = ["discover", "read", "propose", "view"]
    m["role_permissions"]["reviewer"] = ["discover", "read", "propose", "view", "verify"]
    # Allow transcriber and reviewer in authority_policy rules if present
    ap = m.get("authority_policy")
    if isinstance(ap, dict) and isinstance(ap.get("rules"), list):
        # Workaround for Cycle 4 Gap: staging a candidate onto an existing governing field triggers action="supersede"
        ap["rules"].append({"role": "transcriber", "actions": ["assert", "revise", "supersede"], "kinds": ["*"]})
        ap["rules"].append({"role": "reviewer", "actions": ["assert", "revise", "supersede", "verify", "approve"], "kinds": ["*"]})
    mpath.write_text(json.dumps(m, indent=2), encoding="utf-8")
    run_sot(store, ["upgrade-schemas"])
    # Patch view-spec.schema.json for plugin renderer (documented store gap)
    vsp = store / "schemas" / "view-spec.schema.json"
    vs = json.loads(vsp.read_text(encoding="utf-8"))
    if "process_review_queue" not in vs["properties"]["renderer"]["enum"]:
        vs["properties"]["renderer"]["enum"].append("process_review_queue")
        vsp.write_text(json.dumps(vs, indent=2), encoding="utf-8")
    return store


def main() -> int:
    results: dict = {
        "cycle": 4,
        "sot_version": "v2.0.0-alpha.4",
        "sheets_covered": [
            {"pdf_page": 23, "figure": "5.8", "drawing": "C001/15/28/99/GD110/0001", "title": "Camblesforth PIG Receiver"},
            {"pdf_page": 24, "figure": "5.9", "drawing": "C001/15/28/99/GD110/0002", "title": "Camblesforth PIG Launcher"},
            {"pdf_page": 29, "figure": "5.14", "drawing": "C001/15/28/99/GD150/0002", "title": "Barmston CO2 Fine Filters (Year 1)"},
            {"pdf_page": 47, "figure": "5.32", "drawing": "C001/15/28/99/GD200/0007", "title": "Offshore Pipeline Risers (identity fixture)"},
            {"pdf_page": 49, "figure": "5.34", "drawing": "C001/15/28/99/GD200/0009", "title": "Offshore CO2 Fine Filters"},
            {"pdf_page": 68, "figure": "5.53", "drawing": "C001/15/28/99/GD200/0029", "title": "Offshore Future CO2 Booster Pumps Recycle Cooler"},
        ],
        "stage1_identify": [],
        "scenarios": {},
        "known_conflicts": {},
        "connector_direction": {},
        "k23_hmb": {},
    }

    # --- Stage 1: Identify & raster detection ---
    for fname, page in [
        ("K31_p23_GD110-0001.pdf", 23),
        ("K31_p24_GD110-0002.pdf", 24),
        ("K31_p49_GD200-0009.pdf", 49),
    ]:
        p = PID_DIR / fname
        if p.is_file():
            results["stage1_identify"].append(identify_pdf(p, pdf_page=page))

    tmp = Path(tempfile.mkdtemp(prefix="wr_cycle4_"))
    try:
        store = prepare_store(tmp)
        h23 = results["stage1_identify"][0]["sha256"] if results["stage1_identify"] else "c6587f5f0649"
        h24 = results["stage1_identify"][1]["sha256"] if len(results["stage1_identify"]) > 1 else "264d4c122922"
        h49 = results["stage1_identify"][2]["sha256"] if len(results["stage1_identify"]) > 2 else "4a22f59e217f"

        # --- Scenario 1: Extract & confirm without overwriting, idempotency, SoD ---
        eq_rec = stable_id("process_equipment", "03-VE35002-D110")
        r1 = ingest_candidate_entity(
            store, subject=eq_rec, kind="process_equipment",
            title="Camblesforth PIG Receiver (03-VE35002-D110)",
            fields={
                "tag": "03-VE35002-D110",
                "aliases": ["03-VE-35002-D110", "03-VE35002-D110"],
                "design_pressure_barg": 148.5,
                "design_temp_c": "-46/50",
                "material": "LTCS",
                "sheet_drawing": "C001/15/28/99/GD110/0001",
            },
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD110/0001", pdf_page=23, file_sha256=h23,
            bbox=[397, 4, 263, 86],
        )
        r1_dup = ingest_candidate_entity(
            store, subject=eq_rec, kind="process_equipment",
            title="Camblesforth PIG Receiver (03-VE35002-D110)",
            fields={
                "tag": "03-VE35002-D110",
                "aliases": ["03-VE-35002-D110", "03-VE35002-D110"],
                "design_pressure_barg": 148.5,
                "design_temp_c": "-46/50",
                "material": "LTCS",
                "sheet_drawing": "C001/15/28/99/GD110/0001",
            },
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD110/0001", pdf_page=23, file_sha256=h23,
            bbox=[397, 4, 263, 86],
        )
        self_confirm = confirm_field(
            store, subject=eq_rec, field="design_pressure_barg",
            role="transcriber", actor="agent_transcriber",
            rationale="Self-confirm attempt", check=False,
        )
        rev_confirm = confirm_field(
            store, subject=eq_rec, field="design_pressure_barg",
            role="reviewer", actor="agent_reviewer",
            rationale="Confirmed against K31 p.23 databox and K24 p.22",
        )
        rec_ent = read_entity(store, eq_rec)
        results["scenarios"]["S1_extract_confirm_idempotent"] = {
            "pass": (
                not r1["idempotent_replay"]
                and r1_dup["idempotent_replay"]
                and self_confirm["rc"] != 0
                and rev_confirm["rc"] == 0
                and rec_ent["data"]["design_pressure_barg"] == 148.5
                and rec_ent["data"]["material"]["posture"] == "candidate"
            ),
            "idempotent_reimport": r1_dup["idempotent_replay"],
            "self_confirm_blocked": self_confirm["rc"] != 0,
            "neighbor_stays_candidate": rec_ent["data"]["material"]["posture"] == "candidate",
        }

        # --- Scenario 2: Positive cross-check, normalized aliases, ND vs OD ---
        eq_lch = stable_id("process_equipment", "03-VE35003-D110")
        ingest_candidate_entity(
            store, subject=eq_lch, kind="process_equipment",
            title="Camblesforth PIG Launcher (03-VE35003-D110)",
            fields={
                "tag": "03-VE35003-D110",
                "aliases": ["03-VE-35003-D110", "03-VE35003-D110"],
                "design_pressure_barg": 148.5,
                "design_temp_c": "-46/50",
                "material": "LTCS",
            },
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD110/0002", pdf_page=24, file_sha256=h24,
            bbox=[507, 4, 358, 112],
        )
        alias_match = (
            normalize_tag_alias("03-VE-35002-D110") == "03-VE35002-D110"
            and normalize_tag_alias("03-VE-35003-D110") == "03-VE35003-D110"
        )
        line_in = parse_line_tag("300-PD-34-010-9AZ0-N-HU01")
        line_out = parse_line_tag("600-PD-34-025-9AZ0-N-HU02")
        nd_vs_od_clean = (line_in["size_mm"] == 300 and line_out["size_mm"] == 600)
        results["scenarios"]["S2_positive_crosscheck_aliases_nd_od"] = {
            "pass": alias_match and nd_vs_od_clean,
            "alias_match": alias_match,
            "nd_vs_od_distinct_no_false_conflict": nd_vs_od_clean,
        }

        # --- Scenario 3: Barmston 3.48m vs 3.84m, 15C0 vs 1C0, synthetic line-list conflict ---
        eq_barm = "process_equipment.barm_fil32001"
        run_sot(store, [
            "propose", "--type", "entity.created", "--subject", eq_barm,
            "--role", "admin", "--actor", "lead_eng",
            "--rationale", "Seed K24 p.22 Barmston filter height 3.84 m",
            "--evidence", "document:K24#p22",
            "--payload", json.dumps({
                "kind": "process_equipment",
                "title": "Barmston CO2 Fine Filters (03-FIL32001-A/B-D150)",
                "data": {"tag": "03-FIL32001-A/B-D150", "height_m": 3.84, "design_pressure_barg": 148.5},
                "field_provenance": _fp({"tag": 1, "height_m": 1, "design_pressure_barg": 1}, "K24 p.22"),
            }),
        ])
        ingest_candidate_entity(
            store, subject=eq_barm, kind="process_equipment",
            title="Barmston CO2 Fine Filters",
            fields={"height_m": 3.48},
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD150/0002", pdf_page=29, file_sha256="k31p29sha256",
            bbox=[8, 6, 408, 128],
        )
        ingest_candidate_entity(
            store, subject="process_line.barm_prv_a_out", kind="process_line",
            title="Filter A relief outlet (15C0 vs 1C0)",
            fields={
                "tag": "25-PG-42-023-15C0-N-D150",
                "piping_class": "15C0",
                "partner_relief_tag": "25-PG-42-026-1C0-N-D150",
                "spec_break_review": "Filter A outlet prints 15C0 vs Filter B 1C0; both nearby spec breaks read 1C0/9B0",
            },
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD150/0002", pdf_page=29, file_sha256="k31p29sha256",
            bbox=[612, 72, 198, 24],
        )
        # Synthetic line-list mismatch on 300-PD-34-016-9B0-N-D110 (250 mm / 25B0 vs 300 mm / 9B0)
        lin_x = stable_id("process_line", "300-PD-34-016-9B0-N-D110")
        run_sot(store, [
            "propose", "--type", "entity.created", "--subject", lin_x,
            "--role", "admin", "--actor", "lead_eng",
            "--rationale", "Seed synthetic line-list fixture (250 mm / 25B0) for Scenario 3",
            "--evidence", "document:synthetic-line-list#row1",
            "--payload", json.dumps({
                "kind": "process_line",
                "title": "Camblesforth interconnect 300-PD-34-016-9B0-N-D110",
                "data": {"tag": "300-PD-34-016-9B0-N-D110", "size_mm": 250, "piping_class": "25B0", "synthetic_fixture": True},
                "field_provenance": _fp({"tag": 1, "size_mm": 1, "piping_class": 1, "synthetic_fixture": 1}, "synthetic-line-list"),
            }),
        ])
        ingest_candidate_entity(
            store, subject=lin_x, kind="process_line",
            title="Camblesforth interconnect",
            fields={"size_mm": 300, "piping_class": "9B0", "depictions": ["C001/15/28/99/GD110/0001", "C001/15/28/99/GD110/0002"]},
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD110/0001", pdf_page=23, file_sha256=h23,
        )

        # --- Scenario 4: Cross-sheet topology, drain 9B0/15C0, unnamed N1 inlet, 50-PD-35-013 review ---
        ingest_candidate_entity(
            store, subject="process_line.p23_n1_unnamed", kind="process_line",
            title="Unnamed inlet to 03-VE35002-D110 N1",
            fields={"tag": None, "unnamed": True, "to_port": "N1", "owner_equipment": eq_rec},
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD110/0001", pdf_page=23, file_sha256=h23,
        )
        ingest_candidate_entity(
            store, subject="process_line.p23_drain_9b0", kind="process_line",
            title="Receiver drain 80-PD-35-037-9B0-N-D110",
            fields={"tag": "80-PD-35-037-9B0-N-D110", "piping_class": "9B0", "spec_break_to": "80-PD-35-009-15C0-N-D110"},
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD110/0001", pdf_page=23, file_sha256=h23,
        )
        ingest_candidate_entity(
            store, subject="process_line.p23_50pd35013", kind="process_line",
            title="50-PD-35-013-15C0-N-D110 (adjoining 9B0 without spec break)",
            fields={"tag": "50-PD-35-013-15C0-N-D110", "piping_class": "15C0", "spec_break_review": "Joins 100-PD-35-014-9B0-N-D110 with no spec break drawn"},
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD110/0001", pdf_page=23, file_sha256=h23,
            bbox=[783, 552, 192, 80],
        )

        # --- Scenario 7: Ambiguous 35-HCV-D12/012, repeated 35-XS-004, p47 duplicate 34-PRV-053 ---
        ingest_candidate_entity(
            store, subject="process_instrument.p23_hcv_d12", kind="process_instrument",
            title="Drain valve 35-HCV-D12 (ambiguous 012/D12)",
            fields={"tag": "35-HCV-D12", "subtype": "valve", "sheet_drawing": "C001/15/28/99/GD110/0001", "uncertain_reading": True, "possible_tags": ["35-HCV-D12", "35-HCV-012"]},
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD110/0001", pdf_page=23, file_sha256=h23,
            bbox=[540, 395, 44, 44], confidence=0.55,
        )
        for loc, y in (("field", 355), ("panel", 385)):
            ingest_candidate_entity(
                store, subject=f"process_instrument.p23_xs004_{loc}", kind="process_instrument",
                title=f"Door position 35-XS-004 ({loc})",
                fields={"tag": "35-XS-004", "subtype": "instrument", "location": loc, "sheet_drawing": "C001/15/28/99/GD110/0001"},
                role="transcriber", actor="agent_transcriber",
                drawing="C001/15/28/99/GD110/0001", pdf_page=23, file_sha256=h23,
                bbox=[850, y - 14, 36, 28],
            )
        for stype in ("relief_valve", "esdv"):
            ingest_candidate_entity(
                store, subject=f"process_instrument.p47_prv053_{stype}", kind="process_instrument",
                title=f"34-PRV-053 ({stype})",
                fields={"tag": "34-PRV-053", "subtype": stype, "sheet_drawing": "C001/15/28/99/GD200/0007"},
                role="transcriber", actor="agent_transcriber",
                drawing="C001/15/28/99/GD200/0007", pdf_page=47, file_sha256="k31p47sha256",
            )

        # --- Scenario 8: Group A/B/C expansion, distinct N1 ports, future scope, D-19 235 barg vs 200 barg, 03-EX33002 ---
        # Governing Endurance filters already exist in White Rose store as equipment.endurance_filters_fil32003 (235 barg after D-19)
        # Ensure governing 235 barg on equipment.endurance_filters_fil32003, then stage 200 barg candidate from K31 p.49
        fil_before = read_entity(store, "equipment.endurance_filters_fil32003")
        gov_p_before = fil_before["data"].get("design_pressure_barg")
        # Direct candidate merge onto baselined entity is blocked by change_control (Cycle 4 Gap!)
        direct_blocked = False
        try:
            ingest_candidate_entity(
                store, subject="equipment.endurance_filters_fil32003", kind="equipment",
                title="Endurance Platform CO2 Fine Filters",
                fields={"design_pressure_barg": 200},
                role="transcriber", actor="agent_transcriber",
                drawing="C001/15/28/99/GD200/0009", pdf_page=49, file_sha256=h49,
                bbox=[13, 6, 427, 137],
            )
        except RuntimeError as exc:
            direct_blocked = "change_control_violation" in str(exc)
        # Store K31 p.49 group depiction as linked candidate entity referencing governing entity
        ingest_candidate_entity(
            store, subject="process_equipment.fil32003_p49_group", kind="process_equipment",
            title="K31 p.49 Offshore CO2 Fine Filters Group (03-FIL32003-A/B/C-D200)",
            fields={
                "tag": "03-FIL32003-A/B/C-D200",
                "same_as": "equipment.endurance_filters_fil32003",
                "design_pressure_barg": 200,
                "governing_pressure_barg_ref": gov_p_before,
                "conflict_detected": gov_p_before != 200,
                "scope": "initial",
            },
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD200/0009", pdf_page=49, file_sha256=h49,
            bbox=[13, 6, 427, 137],
            refs=["equipment.endurance_filters_fil32003"],
        )
        fil_after = read_entity(store, "equipment.endurance_filters_fil32003")
        found_gov, gov_p_after, _ = resolve_value(fil_after["data"], "design_pressure_barg", include_candidates=False)
        grp_after = read_entity(store, "process_equipment.fil32003_p49_group")
        cands_p = extract_candidates(grp_after["data"]["design_pressure_barg"])

        # Expand A/B/C members with distinct N1 ports
        n1_ids = []
        for mem in ("A", "B", "C"):
            mid = f"process_equipment.fil32003_{mem.lower()}"
            ingest_candidate_entity(
                store, subject=mid, kind="process_equipment",
                title=f"Offshore CO2 Fine Filter 03-FIL32003-{mem}-D200",
                fields={"tag": f"03-FIL32003-{mem}-D200", "member_of": "equipment.endurance_filters_fil32003", "design_pressure_barg": 200, "sheet_drawing": "C001/15/28/99/GD200/0009"},
                role="transcriber", actor="agent_transcriber",
                drawing="C001/15/28/99/GD200/0009", pdf_page=49, file_sha256=h49,
            )
            pid = f"process_port.fil32003_{mem.lower()}_n1"
            n1_ids.append(pid)
            ingest_candidate_entity(
                store, subject=pid, kind="process_port",
                title=f"03-FIL32003-{mem}-D200 Nozzle N1",
                fields={"owner": mid, "local_name": "N1", "subtype": "nozzle", "service": "Inlet"},
                role="transcriber", actor="agent_transcriber",
                drawing="C001/15/28/99/GD200/0009", pdf_page=49, file_sha256=h49,
            )

        # Cancelled 03-EX33002 vs 03-EX330002 check (K31 p.68)
        ex_mismatch = detect_tag_digit_mismatch("03-EX33002-D200", "03-EX330002-D200")
        run_sot(store, [
            "propose", "--type", "entity.created", "--subject", "process_equipment.ex33002",
            "--role", "admin", "--actor", "lead_eng",
            "--rationale", "Seed cancelled offshore booster cooler per K05 D-19",
            "--evidence", "document:K05#p30",
            "--payload", json.dumps({
                "kind": "process_equipment",
                "title": "Cancelled Offshore Booster Recycle Cooler (03-EX33002-D200)",
                "data": {"tag": "03-EX33002-D200", "aliases": ["03-EX330002"], "cancelled": True, "governing_decision": "D-19"},
                "field_provenance": _fp({"tag": 1, "aliases": 1, "cancelled": 1, "governing_decision": 1}, "K05 p.30 D-19"),
            }),
        ])
        ingest_candidate_entity(
            store, subject="process_equipment.ex33002", kind="process_equipment",
            title="Future CO2 Booster Recycle Cooler",
            fields={"future_scope_depiction": True, "duty_kw": 3820},
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD200/0029", pdf_page=68, file_sha256="k31p68sha256",
            bbox=[473, 5, 443, 108],
        )
        ex_after = read_entity(store, "process_equipment.ex33002")

        # --- Scenario 5: Revision invalidation & Scenario 6: Renumbering ---
        # Snapshot event seq before Rev 2 of GD110/0001
        ev_before = len((store / "events" / "events.jsonl").read_text(encoding="utf-8").splitlines())
        # Synthetic Rev 2 of GD110/0001 reroutes drain -> revise drain entity and mark suspect
        run_sot(store, [
            "propose", "--type", "entity.revised", "--subject", "process_line.p23_drain_9b0",
            "--role", "transcriber", "--actor", "agent_transcriber",
            "--rationale", "Synthetic Rev 2 of GD110/0001 reroutes drain; GD200/0009 unaffected",
            "--evidence", "drawing:C001/15/28/99/GD110/0001#rev2",
            "--payload", json.dumps({"data": {"revision_status": "rerouted_rev2", "suspect": True}, "field_provenance": _fp({"revision_status": 1, "suspect": 1}, "GD110/0001 rev2")}),
        ])
        old_drain = run_sot(store, [
            "read", "process_line.p23_drain_9b0", "--as-of", str(ev_before),
            "--role", "reviewer", "--purpose", "historical-check", "--json",
        ])["out"]
        old_drain_ent = old_drain.get("result") or old_drain.get("record") or old_drain
        offshore_fresh = read_entity(store, "process_equipment.fil32003_a")

        # Scenario 6: Explicit rename mapping preserves stable ID + historical_aliases
        inst_hcv13 = stable_id("process_instrument", "35-HCV-013")
        ingest_candidate_entity(
            store, subject=inst_hcv13, kind="process_instrument",
            title="Launcher HCV 35-HCV-013",
            fields={"tag": "35-HCV-013", "subtype": "valve", "sheet_drawing": "C001/15/28/99/GD110/0002"},
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD110/0002", pdf_page=24, file_sha256=h24,
        )
        run_sot(store, [
            "propose", "--type", "entity.revised", "--subject", inst_hcv13,
            "--role", "reviewer", "--actor", "agent_reviewer",
            "--rationale", "Apply explicit rename mapping 35-HCV-013 -> 35-HCV-113 preserving ID",
            "--evidence", "drawing:C001/15/28/99/GD110/0002#rev2",
            "--payload", json.dumps({"data": {"tag": "35-HCV-113", "historical_aliases": ["35-HCV-013"]}, "field_provenance": _fp({"tag": 1, "historical_aliases": 1}, "GD110/0002 rev2")}),
        ])
        hcv13_after = read_entity(store, inst_hcv13)

        # --- Scenario 9: Off-sheet connector direction (true, single-flip, double-flip) ---
        ingest_candidate_entity(
            store, subject="process_port.p23_to_p24", kind="process_port",
            title="p23 off-page connector to GD110/0002",
            fields={
                "subtype": "off_page_connector", "sheet_drawing": "C001/15/28/99/GD110/0001",
                "target_drawing": "C001/15/28/99/GD110/0002", "line_number": "300-PD-34-016-9B0-N-D110",
                "direction": "outgoing", "expected_sense_direction": "outgoing",
                "direction_signals": {"symbol_arrow": "outgoing", "printed_text": "outgoing", "adjacent_flow_arrow": "outgoing"},
            },
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD110/0001", pdf_page=23, file_sha256=h23,
            bbox=[965, 790, 75, 32],
        )
        ingest_candidate_entity(
            store, subject="process_port.p24_from_p23", kind="process_port",
            title="p24 off-page connector from GD110/0001",
            fields={
                "subtype": "off_page_connector", "sheet_drawing": "C001/15/28/99/GD110/0002",
                "target_drawing": "C001/15/28/99/GD110/0001", "line_number": "300-PD-34-016-9B0-N-D110",
                "direction": "incoming", "expected_sense_direction": "incoming",
                "direction_signals": {"symbol_arrow": "incoming", "printed_text": "incoming", "adjacent_flow_arrow": "incoming"},
            },
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD110/0002", pdf_page=24, file_sha256=h24,
            bbox=[8, 134, 118, 34],
        )
        val_main = run_sot(store, ["validate", "--json"], check=False)["out"]
        main_msgs = val_main.get("warnings", []) + val_main.get("errors", [])
        true_pair_ok = not any("connector_direction_conflict" in m or "connector_process_sense_conflict" in m for m in main_msgs)

        # Single-flip & double-flip in isolated copies
        sflip_store = prepare_store(tmp / "sflip")
        for sid, sheet, tgt, d, exp in [
            ("process_port.sf_p23", "C001/15/28/99/GD110/0001", "C001/15/28/99/GD110/0002", "incoming", "outgoing"),
            ("process_port.sf_p24", "C001/15/28/99/GD110/0002", "C001/15/28/99/GD110/0001", "incoming", "incoming"),
        ]:
            ingest_candidate_entity(
                sflip_store, subject=sid, kind="process_port", title=sid,
                fields={"subtype": "off_page_connector", "sheet_drawing": sheet, "target_drawing": tgt, "line_number": "300-PD-34-016-9B0-N-D110", "direction": d, "expected_sense_direction": exp, "direction_signals": {"symbol_arrow": d, "printed_text": d, "adjacent_flow_arrow": d}},
                role="transcriber", actor="agent_transcriber", drawing=sheet, pdf_page=23, file_sha256="sflip1234",
            )
        val_sf = run_sot(sflip_store, ["validate", "--json"], check=False)["out"]
        sf_msgs = val_sf.get("warnings", []) + val_sf.get("errors", [])

        dflip_store = prepare_store(tmp / "dflip")
        for sid, sheet, tgt, d, exp in [
            ("process_port.df_p23", "C001/15/28/99/GD110/0001", "C001/15/28/99/GD110/0002", "incoming", "outgoing"),
            ("process_port.df_p24", "C001/15/28/99/GD110/0002", "C001/15/28/99/GD110/0001", "outgoing", "incoming"),
        ]:
            ingest_candidate_entity(
                dflip_store, subject=sid, kind="process_port", title=sid,
                fields={"subtype": "off_page_connector", "sheet_drawing": sheet, "target_drawing": tgt, "line_number": "300-PD-34-016-9B0-N-D110", "direction": d, "expected_sense_direction": exp, "direction_signals": {"symbol_arrow": d, "printed_text": d, "adjacent_flow_arrow": d}},
                role="transcriber", actor="agent_transcriber", drawing=sheet, pdf_page=23, file_sha256="dflip1234",
            )
        val_df = run_sot(dflip_store, ["validate", "--json"], check=False)["out"]
        df_msgs = val_df.get("warnings", []) + val_df.get("errors", [])

        # --- K23 HMB scoring & store validation ---
        cand_path = Path(__file__).resolve().parent / "k23_visual_candidate.json"
        k23_proc = subprocess.run(
            [
                sys.executable, str(PID_DIR / "hmb-reference" / "score.py"), str(cand_path),
                "--table", "Table 2.6", "--table", "Table 2.7", "--table", "Table 2.12", "--table", "Table 2.14",
            ],
            capture_output=True, text=True,
        )
        k23_score = json.loads(k23_proc.stdout)

        # Ingest Table 2.12 + 2.14 + Table 2.7 unit trap + 1000x decimal-comma error into store
        hmb_store = prepare_store(tmp / "hmb")
        for sid, tbl, dec, ph, p, t, mf, u, rho, bal, max_p in [
            ("hmb_stream.t212_23a", "Table 2.12", ",", "Gas", 1.005, 351.7, 1309900, "kg/h", 0.56, None, None),
            ("hmb_stream.t212_23e", "Table 2.12", ",", "Liquid", 1.01, 11.1, 1800, "kg/h", 921, None, None),
            ("hmb_stream.t212_23b", "Table 2.12", ",", "Gas", 1.005, 351.7, 1311700, "kg/h", 0.56, ["hmb_stream.t212_23a", "hmb_stream.t212_23e"], None),
            ("hmb_stream.t212_23f", "Table 2.12", ",", "Vapour", 0.08, 85.0, 9700, "kg/h", 0.98, None, None),
            ("hmb_stream.t212_23c", "Table 2.12", ",", "Gas", 1.005, 351.7, 1321400, "kg/h", 0.56, ["hmb_stream.t212_23b", "hmb_stream.t212_23f"], None),
            ("hmb_stream.t27_17a", "Table 2.7", ".", "Liquid", 2.0, None, 35000, "t/h", 850, None, None),
            ("hmb_stream.t214_s2_camb", "Table 2.14", ".", "Liquid", 103.0, 18.8, 305374, "kg/h", 865, None, 148.5),
            ("hmb_stream.t214_s14_off", "Table 2.14", ".", "Liquid", 98.9, 3.6, 305374, "kg/h", 953, None, 235.0),
            ("hmb_stream.t212_23a_1000x_err", "Table 2.12", ".", "Gas", 1005.0, 351.7, 1309900, "kg/h", 0.56, None, None),
        ]:
            flds = {"table": tbl, "declared_numeric_decimal": dec, "phase": ph, "pressure_barg": p, "mass_flow": mf, "mass_flow_unit": u, "density_kg_m3": rho}
            if t is not None:
                flds["temperature_c"] = t
            if bal:
                flds["mass_balance_inputs"] = bal
            if max_p is not None:
                flds["envelope_design_pressure_barg"] = max_p
            ingest_candidate_entity(
                hmb_store, subject=sid, kind="hmb_stream", title=sid, fields=flds,
                role="transcriber", actor="agent_transcriber", drawing=f"K23/{tbl}", pdf_page=20, file_sha256="a48b1f5b38a2",
            )
        val_hmb = run_sot(hmb_store, ["validate", "--json"], check=False)["out"]
        hmb_msgs = val_hmb.get("warnings", []) + val_hmb.get("errors", [])

        # Record summaries
        results["scenarios"]["S3_size_and_piping_class_conflicts"] = {
            "pass": (
                any("barm_fil32001.height_m" in m for m in main_msgs)
                and any("barm_prv_a_out" in m for m in main_msgs)
                and any(f"{lin_x}.size_mm" in m for m in main_msgs)
            )
        }
        results["scenarios"]["S4_cross_sheet_topology"] = {
            "pass": (
                any("p23_50pd35013" in m for m in main_msgs)
                and read_entity(store, "process_line.p23_n1_unnamed")["data"]["unnamed"]["value"] is True
            )
        }
        results["scenarios"]["S5_revision_invalidation"] = {
            "pass": (
                "revision_status" not in (old_drain_ent.get("data") or {})
                and "suspect" not in (offshore_fresh.get("data") or {})
            )
        }
        results["scenarios"]["S6_renumbering"] = {
            "pass": (
                hcv13_after["data"]["tag"] == "35-HCV-113"
                and "35-HCV-013" in hcv13_after["data"]["historical_aliases"]
            )
        }
        results["scenarios"]["S7_ambiguous_and_duplicate_tags"] = {
            "pass": (
                any("ambiguous_tag_reading" in m and "p23_hcv_d12" in m for m in main_msgs)
                and any("repeated_tag_depiction" in m and "35-XS-004" in m for m in main_msgs)
                and any("duplicate_tag_different_type" in m and "34-PRV-053" in m for m in main_msgs)
            )
        }
        results["scenarios"]["S8_groups_future_and_d19_governing"] = {
            "pass": (
                found_gov
                and gov_p_after == gov_p_before
                and len(cands_p) == 1 and cands_p[0]["value"] == 200
                and len(set(n1_ids)) == 3
                and ex_mismatch
                and ex_after["data"]["cancelled"] is True
            ),
            "governing_pressure_preserved": gov_p_after,
            "candidate_pressure_staged": cands_p[0]["value"] if cands_p else None,
        }
        results["scenarios"]["S9_connector_direction"] = {
            "pass": (
                true_pair_ok
                and any("connector_direction_conflict" in m for m in sf_msgs)
                and (not any("connector_direction_conflict" in m for m in df_msgs))
                and any("connector_process_sense_conflict" in m for m in df_msgs)
            )
        }

        results["known_conflicts"] = {
            "barmston_filter_3.48m_vs_3.84m": any("barm_fil32001.height_m" in m for m in main_msgs),
            "offshore_filters_200_vs_235_barg_d19": bool(found_gov and gov_p_after == 235 and cands_p and cands_p[0]["value"] == 200),
            "ex33002_vs_ex330002_and_cancelled_scope": bool(ex_mismatch and ex_after["data"]["cancelled"] is True),
            "ambiguous_35_hcv_012_vs_d12": any("ambiguous_tag_reading" in m and "p23_hcv_d12" in m for m in main_msgs),
            "relief_outlets_15c0_vs_1c0": any("barm_prv_a_out" in m for m in main_msgs),
            "connector_direction_single_and_double_flip": results["scenarios"]["S9_connector_direction"]["pass"],
        }
        results["connector_direction"] = {
            "true_pair_passes": true_pair_ok,
            "single_flip_caught_by_pair_check": any("connector_direction_conflict" in m for m in sf_msgs),
            "double_flip_caught_by_process_sense": any("connector_process_sense_conflict" in m for m in df_msgs),
        }
        results["k23_hmb"] = {
            "tables_transcribed_blind": ["Table 2.6", "Table 2.7", "Table 2.12", "Table 2.14"],
            "total_cells": k23_score["total"],
            "correct_cells": k23_score["correct"],
            "raw_accuracy_pct": round(100.0 * k23_score["correct"] / k23_score["total"], 2),
            "by_kind": k23_score["by_kind"],
            "numeric_accuracy_pct": round(100.0 * k23_score["by_kind"]["numeric"]["correct"] / k23_score["by_kind"]["numeric"]["total"], 2),
            "mass_balance_23a_23e_23b_23f_23c_closed": not any("hmb_mass_balance_mismatch" in m for m in hmb_msgs),
            "decimal_comma_1000x_error_caught": any("hmb_density_plausibility_fail" in m for m in hmb_msgs),
            "table_2_7_35000_th_flagged": any("hmb_unit_plausibility_review" in m for m in hmb_msgs),
            "pt_envelope_k23_vs_k31_ok": not any("hmb_pressure_exceeds_design" in m for m in hmb_msgs),
        }

        out_path = Path(__file__).resolve().parent / "cycle4_results.json"
        out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(json.dumps({
            "scenarios_passed": sum(1 for v in results["scenarios"].values() if v["pass"]),
            "scenarios_total": len(results["scenarios"]),
            "known_conflicts_caught": sum(1 for v in results["known_conflicts"].values() if v),
            "known_conflicts_total": len(results["known_conflicts"]),
            "known_conflicts": results["known_conflicts"],
            "connector_direction": results["connector_direction"],
            "k23_hmb": {k: v for k, v in results["k23_hmb"].items() if k != "by_kind"},
        }, indent=2))
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
