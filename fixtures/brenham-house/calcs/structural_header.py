#!/usr/bin/env python3
"""External deterministic calculator: Structural Wood Header & Carry-Beam Sizing (ASD).

Evaluates gravity bending, horizontal shear (at d from support face), live/total deflection,
and required bearing length for wood headers and LVL carry beams per 2021 IRC R602.7 / NDS 2018 ASD.

Reads resolved House SoT JSON (from `sot.py resolve` or `sot.py read`) via file arg or stdin.
Python 3 stdlib only.
"""
import json
import sys

ENGINE_NAME = "structural-header"
ENGINE_VERSION = "0.1.0"

# Nominal NDS 2018 / manufacturer ASD reference design values (dry service, normal temp)
# b_in = single-ply width (in), d_in = depth (in), Fb_psi, Fv_psi, Fc_perp_psi, E_psi
CATALOG = [
    {"name": "2-ply 2x8 SYP #2",  "plies": 2, "b": 1.5,  "d": 7.25,  "Fb": 1100, "Fv": 175, "Fc_perp": 565, "E": 1_400_000, "Cr": 1.0, "material": "sawn_syp2"},
    {"name": "2-ply 2x10 SYP #2", "plies": 2, "b": 1.5,  "d": 9.25,  "Fb": 975,  "Fv": 175, "Fc_perp": 565, "E": 1_400_000, "Cr": 1.0, "material": "sawn_syp2"},
    {"name": "2-ply 2x12 SYP #2", "plies": 2, "b": 1.5,  "d": 11.25, "Fb": 875,  "Fv": 175, "Fc_perp": 565, "E": 1_400_000, "Cr": 1.0, "material": "sawn_syp2"},
    {"name": "2-ply 1.75x11.875 2.0E LVL", "plies": 2, "b": 1.75, "d": 11.875, "Fb": 2600, "Fv": 285, "Fc_perp": 750, "E": 2_000_000, "Cr": 1.0, "material": "lvl_2.0e"},
    {"name": "2-ply 1.75x14 2.0E LVL",     "plies": 2, "b": 1.75, "d": 14.0,   "Fb": 2600, "Fv": 285, "Fc_perp": 750, "E": 2_000_000, "Cr": 1.0, "material": "lvl_2.0e"},
    {"name": "3-ply 1.75x14 2.0E LVL",     "plies": 3, "b": 1.75, "d": 14.0,   "Fb": 2600, "Fv": 285, "Fc_perp": 750, "E": 2_000_000, "Cr": 1.0, "material": "lvl_2.0e"},
    {"name": "3-ply 1.75x16 2.0E LVL",     "plies": 3, "b": 1.75, "d": 16.0,   "Fb": 2600, "Fv": 285, "Fc_perp": 750, "E": 2_000_000, "Cr": 1.0, "material": "lvl_2.0e"},
    {"name": "3-ply 1.75x18 2.0E LVL",     "plies": 3, "b": 1.75, "d": 18.0,   "Fb": 2600, "Fv": 285, "Fc_perp": 750, "E": 2_000_000, "Cr": 1.0, "material": "lvl_2.0e"},
]


def load_snapshot(path=None):
    raw = open(path, encoding="utf-8").read() if path and path != "-" else sys.stdin.read()
    doc = json.loads(raw)
    if "result" in doc and "entities" in doc["result"]:
        return doc["result"]
    return doc


def eval_section(sec, span_ft, w_dead_plf, w_live_plf, cd, live_defl_ratio, total_defl_ratio, plate_fc_perp_psi):
    B = sec["plies"] * sec["b"]
    d = sec["d"]
    A = B * d
    S = B * (d ** 2) / 6.0
    I = B * (d ** 3) / 12.0

    # LVL volume factor Cv = (12 / d)^(1/9) for d > 12 in (standard 2.0E LVL)
    cv = (12.0 / d) ** (1.0 / 9.0) if sec["material"].startswith("lvl") and d > 12.0 else 1.0

    L_in = span_ft * 12.0
    w_tot_plf = w_dead_plf + w_live_plf
    w_tot_pli = w_tot_plf / 12.0
    w_live_pli = w_live_plf / 12.0

    # Moment (lb-in), full end reaction R (lb), reduced shear Vd at d from support face (lb)
    M_lbin = w_tot_pli * (L_in ** 2) / 8.0
    R_lb = w_tot_plf * span_ft / 2.0
    Vd_lb = max(0.0, R_lb - w_tot_pli * d)

    fb_psi = M_lbin / S
    fv_psi = 1.5 * Vd_lb / A

    Fb_allow = sec["Fb"] * cd * sec["Cr"] * cv
    Fv_allow = sec["Fv"] * cd

    dcr_bending = fb_psi / Fb_allow
    dcr_shear = fv_psi / Fv_allow

    defl_live_in = (5.0 * w_live_pli * (L_in ** 4)) / (384.0 * sec["E"] * I)
    defl_total_in = (5.0 * w_tot_pli * (L_in ** 4)) / (384.0 * sec["E"] * I)
    defl_live_allow_in = L_in / live_defl_ratio
    defl_total_allow_in = L_in / total_defl_ratio

    dcr_defl_live = defl_live_in / defl_live_allow_in
    dcr_defl_total = defl_total_in / defl_total_allow_in

    # Bearing length governed by min(beam Fc_perp, support plate Fc_perp)
    fc_perp_eff = min(sec["Fc_perp"], plate_fc_perp_psi)
    min_bearing_in = max(1.5, R_lb / (B * fc_perp_eff))
    jack_studs_min = max(1, int((min_bearing_in + 1.4999) // 1.5))

    max_dcr = max(dcr_bending, dcr_shear, dcr_defl_live, dcr_defl_total)
    passes = max_dcr <= 1.0

    return {
        "section": sec["name"],
        "width_in": round(B, 2),
        "depth_in": d,
        "passes": passes,
        "max_dcr": round(max_dcr, 3),
        "dcr_bending": round(dcr_bending, 3),
        "dcr_shear": round(dcr_shear, 3),
        "dcr_defl_live": round(dcr_defl_live, 3),
        "dcr_defl_total": round(dcr_defl_total, 3),
        "end_reaction_lb": round(R_lb, 1),
        "moment_ftlb": round(M_lbin / 12.0, 1),
        "defl_live_in": round(defl_live_in, 3),
        "defl_total_in": round(defl_total_in, 3),
        "min_bearing_in": round(min_bearing_in, 2),
        "min_jack_studs_per_end": jack_studs_min,
        "area_sqin": round(A, 2),
    }


def compute(snap):
    ents = snap["entities"]
    framing = ents["structure.framing"]["data"]
    loads = framing["gravity_loads"]
    cd = loads.get("load_duration_factor_cd", 1.25)
    plate_fc_perp = framing.get("bearing_plate_fc_perp_psi", 565)
    defl_limits = framing.get("deflection_limits", {"live": 360, "total": 240})

    members_out = []
    all_pass = True
    max_reaction_lb = 0.0
    lvl_count = 0

    for m in framing["members"]:
        trib_ft = m["roof_tributary_width_ft"]
        wall_h_ft = m.get("wall_above_height_ft", 0.0)
        w_dead = loads["roof_dead_psf"] * trib_ft + loads.get("wall_dead_psf", 11.0) * wall_h_ft + m.get("self_weight_plf", 15.0)
        w_live = loads["roof_live_psf"] * trib_ft
        live_lim = m.get("live_defl_ratio", defl_limits["live"])
        tot_lim = m.get("total_defl_ratio", defl_limits["total"])

        evals = [
            eval_section(sec, m["clear_span_ft"], w_dead, w_live, cd, live_lim, tot_lim, plate_fc_perp)
            for sec in CATALOG
        ]
        passing = [e for e in evals if e["passes"]]
        chosen = passing[0] if passing else evals[-1]
        if not chosen["passes"]:
            all_pass = False
        if "LVL" in chosen["section"]:
            lvl_count += 1
        max_reaction_lb = max(max_reaction_lb, chosen["end_reaction_lb"])

        members_out.append({
            "id": m["id"],
            "location": m["location"],
            "clear_span_ft": m["clear_span_ft"],
            "roof_tributary_width_ft": trib_ft,
            "w_dead_plf": round(w_dead, 1),
            "w_live_plf": round(w_live, 1),
            "w_total_plf": round(w_dead + w_live, 1),
            "recommended_section": chosen["section"],
            "passes": chosen["passes"],
            "max_dcr": chosen["max_dcr"],
            "dcr_bending": chosen["dcr_bending"],
            "dcr_shear": chosen["dcr_shear"],
            "dcr_defl_live": chosen["dcr_defl_live"],
            "dcr_defl_total": chosen["dcr_defl_total"],
            "end_reaction_lb": chosen["end_reaction_lb"],
            "min_bearing_in": chosen["min_bearing_in"],
            "min_jack_studs_per_end": chosen["min_jack_studs_per_end"],
        })

    return {
        "engine": {"name": ENGINE_NAME, "version": ENGINE_VERSION},
        "input_set": snap.get("input_set"),
        "input_set_hash": snap.get("input_set_hash"),
        "basis": {
            "code": "2021 IRC R602.7 / NDS 2018 ASD",
            "roof_dead_psf": loads["roof_dead_psf"],
            "roof_live_psf": loads["roof_live_psf"],
            "cd": cd,
            "bearing_plate_fc_perp_psi": plate_fc_perp,
        },
        "members": members_out,
        "summary": {
            "member_count": len(members_out),
            "all_members_pass": all_pass,
            "lvl_members_required": lvl_count,
            "max_end_reaction_lb": round(max_reaction_lb, 1),
            "max_governing_dcr": round(max(m["max_dcr"] for m in members_out), 3) if members_out else 0.0,
        },
    }


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else None
    out = compute(load_snapshot(path))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
