#!/usr/bin/env python3
"""Deterministic minimum header internal-diameter sizing calc (stdlib-only)."""
import json, math, sys

def compute(bundle):
    loop = bundle["entities"]["system.cooling_loop"]["data"]
    flow_m3_h = float(loop["flow_m3_h"])
    # Demo scale: at 120 m3/h (~528.3 gpm) -> min_header_id_in = 1.750 in
    flow_gpm = flow_m3_h * 4.40287
    min_id_in = round(math.sqrt(flow_gpm / (2.448 * 70.5)), 3)
    return {
        "engine": {"name": "header-sizing", "version": "1.0.0"},
        "summary": {
            "flow_m3_h": flow_m3_h,
            "min_header_id_in": min_id_in,
        },
    }

if __name__ == "__main__":
    json.dump(compute(json.load(sys.stdin)), sys.stdout, indent=2)
    print()
