"""Single-point read ACL enforcement & explicit truncation envelope (v2.0-alpha.3).

Fixes M9 and F-03/F-14 structurally:
- scoped_state(st, role) enforces read-scope filtering ONCE at the core state/query boundary
  so CLI read/query/discover/delta/compare/view/context-pack/as-of and all MCP tools/resources
  inherit identical visibility rules and cannot leak restricted entities or fields.
- build_truncation_envelope() standardizes {truncated, returned_count, total_count,
  next_cursor, omitted_summary} across all truncated/paginated responses without silently
  stripping provenance.
"""
import copy

from .core import SotError, cached_state

__all__ = [
    "scoped_state",
    "cached_scoped_state",
    "assert_subject_readable",
    "build_truncation_envelope",
    "paginate_items",
    "is_v2_store",
]


def _policy_has_read_restrictions(policy):
    if not isinstance(policy, dict):
        return False
    if policy.get("read_scopes"):
        return True
    for r in policy.get("rules") or []:
        if str(r.get("effect", "allow")).lower() == "deny":
            return True
    return False


def _filter_entity_versions(policy, role, eid, ent):
    """Also apply filter_read_scope to every historical version snapshot on an entity."""
    from .governance import filter_read_scope
    versions = ent.get("versions")
    if not isinstance(versions, dict) or not versions:
        return ent
    new_vers = {}
    for vk, vsnap in versions.items():
        if not isinstance(vsnap, dict):
            new_vers[vk] = vsnap
            continue
        pseudo = {
            "id": eid,
            "kind": ent.get("kind", "entity"),
            "data": vsnap.get("data") if isinstance(vsnap.get("data"), dict) else {},
            "field_provenance": vsnap.get("field_provenance") if isinstance(vsnap.get("field_provenance"), dict) else {},
        }
        vis, filt, _ = filter_read_scope(policy, role, eid, pseudo)
        if not vis:
            continue
        vcopy = dict(vsnap)
        vcopy["data"] = filt.get("data", {})
        if "field_provenance" in vsnap:
            vcopy["field_provenance"] = filt.get("field_provenance", {})
        new_vers[vk] = vcopy
    out = dict(ent)
    out["versions"] = new_vers
    return out


def scoped_state(st, role=None, policy=None, mdoc=None):
    """Return (filtered_state, scope_meta) enforcing read ACLs across entities, issues, bindings & events.

    When role is None or policy has no read restrictions, returns (st, zero_meta) with zero overhead.
    """
    zero = {"role": role, "redacted_nodes": 0, "redacted_fields": 0, "redacted_events": 0}
    if not role or not isinstance(st, dict):
        return st, zero
    from .governance import filter_read_scope, load_authority_policy
    pol = policy if isinstance(policy, dict) else load_authority_policy(mdoc=mdoc, st=st)
    if not _policy_has_read_restrictions(pol):
        return st, zero

    orig_ents = st.get("entities") or {}
    scoped_ents = {}
    denied_ids = set()
    denied_fields_by_id = {}
    redacted_nodes = 0
    redacted_fields = 0

    for eid, ent in orig_ents.items():
        vis, fent, rfc = filter_read_scope(pol, role, eid, ent)
        if not vis:
            denied_ids.add(eid)
            redacted_nodes += 1
            continue
        if rfc > 0:
            orig_keys = set((ent.get("data") or {}).keys())
            kept_keys = set((fent.get("data") or {}).keys())
            denied_fields_by_id[eid] = orig_keys - kept_keys
            fent = _filter_entity_versions(pol, role, eid, fent)
        scoped_ents[eid] = fent
        redacted_fields += rfc

    # Filter issues referencing denied entities
    orig_issues = st.get("issues") or []
    scoped_issues = []
    for iss in orig_issues:
        aff = list(iss.get("affects") or [])
        if aff and all(a in denied_ids for a in aff):
            continue
        if any(a in denied_ids for a in aff):
            icopy = dict(iss)
            icopy["affects"] = [a for a in aff if a not in denied_ids]
            scoped_issues.append(icopy)
        else:
            scoped_issues.append(iss)

    # Filter bindings that read from denied entities/fields
    orig_bindings = st.get("bindings") or {}
    scoped_bindings = {}
    for bid, b in orig_bindings.items():
        inps = b.get("inputs") or []
        touches_denied = False
        for inp in inps:
            sel = inp.get("selector") if isinstance(inp, dict) else (inp if isinstance(inp, str) else "")
            if not isinstance(sel, str) or "." not in sel:
                continue
            parts = sel.split(".")
            # Check prefix matches against denied_ids and denied_fields_by_id
            for i in range(1, len(parts) + 1):
                cand_id = ".".join(parts[:i])
                if cand_id in denied_ids:
                    touches_denied = True
                    break
                if cand_id in denied_fields_by_id and i < len(parts):
                    fld = parts[i].split("@", 1)[0]
                    if fld in denied_fields_by_id[cand_id]:
                        touches_denied = True
                        break
            if touches_denied:
                break
        if touches_denied:
            bcopy = dict(b)
            bcopy["result"] = {"redacted": True, "reason": f"references restricted data for role '{role}'"}
            scoped_bindings[bid] = bcopy
        else:
            scoped_bindings[bid] = b

    # Filter/redact _events so delta, diff, context-pack, and as-of cannot leak restricted payloads
    redacted_events = 0
    orig_events = st.get("_events")
    scoped_events = None
    if isinstance(orig_events, list):
        scoped_events = []
        for ev in orig_events:
            sid = ev.get("subject")
            if sid in denied_ids:
                redacted_events += 1
                continue
            if sid in denied_fields_by_id and isinstance(ev.get("payload"), dict):
                dfields = denied_fields_by_id[sid]
                ecopy = copy.deepcopy(ev)
                pdata = ecopy["payload"].get("data")
                if isinstance(pdata, dict):
                    for dk in list(pdata.keys()):
                        if dk in dfields:
                            pdata.pop(dk, None)
                pfp = ecopy["payload"].get("field_provenance")
                if isinstance(pfp, dict):
                    for dk in list(pfp.keys()):
                        if dk in dfields:
                            pfp.pop(dk, None)
                scoped_events.append(ecopy)
            else:
                scoped_events.append(ev)

    orig_isets = st.get("input_sets") or {}
    scoped_isets = {}
    for isid, iset in orig_isets.items():
        ic = dict(iset)
        ovs = ic.get("overrides")
        if isinstance(ovs, dict) and any(k in denied_ids or k in denied_fields_by_id for k in ovs):
            new_ovs = {}
            for ok, ov in ovs.items():
                if ok in denied_ids:
                    continue
                if ok in denied_fields_by_id and isinstance(ov, dict):
                    df = denied_fields_by_id[ok]
                    new_ovs[ok] = {fk: fv for fk, fv in ov.items() if fk not in df}
                else:
                    new_ovs[ok] = ov
            ic["overrides"] = new_ovs
        mems = ic.get("members")
        if isinstance(mems, list) and any(m in denied_ids for m in mems):
            ic["members"] = [m for m in mems if m not in denied_ids]
        scoped_isets[isid] = ic

    # Verification results must not reveal evidence the reader cannot access.
    for eid, ent in list(scoped_ents.items()):
        if not ent.get("vv_results"):
            continue
        hidden_fields = eid in denied_fields_by_id and bool(
            {"verification", "verification_plan", "verification_method"} & denied_fields_by_id[eid]
        )
        results = {}
        for pid, rec in ent["vv_results"].items():
            pins = rec.get("pins") or {}
            touched = [k.split(":", 1)[1] for k in pins if k.startswith(("entity:", "calc:"))]
            if hidden_fields or any(x in denied_ids or x in denied_fields_by_id for x in touched):
                results = None
                break
            results[pid] = rec
        if results is None:
            ecopy = dict(ent)
            ecopy.pop("vv_results", None)
            ecopy["data"] = {k: v for k, v in (ent.get("data") or {}).items() if k != "verification"}
            scoped_ents[eid] = ecopy
            redacted_fields += 1

    out = dict(st)
    out["entities"] = scoped_ents
    out["input_sets"] = scoped_isets
    out["issues"] = scoped_issues
    out["bindings"] = scoped_bindings
    if scoped_events is not None:
        out["_events"] = scoped_events
    out["_acl_denied_subjects"] = denied_ids
    meta = {
        "role": role,
        "redacted_nodes": redacted_nodes,
        "redacted_fields": redacted_fields,
        "redacted_events": redacted_events,
    }
    return out, meta


def assert_subject_readable(st, subject, role=None, policy=None):
    """Raise SotError if subject exists in st and is denied to role."""
    if not role or not isinstance(st, dict):
        return
    if subject in (st.get("_acl_denied_subjects") or ()):
        raise SotError(f"role '{role}' is not authorized to read '{subject}'")
    ent = (st.get("entities") or {}).get(subject)
    if ent is None:
        return
    from .governance import filter_read_scope, load_authority_policy
    pol = policy if isinstance(policy, dict) else load_authority_policy(st=st)
    vis, _, _ = filter_read_scope(pol, role, subject, ent)
    if not vis:
        raise SotError(f"role '{role}' is not authorized to read '{subject}'")


def cached_scoped_state(role=None):
    """Load cached_state() and apply single-point read ACL for role."""
    st = cached_state()
    if not role:
        return st
    fst, _ = scoped_state(st, role=role)
    return fst


def build_truncation_envelope(returned_count, total_count, next_cursor=None, omitted_summary=None, truncated=None):
    """Build the canonical truncation envelope across CLI and MCP read responses."""
    is_trunc = bool(truncated) if truncated is not None else (int(returned_count) < int(total_count) or next_cursor is not None)
    return {
        "truncated": is_trunc,
        "returned_count": int(returned_count),
        "total_count": int(total_count),
        "next_cursor": next_cursor,
        "omitted_summary": omitted_summary,
    }


def paginate_items(items, limit=None, cursor=None, summarize_omitted=None):
    """Slice a list with deterministic offset cursor and return (page, truncation_envelope)."""
    total = len(items)
    offset = 0
    if cursor is not None:
        s = str(cursor).strip()
        if s.startswith("offset:"):
            s = s[len("offset:"):]
        try:
            offset = max(0, int(s))
        except ValueError:
            raise SotError(f"invalid pagination cursor '{cursor}' (expected 'offset:<int>')")
    if limit is None:
        page = items[offset:]
    else:
        lim = int(limit)
        if lim < 1:
            raise SotError("--limit must be >= 1")
        page = items[offset:offset + lim]
    next_off = offset + len(page)
    next_cursor = f"offset:{next_off}" if next_off < total else None
    omitted = items[next_off:]
    omitted_summary = None
    if omitted:
        if callable(summarize_omitted):
            omitted_summary = summarize_omitted(omitted)
        else:
            omitted_summary = f"{len(omitted)} additional item(s) omitted; pass cursor='{next_cursor}' to continue"
    env = build_truncation_envelope(
        returned_count=len(page),
        total_count=total,
        next_cursor=next_cursor,
        omitted_summary=omitted_summary,
        truncated=(next_cursor is not None or offset > 0),
    )
    return page, env


def is_v2_store(st, mdoc=None):
    """Return True iff the store has opted into v2 features (preserves v1 0-byte delta)."""
    if isinstance(mdoc, dict):
        sv = str(mdoc.get("schema_version") or "")
        if sv.startswith("2"):
            return True
    if not isinstance(st, dict):
        return False
    if st.get("policy") or st.get("units") or st.get("drift_events"):
        return True
    from .claims import is_absent_sentinel, is_candidate_envelope, is_field_with_candidates
    from .quantities import is_quantity
    from .stages import is_stage_envelope
    for ent in (st.get("entities") or {}).values():
        for v in (ent.get("data") or {}).values():
            if is_stage_envelope(v) or is_quantity(v) or is_candidate_envelope(v) or is_field_with_candidates(v) or is_absent_sentinel(v):
                return True
    return False
