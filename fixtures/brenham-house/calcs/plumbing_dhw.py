#!/usr/bin/env python3
"""Deterministic 2021 IPC WSFU plumbing hydraulics & HPWH / IECC R403.5 DHW calculator.

Reads a resolved house-sot snapshot on stdin and emits deterministic JSON on stdout.

Standards:
  - 2021 IPC Appendix E (Table E103.3(2) private WSFU, Table E103.3(3) Hunter's curve GPM)
  - Hazen-Williams pipe friction for PEX-A (C=150) / Type L copper (C=130)
  - DOE / ASHRAE residential peak-hour DHW First-Hour Rating (FHR) & UEF annual energy
  - 2021 IECC R403.5 hot-water distribution, R-4 pipe insulation & demand-controlled recirc
"""
import json
import math
import sys

ENGINE = {"name": "plumbing-dhw", "version": "0.1.0"}

# 2021 IPC Table E103.3(2) Private-Use Water Supply Fixture Units (combined total WSFU)
IPC_WSFU_PRIVATE = {
    "wc_flush_tank_1_6gpf": 2.2,
    "lavatory": 0.7,
    "shower_single": 1.4,
    "shower_dual_head": 2.8,
    "bathtub_soaking": 2.0,
    "kitchen_sink": 1.4,
    "bar_prep_sink": 0.7,
    "dishwasher": 1.4,
    "clothes_washer": 1.4,
    "hose_bibb": 2.5,
}

# 2021 IPC Table E103.3(3) Flush-Tank Hunter's Curve: (WSFU, GPM)
HUNTER_TANK_TABLE = [
    (1, 3.0), (2, 5.0), (3, 6.5), (4, 8.0), (5, 9.4), (6, 10.7),
    (8, 12.8), (10, 14.6), (12, 16.0), (15, 17.6), (20, 19.6),
    (25, 21.5), (30, 23.3), (35, 24.9), (40, 26.3), (45, 27.7),
    (50, 29.1), (60, 32.0), (70, 35.0), (80, 38.0), (90, 41.0), (100, 43.5),
]

# Nominal PEX-A SDR9 inside diameters (in) per ASTM F876
PEX_A_ID_IN = {
    0.5: 0.475,
    0.75: 0.671,
    1.0: 0.862,
    1.25: 1.054,
    1.5: 1.244,
}


def hunter_gpm(wsfu):
    if wsfu <= 0:
        return 0.0
    if wsfu <= HUNTER_TANK_TABLE[0][0]:
        return HUNTER_TANK_TABLE[0][1]
    for i in range(len(HUNTER_TANK_TABLE) - 1):
        w0, g0 = HUNTER_TANK_TABLE[i]
        w1, g1 = HUNTER_TANK_TABLE[i + 1]
        if w0 <= wsfu <= w1:
            t = (wsfu - w0) / (w1 - w0)
            return g0 + t * (g1 - g0)
    w0, g0 = HUNTER_TANK_TABLE[-2]
    w1, g1 = HUNTER_TANK_TABLE[-1]
    return g1 + (wsfu - w1) * (g1 - g0) / (w1 - w0)


def pipe_hydraulics(gpm, id_in, length_ft, c_hw=150.0):
    """Velocity (fps) and Hazen-Williams pressure drop (psi) over equivalent length."""
    if gpm <= 0 or id_in <= 0:
        return 0.0, 0.0
    vel_fps = 0.4085 * gpm / (id_in ** 2)
    # Hazen-Williams: dp_psi_per_100ft = 452 * (Q^1.852) / (C^1.852 * d^4.87)
    dp_per_100 = 452.0 * (gpm ** 1.852) / ((c_hw ** 1.852) * (id_in ** 4.87))
    dp_psi = dp_per_100 * (length_ft / 100.0)
    return round(vel_fps, 2), round(dp_psi, 2)


def main():
    snap = json.load(sys.stdin)
    ents = snap["entities"]
    plumb = ents["system.plumbing"]["data"]
    elec = ents.get("system.electrical", {}).get("data", {})

    # 1. WSFU & Hunter's curve peak demand
    fixtures = plumb["fixtures"]
    breakdown = {}
    total_wsfu = 0.0
    for fx, count in fixtures.items():
        unit_wsfu = IPC_WSFU_PRIVATE.get(fx)
        if unit_wsfu is None:
            raise ValueError(f"Unknown fixture key '{fx}' in system.plumbing.fixtures")
        sub = round(unit_wsfu * count, 2)
        breakdown[fx] = {"count": count, "unit_wsfu": unit_wsfu, "total_wsfu": sub}
        total_wsfu += sub
    total_wsfu = round(total_wsfu, 2)
    peak_gpm = round(hunter_gpm(total_wsfu), 2)

    # 2. Supply hydraulics (service main + critical branch)
    sup = plumb["municipal_supply"]
    static_psi = float(sup["static_pressure_psi"])
    meter_loss_psi = float(sup.get("meter_and_backflow_loss_psi", 6.5))
    elev_ft = float(sup.get("highest_fixture_elevation_ft", 7.0))
    elev_loss_psi = round(elev_ft * 0.433, 2)
    min_res_psi = float(sup.get("min_residual_pressure_psi", 25.0))

    main_nom = float(plumb["main_supply_nominal_in"])
    main_id = PEX_A_ID_IN[main_nom]
    c_hw = float(plumb.get("hazen_williams_c", 150.0))
    main_eq_len = float(plumb["main_equivalent_length_ft"])
    branch_nom = float(plumb.get("critical_branch_nominal_in", 0.75))
    branch_id = PEX_A_ID_IN[branch_nom]
    branch_eq_len = float(plumb["longest_hot_run_ft"]) * float(plumb.get("fitting_allowance_factor", 1.25))
    branch_gpm = float(plumb.get("critical_branch_design_gpm", 5.5))

    main_vel, main_dp = pipe_hydraulics(peak_gpm, main_id, main_eq_len, c_hw)
    branch_vel, branch_dp = pipe_hydraulics(branch_gpm, branch_id, branch_eq_len, c_hw)
    total_loss_psi = round(meter_loss_psi + elev_loss_psi + main_dp + branch_dp, 2)
    residual_psi = round(static_psi - total_loss_psi, 2)

    max_cold_vel = float(plumb.get("max_cold_velocity_fps", 8.0))
    max_hot_vel = float(plumb.get("max_hot_velocity_fps", 5.0))
    hydraulics_pass = (
        main_vel <= max_cold_vel
        and branch_vel <= max_hot_vel
        and residual_psi >= min_res_psi
    )

    # 3. HPWH First-Hour Rating (FHR), annual DHW energy, and CZ 2A ambient cooling credit
    hp = plumb["water_heater"]
    t_supply = float(hp.get("setpoint_f", 120.0))
    t_cold = float(sup.get("cold_inlet_temp_f", 68.0))  # Brenham CZ 2A annual mean ground/main temp
    dt_f = t_supply - t_cold

    # Peak-hour demand (GPH): bedrooms/occupants + simultaneous master shower + laundry/kitchen draws
    peak_hour_gph = float(hp["peak_hour_demand_gph"])
    hpwh_fhr = float(hp["first_hour_rating_gph"])
    fhr_margin = round(hpwh_fhr - peak_hour_gph, 1)
    hpwh_fhr_passes = hpwh_fhr >= peak_hour_gph

    daily_gal = float(hp["design_daily_hot_water_gal"])
    uef = float(hp["uef"])
    # Thermal energy required per year: gal/day * 365 * 8.33 lb/gal * dt_f BTU/lb
    annual_thermal_btu = daily_gal * 365.0 * 8.33 * dt_f
    annual_thermal_kwh = annual_thermal_btu / 3412.14
    annual_dhw_kwh = round(annual_thermal_kwh / uef, 1)

    # Ambient heat extracted by HPWH (Q_evap = Q_out - W_in = Q_out * (1 - 1/UEF))
    # In CZ 2A, conditioned/utility-room placement yields a net HVAC cooling credit during the ~70% cooling season.
    cool_frac = float(hp.get("cz2a_cooling_season_credit_fraction", 0.65))
    hvac_cop = float(hp.get("hvac_seasonal_cooling_cop", 4.2))
    heat_extracted_kwh_yr = annual_thermal_kwh * max(0.0, 1.0 - (1.0 / uef))
    annual_cooling_credit_kwh = round((heat_extracted_kwh_yr * cool_frac) / hvac_cop, 1)

    # 4. Demand-controlled recirculation loop (2021 IECC R403.5)
    rc = plumb["recirculation"]
    loop_len_ft = float(rc["loop_length_ft"])
    loop_nom = float(rc.get("pipe_nominal_in", 0.5))
    loop_id = PEX_A_ID_IN[loop_nom]
    pipe_r = float(rc.get("insulation_r_value", 4.0))
    # Volume in longest run (gal) = pi * (id/2)^2 * len_in / 231
    longest_run_ft = float(plumb["longest_hot_run_ft"])
    vol_longest_gal = math.pi * ((branch_id / 2.0) ** 2) * (longest_run_ft * 12.0) / 231.0
    # Demand pump flow (GPM) purges loop before draw
    pump_gpm = float(rc.get("pump_flow_gpm", 3.5))
    loop_vol_gal = math.pi * ((loop_id / 2.0) ** 2) * (loop_len_ft * 12.0) / 231.0
    recirc_wait_sec = round((loop_vol_gal / pump_gpm) * 60.0, 1)
    unrecirc_wait_sec = round((vol_longest_gal / 1.8) * 60.0, 1)  # 1.8 GPM showerhead

    # Heat loss per ft of insulated 1/2" PEX (R-4) at dt_pipe = 120 - 75 = 45 F
    # Effective cylindrical R-value ~ pipe_r + 0.68 (air film) -> U_linear = 2*pi / ln(r_out/r_in) approx ~ 0.16 BTU/(h*ft*F)
    u_linear = 0.64 / (pipe_r + 0.68)  # BTU / (h * ft * F)
    dt_pipe = t_supply - float(rc.get("ambient_temp_f", 75.0))
    active_hr_day = float(rc.get("demand_active_hours_per_day", 1.5))
    loss_btuh_active = u_linear * loop_len_ft * dt_pipe
    recirc_loss_kwh_yr = round((loss_btuh_active * active_hr_day * 365.0) / (3412.14 * uef), 1)
    # Compare vs continuous 24/7 recirc
    cont_recirc_loss_kwh_yr = round((loss_btuh_active * 24.0 * 365.0) / (3412.14 * uef), 1)

    # 5. Cross-check HPWH electrical VA against system.electrical
    hpwh_va = int(hp.get("nameplate_va", 4500))
    panel_hpwh_va = (elec.get("fixed_appliances_va") or {}).get("heat_pump_water_heater")
    elec_va_consistent = (panel_hpwh_va is not None and int(panel_hpwh_va) == hpwh_va)

    out = {
        "engine": ENGINE,
        "summary": {
            "total_wsfu": total_wsfu,
            "peak_demand_gpm": peak_gpm,
            "main_pipe_spec": f'{main_nom:g}" PEX-A (ID {main_id}")',
            "main_velocity_fps": main_vel,
            "max_cold_velocity_fps": max_cold_vel,
            "critical_branch_velocity_fps": branch_vel,
            "max_hot_velocity_fps": max_hot_vel,
            "static_pressure_psi": static_psi,
            "total_pressure_loss_psi": total_loss_psi,
            "residual_pressure_psi": residual_psi,
            "min_residual_pressure_psi": min_res_psi,
            "hydraulics_pass": hydraulics_pass,
            "hpwh_tank_gal": hp["tank_gal"],
            "hpwh_uef": uef,
            "peak_hour_dhw_gph": peak_hour_gph,
            "hpwh_fhr_gph": hpwh_fhr,
            "fhr_margin_gph": fhr_margin,
            "hpwh_fhr_passes": hpwh_fhr_passes,
            "annual_dhw_kwh": annual_dhw_kwh,
            "annual_cooling_credit_kwh": annual_cooling_credit_kwh,
            "pipe_insulation_r": pipe_r,
            "recirc_wait_sec": recirc_wait_sec,
            "unrecirc_wait_sec": unrecirc_wait_sec,
            "recirc_loop_loss_kwh_yr": recirc_loss_kwh_yr,
            "continuous_recirc_loss_kwh_yr": cont_recirc_loss_kwh_yr,
            "hpwh_nameplate_va": hpwh_va,
            "electrical_panel_hpwh_va": panel_hpwh_va,
            "electrical_va_consistent": elec_va_consistent,
        },
        "details": {
            "fixture_wsfu_breakdown": breakdown,
            "pressure_budget_psi": {
                "static_psi": static_psi,
                "meter_and_backflow_loss_psi": meter_loss_psi,
                "elevation_loss_psi": elev_loss_psi,
                "main_friction_loss_psi": main_dp,
                "critical_branch_friction_loss_psi": branch_dp,
                "residual_psi": residual_psi,
            },
            "dhw_thermal": {
                "setpoint_f": t_supply,
                "cold_inlet_temp_f": t_cold,
                "delta_t_f": dt_f,
                "daily_hot_water_gal": daily_gal,
                "annual_thermal_kwh": round(annual_thermal_kwh, 1),
                "ambient_heat_extracted_kwh_yr": round(heat_extracted_kwh_yr, 1),
            },
            "recirculation": {
                "control_mode": rc.get("control_mode", "demand_pushbutton_occupancy"),
                "loop_length_ft": loop_len_ft,
                "loop_volume_gal": round(loop_vol_gal, 2),
                "longest_branch_volume_gal": round(vol_longest_gal, 2),
                "active_loss_btuh": round(loss_btuh_active, 1),
                "demand_active_hours_per_day": active_hr_day,
                "annual_savings_vs_continuous_kwh": round(cont_recirc_loss_kwh_yr - recirc_loss_kwh_yr, 1),
            },
        },
        "assumptions": [
            "2021 IPC Table E103.3(2) private-use WSFU and Table E103.3(3) flush-tank Hunter's curve.",
            f"Brenham TX municipal supply assumed {static_psi:.0f} psi static, {t_cold:.0f} F annual mean cold-water inlet.",
            f"PEX-A ASTM F876 SDR9 (Hazen-Williams C={c_hw:.0f}); max velocity {max_cold_vel:.0f} fps cold / {max_hot_vel:.0f} fps hot.",
            "HPWH in conditioned utility room yields CZ 2A cooling-season HVAC credit (65% cooling season, COP 4.2).",
            "2021 IECC R403.5 demand-controlled recirc loop with R-4 continuous pipe insulation.",
        ],
    }
    json.dump(out, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
