"""Commit-gate validation of pipe dimensions stored on line specs and process lines (stdlib only)."""
import math

from .core import SotError
from .v3_registry import is_v3_store


def check_pipe_dimension_events(base_st, sealed_list, mdoc=None):
    if not is_v3_store(base_st, mdoc):
        return
    kinds = {eid: ent.get("kind") for eid, ent in (base_st.get("entities") or {}).items()}
    for ev in sealed_list:
        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        if t == "entity.created":
            kinds[sid] = p.get("kind")
            data = p.get("data")
        elif t == "entity.revised":
            data = p.get("data")
        elif t == "cad.geometry_updated":
            if sid not in kinds:
                kinds[sid] = p.get("kind") or "plot_object"
            data = p.get("attributes")
        else:
            continue
        if kinds.get(sid) not in ("line_spec", "process_line") or not isinstance(data, dict):
            continue
        for key in ("od_m", "od", "outer_diameter", "insulation_m", "insulation_thickness", "insulation"):
            val = data.get(key)
            is_od = key in ("od_m", "od", "outer_diameter")
            if isinstance(val, dict) and "value" in val and "unit" in val:
                val = val["value"]
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                continue
            if not math.isfinite(val) or (val <= 0 if is_od else val < 0):
                need = "> 0" if is_od else ">= 0"
                raise SotError(f"[INV-19.invalid_dimension] '{sid}'.{key} must be {need} (got {val})")
