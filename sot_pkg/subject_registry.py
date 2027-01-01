"""Single Subject Registry & Shared Evidence Parser (§3.13, INV-24). Stdlib-only."""
import json


def resolve_subject(st, subject_id):
    """Resolve any governed subject ID against state into {id, category, kind, record} or None."""
    if not isinstance(st, dict) or not isinstance(subject_id, str) or not subject_id.strip():
        return None
    sid = subject_id.strip()
    ent = (st.get("entities") or {}).get(sid)
    if isinstance(ent, dict):
        return {"id": sid, "category": "entity", "kind": ent.get("kind") or "entity", "record": ent}
    bnd = (st.get("bindings") or {}).get(sid)
    if isinstance(bnd, dict):
        return {"id": sid, "category": "binding", "kind": "calc_binding", "record": bnd}
    bl = (st.get("baselines") or {}).get(sid)
    if isinstance(bl, dict):
        return {"id": sid, "category": "baseline", "kind": "baseline", "record": bl}
    cs = st.get("v3_cases") or {}
    if sid in (cs.get("cases") or {}):
        return {"id": sid, "category": "operating_case", "kind": "operating_case", "record": cs["cases"][sid]}
    if sid in (cs.get("aliases") or {}):
        cid = cs["aliases"][sid]
        if cid in (cs.get("cases") or {}):
            return {"id": cid, "category": "operating_case", "kind": "operating_case", "record": cs["cases"][cid]}
    if sid in (cs.get("case_sets") or {}):
        return {"id": sid, "category": "case_set", "kind": "case_set", "record": cs["case_sets"][sid]}
    if sid.startswith("policy."):
        return {"id": sid, "category": "policy", "kind": "policy", "record": (st.get("policy") or {})}
    return None


def subject_allows(st, subject_id, operation):
    """Return (allowed: bool, resolved_or_none, reason_or_none) for verify|approve|accept|propose."""
    rec = resolve_subject(st, subject_id)
    if rec is None:
        return False, None, f"unknown subject '{subject_id}' for {operation}"
    cat = rec["category"]
    kind = rec["kind"]
    if operation == "verify":
        if (cat == "entity" and kind == "requirement") or cat == "binding":
            return True, rec, None
        return False, rec, f"vv.recorded subject '{subject_id}' must be an existing requirement or calc binding (got {kind})"
    if operation == "approve":
        if cat in ("entity", "binding", "baseline", "policy", "operating_case", "case_set"):
            return True, rec, None
        return False, rec, f"unknown subject '{subject_id}' for approval"
    if operation == "accept":
        if cat in ("entity", "binding", "operating_case", "case_set"):
            return True, rec, None
        return False, rec, f"cannot accept fact for unsupported subject '{subject_id}' ({kind})"
    if operation == "propose":
        return True, rec, None
    return False, rec, f"unknown subject operation '{operation}'"


def _one_evidence(item, default_kind="note"):
    if isinstance(item, dict):
        k = str(item.get("kind") or default_kind).strip() or default_kind
        r = str(item.get("ref") or "").strip()
        if not r:
            return None
        out = {"kind": k, "ref": r}
        for extra in ("sha256", "uri", "mime", "note", "section"):
            if item.get(extra) is not None:
                out[extra] = item[extra]
        return out
    s = str(item or "").strip()
    if not s:
        return None
    if s.startswith("[") or s.startswith("{"):
        try:
            parsed = json.loads(s)
            return parse_evidence_items(parsed, default_kind=default_kind)
        except Exception:
            pass
    if ":" in s and not s.startswith(("http://", "https://", "/")):
        k, r = s.split(":", 1)
        k, r = k.strip(), r.strip()
        if k and r and " " not in k:
            return {"kind": k, "ref": r}
    return {"kind": default_kind, "ref": s}


def parse_evidence_items(raw, default_kind="note"):
    """Unified evidence parser for CLI propose/bind-calc, governed-reads accept, calc-qual, and MCP tools.

    Accepts: list of {kind, ref} dicts, list of 'kind:ref' or plain strings, JSON array/object string,
    or a single 'kind:ref' / plain string. Always returns list[dict{kind, ref, ...}].
    """
    if raw is None:
        return []
    items = raw if isinstance(raw, (list, tuple)) else [raw]
    out = []
    for it in items:
        res = _one_evidence(it, default_kind=default_kind)
        if isinstance(res, list):
            out.extend(res)
        elif isinstance(res, dict):
            out.append(res)
    return out
