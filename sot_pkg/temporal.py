"""Bi-temporal event slicing (Pivot 3) and S2 calibration validity windows (v2.0-alpha Increment 2).

Bi-temporal semantics:
- timestamp (recorded time): immutable, monotonic in log order. Queried via --as-of.
- effective_at (valid time): optional ISO-8601 date or datetime on any event; defaults to
  timestamp when omitted. Optional effective_until bounds validity. Queried via --effective-at.
- Backdated late facts (effective_at earlier than current subject head) append cleanly
  without rewriting history. Valid-time replay orders entity revisions by (effective_at, seq),
  and downstream calculations whose inputs overlapped the backdated window are flagged suspect.

S2 calibration validity windows:
- Instrument entities carry data.calibration = {valid_from, valid_to, certificate?, policy?}.
- Measurements referencing an instrument (via field_provenance.<f>.instrument,
  data.instrument_id, or stage provenance) are checked against [valid_from, valid_to]
  using the measurement's effective_at.
- calibration.drift_discovered events retroactively flag every measurement taken by that
  instrument within [out_of_tolerance_since, detected_at] (plus downstream calcs) as suspect,
  leaving earlier measurements clean.
"""
from datetime import datetime, timezone

from .core import SotError, ensure_events, replay
from .stages import is_stage_envelope, stage_entry_provenance

__all__ = [
    "CalibrationError",
    "parse_iso_dt",
    "event_effective_at",
    "slice_events_bitemporal",
    "replay_bitemporal",
    "detect_backdated_events",
    "get_instrument_calibration",
    "extract_event_instrument_refs",
    "check_calibration_events",
    "compute_temporal_and_calibration_suspects",
]

_ENTITY_CREATE_TYPES = frozenset({
    "project.defined",
    "entity.created",
    "requirement.defined",
    "decision.recorded",
})
_ENTITY_MUTATE_TYPES = _ENTITY_CREATE_TYPES | frozenset({"entity.revised"})


class CalibrationError(SotError):
    """Raised when a measurement write falls outside its instrument's calibration window."""
    def __init__(self, subject, violations):
        self.subject = subject
        self.violations = list(violations)
        summary = "; ".join(v.get("message", str(v)) if isinstance(v, dict) else str(v) for v in self.violations)
        super().__init__(f"calibration window violation on {subject}: {summary}")


def parse_iso_dt(val):
    """Parse an ISO-8601 date or datetime string into an aware UTC datetime (Python 3.10+ safe)."""
    if isinstance(val, datetime):
        return val.astimezone(timezone.utc) if val.tzinfo else val.replace(tzinfo=timezone.utc)
    if not isinstance(val, str) or not val.strip():
        raise SotError(f"invalid ISO-8601 timestamp: {val!r}")
    s = val.strip()
    # Python 3.10 fromisoformat does not accept trailing 'Z'
    if s.endswith("Z") or s.endswith("z"):
        s = s[:-1] + "+00:00"
    if len(s) == 10 and s[4] == "-" and s[7] == "-":
        s = s + "T00:00:00+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError as ex:
        raise SotError(f"invalid ISO-8601 timestamp '{val}': {ex}")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def event_effective_at(ev):
    """Return an event's valid-time string (effective_at if present, else recorded timestamp)."""
    return ev.get("effective_at") or ev.get("timestamp")


def slice_events_bitemporal(events, as_of=None, effective_at=None):
    """Filter and order events for (as_of recorded time, effective_at valid time).

    - as_of: integer seq, event_id ('ev_...'), or ISO-8601 timestamp against recorded timestamp.
    - effective_at: ISO-8601 date/timestamp against event effective_at (and optional effective_until).
      Entity revisions are ordered by (effective_at, seq) so late-arriving backdated facts
      occupy their true valid-time slot without rewriting log history.
    """
    evs = list(events)
    if as_of is not None:
        as_of_s = str(as_of).strip()
        if isinstance(as_of, int) or as_of_s.isdigit():
            max_seq = int(as_of_s)
            evs = [e for idx, e in enumerate(evs, 1) if int(e.get("seq", idx)) <= max_seq]
        elif as_of_s.startswith(("evt-", "ev_")) or any(e.get("event_id") == as_of_s for e in evs):
            cut = None
            for idx, e in enumerate(evs):
                if e.get("event_id") == as_of_s:
                    cut = idx
                    break
            if cut is None:
                raise SotError(f"--as-of event_id '{as_of_s}' not found in event log")
            evs = evs[: cut + 1]
        else:
            cutoff_dt = parse_iso_dt(as_of_s)
            evs = [e for e in evs if e.get("timestamp") and parse_iso_dt(e["timestamp"]) <= cutoff_dt]

    if effective_at is None:
        return evs

    eff_dt = parse_iso_dt(effective_at)
    filtered = []
    for idx, e in enumerate(evs):
        e_eff = event_effective_at(e)
        if not e_eff:
            continue
        e_dt = parse_iso_dt(e_eff)
        if e_dt > eff_dt:
            continue
        e_until = e.get("effective_until")
        if e_until:
            if eff_dt >= parse_iso_dt(e_until):
                continue
        filtered.append((idx, e_dt, e))

    # Ensure entity creation always precedes revisions for the same subject, while
    # sorting revisions for each subject by (effective_at, original_seq) so backdated
    # facts land at their valid-time position.
    rev_groups = {}
    for pos, (idx, e_dt, e) in enumerate(filtered):
        if e.get("type") == "entity.revised":
            rev_groups.setdefault(e.get("subject"), []).append((pos, idx, e_dt, e))

    if not rev_groups:
        return [e for _, _, e in filtered]

    ordered = list(filtered)
    for sid, items in rev_groups.items():
        if len(items) < 2:
            continue
        positions = [it[0] for it in items]
        sorted_items = sorted(items, key=lambda it: (it[2], int(it[3].get("seq", it[1]))))
        for pos, (_, idx, e_dt, e) in zip(positions, sorted_items):
            ordered[pos] = (idx, e_dt, e)
    return [e for _, _, e in ordered]


def replay_bitemporal(events, as_of=None, effective_at=None):
    """Pure bi-temporal state materialization."""
    sliced = slice_events_bitemporal(events, as_of=as_of, effective_at=effective_at)
    st = replay(sliced)
    st["_temporal_slice"] = {"as_of": as_of, "effective_at": effective_at}
    return st


def detect_backdated_events(events):
    """Return metadata for late-arriving backdated entity revisions (effective_at < prior effective_at)."""
    last_eff = {}
    out = []
    for idx, ev in enumerate(events, 1):
        t = ev.get("type")
        if t not in _ENTITY_MUTATE_TYPES:
            continue
        sid = ev.get("subject")
        e_eff_s = event_effective_at(ev)
        if not sid or not e_eff_s:
            continue
        e_dt = parse_iso_dt(e_eff_s)
        prev = last_eff.get(sid)
        if prev is not None and ev.get("effective_at") and e_dt < prev[0]:
            out.append({
                "event_id": ev.get("event_id"),
                "seq": int(ev.get("seq", idx)),
                "subject": sid,
                "effective_at": ev.get("effective_at"),
                "prior_effective_at": prev[1],
                "timestamp": ev.get("timestamp"),
            })
        if prev is None or e_dt >= prev[0]:
            last_eff[sid] = (e_dt, e_eff_s)
    return out


# ---------------------------------------------------------------- S2 Calibration windows

def get_instrument_calibration(ent):
    """Extract normalized calibration window dict from an instrument entity, or None."""
    if not isinstance(ent, dict):
        return None
    data = ent.get("data")
    if not isinstance(data, dict):
        return None
    cal = data.get("calibration")
    if isinstance(cal, dict) and (cal.get("valid_from") or cal.get("valid_to")):
        return {
            "valid_from": cal.get("valid_from"),
            "valid_to": cal.get("valid_to"),
            "certificate": cal.get("certificate"),
            "policy": cal.get("policy"),
            "last_good_check": cal.get("last_good_check"),
        }
    if data.get("calibration_valid_from") or data.get("calibration_valid_to"):
        return {
            "valid_from": data.get("calibration_valid_from"),
            "valid_to": data.get("calibration_valid_to"),
            "certificate": data.get("calibration_certificate"),
            "policy": data.get("calibration_policy"),
            "last_good_check": data.get("calibration_last_good_check"),
        }
    return None


def extract_event_instrument_refs(ev):
    """Return list of (field_or_star, instrument_id) referenced by a measurement event."""
    p = ev.get("payload") or {}
    if not isinstance(p, dict):
        return []
    refs = []
    seen = set()

    def _add(field, inst):
        if isinstance(inst, str) and inst.strip():
            key = (field, inst.strip())
            if key not in seen:
                seen.add(key)
                refs.append(key)

    if p.get("instrument"):
        _add("*", p.get("instrument"))
    data = p.get("data") or {}
    if isinstance(data, dict):
        for k in ("instrument_id", "instrument"):
            if isinstance(data.get(k), str):
                _add("*", data[k])
        for fk, fval in data.items():
            if is_stage_envelope(fval):
                for sname, sentry in fval["stages"].items():
                    sprov = stage_entry_provenance(sentry)
                    if sprov and sprov.get("instrument"):
                        _add(f"{fk}@{sname}", sprov["instrument"])
    fp = p.get("field_provenance") or {}
    if isinstance(fp, dict):
        for fk, fv in fp.items():
            if isinstance(fv, dict) and fv.get("instrument"):
                _add(fk, fv["instrument"])
    return refs


def _is_within_calibration(meas_dt, cal):
    if cal.get("valid_from") and meas_dt < parse_iso_dt(cal["valid_from"]):
        return False, "before_valid_from"
    if cal.get("valid_to") and meas_dt > parse_iso_dt(cal["valid_to"]):
        return False, "after_valid_to"
    return True, None


def check_calibration_events(base_st, sealed_events, mdoc=None):
    """Check candidate measurement writes against instrument calibration windows.

    Returns (errors, warnings) where errors are violation dicts for policy='reject'
    and warnings are strings for policy='warn' or explicit expired_calibration overrides.
    """
    errors = []
    warnings = []
    ents = dict(base_st.get("entities") or {})
    default_policy = (mdoc or {}).get("calibration_policy") if isinstance(mdoc, dict) else None

    for ev in sealed_events:
        t = ev.get("type")
        if t not in _ENTITY_MUTATE_TYPES:
            continue
        sid = ev.get("subject")
        p = ev.get("payload") or {}
        # Update local shadow entities so an instrument created earlier in the same batch is visible
        if sid and isinstance(p.get("data"), dict):
            prev = ents.get(sid) or {"id": sid, "kind": p.get("kind", ""), "data": {}}
            merged_data = dict(prev.get("data") or {})
            merged_data.update({k: v for k, v in p["data"].items() if v is not None})
            ents[sid] = dict(prev, data=merged_data)

        inst_refs = extract_event_instrument_refs(ev)
        if not inst_refs:
            continue
        meas_eff = event_effective_at(ev)
        if not meas_eff:
            continue
        meas_dt = parse_iso_dt(meas_eff)
        allow_expired = bool(p.get("allow_expired_calibration") or p.get("expired_calibration"))

        for field, inst_id in inst_refs:
            inst_ent = ents.get(inst_id)
            cal = get_instrument_calibration(inst_ent)
            if not cal:
                continue
            ok, why = _is_within_calibration(meas_dt, cal)
            if ok:
                continue
            policy = (cal.get("policy") or default_policy or "reject").lower()
            cert = cal.get("certificate") or inst_id
            win = f"[{cal.get('valid_from') or '-inf'}, {cal.get('valid_to') or '+inf'}]"
            msg = (
                f"measurement {sid}{('.' + field) if field != '*' else ''} effective_at={meas_eff} "
                f"is outside instrument '{inst_id}' calibration window {win} "
                f"(certificate={cert}, reason={why})"
            )
            if policy == "reject" and not allow_expired:
                errors.append({
                    "event_id": ev.get("event_id"),
                    "subject": sid,
                    "field": field,
                    "instrument": inst_id,
                    "certificate": cal.get("certificate"),
                    "valid_from": cal.get("valid_from"),
                    "valid_to": cal.get("valid_to"),
                    "effective_at": meas_eff,
                    "rule": "calibration_window",
                    "message": msg,
                })
            else:
                warnings.append(f"calibration_window: {msg} (accepted under policy={policy}; flagged suspect)")
    return errors, warnings


def _downstream_bindings_for_subjects(st, affected_subjects):
    """Find calc bindings (transitively) whose inputs depend on any subject in affected_subjects."""
    from .calcs_dag import calc_dependencies
    bindings = st.get("bindings") or {}
    direct = set()
    for bid, b in bindings.items():
        if b.get("retired"):
            continue
        for sel in (b.get("inputs") or b.get("input_selectors") or []):
            s = sel.get("selector", "")
            if s.startswith("id:") and s[3:] in affected_subjects:
                direct.add(bid)
            elif s.startswith("kind:"):
                k = s[5:]
                if any((st["entities"].get(sid) or {}).get("kind") == k for sid in affected_subjects):
                    direct.add(bid)
            elif s == "*":
                direct.add(bid)
    # Transitive closure over calc: dependencies
    all_bids = set(direct)
    changed = True
    while changed:
        changed = False
        for bid, b in bindings.items():
            if bid in all_bids or b.get("retired"):
                continue
            deps, _ = calc_dependencies(st, b)
            if any(d in all_bids for d in deps):
                all_bids.add(bid)
                changed = True
    return sorted(all_bids)


def compute_temporal_and_calibration_suspects(st):
    """Return suspect entries from calibration drift, expired calibrations, and backdated facts."""
    items = []
    events = ensure_events(st)
    drifts = st.get("calibration_drifts") or []
    ents = st.get("entities") or {}

    # 1. Expired-calibration measurements that were accepted under warn/override policy
    for ev in events:
        if ev.get("type") not in _ENTITY_MUTATE_TYPES:
            continue
        sid = ev.get("subject")
        if sid not in ents:
            continue
        inst_refs = extract_event_instrument_refs(ev)
        if not inst_refs:
            continue
        meas_eff = event_effective_at(ev)
        if not meas_eff:
            continue
        meas_dt = parse_iso_dt(meas_eff)
        for field, inst_id in inst_refs:
            cal = get_instrument_calibration(ents.get(inst_id))
            if not cal:
                continue
            ok, why = _is_within_calibration(meas_dt, cal)
            if not ok:
                items.append({
                    "kind": "expired_calibration",
                    "subject": sid,
                    "field": field,
                    "instrument": inst_id,
                    "certificate": cal.get("certificate"),
                    "effective_at": meas_eff,
                    "event_id": ev.get("event_id"),
                    "reason": "expired_calibration",
                    "summary": f"{sid}{('.' + field) if field != '*' else ''}: measured outside {inst_id} calibration window ({why})",
                    "confirm_cmd": f"sot.py confirm-suspect {sid} --field {field} --source {inst_id} --revision {ev.get('event_id')}",
                })

    # 2. Retroactive calibration drift discovery (S2 TC-04)
    for dr in drifts:
        inst_id = dr.get("instrument")
        since_s = dr.get("out_of_tolerance_since")
        det_s = dr.get("detected_at")
        if not inst_id or not since_s:
            continue
        since_dt = parse_iso_dt(since_s)
        det_dt = parse_iso_dt(det_s) if det_s else None
        affected_subjects = set()
        seen_keys = set()
        for ev in events:
            if ev.get("type") not in _ENTITY_MUTATE_TYPES:
                continue
            sid = ev.get("subject")
            if sid not in ents or sid == inst_id:
                continue
            inst_refs = [f for f, iid in extract_event_instrument_refs(ev) if iid == inst_id]
            if not inst_refs:
                continue
            meas_eff = event_effective_at(ev)
            if not meas_eff:
                continue
            meas_dt = parse_iso_dt(meas_eff)
            if meas_dt < since_dt:
                continue
            if det_dt is not None and meas_dt > det_dt:
                continue
            affected_subjects.add(sid)
            for field in inst_refs:
                k = (dr.get("event_id"), sid, field)
                if k in seen_keys:
                    continue
                seen_keys.add(k)
                items.append({
                    "kind": "calibration_drift",
                    "subject": sid,
                    "field": field,
                    "instrument": inst_id,
                    "drift_event_id": dr.get("event_id"),
                    "out_of_tolerance_since": since_s,
                    "detected_at": det_s,
                    "drift": dr.get("drift"),
                    "effective_at": meas_eff,
                    "reason": "calibration_drift",
                    "summary": (
                        f"{sid}{('.' + field) if field != '*' else ''}: measured on {inst_id} at {meas_eff} "
                        f"within drift window [{since_s}, {det_s or 'open'}] ({dr.get('drift') or 'out of tolerance'})"
                    ),
                    "confirm_cmd": f"sot.py confirm-suspect {sid} --field {field} --source {inst_id} --revision {dr.get('event_id')}",
                })
        if affected_subjects:
            for bid in _downstream_bindings_for_subjects(st, affected_subjects):
                items.append({
                    "kind": "calibration_drift_downstream",
                    "subject": bid,
                    "instrument": inst_id,
                    "drift_event_id": dr.get("event_id"),
                    "affected_inputs": sorted(affected_subjects),
                    "reason": "calibration_drift",
                    "summary": f"{bid}: depends on drift-affected measurement(s) {', '.join(sorted(affected_subjects))} from {inst_id}",
                    "confirm_cmd": f"sot.py recompute {bid}",
                })

    # 3. Backdated late facts overlapping downstream calcs
    backdated = detect_backdated_events(events)
    if backdated:
        bd_subjects = {b["subject"] for b in backdated}
        for bid in _downstream_bindings_for_subjects(st, bd_subjects):
            items.append({
                "kind": "backdated_fact_downstream",
                "subject": bid,
                "affected_inputs": sorted(bd_subjects),
                "reason": "backdated_fact",
                "summary": f"{bid}: input subject(s) {', '.join(sorted(bd_subjects))} received a backdated revision",
                "confirm_cmd": f"sot.py recompute {bid}",
            })

    return items
