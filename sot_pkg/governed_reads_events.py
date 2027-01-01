"""Governed Reads (v3 §3.12, INV-23): replay state, commit-gate validation, and opt-in migration."""
import copy; from .perf_cache import lazy_copy as _lazy_copy

from .core import SotError, load_events, replay, sha
from .v3_registry import is_v3_store

GOVERNED_READ_EVENT_TYPES = (
    "fact.accepted",
    "fact.proposal_disposed",
    "consumer.classified",
    "view.issued",
    "governed_reads.migrated",
)

DEFAULT_CONSUMER_DEFAULTS = {
    "callout": "display_only",
    "line_list_entry": "display_only",
    "report_figure": "display_only",
    "calc_binding": "judgement",
    "equipment_field": "judgement",
    "external_model": "judgement",
}

ALLOWED_DISPLAY_ONLY_DEF_KEYS = frozenset({
    "fact_ref", "unit", "format", "label", "precision",
})
ALLOWED_CONSUMER_PAYLOAD_KEYS = frozenset({
    "consumer_class", "consumer_kind", "item_key", "definition",
})


class AcceptanceConflictError(SotError):
    """Raised on online acceptance base/supersedes mismatch (exit 3)."""
    conflict_exit = 3


def active_acceptances_for(gr, entity_id, field, stage="design", op_case="normal"):
    """Return un-superseded acceptances for (entity_id, field, stage, op_case) from store state."""
    matching = [
        a for a in ((gr.get("acceptances") or {}).get(entity_id) or {}).get(field) or []
        if (stage is None or a.get("stage", "design") == stage)
        and (op_case is None or a.get("operating_case", "normal") == op_case)
    ]
    superseded = set()
    for a in matching:
        se = a.get("supersedes_event_id")
        if se:
            superseded.add(se)
        for s2 in (a.get("supersedes_event_ids") or []):
            if s2:
                superseded.add(s2)
    return [a for a in matching if a.get("event_id") not in superseded]
VALID_DISPOSITIONS = frozenset({"refused", "rejected", "withdrawn", "superseded"})
SKIP_HISTORY_FIELDS = frozenset({"deleted", "deleted_reason", "spatial"})



def _is_v3(st):
    if isinstance(st, dict) and "_gr_is_v3" in st:
        return st["_gr_is_v3"]
    ok = is_v3_store(st)
    if not ok:
        try:
            from . import core
            ok = is_v3_store(st, core.manifest())
        except Exception:
            ok = False
    if isinstance(st, dict):
        st["_gr_is_v3"] = ok
    return ok


def ensure_gr_state(st):
    gr = st.get("v3_governed_reads")
    if not isinstance(gr, dict):
        gr = {
            "enabled": False,
            "field_history": {},
            "acceptances": {},
            "dispositions": {},
            "consumers": {},
            "issued_revisions": {},
            "migration_debt": [],
            "migrated_event_id": None,
        }
        st["v3_governed_reads"] = gr
    return gr


def _extract_val_unit(raw):
    if isinstance(raw, dict) and "value" in raw and len(raw) <= 4 and "$fact_ref" not in raw:
        return raw.get("value"), raw.get("unit")
    return raw, None


def _record_field_write(gr, st, ev, eid, field, raw_val, stage="design", op_case="normal"):
    if not eid or not field or field in SKIP_HISTORY_FIELDS:
        return
    fh = gr["field_history"].setdefault(eid, {}).setdefault(field, [])
    val, unit = _extract_val_unit(raw_val)
    ent = (st.get("entities") or {}).get(eid) or {}
    fp = (ent.get("field_provenance") or {}).get(field) if isinstance(ent.get("field_provenance"), dict) else {}
    basis = fp.get("basis") if isinstance(fp, dict) else None
    entry = {
        "event_id": ev.get("event_id"),
        "seq": ev.get("seq"),
        "entity_version": ent.get("version", 1),
        "stage": str(stage or "design"),
        "operating_case": str(op_case or "normal"),
        "value": copy.deepcopy(val),
        "unit": unit,
        "raw": copy.deepcopy(raw_val),
        "proposer": ev.get("actor"),
        "role": ev.get("role"),
        "evidence": copy.deepcopy(ev.get("evidence") or []),
        "status": ev.get("status"),
        "basis": basis,
        "ts": ev.get("ts"),
        "event_type": ev.get("type"),
    }
    fh.append(entry)


def track_event_in_gr_history(st, ev):
    """Hook called during replay after every event to maintain per-field history and baseline/approval acceptances."""
    if not _is_v3(st):
        return
    gr = ensure_gr_state(st)
    t = ev.get("type")
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    pol = st.get("policy") if isinstance(st.get("policy"), dict) else {}
    if isinstance(pol.get("governed_reads"), dict) and pol["governed_reads"].get("enabled"):
        gr["enabled"] = True

    if t in ("entity.created", "entity.revised", "requirement.defined", "asset.rerated"):
        data = p.get("data") if isinstance(p.get("data"), dict) else {}
        stage = p.get("stage") or data.get("stage") or "design"
        op_case = p.get("operating_case") or data.get("operating_case") or "normal"
        for fk, fv in sorted(data.items()):
            _record_field_write(gr, st, ev, sid, fk, fv, stage=stage, op_case=op_case)
    elif t == "external_model.pulled":
        outs = p.get("outputs") if isinstance(p.get("outputs"), dict) else {}
        for k, v in sorted(outs.items()):
            if "." in k:
                te, tf = k.split(".", 1)
                _record_field_write(gr, st, ev, te, tf, v)
    elif t == "baseline.signed":
        # When a baseline becomes fully signed (frozen), freeze its entity field versions as baseline acceptances
        bs = (st.get("baselines") or {}).get(sid)
        if isinstance(bs, dict) and (bs.get("freeze_state") == "frozen" or bs.get("state") == "frozen"):
            _record_baseline_acceptances(gr, st, sid, bs, ev)
    elif t in ("calc.bound", "calc.run_recorded"):
        b = (st.get("bindings") or {}).get(sid)
        if isinstance(b, dict):
            if p.get("read_mode"):
                b["read_mode"] = p["read_mode"]
            if p.get("provisional") or p.get("read_mode") == "head":
                b["provisional"] = True
            b["suspect"] = False
            b.pop("suspect_reason", None)
            b["last_seq"] = ev.get("seq") or b.get("last_seq") or 0
    elif t == "review.issued":
        # Pin governing values for the issued deliverable/view
        _pin_issued_revision(gr, st, sid, p.get("revision") or p.get("milestone") or ev.get("event_id"), ev, p)
    elif t in GOVERNED_READ_EVENT_TYPES:
        apply_governed_reads_event(st, ev)


def _record_baseline_acceptances(gr, st, baseline_id, bs, ev):
    bseq = bs.get("seq") if bs.get("seq") is not None else bs.get("event_seq")
    ents = st.get("entities") or {}
    evers = bs.get("entity_versions") if isinstance(bs.get("entity_versions"), dict) else {}
    for eid, ent in sorted(ents.items()):
        if not isinstance(ent, dict):
            continue
        ver = evers.get(eid, ent.get("version", 1))
        vers = ent.get("versions") if isinstance(ent.get("versions"), dict) else {}
        vsnap = vers.get(str(ver)) or vers.get(ver)
        d = (vsnap.get("data") if isinstance(vsnap, dict) and isinstance(vsnap.get("data"), dict) else ent.get("data")) or {}
        for fk, fv in sorted(d.items()):
            if fk in SKIP_HISTORY_FIELDS:
                continue
            hist = (gr["field_history"].get(eid) or {}).get(fk) or []
            if bseq is not None:
                h_at = [h for h in hist if (h.get("seq") or 0) <= int(bseq)]
                latest = h_at[-1] if h_at else (hist[-1] if hist else None)
            else:
                latest = hist[-1] if hist else None
            val, unit = _extract_val_unit(fv)
            stage = latest["stage"] if latest else "design"
            op_case = latest["operating_case"] if latest else "normal"
            prior_active = active_acceptances_for(gr, eid, fk, stage=stage, op_case=op_case)
            acc_list = gr["acceptances"].setdefault(eid, {}).setdefault(fk, [])
            acc_list.append({
                "event_id": ev.get("event_id"),
                "seq": ev.get("seq"),
                "target_event_id": latest["event_id"] if latest else None,
                "entity_version": ver,
                "stage": stage,
                "operating_case": op_case,
                "value": copy.deepcopy(val),
                "unit": unit,
                "raw": copy.deepcopy(fv),
                "actor": ev.get("actor"),
                "role": ev.get("role"),
                "approved_at": ev.get("ts") or ev.get("timestamp"),
                "kind": "baseline",
                "baseline_id": baseline_id,
                "supersedes_event_id": None,
                "supersedes_event_ids": [a.get("event_id") for a in prior_active if a.get("event_id")],
            })


def _pin_one_entry(st, pinned, ckey, spec, read_mode, gr, view_id):
    from .governed_reads import resolve_consumer_class, resolve_field
    if not ckey:
        return
    cclass = resolve_consumer_class(st, f"{view_id}:{ckey}", consumer_kind=None)
    if isinstance(spec, str):
        # Consumer ID or entity.field string
        cmeta = (gr.get("consumers") or {}).get(spec) or (gr.get("consumers") or {}).get(f"{view_id}:{spec}")
        if isinstance(cmeta, dict):
            fr = cmeta.get("fact_ref") or {}
            if isinstance(fr, dict) and fr.get("entity") and fr.get("field"):
                res = resolve_field(st, fr["entity"], fr["field"], read_mode=read_mode)
                pinned[ckey] = {
                    "entity": fr["entity"], "field": fr["field"],
                    "consumer_class": cmeta.get("consumer_class") or cclass,
                    "value": copy.deepcopy(res.get("value")), "unit": res.get("unit"),
                    "fact_version": copy.deepcopy(res.get("fact_version")),
                    "governing_source": copy.deepcopy(res.get("governing_source")),
                }
                return
        if "." in spec:
            e, f = spec.rsplit(".", 1)
            if e in (st.get("entities") or {}):
                res = resolve_field(st, e, f, read_mode=read_mode)
                pinned[ckey] = {
                    "entity": e, "field": f, "consumer_class": cclass,
                    "value": copy.deepcopy(res.get("value")), "unit": res.get("unit"),
                    "fact_version": copy.deepcopy(res.get("fact_version")),
                    "governing_source": copy.deepcopy(res.get("governing_source")),
                }
        return
    if not isinstance(spec, dict):
        return
    fr = spec.get("fact_ref") if isinstance(spec.get("fact_ref"), dict) else {}
    e = spec.get("entity") or spec.get("entity_id") or fr.get("entity")
    f = spec.get("field") or fr.get("field")
    if e and f:
        res = resolve_field(st, e, f, read_mode=read_mode)
        pinned[ckey] = {
            "entity": e, "field": f,
            "consumer_class": spec.get("consumer_class") or cclass,
            "value": copy.deepcopy(res.get("value")), "unit": res.get("unit"),
            "fact_version": copy.deepcopy(res.get("fact_version")),
            "governing_source": copy.deepcopy(res.get("governing_source")),
        }
        return
    bid = spec.get("binding") or spec.get("calc")
    if bid and bid in (st.get("bindings") or {}):
        b = st["bindings"][bid]
        pinned[ckey] = {
            "binding": bid, "consumer_class": spec.get("consumer_class") or cclass,
            "value": copy.deepcopy(b.get("result")), "unit": spec.get("unit"),
            "fact_version": {"binding_id": bid, "input_hash": b.get("input_hash")},
            "governing_source": {"kind": "calc_binding", "id": bid},
        }
        return
    if "value" in spec:
        v, u = _extract_val_unit(spec.get("value"))
        if spec.get("unit") is not None and u is None:
            u = spec.get("unit")
        pinned[ckey] = {
            "entity": e, "field": f,
            "consumer_class": spec.get("consumer_class") or cclass,
            "value": copy.deepcopy(v), "unit": u,
            "fact_version": copy.deepcopy(spec.get("fact_version")),
            "governing_source": copy.deepcopy(spec.get("governing_source")),
        }


def _pin_issued_revision(gr, st, view_id, revision_label, ev, payload):
    from .governed_reads import resolve_field
    from .governed_reads_envelope import canonical_item_key
    pinned = {}
    bl_id = payload.get("baseline_id")
    rm = f"baseline:{bl_id}" if bl_id else "governing"
    items = payload.get("items")
    if isinstance(items, dict):
        for ik, spec in sorted(items.items()):
            _pin_one_entry(st, pinned, canonical_item_key(view_id, ik), spec, rm, gr, view_id)
    elif isinstance(items, list):
        for idx, entry in enumerate(items):
            if isinstance(entry, str):
                ckey = canonical_item_key(view_id, entry)
                _pin_one_entry(st, pinned, ckey, entry, rm, gr, view_id)
            elif isinstance(entry, dict):
                raw_k = entry.get("item_key") or entry.get("key") or entry.get("id") or entry.get("name") or f"item_{idx}"
                _pin_one_entry(st, pinned, canonical_item_key(view_id, raw_k), entry, rm, gr, view_id)
    # Also pin ALL consumers (both display_only and judgement) bound to this view_id
    for cid, cmeta in sorted((gr.get("consumers") or {}).items()):
        if cid == view_id or cid.startswith(view_id + ":"):
            ckey = canonical_item_key(view_id, cmeta.get("item_key") or cid)
            if ckey in pinned:
                continue
            fr = cmeta.get("fact_ref")
            if isinstance(fr, dict) and fr.get("entity") and fr.get("field"):
                res = resolve_field(st, fr["entity"], fr["field"], read_mode=rm)
                pinned[ckey] = {
                    "entity": fr["entity"], "field": fr["field"],
                    "consumer_class": cmeta.get("consumer_class"),
                    "value": copy.deepcopy(res.get("value")), "unit": res.get("unit"),
                    "fact_version": copy.deepcopy(res.get("fact_version")),
                    "governing_source": copy.deepcopy(res.get("governing_source")),
                }
    # Also pin entities referenced by the view definition or explicit payload.entities
    vrec = (st.get("views") or {}).get(view_id)
    extra_eids = list((vrec.get("select") or []) if isinstance(vrec, dict) else []) + list(payload.get("entities") or [])
    for eid in extra_eids:
        ent = (st.get("entities") or {}).get(eid)
        if not isinstance(ent, dict):
            continue
        for fk in sorted((ent.get("data") or {}).keys()):
            if fk in SKIP_HISTORY_FIELDS:
                continue
            ik = f"{eid}.{fk}"
            if ik not in pinned:
                res = resolve_field(st, eid, fk, read_mode=rm)
                pinned[ik] = {
                    "entity": eid, "field": fk,
                    "value": copy.deepcopy(res.get("value")), "unit": res.get("unit"),
                    "fact_version": copy.deepcopy(res.get("fact_version")),
                    "governing_source": copy.deepcopy(res.get("governing_source")),
                }
    gr["issued_revisions"].setdefault(view_id, []).append({
        "revision": str(revision_label or ev.get("event_id")),
        "event_id": ev.get("event_id"),
        "seq": ev.get("seq"),
        "baseline_id": bl_id,
        "actor": ev.get("actor"),
        "issued_at": ev.get("ts") or ev.get("timestamp"),
        "pinned_items": pinned,
    })

def apply_governed_reads_event(st, ev):
    """Apply a governed-reads event to replay state."""
    gr = ensure_gr_state(st)
    t = ev.get("type")
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}

    if t == "fact.accepted":
        field = str(p.get("field") or "").strip()
        stage = str(p.get("stage") or "design")
        op_case = str(p.get("operating_case") or "normal")
        hist = (gr["field_history"].get(sid) or {}).get(field) or []
        target_eid = p.get("target_event_id")
        chosen = None
        if target_eid:
            for h in hist:
                if h.get("event_id") == target_eid:
                    chosen = h
                    break
        elif hist and p.get("value") is None:
            # Pick latest non-disposed history entry for matching stage/case (or latest overall)
            disps = (gr["dispositions"].get(sid) or {}).get(field) or {}
            cands = [h for h in hist if h.get("event_id") not in disps and h.get("stage") == stage and h.get("operating_case") == op_case]
            if not cands:
                cands = [h for h in hist if h.get("event_id") not in disps]
            if cands:
                chosen = cands[-1]
        if chosen is not None:
            raw = chosen["raw"]
            val, unit = chosen["value"], chosen["unit"]
            ent_ver = chosen["entity_version"]
            t_ev_id = chosen["event_id"]
        else:
            raw = p.get("value")
            if raw is None:
                ent = (st.get("entities") or {}).get(sid) or {}
                raw = (ent.get("data") or {}).get(field)
            val, unit = _extract_val_unit(raw)
            if p.get("unit") is not None and unit is None:
                unit = p.get("unit")
            ent_ver = ((st.get("entities") or {}).get(sid) or {}).get("version", 1)
            t_ev_id = target_eid or ev.get("event_id")

        eff_sup = p.get("supersedes_event_id")
        eff_sups = list(p.get("supersedes_event_ids") or [])
        cur_act = active_acceptances_for(gr, sid, field, stage=stage, op_case=op_case)
        if eff_sup is None and not eff_sups and p.get("base_version") is not None:
            if len(cur_act) == 1 and cur_act[0].get("entity_version") == p.get("base_version"):
                eff_sup = cur_act[0].get("event_id")
        elif eff_sup is not None and len(cur_act) == 1 and eff_sup == cur_act[0].get("baseline_id"):
            eff_sup = cur_act[0].get("event_id")
        acc_list = gr["acceptances"].setdefault(sid, {}).setdefault(field, [])
        acc_list.append({
            "event_id": ev.get("event_id"),
            "seq": ev.get("seq"),
            "target_event_id": t_ev_id,
            "entity_version": ent_ver,
            "stage": stage,
            "operating_case": op_case,
            "value": copy.deepcopy(val),
            "unit": unit,
            "raw": copy.deepcopy(raw),
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "approved_at": ev.get("ts"),
            "kind": "acceptance",
            "as_working_basis": bool(p.get("as_working_basis", False)),
            "change_order_ref": p.get("change_order_ref"),
            "supersedes_event_id": eff_sup,
            "supersedes_event_ids": eff_sups,
            "base_version": p.get("base_version"),
        })
        _mark_dependent_judgement_bindings_suspect(st, sid, field, ev)

    elif t == "fact.proposal_disposed":
        field = str(p.get("field") or "").strip()
        target_eid = str(p.get("target_event_id") or "").strip()
        gr["dispositions"].setdefault(sid, {}).setdefault(field, {})[target_eid] = {
            "disposition": str(p.get("disposition") or "rejected").strip().lower(),
            "event_id": ev.get("event_id"),
            "seq": ev.get("seq"),
            "actor": ev.get("actor"),
            "reason": p.get("reason") or ev.get("rationale"),
        }

    elif t == "consumer.classified":
        defn = copy.deepcopy(p.get("definition")) if isinstance(p.get("definition"), dict) else {}
        gr["consumers"][sid] = {
            "consumer_id": sid,
            "consumer_class": str(p.get("consumer_class") or "judgement").strip().lower(),
            "consumer_kind": p.get("consumer_kind"),
            "item_key": p.get("item_key"),
            "definition": defn,
            "fact_ref": copy.deepcopy(defn.get("fact_ref")),
            "unit": defn.get("unit"),
            "format": defn.get("format"),
            "label": defn.get("label"),
            "precision": defn.get("precision"),
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "event_id": ev.get("event_id"),
            "seq": ev.get("seq"),
        }

    elif t == "view.issued":
        _pin_issued_revision(gr, st, sid, p.get("revision") or ev.get("event_id"), ev, p)

    elif t == "governed_reads.migrated":
        gr["enabled"] = True
        gr["migrated_event_id"] = ev.get("event_id")
        for inf in (p.get("inferred_acceptances") or []):
            if not isinstance(inf, dict):
                continue
            eid = inf.get("entity_id")
            fk = inf.get("field")
            if not eid or not fk:
                continue
            acc_list = gr["acceptances"].setdefault(eid, {}).setdefault(fk, [])
            _bid = inf.get("baseline_id")
            if _bid and any(a.get("baseline_id") == _bid for a in acc_list):
                continue
            acc_list.append({
                "event_id": ev.get("event_id"),
                "seq": ev.get("seq"),
                "target_event_id": inf.get("source_event_id"),
                "entity_version": inf.get("entity_version", 1),
                "stage": inf.get("stage") or "design",
                "operating_case": inf.get("operating_case") or "normal",
                "value": copy.deepcopy(inf.get("value")),
                "unit": inf.get("unit"),
                "raw": copy.deepcopy(inf.get("raw", inf.get("value"))),
                "actor": inf.get("approved_by") or ev.get("actor"),
                "role": inf.get("approved_role") or ev.get("role"),
                "approved_at": inf.get("approved_at") or ev.get("ts"),
                "kind": inf.get("source_kind") or "migrated_acceptance",
                "baseline_id": inf.get("baseline_id"),
                "supersedes_event_id": None,
                "supersedes_event_ids": [],
            })
        gr["migration_debt"] = copy.deepcopy(p.get("migration_debt") or [])


def _binding_depends_on(b, entity_id, field):
    """Return True iff calc binding b's input selectors depend on (entity_id, field)."""
    for sel in (b.get("inputs") or []):
        raw_s = (sel.get("selector") or sel.get("id") or sel.get("entity")) if isinstance(sel, dict) else str(sel)
        s = str(raw_s or "").strip()
        if s.startswith("id:"):
            s = s[3:]
        if not s:
            continue
        if s == "*":
            flds = sel.get("fields") if isinstance(sel, dict) else None
            if isinstance(flds, list) and flds:
                norm_f = {f[5:] if isinstance(f, str) and f.startswith("data.") else f for f in flds}
                if field in norm_f:
                    return True
                continue
            return True
        if s == entity_id:
            flds = sel.get("fields") if isinstance(sel, dict) else None
            if isinstance(flds, list) and flds:
                norm_f = {f[5:] if isinstance(f, str) and f.startswith("data.") else f for f in flds}
                if field in norm_f:
                    return True
                continue
            return True
        if s == f"{entity_id}:{field}" or s == f"{entity_id}.{field}" or s == f"{entity_id}:data.{field}":
            return True
    return False


def _mark_dependent_judgement_bindings_suspect(st, entity_id, field, ev):
    """Mark active judgement calc bindings that depend on (entity_id, field) suspect when governing value changes."""
    from .governed_reads import resolve_consumer_class
    ev_seq = ev.get("seq") or 0
    for bid, b in sorted((st.get("bindings") or {}).items()):
        if not isinstance(b, dict) or b.get("retired"):
            continue
        if b.get("read_mode") == "head":
            continue
        if resolve_consumer_class(st, bid, consumer_kind="calc_binding") != "judgement":
            continue
        b_seq = b.get("last_seq") or 0
        if ev_seq and b_seq and ev_seq <= b_seq:
            continue
        if _binding_depends_on(b, entity_id, field):
            from .calc_qual import binding_own_output_fields
            if field in (binding_own_output_fields(st, bid).get(entity_id) or ()):
                continue
            b["suspect"] = True
            b["suspect_reason"] = f"governing input {entity_id}.{field} changed ({ev.get('event_id')})"


def _has_frozen_handover(st):
    for bs in (st.get("baselines") or {}).values():
        if (
            isinstance(bs, dict)
            and bs.get("freeze_kind") == "handover_freeze"
            and (bs.get("freeze_state") == "frozen" or bs.get("state") == "frozen")
        ):
            return True
    return False


def _is_approved_change_order(st, co_ref):
    if not co_ref:
        return False
    ent = (st.get("entities") or {}).get(str(co_ref))
    if not isinstance(ent, dict):
        return False
    d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
    kind = ent.get("kind")
    if kind == "change_order":
        return str(d.get("status") or "").strip().lower() == "approved"
    if kind == "change_request":
        return str(d.get("cr_status") or d.get("state") or ent.get("status") or "").strip().lower() in ("approved", "verified", "closed")
    return False


def validate_governed_reads_events(base_st, events):
    """Commit-gate validator for governed reads events (INV-23)."""
    errors = []
    if not any(ev.get("type") in GOVERNED_READ_EVENT_TYPES for ev in events):
        return errors
    sim = _lazy_copy(base_st)
    for ev in events:
        t = ev.get("type")
        if t not in GOVERNED_READ_EVENT_TYPES:
            continue
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        role = str(ev.get("role") or "").strip().lower()
        pt = str(ev.get("principal_type") or "").strip().lower()
        gr = ensure_gr_state(sim)

        if t in ("fact.accepted", "fact.proposal_disposed", "consumer.classified", "view.issued"):
            if not gr.get("enabled"):
                errors.append(
                    f"[INV-23.not_migrated] '{t}' requires governed reads to be activated via governed_reads.migrated first"
                )
                continue

        if t == "fact.accepted":
            if "parallel_conflict" in p:
                errors.append("[INV-23.invalid_acceptance] client-set 'parallel_conflict' is not allowed")
            from .governed_reads_envelope import get_acceptor_roles
            allowed_acc = get_acceptor_roles(sim)
            if role not in allowed_acc:
                errors.append(
                    f"[INV-23.acceptance_requires_authority] fact.accepted on '{sid}' requires acceptor role in {sorted(allowed_acc)} (got role={role!r})"
                )
            field = str(p.get("field") or "").strip()
            stage = str(p.get("stage") or "design")
            op_case = str(p.get("operating_case") or "normal")
            if not field:
                errors.append(f"[INV-23.invalid_acceptance] fact.accepted on '{sid}' requires non-empty 'field'")
            target_eid = p.get("target_event_id")
            if target_eid:
                disps = (gr["dispositions"].get(sid) or {}).get(field) or {}
                if target_eid in disps:
                    errors.append(
                        f"[INV-23.proposal_disposed] cannot accept disposed proposal '{target_eid}' on {sid}.{field} ({disps[target_eid]['disposition']})"
                    )
            if _has_frozen_handover(sim):
                co_ref = p.get("change_order_ref")
                if not _is_approved_change_order(sim, co_ref):
                    errors.append(
                        f"[INV-23.change_order_required_after_handover] accepting change to {sid}.{field} after a signed handover_freeze requires an approved change_order_ref"
                    )
            # Online conflict check: base/supersedes must match current governing acceptance(s)
            if field:
                cur_active = active_acceptances_for(gr, sid, field, stage=stage, op_case=op_case)
                sup = p.get("supersedes_event_id")
                sups = p.get("supersedes_event_ids") or []
                base_ver = p.get("base_version")
                if len(cur_active) == 0:
                    if sup or sups:
                        errors.append(
                            f"[INV-23.acceptance_conflict] no prior governing acceptance exists on {sid}.{field}, but supersedes={sup or sups!r} was supplied"
                        )
                elif len(cur_active) == 1:
                    cur = cur_active[0]
                    cur_ids = {x for x in (cur.get("event_id"), cur.get("baseline_id")) if x}
                    matches_sup = (sup in cur_ids) or (isinstance(sups, list) and bool(cur_ids & set(sups)))
                    matches_base = (sup is None and not sups and base_ver is not None and base_ver == cur.get("entity_version"))
                    if not (matches_sup or matches_base):
                        errors.append(
                            f"[INV-23.acceptance_conflict] acceptance base ({sup or base_ver!r}) does not match current governing acceptance '{cur.get('event_id')}' (entity_version={cur.get('entity_version')}) on {sid}.{field}"
                        )
                else:
                    need = {a.get("event_id") for a in cur_active}
                    if not (isinstance(sups, list) and need.issubset(set(sups))):
                        errors.append(
                            f"[INV-23.acceptance_conflict] {sid}.{field} is conflicted across {sorted(need)}; resolution must supersede all active acceptances via supersedes_event_ids"
                        )

        elif t == "fact.proposal_disposed":
            field = str(p.get("field") or "").strip()
            disp = str(p.get("disposition") or "").strip().lower()
            if not field or not p.get("target_event_id"):
                errors.append(f"[INV-23.invalid_disposition] fact.proposal_disposed on '{sid}' requires 'field' and 'target_event_id'")
            if disp not in VALID_DISPOSITIONS:
                errors.append(f"[INV-23.invalid_disposition] disposition must be one of {sorted(VALID_DISPOSITIONS)}, got {disp!r}")

        elif t == "consumer.classified":
            cclass = str(p.get("consumer_class") or "").strip().lower()
            if cclass not in ("display_only", "judgement"):
                errors.append(f"[INV-23.invalid_consumer_class] consumer_class must be 'display_only' or 'judgement', got {cclass!r}")
            if cclass == "display_only":
                extra_top = sorted(set(p.keys()) - ALLOWED_CONSUMER_PAYLOAD_KEYS)
                defn = p.get("definition")
                if defn is not None and not isinstance(defn, dict):
                    errors.append(f"[INV-23.display_only_forbids_calculation] display_only consumer '{sid}' definition must be an object")
                extra_def = sorted(set(defn.keys()) - ALLOWED_DISPLAY_ONLY_DEF_KEYS) if isinstance(defn, dict) else []
                if extra_top or extra_def:
                    errors.append(
                        f"[INV-23.display_only_forbids_calculation] display_only consumer '{sid}' may only contain {sorted(ALLOWED_DISPLAY_ONLY_DEF_KEYS)} in definition (disallowed keys: {extra_top + extra_def})"
                    )
                # Determine current class (explicit or default -> judgement)
                from .governed_reads import resolve_consumer_class
                prev_class = resolve_consumer_class(sim, sid, consumer_kind=p.get("consumer_kind"))
                if prev_class == "judgement":
                    if role not in ("approver", "admin") or pt == "agent":
                        errors.append(
                            f"[INV-23.reclassification_requires_governance] reclassifying judgement consumer '{sid}' to display_only requires human approver/admin authority (got role={role!r}, principal_type={pt!r})"
                        )

        elif t == "view.issued":
            if role not in ("approver", "admin", "reviewer") or pt == "agent":
                errors.append(
                    f"[INV-23.issue_requires_authority] view.issued on '{sid}' requires human approver/admin/reviewer authority"
                )

        elif t == "governed_reads.migrated":
            if not _is_v3(sim):
                errors.append("[INV-23.v3_store_required] governed_reads.migrated applies only to v3 stores")
            if role not in ("approver", "admin", "system") or pt == "agent":
                errors.append(f"[INV-23.migration_requires_authority] governed_reads.migrated requires human admin/approver authority, got role={role!r}, principal_type={pt!r}")

        if not errors:
            apply_governed_reads_event(sim, ev)
    return errors



def plan_governed_reads_migration(st):
    from .governed_reads_migrate import plan_governed_reads_migration as _plan
    return _plan(st)
