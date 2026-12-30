"""CLI handlers for v2.0-alpha typed quantity commands (define-unit, migrate-units)."""
import copy
import json

from .core import (
    SotError,
    cached_state,
    check_role,
    manifest,
    now_iso,
    state_head,
    store_permissions,
)
from .schema_check import append_event, append_events_batch
from .cli_write import _evidence


def cmd_define_unit(a):
    check_role(a.role, "propose")
    from .quantities import validate_unit_definition
    aliases = [x.strip() for x in (a.aliases or "").split(",") if x.strip()] if isinstance(a.aliases, str) else list(a.aliases or [])
    payload = {
        "unit": a.unit.strip(),
        "dimension": a.dimension.strip(),
        "si_unit": (a.si_unit or a.unit).strip(),
        "scale": float(a.scale),
        "offset": float(getattr(a, "offset", 0.0) or 0.0),
        "kind": getattr(a, "kind", None) or "linear",
        "ref": getattr(a, "ref", None) or None,
        "aliases": aliases,
    }
    errs = validate_unit_definition(payload)
    if errs:
        raise SotError("; ".join(errs))
    st = cached_state()
    _, head_hash, _, _ = state_head(st)
    head_id = st.get("head_event_id")
    ev = {
        "type": "unit.defined",
        "subject": f"unit.{payload['unit']}",
        "actor": a.actor or f"{a.role}.agent",
        "role": a.role,
        "timestamp": now_iso(),
        "rationale": a.rationale,
        "evidence": _evidence(a.evidence) if getattr(a, "evidence", None) else [{"kind": "standard", "ref": f"unit:{payload['unit']}"}],
        "parents": [head_id] if head_id else [],
        "input_set": None,
        "status": "Verified" if "verify" in store_permissions().get(a.role, set()) else "Calculated",
        "payload": payload,
    }
    sealed = append_event(ev, dry_run=bool(getattr(a, "dry_run", False)), expected_head=getattr(a, "expected_head", None))
    print(json.dumps({"dry_run": bool(getattr(a, "dry_run", False)), "appended": not bool(getattr(a, "dry_run", False)), "event": sealed}, indent=2, ensure_ascii=False))
    return 0


def cmd_migrate_units(a):
    check_role(a.role, "propose")
    from .quantities import _field_spec_for, _is_num, load_field_schemas
    st = cached_state()
    mdoc = {}
    try:
        mdoc = manifest()
    except Exception:
        pass
    fschemas = load_field_schemas(mdoc)
    if not fschemas:
        raise SotError("no field_schemas declared in manifest.json or schemas/fields.json")
    target_ent = getattr(a, "entity", None)
    events = []
    upgraded = []
    for eid, ent in sorted(st["entities"].items()):
        if target_ent and eid != target_ent:
            continue
        data = ent.get("data")
        if not isinstance(data, dict):
            continue
        kind = ent.get("kind", "")
        changes = {}
        fp_updates = {}
        for k, val in data.items():
            if not _is_num(val):
                continue
            spec = _field_spec_for(fschemas, kind, k)
            if not spec or not spec.get("default_unit"):
                continue
            du = spec["default_unit"]
            changes[k] = {"v": val, "unit": du}
            existing_fp = copy.deepcopy((ent.get("field_provenance") or {}).get(k) or {})
            existing_fp["kind"] = existing_fp.get("kind") or "assumed"
            existing_fp["origin"] = "inferred"
            existing_fp["rationale"] = f"Upgraded bare number using schema default_unit '{du}'."
            fp_updates[k] = existing_fp
            upgraded.append({"entity": eid, "field": k, "from": val, "to": changes[k], "origin": "inferred"})
        if not changes:
            continue
        ev = {
            "type": "entity.revised",
            "subject": eid,
            "actor": a.actor or f"{a.role}.agent",
            "role": a.role,
            "timestamp": now_iso(),
            "rationale": a.rationale or "Upgrade legacy bare numbers to typed quantities using schema default_unit",
            "evidence": [{"kind": "statement", "ref": "migrate-units:schema-default_unit"}],
            "parents": [ent["history"][-1]] if ent.get("history") else [],
            "input_set": None,
            "status": ent.get("status", "Preliminary"),
            "payload": {"kind": kind, "data": changes, "field_provenance": fp_updates},
        }
        events.append(ev)
    dry_run = bool(getattr(a, "dry_run", False))
    sealed = append_events_batch(events, dry_run=dry_run, expected_head=getattr(a, "expected_head", None)) if events else []
    print(json.dumps({"dry_run": dry_run, "upgraded_count": len(upgraded), "events_count": len(sealed), "upgraded": upgraded}, indent=2, ensure_ascii=False))
    return 0


