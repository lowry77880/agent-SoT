#!/usr/bin/env python3
"""Seed the UK White Rose CCS FEED Agent-SoT v1.3 testbed store via public CLI."""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path("/workspace/house-sot")
STORE = REPO / "experiments/white-rose-ccs/store"

def sourced(srcs, note=None):
    out = {"status": "sourced", "src": srcs}
    if note:
        out["note"] = note
    return out

def conflicted(competing, conflict_ref):
    return {"status": "conflicted", "conflict_ref": conflict_ref, "competing": competing}

def missing(note):
    return {"status": "missing", "note": note}

def propose(ev_type, subject, title, data, rationale, evidence, kind=None, status="Preliminary", refs=None, tags=None):
    payload = {"title": title, "data": data}
    if kind:
        payload["kind"] = kind
    if refs:
        payload["refs"] = refs
    if tags:
        payload["tags"] = tags
    ev_flags = []
    for e in evidence:
        ev_flags.extend(["--evidence", f"{e['kind']}:{e['ref']}"])
    cmd = [
        sys.executable, str(REPO / "sot.py"),
        "--root", str(STORE),
        "propose",
        "--type", ev_type,
        "--subject", subject,
        "--role", "admin",
        "--actor", "seed_admin",
        "--status", status,
        "--rationale", rationale,
        "--payload", json.dumps(payload),
        "--strict",
    ] + ev_flags
    res = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True)
    if res.returncode != 0:
        print(f"FAIL [{ev_type} {subject}] rc={res.returncode}: {res.stdout} {res.stderr}", file=sys.stderr)
        return False, res.stdout + res.stderr
    return True, res.stdout.strip()

def ev_doc(k, p, ref=None):
    r = f"White Rose KKD {k} p.{p}" + (f" ({ref})" if ref else "")
    return {"kind": "document", "ref": r, "confidence": "verified_source"}

items = [
    # 1. KPI entity
    (
        "entity.created", "kpi.white_rose_feed", "kpi",
        "White Rose CCS FEED Full-Chain KPIs",
        {
            "co2_to_storage_kgh": 269380,
            "ts_design_flow_kgh": 305374,
            "export_power_mw_approx": 300,
            "onshore_maop_barg": 135,
            "co2_purity_ex_opp_mol_pct": 99.9,
            "co2_entry_min_mol_pct": 96.0,
            "pipeline_length_km_approx": 166,
            "_provenance": {
                "co2_to_storage_kgh": sourced([{"k": "K22", "p": 8, "ref": "Figure 2.1"}], "Oxy mode, Kellingley coal"),
                "ts_design_flow_kgh": sourced([{"k": "K23", "p": 22, "ref": "Table 2.14, Note 1"}], "Includes biomass and 5% margin"),
                "export_power_mw_approx": sourced([{"k": "K22", "p": 8, "ref": "Figure 2.1"}], "Net ~300 MW from OPP"),
                "onshore_maop_barg": conflicted([
                    {"value": 135, "src": [{"k": "K29", "p": 24, "ref": "Table 4.12"}, {"k": "K02", "p": 53}, {"k": "PL-ExA", "p": 75}]},
                    {"value": 150, "src": [{"k": "K43", "p": 9}]},
                ], "conflict.wr17_maop"),
                "co2_purity_ex_opp_mol_pct": sourced([{"k": "K23", "p": 10, "ref": "Table 2.2, stream 12-L"}]),
                "co2_entry_min_mol_pct": sourced([{"k": "K23", "p": 22, "ref": "Table 2.14, Note 2"}]),
                "pipeline_length_km_approx": conflicted([
                    {"value": 166, "src": [{"k": "K29", "p": 23}, {"k": "K29", "p": 24}, {"k": "K29", "p": 27}, {"k": "K29", "p": 28}], "note": "Derived sum 6+69+1.5+90 km"},
                    {"value": 164, "src": [{"k": "K35", "p": 9}], "note": "With 67 km trunk"},
                ], "conflict.wr02_wr50_trunk_length"),
            },
        },
        "Seed full-chain FEED KPIs from published UK White Rose KKD documents",
        [ev_doc("K22", 8, "Fig 2.1"), ev_doc("K23", 22, "Table 2.14"), ev_doc("K29", 24, "Table 4.12")],
        ["conflict.wr17_maop", "conflict.wr02_wr50_trunk_length"],
        ["kpi", "full-chain"],
    ),

    # 2. Route Stations (8 stations; demo X-class KPs intentionally omitted)
    (
        "entity.created", "station.drax", "station",
        "Drax AGI (D100)",
        {
            "site_code": "D100",
            "description": "Start of the onshore system next to the OPP. 300 mm PIG launcher.",
            "streams": ["1"],
            "kp_km": None,
            "_provenance": {
                "site_code": sourced([{"k": "K29", "p": 23, "ref": "Section 4.3.6"}]),
                "kp_km": missing("Local dashboard KP=0 was flagged class X (demo content); omitted pending primary KKD citation"),
            },
        },
        "Seed Drax AGI station (omitting X-class demo KP)",
        [ev_doc("K29", 23, "Section 4.3.6")],
        [],
        ["station", "onshore", "capture"],
    ),
    (
        "entity.created", "station.camb", "station",
        "Camblesforth Multi-Junction (D110)",
        {
            "site_code": "D110",
            "description": "Joins the 300 mm Drax line to the 600 mm trunk line. Spur for future emitters.",
            "streams": ["2", "3"],
            "kp_km": 6.0,
            "_provenance": {
                "site_code": sourced([{"k": "K29", "p": 23, "ref": "Section 4.3.6"}]),
                "kp_km": sourced([{"k": "K29", "p": 23, "ref": "Section 4.3.6"}]),
            },
        },
        "Seed Camblesforth multi-junction station",
        [ev_doc("K29", 23, "Section 4.3.6")],
        [],
        ["station", "onshore", "transport"],
    ),
    (
        "entity.created", "station.toll", "station",
        "Tollingham Block Valve (D120)",
        {
            "site_code": "D120",
            "description": "Sectionalising valve with a 300 mm bypass.",
            "streams": ["4", "5"],
            "kp_km": None,
            "_provenance": {
                "site_code": sourced([{"k": "K29", "p": 24, "ref": "Section 4.3.7"}]),
                "kp_km": missing("Local dashboard KP=26 was flagged class X (demo content); omitted"),
            },
        },
        "Seed Tollingham block valve station (omitting X-class demo KP)",
        [ev_doc("K29", 24, "Section 4.3.7")],
        [],
        ["station", "onshore", "transport"],
    ),
    (
        "entity.created", "station.dalt", "station",
        "Dalton Block Valve (D130)",
        {
            "site_code": "D130",
            "description": "Sectionalising valve with a 300 mm bypass.",
            "streams": ["6", "7"],
            "kp_km": 44.6,
            "_provenance": {
                "kp_km": sourced([{"k": "PL-DCO", "p": 43}]),
            },
        },
        "Seed Dalton block valve station",
        [ev_doc("PL-DCO", 43)],
        [],
        ["station", "onshore", "transport"],
    ),
    (
        "entity.created", "station.sker", "station",
        "Skerne Block Valve (D140)",
        {
            "site_code": "D140",
            "description": "Sectionalising valve with a 300 mm bypass.",
            "streams": ["8", "9"],
            "kp_km": 59.1,
            "_provenance": {
                "kp_km": sourced([{"k": "PL-DCO", "p": 45}]),
            },
        },
        "Seed Skerne block valve station",
        [ev_doc("PL-DCO", 45)],
        [],
        ["station", "onshore", "transport"],
    ),
    (
        "entity.created", "station.barm", "station",
        "Barmston Pumping Station (D150)",
        {
            "site_code": "D150",
            "description": "PIG traps, fine filters, booster pumps, EU ETS metering (D-22), HIPPS.",
            "streams": ["10", "11", "12", "13"],
            "kp_km": 72.3,
            "retaining_wall_height_m": 5,
            "eu_ets_metering_location": True,
            "_provenance": {
                "kp_km": sourced([{"k": "PL-DCO", "p": 47}]),
                "retaining_wall_height_m": sourced([{"k": "K05", "p": 34, "ref": "D-24"}]),
                "eu_ets_metering_location": sourced([{"k": "K05", "p": 32, "ref": "D-22"}, {"k": "K05", "p": 33, "ref": "D-22"}]),
            },
        },
        "Seed Barmston pumping station",
        [ev_doc("PL-DCO", 47), ev_doc("K05", 32, "D-22")],
        [],
        ["station", "onshore", "transport"],
    ),
    (
        "entity.created", "station.land", "station",
        "Landfall (D160)",
        {
            "site_code": "D160",
            "description": "Onshore to offshore transition.",
            "kp_km": 73.1,
            "lat": 54.02873,
            "lon": -0.21423,
            "_provenance": {
                "kp_km": sourced([{"k": "PL-DCO", "p": 48}]),
                "lat": sourced([{"k": "K33", "p": 53, "ref": "Table 6.3"}]),
                "lon": sourced([{"k": "K33", "p": 53, "ref": "Table 6.3"}]),
            },
        },
        "Seed Landfall transition station",
        [ev_doc("PL-DCO", 48), ev_doc("K33", 53, "Table 6.3")],
        [],
        ["station", "landfall", "transport"],
    ),
    (
        "entity.created", "station.plat", "station",
        "Endurance Platform (D200)",
        {
            "site_code": "D200",
            "description": "Normally unattended installation. Filters, injection manifold, wellheads.",
            "kp_km": 163.1,
            "lat": 54.24458,
            "lon": 0.95717,
            "offshore_venting_philosophy": "conflicted",
            "blowdown_days": None,
            "offshore_boosters_in_scope": True,
            "_provenance": {
                "kp_km": sourced([{"k": "K43", "p": 207}]),
                "lat": sourced([{"k": "K43", "p": 207}]),
                "lon": sourced([{"k": "K43", "p": 207}]),
                "offshore_venting_philosophy": conflicted([
                    {"value": "single_vent_15d", "src": [{"k": "K37", "p": 40}], "note": "One vent for topsides and both pipelines, ~15 days blowdown"},
                    {"value": "separate_systems", "src": [{"k": "K03", "p": 32}], "note": "Expects separate systems"},
                    {"value": "no_single_point_vent_23_6d", "src": [{"k": "K34", "p": 95}], "note": "No single point venting, 23.6 days"},
                ], "conflict.wr27_offshore_venting"),
                "offshore_boosters_in_scope": conflicted([
                    {"value": False, "src": [{"k": "K05", "p": 30, "ref": "D-19"}, {"k": "K01", "p": 28}, {"k": "K02", "p": 55}]},
                    {"value": True, "src": [{"k": "K29", "p": 28}, {"k": "K30", "p": 19}, {"k": "K37", "p": 42}, {"k": "K31", "p": 51}]},
                ], "conflict.wr38_d19_propagation"),
            },
        },
        "Seed Endurance offshore platform with WR-27 and WR-38 conflicts flagged",
        [ev_doc("K43", 207), ev_doc("K37", 40), ev_doc("K05", 30, "D-19")],
        [],
        ["station", "offshore", "storage"],
    ),

    # 3. Pipeline Sections (4 sections)
    (
        "entity.created", "pipeline_section.drax_camb", "pipeline_section",
        "Drax to Camblesforth Feeder (300 mm ND)",
        {
            "from_station": "station.drax",
            "to_station": "station.camb",
            "nd_mm": 300,
            "od_mm": 323.9,
            "wt_min_mm": 11.9,
            "wt_crossings_mm": 17.05,
            "grade": "L450 / X65",
            "length_km": 6.0,
            "maop_barg": 135,
            "design_temp_c": "0 to 25",
            "design_code": "PD 8010-1",
            "_provenance": {
                "od_mm": sourced([{"k": "K29", "p": 23, "ref": "Section 4.3.6, Table 4.11"}]),
                "wt_min_mm": sourced([{"k": "K29", "p": 23, "ref": "Section 4.3.6, Table 4.11"}]),
                "length_km": sourced([{"k": "K29", "p": 23, "ref": "Section 4.3.6, Table 4.11"}]),
                "maop_barg": sourced([{"k": "K29", "p": 23, "ref": "Section 4.3.6, Table 4.11"}]),
            },
        },
        "Seed Drax to Camblesforth 300 mm onshore feeder",
        [ev_doc("K29", 23, "Section 4.3.6, Table 4.11")],
        ["station.drax", "station.camb"],
        ["pipeline", "onshore"],
    ),
    (
        "entity.created", "pipeline_section.camb_barm", "pipeline_section",
        "Camblesforth to Barmston Onshore Trunk (600 mm ND)",
        {
            "from_station": "station.camb",
            "to_station": "station.barm",
            "nd_mm": 600,
            "od_mm": 610.0,
            "wt_min_mm": 19.1,
            "grade": "L450 / X65",
            "length_km": 69.0,
            "maop_barg": 135,
            "design_temp_c": "0 to 25",
            "design_code": "PD 8010-1",
            "roughness_mm": None,
            "_provenance": {
                "od_mm": sourced([{"k": "K29", "p": 24, "ref": "Section 4.3.7, Table 4.12"}]),
                "wt_min_mm": sourced([{"k": "K29", "p": 24, "ref": "Section 4.3.7, Table 4.12"}]),
                "length_km": conflicted([
                    {"value": 69.0, "src": [{"k": "K29", "p": 24, "ref": "Table 4.12"}, {"k": "K01", "p": 105}]},
                    {"value": 67.0, "src": [{"k": "K35", "p": 9}]},
                    {"value": 68.0, "src": [{"k": "PL-ExA", "p": 75}, {"k": "PL-DL", "p": 2}], "note": "DCO papers ~68 km; chainages 66-67.5 km"},
                    {"value": 60.0, "src": [{"k": "K43", "p": 9}, {"k": "K44", "p": 5}]},
                ], "conflict.wr02_wr50_trunk_length"),
                "maop_barg": conflicted([
                    {"value": 135, "src": [{"k": "K29", "p": 24, "ref": "Table 4.12"}, {"k": "K02", "p": 53}, {"k": "PL-ExA", "p": 75}]},
                    {"value": 150, "src": [{"k": "K43", "p": 9}]},
                ], "conflict.wr17_maop"),
                "roughness_mm": missing("Not published in KKDs; wrc.json uses assumed 0.045 mm for new commercial steel"),
            },
        },
        "Seed Camblesforth to Barmston 600 mm onshore trunk with WR-2/WR-50/WR-17 conflicts and missing roughness",
        [ev_doc("K29", 24, "Table 4.12"), ev_doc("K35", 9), ev_doc("K43", 9)],
        ["station.camb", "station.barm"],
        ["pipeline", "onshore"],
    ),
    (
        "entity.created", "pipeline_section.barm_land", "pipeline_section",
        "Barmston to Landfall High-Pressure Tie-in (600 mm ND)",
        {
            "from_station": "station.barm",
            "to_station": "station.land",
            "nd_mm": 600,
            "od_mm": 610.0,
            "wt_min_mm": 19.1,
            "grade": "L450",
            "length_km": 1.5,
            "design_pressure_barg": 182,
            "design_temp_c": "-46 to 50",
            "design_code": "PD 8010",
            "_provenance": {
                "od_mm": sourced([{"k": "K29", "p": 28, "ref": "Table 4.14"}]),
                "wt_min_mm": sourced([{"k": "K29", "p": 28, "ref": "Table 4.14"}]),
                "length_km": sourced([{"k": "K29", "p": 27}]),
                "design_pressure_barg": conflicted([
                    {"value": 182, "src": [{"k": "K29", "p": 27}, {"k": "K29", "p": 28, "ref": "Table 4.14"}]},
                    {"value": 235, "src": [{"k": "K05", "p": 30, "ref": "D-19"}, {"k": "K01", "p": 28}, {"k": "K02", "p": 55}]},
                ], "conflict.wr38_d19_propagation"),
            },
        },
        "Seed Barmston to Landfall section with legacy 182 barg vs D-19 235 barg conflict",
        [ev_doc("K29", 28, "Table 4.14"), ev_doc("K05", 30, "D-19")],
        ["station.barm", "station.land"],
        ["pipeline", "offshore-regime"],
    ),
    (
        "entity.created", "pipeline_section.land_plat", "pipeline_section",
        "Landfall to Endurance Offshore Pipeline (600 mm ND)",
        {
            "from_station": "station.land",
            "to_station": "station.plat",
            "nd_mm": 600,
            "od_mm": 610.0,
            "wt_mm": 24.0,
            "grade": "L450 / X65, SAW, concrete weight coat",
            "length_km": 90.0,
            "design_pressure_barg": 182,
            "design_temp_c": "-46 to 50",
            "design_code": "PD 8010-2",
            "_provenance": {
                "od_mm": sourced([{"k": "K29", "p": 28, "ref": "Section 4.3.9"}]),
                "wt_mm": sourced([{"k": "K29", "p": 28, "ref": "Section 4.3.9"}], "Pre-D-19 value; D-19 notes thicker wall offset by less concrete coating"),
                "length_km": sourced([{"k": "K29", "p": 28, "ref": "Section 4.3.9"}]),
                "design_pressure_barg": conflicted([
                    {"value": 182, "src": [{"k": "K29", "p": 28, "ref": "Section 4.3.9"}, {"k": "K38", "p": 117}, {"k": "K39", "p": 47}]},
                    {"value": 200, "src": [{"k": "K41", "p": 14}, {"k": "K43", "p": 9}], "note": "182 barg operating / 200 barg design"},
                    {"value": 235, "src": [{"k": "K05", "p": 30, "ref": "D-19"}, {"k": "K01", "p": 28}, {"k": "K02", "p": 55}]},
                ], "conflict.wr38_d19_propagation"),
            },
        },
        "Seed Landfall to Endurance offshore pipeline with WR-38 and WR-17 pressure conflicts",
        [ev_doc("K29", 28, "Section 4.3.9"), ev_doc("K05", 30, "D-19"), ev_doc("K41", 14)],
        ["station.land", "station.plat"],
        ["pipeline", "offshore", "offshore-regime"],
    ),

    # 4. Key Streams (5 streams along Drax -> Camblesforth -> Barmston -> Endurance)
    (
        "entity.created", "stream.s01_drax_out", "stream",
        "Stream 1 — Feed Outlet from Drax",
        {
            "stream_no": "1",
            "station": "station.drax",
            "pressure_barg": 104.7,
            "temp_c": 20.0,
            "mass_flow_kgh": 305374,
            "density_kgm3": 859,
            "co2_mol_pct": 99.7,
            "_provenance": {
                "all_fields": sourced([{"k": "K23", "p": 22, "ref": "Table 2.14, Stream 1"}]),
            },
        },
        "Seed Stream 1 (Drax feed outlet) from K23 Table 2.14",
        [ev_doc("K23", 22, "Table 2.14, Stream 1")],
        ["station.drax"],
        ["stream", "capture"],
    ),
    (
        "entity.created", "stream.s03_camb_combined", "stream",
        "Stream 3 — Camblesforth Combined Feed",
        {
            "stream_no": "3",
            "station": "station.camb",
            "pressure_barg": 103.0,
            "temp_c": 18.8,
            "mass_flow_kgh": 305374,
            "density_kgm3": 865,
            "co2_mol_pct": 99.7,
            "_provenance": {
                "all_fields": sourced([{"k": "K23", "p": 22, "ref": "Table 2.14, Stream 3"}]),
            },
        },
        "Seed Stream 3 (Camblesforth combined feed) from K23 Table 2.14",
        [ev_doc("K23", 22, "Table 2.14, Stream 3")],
        ["station.camb"],
        ["stream", "transport"],
    ),
    (
        "entity.created", "stream.s11_barm_suction", "stream",
        "Stream 11 — Barmston CO2 Pump Suction",
        {
            "stream_no": "11",
            "station": "station.barm",
            "pressure_barg": 101.4,
            "temp_c": 5.4,
            "mass_flow_kgh": 305374,
            "density_kgm3": 945,
            "co2_mol_pct": 99.7,
            "_provenance": {
                "all_fields": sourced([{"k": "K23", "p": 22, "ref": "Table 2.14, Stream 11"}]),
            },
        },
        "Seed Stream 11 (Barmston pump suction) from K23 Table 2.14",
        [ev_doc("K23", 22, "Table 2.14, Stream 11")],
        ["station.barm"],
        ["stream", "transport"],
    ),
    (
        "entity.created", "stream.s12_barm_discharge", "stream",
        "Stream 12 — Barmston CO2 Pump Discharge (Initial Free-Flow)",
        {
            "stream_no": "12",
            "station": "station.barm",
            "pressure_barg": 101.4,
            "temp_c": 5.4,
            "mass_flow_kgh": 305374,
            "density_kgm3": 945,
            "co2_mol_pct": 99.7,
            "operating_note": "Booster pumps not expected to run in first 5 years; OPP pressure is enough (K23 Note 3, K34).",
            "_provenance": {
                "all_fields": sourced([{"k": "K23", "p": 22, "ref": "Table 2.14, Stream 12 & Note 3"}]),
            },
        },
        "Seed Stream 12 (Barmston pump discharge) from K23 Table 2.14",
        [ev_doc("K23", 22, "Table 2.14, Stream 12")],
        ["station.barm"],
        ["stream", "transport"],
    ),
    (
        "entity.created", "stream.s14_endurance_rx", "stream",
        "Stream 14 — Offshore Reception at Endurance",
        {
            "stream_no": "14",
            "station": "station.plat",
            "pressure_barg": 98.9,
            "temp_c": 3.6,
            "mass_flow_kgh": 305374,
            "density_kgm3": 953,
            "co2_mol_pct": 99.7,
            "_provenance": {
                "all_fields": sourced([{"k": "K23", "p": 22, "ref": "Table 2.14, Stream 14"}]),
            },
        },
        "Seed Stream 14 (Endurance offshore reception) from K23 Table 2.14",
        [ev_doc("K23", 22, "Table 2.14, Stream 14")],
        ["station.plat"],
        ["stream", "storage"],
    ),

    # 5. Equipment (7 key packages)
    (
        "entity.created", "equipment.barm_pumps_pu33001", "equipment",
        "Barmston CO2 Booster Pumps (04-PU33001A/B/C & Future 04-PU33002)",
        {
            "tag": "04-PU33001A/B/C-D150",
            "site": "station.barm",
            "qty_initial": 3,
            "flow_per_pump_kgh": 277234,
            "capacity_per_pump_mtpa": 2.43,
            "rated_head_m": 1182,
            "absorbed_power_kw": 1200,
            "op_pressure_range_barg": "100.6 to 178.2",
            "design_pressure_barg": 281.5,
            "design_temp_c": "-46 / 50",
            "duty_split_basis": "conflicted",
            "pump_efficiency_pct": None,
            "_provenance": {
                "flow_per_pump_kgh": sourced([{"k": "K24", "p": 22, "ref": "Table 2.15"}]),
                "rated_head_m": sourced([{"k": "K24", "p": 22, "ref": "Table 2.15"}]),
                "absorbed_power_kw": sourced([{"k": "K24", "p": 22, "ref": "Table 2.15"}]),
                "design_pressure_barg": sourced([{"k": "K24", "p": 22, "ref": "Table 2.15"}], "Pump casing/discharge already rated 281.5 barg (2500#)"),
                "duty_split_basis": conflicted([
                    {"value": "8x2.43_MTPA", "src": [{"k": "K29", "p": 21}]},
                    {"value": "3x50pct_3x20pct_2x14.3pct", "src": [{"k": "K31", "p": 31}, {"k": "K31", "p": 32}, {"k": "K31", "p": 38}]},
                ], "conflict.wr28_barmston_pump_split"),
                "pump_efficiency_pct": missing("Not published independently in KKDs; wrc.json back-calculates 74.4% from m*g*H/1200 kW"),
            },
        },
        "Seed Barmston booster pump package with WR-28 duty split conflict and missing efficiency",
        [ev_doc("K24", 22, "Table 2.15"), ev_doc("K29", 21), ev_doc("K31", 31)],
        ["station.barm"],
        ["equipment", "transport"],
    ),
    (
        "entity.created", "equipment.barm_hipps_aa34001", "equipment",
        "Barmston HIPPS Package (10-AA34001-A/B-D150)",
        {
            "tag": "10-AA34001-A/B-D150",
            "site": "station.barm",
            "qty": 2,
            "function": "Protects the offshore pipeline. Pump discharge piping up to boundary valve is rated 2500#.",
            "protected_pipeline_design_pressure_barg": 182,
            "_provenance": {
                "function": sourced([{"k": "K24", "p": 22, "ref": "Table 2.15"}, {"k": "K29", "p": 22}]),
                "protected_pipeline_design_pressure_barg": conflicted([
                    {"value": 182, "src": [{"k": "K29", "p": 22}]},
                    {"value": 235, "src": [{"k": "K05", "p": 30, "ref": "D-19"}]},
                ], "conflict.wr38_d19_propagation"),
            },
        },
        "Seed Barmston HIPPS package protecting offshore pipeline",
        [ev_doc("K24", 22, "Table 2.15"), ev_doc("K29", 22)],
        ["station.barm", "pipeline_section.barm_land"],
        ["equipment", "safety", "hse"],
    ),
    (
        "entity.created", "equipment.barm_metering_aa31001", "equipment",
        "Barmston EU ETS Metering & Analysis Package (10-AA31001-A/B-D150)",
        {
            "tag": "10-AA31001-A/B-D150",
            "site": "station.barm",
            "qty": 1,
            "capacity_mtpa": 17.0,
            "design_pressure_barg": 281.5,
            "eu_ets_regulation": "Article 49, Regulation 601/2012",
            "_provenance": {
                "capacity_mtpa": sourced([{"k": "K24", "p": 22, "ref": "Table 2.15"}]),
                "design_pressure_barg": sourced([{"k": "K24", "p": 22, "ref": "Table 2.15"}]),
                "eu_ets_regulation": sourced([{"k": "K05", "p": 32, "ref": "D-22"}]),
            },
        },
        "Seed Barmston EU ETS metering package (already rated 281.5 barg)",
        [ev_doc("K24", 22, "Table 2.15"), ev_doc("K05", 32, "D-22")],
        ["station.barm"],
        ["equipment", "transport"],
    ),
    (
        "entity.created", "equipment.endurance_filters_fil32003", "equipment",
        "Endurance Platform CO2 Fine Filters (03-FIL32003-A/B/C-D200)",
        {
            "tag": "03-FIL32003-A/B/C-D200",
            "site": "station.plat",
            "qty": 3,
            "flow_kgh": 650685,
            "capacity_mtpa": 5.7,
            "op_pressure_range_barg": "98 to 128",
            "design_pressure_barg": 200,
            "design_temp_c": "-46 / 50",
            "_provenance": {
                "flow_kgh": sourced([{"k": "K24", "p": 23, "ref": "Table 2.16"}]),
                "design_pressure_barg": conflicted([
                    {"value": 200, "src": [{"k": "K24", "p": 23, "ref": "Table 2.16"}, {"k": "K36", "p": 24, "ref": "Cellar deck equipment list"}]},
                    {"value": 235, "src": [{"k": "K05", "p": 30, "ref": "D-19"}], "note": "Platform reception facilities uprated to 235 barg"},
                ], "conflict.wr38_d19_propagation"),
            },
        },
        "Seed Endurance platform reception fine filters (still at legacy 200 barg vs D-19 235 barg)",
        [ev_doc("K24", 23, "Table 2.16"), ev_doc("K36", 24, "Cellar deck equipment list"), ev_doc("K05", 30, "D-19")],
        ["station.plat"],
        ["equipment", "storage", "offshore-regime"],
    ),
    (
        "entity.created", "equipment.endurance_future_boosters_ex33002", "equipment",
        "Endurance Future Offshore Booster Pump Scope (03-EX33002 / 10-AA34002)",
        {
            "tags": ["03-EX33002-D200", "10-AA34002-A/B-D200"],
            "site": "station.plat",
            "scope_status": "in_legacy_kkds_conflicted_with_d19",
            "cooler_duty_kw": 3820,
            "design_pressure_barg": 281.5,
            "_provenance": {
                "scope_status": conflicted([
                    {"value": "eliminated", "src": [{"k": "K05", "p": 30, "ref": "D-19"}], "note": "Replaced by 235 barg pipeline uprating; saves ~GBP 125M future capex"},
                    {"value": "retained_future", "src": [{"k": "K24", "p": 23, "ref": "Table 2.16"}, {"k": "K30", "p": 19}, {"k": "K37", "p": 42}]},
                ], "conflict.wr38_d19_propagation"),
                "cooler_duty_kw": sourced([{"k": "K24", "p": 23, "ref": "Table 2.16"}]),
            },
        },
        "Seed legacy offshore future booster scope conflicting with D-19",
        [ev_doc("K24", 23, "Table 2.16"), ev_doc("K05", 30, "D-19")],
        ["station.plat"],
        ["equipment", "storage"],
    ),
    (
        "entity.created", "equipment.endurance_wellheads", "equipment",
        "Endurance Platform Wellheads & Injection Tubing (26-AA10001 to 10006)",
        {
            "tag": "26-AA10001 to 10006-D200",
            "site": "station.plat",
            "platform_slots": 6,
            "active_injector_wells": 2,
            "tubing_od_in": 5.5,
            "injection_range_mtpa": "0.58 to 2.68",
            "_provenance": {
                "platform_slots": sourced([{"k": "K36", "p": 24, "ref": "Cellar deck equipment list"}, {"k": "K39", "p": 12}, {"k": "K44", "p": 6}]),
                "active_injector_wells": conflicted([
                    {"value": 2, "src": [{"k": "K37", "p": 13}], "note": "Two-well aim; RAM gave only 86% availability"},
                    {"value": 3, "src": [{"k": "K05", "p": 33, "ref": "D-23"}, {"k": "K39", "p": 12}, {"k": "K44", "p": 6}], "note": "Three wells give 99.2% availability"},
                ], "conflict.wr51_well_count"),
                "tubing_od_in": sourced([{"k": "K05", "p": 33, "ref": "D-23"}]),
            },
        },
        "Seed Endurance wellhead package with WR-51 2-well vs 3-well conflict",
        [ev_doc("K36", 24), ev_doc("K37", 13), ev_doc("K05", 33, "D-23")],
        ["station.plat"],
        ["equipment", "storage"],
    ),
    (
        "entity.created", "equipment.opp_lox_storage", "equipment",
        "OPP Back-up LOX Storage & COMAH Classification",
        {
            "site": "station.drax",
            "backup_lox_tanks_before": "4 x 300 m3 (>1000 t)",
            "backup_lox_tanks_after": "1 x 300 m3",
            "comah_tier": "conflicted",
            "_provenance": {
                "backup_lox_tanks_after": sourced([{"k": "K05", "p": 9, "ref": "D-01"}, {"k": "K05", "p": 10, "ref": "D-01"}]),
                "comah_tier": conflicted([
                    {"value": "lower_tier", "src": [{"k": "K12", "p": 22}, {"k": "K05", "p": 10, "ref": "D-01"}], "note": "After cutting LOX back-up to 1x300 m3"},
                    {"value": "upper_tier", "src": [{"k": "K12", "p": 27}, {"k": "K12", "p": 43}], "note": "K03 basis & K12 ALARP imply upper tier prior to LOX cut"},
                ], "conflict.wr54_comah_tier"),
            },
        },
        "Seed OPP LOX storage and COMAH tier conflict (WR-54 / D-01)",
        [ev_doc("K05", 9, "D-01"), ev_doc("K12", 22), ev_doc("K12", 27)],
        ["station.drax"],
        ["equipment", "capture", "hse"],
    ),

    # 6. FEED Decisions (6 published K05 decisions)
    (
        "decision.recorded", "decision.d19_235barg_uprating", "decision",
        "D-19: Offshore Booster Pumps Replaced by 235 barg Uprating",
        {
            "decision_id": "D-19",
            "owner": "NGC",
            "area": "Transport",
            "design_pressure_before_barg": 182,
            "design_pressure_after_barg": 235,
            "booster_trigger_flow_mtpa": ">10",
            "initial_capex_saving_gbp_m": 2.5,
            "future_capex_saving_gbp_m": 125.0,
            "summary": "Design pressure of pipeline leaving Barmston, offshore pipeline, and platform reception facilities rises from 182 barg to 235 barg, removing offshore booster pumps.",
            "_provenance": {"all_fields": sourced([{"k": "K05", "p": 30}, {"k": "K01", "p": 28}, {"k": "K02", "p": 55}])},
        },
        "Record published FEED Decision D-19 from K05 p.30",
        [ev_doc("K05", 30, "D-19"), ev_doc("K01", 28), ev_doc("K02", 55)],
        [],
        ["decision", "d19"],
    ),
    (
        "decision.recorded", "decision.d23_three_wells", "decision",
        "D-23: Three Injection Wells with 5.5 in OD Tubing",
        {
            "decision_id": "D-23",
            "owner": "NGC",
            "area": "Storage",
            "wells": 3,
            "tubing_od_in": 5.5,
            "availability_2_wells_pct": 86.0,
            "availability_3_wells_pct": 99.2,
            "availability_4_wells_pct": 99.9,
            "summary": "Store uses three wells, all 5.5 in OD tubing, no downhole choking; two-phase flow accepted.",
            "_provenance": {"all_fields": sourced([{"k": "K05", "p": 33}])},
        },
        "Record published FEED Decision D-23 from K05 p.33",
        [ev_doc("K05", 33, "D-23")],
        [],
        ["decision", "d23"],
    ),
    (
        "decision.recorded", "decision.d01_lox_reduction", "decision",
        "D-01: Liquid Oxygen Back-up Volume Reduced",
        {
            "decision_id": "D-01",
            "owner": "CPL",
            "area": "OPP",
            "tanks_before": "4 x 300 m3",
            "tanks_after": "1 x 300 m3",
            "target_comah_tier": "lower_tier",
            "summary": "Back-up LOX storage cut from four to one 300 m3 tank to ramp boiler 100%->50% and drop OPP to lower-tier COMAH.",
            "_provenance": {"all_fields": sourced([{"k": "K05", "p": 9}, {"k": "K05", "p": 10}])},
        },
        "Record published FEED Decision D-01 from K05 p.9-10",
        [ev_doc("K05", 9, "D-01"), ev_doc("K05", 10, "D-01")],
        [],
        ["decision", "d01"],
    ),
    (
        "decision.recorded", "decision.d11_co2_delivery_temp", "decision",
        "D-11: CO2 Delivery Temperature Kept at 20 °C",
        {
            "decision_id": "D-11",
            "owner": "Both",
            "area": "Full chain",
            "max_delivery_temp_c": 20.0,
            "_provenance": {"all_fields": sourced([{"k": "K05", "p": 22}, {"k": "K05", "p": 23}])},
        },
        "Record published FEED Decision D-11 from K05 p.22-23",
        [ev_doc("K05", 22, "D-11")],
        [],
        ["decision", "d11"],
    ),
    (
        "decision.recorded", "decision.d18_colder_flanges", "decision",
        "D-18: Colder Flange (-55 °C) and L7 Bolt (-101 °C) Design Temperatures",
        {
            "decision_id": "D-18",
            "owner": "NGC",
            "area": "Transport",
            "flange_min_design_temp_c": -55.0,
            "bolt_grade": "L7",
            "bolt_min_design_temp_c": -101.0,
            "_provenance": {"all_fields": sourced([{"k": "K05", "p": 29}])},
        },
        "Record published FEED Decision D-18 from K05 p.29",
        [ev_doc("K05", 29, "D-18")],
        [],
        ["decision", "d18"],
    ),
    (
        "decision.recorded", "decision.d22_eu_ets_metering", "decision",
        "D-22: EU ETS Storage Metering Located at Barmston",
        {
            "decision_id": "D-22",
            "owner": "NGC",
            "area": "Transport",
            "metering_station": "station.barm",
            "regulation": "Article 49, Regulation 601/2012",
            "_provenance": {"all_fields": sourced([{"k": "K05", "p": 32}, {"k": "K05", "p": 33}])},
        },
        "Record published FEED Decision D-22 from K05 p.32-33",
        [ev_doc("K05", 32, "D-22")],
        ["station.barm", "equipment.barm_metering_aa31001"],
        ["decision", "d22"],
    ),

    # 7. Conflict Records (7 WR items)
    (
        "entity.created", "conflict.wr38_d19_propagation", "conflict",
        "WR-38: Decision D-19 (235 barg uprating) not propagated to downstream KKDs",
        {
            "wr_id": "WR-38",
            "severity": "medium",
            "resolution_status": "open",
            "summary": "K05 D-19 (with K01, K02) replaces offshore booster pumps with 235 barg uprating, but K29/K30/K31/K33/K34/K37/K12/K38/K39/K41 still show 182 barg operating / 200 barg design and offshore boosters.",
            "affected_entities": [
                "pipeline_section.barm_land",
                "pipeline_section.land_plat",
                "equipment.barm_hipps_aa34001",
                "equipment.endurance_filters_fil32003",
                "equipment.endurance_future_boosters_ex33002",
                "station.plat",
            ],
            "competing_sources": [
                {"claim": "235 barg design, no offshore boosters", "src": [{"k": "K05", "p": 30}, {"k": "K01", "p": 28}, {"k": "K02", "p": 55}]},
                {"claim": "182 barg op / 200 barg design with offshore boosters", "src": [{"k": "K29", "p": 28}, {"k": "K30", "p": 19}, {"k": "K31", "p": 51}, {"k": "K37", "p": 42}, {"k": "K38", "p": 117}, {"k": "K39", "p": 47}, {"k": "K41", "p": 14}]},
            ],
        },
        "Seed WR-38 document conflict record",
        [ev_doc("K05", 30, "D-19"), ev_doc("K29", 28), ev_doc("K37", 42), ev_doc("K41", 14)],
        ["decision.d19_235barg_uprating", "pipeline_section.barm_land", "pipeline_section.land_plat", "equipment.endurance_filters_fil32003"],
        ["conflict", "wr-38"],
    ),
    (
        "entity.created", "conflict.wr17_maop", "conflict",
        "WR-17: K43 quotes different pipeline MAOPs (150/200 vs 135/182)",
        {
            "wr_id": "WR-17",
            "severity": "medium",
            "resolution_status": "open",
            "summary": "K43 gives 150 barg onshore and 200 barg offshore; K02, K29, and DCO confirm 135 barg onshore; offshore pre-D-19 was 182 barg op / 200 barg design (K41).",
            "affected_entities": ["pipeline_section.camb_barm", "pipeline_section.land_plat", "kpi.white_rose_feed"],
            "competing_sources": [
                {"claim": "150 barg onshore / 200 barg offshore", "src": [{"k": "K43", "p": 9}]},
                {"claim": "135 barg onshore / 182 barg offshore (200 design in K41)", "src": [{"k": "K02", "p": 53}, {"k": "K29", "p": 22}, {"k": "PL-ExA", "p": 75}, {"k": "K41", "p": 14}]},
            ],
        },
        "Seed WR-17 MAOP conflict record",
        [ev_doc("K43", 9), ev_doc("K02", 53), ev_doc("K29", 22), ev_doc("PL-ExA", 75)],
        ["pipeline_section.camb_barm", "pipeline_section.land_plat"],
        ["conflict", "wr-17"],
    ),
    (
        "entity.created", "conflict.wr02_wr50_trunk_length", "conflict",
        "WR-2 / WR-50: Camblesforth to Barmston trunk length differs (69 vs 67 vs 68 vs 60 km)",
        {
            "wr_id": "WR-2/WR-50",
            "severity": "low",
            "resolution_status": "open",
            "summary": "K29/K01 give ~69 km, K35 gives ~67 km, DCO papers give ~68 km (chainages 66-67.5 km), K43/K44 give ~60 km.",
            "affected_entities": ["pipeline_section.camb_barm", "kpi.white_rose_feed"],
            "competing_sources": [
                {"claim": "~69 km", "src": [{"k": "K29", "p": 24}, {"k": "K01", "p": 105}]},
                {"claim": "~67 km", "src": [{"k": "K35", "p": 9}]},
                {"claim": "~66-68 km", "src": [{"k": "PL-ExA", "p": 75}, {"k": "PL-DL", "p": 2}, {"k": "PL-DCO", "p": 47}]},
                {"claim": "~60 km", "src": [{"k": "K43", "p": 9}, {"k": "K44", "p": 5}]},
            ],
        },
        "Seed WR-2 and WR-50 trunk length conflict record",
        [ev_doc("K29", 24), ev_doc("K35", 9), ev_doc("K43", 9), ev_doc("PL-DCO", 47)],
        ["pipeline_section.camb_barm"],
        ["conflict", "wr-2", "wr-50"],
    ),
    (
        "entity.created", "conflict.wr28_barmston_pump_split", "conflict",
        "WR-28: Barmston booster pump duty split differs across K29 and K31 P&IDs",
        {
            "wr_id": "WR-28",
            "severity": "medium",
            "resolution_status": "open",
            "summary": "K29 says 8 pumps at 2.43 MTPA each; K31 P&ID data boxes say 3x50%, 3x20%, and 2x14.3%.",
            "affected_entities": ["equipment.barm_pumps_pu33001"],
            "competing_sources": [
                {"claim": "8 pumps at 2.43 MTPA each", "src": [{"k": "K29", "p": 21}]},
                {"claim": "3x50%, 3x20%, 2x14.3%", "src": [{"k": "K31", "p": 31}, {"k": "K31", "p": 32}, {"k": "K31", "p": 38}]},
            ],
        },
        "Seed WR-28 Barmston pump duty split conflict record",
        [ev_doc("K29", 21), ev_doc("K31", 31)],
        ["equipment.barm_pumps_pu33001"],
        ["conflict", "wr-28"],
    ),
    (
        "entity.created", "conflict.wr27_offshore_venting", "conflict",
        "WR-27: Offshore venting and blowdown philosophy differs (K37 vs K03 vs K34)",
        {
            "wr_id": "WR-27",
            "severity": "medium",
            "resolution_status": "open",
            "summary": "K37 has one vent for topsides & both pipelines (~15 days blowdown); K03 expects separate systems; K34 assumes no single-point venting (23.6 days).",
            "affected_entities": ["station.plat"],
            "competing_sources": [
                {"claim": "Single vent for topsides & pipelines, ~15 days", "src": [{"k": "K37", "p": 40}]},
                {"claim": "Separate systems", "src": [{"k": "K03", "p": 32}]},
                {"claim": "No single-point venting, 23.6 days", "src": [{"k": "K34", "p": 95}]},
            ],
        },
        "Seed WR-27 offshore venting conflict record",
        [ev_doc("K37", 40), ev_doc("K03", 32), ev_doc("K34", 95)],
        ["station.plat"],
        ["conflict", "wr-27"],
    ),
    (
        "entity.created", "conflict.wr51_well_count", "conflict",
        "WR-51: Two-well aim in K37 vs three wells chosen in K05 D-23",
        {
            "wr_id": "WR-51",
            "severity": "medium",
            "resolution_status": "open",
            "summary": "K37 aimed for 2 wells; K05 D-23 RAM study chose 3 wells (99.2% availability vs 86%); K39 and K44 confirm 3 injectors on 6-slot platform.",
            "affected_entities": ["equipment.endurance_wellheads", "station.plat"],
            "competing_sources": [
                {"claim": "2-well design aim (86% availability)", "src": [{"k": "K37", "p": 13}]},
                {"claim": "3 injectors on 6-slot platform (99.2% availability)", "src": [{"k": "K05", "p": 33, "ref": "D-23"}, {"k": "K39", "p": 12}, {"k": "K44", "p": 6}]},
            ],
        },
        "Seed WR-51 well count conflict record",
        [ev_doc("K37", 13), ev_doc("K05", 33, "D-23"), ev_doc("K39", 12), ev_doc("K44", 6)],
        ["equipment.endurance_wellheads", "decision.d23_three_wells"],
        ["conflict", "wr-51"],
    ),
    (
        "entity.created", "conflict.wr54_comah_tier", "conflict",
        "WR-54: OPP COMAH tier stated differently across K12, K03, and K05 D-01",
        {
            "wr_id": "WR-54",
            "severity": "medium",
            "resolution_status": "open",
            "summary": "K12 p.22 says lower tier, K12 p.27/43 ALARP and K03 basis imply upper tier prior to LOX cut; K05 D-01 says OPP drops to lower tier only after cutting LOX back-up from 4 to 1 tank.",
            "affected_entities": ["equipment.opp_lox_storage"],
            "competing_sources": [
                {"claim": "Lower tier (conditional on D-01 LOX reduction)", "src": [{"k": "K12", "p": 22}, {"k": "K05", "p": 10, "ref": "D-01"}]},
                {"claim": "Upper tier (pre-LOX-cut basis)", "src": [{"k": "K12", "p": 27}, {"k": "K12", "p": 43}]},
            ],
        },
        "Seed WR-54 COMAH tier conflict record",
        [ev_doc("K12", 22), ev_doc("K12", 27), ev_doc("K05", 10, "D-01")],
        ["equipment.opp_lox_storage", "decision.d01_lox_reduction"],
        ["conflict", "wr-54"],
    ),

    # 8. Hard Requirements
    (
        "requirement.defined", "requirement.co2_entry_purity", "requirement",
        "Pipeline Entry CO2 Purity >= 96 mol%",
        {
            "target": ["stream.s01_drax_out", "stream.s03_camb_combined", "stream.s11_barm_suction", "stream.s12_barm_discharge", "stream.s14_endurance_rx"],
            "layer": "regulatory",
            "constraints": [
                {"field": "co2_mol_pct", "op": ">=", "value": 96.0, "message": "CO2 purity must be >= 96 mol% at pipeline entry (K23 Table 2.14 Note 2)"}
            ],
        },
        "Encode hard CO2 purity floor >= 96 mol% from K23 Table 2.14 Note 2",
        [ev_doc("K23", 22, "Table 2.14, Note 2")],
        [],
        ["requirement", "purity"],
    ),
    (
        "requirement.defined", "requirement.ts_design_flow", "requirement",
        "T&S Design Mass Flow == 305,374 kg/h",
        {
            "target": ["stream.s01_drax_out", "stream.s03_camb_combined", "stream.s11_barm_suction", "stream.s12_barm_discharge", "stream.s14_endurance_rx"],
            "layer": "policy",
            "constraints": [
                {"field": "mass_flow_kgh", "op": "==", "value": 305374, "message": "T&S design flow must equal 305,374 kg/h (K02 p.22 / K23 Table 2.14 Note 1)"}
            ],
        },
        "Encode T&S design mass flow policy constraint from K02 p.22 & K23 Table 2.14",
        [ev_doc("K02", 22), ev_doc("K23", 22, "Table 2.14, Note 1")],
        [],
        ["requirement", "flow"],
    ),
    (
        "requirement.defined", "requirement.onshore_maop", "requirement",
        "Onshore Pipeline MAOP <= 135 barg (PD 8010-1 / DCO)",
        {
            "target": ["pipeline_section.drax_camb", "pipeline_section.camb_barm"],
            "layer": "regulatory",
            "constraints": [
                {"field": "maop_barg", "op": "<=", "value": 135, "message": "Onshore pipeline MAOP must not exceed 135 barg (PD 8010-1, K29 Table 4.12, PL-ExA p.75)"}
            ],
        },
        "Encode regulatory onshore MAOP floor <= 135 barg",
        [ev_doc("K29", 24, "Table 4.12"), ev_doc("PL-ExA", 75)],
        ["pipeline_section.drax_camb", "pipeline_section.camb_barm"],
        ["requirement", "maop"],
    ),
    (
        "requirement.defined", "requirement.offshore_pressure_regime", "requirement",
        "Consistent Offshore Pressure Regime (D-19: 235 barg across Barmston->Endurance)",
        {
            "target": ["pipeline_section.barm_land", "pipeline_section.land_plat", "equipment.endurance_filters_fil32003"],
            "layer": "policy",
            "v1_3_limitation_note": "v1.3.0 predicates cannot express cross-entity equality (entityA.design_pressure_barg == entityB.design_pressure_barg); hardcoded to D-19 literal 235 barg.",
            "constraints": [
                {"field": "design_pressure_barg", "op": "==", "value": 235, "message": "Offshore pressure regime must match D-19 235 barg across Barmston->Landfall, Landfall->Endurance, and Platform Reception"}
            ],
        },
        "Encode D-19 consistent offshore pressure regime requirement (exposing live WR-38 violations at seed)",
        [ev_doc("K05", 30, "D-19"), ev_doc("K01", 28), ev_doc("K02", 55)],
        ["decision.d19_235barg_uprating", "conflict.wr38_d19_propagation"],
        ["requirement", "d19", "pressure"],
    ),
    (
        "requirement.defined", "requirement.assumed_provenance_policy", "requirement",
        "Provenance Policy: Every Agent-Added Value Must Carry 'assumed' Tag + Rationale",
        {
            "target": ["pipeline_section.camb_barm", "equipment.barm_pumps_pu33001"],
            "layer": "owner",
            "policy_statement": "Every agent-added parameter not sourced from a KKD must carry _provenance.<field>.status == 'assumed' and a non-empty rationale; sourced values must never be overwritten without a decision record.",
            "v1_3_limitation_note": "v1.3.0 constraints cannot enforce universal field-level provenance rules across arbitrary new fields (no wildcard targets, no forall/exists/non-empty-string operators, no native field-level provenance schema). Documented as declarative owner-layer policy.",
            "constraints": [],
        },
        "Document provenance & assumption tagging policy (and v1.3.0 predicate limitation)",
        [{"kind": "statement", "ref": "White Rose CCS Testbed Provenance Governance", "confidence": "verified_source"}],
        [],
        ["requirement", "provenance"],
    ),
]

ok_count = 0
fail_count = 0
ordered = [r for r in items if r[1] != 'kpi.white_rose_feed' and r[0] != 'requirement.defined'] + [r for r in items if r[1] == 'kpi.white_rose_feed'] + [r for r in items if r[0] == 'requirement.defined' and r[1] != 'requirement.offshore_pressure_regime'] + [r for r in items if r[1] == 'requirement.offshore_pressure_regime']
for row in ordered:
    ev_type, subject, kind, title, data, rationale, evidence, refs, tags = row
    ok, out = propose(ev_type, subject, title, data, rationale, evidence, kind=kind, refs=refs, tags=tags)
    if ok:
        ok_count += 1
    else:
        fail_count += 1

print(f"SEED COMPLETE: ok={ok_count}, fail={fail_count}")
