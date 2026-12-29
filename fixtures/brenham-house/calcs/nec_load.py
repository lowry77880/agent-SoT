#!/usr/bin/env python3
"""External deterministic calculator: NEC Article 220 Standard Method Residential Load.

Reads resolved House SoT JSON (from `sot.py resolve` or `sot.py read`) via file arg or stdin.
Python 3 stdlib only.
"""
import json
import sys

ENGINE_NAME = "nec-220-load"
ENGINE_VERSION = "0.2.0"


def load_snapshot(path=None):
    raw = open(path, encoding="utf-8").read() if path and path != "-" else sys.stdin.read()
    doc = json.loads(raw)
    if "result" in doc and "entities" in doc["result"]:
        return doc["result"]
    return doc


def compute(snap):
    ents = snap["entities"]
    elec = ents["system.electrical"]["data"]
    geom = ents["envelope.geometry"]["data"]

    area = geom["conditioned_floor_area_sqft"]
    voltage = elec.get("voltage_v", 240)

    # NEC 220.14(J) / 220.42: General lighting + small appliance + laundry
    gen_lighting_va = 3.0 * area
    small_app_va = elec.get("small_appliance_circuits", 2) * 1500.0
    laundry_va = elec.get("laundry_circuits", 1) * 1500.0
    gen_subtotal = gen_lighting_va + small_app_va + laundry_va

    # NEC Table 220.42 demand factors
    if gen_subtotal <= 3000.0:
        gen_demand_va = gen_subtotal
    elif gen_subtotal <= 120000.0:
        gen_demand_va = 3000.0 + 0.35 * (gen_subtotal - 3000.0)
    else:
        gen_demand_va = 3000.0 + 0.35 * 117000.0 + 0.25 * (gen_subtotal - 120000.0)

    # NEC 220.53: Fixed appliances (75% demand if 4 or more fastened-in-place appliances)
    fixed_dict = elec.get("fixed_appliances_va", {})
    fixed_count = sum(1 for v in fixed_dict.values() if v > 0)
    fixed_raw_va = sum(fixed_dict.values())
    fixed_factor = 0.75 if fixed_count >= 4 else 1.0
    fixed_demand_va = fixed_raw_va * fixed_factor

    # NEC 220.54: Clothes dryer (min 5000 VA)
    dryer_va = max(5000.0, float(elec.get("dryer_nameplate_va", 0))) if elec.get("dryer_nameplate_va", 0) > 0 else 0.0

    # NEC Table 220.55 Col C: 1 household range <= 12 kW -> 8000 VA
    range_np = float(elec.get("range_nameplate_va", 0))
    if range_np <= 0:
        range_demand_va = 0.0
    elif range_np <= 12000.0:
        range_demand_va = 8000.0
    else:
        extra_kw = round((range_np - 12000.0) / 1000.0)
        range_demand_va = 8000.0 * (1.0 + 0.05 * extra_kw)

    # NEC 220.60: Noncoincident loads (larger of HVAC cooling vs heating)
    hvac_cool_va = float(elec.get("hvac_cooling_va", 0))
    hvac_heat_va = float(elec.get("hvac_heating_va", 0))
    hvac_demand_va = max(hvac_cool_va, hvac_heat_va)
    hvac_governing = "heating" if hvac_heat_va >= hvac_cool_va else "cooling"

    # NEC 220.57: EVSE at 100% (min 7200 VA or nameplate)
    ev_va = float(elec.get("ev_charger_va", 0))
    ev_demand_va = max(7200.0, ev_va) if ev_va > 0 else 0.0

    # NEC 220.50 / 430.24: 25% of largest motor
    if hvac_governing == "cooling":
        largest_motor_va = hvac_cool_va
    else:
        # Largest non-HVAC motor among fixed appliances (dishwasher/disposal/dehum)
        largest_motor_va = max([float(fixed_dict.get(k, 0)) for k in ("dishwasher", "dedicated_dehumidifier", "disposal")] + [0.0])
    largest_motor_25pct_va = 0.25 * largest_motor_va

    total_va = gen_demand_va + fixed_demand_va + dryer_va + range_demand_va + hvac_demand_va + ev_demand_va + largest_motor_25pct_va
    required_amps = total_va / voltage

    if required_amps <= 100:
        rec_panel = "100A"
    elif required_amps <= 200:
        rec_panel = "200A"
    elif required_amps <= 320:
        rec_panel = "320A/400A"
    else:
        rec_panel = "400A"

    return {
        "engine": {"name": ENGINE_NAME, "version": ENGINE_VERSION},
        "summary": {
            "total_calculated_va": round(total_va),
            "required_amps_at_240v": round(required_amps, 1),
            "recommended_service_panel": rec_panel,
            "fits_200a_without_load_mgmt": required_amps <= 200.0,
            "hvac_governing_mode": hvac_governing,
        },
        "details": {
            "general_lighting_va": round(gen_lighting_va),
            "small_appliance_va": round(small_app_va),
            "laundry_va": round(laundry_va),
            "general_subtotal_va": round(gen_subtotal),
            "general_demand_va": round(gen_demand_va),
            "fixed_appliances_count": fixed_count,
            "fixed_appliances_raw_va": round(fixed_raw_va),
            "fixed_appliances_demand_factor": fixed_factor,
            "fixed_appliances_demand_va": round(fixed_demand_va),
            "dryer_demand_va": round(dryer_va),
            "range_demand_va": round(range_demand_va),
            "hvac_demand_va": round(hvac_demand_va),
            "ev_charger_demand_va": round(ev_demand_va),
            "largest_motor_25pct_va": round(largest_motor_25pct_va),
        },
    }


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else None
    snap = load_snapshot(path)
    print(json.dumps(compute(snap), indent=2))


if __name__ == "__main__":
    main()
