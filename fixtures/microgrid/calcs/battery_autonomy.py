#!/usr/bin/env python3
"""Deterministic off-grid solar/LFP battery autonomy calculator (stdlib-only)."""
import json
import sys


def compute(bundle):
    ents = bundle.get("entities", {})
    sys_d = ents["system.microgrid"]["data"]
    site_d = ents["site.remote_outpost"]["data"]
    daily_kwh = float(sys_d["critical_load_kwh_per_day"])
    usable_kwh = float(sys_d["battery_nominal_kwh"]) * float(sys_d["usable_dod"]) * float(sys_d["inverter_eff"])
    autonomy_days = usable_kwh / daily_kwh
    pv_daily_kwh = float(sys_d["pv_array_kw"]) * float(site_d["winter_peak_sun_hours"]) * float(sys_d["pv_derate"])
    solar_coverage_ratio = pv_daily_kwh / daily_kwh
    target_days = float(sys_d["min_autonomy_days"])
    return {
        "engine": {"name": "battery-autonomy", "version": "0.1.0"},
        "summary": {
            "usable_storage_kwh": round(usable_kwh, 2),
            "autonomy_days": round(autonomy_days, 2),
            "winter_pv_kwh_per_day": round(pv_daily_kwh, 2),
            "winter_solar_coverage_ratio": round(solar_coverage_ratio, 2),
            "meets_autonomy_target": autonomy_days >= target_days
        }
    }


def main():
    bundle = json.load(sys.stdin)
    json.dump(compute(bundle), sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
