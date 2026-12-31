#!/usr/bin/env python3
"""Run UC-02 Rev A ingestion & extraction on the public One Earth Energy FEED Process Design Basis (OSTI 3022392)."""
import json
import os
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

import sot  # noqa: E402
from sot_pkg.commit_gate import commit_events_locked  # noqa: E402
from sot_pkg.core import cached_state, set_root  # noqa: E402
from sot_pkg.req_quality import sha256_text  # noqa: E402
from sot_pkg.source_diff import compute_coverage_report, parse_source_document, sha256_file  # noqa: E402
from sot_pkg.store_init import init_store  # noqa: E402

PDF_PATH = REPO_ROOT / "fixtures" / "v3" / "one-earth" / "rev-a" / "one-earth-pdb-rev-a.pdf"
STORE_DIR = REPO_ROOT / "fixtures" / "v3" / "one-earth" / "store"
DOC_ID = "document.oee-pdb"
REV = "Rev A"


def _find_clause(parsed, section_sub, needle):
    """Locate a verbatim clause in parsed PDF matching section substring and text needle."""
    for s in parsed["sections"]:
        if section_sub.lower() in s["name"].lower():
            for c in s["clauses"]:
                if needle.lower() in c["quote"].lower():
                    return {
                        "doc_id": DOC_ID,
                        "revision": REV,
                        "section": s["name"],
                        "page": c["page"],
                        "line_start": c["line_start"],
                        "line_end": c["line_end"],
                        "quote": c["quote"],
                        "quote_sha256": sha256_text(c["quote"]),
                    }
    raise RuntimeError(f"Could not find needle {needle!r} in section matching {section_sub!r}")


def build_one_earth_store(store_dir=STORE_DIR, pdf_path=PDF_PATH):
    """Create a fresh v3 store, register OEE PDB Rev A, extract all normative requirements and clarification queries."""
    store_dir = Path(store_dir)
    if store_dir.exists():
        shutil.rmtree(store_dir)
    init_store(str(store_dir), name="oee-co2-feed", title="One Earth Energy CO2 Capture & Injection FEED")

    # Enable v3 mode in manifest.json
    mpath = store_dir / "manifest.json"
    mdoc = json.loads(mpath.read_text(encoding="utf-8"))
    mdoc["schema_version"] = "3.0"
    mdoc["v3_enabled"] = True
    mdoc["store_id"] = "oee-co2-feed"
    mdoc["layers"] = ["regulation", "codes_and_standards", "company_standards", "project_basis_of_design", "discipline_criteria"]
    mdoc["floor_layers"] = ["regulation", "codes_and_standards"]
    mpath.write_text(json.dumps(mdoc, indent=2) + "\n", encoding="utf-8")

    set_root(str(store_dir))
    parsed = parse_source_document(str(pdf_path))
    digest, nbytes = sha256_file(str(pdf_path))
    sections = [s["name"] for s in parsed["sections"]]

    # 1. Register controlled source Rev A (evidence + document)
    reg_events = [
        {
            "type": "entity.created",
            "subject": "evidence.oee-pdb.rev-a",
            "role": "contributor",
            "actor": "extraction-agent",
            "rationale": "Register One Earth Energy FEED Process Design Basis Rev A (OSTI 3022392) as controlled source evidence",
            "status": "Preliminary",
            "evidence": [{"kind": "document", "ref": str(pdf_path), "sha256": digest}],
            "payload": {
                "kind": "evidence",
                "title": "One Earth Energy FEED Process Design Basis (Rev A, OSTI 3022392)",
                "data": {
                    "evidence_type": "client_source",
                    "claim": "Authoritative client Process Design Basis Rev A for One Earth Energy CO2 FEED",
                    "artifact": {"sha256": digest, "uri": str(pdf_path), "mime": "application/pdf", "bytes": nbytes},
                    "bindings": [{"kind": "document_revision", "doc_id": DOC_ID, "revision": REV}],
                    "state": "active",
                },
            },
        },
        {
            "type": "entity.created",
            "subject": DOC_ID,
            "role": "contributor",
            "actor": "extraction-agent",
            "rationale": "Register controlled source document.oee-pdb at Rev A",
            "status": "Preliminary",
            "evidence": [{"kind": "document", "ref": "evidence.oee-pdb.rev-a"}],
            "payload": {
                "kind": "document",
                "title": "One Earth Energy FEED Process Design Basis (DOE-UIUC-0031892-12)",
                "data": {
                    "controlled_source": True,
                    "latest_revision": REV,
                    "revisions": {
                        REV: {
                            "revision": REV,
                            "source_path": str(pdf_path),
                            "sha256": digest,
                            "bytes": nbytes,
                            "page_count": parsed["page_count"],
                            "sections": sections,
                            "evidence_id": "evidence.oee-pdb.rev-a",
                        }
                    },
                },
            },
        },
    ]
    commit_events_locked(reg_events)

    # 2. Extract every normative obligation with verbatim clause_pointer, typed units, rationale, and verification_method
    req_specs = [
        # INTRODUCTION
        ("req.oee.annual-co2-capacity", "INTRODUCTION", "458,000 metric tons",
         "The surface facility shall compress and dehydrate up to 458,000 tonnes/year of CO2.",
         [{"field": "annual_co2_capacity", "op": "<=", "value": 458000, "unit": "tonnes/year"}],
         "analysis", "Annual capture and injection capacity basis from OEE ethanol plant."),
        ("req.oee.operating-days", "INTRODUCTION", "355 operating days/year",
         "Facility operating basis shall assume 355 operating days/year.",
         [{"field": "operating_days_per_year", "op": "==", "value": 355, "unit": "days/year"}],
         "analysis", "Basis for daily throughput and annual operating cost calculations."),
        ("req.oee.no-oxygen-removal", "INTRODUCTION", "without the removal of oxygen",
         "The plant shall meet injection-grade CO2 specifications without oxygen removal from source CO2.",
         [], "inspection", "Process scope excludes catalytic deoxygenation.",
         "Process flow diagram and equipment list confirm no O2 removal unit is included."),

        # General Facility Design
        ("req.oee.blower-discharge-pressure", "General Facility Design", "up to approximately 15 psig",
         "The multistage centrifugal blower shall compress feed gas up to 15 psig.",
         [{"field": "blower_discharge_pressure", "op": "<=", "value": 15, "unit": "psig"}],
         "analysis", "Provides suction boost from fermenter scrubber to reciprocating compressor."),
        ("req.oee.compressor-stages", "General Facility Design", "five-stage reciprocating compressor",
         "Feed gas shall be compressed to injection pressure using a 5-stage reciprocating compressor.",
         [{"field": "compressor_stage_count", "op": "==", "value": 5, "unit": "stages"}],
         "inspection", "Selected compression train architecture for supercritical CO2 delivery."),
        ("req.oee.teg-after-4th-stage", "General Facility Design", "After the 4th stage of compression",
         "TEG dehydration shall be located after the 4th compression stage.",
         [{"field": "dehydration_stage_location", "op": "==", "value": 4, "unit": "stage"}],
         "inspection", "Minimizes capital/operating cost and avoids excessive TEG solubility losses after 5th stage."),
        ("req.oee.downstream-carbon-steel", "General Facility Design", "constructed from carbon steel",
         "TEG dehydration shall dry CO2 sufficiently for downstream equipment to use carbon steel.",
         [], "analysis", "Prevents carbonic acid corrosion in downstream piping and injection pipeline.",
         "Dehydrated CO2 water dew point stays below free-water condensation across downstream operating envelope."),
        ("req.oee.rotating-equipment-indoors", "General Facility Design", "located indoors",
         "Major rotating equipment and associated separators and heat exchangers shall be located indoors.",
         [], "inspection", "Weather protection and maintenance access for major compression train.",
         "Plot plan and building layout show major rotating equipment, separators, and exchangers enclosed indoors."),
        ("req.oee.heat-tracing-insulation", "General Facility Design", "require heat tracing and insulation",
         "All liquid-containing vessels and outdoor lines shall have heat tracing and insulation.",
         [], "inspection", "Freeze protection for Illinois winter heating dry-bulb conditions (3.0 °F).",
         "Piping and vessel schedules specify heat tracing and insulation on 100% of outdoor lines and liquid vessels."),
        ("req.oee.blower-near-fermenters", "General Facility Design", "located close to the fermenters",
         "The low-pressure blower and associated knockouts shall be located close to the fermenters.",
         [], "inspection", "Enables reuse of condensed water in the ethanol plant.",
         "Plot plan places blower and knockout drums adjacent to fermenter scrubber with condensate return."),
        ("req.oee.non-classified-area", "General Facility Design", "non-classified area",
         "The CO2 compression and dehydration facility shall be sited in a non-classified electrical area.",
         [], "inspection", "Defines electrical area classification for motor and switchgear design.",
         "Hazardous area classification drawing confirms non-classified designation."),

        # Table 1. Ambient Conditions
        ("req.oee.ambient-cooling-wet-bulb", "Table 1", "78.2",
         "Site design cooling wet-bulb temperature shall be 78.2 °F.",
         [{"field": "wet_bulb_temperature", "op": "==", "value": 78.2, "unit": "degF"}],
         "analysis", "ASHRAE 1% cooling wet-bulb basis for cooling tower and heat exchanger sizing."),
        ("req.oee.ambient-cooling-dry-bulb", "Table 1", "90.4",
         "Site design cooling dry-bulb temperature shall be 90.4 °F.",
         [{"field": "dry_bulb_temperature", "op": "==", "value": 90.4, "unit": "degF"}],
         "analysis", "ASHRAE 1% cooling dry-bulb basis for air coolers and motors."),
        ("req.oee.ambient-heating-dry-bulb", "Table 1", "3.0",
         "Site design heating dry-bulb temperature shall be 3.0 °F.",
         [{"field": "heating_dry_bulb_temperature", "op": "==", "value": 3.0, "unit": "degF"}],
         "analysis", "ASHRAE 99% winter heating dry-bulb basis for heat tracing and winterization."),
        ("req.oee.site-elevation", "Table 1", "751",
         "Site design elevation shall be 751 ft.",
         [{"field": "elevation", "op": "==", "value": 751, "unit": "ft"}],
         "analysis", "Champaign/Gibson City elevation affecting air density and blower performance."),
        ("req.oee.site-atm-pressure", "Table 1", "14.30",
         "Site design atmospheric pressure shall be 14.30 psia.",
         [{"field": "atmospheric_pressure", "op": "==", "value": 14.30, "unit": "psia"}],
         "analysis", "Local barometric pressure basis for compressor suction and gauge conversions."),

        # Table 2. Utilities
        ("req.oee.new-cooling-capacity", "Table 2", "No additional cooling tower capacity",
         "The project shall provide dedicated process cooling capacity for interstage and dehydration cooling.",
         [], "inspection", "No spare cooling tower capacity is available at the existing OEE site.",
         "Utility balance and equipment list include new cooling tower or air-cooled exchanger capacity."),
        ("req.oee.electrical-motors-4160v", "Table 2", "4,160",
         "Major rotating equipment motors shall be designed for 4,160 VAC with new switchgear and substation.",
         [{"field": "major_motor_voltage", "op": "==", "value": 4160, "unit": "VAC"}],
         "inspection", "Site electrical distribution basis for large compressor/blower motor loads."),
        ("req.oee.instrument-air-pressure", "Table 2", "100 psig",
         "Dry instrument air shall be supplied between 60 psig and 100 psig.",
         [{"field": "instrument_air_pressure_min", "op": ">=", "value": 60, "unit": "psig"},
          {"field": "instrument_air_pressure_max", "op": "<=", "value": 100, "unit": "psig"}],
         "inspection", "Required for control valves and actuated on/off valves."),

        # Table 3. CO2 Source Composition
        ("req.oee.feed-co2-dry-molpct", "Table 3", "Carbon Dioxide",
         "Design feed composition shall use 99.38 mol% CO2 (dry basis) and 95.90 mol% CO2 (water-saturated).",
         [{"field": "feed_co2_dry_molpct", "op": "==", "value": 99.38, "unit": "mol%"}],
         "analysis", "Process simulation basis derived from 12 Airborne Labs bag measurements."),
        ("req.oee.feed-o2-peak", "Table 3", "Oxygen",
         "Design feed composition shall use peak oxygen concentration of 0.130 mol% (dry basis).",
         [{"field": "feed_o2_dry_molpct", "op": "==", "value": 0.130, "unit": "mol%"}],
         "analysis", "Peak O2 concentration (1,300 ppmv) governs compression and phase behavior."),
        ("req.oee.feed-water-saturated", "Table 3", "3.502",
         "Feed gas shall be modeled as water-saturated at 3.502 mol% water at inlet conditions.",
         [{"field": "feed_water_molpct", "op": "==", "value": 3.502, "unit": "mol%"}],
         "analysis", "Water saturation load determines knockout and TEG dehydration sizing."),

        # Table 4. Source Gas Conditions
        ("req.oee.inlet-pressure", "Table 4", "in. H2O gauge",
         "Normal and minimum CO2 source gas inlet pressure shall be 0 in. H2O gauge.",
         [{"field": "inlet_pressure", "op": "==", "value": 0, "unit": "in_H2O_g"}],
         "analysis", "CO2 scrubber outlet pressure basis for blower suction sizing."),
        ("req.oee.inlet-temperature", "Table 4", "80",
         "Normal and minimum CO2 source gas inlet temperature shall be 80 °F.",
         [{"field": "inlet_temperature", "op": "==", "value": 80, "unit": "degF"}],
         "analysis", "Scrubber outlet temperature basis for water saturation and blower duty."),

        # CO2 Production Specifications & Table 5. Delivery Requirements
        ("req.oee.normal-total-flow", "Table 5", "1,314 MTD",
         "The facility shall process a normal total inlet flow rate of 1,314 MTD (25.6 MMSCFD; 1,290 MTD CO2).",
         [{"field": "normal_total_flow_mtd", "op": "==", "value": 1314, "unit": "MTD"},
          {"field": "normal_co2_flow_mtd", "op": "==", "value": 1290, "unit": "MTD"}],
         "analysis", "Normal plant design capacity at 60 °F, 14.7 psia."),
        ("req.oee.minimum-total-flow", "Table 5", "657 MTD",
         "The facility shall turndown to a minimum total inlet flow rate of 657 MTD (12.8 MMSCFD; 645 MTD CO2).",
         [{"field": "minimum_total_flow_mtd", "op": "==", "value": 657, "unit": "MTD"}],
         "analysis", "50% turndown basis for compressor and dehydration operability."),
        ("req.oee.max-delivery-pressure", "Table 5", "1,500 psig",
         "Rotating equipment shall be sized to deliver CO2 to the injection wellhead at up to 1,500 psig maximum.",
         [{"field": "max_delivery_pressure", "op": "<=", "value": 1500, "unit": "psig"}],
         "analysis", "Maximum wellhead delivery pressure rating for compression train."),
        ("req.oee.min-supercritical-pressure", "Table 5", "1,057 psig",
         "Injection pipeline operating pressure shall remain above the 1,057 psig critical pressure floor.",
         [{"field": "min_operating_pressure", "op": ">=", "value": 1057, "unit": "psig"}],
         "analysis", "Avoids two-phase operation in the injection pipeline and injection well."),
        ("req.oee.max-pipeline-inlet-temp", "Table 5", "120 °F",
         "Maximum CO2 temperature at inlet to the injection pipeline shall not exceed 120 °F.",
         [{"field": "max_pipeline_inlet_temp", "op": "<=", "value": 120, "unit": "degF"}],
         "analysis", "Protects pipeline coating and maintains dense-phase injection properties."),
        ("req.oee.max-water-content-limit", "CO2 Production Specifications", "30 lb/MMscf",
         "Injected CO2 water content shall not exceed the 30 lb/MMscf maximum limit.",
         [{"field": "water_content_limit", "op": "<=", "value": 30, "unit": "lb/MMscf"}],
         "analysis", "Hard corrosion/hydrate protection limit for supercritical CO2 transport."),
        ("req.oee.typical-water-content-target", "Table 5", "10 lb/MMscf",
         "TEG dehydration shall target a typical outlet water content of 10 lb/MMscf (211 ppmv).",
         [{"field": "water_content_target", "op": "<=", "value": 10, "unit": "lb/MMscf"}],
         "analysis", "Normal dehydration operating margin well inside the 30 lb/MMscf limit."),

        # Process Control and Monitoring Requirements
        ("req.oee.existing-control-system", "Process Control and Monitoring Requirements", "existing control system",
         "The CO2 facility shall integrate with OEE's existing control system for 24/7 monitoring.",
         [], "demonstration", "Operations philosophy using existing OEE control room staff.",
         "Control architecture integrates all CO2 facility alarms and HMI screens into existing OEE DCS."),

        # Reliability and Operability Requirements
        ("req.oee.no-major-sparing", "Reliability and Operability Requirements", "Major rotating equipment will not be spared",
         "Major rotating equipment shall not be spared.",
         [], "inspection", "Capital cost basis for FEED equipment list.",
         "Equipment list shows single-train unspared blower and reciprocating compressor."),
        ("req.oee.minor-equipment-spared", "Reliability and Operability Requirements", "cooling water pumps and filters",
         "Higher-maintenance minor equipment including cooling water pumps and filters shall be spared.",
         [], "inspection", "Maintains 355 days/year availability without shutting down main compression train.",
         "Equipment list includes 2x100% or N+1 sparing for cooling water pumps and filter assemblies."),
        ("req.oee.unattended-operation", "Reliability and Operability Requirements", "operate unattended",
         "The CO2 processing and injection facility shall be designed for continuous unattended operation.",
         [], "demonstration", "Minimizes incremental operator staffing at the ethanol plant.",
         "Automated startup/shutdown interlocks and remote monitoring require only routine periodic operator rounds."),
    ]

    req_events = []
    for item in req_specs:
        rid, sec_sub, needle, stmt, constraints, vmethod, rat = item[:7]
        acc = item[7] if len(item) > 7 else ""
        cp = _find_clause(parsed, sec_sub, needle)
        data = {
            "statement": stmt,
            "authority_level": "project_basis_of_design",
            "lifecycle_state": "proposed",
            "verification_method": vmethod,
            "rationale": rat,
            "clause_pointer": cp,
            "constraints": constraints,
        }
        if acc:
            data["acceptance_criterion"] = acc
        req_events.append({
            "type": "requirement.defined",
            "subject": rid,
            "role": "contributor",
            "actor": "extraction-agent",
            "rationale": rat,
            "status": "Preliminary",
            "evidence": [{"kind": "document", "ref": f"{DOC_ID}:{REV}:p{cp['page']}"}],
            "payload": {"title": rid, "data": data},
        })
    commit_events_locked(req_events)

    # 3. Raise clarification queries for internal discrepancy and ambiguities (never silently guess!)
    cp_633 = _find_clause(parsed, "CO2 Production Specifications", "633 ppmv")
    cp_663 = _find_clause(parsed, "Table 5", "663 ppmv")
    cp_tmin = _find_clause(parsed, "Table 5", "To be supplied by ISGS")
    cp_dehy = _find_clause(parsed, "General Facility Design", "indoors or outdoors")
    cp_ct = _find_clause(parsed, "Process Control and Monitoring Requirements", "custody transfer")

    cq_events = [
        {
            "type": "entity.created",
            "subject": "cq.oee.water-content-ppmv-discrepancy",
            "role": "contributor",
            "actor": "extraction-agent",
            "rationale": "Internal discrepancy detected: 633 ppmv (p. 9 prose) vs 663 ppmv (p. 10 Table 5) for 30 lb/MMscf limit",
            "status": "Preliminary",
            "evidence": [{"kind": "document", "ref": f"{DOC_ID}:{REV}:p{cp_633['page']}-p{cp_663['page']}"}],
            "payload": {
                "kind": "clarification_query",
                "title": "Internal discrepancy: 633 ppmv vs 663 ppmv water content limit",
                "data": {
                    "status": "open",
                    "clause_pointer": cp_633,
                    "conflicting_clause_pointer": cp_663,
                    "question": (
                        "Section 'CO2 Production Specifications' (p. 9) states the 30 lb/MMscf maximum water limit as "
                        "'633 ppmv', whereas Table 5 (p. 10) states '30 lb/MMscf or 663 ppmv (limit)'. Note that "
                        "30 lb/MMscf at standard conditions (~21.1 ppmv per lb/MMscf) corresponds to ~633 ppmv "
                        "(consistent with 10 lb/MMscf = 211 ppmv). Please confirm whether 633 ppmv is governing and "
                        "Table 5 contains a typographical error."
                    ),
                },
            },
        },
        {
            "type": "entity.created",
            "subject": "cq.oee.min-wellhead-temp-tbd",
            "role": "contributor",
            "actor": "extraction-agent",
            "rationale": "Minimum injection wellhead temperature is TBD pending ISGS/permitting input",
            "status": "Preliminary",
            "evidence": [{"kind": "document", "ref": f"{DOC_ID}:{REV}:p{cp_tmin['page']}"}],
            "payload": {
                "kind": "clarification_query",
                "title": "TBD minimum temperature at injection wellhead",
                "data": {
                    "status": "open",
                    "clause_pointer": cp_tmin,
                    "question": "Table 5 lists Minimum Temperature at Injection Wellhead as 'To be supplied by ISGS or the injection well design team as a part of permitting.' Please confirm numeric minimum temperature bound and target delivery date.",
                },
            },
        },
        {
            "type": "entity.created",
            "subject": "cq.oee.dehydration-location-preference",
            "role": "contributor",
            "actor": "extraction-agent",
            "rationale": "Dehydration unit indoor vs outdoor placement left to OEE preference",
            "status": "Preliminary",
            "evidence": [{"kind": "document", "ref": f"{DOC_ID}:{REV}:p{cp_dehy['page']}"}],
            "payload": {
                "kind": "clarification_query",
                "title": "Dehydration unit indoor vs outdoor placement preference",
                "data": {
                    "status": "open",
                    "clause_pointer": cp_dehy,
                    "question": "General Facility Design states dehydration equipment may be indoors or outdoors depending on OEE preference. Please confirm indoor vs outdoor basis for plot plan and building sizing.",
                },
            },
        },
        {
            "type": "entity.created",
            "subject": "cq.oee.custody-transfer-flow-meter",
            "role": "contributor",
            "actor": "extraction-agent",
            "rationale": "Custody transfer flow meter stated as 'likely' rather than binding obligation",
            "status": "Preliminary",
            "evidence": [{"kind": "document", "ref": f"{DOC_ID}:{REV}:p{cp_ct['page']}"}],
            "payload": {
                "kind": "clarification_query",
                "title": "Confirm whether custody transfer quality flow meter is mandatory",
                "data": {
                    "status": "open",
                    "clause_pointer": cp_ct,
                    "question": "Process Control and Monitoring Requirements states 'It is likely that a custody transfer quality flow meter will be required on the injection outlet.' Please confirm whether custody-transfer metering (e.g., 45Q tax credit accuracy class) is in FEED scope.",
                },
            },
        },
    ]
    commit_events_locked(cq_events)

    st = cached_state()
    cov = compute_coverage_report(st, DOC_ID, REV)
    return {
        "store_dir": str(store_dir),
        "doc_id": DOC_ID,
        "revision": REV,
        "pdf_sha256": digest,
        "requirement_count": len(req_specs),
        "clarification_query_count": len(cq_events),
        "coverage": cov,
    }


if __name__ == "__main__":
    res = build_one_earth_store()
    print(json.dumps(res, indent=2, ensure_ascii=False))
