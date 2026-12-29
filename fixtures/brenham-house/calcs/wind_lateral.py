#!/usr/bin/env python3
"""Deterministic 2021 IRC R602.10 wall bracing & R802.11 / ASCE 7-16 roof uplift calculator.

Pure stdin->stdout JSON external calculator for house-sot.
Inputs (from SoT binding):
  - structure.framing (wind_vult_mph, exposure_category, gravity_loads.roof_dead_psf, lateral_bracing)
  - envelope.geometry (avg_ceiling_height_ft, stories, slab_perimeter_lf)
  - assembly.roof.cz2a (framing, thermal_params)
  - site.location (city, state, climate_zone)
"""
import json
import math
import sys

TOOL = "wind-lateral"
VERSION = "0.1.0"

# 2021 IRC Table R602.10.3(1) simplified base bracing length (ft) for 1-story roof+ceiling,
# CS-WSP method, Exposure B, 10 ft wall height adjusted separately via Table R602.10.3(2).
# Base table values (ft of CS-WSP bracing) by Vult (mph) and perpendicular braced wall line spacing (ft):
_CS_WSP_BASE_115_B = {
    10: 1.5,
    20: 2.5,
    30: 3.5,
    40: 4.5,
    50: 5.5,
    60: 6.5,
}

# Exposure adjustment factors (2021 IRC Table R602.10.3(2))
_EXPOSURE_BRACING_FACTOR = {"B": 1.00, "C": 1.20, "D": 1.40}
# Wall height adjustment factors for 1-story (2021 IRC Table R602.10.3(2))
_HEIGHT_FACTOR = {8: 0.90, 9: 0.95, 10: 1.10, 11: 1.20, 12: 1.30}

# ASCE 7-16 / 2021 IRC Table R802.11 velocity pressure exposure coeff Kz at 15 ft mean roof height
_KZ_15FT = {"B": 0.57, "C": 0.85, "D": 1.03}

# Standard Simpson Strong-Tie ASD uplift ratings (lb, SYP #2, Cd=1.6)
_CONNECTORS = [
    {"model": "Simpson H2.5A", "uplift_asd_lb": 565, "fasteners": "(10) 8d x 1.5 in nails"},
    {"model": "Simpson H10A", "uplift_asd_lb": 1110, "fasteners": "(18) 8d x 1.5 in nails"},
    {"model": "Simpson H10A-2", "uplift_asd_lb": 1340, "fasteners": "(18) 8d x 1.5 in nails + SDS"},
]


def _interp_base_cs_wsp(spacing_ft: float, vult_mph: float) -> float:
    keys = sorted(_CS_WSP_BASE_115_B.keys())
    s = max(keys[0], min(keys[-1], float(spacing_ft)))
    lo = max(k for k in keys if k <= s)
    hi = min(k for k in keys if k >= s)
    if lo == hi:
        base_115 = _CS_WSP_BASE_115_B[lo]
    else:
        frac = (s - lo) / (hi - lo)
        base_115 = _CS_WSP_BASE_115_B[lo] + frac * (_CS_WSP_BASE_115_B[hi] - _CS_WSP_BASE_115_B[lo])
    # Scale by (Vult / 115)^2 for wind speeds other than 115 mph
    return base_115 * ((float(vult_mph) / 115.0) ** 2)


def _height_adj(wall_h_ft: float) -> float:
    h = int(round(wall_h_ft))
    if h <= 8:
        return 0.90
    if h >= 12:
        return 1.30
    return _HEIGHT_FACTOR.get(h, 1.10)


def run(payload: dict) -> dict:
    inputs = payload.get("entities") or payload.get("inputs") or {}
    framing = (inputs.get("structure.framing") or {}).get("data", {})
    geom = (inputs.get("envelope.geometry") or {}).get("data", {})
    site = (inputs.get("site.location") or {}).get("data", {})

    vult = float(framing.get("wind_vult_mph", 115))
    exposure = str(framing.get("exposure_category", "B")).upper()
    roof_dead_psf = float((framing.get("gravity_loads") or {}).get("roof_dead_psf", 15.0))
    wall_h_ft = float(geom.get("avg_ceiling_height_ft", 10.0))

    lat = framing.get("lateral_bracing") or {}
    method = str(lat.get("bracing_method", "CS-WSP"))
    truss_span_ft = float(lat.get("truss_span_ft", 42.0))
    truss_spacing_in = float(lat.get("truss_spacing_in", 24.0))
    overhang_ft = float(lat.get("overhang_ft", 2.0))
    roof_pitch_rise = float(lat.get("roof_pitch_rise_in_12", 6.0))
    specified_connector = str(lat.get("uplift_connector", "Simpson H2.5A"))
    specified_connector_lb = float(lat.get("uplift_connector_asd_lb", 565.0))
    anchor_bolt_spacing_ft = float(lat.get("anchor_bolt_spacing_ft", 6.0))
    lines_in = lat.get("braced_wall_lines") or []

    exp_factor = _EXPOSURE_BRACING_FACTOR.get(exposure, 1.0)
    h_factor = _height_adj(wall_h_ft)
    # 1.10 multiplier for 6:12 to 8:12 roof eave-to-ridge height (~10.5 ft for 42 ft span @ 6:12)
    ridge_h_ft = (truss_span_ft / 2.0) * (roof_pitch_rise / 12.0)
    ridge_factor = 1.0 if ridge_h_ft <= 10.0 else round(1.0 + 0.02 * (ridge_h_ft - 10.0), 3)

    # Evaluate each braced wall line (2021 IRC R602.10)
    wall_lines = []
    min_bracing_margin_ft = None
    max_bracing_dcr = 0.0
    all_lines_pass = True
    for ln in lines_in:
        lid = ln["id"]
        length_ft = float(ln["length_ft"])
        perp_spacing_ft = float(ln["perp_spacing_ft"])
        provided_ft = float(ln["provided_braced_ft"])
        panel_count = int(ln.get("panel_count", 2))
        base_req_ft = _interp_base_cs_wsp(perp_spacing_ft, vult)
        # Apply height, exposure, and ridge factors; enforce 48 in (4.0 ft) minimum CS-WSP per line
        req_ft = round(max(4.0, base_req_ft * h_factor * exp_factor * ridge_factor), 2)
        dcr = round(req_ft / provided_ft, 3) if provided_ft > 0 else 99.9
        margin_ft = round(provided_ft - req_ft, 2)
        # 2021 IRC R602.10.2.2: minimum 2 braced wall panels on lines > 16 ft
        min_panels_ok = (panel_count >= 2) if length_ft > 16.0 else (panel_count >= 1)
        passes = (provided_ft >= req_ft) and min_panels_ok
        if not passes:
            all_lines_pass = False
        if min_bracing_margin_ft is None or margin_ft < min_bracing_margin_ft:
            min_bracing_margin_ft = margin_ft
        if dcr > max_bracing_dcr:
            max_bracing_dcr = dcr
        wall_lines.append({
            "id": lid,
            "orientation": ln.get("orientation", ""),
            "length_ft": length_ft,
            "perp_spacing_ft": perp_spacing_ft,
            "required_braced_ft": req_ft,
            "provided_braced_ft": provided_ft,
            "margin_ft": margin_ft,
            "panel_count": panel_count,
            "dcr": dcr,
            "passes": passes,
        })

    # Roof truss uplift per ASCE 7-16 / 2021 IRC Table R802.11 (ASD = 0.6 * W - 0.6 * D)
    kz = _KZ_15FT.get(exposure, 0.57)
    kzt = 1.0
    kd = 0.85
    # Ultimate velocity pressure qh (psf) = 0.00256 * Kz * Kzt * Kd * Vult^2
    qh_ult_psf = round(0.00256 * kz * kzt * kd * (vult ** 2), 2)
    # Envelope MWFRS net uplift coeff (GCpf - GCpi) for 6:12 gable roof, enclosed building (~0.90)
    net_uplift_coeff = 0.90 if roof_pitch_rise >= 5.0 else 1.05
    w_uplift_ult_psf = round(qh_ult_psf * net_uplift_coeff, 2)
    # ASD load combination 0.6D + 0.6W (net upward)
    w_uplift_asd_psf = round(0.6 * w_uplift_ult_psf, 2)
    dead_resist_asd_psf = round(0.6 * roof_dead_psf, 2)
    net_uplift_asd_psf = round(max(0.0, w_uplift_asd_psf - dead_resist_asd_psf), 2)

    # Tributary width per bearing wall = half truss span + overhang
    trib_width_ft = (truss_span_ft / 2.0) + overhang_ft
    net_uplift_plf = round(net_uplift_asd_psf * trib_width_ft, 1)
    truss_spacing_ft = truss_spacing_in / 12.0
    uplift_per_truss_lb = round(net_uplift_plf * truss_spacing_ft, 1)

    uplift_dcr = round(uplift_per_truss_lb / specified_connector_lb, 3) if specified_connector_lb > 0 else 99.9
    uplift_pass = uplift_per_truss_lb <= specified_connector_lb

    # Recommended connector from catalog
    rec_conn = _CONNECTORS[-1]
    for c in _CONNECTORS:
        if c["uplift_asd_lb"] >= uplift_per_truss_lb:
            rec_conn = c
            break

    # Sill plate anchor bolt check (2021 IRC R403.1.6: 1/2" bolts <= 6 ft o.c. in SDC A,
    # tightened to <= 4 ft o.c. when net uplift > 200 plf)
    max_allowed_bolt_spacing_ft = 4.0 if net_uplift_plf > 200.0 else 6.0
    anchor_bolts_pass = anchor_bolt_spacing_ft <= max_allowed_bolt_spacing_ft

    lateral_pass = bool(all_lines_pass and uplift_pass and anchor_bolts_pass and len(wall_lines) > 0)

    return {
        "engine": {"name": TOOL, "version": VERSION},
        "tool": TOOL,
        "version": VERSION,
        "basis": {
            "code": "2021 IRC R602.10 (CS-WSP) & R802.11 / ASCE 7-16 ASD",
            "location": f"{site.get('city', 'Brenham')}, {site.get('state', 'TX')}",
            "wind_vult_mph": vult,
            "exposure_category": exposure,
            "wall_height_ft": wall_h_ft,
            "bracing_method": method,
            "height_factor": h_factor,
            "exposure_factor": exp_factor,
            "ridge_height_ft": round(ridge_h_ft, 2),
            "ridge_factor": ridge_factor,
        },
        "wall_bracing": {
            "lines": wall_lines,
            "all_lines_pass": all_lines_pass,
            "max_bracing_dcr": max_bracing_dcr,
            "min_bracing_margin_ft": min_bracing_margin_ft if min_bracing_margin_ft is not None else 0.0,
        },
        "roof_uplift": {
            "kz_15ft": kz,
            "qh_ult_psf": qh_ult_psf,
            "w_uplift_asd_psf": w_uplift_asd_psf,
            "dead_resist_asd_psf": dead_resist_asd_psf,
            "net_uplift_asd_psf": net_uplift_asd_psf,
            "tributary_width_ft": trib_width_ft,
            "net_uplift_plf": net_uplift_plf,
            "truss_spacing_in": truss_spacing_in,
            "uplift_per_truss_lb": uplift_per_truss_lb,
            "specified_connector": specified_connector,
            "specified_connector_asd_lb": specified_connector_lb,
            "uplift_dcr": uplift_dcr,
            "recommended_connector": rec_conn["model"],
            "recommended_fasteners": rec_conn["fasteners"],
            "uplift_pass": uplift_pass,
        },
        "sill_anchorage": {
            "specified_spacing_ft": anchor_bolt_spacing_ft,
            "max_allowed_spacing_ft": max_allowed_bolt_spacing_ft,
            "anchor_bolts_pass": anchor_bolts_pass,
        },
        "summary": {
            "wind_vult_mph": vult,
            "exposure_category": exposure,
            "bracing_lines_checked": len(wall_lines),
            "max_bracing_dcr": max_bracing_dcr,
            "min_bracing_margin_ft": min_bracing_margin_ft if min_bracing_margin_ft is not None else 0.0,
            "bracing_pass": all_lines_pass,
            "net_uplift_plf": net_uplift_plf,
            "uplift_per_truss_lb": uplift_per_truss_lb,
            "specified_connector": specified_connector,
            "uplift_dcr": uplift_dcr,
            "uplift_pass": uplift_pass,
            "anchor_bolt_spacing_ft": anchor_bolt_spacing_ft,
            "anchor_bolts_pass": anchor_bolts_pass,
            "lateral_pass": lateral_pass,
        },
    }


def main():
    raw = sys.stdin.read()
    payload = json.loads(raw) if raw.strip() else {}
    json.dump(run(payload), sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
