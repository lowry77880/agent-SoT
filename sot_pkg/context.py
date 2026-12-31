"""Token-budgeted agent context packing (`sot.py context-pack <subject> --budget <tokens>`).

Walks the provenance lineage graph around one subject and deterministically packs the
highest-signal subgraph (subject record, active leases, open issues, nearby entities /
requirements / active bindings / input sets, recent subject events) into an exact token
budget. Each item degrades full -> summary -> stub before being dropped, and the output
carries truncation metadata plus head_event/log_head so agents can cache against the log.
Token estimate is deterministic: ceil(utf-8 bytes of compact JSON / 4). Read-only, stdlib only.
"""
import json
import math

from .core import SotError, cached_state, ensure_events, list_leases, open_issues, state_head
from .lineage import lineage, lineage_impact
from .provenance import compact_provenance_tags

__all__ = ["context_pack", "estimate_tokens"]

_KIND_RANK = {"requirement": 0, "binding": 1, "input_set": 3, "view": 4, "issue": 5}


def estimate_tokens(obj):
    """Deterministic token estimate: ceil(compact UTF-8 JSON bytes / 4)."""
    s = obj if isinstance(obj, str) else json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return math.ceil(len(s.encode("utf-8")) / 4)


def _scalars_with_truncated(d, limit=None):
    if not isinstance(d, dict):
        return (d if isinstance(d, (int, float, str, bool)) or d is None else None), []
    out = {}
    truncated = []
    from .quantities import format_quantity, is_quantity
    from .stages import format_stage_compact, is_stage_envelope
    for k in sorted(d):
        v = d[k]
        if is_stage_envelope(v) and (limit is None or len(out) < limit):
            out[k] = format_stage_compact(v)
            continue
        if is_quantity(v) and (limit is None or len(out) < limit):
            out[k] = format_quantity(v)
            continue
        is_scalar = isinstance(v, (int, float, bool)) or v is None or (isinstance(v, str) and len(v) <= 120)
        if is_scalar and (limit is None or len(out) < limit):
            out[k] = v
        else:
            truncated.append(k)
    return out, truncated


def _scalars(d, limit=12):
    out, _ = _scalars_with_truncated(d, limit=limit)
    return out


def _forms(st, nid, meta):
    """Return (full, summary, stub) renderings of one node."""
    stub = {"id": nid, "kind": meta.get("kind"), "status": meta.get("status")}
    if "distance" in meta:
        stub["d"] = meta["distance"]
    ents, binds, sets = st["entities"], st["bindings"], st["input_sets"]
    if nid in ents:
        e = ents[nid]
        base = dict(stub, title=e.get("title"), version=e.get("version"))
        ptags = compact_provenance_tags(e)
        full_rec = dict(base, data=e.get("data"), refs=e.get("refs") or [])
        if e.get("field_provenance"):
            full_rec["field_provenance"] = e["field_provenance"]
        if ptags:
            full_rec["provenance_tags"] = ptags
        from .stages import entity_stage_summaries
        _ss = entity_stage_summaries(e.get("data"))
        if _ss:
            full_rec["stages_summary"] = _ss
        summ_data, _trunc_fields = _scalars_with_truncated(e.get("data"))
        summ_rec = dict(base, data=summ_data)
        if ptags:
            summ_rec["provenance_tags"] = ptags
        from .governed_reads_envelope import attach_governed_envelope
        full_rec = attach_governed_envelope(st, nid, full_rec)
        summ_rec = attach_governed_envelope(st, nid, summ_rec)
        stub_rec = dict(stub)
        if ptags:
            stub_rec["provenance_tags"] = ptags
        return full_rec, summ_rec, stub_rec
    if nid in binds:
        b = binds[nid]
        try:
            from .calcs_dag import binding_state
            fr = binding_state(st, b).get("freshness")
        except Exception:
            fr = None
        res = b.get("result") or {}
        outs = res.get("outputs", res) if isinstance(res, dict) else res
        base = dict(stub, input_set=b.get("input_set"), engine=(b.get("engine") or {}).get("name"),
                    freshness=fr, input_hash=(b.get("input_hash") or "")[:12])
        return dict(base, outputs=outs), dict(base, outputs=_scalars(outs)), stub
    if nid in sets:
        s = sets[nid]
        base = dict(stub, title=s.get("title"), extends=s.get("extends"))
        return dict(base, overrides=s.get("overrides") or {}), base, stub
    return stub, stub, stub


def context_pack(subject, budget=2000, depth=2, max_events=8, st=None, since=None, role=None, read_mode=None):
    """Pack the provenance-linked subgraph around subject into <= budget estimated tokens.

    since=<evt|hash|last-checkpoint> makes the pack incremental: only lineage nodes, issues and subject
    events changed after the base are packed (the subject record degrades to a stub when unchanged),
    plus live leases; a 'since' block lists changed ids so a cached full pack can be patched cheaply.
    """
    budget = int(budget)
    if budget < 64:
        raise SotError("context-pack --budget must be >= 64 tokens")
    st = st or cached_state()
    from .governed_reads import resolve_store_state_for_mode
    st = resolve_store_state_for_mode(st, read_mode=read_mode)
    _redacted_nodes = 0
    _redacted_fields = 0
    if role:
        from .acl import assert_subject_readable, scoped_state
        assert_subject_readable(st, subject, role=role)
        st, _smeta = scoped_state(st, role=role)
        _redacted_nodes = _smeta["redacted_nodes"]
        _redacted_fields = _smeta["redacted_fields"]
    if str(st.get("_read_mode") or "").startswith("baseline:") and subject not in (st.get("entities") or {}) and subject not in (st.get("bindings") or {}) and subject not in (st.get("views") or {}):
        from .governed_reads_envelope import absent_from_baseline_record
        _bid = str(st["_read_mode"])[len("baseline:"):]
        _head_ev, _log_head = state_head(st)[:2]
        return {"op": "context-pack", "subject": subject, "budget_tokens": budget, "head_event": _head_ev, "log_head": _log_head, "read_mode": st["_read_mode"], "exists_in_baseline": False, "status": "absent_from_baseline", "subject_record": absent_from_baseline_record(subject, _bid), "leases": [], "open_issues": [], "nodes": [], "events": [], "truncation": {}}
    g = lineage(subject, depth=depth, direction="both", include_events=False, st=st)
    head_event, log_head = state_head(st)[:2]
    node_ids = set(g["nodes"])
    impact, changed, base_seq = None, None, None
    if since is not None:
        events_all = ensure_events(st)
        impact = lineage_impact(g, events_all, since)
        changed = {n["id"] for n in impact["changed_nodes"]}
        base_seq = len(events_all) - impact["events_scanned"]
    cands = []  # (priority tuple, section, forms)
    sf = _forms(st, subject, g["subject_info"])
    if changed is not None and subject not in changed:
        sf = (sf[2], sf[2], sf[2])
    neighbor_ids = set()
    for nid, meta in g["nodes"].items():
        if nid == subject or meta.get("kind") == "issue" or (changed is not None and nid not in changed):
            continue
        neighbor_ids.add(nid)
        cands.append(((2, meta.get("distance", 9), _KIND_RANK.get(meta.get("kind"), 2), nid), "nodes", _forms(st, nid, meta)))
    lease_scope = {subject} | neighbor_ids
    leases, _ = list_leases()
    for ls in sorted(leases, key=lambda x: x.get("subject", "")):
        if ls.get("subject") in lease_scope:
            item = {k: ls.get(k) for k in ("subject", "holder", "role", "purpose", "expires_at")}
            cands.append(((1, 0, ls["subject"]), "leases", (item, item, {"subject": ls["subject"], "holder": ls.get("holder")})))
    for i in sorted(open_issues(st), key=lambda x: x["id"]):
        aff = set(i.get("affects") or [])
        if (i["id"] in node_ids or aff & node_ids) and (changed is None or i["id"] in changed or aff & changed):
            full = {k: i.get(k) for k in ("id", "severity", "status", "affects", "summary")}
            summ = dict(full, summary=(i.get("summary") or "")[:160])
            cands.append(((1, 1, i["id"]), "open_issues", (full, summ, {"id": i["id"], "severity": i.get("severity")})))
    ev_subjects = {subject} if changed is None else ({subject} | changed)
    evs = [e for e in (ensure_events(st) if base_seq is None else ensure_events(st)[base_seq:])
           if e.get("subject") in ev_subjects][-max_events:][::-1]
    for n, e in enumerate(evs):
        full = {k: e.get(k) for k in ("event_id", "type", "subject", "role", "actor", "timestamp", "status", "rationale")}
        summ = {k: full[k] for k in ("event_id", "type", "subject", "role", "status")}
        cands.append(((3, n, e["event_id"]), "events", (full, summ, {"event_id": e["event_id"], "subject": e.get("subject")})))
    cands.sort(key=lambda c: c[0])

    out = {"op": "context-pack", "subject": subject, "budget_tokens": budget, "head_event": head_event,
           "log_head": log_head, "token_estimator": "ceil(utf8_json_bytes/4)", "subject_record": None,
           "leases": [], "open_issues": [], "nodes": [], "events": [], "truncation": {}}
    if st.get("_read_mode"):
        out["read_mode"] = st["_read_mode"]
    if role:
        out["role_scope"] = {"role": role, "redacted_nodes": _redacted_nodes, "redacted_fields": _redacted_fields}
    if impact is not None:
        out["since"] = {"since": since, "base_event": impact["base_event"], "events_scanned": impact["events_scanned"],
                        "subject_changed": impact["subject_changed"], "changed": sorted(changed),
                        "unchanged_count": len(node_ids) - len(changed)}
    reserve = 200  # truncation metadata envelope (dropped ids capped at 10)
    used = estimate_tokens(out) + reserve
    # Subject: full if it fits in half the budget, else summary, else stub.
    form_name = None
    for name, f in zip(("full", "summary", "stub"), sf):
        if used + estimate_tokens(f) <= (budget if name == "stub" else used + (budget - used) // 2):
            out["subject_record"], form_name = f, name
            break
    if form_name is None:
        raise SotError(f"context-pack: budget {budget} too small for subject stub")
    if changed is not None and subject not in changed:
        form_name = "unchanged_stub"
    if isinstance(out.get("subject_record"), dict) and subject in st.get("entities", {}):
        from .governance import subject_change_control
        scc = subject_change_control(st, subject)
        sr = dict(out["subject_record"])
        sr["under_change_control"] = scc["under_change_control"]
        if scc["baselines"]:
            sr["baselines"] = scc["baselines"]
        out["subject_record"] = sr
    used += estimate_tokens(out["subject_record"])
    # Breadth first: stub every candidate in priority order, then upgrade to summary, then full.
    level = [None] * len(cands)  # index into forms: 2 stub, 1 summary, 0 full
    cost = [[estimate_tokens(f) + 1 for f in c[2]] for c in cands]
    for target in (2, 1, 0):
        for i in range(len(cands)):
            if target == 2:
                if used + cost[i][2] <= budget:
                    level[i], used = 2, used + cost[i][2]
            elif level[i] is not None and level[i] > target:
                delta = cost[i][target] - cost[i][level[i]]
                if used + delta <= budget:
                    level[i], used = target, used + delta
    names = ("full", "summary", "stub")
    counts = {"full": 0, "summary": 0, "stub": 0}
    dropped = []
    for i, (_prio, section, forms) in enumerate(cands):
        if level[i] is None:
            dropped.append(forms[2].get("id") or forms[2].get("event_id") or forms[2].get("subject"))
            continue
        out[section].append(forms[level[i]])
        counts[names[level[i]]] += 1
    # Scope active leases strictly to subject + actually returned neighborhood nodes
    returned_scope = {subject} | {n.get("id") for n in out["nodes"] if isinstance(n, dict) and n.get("id")}
    if out["leases"]:
        kept_leases = [ls for ls in out["leases"] if ls.get("subject") in returned_scope]
        pruned_n = len(out["leases"]) - len(kept_leases)
        if pruned_n:
            out["leases"] = kept_leases
            counts["full"] = max(0, counts["full"] - pruned_n)
    if form_name == "unchanged_stub":
        counts["stub"] += 1
        if isinstance(out.get("subject_record"), dict):
            out["subject_record"] = {k: v for k, v in out["subject_record"].items() if k != "truncated_fields"}
    subj_trunc = []
    if form_name != "unchanged_stub" and subject in st["entities"] and isinstance(st["entities"][subject].get("data"), dict):
        orig_keys = set(st["entities"][subject]["data"].keys())
        shown_data = out["subject_record"].get("data") if isinstance(out.get("subject_record"), dict) else None
        shown_keys = set(shown_data.keys()) if isinstance(shown_data, dict) else set()
        subj_trunc = sorted(orig_keys - shown_keys)
    from .acl import build_truncation_envelope, is_v2_store
    _is_trunc = bool(dropped) or bool(subj_trunc) or counts["summary"] + counts["stub"] > 0 or form_name != "full"
    _trunc_obj = {
        "candidates": len(cands), "included": len(cands) - len(dropped), "subject_form": form_name,
        "forms": counts, "dropped_count": len(dropped), "dropped": dropped[:10],
        "truncated": _is_trunc,
    }
    if dropped or is_v2_store(st):
        _omitted = f"{len(dropped)} dropped" if dropped else (f"{len(subj_trunc)} fields omitted" if subj_trunc else None)
        _trunc_obj.update(build_truncation_envelope(
            returned_count=len(cands) - len(dropped),
            total_count=len(cands),
            next_cursor=f"offset:{len(cands) - len(dropped)}" if dropped else None,
            omitted_summary=_omitted,
            truncated=_is_trunc,
        ))
    out["truncation"] = _trunc_obj
    if subj_trunc:
        out["truncated_fields"] = subj_trunc
    out["estimated_tokens"] = estimate_tokens(out)
    for section in ("events", "nodes", "open_issues", "leases"):  # safety net if the reserve was exceeded
        while out[section] and out["estimated_tokens"] > budget:
            out[section].pop()
            tr = out["truncation"]
            tr["dropped_count"] += 1
            tr["included"] -= 1
            tr["truncated"] = True
            if "returned_count" in tr:
                tr["returned_count"] = tr["included"]
                tr["omitted_summary"] = f"{tr['dropped_count']} dropped"
            out["estimated_tokens"] = estimate_tokens(out)
    while out["estimated_tokens"] > budget and out["truncation"].get("dropped"):
        out["truncation"]["dropped"].pop()
        out["estimated_tokens"] = estimate_tokens(out)
    return out
