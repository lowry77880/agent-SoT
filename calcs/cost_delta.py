#!/usr/bin/env python3
"""External deterministic calculator: Parametric Envelope & HVAC Cost Delta / Payback (CZ 2A Brenham).

Computes incremental CapEx vs code-minimum builder baseline (R-19 cavity-only 2x6 wall, R-0 CI,
U-0.32 / SHGC-0.27 windows, 3.0 ACH50, 4.0-ton HVAC), annual HVAC kWh & cost ($0.145/kWh TX avg),
annual operating savings vs builder baseline, and simple payback.

Reads resolved House SoT JSON via file arg or stdin. Python 3 stdlib only.
"""
import json
import math
import sys

ENGINE_NAME = "cost-delta"
ENGINE_VERSION = "0.2.0"

# Transparent 2026 Brenham / Central TX parametric unit-cost & climate basis
BASIS = {
    "electricity_rate_usd_per_kwh": 0.145,
    "hdd65_brenham": 1750.0,
    "cdd65_brenham": 2750.0,
    "cooling_solar_equiv_hrs": 850.0,
    "cooling_solar_avg_btu_hr_sqft": 70.0,
    "hp_seer2": 17.0,
    "hp_hspf2": 9.0,
    "baseline": {
        "cavity_r": 19.0,
        "ci_r": 0.0,
        "ci_thickness_in": 0.0,
        "window_u": 0.32,
        "window_shgc": 0.27,
        "ach50": 3.0,
        "nominal_hvac_tons": 3.0,
    },
    "unit_costs": {
        "cavity_r19_to_r21_usd_per_sqft_wall": 0.45,
        "mineral_wool_ci_usd_per_sqft_per_inch": 2.40,
        "ci_furring_fasteners_usd_per_sqft": 0.85,
        "window_u028_shgc023_delta_usd_per_sqft": 18.0,
        "window_u024_shgc020_delta_usd_per_sqft": 34.0,
        "airtightness_usd_per_ach50_reduction": 1600.0,
        "hvac_usd_per_half_ton": 900.0,
    },
}


def load_snapshot(path=None):
    raw = open(path, encoding="utf-8").read() if path and path != "-" else sys.stdin.read()
    doc = json.loads(raw)
    if "result" in doc and "entities" in doc["result"]:
        return doc["result"]
    return doc


def _annual_hvac_kwh(ua_total, win_area, avg_shgc, volume_cuft, ach50, erv_cfm, erv_sens_eff):
    # Effective natural infiltration (LBL factor ~20 for 1-story sheltered CZ 2A)
    inf_cfm = (volume_cuft * ach50) / (60.0 * 20.0)
    ua_inf = 1.08 * inf_cfm
    ua_vent = 1.08 * erv_cfm * (1.0 - erv_sens_eff)
    ua_eff = ua_total + ua_inf + ua_vent

    # Annual heating & cooling loads (BTU/yr)
    q_heat_btu = ua_eff * BASIS["hdd65_brenham"] * 24.0
    q_cool_cond_btu = ua_eff * BASIS["cdd65_brenham"] * 24.0
    q_cool_solar_btu = win_area * avg_shgc * BASIS["cooling_solar_avg_btu_hr_sqft"] * BASIS["cooling_solar_equiv_hrs"]
    # Internal gains + latent dehumidification allowance (1.28 sensible-to-total multiplier in hot-humid CZ 2A)
    q_cool_total_btu = (q_cool_cond_btu + q_cool_solar_btu) * 1.28

    kwh_heat = q_heat_btu / (BASIS["hp_hspf2"] * 1000.0)
    kwh_cool = q_cool_total_btu / (BASIS["hp_seer2"] * 1000.0)
    return kwh_heat, kwh_cool


def _est_nominal_tons(ua_total, win_area, avg_shgc, volume_cuft, ach50, erv_cfm, erv_sens_eff, dt_cool):
    inf_cfm = (volume_cuft * ach50) / (60.0 * 20.0)
    ua_eff = ua_total + 1.08 * inf_cfm + 1.08 * erv_cfm * (1.0 - erv_sens_eff)
    q_sens = ua_eff * dt_cool + win_area * avg_shgc * 135.0 + 3600.0
    q_tot = q_sens * 1.25
    return math.ceil((q_tot / 12000.0) * 2.0) / 2.0


def compute(snap):
    ents = snap["entities"]
    wall = ents["assembly.wall.ext.cz2a"]["data"]["thermal_params"]
    roof = ents["assembly.roof.cz2a"]["data"]["thermal_params"]
    slab = ents["assembly.slab.cz2a"]["data"]["thermal_params"]
    geom = ents["envelope.geometry"]["data"]
    site = ents["site.location"]["data"]["design_conditions"]
    hvac = ents["system.hvac"]["data"]

    # Geometry
    win_sched = geom["window_schedule"]
    win_area = sum(w["area_sqft"] for w in win_sched.values())
    avg_win_u = sum(w["area_sqft"] * w["u_factor"] for w in win_sched.values()) / win_area
    avg_shgc = sum(w["area_sqft"] * w["shgc"] for w in win_sched.values()) / win_area
    door_info = geom["door_schedule"]["exterior_doors"]
    door_area = door_info["total_area_sqft"]
    net_wall_area = geom["gross_ext_wall_area_sqft"] - win_area - door_area
    floor_area = geom["conditioned_floor_area_sqft"]
    volume_cuft = geom["conditioned_volume_cuft"]
    ach50 = geom["target_airtightness_ach50"]
    erv = hvac.get("ventilation", {})
    erv_cfm = erv.get("continuous_cfm", 75.0)
    erv_sens_eff = erv.get("sensible_recovery_eff", 0.65)
    dt_cool = site["summer_outdoor_db_f"] - site["summer_indoor_db_f"]

    # Current scenario UA
    def wall_u(cav_r, ci_r):
        ff = wall["framing_factor"]
        common = wall["ext_air_film_r"] + wall["siding_rainscreen_r"] + ci_r + wall["sheathing_r"] + wall["gypsum_r"] + wall["int_air_film_r"]
        return (1.0 - ff) / (common + cav_r) + ff / (common + wall["stud_r"])

    r_ff = roof["framing_factor"]
    common_roof = roof["ext_air_film_r"] + roof["deck_r"] + roof["ci_r"] + roof["int_air_film_r"]
    u_roof = (1.0 - r_ff) / (common_roof + roof["cavity_r"]) + r_ff / (common_roof + roof["framing_r"])
    ua_roof = geom["roof_ceiling_area_sqft"] * u_roof
    ua_doors = door_area * door_info["u_factor"]
    ua_slab = geom["slab_perimeter_lf"] * slab["f_factor"]

    u_wall_cur = wall_u(wall["cavity_r"], wall["ci_r"])
    ua_cur = net_wall_area * u_wall_cur + ua_roof + win_area * avg_win_u + ua_doors + ua_slab

    # Builder baseline UA
    b = BASIS["baseline"]
    u_wall_base = wall_u(b["cavity_r"], b["ci_r"])
    ua_base = net_wall_area * u_wall_base + ua_roof + win_area * b["window_u"] + ua_doors + ua_slab

    # Incremental CapEx vs builder baseline
    uc = BASIS["unit_costs"]
    capex_cavity = max(0.0, (wall["cavity_r"] - b["cavity_r"]) / 2.0) * uc["cavity_r19_to_r21_usd_per_sqft_wall"] * net_wall_area
    ci_in = wall.get("ci_thickness_in", 0.0)
    capex_ci = (ci_in * uc["mineral_wool_ci_usd_per_sqft_per_inch"] + uc["ci_furring_fasteners_usd_per_sqft"]) * net_wall_area if ci_in > 0 else 0.0

    # Window upgrade cost (interpolated from U-factor improvement relative to U-0.32 -> U-0.28 -> U-0.24)
    u_imp = max(0.0, b["window_u"] - avg_win_u)
    if u_imp <= 0.001:
        win_delta_per_sf = 0.0
    elif u_imp <= 0.04:
        win_delta_per_sf = (u_imp / 0.04) * uc["window_u028_shgc023_delta_usd_per_sqft"]
    else:
        win_delta_per_sf = uc["window_u028_shgc023_delta_usd_per_sqft"] + ((u_imp - 0.04) / 0.04) * (
            uc["window_u024_shgc020_delta_usd_per_sqft"] - uc["window_u028_shgc023_delta_usd_per_sqft"]
        )
    capex_windows = win_delta_per_sf * win_area
    capex_air = max(0.0, b["ach50"] - ach50) * uc["airtightness_usd_per_ach50_reduction"]

    calcs = snap.get("calcs") or {}
    mj = calcs.get("manual-j-lite") or calcs.get("manual_j_lite")
    if mj and isinstance(mj.get("result"), dict) and "recommended_nominal_tons" in (mj["result"].get("summary") or {}):
        tons_cur = float(mj["result"]["summary"]["recommended_nominal_tons"])
        tons_base = float(b["nominal_hvac_tons"])
        hvac_sizing_source = "calc:manual-j-lite"
        upstream_mj = {"binding_id": mj.get("binding_id"), "input_hash": mj.get("input_hash")}
    else:
        tons_cur = _est_nominal_tons(ua_cur, win_area, avg_shgc, volume_cuft, ach50, erv_cfm, erv_sens_eff, dt_cool)
        tons_base = _est_nominal_tons(ua_base, win_area, b["window_shgc"], volume_cuft, b["ach50"], erv_cfm, erv_sens_eff, dt_cool)
        hvac_sizing_source = "internal_fallback"
        upstream_mj = None
    capex_hvac = ((tons_cur - tons_base) / 0.5) * uc["hvac_usd_per_half_ton"]

    total_capex_delta = capex_cavity + capex_ci + capex_windows + capex_air + capex_hvac

    # Annual energy & savings
    kwh_h_cur, kwh_c_cur = _annual_hvac_kwh(ua_cur, win_area, avg_shgc, volume_cuft, ach50, erv_cfm, erv_sens_eff)
    kwh_h_base, kwh_c_base = _annual_hvac_kwh(ua_base, win_area, b["window_shgc"], volume_cuft, b["ach50"], erv_cfm, erv_sens_eff)
    kwh_cur = kwh_h_cur + kwh_c_cur
    kwh_base = kwh_h_base + kwh_c_base

    rate = BASIS["electricity_rate_usd_per_kwh"]
    cost_cur = kwh_cur * rate
    cost_base = kwh_base * rate
    annual_savings = cost_base - cost_cur
    payback_yrs = round(total_capex_delta / annual_savings, 1) if (total_capex_delta > 0 and annual_savings > 0) else None

    return {
        "engine": {"name": ENGINE_NAME, "version": ENGINE_VERSION},
        "summary": {
            "incremental_capex_vs_builder_usd": round(total_capex_delta, 0),
            "envelope_cost_per_sqft_delta_usd": round(total_capex_delta / floor_area, 2),
            "est_nominal_hvac_tons": tons_cur,
            "annual_hvac_kwh": round(kwh_cur, 0),
            "annual_hvac_cost_usd": round(cost_cur, 0),
            "annual_savings_vs_builder_usd": round(annual_savings, 0),
            "simple_payback_years": payback_yrs,
        },
        "details": {
            "capex_breakdown_usd": {
                "wall_cavity_upgrade": round(capex_cavity, 0),
                "exterior_mineral_wool_ci_and_furring": round(capex_ci, 0),
                "window_glazing_upgrade": round(capex_windows, 0),
                "airtightness_detailing": round(capex_air, 0),
                "hvac_sizing_delta": round(capex_hvac, 0),
                "total_delta": round(total_capex_delta, 0),
            },
            "energy_breakdown_kwh": {
                "heating_kwh": round(kwh_h_cur, 0),
                "cooling_and_latent_kwh": round(kwh_c_cur, 0),
                "total_kwh": round(kwh_cur, 0),
                "builder_baseline_kwh": round(kwh_base, 0),
                "kwh_saved_per_year": round(kwh_base - kwh_cur, 0),
            },
            "hvac_sizing_source": hvac_sizing_source,
            "upstream_manual_j": upstream_mj,
            "unit_cost_basis": BASIS,
        },
    }


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else None
    snap = load_snapshot(path)
    print(json.dumps(compute(snap), indent=2))


if __name__ == "__main__":
    main()
