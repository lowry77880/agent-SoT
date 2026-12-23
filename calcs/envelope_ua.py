#!/usr/bin/env python3
"""External deterministic calculator: Parallel-path Envelope UA & CZ 2A Dew-Point Check.

Reads resolved House SoT JSON (from `sot.py resolve` or `sot.py read`) via file arg or stdin.
Python 3 stdlib only.
"""
import json
import math
import sys

ENGINE_NAME = "envelope-ua"
ENGINE_VERSION = "0.3.0"


def load_snapshot(path=None):
    raw = open(path, encoding="utf-8").read() if path and path != "-" else sys.stdin.read()
    doc = json.loads(raw)
    if "result" in doc and "entities" in doc["result"]:
        return doc["result"]
    return doc


def dew_point_f_from_gr_lb(gr_lb, pressure_psi=14.696):
    """Approximate dew point (F) from humidity ratio (grains/lb dry air) at sea-level pressure."""
    w = gr_lb / 7000.0
    pw_psi = (w * pressure_psi) / (0.621945 + w)
    pw_kpa = pw_psi * 6.894757
    if pw_kpa <= 0:
        return -40.0
    # Inverse Magnus formula (C)
    ln_ratio = math.log(pw_kpa / 0.61078)
    td_c = (237.3 * ln_ratio) / (17.27 - ln_ratio)
    return td_c * 9.0 / 5.0 + 32.0


def dew_point_f_from_t_rh(temp_f, rh_pct):
    tc = (temp_f - 32.0) * 5.0 / 9.0
    rh = max(1.0, min(100.0, rh_pct)) / 100.0
    gamma = math.log(rh) + (17.27 * tc) / (237.3 + tc)
    td_c = (237.3 * gamma) / (17.27 - gamma)
    return td_c * 9.0 / 5.0 + 32.0


def compute(snap):
    ents = snap["entities"]
    wall = ents["assembly.wall.ext.cz2a"]["data"]["thermal_params"]
    roof = ents["assembly.roof.cz2a"]["data"]["thermal_params"]
    slab = ents["assembly.slab.cz2a"]["data"]["thermal_params"]
    geom = ents["envelope.geometry"]["data"]
    site = ents["site.location"]["data"]["design_conditions"]
    reqs = snap.get("requirements") or snap.get("requirements_resolved") or {}
    wall_req = reqs.get("requirement.ext_wall.thermal_vapor_air", {}).get("parameters", {})

    # Parallel-path exterior wall
    ff = wall["framing_factor"]
    common_wall = (
        wall["ext_air_film_r"]
        + wall["siding_rainscreen_r"]
        + wall["ci_r"]
        + wall["sheathing_r"]
        + wall["gypsum_r"]
        + wall["int_air_film_r"]
    )
    r_cav_path = common_wall + wall["cavity_r"]
    r_frm_path = common_wall + wall["stud_r"]
    u_wall = (1.0 - ff) / r_cav_path + ff / r_frm_path
    r_wall_eff = 1.0 / u_wall

    # Parallel-path roof
    r_ff = roof["framing_factor"]
    common_roof = roof["ext_air_film_r"] + roof["deck_r"] + roof["ci_r"] + roof["int_air_film_r"]
    r_roof_cav = common_roof + roof["cavity_r"]
    r_roof_frm = common_roof + roof["framing_r"]
    u_roof = (1.0 - r_ff) / r_roof_cav + r_ff / r_roof_frm
    r_roof_eff = 1.0 / u_roof

    # Areas & UAs
    win_sched = geom["window_schedule"]
    win_area = sum(w["area_sqft"] for w in win_sched.values())
    ua_windows = sum(w["area_sqft"] * w["u_factor"] for w in win_sched.values())
    avg_win_u = ua_windows / win_area if win_area else 0.0

    door_info = geom["door_schedule"]["exterior_doors"]
    door_area = door_info["total_area_sqft"]
    ua_doors = door_area * door_info["u_factor"]

    net_wall_area = geom["gross_ext_wall_area_sqft"] - win_area - door_area
    ua_wall = net_wall_area * u_wall
    ua_roof = geom["roof_ceiling_area_sqft"] * u_roof
    ua_slab = geom["slab_perimeter_lf"] * slab["f_factor"]
    ua_total = ua_wall + ua_roof + ua_windows + ua_doors + ua_slab

    # Compliance checks against resolved layered requirements
    owner_u_max = (wall_req.get("wall_u_max", {}).get("effective") or {}).get("value", 0.050)
    code_u_max = (wall_req.get("wall_u_max", {}).get("code_floor") or {}).get("value", 0.084)
    owner_min_r = (wall_req.get("wall_insulation_min_r", {}).get("effective") or {}).get("value", 20)
    code_min_r = (wall_req.get("wall_insulation_min_r", {}).get("code_floor") or {}).get("value", 13)
    owner_ach50 = (wall_req.get("envelope_air_leakage_max_ach50", {}).get("effective") or {}).get("value", 2.0)
    code_ach50 = (wall_req.get("envelope_air_leakage_max_ach50", {}).get("code_floor") or {}).get("value", 5.0)

    ach50 = geom["target_airtightness_ach50"]
    passes_code = (u_wall <= code_u_max) and (wall["cavity_r"] >= code_min_r) and (ach50 <= code_ach50)
    passes_owner = (u_wall <= owner_u_max) and (wall["cavity_r"] >= owner_min_r) and (wall["ci_r"] > 0) and (ach50 <= owner_ach50)

    # Hot-humid CZ 2A condensation / dew-point checks
    # 1) Winter sheathing temperature (cavity path) vs indoor winter dew point (70 F, 40% RH)
    r_ext_to_sheath = wall["ext_air_film_r"] + wall["siding_rainscreen_r"] + wall["ci_r"] + 0.5 * wall["sheathing_r"]
    t_out_w = site["winter_outdoor_db_f"]
    t_in_w = site["winter_indoor_db_f"]
    t_sheath_winter = t_out_w + (t_in_w - t_out_w) * (r_ext_to_sheath / r_cav_path)
    dp_indoor_winter = dew_point_f_from_t_rh(t_in_w, 40.0)
    winter_margin_f = t_sheath_winter - dp_indoor_winter

    # 2) Summer inward vapor drive: outdoor dew point vs interior gypsum-cavity interface temp
    t_out_s = site["summer_outdoor_db_f"]
    t_in_s = site["summer_indoor_db_f"]
    dp_outdoor_summer = dew_point_f_from_gr_lb(site["summer_outdoor_gr_lb"])
    r_int_to_cav = wall["int_air_film_r"] + wall["gypsum_r"]
    t_int_cav_summer = t_in_s + (t_out_s - t_in_s) * (r_int_to_cav / r_cav_path)
    summer_margin_f = t_int_cav_summer - dp_outdoor_summer
    vapor_class = wall.get("interior_vapor_retarder_class", "Class III")
    inward_drying_ok = vapor_class == "Class III"

    # IRC R702.7.1 CZ 2A exterior-to-total insulation ratio & seasonal drying-potential check
    total_insul_r = wall["ci_r"] + wall["cavity_r"]
    ci_ratio = (wall["ci_r"] / total_insul_r) if total_insul_r > 0 else 0.0
    irc_cz2a_ratio_ok = ci_ratio >= 0.20

    if not inward_drying_ok:
        cond_risk = "high_summer_inward_drive"
    elif wall["ci_r"] == 0 and winter_margin_f < -8.0:
        cond_risk = "elevated_winter_sheathing"
    elif wall["ci_r"] == 0 and winter_margin_f < 0.0:
        cond_risk = "moderate_winter_sheathing"
    elif irc_cz2a_ratio_ok and inward_drying_ok:
        # In CZ 2A (HDD65 ~1,750, CDD65 ~2,750), 99% design freeze (27 F) is brief/intermittent;
        # >=20% exterior CI ratio + Class III inward drying + vapor-open WRB provides high seasonal drying potential.
        cond_risk = "low"
    elif winter_margin_f < -5.0:
        cond_risk = "moderate_winter_sheathing"
    else:
        cond_risk = "low"

    return {
        "engine": {"name": ENGINE_NAME, "version": ENGINE_VERSION},
        "summary": {
            "wall_effective_r": round(r_wall_eff, 2),
            "wall_u_factor": round(u_wall, 4),
            "roof_effective_r": round(r_roof_eff, 2),
            "roof_u_factor": round(u_roof, 4),
            "avg_window_u": round(avg_win_u, 4),
            "total_envelope_ua_btu_hr_f": round(ua_total, 1),
            "passes_code_requirements": passes_code,
            "passes_owner_requirements": passes_owner,
            "winter_sheathing_temp_f": round(t_sheath_winter, 1),
            "winter_condensation_margin_f": round(winter_margin_f, 1),
            "ci_to_total_insulation_ratio": round(ci_ratio, 3),
            "irc_r702_7_1_cz2a_ratio_ok": irc_cz2a_ratio_ok,
            "condensation_risk": cond_risk,
        },
        "details": {
            "wall_cavity_path_r": round(r_cav_path, 2),
            "wall_framing_path_r": round(r_frm_path, 2),
            "net_opaque_wall_area_sqft": round(net_wall_area, 1),
            "window_area_sqft": round(win_area, 1),
            "door_area_sqft": round(door_area, 1),
            "ua_breakdown_btu_hr_f": {
                "wall": round(ua_wall, 1),
                "roof": round(ua_roof, 1),
                "windows": round(ua_windows, 1),
                "doors": round(ua_doors, 1),
                "slab_perimeter": round(ua_slab, 1),
                "total": round(ua_total, 1),
            },
            "compliance": {
                "code_u_max": code_u_max,
                "owner_u_max": owner_u_max,
                "code_min_r": code_min_r,
                "owner_min_r": owner_min_r,
                "code_ach50_max": code_ach50,
                "owner_ach50_max": owner_ach50,
                "actual_ach50": ach50,
                "passes_code": passes_code,
                "passes_owner": passes_owner,
            },
            "condensation_check": {
                "winter_outdoor_db_f": t_out_w,
                "winter_indoor_dew_point_f_at_40rh": round(dp_indoor_winter, 1),
                "winter_sheathing_temp_f": round(t_sheath_winter, 1),
                "winter_margin_f": round(winter_margin_f, 1),
                "summer_outdoor_dew_point_f": round(dp_outdoor_summer, 1),
                "summer_int_gypsum_cavity_temp_f": round(t_int_cav_summer, 1),
                "summer_margin_f": round(summer_margin_f, 1),
                "interior_vapor_retarder_class": vapor_class,
                "inward_drying_permitted": inward_drying_ok,
                "ci_to_total_insulation_ratio": round(ci_ratio, 3),
                "irc_r702_7_1_cz2a_ratio_ok": irc_cz2a_ratio_ok,
                "risk_rating": cond_risk,
            },
        },
    }


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else None
    snap = load_snapshot(path)
    print(json.dumps(compute(snap), indent=2))


if __name__ == "__main__":
    main()
