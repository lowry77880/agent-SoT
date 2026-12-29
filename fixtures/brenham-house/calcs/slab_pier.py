#!/usr/bin/env python3
"""External deterministic calculator: PT Slab Pier Punching-Shear & Bearing Verification (ACI 318-19 / PTI DC10.5).

Consumes assembly.slab.cz2a and upstream calc:structural-header member end reactions
from the resolved House SoT snapshot to verify:
  1. Interior thickened pier pad (24 in x 24 in x 18 in, 3,000 psi concrete) under the
     governing interior carry-beam point load:
     - ASD soil bearing pressure (including concrete pad self-weight)
     - ACI 318-19 §22.6.5.2 two-way punching shear with §22.5.5.1.3 size-effect factor lambda_s
     - ACI 318-19 §22.8.3.2 concrete bearing under built-up wood post
     - Unthickened 4.5 in and 4.0 in slab control checks (demonstrating why thickened pier is required)
  2. Perimeter PT grade-beam supports (12 in wide x 24 in deep typical Brenham PT beam):
     - Concrete bearing under jack-stud post
     - Required linear bearing distribution length along perimeter grade beam

Reads resolved House SoT JSON via file arg or stdin. Python 3 stdlib only.
"""
import json
import math
import sys

ENGINE_NAME = "slab-pier"
ENGINE_VERSION = "0.1.0"

CONCRETE_DENSITY_PCF = 150.0


def load_snapshot(path=None):
    raw = open(path, encoding="utf-8").read() if path and path != "-" else sys.stdin.read()
    doc = json.loads(raw)
    if "result" in doc and "entities" in doc["result"]:
        return doc["result"]
    return doc


def _aci_punching_check(pu_lb, c1_in, c2_in, pad_x_in, pad_y_in, h_in, cover_in, bar_dia_in, fc_psi, alpha_s=40.0):
    d_in = h_in - cover_in - bar_dia_in
    if d_in <= 0:
        raise ValueError(f"non-positive effective depth d={d_in}")
    bx = c1_in + d_in
    by = c2_in + d_in
    bo_in = 2.0 * bx + 2.0 * by
    beta = max(c1_in, c2_in) / min(c1_in, c2_in)
    sqrt_fc = math.sqrt(fc_psi)

    # ACI 318-19 Table 22.6.5.2 (normalweight concrete, lambda = 1.0)
    vc1 = 4.0 * sqrt_fc
    vc2 = (2.0 + 4.0 / beta) * sqrt_fc
    vc3 = (alpha_s * d_in / bo_in + 2.0) * sqrt_fc
    vc_psi = min(vc1, vc2, vc3)

    # ACI 318-19 §22.5.5.1.3 size effect modification factor
    lambda_s = min(1.0, math.sqrt(2.0 / (1.0 + d_in / 10.0)))
    phi_v = 0.75
    phi_vc_lb = phi_v * lambda_s * vc_psi * bo_in * d_in

    # Net shear outside critical perimeter (if pad is finite) vs conservative gross Pu
    crit_area_in2 = min(bx, pad_x_in) * min(by, pad_y_in) if (pad_x_in and pad_y_in) else 0.0
    pad_area_in2 = (pad_x_in * pad_y_in) if (pad_x_in and pad_y_in) else 0.0
    vu_net_lb = pu_lb * max(0.0, 1.0 - crit_area_in2 / pad_area_in2) if pad_area_in2 > 0 else pu_lb

    return {
        "h_in": h_in,
        "d_in": round(d_in, 2),
        "critical_perimeter_bo_in": round(bo_in, 2),
        "crit_fits_in_pad": bool(pad_x_in and pad_y_in and bx <= pad_x_in and by <= pad_y_in),
        "beta": round(beta, 3),
        "lambda_s": round(lambda_s, 4),
        "vc_psi": round(vc_psi, 1),
        "phi_vc_lb": round(phi_vc_lb, 0),
        "vu_gross_lb": round(pu_lb, 0),
        "vu_net_lb": round(vu_net_lb, 0),
        "dcr_gross": round(pu_lb / phi_vc_lb, 4),
        "dcr_net": round(vu_net_lb / phi_vc_lb, 4),
        "passes": pu_lb <= phi_vc_lb,
    }


def compute(snap):
    ents = snap["entities"]
    slab = ents["assembly.slab.cz2a"]["data"]
    slp = slab.get("structural_load_path") or {}
    q_allow_psf = float(slp.get("presumptive_clay_bearing_capacity_psf", 2500.0))

    # Concrete & pier pad geometry parameters (from entity if present, else documented prelim basis)
    pier = slp.get("pier_pad_params") or {}
    fc_psi = float(pier.get("fc_psi", 3000.0))
    pad_x_in = float(pier.get("pad_width_in", 24.0))
    pad_y_in = float(pier.get("pad_length_in", 24.0))
    pad_h_in = float(pier.get("pad_depth_in", 18.0))
    cover_in = float(pier.get("bottom_cover_in", 3.0))  # ACI 318 Table 20.5.1.3.1 cast against earth
    bar_dia_in = float(pier.get("bar_dia_in", 0.5))     # #4 rebar grid
    beam_w_in = float(pier.get("perimeter_beam_width_in", 12.0))
    beam_h_in = float(pier.get("perimeter_beam_depth_in", 24.0))

    # Consume upstream calc:structural-header live reactions
    calcs = snap.get("calcs") or {}
    hdr = calcs.get("structural-header") or calcs.get("structural_header")
    if hdr and isinstance(hdr.get("result"), dict) and hdr["result"].get("members"):
        members = hdr["result"]["members"]
        upstream = {
            "source": "calc:structural-header",
            "binding_id": hdr.get("binding_id"),
            "input_hash": hdr.get("input_hash"),
        }
    else:
        # Fallback to entity structural_load_path if run standalone
        members = [
            {
                "id": m["member_id"],
                "location": m["location"],
                "clear_span_ft": 18.0 if "18ft" in m["member_id"] else 12.0,
                "w_dead_plf": m["end_reaction_lb"] * 0.45 / 9.0,
                "w_live_plf": m["end_reaction_lb"] * 0.55 / 9.0,
                "end_reaction_lb": m["end_reaction_lb"],
                "min_jack_studs_per_end": 2,
            }
            for m in slp.get("governing_point_loads_lb", [])
        ]
        upstream = {"source": "entity_fallback:assembly.slab.cz2a", "binding_id": None, "input_hash": None}

    phi_bearing = 0.65  # ACI 318-19 Table 21.2.1 concrete bearing
    checks = []
    interior_check = None

    for m in members:
        mid = m["id"]
        span_ft = float(m.get("clear_span_ft", 12.0))
        r_service = float(m["end_reaction_lb"])
        r_dead = float(m.get("w_dead_plf", 0.0)) * span_ft / 2.0
        r_live = float(m.get("w_live_plf", 0.0)) * span_ft / 2.0
        if r_dead <= 0 and r_live <= 0:
            r_dead, r_live = r_service * 0.45, r_service * 0.55
        # ASCE 7-22 §2.3.1 LRFD governing gravity combination (1.2D + 1.6Lr)
        pu_lb = 1.2 * r_dead + 1.6 * r_live

        # Post bearing footprint: built-up 2x6 studs (1.5 in per jack stud + king stud, min 2 plies = 3.5x5.5 in)
        n_jacks = int(m.get("min_jack_studs_per_end", 2))
        c1_in = max(3.5, 1.5 * (n_jacks + 1)) if n_jacks >= 2 else 3.5
        c2_in = 5.5  # 2x6 wall framing depth
        a1_in2 = c1_in * c2_in
        # ACI 318-19 §22.8.3.2 conservative A1-only bearing strength (ignoring sqrt(A2/A1) confinement bonus)
        phi_bn_lb = phi_bearing * 0.85 * fc_psi * a1_in2
        dcr_conc_bearing = pu_lb / phi_bn_lb

        is_interior = "interior" in mid or "interior" in (m.get("location") or "").lower()
        if is_interior:
            pad_area_sqft = (pad_x_in * pad_y_in) / 144.0
            pad_self_wt_lb = pad_area_sqft * (pad_h_in / 12.0) * CONCRETE_DENSITY_PCF
            p_soil_service_lb = r_service + pad_self_wt_lb
            q_actual_psf = p_soil_service_lb / pad_area_sqft
            dcr_soil_bearing = q_actual_psf / q_allow_psf

            punch_pad = _aci_punching_check(pu_lb, c1_in, c2_in, pad_x_in, pad_y_in, pad_h_in, cover_in, bar_dia_in, fc_psi)
            # Control checks on unthickened 4.5 in and 4.0 in slabs (mid-depth tendon/rebar, d = h/2)
            punch_unthick_45 = _aci_punching_check(pu_lb, c1_in, c2_in, 0.0, 0.0, 4.5, 2.25, 0.0, fc_psi)
            punch_unthick_40 = _aci_punching_check(pu_lb, c1_in, c2_in, 0.0, 0.0, 4.0, 2.25, 0.0, fc_psi)

            passes = (dcr_soil_bearing <= 1.0) and punch_pad["passes"] and (dcr_conc_bearing <= 1.0)
            rec = {
                "member_id": mid,
                "location": m.get("location"),
                "support_type": "interior_thickened_pier_pad",
                "r_dead_lb": round(r_dead, 1),
                "r_live_lb": round(r_live, 1),
                "r_service_lb": round(r_service, 1),
                "pu_factored_lb": round(pu_lb, 1),
                "post_footprint_in": [c1_in, c2_in],
                "pad_geometry_in": [pad_x_in, pad_y_in, pad_h_in],
                "pad_self_weight_lb": round(pad_self_wt_lb, 0),
                "soil_bearing": {
                    "q_actual_psf": round(q_actual_psf, 1),
                    "q_allow_psf": q_allow_psf,
                    "dcr": round(dcr_soil_bearing, 3),
                    "passes": dcr_soil_bearing <= 1.0,
                },
                "concrete_bearing_aci_22_8": {
                    "a1_in2": round(a1_in2, 2),
                    "phi_bn_lb": round(phi_bn_lb, 0),
                    "dcr": round(dcr_conc_bearing, 3),
                    "passes": dcr_conc_bearing <= 1.0,
                },
                "punching_shear_aci_22_6": punch_pad,
                "unthickened_slab_controls": {
                    "slab_4_5in_dcr_gross": punch_unthick_45["dcr_gross"],
                    "slab_4_5in_phi_vc_lb": punch_unthick_45["phi_vc_lb"],
                    "slab_4_0in_dcr_gross": punch_unthick_40["dcr_gross"],
                    "slab_4_0in_phi_vc_lb": punch_unthick_40["phi_vc_lb"],
                },
                "governing_dcr": round(max(dcr_soil_bearing, dcr_conc_bearing, punch_pad["dcr_gross"]), 3),
                "passes": passes,
            }
            interior_check = rec
            checks.append(rec)
        else:
            # Perimeter PT grade beam (12 in x 24 in)
            beam_wt_plf = (beam_w_in / 12.0) * (beam_h_in / 12.0) * CONCRETE_DENSITY_PCF
            net_soil_cap_plf = q_allow_psf * (beam_w_in / 12.0) - beam_wt_plf
            req_dist_len_ft = r_service / net_soil_cap_plf
            passes = dcr_conc_bearing <= 1.0 and req_dist_len_ft <= 4.0
            checks.append({
                "member_id": mid,
                "location": m.get("location"),
                "support_type": "perimeter_pt_grade_beam",
                "r_dead_lb": round(r_dead, 1),
                "r_live_lb": round(r_live, 1),
                "r_service_lb": round(r_service, 1),
                "pu_factored_lb": round(pu_lb, 1),
                "post_footprint_in": [c1_in, c2_in],
                "concrete_bearing_aci_22_8": {
                    "a1_in2": round(a1_in2, 2),
                    "phi_bn_lb": round(phi_bn_lb, 0),
                    "dcr": round(dcr_conc_bearing, 3),
                    "passes": dcr_conc_bearing <= 1.0,
                },
                "grade_beam_bearing": {
                    "beam_section_in": [beam_w_in, beam_h_in],
                    "beam_self_weight_plf": round(beam_wt_plf, 1),
                    "net_soil_capacity_plf": round(net_soil_cap_plf, 1),
                    "required_distribution_length_ft": round(req_dist_len_ft, 2),
                },
                "governing_dcr": round(dcr_conc_bearing, 3),
                "passes": passes,
            })

    all_pass = all(c["passes"] for c in checks)
    max_dcr = max((c["governing_dcr"] for c in checks), default=0.0)
    return {
        "engine": {"name": ENGINE_NAME, "version": ENGINE_VERSION},
        "basis": {
            "code": "ACI 318-19 §22.6.5.2 & §22.8.3.2 / ASCE 7-22 LRFD / PTI DC10.5",
            "fc_psi": fc_psi,
            "q_allow_psf": q_allow_psf,
            "upstream": upstream,
        },
        "summary": {
            "supports_checked": len(checks),
            "all_supports_pass": all_pass,
            "interior_pier_pad_in": f"{int(pad_x_in)}x{int(pad_y_in)}x{int(pad_h_in)}",
            "interior_pier_soil_bearing_psf": interior_check["soil_bearing"]["q_actual_psf"] if interior_check else None,
            "interior_pier_soil_dcr": interior_check["soil_bearing"]["dcr"] if interior_check else None,
            "interior_pier_punching_dcr_gross": interior_check["punching_shear_aci_22_6"]["dcr_gross"] if interior_check else None,
            "interior_pier_phi_vc_lb": interior_check["punching_shear_aci_22_6"]["phi_vc_lb"] if interior_check else None,
            "unthickened_4in_slab_punching_dcr": interior_check["unthickened_slab_controls"]["slab_4_0in_dcr_gross"] if interior_check else None,
            "max_governing_dcr": round(max_dcr, 3),
        },
        "supports": checks,
    }


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else None
    snap = load_snapshot(path)
    print(json.dumps(compute(snap), indent=2))


if __name__ == "__main__":
    main()
