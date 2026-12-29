#!/usr/bin/env python3
"""External deterministic calculator: Simplified Manual J Cooling & Heating Load (CZ 2A).

Reads resolved House SoT JSON (from `sot.py resolve` or `sot.py read`) via file arg or stdin.
Python 3 stdlib only.
"""
import json
import math
import sys

ENGINE_NAME = "manual-j-lite"
ENGINE_VERSION = "0.2.0"

# Peak cooling solar heat gain factors (Btu/hr*ft2) at ~30 deg N latitude (Brenham, TX), afternoon design
SOLAR_FACTOR_BTU_HR_FT2 = {
    "N": 24.0,
    "S": 42.0,  # includes 3 ft overhang shading credit
    "E": 52.0,
    "W": 118.0,
}


def load_snapshot(path=None):
    raw = open(path, encoding="utf-8").read() if path and path != "-" else sys.stdin.read()
    doc = json.loads(raw)
    if "result" in doc and "entities" in doc["result"]:
        return doc["result"]
    return doc


def wall_u(wall):
    ff = wall["framing_factor"]
    c = wall["ext_air_film_r"] + wall["siding_rainscreen_r"] + wall["ci_r"] + wall["sheathing_r"] + wall["gypsum_r"] + wall["int_air_film_r"]
    return (1.0 - ff) / (c + wall["cavity_r"]) + ff / (c + wall["stud_r"])


def roof_u(roof):
    ff = roof["framing_factor"]
    c = roof["ext_air_film_r"] + roof["deck_r"] + roof["ci_r"] + roof["int_air_film_r"]
    return (1.0 - ff) / (c + roof["cavity_r"]) + ff / (c + roof["framing_r"])


def compute(snap):
    ents = snap["entities"]
    wall = ents["assembly.wall.ext.cz2a"]["data"]["thermal_params"]
    roof = ents["assembly.roof.cz2a"]["data"]["thermal_params"]
    slab = ents["assembly.slab.cz2a"]["data"]["thermal_params"]
    geom = ents["envelope.geometry"]["data"]
    site = ents["site.location"]["data"]["design_conditions"]
    hvac = ents["system.hvac"]["data"]

    u_w = wall_u(wall)
    u_r = roof_u(roof)
    win_sched = geom["window_schedule"]
    win_area = sum(w["area_sqft"] for w in win_sched.values())
    door_info = geom["door_schedule"]["exterior_doors"]
    door_area = door_info["total_area_sqft"]
    net_wall_area = geom["gross_ext_wall_area_sqft"] - win_area - door_area

    dt_cool = site["summer_outdoor_db_f"] - site["summer_indoor_db_f"]
    dt_heat = site["winter_indoor_db_f"] - site["winter_outdoor_db_f"]
    delta_gr = max(0.0, site["summer_outdoor_gr_lb"] - site["summer_indoor_gr_lb"])

    # Cooling conduction (with simplified CLTD solar-air offset for opaque wall/roof)
    cltd_wall = dt_cool + 6.0
    cltd_roof = dt_cool + 18.0
    q_wall_cool = net_wall_area * u_w * cltd_wall
    q_roof_cool = geom["roof_ceiling_area_sqft"] * u_r * cltd_roof
    q_win_cond = sum(w["area_sqft"] * w["u_factor"] * dt_cool for w in win_sched.values())
    q_door_cool = door_area * door_info["u_factor"] * dt_cool

    # Cooling solar gain through windows
    q_win_solar = sum(
        w["area_sqft"] * w["shgc"] * SOLAR_FACTOR_BTU_HR_FT2.get(ori, 50.0)
        for ori, w in win_sched.items()
    )

    # Infiltration (LBL N-factor ~20 cooling, ~18 heating for 1-story TX)
    ach50 = geom["target_airtightness_ach50"]
    vol = geom["conditioned_volume_cuft"]
    cfm_inf_cool = (vol * (ach50 / 20.0)) / 60.0
    cfm_inf_heat = (vol * (ach50 / 18.0)) / 60.0
    q_inf_sens = 1.08 * cfm_inf_cool * dt_cool
    q_inf_lat = 0.68 * cfm_inf_cool * delta_gr

    # Ventilation (ERV)
    vent = hvac["ventilation"]
    erv_cfm = vent["continuous_cfm"]
    q_vent_sens = 1.08 * erv_cfm * (1.0 - vent["sensible_recovery_eff"]) * dt_cool
    q_vent_lat = 0.68 * erv_cfm * (1.0 - vent["latent_recovery_eff"]) * delta_gr

    # Internal gains (Manual J residential)
    occ = geom["design_occupants"]
    q_int_sens = occ * 230.0 + 1200.0 + 0.4 * geom["conditioned_floor_area_sqft"]
    q_int_lat = occ * 200.0

    # Duct loss multiplier (0.0 for ducts in conditioned attic)
    duct_mult = 1.0 + hvac.get("duct_loss_factor", 0.0)
    q_sens_total = (q_wall_cool + q_roof_cool + q_win_cond + q_door_cool + q_win_solar + q_inf_sens + q_vent_sens + q_int_sens) * duct_mult
    q_lat_total = (q_inf_lat + q_vent_lat + q_int_lat) * duct_mult
    q_cool_total = q_sens_total + q_lat_total
    shr = q_sens_total / q_cool_total if q_cool_total else 1.0

    exact_tons = q_cool_total / 12000.0
    nominal_tons = math.ceil(exact_tons * 2.0) / 2.0
    design_cfm = round(q_sens_total / (1.08 * 20.0))

    # Heating load
    ua_heat = (
        net_wall_area * u_w
        + geom["roof_ceiling_area_sqft"] * u_r
        + sum(w["area_sqft"] * w["u_factor"] for w in win_sched.values())
        + door_area * door_info["u_factor"]
        + geom["slab_perimeter_lf"] * slab["f_factor"]
    )
    q_heat_cond = ua_heat * dt_heat
    q_heat_inf = 1.08 * cfm_inf_heat * dt_heat
    q_heat_vent = 1.08 * erv_cfm * (1.0 - vent["sensible_recovery_eff"]) * dt_heat
    q_heat_total = (q_heat_cond + q_heat_inf + q_heat_vent) * duct_mult

    return {
        "engine": {"name": ENGINE_NAME, "version": ENGINE_VERSION},
        "summary": {
            "cooling_sensible_btuh": round(q_sens_total),
            "cooling_latent_btuh": round(q_lat_total),
            "cooling_total_btuh": round(q_cool_total),
            "sensible_heat_ratio": round(shr, 3),
            "cooling_exact_tons": round(exact_tons, 2),
            "recommended_nominal_tons": nominal_tons,
            "design_supply_cfm": design_cfm,
            "heating_total_btuh": round(q_heat_total),
            "cooling_sqft_per_ton": round(geom["conditioned_floor_area_sqft"] / exact_tons),
        },
        "details": {
            "design_deltas": {"dt_cool_f": dt_cool, "dt_heat_f": dt_heat, "delta_gr_lb": delta_gr},
            "cooling_sensible_breakdown_btuh": {
                "opaque_wall": round(q_wall_cool),
                "roof": round(q_roof_cool),
                "windows_conduction": round(q_win_cond),
                "windows_solar": round(q_win_solar),
                "doors": round(q_door_cool),
                "infiltration": round(q_inf_sens),
                "ventilation_erv": round(q_vent_sens),
                "internal_gains": round(q_int_sens),
            },
            "cooling_latent_breakdown_btuh": {
                "infiltration": round(q_inf_lat),
                "ventilation_erv": round(q_vent_lat),
                "occupants": round(q_int_lat),
            },
            "heating_breakdown_btuh": {
                "envelope_conduction": round(q_heat_cond),
                "infiltration": round(q_heat_inf),
                "ventilation_erv": round(q_heat_vent),
            },
            "airflow": {
                "infiltration_cfm_cool": round(cfm_inf_cool, 1),
                "infiltration_cfm_heat": round(cfm_inf_heat, 1),
                "erv_cfm": erv_cfm,
                "design_supply_cfm": design_cfm,
            },
        },
    }


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else None
    snap = load_snapshot(path)
    print(json.dumps(compute(snap), indent=2))


if __name__ == "__main__":
    main()
