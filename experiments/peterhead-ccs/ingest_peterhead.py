#!/usr/bin/env python3
"""Cold-start governed ingestion of Shell Peterhead CCS (20 PDFs, 1,888 pages) into agent-SoT."""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path("/workspace/agent-sot-wt-peterhead")
STORE = REPO / "experiments/peterhead-ccs/store"
MANIFEST_PATH = Path("/workspace/peterhead-eval-pdfs/manifest.json")
COVERAGE_SCAN = Path("/tmp/peterhead-txt/coverage_scan.json")

FRICTION_EVENTS = []


def sot(args, check=True, label=""):
    cmd = [sys.executable, str(REPO / "sot.py"), "--root", str(STORE), *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(REPO))
    if proc.returncode != 0:
        msg = f"FAILED ({label or ' '.join(args[:3])}): rc={proc.returncode}\n  CMD: sot.py {' '.join(args[:6])} ...\n  STDERR: {proc.stderr.strip()[:500]}\n  STDOUT: {proc.stdout.strip()[:500]}"
        FRICTION_EVENTS.append(msg)
        print(msg, file=sys.stderr)
        if check:
            raise RuntimeError(msg)
    return proc


def main():
    # 0. Clean re-init of store
    sot([
        "init", str(STORE),
        "--name", "peterhead-ccs",
        "--title", "Peterhead CCS Project (Shell / Goldeneye) Engineering Source of Truth",
        "--domain", "ccs-engineering",
        "--role", "admin", "--actor", "ingest.lead", "--force", "--json"
    ], label="init")

    # 1. Define missing engineering units (um/micron for particulates, Mt for storage mass)
    sot([
        "define-unit", "um", "--dimension", "length", "--scale", "1e-6", "--si-unit", "m",
        "--aliases", "micron,microns", "--role", "admin", "--actor", "ingest.lead",
        "--rationale", "Register micrometre (um/micron) for CO2 particulate size limit (<5 micron, P01 p.47)"
    ], label="define-unit um")
    sot([
        "define-unit", "Mt", "--dimension", "mass", "--scale", "1e9", "--si-unit", "kg",
        "--aliases", "Mt_CO2,megatonne", "--role", "admin", "--actor", "ingest.lead",
        "--rationale", "Register megatonne (Mt) for cumulative CO2 storage capacity (15 Mt / >30 Mt, P15 p.9)"
    ], label="define-unit Mt")

    # 2. Ingest all 20 source documents + per-page artifact coverage (1,888 pages)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    cov_scan = json.loads(COVERAGE_SCAN.read_text(encoding="utf-8"))

    # Map key pages to linked entities for traceability
    linked_map = {
        "P01": {5: ["system.power_plant", "system.capture_plant", "system.compression_conditioning"],
                6: ["system.power_plant", "system.compression_conditioning"],
                18: ["system.offshore_pipeline"],
                29: ["if.pipeline_goldeneye_platform", "if.platform_wells_xmas_trees", "if.st_fergus_methanol"],
                46: ["spec.co2_export", "system.power_plant"],
                47: ["spec.co2_export", "requirement.co2_export_spec"]},
        "P02": {13: ["system.compression_conditioning"], 82: ["spec.co2_export", "hold.o2_reactor_5ppmv_impact"],
                122: ["system.offshore_pipeline", "ra.riser_spool_rerating"], 127: ["system.offshore_pipeline"],
                132: ["system.goldeneye_platform", "system.relief_vent"], 146: ["spec.co2_export"]},
        "P04": {217: ["hold.wwtp_effluent_streams"]},
        "P07": {7: ["system.relief_vent", "ra.co2_flare_system"]},
        "P08": {22: ["decision.d04_gt13_upgrade", "decision.d06_wwtp_simplified", "decision.o2_spec_relaxation_5ppmv"],
                29: ["spec.co2_export", "system.compression_conditioning"],
                30: ["spec.co2_export", "hold.aldehydes_tcm_impact"],
                79: ["system.power_plant", "system.capture_plant"], 80: ["system.offshore_pipeline", "system.goldeneye_platform"],
                107: ["system.om_economics"]},
        "P09": {6: ["decision.d01_contracting_epc", "ra.boo_contracting", "ra.single_full_chain_epc"],
                7: ["decision.d02_design_life_15yr", "decision.d03_four_wells_worked_over", "ra.ten_year_design_life", "ra.five_injection_wells"],
                9: ["decision.d06_wwtp_simplified", "ra.wwtp_onsite_acid_wash"],
                10: ["decision.d07_hdd_landfall", "decision.d08_defer_pigging", "ra.open_cut_landfall_primary"],
                11: ["decision.d09_methanol_st_fergus", "ra.methanol_from_peterhead", "ra.early_feed_intelligent_pigging"],
                19: ["decision.d04_gt13_upgrade", "decision.d05_absorber_aux_boiler"],
                20: ["decision.d10_w2w_vessel"]},
        "P10": {28: ["hold.co2_intervention_rig_qualification"], 29: ["hold.solvent_reach_registration"]},
        "P12": {17: ["spec.co2_export"]},
        "P13": {8: ["system.offshore_wells"], 13: ["system.offshore_wells"], 23: ["system.goldeneye_storage"], 24: ["spec.co2_export"]},
        "P15": {9: ["system.goldeneye_storage", "requirement.storage_capacity"], 12: ["system.goldeneye_storage"], 88: ["spec.co2_export"]},
        "P16": {29: ["system.om_economics", "hold.platform_diesel_spof"]},
        "P17": {22: ["system.metering_allocation"], 26: ["hold.cfd_eu_ets_metering_uncertainty"], 33: ["requirement.eu_ets_metering"]},
        "P19": {5: ["ra.st_fergus_compression_vapour"], 6: ["ra.onshore_dense_phase_pipeline"], 9: ["decision.site_selection_peterhead"]},
        "P20": {11: ["system.offshore_wells", "decision.well_completion_single_tapered"],
                114: ["ra.well_insert_string"], 115: ["ra.well_dual_completion"],
                116: ["ra.well_concentric_completion"], 117: ["ra.well_downhole_choke"]}
    }

    for doc in manifest["documents"]:
        pid = doc["id"]
        eid = f"doc.{pid.lower()}"
        cs = cov_scan[pid]
        rev = doc.get("cover_revision") or doc.get("index_revision") or "unknown"
        sot([
            "propose", "--type", "entity.created", "--subject", eid, "--kind", "document",
            "--role", "admin", "--actor", "ingest.lead", "--status", "Preliminary",
            "--title", f"{pid}: {doc['title']}",
            "--rationale", f"Register source document {pid} (KKD {doc['kkd']}, Rev {rev}, {cs['page_count']} pages)",
            "--evidence", f"document:{doc['file']}@{rev}",
            "--data", json.dumps({
                "doc_id": pid,
                "kkd": doc["kkd"],
                "file": doc["file"],
                "revision": rev,
                "issue_date": doc.get("issue_date"),
                "page_count": cs["page_count"],
                "text_parsed_pages": cs["text_parsed_count"],
                "image_only_pages_count": cs["image_only_count"],
                "image_only_pages": cs["image_only_pages"],
                "sha256": doc["sha256"],
                "bytes": doc["bytes"],
                "url": doc["url"]
            })
        ], label=f"create {eid}")

        img_set = set(cs["image_only_pages"])
        lmap = linked_map.get(pid, {})
        pages_arr = []
        for pno in range(1, cs["page_count"] + 1):
            if pno in img_set:
                entry = {"page": pno, "state": "unparsed_image_only", "confidence": 0.0,
                         "notes": "No extractable text via poppler pdftotext (scanned drawing/figure)"}
            else:
                entry = {"page": pno, "state": "text_parsed", "confidence": 1.0}
                if pno in lmap:
                    entry["linked_entities"] = lmap[pno]
            pages_arr.append(entry)

        sot([
            "artifact-coverage", "record", eid,
            "--pages-json", json.dumps(pages_arr),
            "--role", "admin", "--actor", "ingest.lead",
            "--rationale", f"Record per-page poppler pdftotext extraction coverage for {pid} ({cs['text_parsed_count']} text_parsed, {cs['image_only_count']} unparsed_image_only)"
        ], label=f"coverage {eid}")

    print("Documents & per-page coverage (1,888 pages) ingested.")

    # 3. Core Engineering Systems & Specifications
    def add_entity(eid, kind, title, data, fp, evidence, rationale, status="Preliminary", refs=None, tags=None):
        payload = {"kind": kind, "title": title, "data": data, "field_provenance": fp}
        if refs:
            payload["refs"] = refs
        if tags:
            payload["tags"] = tags
        cmd = [
            "propose", "--type", "entity.created", "--subject", eid,
            "--role", "admin", "--actor", "ingest.lead", "--status", status,
            "--rationale", rationale,
            "--payload", json.dumps(payload)
        ]
        for ev in evidence:
            cmd.extend(["--evidence", ev])
        sot(cmd, label=f"create {eid}")

    def cited(doc, page, table=None, ref=None):
        s = {"document": doc, "page": page}
        if table:
            s["table"] = table
        if ref:
            s["ref"] = ref
        return {"basis": "cited", "sources": [s]}

    # 3.1 Power Plant (Peterhead CCGT GT13 + ST20)
    add_entity(
        "system.power_plant", "system",
        "Peterhead Power Station Modifications (GT13 CCGT + New ST20)",
        data={
            "gas_turbine_tag": "GT13",
            "gas_turbine_model": "Siemens SGT-4000F (formerly V94.3A, F-Class)",
            "gt13_upgrade_package": "CMF+ and SP7 (approved Oct 2015, PCF D026; not reflected in P18 BDEP App 2)",
            "gross_electrical_power": {"v": 397.4, "unit": "MWe"},
            "net_exported_electrical_power": {"v": 383.5, "unit": "MWe"},
            "parasitic_load_block2": {"v": 6.0, "unit": "MWe"},
            "flue_gas_to_ccp_normal": {"v": 2466, "unit": "t/h"},
            "co2_in_flue_gas_normal": {"v": 145.5, "unit": "t/h"},
            "flue_gas_co2_vol_pct_normal": {"v": 3.82, "unit": "vol%"},
            "lp_steam_to_ccp_normal": {"v": 181, "unit": "t/h"},
            "lp_steam_to_ccp_max": {"v": 219456, "unit": "kg/h"},
            "lp_steam_pressure": {"v": 3.22, "unit": "bara"},
            "lp_steam_temperature": {"v": 141, "unit": "degC"},
            "mp_steam_to_ccp_normal": {"v": 4.8, "unit": "t/h"},
            "exhaust_stack_height": {"v": 170, "unit": "m"},
            "grid_export_voltage": {"v": 275, "unit": "kV"},
            "chain_turndown_pct": {"v": 65, "unit": "%"},
            "owner_operator": "SSE Generation Limited"
        },
        fp={
            "gas_turbine_tag": cited("P01", 16),
            "gas_turbine_model": cited("P01", 16),
            "gt13_upgrade_package": {
                "basis": "cited",
                "sources": [{"document": "P09", "page": 19, "ref": "PCF D026"}, {"document": "P08", "page": 22}],
                "competing": [
                    {"value": "GT13 without CMF+/SP7 upgrade (Engineering FEED baseline)", "source": {"document": "P18", "page": 1}},
                    {"value": "GT13 with CMF+ & SP7 upgrade approved 08-Oct-2015", "source": {"document": "P09", "page": 19}}
                ],
                "rationale": "P08 p.22 explicitly warns that Engineering FEED Appendix 2 (P18) does not reflect the Oct 2015 GT13 CMF+/SP7 upgrade."
            },
            "gross_electrical_power": cited("P01", 5, "Table ES-1"),
            "net_exported_electrical_power": cited("P01", 5, "Table ES-1"),
            "parasitic_load_block2": cited("P01", 5, "Table ES-1"),
            "flue_gas_to_ccp_normal": cited("P01", 6, "Table ES-1"),
            "co2_in_flue_gas_normal": cited("P01", 6, "Table ES-1"),
            "flue_gas_co2_vol_pct_normal": cited("P01", 46, "Table 5-2"),
            "lp_steam_to_ccp_normal": cited("P01", 5, "Table ES-1"),
            "lp_steam_to_ccp_max": cited("P08", 30, "Table 2-5"),
            "lp_steam_pressure": cited("P01", 47, "Table 6-1"),
            "lp_steam_temperature": cited("P01", 47, "Table 6-1"),
            "mp_steam_to_ccp_normal": cited("P01", 5, "Table ES-1"),
            "exhaust_stack_height": cited("P01", 17),
            "grid_export_voltage": cited("P01", 16),
            "chain_turndown_pct": cited("P01", 46, "Table 5-2 Note 1"),
            "owner_operator": cited("P01", 16)
        },
        evidence=["document:P01.pdf#p5-6", "document:P01.pdf#p16-17", "document:P01.pdf#p46-47", "document:P08.pdf#p22"],
        rationale="Ingest Peterhead Power Station GT13/ST20 design basis and flag GT13 upgrade discrepancy vs P18",
        refs=["doc.p01", "doc.p08", "doc.p09", "doc.p18"], tags=["onshore", "power-plant"]
    )

    # 3.2 Carbon Capture Plant (Cansolv DC201 + WWTP)
    add_entity(
        "system.capture_plant", "system",
        "Carbon Capture Plant (Cansolv DC201 Amine + Simplified WWTP)",
        data={
            "technology": "Post-combustion amine absorption (Shell Cansolv DC201 solvent)",
            "parasitic_load": {"v": 16.5, "unit": "MWe"},
            "flue_gas_inlet_pressure_normal": {"v": 1.013, "unit": "bara"},
            "flue_gas_inlet_pressure_max": {"v": 1.040, "unit": "bara"},
            "scr_nox_outlet_target": {"v": 1, "unit": "ppmv"},
            "nh3_pretreatment_design": {"v": 5, "unit": "ppmw"},
            "nh3_pretreatment_expected": {"v": 2, "unit": "ppmw"},
            "produced_co2_target_purity": {"v": 98, "unit": "mol%"},
            "produced_co2_h2o_before_dehyd": {"v": 2, "unit": "mol%"},
            "produced_co2_o2_before_deox": {"v": 20, "unit": "ppmv"},
            "wwtp_acid_wash_disposal": "Simplified bio-treater WWTP + offsite UK incineration of acid wash effluent (late-FEED Decision 6; P02 BDEP still shows complex onsite bio-treater)",
            "wwtp_maintenance_export_flow": {"v": 27.8, "unit": "m3/h"},
            "location": "Peterhead Power Station (adjacent to GT13)"
        },
        fp={
            "technology": cited("P08", 30),
            "parasitic_load": cited("P01", 5, "Table ES-1"),
            "flue_gas_inlet_pressure_normal": cited("P01", 46, "Table 5-2"),
            "flue_gas_inlet_pressure_max": cited("P01", 46, "Table 5-2"),
            "scr_nox_outlet_target": cited("P08", 72),
            "nh3_pretreatment_design": cited("P01", 46, "Table 5-2 Note 2"),
            "nh3_pretreatment_expected": cited("P01", 46, "Table 5-2 Note 2"),
            "produced_co2_target_purity": cited("P02", 158),
            "produced_co2_h2o_before_dehyd": cited("P02", 158),
            "produced_co2_o2_before_deox": cited("P02", 158),
            "wwtp_acid_wash_disposal": {
                "basis": "cited",
                "sources": [{"document": "P09", "page": 9, "ref": "Decision 6"}, {"document": "P08", "page": 22}],
                "competing": [
                    {"value": "Complex on-site bio-treater WWTP treating amine acid wash effluent", "source": {"document": "P02", "page": 104}},
                    {"value": "Simplified WWTP + offsite incineration of acid wash effluent", "source": {"document": "P09", "page": 9}}
                ],
                "rationale": "P09 p.9 explicitly notes late-FEED WWTP simplification is not reflected in P02 (BDEP 11.003)."
            },
            "wwtp_maintenance_export_flow": cited("P02", 104),
            "location": cited("P19", 9)
        },
        evidence=["document:P01.pdf#p5", "document:P01.pdf#p46", "document:P02.pdf#p104", "document:P02.pdf#p158", "document:P09.pdf#p9"],
        rationale="Ingest Cansolv DC201 Carbon Capture Plant parameters and flag WWTP BDEP vs Decision 6 conflict",
        refs=["doc.p01", "doc.p02", "doc.p08", "doc.p09", "doc.p19"], tags=["onshore", "capture"]
    )

    # 3.3 Compression & Conditioning Plant
    add_entity(
        "system.compression_conditioning", "system",
        "CO2 Compression and Conditioning Plant (Peterhead Former Tank Farm)",
        data={
            "location": "Peterhead Power Station former heavy fuel oil tank farm (co-located with capture)",
            "parasitic_load": {"v": 18.0, "unit": "MWe"},
            "export_flowrate_normal": {"v": 128.3, "unit": "t/h"},
            "export_flowrate_design_max": {"v": 137.0, "unit": "t/h"},
            "o2_removal_design_flow": {"v": 161887, "unit": "kg/h"},
            "o2_removal_h2_flow": {"v": 1.0, "unit": "kg/h"},
            "o2_removal_design_pressure": {"v": 47.0, "unit": "bar"},
            "o2_removal_operating_temp": {"v": 150.5, "unit": "degC"},
            "dehydration_technology": "Molecular sieve (upstream filter coalescer; final vendor bed type TBC in Detailed Design)",
            "dehydration_design_flow": {"v": 160820, "unit": "kg/h"},
            "dehydration_design_pressure": {"v": 37.9, "unit": "bar"},
            "dehydration_design_temp": {"v": 24, "unit": "degC"},
            "filtration_type": "2 x 100% basket filters (<5 um outlet, dP normal <0.1 bar / dirty <0.5 bar)",
            "discharge_pressure_battery_limit": {"v": 121, "unit": "bara"},
            "discharge_temp_aftercooler": {"v": 25, "unit": "degC"}
        },
        fp={
            "location": cited("P19", 9),
            "parasitic_load": cited("P01", 5, "Table ES-1"),
            "export_flowrate_normal": cited("P01", 6, "Table ES-1"),
            "export_flowrate_design_max": {
                "basis": "cited",
                "sources": [{"document": "P01", "page": 46, "table": "Table 5-3"}],
                "competing": [
                    {"value": "137 t/h (Design Load Max Case)", "source": {"document": "P01", "page": 46, "table": "Table 5-3"}},
                    {"value": "138 t/h (maximum dense phase CO2 flowrate)", "source": {"document": "P02", "page": 127}},
                    {"value": "138.3 t/h (Compressor Output Flow Rate, Design Case)", "source": {"document": "P08", "page": 29, "table": "Table 2-4"}}
                ],
                "rationale": "Maximum CO2 export mass flowrate varies across P01 (137 t/h), P02/P16 (138 t/h), and P08 (138.3 t/h); normal operating case is 128.3 t/h."
            },
            "o2_removal_design_flow": cited("P08", 29, "Table 2-3"),
            "o2_removal_h2_flow": cited("P08", 29, "Table 2-3"),
            "o2_removal_design_pressure": cited("P08", 29, "Table 2-3"),
            "o2_removal_operating_temp": cited("P08", 29, "Table 2-3"),
            "dehydration_technology": cited("P02", 82),
            "dehydration_design_flow": cited("P08", 29, "Table 2-3"),
            "dehydration_design_pressure": cited("P08", 29, "Table 2-3"),
            "dehydration_design_temp": cited("P08", 29, "Table 2-3"),
            "filtration_type": cited("P08", 29, "Table 2-3"),
            "discharge_pressure_battery_limit": cited("P01", 46, "Table 5-3"),
            "discharge_temp_aftercooler": cited("P01", 46, "Table 5-3")
        },
        evidence=["document:P01.pdf#p5-6", "document:P01.pdf#p46", "document:P02.pdf#p82", "document:P08.pdf#p29", "document:P19.pdf#p9"],
        rationale="Ingest CO2 compression and conditioning plant specs and flag max export flowrate spread (137 vs 138 vs 138.3 t/h)",
        refs=["doc.p01", "doc.p02", "doc.p08", "doc.p19"], tags=["onshore", "compression"]
    )

    # 3.4 Export CO2 Specification
    add_entity(
        "spec.co2_export", "material",
        "Export CO2 Product Specification (Battery Limit to Offshore Pipeline)",
        data={
            "pressure_battery_limit": {"v": 121, "unit": "bara"},
            "temperature_aftercooler": {"v": 25, "unit": "degC"},
            "h2o_max_vol": {"v": 50, "unit": "ppmv"},
            "h2o_max_mass": {"v": 20, "unit": "ppmw"},
            "o2_max": {"v": 5, "unit": "ppmv"},
            "volatiles_max": {"v": 0.6, "unit": "mol%"},
            "h2_max": {"v": 0.5, "unit": "mol%"},
            "particulates_max_size": {"v": 5, "unit": "um"},
            "acetaldehyde_expected_max": {"v": 95, "unit": "ppmv"},
            "formaldehyde_expected_max": {"v": 0.15, "unit": "ppmv"}
        },
        fp={
            "pressure_battery_limit": cited("P01", 46, "Table 5-3"),
            "temperature_aftercooler": cited("P01", 46, "Table 5-3"),
            "h2o_max_vol": cited("P01", 47, "Table 5-3"),
            "h2o_max_mass": cited("P02", 159),
            "o2_max": {
                "basis": "cited",
                "sources": [{"document": "P01", "page": 47, "table": "Table 5-3"}, {"document": "P08", "page": 29, "table": "Table 2-4"}],
                "competing": [
                    {"value": "1 ppmv (0.000001 mole fraction)", "source": {"document": "P12", "page": 17}},
                    {"value": "1 ppmv (0.000001 mole fraction)", "source": {"document": "P13", "page": 24}},
                    {"value": "1 ppmv (molar/volume)", "source": {"document": "P15", "page": 88}},
                    {"value": "5 ppmv (late-FEED relaxation)", "source": {"document": "P01", "page": 47}}
                ],
                "rationale": "P12/P13/P15 specify O2 <= 1 ppmv to prevent 13Cr tubing corrosion; late-FEED P01/P02/P08 relax to <= 5 ppmv with O2 reactor impact deferred to Execute."
            },
            "volatiles_max": cited("P01", 47, "Table 5-3"),
            "h2_max": cited("P01", 47, "Table 5-3"),
            "particulates_max_size": cited("P01", 47, "Table 5-3"),
            "acetaldehyde_expected_max": cited("P08", 30),
            "formaldehyde_expected_max": cited("P08", 30)
        },
        evidence=["document:P01.pdf#p46-47", "document:P02.pdf#p146", "document:P08.pdf#p29-30", "document:P12.pdf#p17", "document:P13.pdf#p24", "document:P15.pdf#p88"],
        rationale="Ingest Export CO2 specification with O2 1 vs 5 ppmv cross-document conflict and TCM aldehyde findings",
        refs=["doc.p01", "doc.p02", "doc.p08", "doc.p12", "doc.p13", "doc.p15"], tags=["co2-spec", "process"]
    )

    # 3.5 Offshore CO2 Transport Pipeline (New Spur + Reused Goldeneye)
    add_entity(
        "system.offshore_pipeline", "system",
        "CO2 Export Pipeline System (New 21.6 km Spur + Reused 80 km Goldeneye 20-inch Pipeline)",
        data={
            "new_spur_length": {"v": 21.6, "unit": "km"},
            "onshore_approach_length": {"v": 300, "unit": "m"},
            "hdd_landfall_length": {"v": 900, "unit": "m"},
            "new_spur_od": {"v": 20, "unit": "in"},
            "new_spur_od_mm": {"v": 508, "unit": "mm"},
            "new_spur_wall_thickness": {"v": 14.3, "unit": "mm"},
            "subsea_tie_in_kp": "KP 19.6 on existing 20-inch Goldeneye pipeline",
            "existing_goldeneye_total_offshore_length": {"v": 101, "unit": "km"},
            "existing_goldeneye_onshore_length": {"v": 0.6, "unit": "km"},
            "existing_goldeneye_reused_length": {"v": 80, "unit": "km"},
            "existing_goldeneye_od": {"v": 20, "unit": "in"},
            "existing_pipeline_installed_year": 2004,
            "existing_pipeline_hc_freed_date": "May 2013 (cleaned to 5 ppmv oil-in-water, <1 kg solids, inhibited RX-5227 @ 1000 ppmv, 7-year protection life)",
            "pipeline_maop": {"v": 133, "unit": "bara"},
            "riser_spool_design_pressure": {"v": 132, "unit": "barg"},
            "ssiv_scope": "Replace existing SSIV and umbilical (new umbilical routed via J-Tube J2); leave existing units in place",
            "intelligent_pigging_status": "Deferred from FEED to Execute phase (UT + MFL planned Q2 2016, ~GBP 4M)"
        },
        fp={
            "new_spur_length": cited("P02", 31),
            "onshore_approach_length": cited("P02", 31),
            "hdd_landfall_length": cited("P02", 31),
            "new_spur_od": cited("P02", 120),
            "new_spur_od_mm": cited("P08", 38),
            "new_spur_wall_thickness": cited("P08", 38),
            "subsea_tie_in_kp": cited("P08", 35),
            "existing_goldeneye_total_offshore_length": cited("P01", 18, "Table 2-1"),
            "existing_goldeneye_onshore_length": cited("P01", 18, "Table 2-1"),
            "existing_goldeneye_reused_length": cited("P01", 16),
            "existing_goldeneye_od": cited("P01", 18, "Table 2-1"),
            "existing_pipeline_installed_year": cited("P01", 17),
            "existing_pipeline_hc_freed_date": cited("P02", 121),
            "pipeline_maop": cited("P02", 127),
            "riser_spool_design_pressure": cited("P02", 122),
            "ssiv_scope": cited("P02", 122),
            "intelligent_pigging_status": cited("P09", 10)
        },
        evidence=["document:P01.pdf#p16-18", "document:P02.pdf#p31", "document:P02.pdf#p120-127", "document:P08.pdf#p35-38", "document:P09.pdf#p10"],
        rationale="Ingest new 20-inch CO2 spur and reused Goldeneye offshore pipeline parameters",
        refs=["doc.p01", "doc.p02", "doc.p08", "doc.p09"], tags=["offshore", "pipeline"]
    )

    # 3.6 Methanol Injection System (St Fergus)
    add_entity(
        "system.methanol_system", "system",
        "Methanol Hydrate Inhibition System (Converted St Fergus MEG Facility + 4-inch Line)",
        data={
            "supply_location": "Shell St Fergus Gas Terminal (converted existing Goldeneye MEG system)",
            "pipeline_diameter": {"v": 4, "unit": "in"},
            "reduced_design_pressure": {"v": 240, "unit": "barg"},
            "flange_rating": "1500#",
            "capex_saving_vs_peterhead": "GBP 15-20M saving (OPEX +GBP 300k/yr)"
        },
        fp={
            "supply_location": cited("P09", 11),
            "pipeline_diameter": cited("P01", 18, "Table 2-1"),
            "reduced_design_pressure": cited("P02", 142),
            "flange_rating": cited("P02", 142),
            "capex_saving_vs_peterhead": cited("P09", 20, "Table A-1")
        },
        evidence=["document:P01.pdf#p18", "document:P02.pdf#p142", "document:P09.pdf#p11", "document:P09.pdf#p20"],
        rationale="Ingest converted St Fergus methanol injection system specifications",
        refs=["doc.p01", "doc.p02", "doc.p09"], tags=["st-fergus", "methanol"]
    )

    # 3.7 Goldeneye Platform
    add_entity(
        "system.goldeneye_platform", "system",
        "Goldeneye Offshore Wellhead Platform (Modified NUI Topsides)",
        data={
            "structure_type": "Four-legged steel normally unmanned installation (NUI)",
            "well_slots_total": 8,
            "existing_wells_count": 5,
            "spare_slots_count": 3,
            "parasitic_load": {"v": 0.1, "unit": "MWe"},
            "co2_handling_design_pressure": {"v": 213, "unit": "barg"},
            "co2_handling_min_design_temp": {"v": -80, "unit": "degC"},
            "relief_vent_design_pressure": {"v": 213, "unit": "barg"},
            "relief_vent_min_design_temp": {"v": -100, "unit": "degC"},
            "relief_vent_max_design_temp": {"v": 50, "unit": "degC"},
            "hpu_hp_relief_set_pressure": {"v": 213, "unit": "barg"},
            "hpu_hp_controlled_pressure": {"v": 120, "unit": "barg"},
            "offshore_execution_support": "Walk-to-Work (W2W) accommodation vessel (GBP 15-20M)"
        },
        fp={
            "structure_type": cited("P01", 18),
            "well_slots_total": cited("P20", 13),
            "existing_wells_count": cited("P20", 13),
            "spare_slots_count": cited("P20", 13),
            "parasitic_load": cited("P01", 5, "Table ES-1"),
            "co2_handling_design_pressure": cited("P02", 132),
            "co2_handling_min_design_temp": cited("P02", 132),
            "relief_vent_design_pressure": cited("P02", 132),
            "relief_vent_min_design_temp": cited("P02", 132),
            "relief_vent_max_design_temp": cited("P02", 132),
            "hpu_hp_relief_set_pressure": cited("P02", 136),
            "hpu_hp_controlled_pressure": cited("P02", 136),
            "offshore_execution_support": cited("P09", 20, "Table A-1")
        },
        evidence=["document:P01.pdf#p5", "document:P01.pdf#p18", "document:P02.pdf#p132-136", "document:P09.pdf#p20", "document:P20.pdf#p13"],
        rationale="Ingest Goldeneye offshore platform topsides design envelope",
        refs=["doc.p01", "doc.p02", "doc.p09", "doc.p20"], tags=["offshore", "platform"]
    )

    # 3.8 Offshore CO2 Injection & Monitoring Wells
    add_entity(
        "system.offshore_wells", "system",
        "Goldeneye Offshore Wells (3 CO2 Injectors + 1 Monitoring Well GYA03 + 1 Abandoned)",
        data={
            "existing_well_ids": ["GYA01", "GYA02S1", "GYA03", "GYA04", "GYA05"],
            "wells_worked_over": 4,
            "co2_injector_wells": 3,
            "monitoring_well_id": "GYA03",
            "completion_concept": "Single tapered small-bore friction-dominated tubing string",
            "upper_tubing_od_above_sssv": {"v": 4.5, "unit": "in"},
            "tubing_metallurgy": "13Cr / Super 13Cr (S13Cr) CRA",
            "xmas_tree_tubing_hanger": "Replaced with low-temperature rated units",
            "lower_completion": "Existing 4-inch Baker sand screens and gravel pack retained",
            "cithp_co2_filled_end_15yr": {"v": 50, "unit": "bara"},
            "cithp_methane_filled_max": {"v": 200, "unit": "bar"},
            "operating_wells_early_life": 1,
            "operating_wells_late_life": 2
        },
        fp={
            "existing_well_ids": cited("P13", 14),
            "wells_worked_over": {
                "basis": "cited",
                "sources": [{"document": "P01", "page": 21}, {"document": "P08", "page": 42}, {"document": "P13", "page": 8}],
                "competing": [
                    {"value": "4 injection wells ('Reduce from five injection wells to four')", "source": {"document": "P09", "page": 19, "table": "Table A-1"}},
                    {"value": "4 wells worked over = 3 CO2 injectors + 1 monitoring well (GYA03); 5th well abandoned", "source": {"document": "P08", "page": 42}}
                ],
                "rationale": "P09 Appendix 1 labels PCF C004 'Reduce from five injection wells to four', whereas P01/P02/P08/P13/P20 specify 4 worked-over wells consisting of 3 injectors + 1 monitoring well (GYA03)."
            },
            "co2_injector_wells": cited("P08", 42),
            "monitoring_well_id": cited("P20", 11),
            "completion_concept": cited("P20", 121),
            "upper_tubing_od_above_sssv": cited("P13", 13),
            "tubing_metallurgy": cited("P20", 122),
            "xmas_tree_tubing_hanger": cited("P20", 11),
            "lower_completion": cited("P20", 11),
            "cithp_co2_filled_end_15yr": cited("P13", 28),
            "cithp_methane_filled_max": cited("P02", 150),
            "operating_wells_early_life": cited("P02", 153),
            "operating_wells_late_life": cited("P02", 153)
        },
        evidence=["document:P01.pdf#p21", "document:P08.pdf#p42", "document:P09.pdf#p19", "document:P13.pdf#p8-28", "document:P20.pdf#p11-122"],
        rationale="Ingest Goldeneye well completion design and flag P09 vs P01/P08/P13 well-role terminology discrepancy",
        refs=["doc.p01", "doc.p08", "doc.p09", "doc.p13", "doc.p20"], tags=["offshore", "wells"]
    )

    # 3.9 Goldeneye Subsurface Storage Reservoir
    add_entity(
        "system.goldeneye_storage", "system",
        "Goldeneye Depleted Gas-Condensate CO2 Storage Complex (Captain Sandstone)",
        data={
            "formation": "Captain Sandstone Member (Captain D), Outer Moray Firth UKCS",
            "primary_seals": "Rodby and Hidra formations (overlain by Chalk)",
            "top_reservoir_depth": {"v": 2516, "unit": "m"},
            "top_reservoir_depth_ft": {"v": 8255, "unit": "ft"},
            "original_reservoir_pressure": {"v": 263, "unit": "bara"},
            "original_reservoir_pressure_psia": {"v": 3815, "unit": "psia"},
            "min_depleted_pressure_psia": {"v": 2100, "unit": "psia"},
            "end_of_15yr_pressure_psia": {"v": 3800, "unit": "psia"},
            "project_cumulative_co2_target": {"v": 15, "unit": "Mt"},
            "annual_injection_rate_target": {"v": 1.0, "unit": "Mt/yr"},
            "demonstrated_storage_capacity_min": {"v": 30, "unit": "Mt"},
            "containment_period_min": {"v": 1000, "unit": "yr"},
            "co2_tracer": "Xenon isotopes (revised late in FEED; not in original BDEP)",
            "design_injection_life": {"v": 15, "unit": "yr"}
        },
        fp={
            "formation": cited("P15", 12),
            "primary_seals": cited("P12", 27),
            "top_reservoir_depth": cited("P15", 12),
            "top_reservoir_depth_ft": cited("P15", 12),
            "original_reservoir_pressure": cited("P13", 23),
            "original_reservoir_pressure_psia": cited("P13", 23),
            "min_depleted_pressure_psia": cited("P13", 23),
            "end_of_15yr_pressure_psia": cited("P13", 23),
            "project_cumulative_co2_target": cited("P15", 9),
            "annual_injection_rate_target": cited("P15", 9),
            "demonstrated_storage_capacity_min": cited("P15", 9),
            "containment_period_min": cited("P15", 9),
            "co2_tracer": cited("P08", 22),
            "design_injection_life": {
                "basis": "cited",
                "sources": [{"document": "P09", "page": 19, "ref": "PCF D018"}, {"document": "P15", "page": 9}],
                "competing": [
                    {"value": "10-year CO2 injection period (geomechanical model conditioning)", "source": {"document": "P15", "page": 56}},
                    {"value": "15-year operating & injection life (approved 21-Aug-2014)", "source": {"document": "P09", "page": 19}}
                ],
                "rationale": "P09 Decision 2 extended project life from 10 to 15 years, but P15 p.56 retains a 10-year geomechanical injection reference alongside 15-year figures on pp.9 and 100."
            }
        },
        evidence=["document:P08.pdf#p22", "document:P09.pdf#p19", "document:P12.pdf#p27", "document:P13.pdf#p23", "document:P15.pdf#p9-12", "document:P15.pdf#p56"],
        rationale="Ingest Goldeneye storage complex parameters and flag legacy 10-yr vs 15-yr injection period reference in P15",
        refs=["doc.p08", "doc.p09", "doc.p12", "doc.p13", "doc.p15"], tags=["offshore", "subsurface", "storage"]
    )

    # 3.10 Metering & Allocation
    add_entity(
        "system.metering_allocation", "system",
        "Surveillance, Custody Transfer Metering & EU ETS / CfD Allocation System",
        data={
            "dense_phase_co2_meter_type": "Coriolis mass flow meter",
            "eu_ets_co2_transfer_tier": "Tier 4",
            "eu_ets_co2_uncertainty_max_pct": {"v": 2.5, "unit": "%"},
            "feed_flue_gas_uncertainty_pct": {"v": 7.5, "unit": "%"},
            "regulators": ["SEPA (EU ETS & PPC permitting)", "DECC OCCS (CfD Clean Electricity Output)"],
            "data_retention_proposed_days": {"v": 10, "unit": "d"}
        },
        fp={
            "dense_phase_co2_meter_type": cited("P17", 38),
            "eu_ets_co2_transfer_tier": cited("P17", 22),
            "eu_ets_co2_uncertainty_max_pct": cited("P17", 35),
            "feed_flue_gas_uncertainty_pct": cited("P17", 35),
            "regulators": cited("P17", 9),
            "data_retention_proposed_days": cited("P17", 38)
        },
        evidence=["document:P17.pdf#p9", "document:P17.pdf#p22", "document:P17.pdf#p35-38"],
        rationale="Ingest custody transfer, EU ETS, and CfD metering design basis",
        refs=["doc.p17"], tags=["metering", "regulatory"]
    )

    # 3.11 Relief, Flare & Vent System
    add_entity(
        "system.relief_vent", "system",
        "Full-Chain CO2 Relief and Venting System (No Flare)",
        data={
            "flare_required": False,
            "onshore_vent_locations": ["Bottom of absorber tower (recycle / existing 170m stack)", "Compression plant local vent stack"],
            "offshore_vent_locations": ["Existing Goldeneye platform vent stack (retained)", "Below-deck thermal relief valves"],
            "offshore_vent_design_pressure": {"v": 213, "unit": "barg"},
            "offshore_vent_min_temp": {"v": -100, "unit": "degC"},
            "lube_oil_fire_mitigation": "CO2 compressor lube oil skid located away from compressor"
        },
        fp={
            "flare_required": cited("P07", 7),
            "onshore_vent_locations": cited("P07", 7),
            "offshore_vent_locations": cited("P07", 7),
            "offshore_vent_design_pressure": cited("P02", 132),
            "offshore_vent_min_temp": cited("P02", 132),
            "lube_oil_fire_mitigation": cited("P07", 7)
        },
        evidence=["document:P07.pdf#p7", "document:P02.pdf#p132"],
        rationale="Ingest CO2 relief and venting philosophy (no flare system)",
        refs=["doc.p07", "doc.p02"], tags=["safety", "relief-vent"]
    )

    # 3.12 Operations, Availability & Project Economics (P08 + P16)
    add_entity(
        "system.om_economics", "system",
        "Full-Chain Operations, Availability & Base Case CAPEX Summary (End of FEED)",
        data={
            "design_life": {"v": 15, "unit": "yr"},
            "availability_15yr_annualised_pct": {"v": 83.3, "unit": "%"},
            "availability_days_per_year": {"v": 304, "unit": "d"},
            "availability_losses_days_per_year": {"v": 61, "unit": "d"},
            "capex_total_base_gbp_k": 999310,
            "capex_onshore_gbp_k": 639460,
            "capex_owners_costs_gbp_k": 108990,
            "capex_wells_subsurface_gbp_k": 88470,
            "capex_landfall_pipeline_subsea_gbp_k": 72580,
            "capex_goldeneye_mods_gbp_k": 60690,
            "capex_commissioning_gbp_k": 18500,
            "capex_spv_implementation_gbp_k": 10620,
            "post_closure_monitoring_end_year": 2041
        },
        fp={
            "design_life": cited("P09", 19, "Table A-1"),
            "availability_15yr_annualised_pct": {
                "basis": "cited",
                "sources": [{"document": "P16", "page": 29}, {"document": "P08", "page": 75}],
                "competing": [
                    {"value": "83.3% annualised average over 15-year life (304/365 days)", "source": {"document": "P16", "page": 29}},
                    {"value": "86% +/- 1% (listed above 304 days & 17% losses / 61 days)", "source": {"document": "P16", "page": 29, "table": "Table 5-2"}}
                ],
                "rationale": "P16 p.29 Table 5-2 lists 86% +/- 1% alongside 304 days (which is 83.3% of 365) and 17% losses (61 days), while the text below states 83.3% annualised average."
            },
            "availability_days_per_year": cited("P16", 29, "Table 5-2"),
            "availability_losses_days_per_year": cited("P16", 29, "Table 5-2"),
            "capex_total_base_gbp_k": {"basis": "derived", "sources": [{"document": "P08", "page": 107, "table": "Table 12-1"}], "rationale": "Sum of all 7 Base Case P50 MOD CAPEX line items in P08 Table 12-1"},
            "capex_onshore_gbp_k": cited("P08", 107, "Table 12-1"),
            "capex_owners_costs_gbp_k": cited("P08", 107, "Table 12-1"),
            "capex_wells_subsurface_gbp_k": cited("P08", 107, "Table 12-1"),
            "capex_landfall_pipeline_subsea_gbp_k": cited("P08", 107, "Table 12-1"),
            "capex_goldeneye_mods_gbp_k": cited("P08", 107, "Table 12-1"),
            "capex_commissioning_gbp_k": cited("P08", 107, "Table 12-1"),
            "capex_spv_implementation_gbp_k": cited("P08", 107, "Table 12-1"),
            "post_closure_monitoring_end_year": cited("P08", 22)
        },
        evidence=["document:P08.pdf#p22", "document:P08.pdf#p75", "document:P08.pdf#p107", "document:P16.pdf#p29"],
        rationale="Ingest full-chain availability, Base Case CAPEX breakdown, and flag P16 Table 5-2 availability discrepancy",
        refs=["doc.p08", "doc.p16"], tags=["operations", "economics"]
    )

    # 3.13 Context-qualified multi-case operating values via context-write
    for ctx, val, doc, pg in [
        ("case=normal", {"v": 128.3, "unit": "t/h"}, "P01", 6),
        ("case=design_load_max_p01", {"v": 137.0, "unit": "t/h"}, "P01", 46),
        ("case=max_dense_phase_p02", {"v": 138.0, "unit": "t/h"}, "P02", 127),
        ("case=design_case_p08", {"v": 138.3, "unit": "t/h"}, "P08", 29),
    ]:
        sot([
            "context-write", "system.compression_conditioning", "export_flowrate",
            "--context", ctx, "--value", json.dumps(val),
            "--provenance", json.dumps(cited(doc, pg)),
            "--role", "admin", "--actor", "ingest.lead",
            "--rationale", f"Record context-qualified CO2 export flowrate for {ctx} ({doc} p.{pg})",
            "--evidence", f"document:{doc}.pdf#p{pg}"
        ], label=f"context-write {ctx}")

    print("12 core engineering entities + context-qualified flowrates ingested.")

    # 4. Requirements (requirement.defined)
    reqs = [
        ("req.co2_export_spec", "Export CO2 Composition & Purity Limits",
         {"target": "spec.co2_export", "layer": "owner", "constraints": [
             {"field": "h2o_max_vol", "op": "<=", "value": {"v": 50, "unit": "ppmv"}},
             {"field": "o2_max", "op": "<=", "value": {"v": 5, "unit": "ppmv"}},
             {"field": "volatiles_max", "op": "<=", "value": {"v": 0.6, "unit": "mol%"}},
             {"field": "h2_max", "op": "<=", "value": {"v": 0.5, "unit": "mol%"}},
             {"field": "particulates_max_size", "op": "<=", "value": {"v": 5, "unit": "um"}}
         ]},
         "document:P01.pdf#p47", "Enforce export CO2 composition limits to prevent carbonic acid corrosion, 13Cr pitting, running ductile fracture, and reservoir plugging"),
        ("req.pipeline_maop", "Offshore CO2 Pipeline MAOP & Riser Spool Envelope",
         {"target": "system.offshore_pipeline", "layer": "regulatory", "constraints": [
             {"field": "pipeline_maop", "op": "<=", "value": {"v": 133, "unit": "bara"}},
             {"field": "riser_spool_design_pressure", "op": "<=", "value": {"v": 132, "unit": "barg"}}
         ]},
         "document:P02.pdf#p122-127", "Enforce ISO 13623 / DNV RP J202 pipeline MAOP and existing Goldeneye riser spool pressure limits"),
        ("req.storage_capacity", "Goldeneye Storage Capacity & 1000-Year Containment",
         {"target": "system.goldeneye_storage", "layer": "regulatory", "constraints": [
             {"field": "demonstrated_storage_capacity_min", "op": ">=", "value": {"v": 15, "unit": "Mt"}},
             {"field": "containment_period_min", "op": ">=", "value": {"v": 1000, "unit": "yr"}}
         ]},
         "document:P15.pdf#p9", "Storage complex must demonstrably contain >= 15 Mt CO2 for > 1,000 years"),
        ("req.eu_ets_metering", "EU ETS Tier 4 Dense-Phase CO2 Metering Uncertainty",
         {"target": "system.metering_allocation", "layer": "regulatory", "constraints": [
             {"field": "eu_ets_co2_uncertainty_max_pct", "op": "<=", "value": {"v": 2.5, "unit": "%"}}
         ]},
         "document:P17.pdf#p35", "EU ETS Tier 4 requires <= 2.5% measurement uncertainty for dense-phase CO2 transfer"),
        ("req.chain_turndown", "Full CCS Chain Minimum Turndown Capability",
         {"target": "system.power_plant", "layer": "owner", "constraints": [
             {"field": "chain_turndown_pct", "op": "<=", "value": {"v": 65, "unit": "%"}}
         ]},
         "document:P01.pdf#p46", "Full CCS chain must support 65% turndown operation"),
        ("req.well_corrosion_metallurgy", "CO2 Injection Well CRA Metallurgy Requirement",
         {"target": "system.offshore_wells", "layer": "policy", "constraints": [
             {"field": "co2_injector_wells", "op": ">=", "value": 3}
         ]},
         "document:P20.pdf#p11-12", "Minimum 3 CO2 injection wells required with 13Cr/S13Cr CRA tubing and low-temperature Xmas tree/tubing hanger"),
    ]
    for rid, title, data, ev, rat in reqs:
        sot([
            "propose", "--type", "requirement.defined", "--subject", rid,
            "--role", "admin", "--actor", "ingest.lead", "--status", "Preliminary",
            "--title", title, "--rationale", rat, "--evidence", ev,
            "--data", json.dumps(data)
        ], label=f"req {rid}")

    print("6 requirements defined.")

    # 5. Decisions (including superseded pre-FEED decisions!)
    decisions = [
        # Superseded pre-FEED / early-FEED decisions
        ("decision.pre_feed_10yr_life", "Superseded Pre-FEED: 10-Year Project Design Life",
         {"status": "superseded", "superseded_by": "decision.d02_design_life_15yr", "phase": "Pre-FEED",
          "summary": "Original 10-year operating period based on remaining service life of existing assets; superseded in FEED by 15-year extension (PCF D018)."},
         "document:P09.pdf#p6-7"),
        ("decision.pre_feed_5_wells", "Superseded Pre-FEED: Recomplete All 5 Goldeneye Wells",
         {"status": "superseded", "superseded_by": "decision.d03_four_wells_worked_over", "phase": "Pre-FEED",
          "summary": "Pre-FEED philosophy to recomplete all 5 existing Goldeneye production wells for maximum redundancy; superseded by PCF C004 reducing workover to 4 wells."},
         "document:P09.pdf#p7"),
        ("decision.pre_feed_wwtp_onsite_acid_wash", "Superseded Early-FEED: Complex On-Site Bio-Treater WWTP for Acid Wash",
         {"status": "superseded", "superseded_by": "decision.d06_wwtp_simplified", "phase": "Engineering FEED",
          "summary": "Onshore FEED contractor designed complex on-site bio-treater WWTP including amine acid wash effluent (still in P02 BDEP); superseded late in FEED by simplified WWTP + offsite incineration."},
         "document:P09.pdf#p8-9"),
        ("decision.pre_feed_o2_1ppmv", "Superseded Early-FEED: Export CO2 O2 Limit <= 1 ppmv",
         {"status": "superseded", "superseded_by": "decision.o2_spec_relaxation_5ppmv", "phase": "Select / Early FEED",
          "summary": "P12/P13/P15 specified O2 <= 1 ppmv to prevent 13Cr well tubular corrosion; relaxed late in FEED to <= 5 ppmv in P01/P02/P08."},
         "document:P12.pdf#p17"),
        ("decision.pre_feed_methanol_peterhead", "Superseded Pre-FEED: Supply Methanol from Peterhead via New 20 km 4-inch Line",
         {"status": "superseded", "superseded_by": "decision.d09_methanol_st_fergus", "phase": "Pre-FEED",
          "summary": "Pre-FEED premise to lay a 20 km 4-inch piggy-back methanol line from Peterhead requiring a second HDD; superseded by PCF C002 reusing St Fergus MEG facility."},
         "document:P09.pdf#p11"),

        # 10 Key FEED Decisions from P09
        ("decision.d01_contracting_epc", "FEED Decision 1: Three-Package EPC Contracting Strategy (BOO Not Approved)",
         {"pcf": "n/a", "decision": "Three separate EPC work packages managed by Shell (BOO rejected Jun 2014)",
          "approved_date": "2014-06", "phase": "FEED", "capex_impact": "None"},
         "document:P09.pdf#p5-6"),
        ("decision.d02_design_life_15yr", "FEED Decision 2 (PCF D018): Extend Project Design Life from 10 to 15 Years",
         {"pcf": "D018", "decision": "Extend operating & design life from 10 to 15 years", "supersedes": "decision.pre_feed_10yr_life",
          "approved_date": "2014-08-21", "phase": "FEED", "capex_impact": "< GBP 5M", "opex_impact": "+5 yrs @ GBP 270-290M/yr",
          "caveat": "Dependent on timing and costs of second major GT13 overhaul"},
         "document:P09.pdf#p6-7"),
        ("decision.d03_four_wells_worked_over", "FEED Decision 3 (PCF C004): Work Over 4 of 5 Goldeneye Wells (3 Injectors + 1 Monitor)",
         {"pcf": "C004", "decision": "Work over 4 wells instead of 5 (3 CO2 injectors + 1 monitoring well GYA03; 5th well abandoned)",
          "supersedes": "decision.pre_feed_5_wells", "approved_date": "2014-02-06", "phase": "FEED",
          "capex_impact": "GBP -7M to -10M saving", "reopen_note": "5th well can be reinstated up to workover campaign"},
         "document:P09.pdf#p7"),
        ("decision.d04_gt13_upgrade", "FEED Decision 4 (PCF D026): GT13 Gas Turbine Upgrade (CMF+ & SP7)",
         {"pcf": "D026", "decision": "Implement Siemens CMF+ and SP7 efficiency/output upgrades on GT13",
          "approved_date": "2015-10-08", "phase": "Execution Preparation (late FEED)",
          "capex_impact": "< GBP 5M", "opex_impact": "GBP 590k/yr LTSA + GBP 5.8-7.5M fuel gas",
          "caveat": "Requires 275kV export cable debottlenecking; not reflected in P18 BDEP App 2"},
         "document:P09.pdf#p19"),
        ("decision.d05_absorber_aux_boiler", "FEED Decision 5: Absorber Location and Auxiliary Boiler Relocation",
         {"pcf": "C005/D", "decision": "Relocate auxiliary boiler to optimise absorber layout at Peterhead Power Station",
          "phase": "FEED"},
         "document:P09.pdf#p5"),
        ("decision.d06_wwtp_simplified", "FEED Decision 6: Simplified WWTP + Offsite Incineration of Acid Wash Effluent",
         {"decision": "Adopt simplified bio-treater WWTP for ammonia effluent and dispose amine acid wash effluent offsite via UK incineration",
          "supersedes": "decision.pre_feed_wwtp_onsite_acid_wash", "phase": "End of FEED",
          "caveat": "Not reflected in P02 (BDEP 11.003); to be implemented in Execute"},
         "document:P09.pdf#p8-9"),
        ("decision.d07_hdd_landfall", "FEED Decision 7: Horizontal Directional Drilling (HDD) Landfall from Perimeter Fence",
         {"decision": "Retain HDD as primary landfall method, relocating initiation point to perimeter fence; retain open-cut as contingency in EPCI",
          "phase": "FEED", "caveat": "Weathered granite geological risk remains; pilot hole grouted for potential reuse"},
         "document:P09.pdf#p9-10"),
        ("decision.d08_defer_pigging", "FEED Decision 8 (PCF C001): Defer Existing Pipeline Intelligent Pigging to Execute",
         {"pcf": "C001", "decision": "Defer GBP 4M UT+MFL intelligent pigging of existing 20-inch Goldeneye pipeline from early FEED to Execute phase",
          "approved_date": "2014-01-23", "phase": "FEED", "capex_impact": "Neutral (GBP 4M shifted in time)"},
         "document:P09.pdf#p10-11"),
        ("decision.d09_methanol_st_fergus", "FEED Decision 9 (PCF C002): Supply Methanol from St Fergus Instead of Peterhead",
         {"pcf": "C002", "decision": "Convert existing St Fergus MEG facility and reuse 4-inch methanol line instead of laying 20 km line + 2nd HDD from Peterhead",
          "supersedes": "decision.pre_feed_methanol_peterhead", "approved_date": "2014-02-06", "phase": "FEED",
          "capex_impact": "GBP -15M to -20M saving", "opex_impact": "+GBP 300k/yr"},
         "document:P09.pdf#p11"),
        ("decision.d10_w2w_vessel", "FEED Decision 10: Walk-to-Work (W2W) Accommodation Vessel for Offshore Execution",
         {"pcf": "n/a", "decision": "Select Walk-to-Work (W2W) accommodation vessel to support Goldeneye offshore construction (cheapest option)",
          "approved_date": "2014-02", "phase": "FEED", "capex_impact": "GBP 15M to 20M (absolute)"},
         "document:P09.pdf#p20"),

        # Additional key technical decisions across corpus
        ("decision.site_selection_peterhead", "Site Selection: Co-Locate Compression & Conditioning at Peterhead + Direct Offshore Spur",
         {"decision": "Select Option 2: co-locate capture, HP compression, and conditioning at Peterhead former tank farm with direct ~20 km offshore dense-phase spur",
          "phase": "Pre-FEED / Select"},
         "document:P19.pdf#p9"),
        ("decision.well_completion_single_tapered", "Well Completion Concept: Single Tapered Small-Bore Friction-Dominated Tubing",
         {"decision": "Select single tapered small-bore 13Cr/S13Cr tubing string to maintain dense-phase CO2 via friction and prevent low-temperature issues",
          "phase": "Concept Select"},
         "document:P20.pdf#p11"),
        ("decision.o2_spec_relaxation_5ppmv", "Late-FEED Relaxation of Export CO2 O2 Limit from <=1 ppmv to <=5 ppmv",
         {"decision": "Relax export CO2 O2 design limit from <1 ppmv to <5 ppmv; assess impact on O2 removal reactor in Execute",
          "supersedes": "decision.pre_feed_o2_1ppmv", "phase": "Execution Preparation (late FEED)"},
         "document:P02.pdf#p82"),
        ("decision.no_flare_vent_only", "Relief & Venting Philosophy: Vent-Only System (No CO2 Flare)",
         {"decision": "Use atmospheric/absorber vent stacks and PSVs/thermal relief; no flare system required because CO2 is non-flammable",
          "phase": "FEED"},
         "document:P07.pdf#p7"),
    ]
    for did, title, data, ev in decisions:
        sot([
            "propose", "--type", "decision.recorded", "--subject", did,
            "--role", "admin", "--actor", "ingest.lead", "--status", "Preliminary",
            "--title", title, "--rationale", f"Record project decision {did}",
            "--evidence", ev, "--data", json.dumps(data)
        ], label=f"decision {did}")

    print(f"{len(decisions)} decisions (incl. 5 superseded) recorded.")

    # 6. First-Class Rejected Alternatives (17 ruled-out options)
    ras = [
        ("ra.boo_contracting", "Build-Own-Operate (BOO) Contracting Model",
         "Market tender responses were not sufficiently competitive compared to EPC due to large financing requirements and long payback period.",
         ["P09.pdf p.5-6", "P09.pdf p.19 (Table A-1)"], "Shell Management / MoC Panel", "FEED",
         "decision.d01_contracting_epc", "project.peterhead_ccs", "contracting",
         ["Competitive BOO market financing with lower risk premium than EPC"]),
        ("ra.single_full_chain_epc", "Single Full-Chain EPC Contract (CCCC + Subsea Pipeline + Offshore Topsides)",
         "Supply chain engagement showed very few contractors would bid all three disparate scopes, creating risk of no competition or large risk premiums.",
         ["P09.pdf p.6"], "Shell Contracting Team", "FEED",
         "decision.d01_contracting_epc", "project.peterhead_ccs", "contracting",
         ["Availability of multiple Tier-1 EPC consortia willing to competitively bid full onshore+subsea+offshore CCS chain"]),
        ("ra.ten_year_design_life", "10-Year Project Design and Operating Life",
         "10-year life was too short to amortize CAPEX competitively; extending to 15 years materially reduced CfD strike price for <GBP 5M additional CAPEX.",
         ["P09.pdf p.6-7", "P09.pdf p.19 (PCF D018)"], "Shell / SSE MoC Panel", "FEED",
         "decision.d02_design_life_15yr", "system.om_economics", "design_life",
         ["Second major GT13 overhaul cost/timing proves uneconomic for years 11-15"]),
        ("ra.five_injection_wells", "Recompleting All 5 Existing Goldeneye Production Wells for CO2 Injection",
         "Maximum of 3 operating wells required for injection duty; working over 4 wells (3 injectors + 1 monitor) saves GBP 7-10M CAPEX while preserving redundancy.",
         ["P09.pdf p.7", "P09.pdf p.19 (PCF C004)", "P08.pdf p.42"], "Shell Wells & MoC Panel", "FEED",
         "decision.d03_four_wells_worked_over", "system.offshore_wells", "well_count",
         ["Pre-workover well integrity failure in one of the 4 selected wells (5th well can be reinstated up to workover campaign)"]),
        ("ra.wwtp_onsite_acid_wash", "Complex On-Site Bio-Treater WWTP Treating Amine Acid Wash Effluent",
         "Shell water treatment specialists concluded the FEED contractor design was too complex and expensive, required dedicated operators, and risked high downtime.",
         ["P09.pdf p.8-9", "P08.pdf p.22"], "Shell Water Treatment Specialists / MoC Panel", "End of FEED",
         "decision.d06_wwtp_simplified", "system.capture_plant", "wwtp",
         ["Loss of UK licensed offsite incineration capacity or prohibitive transport/disposal tariffs"]),
        ("ra.early_feed_intelligent_pigging", "Executing GBP 4M Intelligent Pigging of Existing Pipeline Early in FEED",
         "Deferring UT+MFL pigging to Execute allows inspecting new 20 km spur and existing line together, captures pre-startup baseline, lets biocide toxicity decay, and defers GBP 4M spend post-FID.",
         ["P09.pdf p.10-11", "P09.pdf p.20 (PCF C001)"], "Shell MoC Panel", "FEED",
         "decision.d08_defer_pigging", "system.offshore_pipeline", "pipeline_integrity",
         ["New evidence of internal/external corrosion in existing Goldeneye pipeline prior to FID"]),
        ("ra.methanol_from_peterhead", "Supply Methanol from Peterhead via New 20 km 4-inch Piggy-Back Line & 2nd HDD",
         "4-inch piggy-back line made bundle too large for single HDD tunnel, requiring a second HDD; reusing St Fergus MEG system saves GBP 15-20M CAPEX.",
         ["P09.pdf p.11", "P09.pdf p.20 (PCF C002)"], "Shell MoC Panel", "FEED",
         "decision.d09_methanol_st_fergus", "system.methanol_system", "methanol_supply",
         ["Existing 4-inch Goldeneye MEG pipeline or St Fergus MEG module fails integrity assessment"]),
        ("ra.st_fergus_compression_vapour", "Option 1: Blackhill/St Fergus HP Compression + Onshore 30 bara Vapour-Phase Pipeline",
         "Splitting LP/HP compression across Peterhead and St Fergus with onshore vapour-phase routing around Peterhead was inferior to co-locating full compression at Peterhead with direct offshore spur.",
         ["P19.pdf p.5-9"], "Shell / SSE Site Selection Team", "Pre-FEED / Select",
         "decision.site_selection_peterhead", "system.compression_conditioning", "site_selection",
         ["Peterhead former tank farm plot becomes unavailable for HP compression"]),
        ("ra.onshore_dense_phase_pipeline", "Option 3: Peterhead HP Compression + Onshore 120 bara Dense-Phase Pipeline Around Town",
         "Onshore dense-phase CO2 pipeline had no UK approval precedent and challenging public risk perception compared to direct subsea spur.",
         ["P19.pdf p.6-9"], "Shell / SSE Site Selection Team", "Pre-FEED / Select",
         "decision.site_selection_peterhead", "system.offshore_pipeline", "pipeline_routing",
         ["Direct offshore subsea route blocked by environmental or marine permitting refusal"]),
        ("ra.well_insert_string", "Well Completion: Insert String",
         "Inner string hanger is critical to CO2 management and adds complexity/cost vs single tapered small-bore tubing.",
         ["P20.pdf p.114", "P20.pdf p.121 (Section 6.2)"], "Shell Wells Concept Select Team", "Concept Select",
         "decision.well_completion_single_tapered", "system.offshore_wells", "well_completion",
         ["Requirement to re-use existing 7-inch production tubing without pulling upper completion"]),
        ("ra.well_dual_completion", "Well Completion: Dual Completion",
         "Extra wellhead and Xmas tree complexity/cost and restricted intervention (only one string accessible if Y-tool used) vs single tapered tubing.",
         ["P20.pdf p.115", "P20.pdf p.121 (Section 6.2)"], "Shell Wells Concept Select Team", "Concept Select",
         "decision.well_completion_single_tapered", "system.offshore_wells", "well_completion",
         ["Injection rate turndown exceeds what multi-well single-tapered operation can accommodate"]),
        ("ra.well_concentric_completion", "Well Completion: Concentric Completion",
         "High wellhead and Xmas tree complexity/cost and intervention limitations compared to single tapered tubing.",
         ["P20.pdf p.116", "P20.pdf p.121 (Section 6.2)"], "Shell Wells Concept Select Team", "Concept Select",
         "decision.well_completion_single_tapered", "system.offshore_wells", "well_completion",
         ["Single-well wide-range rate control becomes mandatory with fewer than 3 injectors"]),
        ("ra.well_downhole_choke", "Well Completion: Big Tubing + Downhole Smart Choke",
         "Requires special control lines, expensive smart workover, high chance of interventions to change chokes, and blocks corrosion/PIT logging & reservoir access below choke.",
         ["P20.pdf p.117", "P20.pdf p.121 (Section 6.2)"], "Shell Wells Concept Select Team", "Concept Select",
         "decision.well_completion_single_tapered", "system.offshore_wells", "well_completion",
         ["High-reliability retrievable CO2-qualified downhole chokes proven without compromising barrier logging"]),
        ("ra.drill_new_injection_wells", "Drilling New CO2 Injection Wells Instead of Working Over Existing Goldeneye Wells",
         "Existing Goldeneye wells have fit-for-purpose lower completions (4-inch screens + gravel pack) and casing; drilling new wells incurs much higher CAPEX and offshore footprint.",
         ["P20.pdf p.10-11", "P01.pdf p.16"], "Shell Wells Concept Select Team", "Concept Select",
         "decision.well_completion_single_tapered", "system.offshore_wells", "well_construction",
         ["Severe casing or cement integrity failure across multiple existing Goldeneye wells"]),
        ("ra.co2_flare_system", "Flare System for CO2 Process Relief and Blowdown",
         "CO2 is non-flammable so there is negligible fire risk from CO2 release; atmospheric/absorber venting and PSVs are sufficient (lube oil skid segregated).",
         ["P07.pdf p.7"], "Shell Process Safety / Relief Study Team", "FEED",
         "decision.no_flare_vent_only", "system.relief_vent", "relief_vent",
         ["Introduction of flammable hydrocarbon co-streams into CO2 compression or offshore handling"]),
        ("ra.open_cut_landfall_primary", "Open-Cut Trench as Primary Pipeline Landfall Method",
         "HDD chosen as primary method to minimise environmental and HSE construction impacts; open-cut retained only as contingency in Landfall EPCI.",
         ["P09.pdf p.9-10"], "Shell Pipeline & Landfall Team", "FEED",
         "decision.d07_hdd_landfall", "system.offshore_pipeline", "landfall",
         ["Unforeseen granite collapse or drilling failure during full-scale HDD execution"]),
        ("ra.riser_spool_rerating", "Re-Rating Goldeneye Riser Tie-In Spools Above 132 barg for Thermal Lock-In",
         "Simultaneous ESDV+SSIV closure on a warm sunny day is rare enough that risk is ALARP; operator has sufficient time to vent manually via SSIV restriction orifice bypass.",
         ["P02.pdf p.122"], "Shell Offshore Pipeline Team", "FEED",
         "decision.d08_defer_pigging", "system.offshore_pipeline", "riser_integrity",
         ["HAZOP/QRA revision finds manual venting response time insufficient for locked-in thermal expansion"]),
    ]
    for raid, opt, reason, evs, decider, phase, dref, subsys, topic, reopens in ras:
        cmd = [
            "rejected-alt", "add", raid,
            "--option", opt, "--reason", reason,
            "--decider", decider, "--phase", phase,
            "--decision-ref", dref, "--subsystem", subsys, "--topic", topic,
            "--role", "reviewer", "--actor", "ingest.reviewer",
            "--rationale", f"Record rejected alternative {raid}"
        ]
        for e in evs:
            cmd.extend(["--evidence-ref", e])
        for r in reopens:
            cmd.extend(["--reopen-condition", r])
        sot(cmd, label=f"ra {raid}")

    print(f"{len(ras)} rejected alternatives recorded.")

    # 7. Conflicts raised as explicit issues (issue.raised) — matching conflicted field_provenance!
    conflicts = [
        ("issue.conflict_o2_spec_1_vs_5ppmv", "Conflict: Export CO2 O2 Limit (<=1 ppmv in P12/P13/P15 vs <=5 ppmv in P01/P02/P08)",
         {"severity": "high", "kind": "conflict", "affected_entities": ["spec.co2_export", "system.offshore_wells", "system.compression_conditioning"],
          "competing_values": [
              {"value": "<= 1 ppmv (0.000001 mol frac)", "sources": ["P12 p.17", "P13 p.24", "P15 pp.60, 88"]},
              {"value": "<= 5 ppmv (late-FEED relaxation)", "sources": ["P01 p.47", "P02 pp.82, 146", "P08 pp.22, 29"]}
          ],
          "notes": "O2 removal reactor design impact of relaxing from 1 to 5 ppmv deferred to Execute phase (P02 p.82)."},
         ["document:P01.pdf#p47", "document:P12.pdf#p17", "document:P13.pdf#p24", "document:P15.pdf#p88"]),
        ("issue.conflict_wwtp_bdep_vs_d06", "Conflict: WWTP Acid Wash Treatment (P02 BDEP On-Site Bio-Treater vs P09 Decision 6 Offsite Incineration)",
         {"severity": "high", "kind": "conflict", "affected_entities": ["system.capture_plant", "doc.p02", "doc.p04"],
          "competing_values": [
              {"value": "Complex on-site bio-treater WWTP including amine acid wash effluent", "sources": ["P02 p.104", "P04 p.217 (HOLD 2)"]},
              {"value": "Simplified WWTP + offsite UK incineration of acid wash effluent", "sources": ["P09 p.9", "P08 p.22"]}
          ],
          "notes": "P09 p.9 explicitly notes P02 (BDEP 11.003) was not updated for this late-FEED decision."},
         ["document:P02.pdf#p104", "document:P09.pdf#p9", "document:P08.pdf#p22"]),
        ("issue.conflict_gt13_upgrade_bdep", "Conflict: GT13 Upgrade (P18 BDEP App 2 Baseline vs P09 Decision 4 CMF+/SP7 Upgrade)",
         {"severity": "medium", "kind": "conflict", "affected_entities": ["system.power_plant", "doc.p18"],
          "competing_values": [
              {"value": "Engineering FEED baseline without GT13 CMF+/SP7 upgrade", "sources": ["P18 (BDEP Appendix 2)"]},
              {"value": "GT13 CMF+ & SP7 upgrade approved 08-Oct-2015 (PCF D026)", "sources": ["P09 p.19", "P08 p.22"]}
          ]},
         ["document:P08.pdf#p22", "document:P09.pdf#p19"]),
        ("issue.conflict_co2_export_flowrate", "Conflict: Maximum Export CO2 Mass Flowrate (137 vs 138 vs 138.3 t/h; Normal 128.3 t/h)",
         {"severity": "medium", "kind": "conflict", "affected_entities": ["system.compression_conditioning", "spec.co2_export"],
          "competing_values": [
              {"value": "128.3 t/h (normal operating case)", "sources": ["P01 p.6", "P02 p.13", "P08 p.72"]},
              {"value": "137 t/h (Design Load Max Case)", "sources": ["P01 p.46 Table 5-3"]},
              {"value": "138 t/h (max dense phase CO2 flowrate)", "sources": ["P02 p.127", "P16 p.29"]},
              {"value": "138.3 t/h (Compressor Output Flow Rate)", "sources": ["P08 p.29 Table 2-4"]}
          ]},
         ["document:P01.pdf#p46", "document:P02.pdf#p127", "document:P08.pdf#p29"]),
        ("issue.conflict_well_count_roles", "Conflict: Well Count Role Terminology (P09 'four injection wells' vs P01/P08/P13 '3 injectors + 1 monitoring well')",
         {"severity": "low", "kind": "conflict", "affected_entities": ["system.offshore_wells"],
          "competing_values": [
              {"value": "4 injection wells ('Reduce from five injection wells to four')", "sources": ["P09 p.19 Table A-1"]},
              {"value": "4 worked-over wells = 3 CO2 injectors + 1 monitoring well (GYA03); 5th well abandoned", "sources": ["P01 p.21", "P08 p.42", "P13 p.8", "P20 p.11"]}
          ]},
         ["document:P09.pdf#p19", "document:P08.pdf#p42", "document:P13.pdf#p8"]),
        ("issue.conflict_design_life_p15_10yr", "Conflict: Legacy 10-Year Injection Period in P15 Geomechanical Model vs 15-Year Design Life",
         {"severity": "low", "kind": "conflict", "affected_entities": ["system.goldeneye_storage", "system.om_economics"],
          "competing_values": [
              {"value": "10-year CO2 injection period (geomechanical conditioning)", "sources": ["P15 p.56"]},
              {"value": "15-year design & injection life (PCF D018)", "sources": ["P09 p.19", "P01 p.13", "P15 pp.9, 100"]}
          ]},
         ["document:P15.pdf#p56", "document:P09.pdf#p19"]),
        ("issue.conflict_availability_p16", "Conflict: End-to-End Availability in P16 p.29 (86% +/- 1% in Table 5-2 vs 83.3% / 304 days in text)",
         {"severity": "low", "kind": "conflict", "affected_entities": ["system.om_economics"],
          "competing_values": [
              {"value": "86% +/- 1% (Table 5-2 header alongside 304 days and 17% / 61 days losses)", "sources": ["P16 p.29 Table 5-2"]},
              {"value": "83.3% annualised average over 15-year life (304/365 = 83.3%)", "sources": ["P16 p.29", "P08 p.75"]}
          ]},
         ["document:P16.pdf#p29", "document:P08.pdf#p75"]),
    ]
    sev_map = {"high": "error", "medium": "warning", "low": "info"}
    for iid, title, data, evs in conflicts:
        payload = {
            "summary": title,
            "affects": data["affected_entities"],
            "severity": sev_map[data["severity"]],
            "details": {"kind": "conflict", "competing_values": data["competing_values"], "notes": data.get("notes", "")}
        }
        cmd = [
            "propose", "--type", "issue.raised", "--subject", iid,
            "--role", "admin", "--actor", "ingest.lead", "--status", "Preliminary",
            "--title", title, "--rationale", f"Raise cross-document conflict {iid}",
            "--payload", json.dumps(payload)
        ]
        for e in evs:
            cmd.extend(["--evidence", e])
        sot(cmd, label=f"issue {iid}")

    print(f"{len(conflicts)} conflict issues raised.")

    # 9. Subsystem Maturity (sot.py maturity set) — set BEFORE holds so holds don't block maturity writes!
    maturities = [
        ("system.power_plant", "feed_complete_hazop", ["HAZID", "HAZOP_29_nodes_415_actions", "Asset_Life_Extension_Survey"]),
        ("system.capture_plant", "feed_complete_hazop", ["HAZID", "HAZOP_44_nodes_594_actions", "TCM_Mongstad_DC201_Pilot"]),
        ("system.compression_conditioning", "feed_complete_hazop", ["HAZID", "HAZOP_44_nodes_594_actions"]),
        ("system.offshore_pipeline", "feed_complete_hazop", ["HAZID", "HAZOP_3_nodes_35_actions", "HDD_Geotech_Survey", "HC_Freeing_2013"]),
        ("system.methanol_system", "feed_complete_hazop", ["HAZID", "HAZOP_3_nodes_28_actions"]),
        ("system.goldeneye_platform", "feed_complete_hazop", ["HAZID", "HAZOP_7_nodes_75_actions"]),
        ("system.offshore_wells", "feed_complete_hazop", ["Well_Concept_Select_K02", "WFS_K02", "WTS_K03"]),
        ("system.goldeneye_storage", "feed_complete_hazop", ["Storage_Development_Plan_K03", "Geomechanical_Model", "MMV_Plan"]),
        ("system.metering_allocation", "feed_partial_hazid", ["Metering_Strategy_K03"]),
        ("system.relief_vent", "feed_complete_hazop", ["Relief_Flare_Vent_Study_K03"]),
    ]
    for subsys, lvl, gates in maturities:
        cmd = [
            "maturity", "set", subsys, "--level", lvl,
            "--role", "reviewer", "--actor", "ingest.reviewer",
            "--rationale", f"Record end-of-FEED maturity level ({lvl}) and completed gates for {subsys} (P08 pp.79-80)",
            "--evidence", "document:P08.pdf#p79"
        ]
        for g in gates:
            cmd.extend(["--gate", g])
        sot(cmd, label=f"maturity {subsys}")

    print(f"{len(maturities)} subsystem maturity records set.")

    # 10. Entity Aliases (sot.py alias add) — set BEFORE holds!
    aliases = [
        ("system.power_plant", ["GT13", "PPS", "ST20", "Peterhead_Power_Station"]),
        ("system.capture_plant", ["CCP", "Cansolv", "WWTP"]),
        ("system.compression_conditioning", ["CCCC", "CO2_Compressor"]),
        ("spec.co2_export", ["CO2_Spec", "Export_CO2"]),
        ("system.offshore_pipeline", ["Goldeneye_Pipeline", "SSIV", "HDD_Landfall"]),
        ("system.offshore_wells", ["GYA01", "GYA03", "Goldeneye_Wells"]),
        ("system.goldeneye_storage", ["Goldeneye_Store", "Captain_Sandstone"]),
        ("doc.p01", ["BoD", "KKD_11.001"]),
        ("doc.p02", ["BDEP", "KKD_11.003"]),
        ("doc.p09", ["FEED_Decision_Register", "KKD_11.020"]),
    ]
    for eid, als in aliases:
        sot([
            "alias", "add", eid, *als,
            "--role", "admin", "--actor", "ingest.lead",
            "--rationale", f"Register common engineering aliases for {eid}",
            "--evidence", "document:P01.pdf#p1"
        ], label=f"alias {eid}")

    print(f"Aliases added for {len(aliases)} entities.")

    # 8. Interfaces between parties (sot.py interface add)
    interfaces = [
        ("if.pps_cccc_flue_gas_steam", "Peterhead Power Station <-> CCCC Plant Battery Limit (SSE vs Shell)",
         ["SSE_Generation", "Shell_UK_CCCC"], ["system.power_plant", "system.capture_plant"],
         "Peterhead Power Station Battery Limit (GT13 flue gas, ST20 LP/MP steam, 275kV, cooling water, 170m stack)",
         ["SCR NOx abatement system", "Booster fan & flue gas damper isolation"]),
        ("if.cccc_pipeline_export", "CCCC Plant <-> Offshore CO2 Export Pipeline (Onshore EPC vs Pipeline EPCI)",
         ["Shell_Onshore_CCCC_EPC", "Landfall_Pipeline_Subsea_EPCI"], ["spec.co2_export", "system.compression_conditioning", "system.offshore_pipeline"],
         "Peterhead Compression Discharge Battery Limit (121 bara, 25 degC, Coriolis custody meter)",
         ["Compressor discharge pressure control & HIPPS/PSV protection", "Coriolis Tier 4 custody transfer meter"]),
        ("if.pipeline_goldeneye_platform", "Offshore CO2 Pipeline <-> Goldeneye Platform Topsides (Pipeline EPCI vs Offshore EPC)",
         ["Landfall_Pipeline_Subsea_EPCI", "Offshore_Platform_EPC"], ["system.offshore_pipeline", "system.goldeneye_platform"],
         "Goldeneye 20-inch riser tie-in weld upstream of new platform ESDV + new SSIV & J-Tube J2 umbilical",
         ["New Subsea Isolation Valve (SSIV) with RO bypass", "New top-of-riser platform ESDV"]),
        ("if.platform_wells_xmas_trees", "Goldeneye Platform Topsides <-> Injection Wells (Offshore EPC vs Wells ISC)",
         ["Offshore_Platform_EPC", "Wells_Integrated_Services_Contractor"], ["system.goldeneye_platform", "system.offshore_wells"],
         "Well Christmas Trees flanged spool piece downstream of choke valves (GYA01/03/04/05)",
         ["Wellhead low-temp Xmas tree & choke valve", "Subsurface Safety Valve (SSSV)"]),
        ("if.st_fergus_methanol", "St Fergus Methanol Supply <-> Goldeneye Platform (Shell St Fergus vs Offshore EPC)",
         ["Shell_St_Fergus_Terminal", "Offshore_Platform_EPC"], ["system.methanol_system", "system.goldeneye_platform"],
         "Tie-in to existing 4-inch methanol riser upstream of new ESDV (240 barg / 1500#)",
         ["New 4-inch riser ESDV", "St Fergus methanol injection pumps & pressure protection"]),
        ("if.project_decc_cfd_sepa", "Project SPV <-> UK Regulators (Shell/SPV vs DECC OCCS & SEPA)",
         ["Shell_PCCS_SPV", "DECC_OCCS_SEPA"], ["system.metering_allocation"],
         "CfD Clean Electricity Output & EU ETS Tier 4 / PPC Regulatory Metering Boundaries",
         ["275kV fiscal electricity meter", "EU ETS Tier 4 Coriolis CO2 transfer meter"]),
    ]
    for ifid, title, parties, targets, point, devs in interfaces:
        cmd = [
            "interface", "add", ifid, "--title", title, "--point", point,
            "--role", "reviewer", "--actor", "ingest.reviewer",
            "--rationale", f"Register multi-party interface boundary {ifid}",
            "--evidence", "document:P01.pdf#p1"
        ]
        for p in parties:
            cmd.extend(["--party-name", p])
        for t in targets:
            cmd.extend(["--target", t])
        for d in devs:
            cmd.extend(["--protective-device", d])
        sot(cmd, label=f"interface {ifid}")

    print(f"{len(interfaces)} interfaces registered.")

    # 11. First-Class Holds & Open Items (sot.py hold add) — placed AFTER entity/maturity/alias writes
    holds = [
        ("hold.o2_reactor_5ppmv_impact", "HOLD", "spec.co2_export", "Onshore CCCC EPC Process Lead", "Detailed Design",
         "P02 p.82 / P08 p.22: Assess impact of late-FEED O2 relaxation (<1 to <5 ppmv) on oxygen removal reactor design."),
        ("hold.aldehydes_tcm_impact", "HOLD", "spec.co2_export", "Shell Capture & Subsurface Leads", "Detailed Design",
         "P08 p.30: Study unexpected TCM Mongstad trace acetaldehyde (<95 ppmv) and formaldehyde (<0.15 ppmv) impacts on O2 catalyst, mol sieve, and Goldeneye reservoir."),
        ("hold.wwtp_effluent_streams", "HOLD", "system.capture_plant", "Onshore CCCC EPC Process Lead", "Detailed Design",
         "P04 p.217 (HOLD 2 on WWTP discharge streams 486/487) + P09 p.9: Update BDEP for late-FEED WWTP simplification and offsite acid wash incineration."),
        ("hold.intelligent_pigging_execute", "HOLD", "system.offshore_pipeline", "Pipeline EPCI Integrity Lead", "Execute (Pre-Start-Up)",
         "P09 p.10 / P02 p.122: Execute deferred GBP 4M UT+MFL intelligent pigging of existing 20-inch Goldeneye pipeline to confirm wall thickness and baseline integrity."),
        ("hold.cfd_eu_ets_metering_uncertainty", "HOLD", "system.metering_allocation", "Shell Metering & Commercial Lead", "Detailed Design",
         "P17 pp.26, 34 / P08 p.22: Finalise DECC CfD metering fault uncertainty limits and confirm EU ETS flue-gas measurement accuracy."),
        ("hold.mol_sieve_vendor_selection", "TBC", "system.compression_conditioning", "Onshore CCCC EPC Process Lead", "Detailed Design",
         "P02 p.82: Final selection of molecular sieve dehydration vendor bed type deferred to Detailed Design."),
        ("hold.gt13_275kv_cable_replacement", "HOLD", "system.power_plant", "SSE Power Plant Electrical Lead", "Detailed Design",
         "P08 p.22 / P09 p.19: Complete GT13 275 kV export cable replacement/debottlenecking and update P18 BDEP Appendix 2 for CMF+/SP7 upgrade."),
        ("hold.co2_intervention_rig_qualification", "TBD", "system.offshore_wells", "Shell Wells Engineering Lead", "Execute",
         "P10 p.28: Modification scope to qualify an offshore drilling rig for pure CO2 well intervention is currently undefined."),
        ("hold.solvent_reach_registration", "HOLD", "system.capture_plant", "Shell Cansolv Regulatory Lead", "Execute (Pre-Commissioning)",
         "P10 p.29: Align REACH chemical registration dossier and eMSDS for Cansolv DC201 solvent with PCCS Execute timeline."),
        ("hold.hdd_geological_risk_contingency", "TBC", "system.offshore_pipeline", "Landfall EPCI Lead", "Execute",
         "P09 pp.9-10: Significant weathered granite geological risk remains at Peterhead HDD landfall; open-cut contingency retained in EPCI."),
        ("hold.platform_diesel_spof", "TBD", "system.goldeneye_platform", "Offshore Platform EPC Lead", "Detailed Design",
         "P16 p.29: Single diesel storage tank on Goldeneye platform identified as potential single point of failure (SPoF) for power generation availability."),
    ]
    for hid, hkind, blk, owner, cphase, reason in holds:
        sot([
            "hold", "add", hid, "--blocks", blk, "--owner", owner,
            "--hold-kind", hkind, "--closure-phase", cphase, "--reason", reason,
            "--role", "reviewer", "--actor", "ingest.reviewer",
            "--rationale", f"Register {hkind} {hid} blocking {blk}",
            "--evidence", "document:P08.pdf#p22"
        ], label=f"hold {hid}")

    print(f"{len(holds)} holds & open items registered.")

    # Summary of any friction
    if FRICTION_EVENTS:
        print(f"\nFRICTION EVENTS ENCOUNTERED: {len(FRICTION_EVENTS)}", file=sys.stderr)
    else:
        print("\nIngestion completed with 0 fatal errors.")


if __name__ == "__main__":
    main()
