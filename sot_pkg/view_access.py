"""v3 Slice 2 non-engineering view access tracking and diff-since-viewed / milestone-to-milestone diff (stdlib only)."""
import copy
import json
import os

from . import core
from .core import SotError, compute_state_hash, load_events, now_iso, replay
from .pid_graph import entity_sheet_id, entity_tag, resolve_line_spec


def access_log_path(root_dir=None):
    base = root_dir or core.ROOT
    return os.path.join(base, "view_access.jsonl")


def mark_view_accessed(st, view_id, actor, root_dir=None, role=None):
    """Record a non-engineering access entry (view_id, actor, event_seq, state_hash) without touching events.jsonl."""
    if not str(view_id or "").strip():
        raise SotError("view_id is required for mark-viewed")
    if not str(actor or "").strip():
        raise SotError("--actor is required for mark-viewed")
    rec = {
        "view_id": str(view_id).strip(),
        "actor": str(actor).strip(),
        "event_seq": int(st.get("head_seq", st.get("event_count", 0))),
        "state_hash": compute_state_hash(st),
        "viewed_at": now_iso(),
    }
    from .policy_actions import enforce_auxiliary_policy
    enforce_auxiliary_policy(st, "view.accessed", role=role, actor=actor, subject=str(view_id).strip())
    path = access_log_path(root_dir)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n")
    return rec


def list_access_records(view_id=None, actor=None, root_dir=None):
    """Read access records from view_access.jsonl filtered by optional view_id and actor."""
    path = access_log_path(root_dir)
    if not os.path.isfile(path):
        return []
    out = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            try:
                rec = json.loads(s)
            except json.JSONDecodeError:
                continue
            if view_id is not None and rec.get("view_id") != view_id:
                continue
            if actor is not None and rec.get("actor") != actor:
                continue
            out.append(rec)
    return out


def last_viewed_record(view_id, actor, root_dir=None):
    recs = list_access_records(view_id=view_id, actor=actor, root_dir=root_dir)
    return recs[-1] if recs else None


def _resolve_milestone_seq(st, label):
    """Resolve a milestone label or baseline ID to (event_seq, state_hash, label)."""
    ms = (st.get("v3_milestones") or {}).get(label)
    if ms:
        return int(ms["event_seq"]), ms.get("state_hash"), label
    bl = (st.get("baselines") or {}).get(label)
    if bl:
        return int(bl.get("seq", 0)), bl.get("state_hash"), label
    raise SotError(f"unknown milestone or baseline '{label}'")


def _view_scope_ids(st_before, st_after, view_id):
    """Return (direct_object_ids, referenced_line_spec_ids) belonging to view_id (sheet_id or global view)."""
    direct = set()
    spec_refs = set()
    for state in (st_before, st_after):
        ents = state.get("entities") or {}
        for eid, ent in ents.items():
            if entity_sheet_id(ent) == view_id:
                direct.add(eid)
                if ent.get("kind") == "process_line":
                    sid, _ = resolve_line_spec(state, ent)
                    if sid:
                        spec_refs.add(sid)
    return direct, spec_refs


def _diff_dicts(old_d, new_d, prefix=""):
    """Return list of (field_path, old_val, new_val) differences between two dicts."""
    diffs = []
    keys = sorted(set((old_d or {}).keys()) | set((new_d or {}).keys()))
    for k in keys:
        ov = (old_d or {}).get(k)
        nv = (new_d or {}).get(k)
        if ov == nv:
            continue
        fp = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(ov, dict) and isinstance(nv, dict) and "$fact_ref" not in ov and "$fact_ref" not in nv:
            diffs.extend(_diff_dicts(ov, nv, prefix=fp))
        else:
            diffs.append((fp, copy.deepcopy(ov), copy.deepcopy(nv)))
    return diffs


def diff_since_viewed(st, view_id, actor=None, from_milestone=None, to_milestone=None, root_dir=None):
    """Compute field-level changes to view_id since actor last viewed it, or between two milestone labels."""
    events = load_events()
    head_seq = len(events)

    if from_milestone:
        from_seq, from_hash, from_label = _resolve_milestone_seq(st, from_milestone)
        if to_milestone:
            to_seq, to_hash, to_label = _resolve_milestone_seq(st, to_milestone)
        else:
            to_seq, to_hash, to_label = head_seq, compute_state_hash(st), "@head"
        mode = "milestone_diff"
    else:
        if not actor:
            raise SotError("either --actor or --from-milestone is required for diff-since-viewed")
        rec = last_viewed_record(view_id, actor, root_dir=root_dir)
        if rec:
            from_seq = int(rec["event_seq"])
            from_hash = rec.get("state_hash")
            from_label = f"viewed:{actor}@seq:{from_seq}"
        else:
            from_seq = 0
            from_hash = None
            from_label = f"never_viewed:{actor}"
        to_seq, to_hash, to_label = head_seq, compute_state_hash(st), "@head"
        mode = "since_viewed"

    if to_seq < from_seq:
        raise SotError(f"to_seq ({to_seq}) is earlier than from_seq ({from_seq})")

    st_from = replay(events[:from_seq])
    st_to = replay(events[:to_seq])
    direct_ids, spec_ids = _view_scope_ids(st_from, st_to, view_id)
    is_sheet_scoped = bool(
        direct_ids
        or view_id in (st_from.get("v3_layout_hints") or {})
        or view_id in (st_to.get("v3_layout_hints") or {})
    )

    changes = []
    cur_events = list(events[:from_seq])
    cur_st = st_from

    for seq in range(from_seq + 1, to_seq + 1):
        ev = events[seq - 1]
        cur_events.append(ev)
        next_st = replay(cur_events)

        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        cause = p.get("change_request_ref") or ev.get("change_request_ref") or ev.get("rationale") or t
        base_meta = {
            "event_id": ev.get("event_id"),
            "event_type": t,
            "seq": seq,
            "author": ev.get("actor"),
            "role": ev.get("role"),
            "timestamp": ev.get("timestamp"),
            "rationale": ev.get("rationale") or "",
            "cause": str(cause),
        }

        if t == "entity.created":
            if not is_sheet_scoped or sid in direct_ids or sid in spec_ids:
                ent = (next_st.get("entities") or {}).get(sid) or {}
                changes.append({
                    **base_meta,
                    "object_id": sid,
                    "object_tag": entity_tag(ent) or sid,
                    "change_kind": "topology_added",
                    "field": "*",
                    "old": None,
                    "new": copy.deepcopy(ent.get("data") or {}),
                })

        elif t == "entity.revised":
            in_direct = (not is_sheet_scoped) or (sid in direct_ids)
            in_spec = sid in spec_ids
            if in_direct or in_spec:
                old_ent = (cur_st.get("entities") or {}).get(sid) or {}
                new_ent = (next_st.get("entities") or {}).get(sid) or {}
                ckind = "line_spec_propagated" if (in_spec and not in_direct) else "attribute_edit"
                for fp, ov, nv in _diff_dicts(old_ent.get("data") or {}, new_ent.get("data") or {}):
                    changes.append({
                        **base_meta,
                        "object_id": sid,
                        "object_tag": entity_tag(new_ent) or entity_tag(old_ent) or sid,
                        "change_kind": ckind,
                        "field": fp,
                        "old": ov,
                        "new": nv,
                    })
                if old_ent.get("title") != new_ent.get("title"):
                    changes.append({
                        **base_meta,
                        "object_id": sid,
                        "object_tag": entity_tag(new_ent) or sid,
                        "change_kind": ckind,
                        "field": "title",
                        "old": old_ent.get("title"),
                        "new": new_ent.get("title"),
                    })

        elif t == "pid.removed":
            old_ent = (cur_st.get("entities") or {}).get(sid) or {}
            if not is_sheet_scoped or sid in direct_ids or sid in spec_ids or entity_sheet_id(old_ent) == view_id:
                changes.append({
                    **base_meta,
                    "object_id": sid,
                    "object_tag": entity_tag(old_ent) or sid,
                    "change_kind": "object_removed",
                    "field": "deleted",
                    "old": False,
                    "new": True,
                    "reason": p.get("reason") or ev.get("rationale") or "",
                })

        elif t in ("connectivity.linked", "connectivity.unlinked"):
            fo = p.get("from_object")
            to = p.get("to_object")
            if not is_sheet_scoped or fo in direct_ids or to in direct_ids:
                cid = str(p.get("conn_id") or sid)
                old_c = (cur_st.get("v3_connections") or {}).get(cid)
                new_c = (next_st.get("v3_connections") or {}).get(cid)
                changes.append({
                    **base_meta,
                    "object_id": cid,
                    "object_tag": cid,
                    "change_kind": "connectivity_change",
                    "field": "connection",
                    "old": copy.deepcopy(old_c),
                    "new": copy.deepcopy(new_c),
                })

        elif t == "layout.updated":
            if p.get("sheet_id") == view_id or not is_sheet_scoped:
                old_lay = (cur_st.get("v3_layout_hints") or {}).get(p.get("sheet_id")) or {}
                new_lay = (next_st.get("v3_layout_hints") or {}).get(p.get("sheet_id")) or {}
                for oid in sorted((p.get("objects") or {}).keys()):
                    ov = (old_lay.get("objects") or {}).get(oid)
                    nv = (new_lay.get("objects") or {}).get(oid)
                    if ov != nv:
                        ent = (next_st.get("entities") or {}).get(oid) or {}
                        changes.append({
                            **base_meta,
                            "object_id": oid,
                            "object_tag": entity_tag(ent) or oid,
                            "change_kind": "layout_change",
                            "field": "layout_hint",
                            "old": copy.deepcopy(ov),
                            "new": copy.deepcopy(nv),
                        })
                for lid in sorted((p.get("routes") or {}).keys()):
                    ov = (old_lay.get("routes") or {}).get(lid)
                    nv = (new_lay.get("routes") or {}).get(lid)
                    if ov != nv:
                        ent = (next_st.get("entities") or {}).get(lid) or {}
                        changes.append({
                            **base_meta,
                            "object_id": lid,
                            "object_tag": entity_tag(ent) or lid,
                            "change_kind": "layout_change",
                            "field": "layout_route",
                            "old": copy.deepcopy(ov),
                            "new": copy.deepcopy(nv),
                        })

        cur_st = next_st

    by_object = {}
    by_change_kind = {}
    by_cause = {}
    for ch in changes:
        by_object.setdefault(ch["object_id"], []).append(ch)
        by_change_kind.setdefault(ch["change_kind"], []).append(ch)
        by_cause.setdefault(ch["cause"], []).append(ch)

    return {
        "view_id": view_id,
        "mode": mode,
        "actor": actor,
        "from_seq": from_seq,
        "to_seq": to_seq,
        "from_label": from_label,
        "to_label": to_label,
        "from_state_hash": from_hash,
        "to_state_hash": to_hash,
        "change_count": len(changes),
        "changes": changes,
        "by_object": by_object,
        "by_change_kind": by_change_kind,
        "by_cause": by_cause,
    }
