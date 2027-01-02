"""Governed Reads (v3 §3.12, INV-23): THE single shared read-only resolver for CLI, MCP, context packs, bulk queries, calculators, spatial checks, and views."""
import copy; from .perf_cache import cached_diagnostic as _cached_diagnostic, diagnostic_scope as _diagnostic_scope

from .core import SotError, load_events, replay, sha
from .fact_once import is_fact_ref
from .governed_reads_events import (
    DEFAULT_CONSUMER_DEFAULTS,
    SKIP_HISTORY_FIELDS,
    _extract_val_unit,
    active_acceptances_for,
    ensure_gr_state,
)
from .provisional import PROVISIONAL_BASES, compute_provisional_status
from .quantities import build_unit_table, convert_quantity
from .governed_reads_events import _is_v3

INLINE_STATUS_ORDER = (
    "blocked",
    "conflicted",
    "held",
    "suspect",
    "stale",
    "provisional",
    "candidate-only",
    "none",
)


def is_governed_reads_active(st, explicit_mode=None):
    """Return True ONLY when governed reads has been explicitly activated via governed_reads.migrated."""
    if not isinstance(st, dict) or not _is_v3(st):
        return False
    gr = st.get("v3_governed_reads")
    return bool(isinstance(gr, dict) and gr.get("enabled"))


def require_governed_reads_migrated(st, context="governed reads"):
    """Raise INV-23.not_migrated if the store has not explicitly migrated to governed reads."""
    if not is_governed_reads_active(st):
        raise SotError(
            f"[INV-23.not_migrated] {context} requires governed reads to be activated via governed_reads.migrated first"
        )


def parse_read_mode(raw_mode, st=None):
    """Validate and normalize a read_mode string: 'governing', 'head', or 'baseline:<id>'."""
    if raw_mode is None or not str(raw_mode).strip():
        return "governing" if is_governed_reads_active(st) else "head"
    if st is not None and not is_governed_reads_active(st):
        raise SotError(
            f"[INV-23.not_migrated] explicit read_mode '{raw_mode}' is not allowed on an unmigrated store; run 'governed-reads migrate --apply' first"
        )
    m = str(raw_mode).strip()
    if m in ("governing", "head"):
        return m
    if m.startswith("baseline:"):
        bid = m[len("baseline:"):].strip()
        if not bid:
            raise SotError("[INV-23.invalid_read_mode] baseline read mode requires a baseline ID: 'baseline:<id>'")
        if st is not None:
            baselines = st.get("baselines") or {}
            input_sets = st.get("input_sets") or {}
            if bid not in baselines and bid not in input_sets:
                raise SotError(f"[INV-23.unknown_baseline] unknown baseline '{bid}'")
        return f"baseline:{bid}"
    raise SotError(f"[INV-23.invalid_read_mode] invalid read_mode '{m}'; expected 'governing', 'head', or 'baseline:<id>'")


def _get_baseline_state(st, baseline_id):
    """Reconstruct immutable read-only replay state at baseline_id (in-memory cached, never writes)."""
    cache = st.setdefault("_gr_baseline_cache", {})
    if baseline_id in cache:
        return cache[baseline_id]
    all_evts = st.get("events")
    if not isinstance(all_evts, list):
        try:
            all_evts = load_events()
        except Exception:
            all_evts = []
    bs = (st.get("baselines") or {}).get(baseline_id)
    if isinstance(bs, dict):
        bseq = bs.get("seq") if bs.get("seq") is not None else bs.get("event_seq")
        if bseq is not None:
            sub_evts = [e for e in all_evts if (e.get("seq") or 0) <= int(bseq)]
            bst = replay(sub_evts)
            cache[baseline_id] = (bst, bs)
            return bst, bs
    # Fallback: input_set frozen baseline
    iset = (st.get("input_sets") or {}).get(baseline_id)
    if isinstance(iset, dict):
        bseq = iset.get("seq") if iset.get("seq") is not None else iset.get("event_seq")
        if bseq is not None:
            sub_evts = [e for e in all_evts if (e.get("seq") or 0) <= int(bseq)]
            bst = replay(sub_evts)
        else:
            bst = st
        cache[baseline_id] = (bst, iset)
        return bst, iset
    raise SotError(f"[INV-23.unknown_baseline] unknown baseline '{baseline_id}'")


def _collect_inline_causes(st, entity_id, field, ent, base_statuses, base_causes):
    """Aggregate inline statuses and root-cause pointers for (entity_id, field)."""
    statuses = set(base_statuses)
    causes = list(base_causes)
    ef_key = f"{entity_id}.{field}"

    # 1. Held status
    if str((ent or {}).get("status") or "").strip().lower() == "held":
        statuses.add("held")
        causes.append({"kind": "hold", "id": entity_id, "reason": "entity status is held"})
    for iss in (st.get("issues") or []):
        if iss.get("state") == "open" and entity_id in (iss.get("affects") or []) and "hold" in str(iss.get("summary") or "").lower():
            statuses.add("held")
            causes.append({"kind": "hold_issue", "id": iss.get("id"), "reason": iss.get("summary") or "open hold issue"})

    # 2. Field provenance provisional / conflicted
    fp = (ent or {}).get("field_provenance") if isinstance((ent or {}).get("field_provenance"), dict) else {}
    fmeta = fp.get(field) if isinstance(fp.get(field), dict) else {}
    basis = str(fmeta.get("basis") or "").strip().lower()
    if basis in PROVISIONAL_BASES:
        statuses.add("provisional")
        causes.append({"kind": "provisional_basis", "id": ef_key, "field": field, "reason": fmeta.get("rationale") or f"basis={basis}"})
    if fmeta.get("conflicted") or str(fmeta.get("status") or "").lower() == "conflicted":
        statuses.add("conflicted")
        causes.append({"kind": "provenance_conflict", "id": ef_key, "field": field, "reason": "conflicting provenance claims"})

    # 3. Provisional propagation (import_debt, missing_input, head-produced calc outputs)
    try:
        prov = _cached_diagnostic(compute_provisional_status, st)
        for root in (prov.get("roots") or []):
            targs = root.get("affected_targets") or []
            if ef_key in targs or entity_id in targs or root.get("root_entity") == entity_id and (root.get("root_field") in (None, field)):
                statuses.add("provisional")
                causes.append({
                    "kind": root.get("basis") or "provisional",
                    "id": root.get("root_id") or root.get("root_entity"),
                    "field": root.get("root_field"),
                    "reason": root.get("rationale") or "provisional root",
                })
    except Exception:
        pass

    # 4. Suspect / stale bindings targeting this entity
    try:
        from .governance import compute_suspect_items
        for s in (_cached_diagnostic(compute_suspect_items, st) or []):
            if s.get("subject") == entity_id or s.get("entity_id") == entity_id or s.get("id") == entity_id:
                statuses.add("suspect")
                causes.append({"kind": "suspect", "id": s.get("id") or entity_id, "reason": s.get("reason") or "suspect item"})
    except Exception:
        pass

    # 5. Check if any active binding produced this entity/field from read_mode == 'head'
    for bid, b in (st.get("bindings") or {}).items():
        if b.get("retired"):
            continue
        if b.get("read_mode") == "head" and (entity_id in (b.get("outputs") or []) or b.get("subject") == entity_id):
            statuses.add("provisional")
            causes.append({"kind": "head_read_basis", "id": bid, "reason": "derived from head read mode"})

    # Deduplicate causes by (kind, id, field)
    seen = set()
    uniq_causes = []
    for c in causes:
        ck = (c.get("kind"), c.get("id"), c.get("field"), c.get("reason"))
        if ck not in seen:
            seen.add(ck)
            uniq_causes.append(c)

    ordered = [s for s in INLINE_STATUS_ORDER if s != "none" and s in statuses]
    primary = ordered[0] if ordered else "none"
    return primary, ordered, uniq_causes


def _compact_field_result(res):
    """Shorten provenance in compact mode while NEVER omitting status, statuses, root_causes, or pending_proposals."""
    out = dict(res)
    if isinstance(out.get("fact_version"), dict):
        out["fact_version"] = {
            "event_id": out["fact_version"].get("event_id"),
            "seq": out["fact_version"].get("seq"),
        }
    if isinstance(out.get("governing_source"), dict):
        out["governing_source"] = {
            "kind": out["governing_source"].get("kind"),
            "id": out["governing_source"].get("id"),
        }
    return out


def resolve_field(st, entity_id, field, read_mode=None, stage=None, operating_case=None, compact=False, _visited=None):
    """Resolve a single (entity_id, field) through the shared governed read resolver. Never writes."""
    mode = parse_read_mode(read_mode, st=st)
    visited = set(_visited or ())
    key = (entity_id, field)
    if key in visited:
        res = {
            "entity_id": entity_id,
            "field": field,
            "value": None,
            "unit": None,
            "read_mode": mode,
            "fact_version": None,
            "governing_source": None,
            "fact_ref": None,
            "status": "blocked",
            "statuses": ["blocked"],
            "root_causes": [{"kind": "fact_ref_cycle", "code": "INV-23.fact_ref_cycle", "id": f"{entity_id}.{field}", "reason": f"cyclic $fact_ref detected at {entity_id}.{field}"}],
            "pending_proposals": [],
        }
        return _compact_field_result(res) if compact else res
    visited.add(key)

    # Baseline mode: evaluate against immutable baseline replay state
    if mode.startswith("baseline:"):
        bid = mode[len("baseline:"):]
        bst, bmeta = _get_baseline_state(st, bid)
        ent = (bst.get("entities") or {}).get(entity_id)
        if not isinstance(ent, dict):
            from .governed_reads_envelope import absent_from_baseline_record
            return absent_from_baseline_record(entity_id, bid, bmeta, field=field, compact=compact)
        d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
        raw = d.get(field)
        bgr = ensure_gr_state(bst)
        hist = (bgr["field_history"].get(entity_id) or {}).get(field) or []
        latest = hist[-1] if hist else None
        fact_ver = {
            "event_id": latest["event_id"] if latest else bmeta.get("event_id"),
            "seq": latest["seq"] if latest else bmeta.get("event_seq"),
            "entity_version": ent.get("version", 1),
            "stage": latest["stage"] if latest else (stage or "design"),
            "operating_case": latest["operating_case"] if latest else (operating_case or "normal"),
        }
        gov_src = {"kind": "baseline", "id": bid, "event_id": bmeta.get("event_id"), "seq": bmeta.get("event_seq"), "state_hash": bmeta.get("state_hash")}
        return _finalize_resolved_raw(bst, entity_id, field, ent, raw, mode, fact_ver, gov_src, [], [], [], compact, visited)

    ent = (st.get("entities") or {}).get(entity_id)
    if not isinstance(ent, dict):
        from .cases_dag import binding_as_governed_entity
        ent = binding_as_governed_entity(st, entity_id, operating_case=operating_case)
    if not isinstance(ent, dict):
        res = {
            "entity_id": entity_id, "field": field, "value": None, "unit": None,
            "read_mode": mode, "fact_version": None, "governing_source": None,
            "fact_ref": None, "status": "blocked", "statuses": ["blocked"],
            "root_causes": [{"kind": "missing_entity", "code": "INV-23.fact_ref_missing", "id": entity_id, "reason": f"entity '{entity_id}' does not exist"}],
            "pending_proposals": [],
        }
        return _compact_field_result(res) if compact else res

    gr = ensure_gr_state(st)
    d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
    hist = (gr["field_history"].get(entity_id) or {}).get(field) or []
    disps = (gr["dispositions"].get(entity_id) or {}).get(field) or {}
    if stage:
        hist_f = [h for h in hist if h.get("stage") == stage]
    else:
        hist_f = list(hist)
    if operating_case:
        hist_f = [h for h in hist_f if h.get("operating_case") == operating_case]
    active_hist = [h for h in hist_f if h.get("event_id") not in disps]

    # Head mode: newest recorded non-disposed value (marked provisional if not accepted as governing)
    if mode == "head":
        latest = active_hist[-1] if active_hist else (hist[-1] if hist else None)
        raw = latest["raw"] if latest is not None else d.get(field)
        fact_ver = {
            "event_id": latest["event_id"] if latest else None,
            "seq": latest["seq"] if latest else None,
            "entity_version": latest["entity_version"] if latest else ent.get("version", 1),
            "stage": latest["stage"] if latest else (stage or "design"),
            "operating_case": latest["operating_case"] if latest else (operating_case or "normal"),
        }
        gov_src = {"kind": "head", "id": latest["event_id"] if latest else entity_id, "event_id": latest["event_id"] if latest else None, "seq": latest["seq"] if latest else None}
        from .governed_reads_envelope import head_provisional_status
        head_statuses, head_causes = head_provisional_status(gr, entity_id, field, latest, stage=stage, operating_case=operating_case)
        return _finalize_resolved_raw(st, entity_id, field, ent, raw, mode, fact_ver, gov_src, head_statuses, head_causes, [], compact, visited)

    # Governing mode: active (un-superseded) acceptances from the store's own acceptance DAG
    active_accs = active_acceptances_for(gr, entity_id, field, stage=stage, op_case=operating_case)

    # Check for conflicting accepted values (two or more un-superseded acceptances in store state)
    if len(active_accs) > 1:
        conflict_causes = [
            {
                "kind": "conflicting_acceptance",
                "id": a.get("event_id"),
                "field": field,
                "value": a.get("value"),
                "unit": a.get("unit"),
                "actor": a.get("actor"),
                "reason": f"conflicting accepted value {a.get('value')!r} ({a.get('unit') or 'unitless'})",
            }
            for a in active_accs
        ]
        primary, ordered, causes = _collect_inline_causes(st, entity_id, field, ent, ["conflicted"], conflict_causes)
        res = {
            "entity_id": entity_id, "field": field, "value": None, "unit": None,
            "read_mode": mode, "fact_version": None, "governing_source": None,
            "fact_ref": None, "status": primary, "statuses": ordered,
            "root_causes": causes, "pending_proposals": [],
        }
        return _compact_field_result(res) if compact else res

    # No accepted value yet -> candidate-only
    if not active_accs:
        pending = [
            {
                "event_id": h.get("event_id"),
                "seq": h.get("seq"),
                "value": copy.deepcopy(h.get("value")),
                "unit": h.get("unit"),
                "evidence": copy.deepcopy(h.get("evidence") or []),
                "proposer": h.get("proposer"),
                "role": h.get("role"),
                "status": h.get("status"),
                "basis": h.get("basis"),
            }
            for h in active_hist
        ]
        if not pending and field in d:
            v0, u0 = _extract_val_unit(d[field])
            pending.append({"event_id": None, "seq": None, "value": copy.deepcopy(v0), "unit": u0, "evidence": [], "proposer": None, "role": None, "status": ent.get("status"), "basis": None})
        base_causes = [{"kind": "candidate_only", "id": f"{entity_id}.{field}", "field": field, "reason": "no accepted value yet"}]
        primary, ordered, causes = _collect_inline_causes(st, entity_id, field, ent, ["candidate-only"], base_causes)
        res = {
            "entity_id": entity_id, "field": field, "value": None, "unit": None,
            "read_mode": mode, "fact_version": None, "governing_source": None,
            "fact_ref": None, "status": primary, "statuses": ordered,
            "root_causes": causes, "pending_proposals": pending,
        }
        return _compact_field_result(res) if compact else res

    # Single governing acceptance
    gov = active_accs[-1]
    gov_seq = gov.get("seq") or 0
    # Collect newer unaccepted, non-disposed proposals after the governing target event
    target_ev_seq = gov_seq
    for h in hist_f:
        if h.get("event_id") == gov.get("target_event_id") and h.get("seq") is not None:
            target_ev_seq = max(target_ev_seq, h["seq"])
    pending = []
    for h in active_hist:
        if (h.get("seq") or 0) > target_ev_seq and h.get("event_id") != gov.get("target_event_id"):
            pending.append({
                "event_id": h.get("event_id"),
                "seq": h.get("seq"),
                "value": copy.deepcopy(h.get("value")),
                "unit": h.get("unit"),
                "evidence": copy.deepcopy(h.get("evidence") or []),
                "proposer": h.get("proposer"),
                "role": h.get("role"),
                "status": h.get("status"),
                "basis": h.get("basis"),
            })
    fact_ver = {
        "event_id": gov.get("target_event_id") or gov.get("event_id"),
        "seq": target_ev_seq,
        "entity_version": gov.get("entity_version", ent.get("version", 1)),
        "stage": gov.get("stage") or (stage or "design"),
        "operating_case": gov.get("operating_case") or (operating_case or "normal"),
    }
    gov_src = {
        "kind": gov.get("kind") or "acceptance",
        "id": gov.get("baseline_id") or gov.get("event_id"),
        "event_id": gov.get("event_id"),
        "seq": gov.get("seq"),
        "actor": gov.get("actor"),
        "approved_at": gov.get("approved_at"),
    }
    base_statuses = []
    base_causes = []
    if gov.get("as_working_basis"):
        base_statuses.append("provisional")
        base_causes.append({"kind": "working_basis_assumption", "id": gov.get("event_id"), "field": field, "reason": "human-accepted assumption governing as working basis"})
    return _finalize_resolved_raw(st, entity_id, field, ent, gov.get("raw", gov.get("value")), mode, fact_ver, gov_src, base_statuses, base_causes, pending, compact, visited)


def _finalize_resolved_raw(st, entity_id, field, ent, raw, mode, fact_ver, gov_src, base_statuses, base_causes, pending, compact, visited):
    fact_ref_ptr = None
    extra_statuses = list(base_statuses)
    extra_causes = list(base_causes)

    if is_fact_ref(raw):
        fr = raw["$fact_ref"]
        te, tf = fr.get("entity"), fr.get("field")
        fact_ref_ptr = {"entity": te, "field": tf}
        if not te or not tf or te not in (st.get("entities") or {}):
            res = {
                "entity_id": entity_id, "field": field, "value": None, "unit": None,
                "read_mode": mode, "fact_version": fact_ver, "governing_source": gov_src,
                "fact_ref": fact_ref_ptr, "status": "blocked", "statuses": ["blocked"],
                "root_causes": [{"kind": "fact_ref_missing", "code": "INV-23.fact_ref_missing", "id": f"{te}.{tf}", "reason": f"$fact_ref target '{te}.{tf}' not found"}],
                "pending_proposals": pending,
            }
            return _compact_field_result(res) if compact else res
        target_res = resolve_field(st, te, tf, read_mode=mode, compact=False, _visited=visited)
        val = target_res.get("value")
        unit = target_res.get("unit")
        if target_res.get("status") == "candidate-only":
            gov_src = None
            fact_ver = None
        extra_statuses.extend(target_res.get("statuses") or [])
        extra_causes.extend(target_res.get("root_causes") or [])
        if not pending and target_res.get("pending_proposals"):
            pending = list(target_res["pending_proposals"])
    else:
        val, unit = _extract_val_unit(raw)

    from .calc_qual import field_calc_provenance_status
    _c_st, _c_causes, _c_reruns = field_calc_provenance_status(st, entity_id, field, target_event_id=(fact_ver or {}).get("event_id"))
    extra_statuses.extend(_c_st)
    extra_causes.extend(_c_causes)
    primary, ordered, causes = _collect_inline_causes(st, entity_id, field, ent, extra_statuses, extra_causes)
    res = {
        "entity_id": entity_id,
        "field": field,
        "value": copy.deepcopy(val),
        "unit": unit,
        "read_mode": mode,
        "fact_version": fact_ver,
        "governing_source": gov_src,
        "fact_ref": fact_ref_ptr,
        "status": primary,
        "statuses": ordered,
        "root_causes": causes,
        "pending_proposals": pending,
    }
    if _c_reruns:
        res["pending_rerun_proposals"] = _c_reruns
    return _compact_field_result(res) if compact else res


@_diagnostic_scope
def resolve_entity_read(st, entity_id, read_mode=None, stage=None, operating_case=None, fields=None, compact=False):
    """Resolve an entire entity through the shared governed read resolver. Never writes."""
    mode = parse_read_mode(read_mode, st=st)
    if mode.startswith("baseline:"):
        bid = mode[len("baseline:"):]
        bst, bmeta = _get_baseline_state(st, bid)
        base_ent = (bst.get("entities") or {}).get(entity_id)
        if not isinstance(base_ent, dict):
            from .governed_reads_envelope import absent_from_baseline_record
            return absent_from_baseline_record(entity_id, bid, bmeta, compact=compact)
    else:
        base_ent = (st.get("entities") or {}).get(entity_id)
    if not isinstance(base_ent, dict):
        return None

    ent_out = copy.deepcopy(base_ent)
    raw_data = base_ent.get("data") if isinstance(base_ent.get("data"), dict) else {}
    target_fields = [f for f in sorted(raw_data.keys()) if f not in SKIP_HISTORY_FIELDS and (fields is None or f in fields)]
    # Also include any fields in acceptances/history not currently in raw_data
    gr = ensure_gr_state(st)
    for fk in sorted(set((gr["acceptances"].get(entity_id) or {}).keys()) | set((gr["field_history"].get(entity_id) or {}).keys())):
        if fk not in SKIP_HISTORY_FIELDS and fk not in target_fields and (fields is None or fk in fields):
            target_fields.append(fk)

    gov_fields = {}
    resolved_data = dict(raw_data)
    all_statuses = set()
    pending_count = 0
    for fk in target_fields:
        fr = resolve_field(st, entity_id, fk, read_mode=mode, stage=stage, operating_case=operating_case, compact=compact)
        gov_fields[fk] = fr
        all_statuses.update(fr.get("statuses") or [])
        pending_count += len(fr.get("pending_proposals") or [])
        if fr["status"] in ("candidate-only", "conflicted", "blocked"):
            resolved_data[fk] = None
        elif fr.get("unit") is not None:
            resolved_data[fk] = {"value": fr["value"], "unit": fr["unit"]}
        else:
            resolved_data[fk] = fr["value"]

    ordered = [s for s in INLINE_STATUS_ORDER if s != "none" and s in all_statuses]
    ent_out["data"] = resolved_data
    vers = ent_out.get("versions")
    if isinstance(vers, dict):
        for vk, vrec in list(vers.items()):
            if isinstance(vrec, dict):
                vdata = vrec.get("data") if isinstance(vrec.get("data"), dict) else {}
                vers[vk] = dict(vrec, data={k: copy.deepcopy(resolved_data[k]) for k in vdata if k in resolved_data})
    ent_out["read_mode"] = mode
    ent_out["governed_fields"] = gov_fields
    ent_out["inline_status"] = ordered[0] if ordered else "none"
    ent_out["inline_statuses"] = ordered
    ent_out["pending_proposals_count"] = pending_count
    ent_out["pending_proposals"] = {
        fk: copy.deepcopy(fr.get("pending_proposals") or [])
        for fk, fr in gov_fields.items()
        if isinstance(fr, dict) and fr.get("pending_proposals")
    }
    return ent_out


def resolve_consumer_class(st, consumer_id, consumer_kind=None):
    """Return 'display_only' or 'judgement' for a consumer (stored -> policy default -> built-in default -> judgement)."""
    gr = ensure_gr_state(st)
    stored = (gr.get("consumers") or {}).get(consumer_id)
    if isinstance(stored, dict) and stored.get("consumer_class") in ("display_only", "judgement"):
        return stored["consumer_class"]
    pol = st.get("policy") if isinstance(st.get("policy"), dict) else {}
    pol_defs = ((pol.get("governed_reads") or {}).get("consumer_defaults")) if isinstance(pol.get("governed_reads"), dict) else {}
    if consumer_kind:
        if isinstance(pol_defs, dict) and consumer_kind in pol_defs:
            return str(pol_defs[consumer_kind]).strip().lower()
        if consumer_kind in DEFAULT_CONSUMER_DEFAULTS:
            return DEFAULT_CONSUMER_DEFAULTS[consumer_kind]
    return "judgement"


def _lookup_consumer_meta(gr, view_id, ckey):
    consumers = gr.get("consumers") or {}
    for cand in (f"{view_id}:{ckey}", ckey):
        if isinstance(consumers.get(cand), dict):
            return consumers[cand]
    for cid, cmeta in consumers.items():
        if isinstance(cmeta, dict) and (cid == f"{view_id}:{ckey}" or (cid.startswith(f"{view_id}:") and cmeta.get("item_key") == ckey)):
            return cmeta
    return {}


def resolve_display_item(st, view_id, item_key, entity_id, field, read_mode=None, unit=None, fmt=None, compact=False):
    """Resolve a view item via the shared resolver.

    - display_only items auto-follow governing value, apply stored unit/precision/format, and report
      previous_issued_value in the display unit alongside previous_issued_raw.
    - unclassified items in a mixed view default to judgement.
    - live judgement items never auto-follow; when governing input changed since last approved issue,
      they return the last approved/issued value with status 'suspect' until revised.
    """
    from .governed_reads_envelope import canonical_item_key, convert_and_format_display_value

    gr = ensure_gr_state(st)
    ckey = canonical_item_key(view_id, item_key)
    cmeta = _lookup_consumer_meta(gr, view_id, ckey)
    cclass = resolve_consumer_class(st, f"{view_id}:{ckey}", consumer_kind=None)
    defn = cmeta.get("definition") if isinstance(cmeta.get("definition"), dict) else {}
    target_unit = unit or cmeta.get("unit") or defn.get("unit")
    target_fmt = fmt or cmeta.get("format") or defn.get("format")
    target_prec = cmeta.get("precision") if cmeta.get("precision") is not None else defn.get("precision")

    res = resolve_field(st, entity_id, field, read_mode=read_mode, compact=compact)
    revs = (gr.get("issued_revisions") or {}).get(view_id) or []
    changed = False
    prev_raw = None
    prev_raw_unit = None
    prev_val = None
    prev_unit = None
    last_rev = None
    if revs:
        last = revs[-1]
        last_rev = last.get("revision")
        pmap = last.get("pinned_items") or {}
        pinned = pmap.get(ckey) or pmap.get(f"{view_id}:{ckey}") or pmap.get(item_key) or pmap.get(f"{entity_id}.{field}")
        if isinstance(pinned, dict):
            prev_raw = copy.deepcopy(pinned.get("value"))
            prev_raw_unit = pinned.get("unit")
            if sha({"v": prev_raw, "u": prev_raw_unit}) != sha({"v": res.get("value"), "u": res.get("unit")}):
                changed = True
            if cclass == "display_only":
                prev_val, prev_unit, _ = convert_and_format_display_value(
                    st, prev_raw, prev_raw_unit, target_unit=target_unit, target_prec=target_prec, target_fmt=None
                )
            else:
                prev_val, prev_unit = copy.deepcopy(prev_raw), prev_raw_unit

    statuses = list(res["statuses"])
    causes = list(res["root_causes"])
    status = res["status"]

    if cclass == "judgement":
        # Live judgement item never auto-follows; return last approved/issued value with status 'suspect' if changed
        if changed and prev_raw is not None:
            val, u, formatted = prev_raw, prev_raw_unit, None
            if "suspect" not in statuses:
                statuses = [s for s in INLINE_STATUS_ORDER if s != "none" and (s in statuses or s == "suspect")]
                status = statuses[0]
            causes.append({
                "kind": "judgement_input_changed",
                "id": f"{view_id}:{ckey}",
                "field": field,
                "reason": f"judgement item '{ckey}' does not auto-follow governing change on {entity_id}.{field}; revise and approve",
            })
        else:
            val, u, formatted = res.get("value"), res.get("unit"), None
    else:
        val, u, formatted = convert_and_format_display_value(
            st, res.get("value"), res.get("unit"), target_unit=target_unit, target_prec=target_prec, target_fmt=target_fmt
        )

    return {
        "view_id": view_id,
        "item_key": ckey,
        "consumer_class": cclass,
        "entity_id": entity_id,
        "field": field,
        "value": val,
        "unit": u,
        "formatted": formatted,
        "read_mode": res["read_mode"],
        "fact_version": res["fact_version"],
        "governing_source": res["governing_source"],
        "fact_ref": res["fact_ref"],
        "status": status,
        "statuses": statuses,
        "root_causes": causes,
        "pending_proposals": res["pending_proposals"],
        "changed_since_last_issue": changed,
        "previous_issued_value": prev_val,
        "previous_issued_unit": prev_unit,
        "previous_issued_raw": prev_raw,
        "last_issued_revision": last_rev,
    }

def get_issued_revision(st, view_id, revision=None):
    """Return a pinned issued revision snapshot for view_id (latest if revision is None)."""
    gr = ensure_gr_state(st)
    revs = (gr.get("issued_revisions") or {}).get(view_id) or []
    if not revs:
        return None
    if revision is None:
        return copy.deepcopy(revs[-1])
    for r in reversed(revs):
        if r.get("revision") == revision or r.get("event_id") == revision:
            return copy.deepcopy(r)
    return None


@_diagnostic_scope
def resolve_store_state_for_mode(st, read_mode=None):
    """Return a read-only projected state whose entities['*']['data'] reflect read_mode via the shared resolver.

    Used by calculators, spatial checks, context packs, bulk queries, and views so every consumer shares ONE read path.
    """
    if read_mode is not None and str(read_mode).strip() and not is_governed_reads_active(st):
        raise SotError(
            f"[INV-23.not_migrated] explicit read_mode '{read_mode}' is not allowed on an unmigrated store; run 'governed-reads migrate --apply' first"
        )
    if not is_governed_reads_active(st):
        return st
    mode = parse_read_mode(read_mode, st=st)
    if mode.startswith("baseline:"):
        bst, _ = _get_baseline_state(st, mode[len("baseline:"):])
        base = bst
    else:
        base = st
    proj = dict(base)
    proj_ents = {}
    for eid in sorted((base.get("entities") or {}).keys()):
        proj_ents[eid] = resolve_entity_read(st, eid, read_mode=mode)
    proj["entities"] = proj_ents
    proj["_read_mode"] = mode
    return proj


def governed_binding_suspect_items(st):
    """Return suspect items for active judgement bindings whose governing input changed after the binding's last run."""
    from .governed_reads_events import _binding_depends_on
    if not is_governed_reads_active(st):
        return []
    gr = ensure_gr_state(st)
    accs = gr.get("acceptances") or {}
    items = []
    for bid, b in sorted((st.get("bindings") or {}).items()):
        if not isinstance(b, dict) or b.get("retired") or b.get("read_mode") == "head":
            continue
        if resolve_consumer_class(st, bid, consumer_kind="calc_binding") != "judgement":
            continue
        b_seq = b.get("last_seq") or 0
        if not b_seq:
            hist = b.get("history") or []
            if hist:
                try:
                    b_seq = int(str(hist[-1]).split("-")[-1])
                except Exception:
                    b_seq = 0
        changed = []
        for eid, fmap in sorted(accs.items()):
            for fk, alist in sorted((fmap or {}).items()):
                if not _binding_depends_on(b, eid, fk):
                    continue
                for a in alist:
                    if (a.get("seq") or 0) > b_seq:
                        changed.append(f"{eid}.{fk}@{a.get('event_id')}")
        if changed:
            items.append({
                "id": bid,
                "kind": "binding",
                "subject": bid,
                "reason": f"governing input changed after binding pinned version: {', '.join(changed[:4])}",
                "changed_inputs": changed,
                "read_mode": b.get("read_mode") or "governing",
            })
    return items
