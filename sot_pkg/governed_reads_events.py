"""Governed Reads (v3 §3.12, INV-23): replay state, commit-gate validation, and opt-in migration."""
import copy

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
        if isinstance(bs, dict) and bs.get("state") == "frozen":
            _record_baseline_acceptances(gr, st, sid, bs, ev)
    elif t in ("calc.bound", "calc.run_recorded"):
        b = (st.get("bindings") or {}).get(sid)
        if isinstance(b, dict):
            if p.get("read_mode"):
                b["read_mode"] = p["read_mode"]
            if p.get("provisional") or p.get("read_mode") == "head":
                b["provisional"] = True
            b["last_seq"] = ev.get("seq") or b.get("last_seq") or 0
    elif t == "review.issued":
        # Pin governing values for the issued deliverable/view
        _pin_issued_revision(gr, st, sid, p.get("revision") or p.get("milestone") or ev.get("event_id"), ev, p)
    elif t in GOVERNED_READ_EVENT_TYPES:
        apply_governed_reads_event(st, ev)


def _record_baseline_acceptances(gr, st, baseline_id, bs, ev):
    ents = st.get("entities") or {}
    for eid, ent in sorted(ents.items()):
        d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
        for fk, fv in sorted(d.items()):
            if fk in SKIP_HISTORY_FIELDS:
                continue
            hist = (gr["field_history"].get(eid) or {}).get(fk) or []
            latest = hist[-1] if hist else None
            val, unit = _extract_val_unit(fv)
            acc_list = gr["acceptances"].setdefault(eid, {}).setdefault(fk, [])
            acc_list.append({
                "event_id": ev.get("event_id"),
                "seq": ev.get("seq"),
                "target_event_id": latest["event_id"] if latest else None,
                "entity_version": ent.get("version", 1),
                "stage": latest["stage"] if latest else "design",
                "operating_case": latest["operating_case"] if latest else "normal",
                "value": copy.deepcopy(val),
                "unit": unit,
                "raw": copy.deepcopy(fv),
                "actor": ev.get("actor"),
                "role": ev.get("role"),
                "approved_at": ev.get("ts"),
                "kind": "baseline",
                "baseline_id": baseline_id,
                "supersedes_event_id": None,
                "supersedes_event_ids": [a.get("event_id") for a in active_acceptances_for(gr, eid, fk) if a.get("event_id")],
            })


def _pin_issued_revision(gr, st, view_id, revision_label, ev, payload):
    from .governed_reads import resolve_field
    pinned = {}
    items = payload.get("items")
    if isinstance(items, dict):
        for ik, spec in sorted(items.items()):
            if isinstance(spec, dict) and spec.get("entity") and spec.get("field"):
                res = resolve_field(st, spec["entity"], spec["field"], read_mode="governing")
                pinned[ik] = {
                    "entity": spec["entity"],
                    "field": spec["field"],
                    "value": copy.deepcopy(res.get("value")),
                    "unit": res.get("unit"),
                    "fact_version": copy.deepcopy(res.get("fact_version")),
                    "governing_source": copy.deepcopy(res.get("governing_source")),
                }
    # Also pin any display_only consumers bound to this view_id
    for cid, cmeta in sorted((gr.get("consumers") or {}).items()):
        if cmeta.get("consumer_class") != "display_only":
            continue
        if cid == view_id or cid.startswith(view_id + ":"):
            fr = cmeta.get("fact_ref")
            if isinstance(fr, dict) and fr.get("entity") and fr.get("field"):
                ik = cmeta.get("item_key") or cid
                if ik not in pinned:
                    res = resolve_field(st, fr["entity"], fr["field"], read_mode="governing")
                    pinned[ik] = {
                        "entity": fr["entity"],
                        "field": fr["field"],
                        "value": copy.deepcopy(res.get("value")),
                        "unit": res.get("unit"),
                        "fact_version": copy.deepcopy(res.get("fact_version")),
                        "governing_source": copy.deepcopy(res.get("governing_source")),
                    }
    # Also pin all current governing values of entities referenced by the view if view exists in st["views"]
    vrec = (st.get("views") or {}).get(view_id)
    if isinstance(vrec, dict):
        for eid in (vrec.get("select") or []):
            ent = (st.get("entities") or {}).get(eid)
            if not isinstance(ent, dict):
                continue
            for fk in sorted((ent.get("data") or {}).keys()):
                if fk in SKIP_HISTORY_FIELDS:
                    continue
                ik = f"{eid}.{fk}"
                if ik not in pinned:
                    res = resolve_field(st, eid, fk, read_mode="governing")
                    pinned[ik] = {
                        "entity": eid,
                        "field": fk,
                        "value": copy.deepcopy(res.get("value")),
                        "unit": res.get("unit"),
                        "fact_version": copy.deepcopy(res.get("fact_version")),
                        "governing_source": copy.deepcopy(res.get("governing_source")),
                    }
    # If caller passed explicit entities list
    for eid in (payload.get("entities") or []):
        ent = (st.get("entities") or {}).get(eid)
        if not isinstance(ent, dict):
            continue
        for fk in sorted((ent.get("data") or {}).keys()):
            if fk in SKIP_HISTORY_FIELDS:
                continue
            ik = f"{eid}.{fk}"
            if ik not in pinned:
                res = resolve_field(st, eid, fk, read_mode="governing")
                pinned[ik] = {
                    "entity": eid,
                    "field": fk,
                    "value": copy.deepcopy(res.get("value")),
                    "unit": res.get("unit"),
                    "fact_version": copy.deepcopy(res.get("fact_version")),
                    "governing_source": copy.deepcopy(res.get("governing_source")),
                }
    gr["issued_revisions"].setdefault(view_id, []).append({
        "revision": str(revision_label or ev.get("event_id")),
        "event_id": ev.get("event_id"),
        "seq": ev.get("seq"),
        "baseline_id": payload.get("baseline_id"),
        "actor": ev.get("actor"),
        "issued_at": ev.get("ts"),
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
        if eff_sup is None and not eff_sups and p.get("base_version") is not None:
            cur_act = active_acceptances_for(gr, sid, field, stage=stage, op_case=op_case)
            if len(cur_act) == 1 and cur_act[0].get("entity_version") == p.get("base_version"):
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


def _has_frozen_handover(st):
    for bs in (st.get("baselines") or {}).values():
        if isinstance(bs, dict) and bs.get("freeze_kind") == "handover_freeze" and bs.get("state") == "frozen":
            return True
    return False


def _is_approved_change_order(st, co_ref):
    if not co_ref:
        return False
    ent = (st.get("entities") or {}).get(str(co_ref))
    if not isinstance(ent, dict):
        return False
    d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
    return ent.get("kind") in ("change_order", "change_request") and str(d.get("state") or ent.get("status") or "").lower() in ("approved", "verified", "closed")


def validate_governed_reads_events(base_st, events):
    """Commit-gate validator for governed reads events (INV-23)."""
    errors = []
    if not any(ev.get("type") in GOVERNED_READ_EVENT_TYPES for ev in events):
        return errors
    sim = copy.deepcopy(base_st)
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
            if role not in ("approver", "admin", "reviewer") or pt == "agent":
                errors.append(
                    f"[INV-23.acceptance_requires_authority] fact.accepted on '{sid}' requires human approver/admin/reviewer authority (got role={role!r}, principal_type={pt!r})"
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
                    matches_sup = (sup == cur.get("event_id")) or (isinstance(sups, list) and cur.get("event_id") in sups)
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
            if role not in ("approver", "admin", "system"):
                errors.append(f"[INV-23.migration_requires_authority] governed_reads.migrated requires admin/approver role, got {role!r}")

        if not errors:
            apply_governed_reads_event(sim, ev)
    return errors


def plan_governed_reads_migration(st):
    """Dry-run plan for opt-in migration on an existing v3 store.

    Infers acceptance ONLY from real version-pinned approval, acceptance, or signed baseline records.
    Never treats a value as accepted merely because it is current.
    Ambiguous unaccepted values are preserved and reported as migration_debt.
    """
    if not _is_v3(st):
        raise SotError("[INV-23.v3_store_required] governed-reads migrate applies only to v3 stores")
    gr = ensure_gr_state(st)
    inferred = []
    inferred_keys = set()

    all_evts = st.get("events")
    if not isinstance(all_evts, list):
        try:
            all_evts = load_events()
        except Exception:
            all_evts = []

    # 1. Signed / accepted immutable baselines
    for bid, bs in sorted((st.get("baselines") or {}).items()):
        if not isinstance(bs, dict):
            continue
        if bs.get("state") not in (None, "frozen") and bs.get("status") != "accepted":
            continue
        bseq = bs.get("seq") if bs.get("seq") is not None else bs.get("event_seq")
        if bseq is None:
            continue
        sub_evts = [e for e in all_evts if (e.get("seq") or 0) <= int(bseq)]
        bst = replay(sub_evts)
        for eid, ent in sorted((bst.get("entities") or {}).items()):
            d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
            for fk, fv in sorted(d.items()):
                if fk in SKIP_HISTORY_FIELDS:
                    continue
                val, unit = _extract_val_unit(fv)
                inferred.append({
                    "entity_id": eid,
                    "field": fk,
                    "value": copy.deepcopy(val),
                    "unit": unit,
                    "raw": copy.deepcopy(fv),
                    "entity_version": ent.get("version", 1),
                    "source_kind": "baseline",
                    "baseline_id": bid,
                    "source_event_id": bs.get("event_id"),
                    "approved_at": bs.get("frozen_at") or bs.get("ts"),
                })
                inferred_keys.add((eid, fk))

    # 2. Explicit version-pinned approvals / review.approved / requirement.agreed
    for ev in all_evts:
        et = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        if et in ("review.approved", "requirement.agreed", "approval.recorded"):
            # Only infer when tied to a specific entity in st["entities"]
            ent = (st.get("entities") or {}).get(sid)
            if not isinstance(ent, dict):
                continue
            target_ver = p.get("entity_version") or p.get("version") or ent.get("version")
            # Replay up to this approval event to capture exact version at approval time
            sub_evts = [e for e in all_evts if (e.get("seq") or 0) <= (ev.get("seq") or 0)]
            ast = replay(sub_evts)
            aent = (ast.get("entities") or {}).get(sid) or {}
            if not aent:
                continue
            for fk, fv in sorted((aent.get("data") or {}).items()):
                if fk in SKIP_HISTORY_FIELDS:
                    continue
                val, unit = _extract_val_unit(fv)
                inferred.append({
                    "entity_id": sid,
                    "field": fk,
                    "value": copy.deepcopy(val),
                    "unit": unit,
                    "raw": copy.deepcopy(fv),
                    "entity_version": aent.get("version", target_ver or 1),
                    "source_kind": et,
                    "source_event_id": ev.get("event_id"),
                    "approved_by": ev.get("actor"),
                    "approved_role": ev.get("role"),
                    "approved_at": ev.get("ts"),
                })
                inferred_keys.add((sid, fk))

    # 3. Any remaining current entity fields without a real acceptance/baseline become migration_debt
    debt = []
    for eid, ent in sorted((st.get("entities") or {}).items()):
        if ent.get("kind") in ("project", "document", "finding", "import_debt", "missing_input"):
            continue
        d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
        for fk, fv in sorted(d.items()):
            if fk in SKIP_HISTORY_FIELDS:
                continue
            has_existing_acc = bool((gr["acceptances"].get(eid) or {}).get(fk))
            if (eid, fk) not in inferred_keys and not has_existing_acc:
                hist = (gr["field_history"].get(eid) or {}).get(fk) or []
                debt.append({
                    "entity_id": eid,
                    "field": fk,
                    "latest_event_id": hist[-1]["event_id"] if hist else None,
                    "value": copy.deepcopy(_extract_val_unit(fv)[0]),
                    "reason": "no_version_pinned_acceptance_or_signed_baseline",
                })

    return {
        "inferred_acceptances": inferred,
        "migration_debt": debt,
        "summary": {
            "inferred_count": len(inferred),
            "migration_debt_count": len(debt),
        },
    }
