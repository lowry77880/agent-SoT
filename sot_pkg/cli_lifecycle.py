"""CLI handlers and subparsers for v2.0-alpha Increment 2 commands:
- stage-write: write a value to a specific lifecycle stage on an entity field
- set-governing: governed switch of the governing lifecycle stage on a field
- record-drift: record an S2 calibration.drift_discovered event on an instrument
- may-write: preflight check returning allowed / needs_change_request / denied
"""
import copy
import json

from .cli_write import _evidence
from .core import (
    SotError,
    cached_state,
    check_role,
    manifest,
    now_iso,
    state_head,
    store_permissions,
)
from .preflight import may_write_preflight
from .schema_check import append_event
from .stages import (
    is_stage_envelope,
    merge_stage_into_field,
    store_lifecycle_stages,
)
from .temporal import parse_iso_dt


def _parse_json_or_scalar(raw):
    if raw is None:
        return None
    if not isinstance(raw, str):
        return raw
    s = raw.strip()
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        return raw


def _stage_read_guard(a, ent):
    """Reject a stage write if its entity changed after the merged value was read."""
    try:
        mdoc = manifest()
    except Exception:
        mdoc = {}
    # Preserve opt-in stores' requirement that the caller itself supplies a concurrency guard.
    if isinstance(mdoc, dict) and str(mdoc.get("require_expected_version", "off")).lower() == "enforce":
        return None
    return {a.subject: int(ent.get("version", 1))}


def cmd_stage_write(a):
    check_role(a.role, "propose")
    st = cached_state()
    _tx_id = getattr(a, "tx_id", None)
    if a.subject not in st["entities"]:
        raise SotError(f"unknown entity '{a.subject}'. Create it first via 'propose'.")
    ent = st["entities"][a.subject]
    mdoc = {}
    try:
        mdoc = manifest()
    except Exception:
        pass
    allowed = store_lifecycle_stages(mdoc)
    val = _parse_json_or_scalar(a.value)
    if getattr(a, "unit", None):
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            val = {"v": val, "unit": a.unit}
        elif isinstance(val, dict) and "v" in val and "unit" not in val:
            val = dict(val, unit=a.unit)
    prov = None
    if getattr(a, "provenance", None):
        prov = _parse_json_or_scalar(a.provenance)
        if not isinstance(prov, dict):
            raise SotError("--provenance must be a JSON object")
    if getattr(a, "instrument", None):
        prov = dict(prov or {})
        prov["instrument"] = a.instrument
    prev_val = (ent.get("data") or {}).get(a.field)
    posture = getattr(a, "posture", "governing") or "governing"
    target_stage = getattr(a, "stage", None)
    if posture == "candidate":
        from .claims import make_candidate_entry, merge_candidate_into_field
        coord = {"stage": target_stage, "case": None} if target_stage else None
        cand_entry = make_candidate_entry(
            val,
            provenance=prov,
            author={"actor": a.actor or f"{a.role}.agent", "role": a.role},
            coord=coord,
        )
        merged, gov_changed = merge_candidate_into_field(prev_val, cand_entry), False
    else:
        if not target_stage:
            raise SotError(f"--stage is required for governing stage-write (allowed stages: {', '.join(allowed)}; or pass --posture candidate for unstaged candidate intake)")
        merged, gov_changed = merge_stage_into_field(
            prev_val,
            target_stage,
            val,
            provenance=prov,
            set_governing=bool(getattr(a, "set_governing", False)),
            allowed_stages=allowed,
        )
    payload = {
        "kind": ent["kind"],
        "data": {a.field: merged},
    }
    if gov_changed or getattr(a, "set_governing", False):
        payload["governing_switch"] = True
    if getattr(a, "allow_expired_calibration", False):
        payload["allow_expired_calibration"] = True
    if getattr(a, "source_pointer", None):
        sp_val = _parse_json_or_scalar(a.source_pointer)
        payload["source_pointer"] = sp_val if isinstance(sp_val, dict) else {"record_ref": str(sp_val)}
    ev = {
        "type": "entity.revised",
        "subject": a.subject,
        "actor": a.actor or f"{a.role}.agent",
        "role": a.role,
        "timestamp": now_iso(),
        "rationale": a.rationale,
        "evidence": _evidence(a.evidence) if getattr(a, "evidence", None) else [{"kind": "statement", "ref": f"stage-write:{target_stage or posture}"}],
        "parents": [ent["history"][-1]] if ent.get("history") else [],
        "input_set": None,
        "status": getattr(a, "status", None) or ent.get("status", "Preliminary"),
        "payload": payload,
    }
    if getattr(a, "effective_at", None):
        parse_iso_dt(a.effective_at)
        ev["effective_at"] = a.effective_at
    if getattr(a, "effective_until", None):
        parse_iso_dt(a.effective_until)
        ev["effective_until"] = a.effective_until
    if getattr(a, "change_request", None):
        ev["change_request"] = a.change_request
        payload["change_request_ref"] = a.change_request
    dry_run = bool(getattr(a, "dry_run", False))
    if _tx_id:
        ev["tx_id"] = _tx_id
        from .idempotency import check_tx_id_events
        _rep = check_tx_id_events(st, [ev])
        if _rep is not None:
            print(json.dumps({"dry_run": dry_run, "appended": False, "idempotent_replay": True, "event": _rep[0]}, indent=2, ensure_ascii=False))
            return 0
    sealed = append_event(ev, dry_run=dry_run, expected_head=getattr(a, "expected_head", None),
                          expected_subject_versions=_stage_read_guard(a, ent))
    print(json.dumps({
        "dry_run": dry_run,
        "appended": not dry_run,
        "subject": a.subject,
        "field": a.field,
        "stage": a.stage,
        "governing": merged.get("governing"),
        "governing_changed": gov_changed,
        "event": sealed,
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_set_governing(a):
    check_role(a.role, "propose")
    st = cached_state()
    if a.subject not in st["entities"]:
        raise SotError(f"unknown entity '{a.subject}'")
    ent = st["entities"][a.subject]
    prev_val = (ent.get("data") or {}).get(a.field)
    if not is_stage_envelope(prev_val):
        raise SotError(f"{a.subject}.{a.field} is not a staged field")
    if a.stage not in prev_val["stages"]:
        raise SotError(
            f"stage '{a.stage}' does not exist on {a.subject}.{a.field} "
            f"(present: {', '.join(sorted(prev_val['stages']))})"
        )
    updated = copy.deepcopy(prev_val)
    updated["governing"] = a.stage
    ev = {
        "type": "entity.revised",
        "subject": a.subject,
        "actor": a.actor or f"{a.role}.agent",
        "role": a.role,
        "timestamp": now_iso(),
        "rationale": a.rationale,
        "evidence": _evidence(a.evidence) if getattr(a, "evidence", None) else [{"kind": "statement", "ref": f"set-governing:{a.stage}"}],
        "parents": [ent["history"][-1]] if ent.get("history") else [],
        "input_set": None,
        "status": ent.get("status", "Verified"),
        "payload": {
            "kind": ent["kind"],
            "data": {a.field: updated},
            "governing_switch": True,
        },
    }
    if getattr(a, "effective_at", None):
        parse_iso_dt(a.effective_at)
        ev["effective_at"] = a.effective_at
    if getattr(a, "change_request", None):
        ev["change_request"] = a.change_request
    dry_run = bool(getattr(a, "dry_run", False))
    sealed = append_event(ev, dry_run=dry_run, expected_head=getattr(a, "expected_head", None),
                          expected_subject_versions=_stage_read_guard(a, ent))
    print(json.dumps({
        "dry_run": dry_run,
        "appended": not dry_run,
        "subject": a.subject,
        "field": a.field,
        "from_governing": prev_val["governing"],
        "to_governing": a.stage,
        "event": sealed,
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_record_drift(a):
    check_role(a.role, "propose")
    st = cached_state()
    if a.instrument not in st["entities"]:
        raise SotError(f"unknown instrument entity '{a.instrument}'")
    parse_iso_dt(a.since)
    detected_at = getattr(a, "detected_at", None) or getattr(a, "effective_at", None) or now_iso()
    parse_iso_dt(detected_at)
    head_id = st.get("head_event_id")
    payload = {
        "instrument": a.instrument,
        "out_of_tolerance_since": a.since,
        "detected_at": detected_at,
        "drift": getattr(a, "drift", None) or "out_of_tolerance",
        "reason": a.rationale,
    }
    ev = {
        "type": "calibration.drift_discovered",
        "subject": a.instrument,
        "actor": a.actor or f"{a.role}.agent",
        "role": a.role,
        "timestamp": now_iso(),
        "effective_at": detected_at,
        "rationale": a.rationale,
        "evidence": _evidence(a.evidence) if getattr(a, "evidence", None) else [{"kind": "statement", "ref": f"drift:{a.instrument}"}],
        "parents": [head_id] if head_id else [],
        "input_set": None,
        "status": "Verified" if "verify" in store_permissions().get(a.role, set()) else "Calculated",
        "payload": payload,
    }
    dry_run = bool(getattr(a, "dry_run", False))
    sealed = append_event(ev, dry_run=dry_run, expected_head=getattr(a, "expected_head", None))
    print(json.dumps({
        "dry_run": dry_run,
        "appended": not dry_run,
        "instrument": a.instrument,
        "out_of_tolerance_since": a.since,
        "detected_at": detected_at,
        "event": sealed,
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_may_write(a):
    res = may_write_preflight(
        a.target,
        role=getattr(a, "role", None),
        actor=getattr(a, "actor", None),
        stage=getattr(a, "stage", None),
        set_governing=bool(getattr(a, "set_governing", False)),
        change_request=getattr(a, "change_request", None),
    )
    if getattr(a, "text", False):
        print(f"decision: {res['decision']} ({res['subject']}{('.' + res['field']) if res['field'] else ''})")
        for r in res["reasons"]:
            print(f"  reason: {r}")
        for h in res["hints"]:
            print(f"  hint: {h}")
    else:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


def register_lifecycle_subparsers(sp):
    from .cli_v3 import register_v3_subparsers; register_v3_subparsers(sp)
    sw = sp.add_parser("stage-write", help="write a value to a specific lifecycle stage on an entity field")
    sw.add_argument("subject", help="entity id (e.g. assembly.transfer_pipe)")
    sw.add_argument("field", help="field name (e.g. wall_thickness)")
    sw.add_argument("--stage", default=None, help="target lifecycle stage (required for governing writes; optional for --posture candidate)")
    sw.add_argument("--value", required=True, help='JSON value or scalar (e.g. {"v":9.8,"unit":"mm"} or 9.8)')
    sw.add_argument("--unit", help="optional unit when --value is a bare number")
    sw.add_argument("--provenance", help="optional JSON per-stage provenance object")
    sw.add_argument("--instrument", help="optional instrument entity id for S2 calibration check")
    sw.add_argument("--set-governing", dest="set_governing", action="store_true", help="governed switch: make this stage governing")
    sw.add_argument("--posture", choices=["governing", "candidate"], default="governing", help="claim posture (candidate never governs until confirmed)")
    sw.add_argument("--effective-at", dest="effective_at", help="valid-time ISO-8601 date or timestamp")
    sw.add_argument("--effective-until", dest="effective_until", help="optional valid-time expiry ISO-8601 date or timestamp")
    sw.add_argument("--change-request", dest="change_request", help="approved change request id")
    sw.add_argument("--allow-expired-calibration", dest="allow_expired_calibration", action="store_true")
    sw.add_argument("--source-pointer", dest="source_pointer", help="Role (c) source pointer JSON or ref string for as_operated readings")
    sw.add_argument("--status", help="entity status override")
    sw.add_argument("--role", required=True)
    sw.add_argument("--actor")
    sw.add_argument("--rationale", required=True)
    sw.add_argument("--evidence", action="append", default=[])
    sw.add_argument("--dry-run", dest="dry_run", action="store_true")
    sw.add_argument("--expected-head", dest="expected_head")
    sw.add_argument("--tx-id", dest="tx_id", help="idempotency transaction ID (replaying the same tx_id is a no-op)")

    sg = sp.add_parser("set-governing", help="governed switch of the governing lifecycle stage on a field")
    sg.add_argument("subject", help="entity id")
    sg.add_argument("field", help="staged field name")
    sg.add_argument("--stage", required=True, help="existing stage to make governing")
    sg.add_argument("--effective-at", dest="effective_at", help="valid-time ISO-8601 date or timestamp")
    sg.add_argument("--change-request", dest="change_request", help="approved change request id")
    sg.add_argument("--role", required=True)
    sg.add_argument("--actor")
    sg.add_argument("--rationale", required=True)
    sg.add_argument("--evidence", action="append", default=[])
    sg.add_argument("--dry-run", dest="dry_run", action="store_true")
    sg.add_argument("--expected-head", dest="expected_head")

    rd = sp.add_parser("record-drift", help="record an instrument calibration drift event (S2)")
    rd.add_argument("instrument", help="instrument entity id (e.g. inst.gcms_01)")
    rd.add_argument("--since", required=True, help="out_of_tolerance_since ISO-8601 date/timestamp (last known good check)")
    rd.add_argument("--detected-at", dest="detected_at", help="ISO-8601 date/timestamp when drift was detected")
    rd.add_argument("--drift", help="measured drift description (e.g. '+1.2%')")
    rd.add_argument("--role", required=True)
    rd.add_argument("--actor")
    rd.add_argument("--rationale", required=True)
    rd.add_argument("--evidence", action="append", default=[])
    rd.add_argument("--dry-run", dest="dry_run", action="store_true")
    rd.add_argument("--expected-head", dest="expected_head")

    mw = sp.add_parser("may-write", help="preflight check: allowed / needs_change_request / denied without writing")
    mw.add_argument("target", help="subject or subject.field[@stage]")
    mw.add_argument("--role", help="role to check")
    mw.add_argument("--actor", help="actor id to check (for SoD / lease checks)")
    mw.add_argument("--stage", help="optional target lifecycle stage")
    mw.add_argument("--set-governing", dest="set_governing", action="store_true", help="check governing-stage switch")
    mw.add_argument("--change-request", dest="change_request", help="optional approved CR id")
    mw.add_argument("--json", action="store_true", default=True)
    mw.add_argument("--text", action="store_true", help="compact text output instead of JSON")


def load_state_for_read_args(a):
    """Return cached_state() or replay_bitemporal(), with single-point role read ACL applied."""
    as_of = getattr(a, "as_of", None)
    eff_at = getattr(a, "effective_at", None)
    if as_of is None and eff_at is None:
        st = cached_state()
    else:
        from .core import load_events
        from .temporal import replay_bitemporal
        st = replay_bitemporal(load_events(), as_of=as_of, effective_at=eff_at)
    role = getattr(a, "role", None)
    if role:
        from .acl import scoped_state
        st, _ = scoped_state(st, role=role)
    return st


def apply_propose_temporal_args(a, ev, payload):
    """Attach optional --effective-at, --effective-until, and --instrument to a propose event."""
    if getattr(a, "effective_at", None):
        parse_iso_dt(a.effective_at)
        ev["effective_at"] = a.effective_at
    if getattr(a, "effective_until", None):
        parse_iso_dt(a.effective_until)
        ev["effective_until"] = a.effective_until
    if getattr(a, "instrument", None) and isinstance(payload, dict):
        payload["instrument"] = a.instrument


def attach_temporal_and_stage_args(read_p=None, view_ps=(), val_p=None, prop_p=None):
    """Attach bi-temporal and stage flags to existing CLI parsers without bloating cli.py."""
    for p in ([read_p, val_p] + list(view_ps)):
        if p is not None:
            p.add_argument("--as-of", dest="as_of", help="recorded-time replay cutoff (seq, event_id, or ISO-8601 timestamp)")
            p.add_argument("--effective-at", dest="effective_at", help="valid-time slice (ISO-8601 date or timestamp)")
    if read_p is not None:
        read_p.add_argument("--stage", help="resolve staged fields on an entity to this lifecycle stage")
    if prop_p is not None:
        prop_p.add_argument("--effective-at", dest="effective_at", help="valid-time ISO-8601 date or timestamp")
        prop_p.add_argument("--effective-until", dest="effective_until", help="optional valid-time expiry ISO-8601 date/timestamp")
        prop_p.add_argument("--instrument", help="optional instrument entity id for S2 calibration window check")


def build_lifecycle_mcp_tools(role_prop):
    """Return MCP tool definitions for stage-write, set-governing, record-drift, and may-write."""
    return [
        {
            "name": "stage-write",
            "description": "Write a value (scalar or typed quantity) to a specific lifecycle stage on an entity field without clobbering sibling stages.",
            "cli_usage": "python3 sot.py stage-write <subject> <field> --stage <s> --value <json> --role <r> --rationale <why>",
            "inputSchema": {
                "type": "object",
                "required": ["subject", "field", "stage", "value", "role", "rationale"],
                "properties": {
                    "subject": {"type": "string", "minLength": 1},
                    "field": {"type": "string", "minLength": 1},
                    "stage": {"type": "string", "minLength": 1},
                    "value": {},
                    "unit": {"type": "string"},
                    "provenance": {"type": "object"},
                    "instrument": {"type": "string"},
                    "set_governing": {"type": "boolean", "default": False},
                    "effective_at": {"type": "string"},
                    "effective_until": {"type": "string"},
                    "change_request": {"type": "string"},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "rationale": {"type": "string", "minLength": 1},
                    "dry_run": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "set-governing",
            "description": "Governed switch of the governing lifecycle stage on an existing staged entity field.",
            "cli_usage": "python3 sot.py set-governing <subject> <field> --stage <s> --role <r> --rationale <why>",
            "inputSchema": {
                "type": "object",
                "required": ["subject", "field", "stage", "role", "rationale"],
                "properties": {
                    "subject": {"type": "string", "minLength": 1},
                    "field": {"type": "string", "minLength": 1},
                    "stage": {"type": "string", "minLength": 1},
                    "effective_at": {"type": "string"},
                    "change_request": {"type": "string"},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "rationale": {"type": "string", "minLength": 1},
                    "dry_run": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "record-drift",
            "description": "Record an S2 calibration.drift_discovered event on an instrument, retroactively flagging measurements in the drift window as suspect.",
            "cli_usage": "python3 sot.py record-drift <instrument> --since <iso> [--detected-at <iso>] --role <r> --rationale <why>",
            "inputSchema": {
                "type": "object",
                "required": ["instrument", "since", "role", "rationale"],
                "properties": {
                    "instrument": {"type": "string", "minLength": 1},
                    "since": {"type": "string", "minLength": 1},
                    "detected_at": {"type": "string"},
                    "drift": {"type": "string"},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "rationale": {"type": "string", "minLength": 1},
                    "dry_run": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "may-write",
            "description": "Preflight check returning allowed, needs_change_request, or denied with reasons and hints, without writing anything.",
            "cli_usage": "python3 sot.py may-write <subject[.field[@stage]]> [--role <r>] [--actor <a>] [--stage <s>]",
            "inputSchema": {
                "type": "object",
                "required": ["target"],
                "properties": {
                    "target": {"type": "string", "minLength": 1},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "stage": {"type": "string"},
                    "set_governing": {"type": "boolean", "default": False},
                    "change_request": {"type": "string"},
                },
            },
        },
    ]


def build_lifecycle_mcp_argv(name, a, add_opt):
    """Build CLI argv for Increment 2 MCP tools, or return None if not handled."""
    if name == "stage-write":
        argv = ["stage-write", str(a.get("subject", "")), str(a.get("field", ""))]
        val = a.get("value")
        add_opt(argv, "--stage", a.get("stage"))
        add_opt(argv, "--value", json.dumps(val) if isinstance(val, (dict, list)) else ("" if val is None else str(val)))
        if a.get("provenance") is not None:
            add_opt(argv, "--provenance", json.dumps(a["provenance"]) if isinstance(a["provenance"], dict) else str(a["provenance"]))
        for k in ("unit", "instrument", "effective_at", "effective_until", "change_request", "role", "actor", "rationale"):
            add_opt(argv, "--" + k.replace("_", "-"), a.get(k))
        add_opt(argv, "--set-governing", bool(a.get("set_governing", False)))
        add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv
    if name == "set-governing":
        argv = ["set-governing", str(a.get("subject", "")), str(a.get("field", ""))]
        for k in ("stage", "effective_at", "change_request", "role", "actor", "rationale"):
            add_opt(argv, "--" + k.replace("_", "-"), a.get(k))
        add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv
    if name == "record-drift":
        argv = ["record-drift", str(a.get("instrument", ""))]
        for k in ("since", "detected_at", "drift", "role", "actor", "rationale"):
            add_opt(argv, "--" + k.replace("_", "-"), a.get(k))
        add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv
    if name == "may-write":
        argv = ["may-write", str(a.get("target", ""))]
        for k in ("role", "actor", "stage", "change_request"):
            add_opt(argv, "--" + k.replace("_", "-"), a.get(k))
        add_opt(argv, "--set-governing", bool(a.get("set_governing", False)))
        add_opt(argv, "--json", True)
        return argv
    return None


def run_v2_precommit_checks(base_st, sealed_list, mdoc=None):
    """Run v2.0-alpha.2 stage governance and S2 calibration-window pre-commit checks."""
    from .preflight import enforce_hold_events
    enforce_hold_events(base_st, sealed_list)
    from .stages import StageError, check_stage_events
    st_errs = check_stage_events(base_st, sealed_list, mdoc=mdoc)
    if st_errs:
        subj = st_errs[0].get("subject") or (sealed_list[0].get("subject") if sealed_list else "unknown")
        raise StageError(subj, st_errs)
    from .temporal import CalibrationError, check_calibration_events
    cal_errs, _ = check_calibration_events(base_st, sealed_list, mdoc=mdoc)
    if cal_errs:
        subj = cal_errs[0].get("subject") or (sealed_list[0].get("subject") if sealed_list else "unknown")
        raise CalibrationError(subj, cal_errs)
    from .review import check_review_events
    check_review_events(base_st, sealed_list, mdoc=mdoc)
