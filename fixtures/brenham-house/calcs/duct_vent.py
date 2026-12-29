#!/usr/bin/env python3
"""Deterministic ACCA Manual D duct sizing, TESP & ASHRAE 62.2-2019 ERV calculator.

Reads a resolved house-sot snapshot (with live upstream 'calcs' map from sot.py
recompute or calc:manual-j-lite selector) on stdin and emits deterministic JSON on stdout.

Standards:
  - ACCA Manual D (3rd ed.) / ASHRAE Fundamentals Ch. 21 galvanized sheet-metal friction
  - ASHRAE Standard 62.2-2019 §4.1.1 & §4.1.2 (whole-building ventilation + infiltration credit)
"""
import json
import math
import sys

ENGINE = {"name": "duct-vent", "version": "0.1.0"}

# Standard ASHRAE Fundamentals Ch. 21 galvanized steel friction (epsilon = 0.0003 ft, std air)
# Altshul-Tsal approximation for friction factor f, returning in. wg per 100 ft.
def friction_rate_in_wg_per_100ft(cfm, diam_in, roughness_ft=0.0003):
    if cfm <= 0 or diam_in <= 0:
        return 0.0, 0.0
    d_ft = diam_in / 12.0
    area_ft2 = math.pi * (d_ft ** 2) / 4.0
    vel_fpm = cfm / area_ft2
    vel_fps = vel_fpm / 60.0
    # Kinematic viscosity of standard air at 70 F: 1.63e-4 ft^2/s
    re = max(vel_fps * d_ft / 1.63e-4, 2300.0)
    f_prime = 0.11 * ((roughness_ft / d_ft) + (68.0 / re)) ** 0.25
    f = f_prime if f_prime >= 0.018 else (0.85 * f_prime + 0.0028)
    # Darcy-Weisbach pressure drop per 100 ft: dp_in_wg = f * (100/D) * (V_fpm / 4005)^2
    vp = (vel_fpm / 4005.0) ** 2
    fr = f * (100.0 / d_ft) * vp
    return round(vel_fpm, 1), round(fr, 4)


def huebscher_equiv_diam(w_in, h_in):
    """ASHRAE Huebscher rectangular-to-round equivalent diameter (in)."""
    return 1.30 * ((w_in * h_in) ** 0.625) / ((w_in + h_in) ** 0.25)


def size_round_duct(cfm, max_vel_fpm, max_fr):
    """Pick smallest standard even round duct (in) meeting velocity and friction limits."""
    for d in (6, 7, 8, 9, 10, 12, 14, 16, 18, 20, 22, 24):
        vel, fr = friction_rate_in_wg_per_100ft(cfm, d)
        if vel <= max_vel_fpm and fr <= max_fr:
            return {"round_in": d, "velocity_fpm": vel, "friction_in_wg_per_100ft": fr}
    d = 24
    vel, fr = friction_rate_in_wg_per_100ft(cfm, d)
    return {"round_in": d, "velocity_fpm": vel, "friction_in_wg_per_100ft": fr}


def size_rect_trunk(cfm, height_in, max_vel_fpm, max_fr):
    """Pick smallest standard 2-inch-increment rectangular galvanized trunk at fixed height."""
    for w in range(8, 38, 2):
        deq = huebscher_equiv_diam(w, height_in)
        vel_actual = cfm / ((w * height_in) / 144.0)
        _, fr = friction_rate_in_wg_per_100ft(cfm, deq)
        if vel_actual <= max_vel_fpm and fr <= max_fr:
            return {
                "rect_in": f"{w}x{height_in}",
                "equiv_round_in": round(deq, 1),
                "velocity_fpm": round(vel_actual, 1),
                "friction_in_wg_per_100ft": fr,
            }
    w = 36
    deq = huebscher_equiv_diam(w, height_in)
    vel_actual = cfm / ((w * height_in) / 144.0)
    _, fr = friction_rate_in_wg_per_100ft(cfm, deq)
    return {
        "rect_in": f"{w}x{height_in}",
        "equiv_round_in": round(deq, 1),
        "velocity_fpm": round(vel_actual, 1),
        "friction_in_wg_per_100ft": fr,
    }


def ashrae_62_2_ventilation(area_sqft, bedrooms, height_ft, volume_cuft, ach50, wsf=0.48):
    """ASHRAE 62.2-2019 §4.1.1 & §4.1.2 whole-dwelling ventilation & infiltration credit."""
    q_tot = 0.03 * area_sqft + 7.5 * (bedrooms + 1)
    # Blower door flow at 50 Pa (CFM50)
    cfm50 = (ach50 * volume_cuft) / 60.0
    # Effective leakage area ELA (sq in) per ASHRAE 62.2: ELA = CFM50 / 10 (approx, at 4 Pa C_d=1)
    # Standard ASHRAE 62.2-2019 §4.1.2.1: Q_50 = cfm50; A_ext = area_sqft;
    # Q_inf = 0.052 * wsf * A_floor * (Q_50 / (A_floor * ...)) -> exact 62.2-2019 eq:
    # NL = 1000 * (ELA_sqft / A_floor) * (H / 8.2)^0.4, where ELA_sqft = cfm50 / (10 * 144) * ...
    # Using exact ASHRAE 62.2-2019 §4.1.2.1 formula:
    # Q_inf (cfm) = 0.052 * wsf * S * (Q_50 / (A_floor_or_S)) ->
    # Specifically, 62.2-2019 Eq. 4.5a: Q_inf = (Q_50 * wsf) / (c * (H / 8.2)^(-0.4))
    # In IP units (62.2-2019 Normative Appendix A / §4.1.2.1):
    # Q_inf_cfm = 0.052 * wsf * (H / 8.2)^0.4 * Q_50
    q_inf_raw = 0.052 * wsf * ((height_ft / 8.2) ** 0.4) * cfm50
    # 62.2-2019 §4.1.2 caps infiltration credit at 2/3 of Q_tot
    q_inf_credit = min(q_inf_raw, (2.0 / 3.0) * q_tot)
    q_fan_req = max(0.0, q_tot - q_inf_credit)
    return {
        "q_tot_cfm": round(q_tot, 1),
        "cfm50": round(cfm50, 1),
        "wsf_cz2a_brenham": wsf,
        "q_inf_raw_cfm": round(q_inf_raw, 1),
        "q_inf_credit_cfm": round(q_inf_credit, 1),
        "q_fan_required_cfm": round(q_fan_req, 1),
    }


def compute(snap):
    ents = snap["entities"]
    hvac = ents["system.hvac"]["data"]
    geom = ents["envelope.geometry"]["data"]
    proj = ents.get("project.house", {}).get("data", {})

    calcs = snap.get("calcs") or {}
    mj_entry = None
    for k, v in calcs.items():
        if "manual-j" in k or "manual_j" in k or (v.get("engine", {}).get("name") == "manual-j-lite"):
            mj_entry = v
            break
    if not mj_entry or not mj_entry.get("result"):
        raise ValueError("duct-vent requires upstream calc:manual-j-lite result in snapshot['calcs']")

    mj_sum = mj_entry["result"]["summary"]
    design_cfm = float(mj_sum["design_supply_cfm"])
    nominal_tons = float(mj_sum["recommended_nominal_tons"])
    cfm_per_ton = round(design_cfm / nominal_tons, 1) if nominal_tons else 0.0

    # Equipment static pressure budget (variable-speed inverter air handler, rated 0.50 in wg TESP)
    rated_tesp = 0.50
    # Component pressure drops (in wg)
    filter_drop = 0.14 if "MERV-13" in str(hvac.get("filtration", "")) else 0.08
    coil_drop = 0.15  # wet cooling coil at ~416 cfm/ton
    register_grille_drop = 0.05  # supply register + return grille
    damper_drop = 0.02
    component_drops = round(filter_drop + coil_drop + register_grille_drop + damper_drop, 3)
    asp = round(rated_tesp - component_drops, 3)

    # Longest effective duct path (TEL) for 3,500 sq ft single-story conditioned attic layout
    tel_supply_ft = 135.0
    tel_return_ft = 45.0
    tel_total_ft = tel_supply_ft + tel_return_ft
    target_fr = min(0.08, round((asp * 100.0) / tel_total_ft, 4))

    # Split supply into two main trunks (West great-room/primary 55%, East bedrooms/office 45%)
    west_cfm = round(design_cfm * 0.55, 1)
    east_cfm = round(design_cfm - west_cfm, 1)
    west_trunk = size_rect_trunk(west_cfm, height_in=10, max_vel_fpm=700.0, max_fr=target_fr)
    east_trunk = size_rect_trunk(east_cfm, height_in=10, max_vel_fpm=700.0, max_fr=target_fr)
    return_trunk = size_rect_trunk(design_cfm, height_in=12, max_vel_fpm=600.0, max_fr=target_fr)

    # Branch sizing: 12 supply branches (4 main-zone @ ~105 cfm, 8 room-zone @ ~78 cfm)
    main_branch_cfm = round(design_cfm * 0.40 / 4.0, 1)
    room_branch_cfm = round((design_cfm - 4.0 * main_branch_cfm) / 8.0, 1)
    main_branch = size_round_duct(main_branch_cfm, max_vel_fpm=600.0, max_fr=target_fr)
    room_branch = size_round_duct(room_branch_cfm, max_vel_fpm=600.0, max_fr=target_fr)

    # Actual duct static drop along governing path (West supply trunk + main branch + return trunk)
    gov_supply_fr = max(west_trunk["friction_in_wg_per_100ft"], main_branch["friction_in_wg_per_100ft"])
    duct_drop_supply = gov_supply_fr * (tel_supply_ft / 100.0)
    duct_drop_return = return_trunk["friction_in_wg_per_100ft"] * (tel_return_ft / 100.0)
    total_duct_drop = round(duct_drop_supply + duct_drop_return, 3)
    actual_tesp = round(component_drops + total_duct_drop, 3)
    tesp_passes = actual_tesp <= rated_tesp

    # ASHRAE 62.2-2019 ventilation & ERV check
    area_sqft = float(geom.get("conditioned_floor_area_sqft", proj.get("conditioned_area_sqft", 3500)))
    bedrooms = int(geom.get("bedrooms", 4))
    height_ft = float(geom.get("avg_ceiling_height_ft", 10.0))
    volume_cuft = float(geom.get("conditioned_volume_cuft", area_sqft * height_ft))
    ach50 = float(geom.get("target_airtightness_ach50", 2.0))
    vent = ashrae_62_2_ventilation(area_sqft, bedrooms, height_ft, volume_cuft, ach50, wsf=0.48)

    erv_spec = hvac.get("ventilation") or {}
    erv_cfm = float(erv_spec.get("continuous_cfm", 0.0))
    erv_margin_cfm = round(erv_cfm - vent["q_fan_required_cfm"], 1)
    erv_passes = erv_cfm >= vent["q_fan_required_cfm"]
    # Dedicated ERV duct sizing (6 in round supply/exhaust trunks at target ERV flow)
    erv_duct_cfm = max(erv_cfm, vent["q_fan_required_cfm"])
    erv_duct = size_round_duct(erv_duct_cfm, max_vel_fpm=500.0, max_fr=0.06)

    return {
        "engine": ENGINE,
        "basis": {
            "duct_standard": "ACCA Manual D (3rd ed.) / ASHRAE Fundamentals Ch. 21",
            "ventilation_standard": "ASHRAE Standard 62.2-2019 §4.1.1 & §4.1.2",
            "duct_location": hvac.get("duct_location", "conditioned_attic"),
            "upstream": {
                "source": "calc:manual-j-lite",
                "binding_id": mj_entry.get("binding_id"),
                "input_hash": mj_entry.get("input_hash"),
            },
        },
        "summary": {
            "design_supply_cfm": round(design_cfm, 1),
            "nominal_tons": nominal_tons,
            "cfm_per_ton": cfm_per_ton,
            "rated_tesp_in_wg": rated_tesp,
            "actual_tesp_in_wg": actual_tesp,
            "tesp_dcr": round(actual_tesp / rated_tesp, 3),
            "duct_sizing_passes": tesp_passes,
            "west_supply_trunk": west_trunk["rect_in"],
            "east_supply_trunk": east_trunk["rect_in"],
            "central_return_trunk": return_trunk["rect_in"],
            "ashrae_62_2_q_tot_cfm": vent["q_tot_cfm"],
            "ashrae_62_2_q_inf_credit_cfm": vent["q_inf_credit_cfm"],
            "ashrae_62_2_q_fan_required_cfm": vent["q_fan_required_cfm"],
            "specified_erv_cfm": erv_cfm,
            "erv_margin_cfm": erv_margin_cfm,
            "erv_meets_62_2": erv_passes,
            "overall_passes": bool(tesp_passes and erv_passes),
        },
        "static_pressure_budget_in_wg": {
            "rated_blower_tesp": rated_tesp,
            "merv13_media_filter": filter_drop,
            "wet_cooling_coil": coil_drop,
            "registers_and_grilles": register_grille_drop,
            "balancing_dampers": damper_drop,
            "component_total": component_drops,
            "available_static_pressure_asp": asp,
            "tel_total_ft": tel_total_ft,
            "design_friction_rate_in_wg_per_100ft": target_fr,
            "duct_drop_supply": round(duct_drop_supply, 3),
            "duct_drop_return": round(duct_drop_return, 3),
            "duct_drop_total": total_duct_drop,
            "actual_tesp": actual_tesp,
        },
        "duct_schedule": {
            "supply_trunks": [
                {"id": "trunk_supply_west", "zone": "Great room / kitchen / primary suite (55%)", "cfm": west_cfm, **west_trunk},
                {"id": "trunk_supply_east", "zone": "Secondary bedrooms / office / utility (45%)", "cfm": east_cfm, **east_trunk},
            ],
            "return_trunks": [
                {"id": "trunk_return_central", "zone": "Central low-velocity return (100%)", "cfm": round(design_cfm, 1), **return_trunk},
            ],
            "supply_branches": [
                {"id": "branch_main_zone", "count": 4, "cfm_each": main_branch_cfm, **main_branch},
                {"id": "branch_room_zone", "count": 8, "cfm_each": room_branch_cfm, **room_branch},
            ],
        },
        "ventilation_62_2": {
            **vent,
            "specified_erv_cfm": erv_cfm,
            "erv_margin_cfm": erv_margin_cfm,
            "erv_meets_62_2": erv_passes,
            "recommended_erv_duct_round_in": erv_duct["round_in"],
            "erv_duct_velocity_fpm": erv_duct["velocity_fpm"],
            "note": (
                "Specified ERV meets ASHRAE 62.2-2019."
                if erv_passes else
                f"SHORTFALL: specified {erv_cfm} cfm ERV is {abs(erv_margin_cfm)} cfm below ASHRAE 62.2-2019 required "
                f"{vent['q_fan_required_cfm']} cfm at {ach50} ACH50; upsize ERV continuous setpoint to >= {math.ceil(vent['q_fan_required_cfm'] / 5.0) * 5} cfm."
            ),
        },
    }


def main():
    snap = json.load(sys.stdin)
    print(json.dumps(compute(snap), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
