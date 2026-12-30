"""Candidate-only revision helpers for P4-1 (non-governing intake) & P4-4 (ergonomics).

Pure Python stdlib. Keeps governance.py, cli_write.py, and provenance.py under line caps.
"""

import copy

from .claims import (
    is_candidate_envelope,
    is_field_with_candidates,
    make_candidate_entry,
)
from .stages import is_stage_envelope


def _strict_eq(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a.keys()) != set(b.keys()):
            return False
        return all(_strict_eq(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_strict_eq(x, y) for x, y in zip(a, b))
    return a == b


def _cand_matches_prev(cand, prev_cand):
    if _strict_eq(cand, prev_cand):
        return True
    if not (isinstance(cand, dict) and isinstance(prev_cand, dict)):
        return False
    # merge_candidate_into_field adds default candidate_id="cand-1" when absent
    if "candidate_id" not in prev_cand and cand.get("candidate_id") == "cand-1":
        trimmed = {k: v for k, v in cand.items() if k != "candidate_id"}
        return _strict_eq(trimmed, prev_cand)
    return False


def is_candidate_only_field_update(prev_val, new_val):
    """Return True iff new_val only attaches candidate evidence without mutating any governing value."""
    if new_val is None:
        return False
    # Raw candidate envelope: core.apply_event always merges via merge_candidate_into_field
    if is_candidate_envelope(new_val):
        return True

    if is_field_with_candidates(new_val):
        if not (set(new_val.keys()) <= {"governing_value", "candidates"}):
            return False
        new_cands = new_val.get("candidates")
        if not isinstance(new_cands, list) or not new_cands:
            return False
        if not all(is_candidate_envelope(c) for c in new_cands):
            return False
        if prev_val is None:
            return new_val.get("governing_value") is None
        if is_field_with_candidates(prev_val):
            if not _strict_eq(new_val.get("governing_value"), prev_val.get("governing_value")):
                return False
            old_cands = prev_val.get("candidates") or []
            return len(new_cands) >= len(old_cands) and _strict_eq(new_cands[:len(old_cands)], old_cands)
        if is_candidate_envelope(prev_val):
            return (
                new_val.get("governing_value") is None
                and len(new_cands) >= 2
                and _cand_matches_prev(new_cands[0], prev_val)
            )
        if is_stage_envelope(prev_val):
            return False
        return _strict_eq(new_val.get("governing_value"), prev_val)

    if is_stage_envelope(new_val) and is_stage_envelope(prev_val):
        if not _strict_eq(new_val.get("governing"), prev_val.get("governing")):
            return False
        if not _strict_eq(new_val.get("stages"), prev_val.get("stages")):
            return False
        extra_new = {k: v for k, v in new_val.items() if k not in ("governing", "stages", "candidates")}
        extra_prev = {k: v for k, v in prev_val.items() if k not in ("governing", "stages", "candidates")}
        if not _strict_eq(extra_new, extra_prev):
            return False
        new_cands = new_val.get("candidates")
        if not isinstance(new_cands, list) or not new_cands:
            return False
        if not all(is_candidate_envelope(c) for c in new_cands):
            return False
        old_cands = prev_val.get("candidates") or []
        return len(new_cands) >= len(old_cands) and _strict_eq(new_cands[:len(old_cands)], old_cands)

    return False


def extract_new_candidates(prev_val, new_val):
    """Return newly added candidate dicts introduced by a candidate-only update (or candidate creation)."""
    if is_candidate_envelope(new_val):
        return [new_val]
    if is_field_with_candidates(new_val):
        new_cands = list(new_val.get("candidates") or [])
        if prev_val is None:
            return new_cands
        if is_field_with_candidates(prev_val):
            old_n = len(prev_val.get("candidates") or [])
            return new_cands[old_n:]
        if is_candidate_envelope(prev_val):
            return new_cands[1:]
        return new_cands
    if is_stage_envelope(new_val):
        new_cands = list(new_val.get("candidates") or [])
        old_n = len(prev_val.get("candidates") or []) if is_stage_envelope(prev_val) else 0
        return new_cands[old_n:]
    return []


def candidate_only_revision_fields(ev, prev_data, prev_fp=None, prev_status=None):
    """Classify an entity.revised event's fields into (is_pure_candidate, candidate_fields, governed_fields)."""
    p = ev.get("payload") or {}
    pdata = p.get("data") if isinstance(p.get("data"), dict) else {}
    pfp = p.get("field_provenance") if isinstance(p.get("field_provenance"), dict) else {}
    prev_data = prev_data if isinstance(prev_data, dict) else {}
    prev_fp = prev_fp if isinstance(prev_fp, dict) else {}

    meta_touched = any(k in p for k in ("title", "tags", "refs", "decision_ref"))
    if p.get("governing_switch"):
        meta_touched = True
    if isinstance(p.get("candidate_action"), dict):
        meta_touched = True
    if prev_status is not None and ev.get("status") is not None and ev.get("status") != prev_status:
        meta_touched = True

    cand_fields, gov_fields = [], []
    all_keys = sorted(set(pdata.keys()) | set(pfp.keys()))
    for fk in all_keys:
        if fk in pdata and is_candidate_only_field_update(prev_data.get(fk), pdata[fk]):
            if fk in pfp and fk in prev_fp and not _strict_eq(pfp[fk], prev_fp[fk]):
                gov_fields.append(fk)
            else:
                cand_fields.append(fk)
        else:
            gov_fields.append(fk)

    if meta_touched and not gov_fields:
        gov_fields.append("*")

    is_pure = bool(cand_fields) and not gov_fields and not meta_touched
    return is_pure, cand_fields, gov_fields


def wrap_propose_candidates(payload, actor, role, is_revision=False, existing_fp=None):
    """Wrap payload['data'] fields into posture='candidate' entries for propose --posture candidate."""
    pdata = payload.get("data")
    if not isinstance(pdata, dict):
        return payload
    fp = payload.get("field_provenance") if isinstance(payload.get("field_provenance"), dict) else {}
    existing_fp = existing_fp if isinstance(existing_fp, dict) else {}
    author = {"actor": actor, "role": role}
    new_data = {}
    for k, v in pdata.items():
        if v is None or is_field_with_candidates(v):
            new_data[k] = v
            continue
        if is_candidate_envelope(v):
            cv = copy.deepcopy(v)
            cv.setdefault("author", copy.deepcopy(author))
            if k in fp and isinstance(fp[k], dict) and not isinstance(cv.get("provenance"), dict):
                cv["provenance"] = copy.deepcopy(fp[k])
            new_data[k] = cv
            continue
        prov = copy.deepcopy(fp[k]) if (k in fp and isinstance(fp[k], dict)) else None
        new_data[k] = make_candidate_entry(v, provenance=prov, author=copy.deepcopy(author))
    payload["data"] = new_data
    # Do not overwrite existing governing field_provenance on candidate revisions
    if is_revision and fp:
        cleaned_fp = {k: v for k, v in fp.items() if k not in existing_fp and k not in new_data}
        if cleaned_fp:
            payload["field_provenance"] = cleaned_fp
        else:
            payload.pop("field_provenance", None)
    elif not is_revision and fp:
        # Embedded candidate provenance suffices; keep top-level only for non-candidate keys
        cleaned_fp = {k: v for k, v in fp.items() if k not in new_data}
        if cleaned_fp:
            payload["field_provenance"] = cleaned_fp
        else:
            payload.pop("field_provenance", None)
    return payload


def embedded_candidate_provenance_status(prev_val, new_val):
    """Check whether new_val carries valid embedded candidate provenance.

    Returns (handled: bool, error_msg: str | None):
      - handled=False: not a candidate-only value/update; caller should check top-level field_provenance.
      - handled=True, error_msg=None: embedded candidate provenance satisfies provenance requirement.
      - handled=True, error_msg=<str>: candidate value lacks valid embedded provenance.
    """
    from .provenance import FIELD_PROVENANCE_KINDS, normalize_field_provenance
    if prev_val is None:
        if is_candidate_envelope(new_val):
            cands = [new_val]
        elif is_field_with_candidates(new_val) and new_val.get("governing_value") is None:
            cands = list(new_val.get("candidates") or [])
        else:
            return False, None
    else:
        if not is_candidate_only_field_update(prev_val, new_val):
            return False, None
        cands = extract_new_candidates(prev_val, new_val)
    if not cands:
        return False, None
    for c in cands:
        prov = c.get("provenance") if isinstance(c, dict) else None
        if not isinstance(prov, dict):
            return True, "missing embedded candidate provenance"
        norm, errs, _ = normalize_field_provenance({"_c": prov})
        if errs:
            return True, errs[0]
        entry = norm.get("_c") or {}
        if entry.get("kind") not in FIELD_PROVENANCE_KINDS:
            return True, "candidate provenance requires a valid basis or kind"
        if entry.get("kind") == "assumed" and not (isinstance(entry.get("rationale"), str) and entry["rationale"].strip()):
            return True, "candidate provenance with kind/basis='assumed' requires a non-empty rationale"
    return True, None
