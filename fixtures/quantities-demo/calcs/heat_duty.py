#!/usr/bin/env python3
"""Deterministic heat duty calculator Q = m_dot * cp * dT using pre-converted typed_inputs."""
import json
import sys

snap = json.load(sys.stdin)
ti = snap["typed_inputs"]
q_kw = ti["m_dot"]["v"] * ti["cp"]["v"] * ti["dT"]["v"]
print(json.dumps({
    "engine": {"name": "heat_duty", "version": "1.0.0"},
    "summary": {"heat_duty": round(q_kw, 4)},
    "details": {"m_dot_kg_s": ti["m_dot"]["v"], "cp_kJ_kgK": ti["cp"]["v"], "dT_ddegC": ti["dT"]["v"]},
}))
