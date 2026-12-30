"""Unified internal FieldClaim layer, single basis enum, candidate posture & $absent unset (v2.0-alpha.3).

Every on-disk field representation — bare primitive, typed quantity, lifecycle stage envelope,
candidate claim envelope, or $absent tombstone — normalizes into FieldClaim objects keyed by
(subject, attribute, coord), where coord carries {stage, case}.

Design invariants:
- On-disk v1/v2 formats remain unchanged; this is the unified internal read/validation layer.
- Single canonical 7-value basis enum replaces overlapping field_provenance.kind vs origin:
    cited | derived | measured | decided | assumed | inherited | projected
  Legacy kind/origin keys remain accepted on read & write with deterministic mapping and
  deprecation hints.
- posture="candidate" claims (e.g. machine-extracted P&ID/HMB readings) are stored and
  inspectable, but NEVER govern, NEVER feed calcs, and NEVER satisfy requirement checks
  until promoted by a different actor (separation of duties).
- {"$absent": true, "reason": "..."} explicitly unsets a field without null ambiguity.
- Increment 4 extensibility: value_type cleanly accepts future "artifact_ref" (S5) and
  "set_aggregate" (S9) shapes without changing reader signatures.
"""
import copy
from dataclasses import dataclass, field as dc_field

from .core import SotError
from .quantities import is_quantity
from .stages import is_stage_envelope, split_stage_selector, stage_entry_provenance, stage_entry_value

__all__ = [
    "BASIS_ENUM",
    "POSTURES",
    "BASIS_MAPPING_TABLE",
    "ClaimError",
    "FieldClaim",
    "map_legacy_basis",
    "basis_to_legacy_kind",
    "is_absent_sentinel",
    "make_absent",
    "absent_reason",
    "is_candidate_envelope",
    "is_field_with_candidates",
    "make_candidate_entry",
    "extract_candidates",
    "normalize_field_claims",
    "entity_claims",
    "resolve_claim",
    "resolve_value",
    "merge_candidate_into_field",
    "promote_candidate_in_field",
    "reject_candidate_in_field",
]

BASIS_ENUM = ("cited", "derived", "measured", "decided", "assumed", "inherited", "projected")
POSTURES = ("governing", "candidate", "historical", "absent")

BASIS_MAPPING_TABLE = (
    {"legacy_kind": "sourced", "legacy_origin": "specified", "basis": "cited", "notes": "External spec/document citation"},
    {"legacy_kind": "sourced", "legacy_origin": "measured", "basis": "measured", "notes": "Direct instrument/lab measurement"},
    {"legacy_kind": "sourced", "legacy_origin": "designed", "basis": "decided", "notes": "Authoritative engineering design choice"},
    {"legacy_kind": "sourced", "legacy_origin": None, "basis": "cited", "notes": "Default sourced citation (or decided if decision_ref only)"},
    {"legacy_kind": "derived", "legacy_origin": "calculated", "basis": "derived", "notes": "Computed from calc binding or formula"},
    {"legacy_kind": "derived", "legacy_origin": "inferred", "basis": "derived", "notes": "Inferred/migrated value"},
    {"legacy_kind": "derived", "legacy_origin": None, "basis": "derived", "notes": "Derived value"},
    {"legacy_kind": "assumed", "legacy_origin": "assumed", "basis": "assumed", "notes": "Preliminary engineering assumption"},
    {"legacy_kind": "assumed", "legacy_origin": None, "basis": "assumed", "notes": "Assumption without source"},
    {"legacy_kind": "conflicted", "legacy_origin": None, "basis": "cited", "notes": "Conflicting citations (decided once decision_ref resolves)"},
)

_BASIS_TO_LEGACY_KIND = {
    "cited": "sourced",
    "measured": "sourced",
    "decided": "sourced",
    "inherited": "sourced",
    "derived": "derived",
    "projected": "derived",
    "assumed": "assumed",
}


class ClaimError(SotError):
    """Raised on invalid claim shape, basis enum, or candidate lifecycle violation."""


def basis_to_legacy_kind(basis):
    """Map canonical basis enum to legacy field_provenance.kind for v1 guard compatibility."""
    if not isinstance(basis, str):
        return None
    return _BASIS_TO_LEGACY_KIND.get(basis.strip().lower())


def map_legacy_basis(prov):
    """Resolve canonical basis enum from a provenance dict, returning (basis, deprecations).

    Supports:
    - Canonical string "basis": "<BASIS_ENUM>" (no deprecation warning).
    - Legacy calc-handoff dict "basis": {"binding": ..., "output": ...} (preserved as calc_basis).
    - Legacy "kind" and/or "origin" keys (deterministically mapped with deprecation hint).
    """
    if not isinstance(prov, dict):
        return None, []
    deprecations = []
    raw_basis = prov.get("basis")
    if isinstance(raw_basis, str) and raw_basis.strip():
        b = raw_basis.strip().lower()
        if b not in BASIS_ENUM:
            raise ClaimError(
                f"invalid provenance basis '{raw_basis}' (must be one of {', '.join(BASIS_ENUM)})"
            )
        return b, deprecations

    kind = prov.get("kind")
    origin = prov.get("origin")
    has_sources = bool(prov.get("sources"))
    has_decision = bool(prov.get("decision_ref"))
    has_calc_basis = isinstance(raw_basis, dict) or isinstance(prov.get("calc_basis"), dict)

    if kind is None and origin is None:
        if has_calc_basis:
            return "derived", deprecations
        return None, deprecations

    k = str(kind).strip().lower() if isinstance(kind, str) else None
    o = str(origin).strip().lower() if isinstance(origin, str) else None

    if o == "measured":
        mapped = "measured"
    elif o in ("calculated", "inferred") or k == "derived":
        mapped = "derived"
    elif o == "designed":
        mapped = "decided"
    elif k == "assumed" or o == "assumed":
        mapped = "assumed"
    elif k == "conflicted":
        mapped = "decided" if has_decision else "cited"
    elif k == "sourced":
        mapped = "decided" if (has_decision and not has_sources) else "cited"
    elif o == "specified":
        mapped = "cited"
    else:
        mapped = "derived" if has_calc_basis else None

    used_keys = []
    if kind is not None:
        used_keys.append(f"kind={kind!r}")
    if origin is not None:
        used_keys.append(f"origin={origin!r}")
    if mapped and used_keys:
        deprecations.append(
            f"deprecated provenance {', '.join(used_keys)} mapped to canonical basis='{mapped}'; "
            f"prefer 'basis': '{mapped}'"
        )
    return mapped, deprecations


def is_absent_sentinel(val):
    """Return True iff val is an explicit $absent field-unset sentinel."""
    return (
        isinstance(val, dict)
        and val.get("$absent") is True
        and "v" not in val
        and "stages" not in val
    )


def make_absent(reason=None):
    """Construct an explicit $absent sentinel."""
    out = {"$absent": True}
    if reason:
        out["reason"] = str(reason)
    return out


def absent_reason(val):
    """Return the unset reason from an $absent sentinel, or None."""
    if is_absent_sentinel(val):
        return val.get("reason")
    return None


def is_candidate_envelope(val):
    """Return True iff val is a standalone candidate claim envelope."""
    return isinstance(val, dict) and val.get("posture") == "candidate"


def is_field_with_candidates(val):
    """Return True iff val wraps a governing value alongside pending candidate claims."""
    return (
        isinstance(val, dict)
        and isinstance(val.get("candidates"), list)
        and ("governing_value" in val or "stages" in val)
    )


def make_candidate_entry(value, provenance=None, author=None, candidate_id=None, confidence=None, coord=None):
    """Build a canonical candidate claim dict."""
    entry = {"posture": "candidate", "value": copy.deepcopy(value)}
    if candidate_id:
        entry["candidate_id"] = str(candidate_id)
    if provenance is not None:
        entry["provenance"] = copy.deepcopy(provenance)
    if author is not None:
        entry["author"] = copy.deepcopy(author)
    if confidence is not None:
        entry["confidence"] = float(confidence)
    if isinstance(coord, dict):
        entry["coord"] = copy.deepcopy(coord)
    return entry


def _classify_value_type(val):
    if is_absent_sentinel(val): return "absent"
    if isinstance(val, dict) and isinstance(val.get("$artifact"), dict) and "stages" not in val: return "artifact_ref"
    if isinstance(val, dict) and isinstance(val.get("$set_aggregate"), dict) and "stages" not in val: return "set_aggregate"
    if is_quantity(val): return "quantity"
    return "object" if isinstance(val, (dict, list)) else "scalar"


def _extract_case(val):
    return val["case"].strip() if isinstance(val, dict) and isinstance(val.get("case"), str) and val["case"].strip() else None


def _strip_candidate_meta(val):
    """Return underlying engineering value (quantity or scalar) from a candidate dict."""
    if not isinstance(val, dict):
        return val
    if "value" in val and "v" not in val:
        return val["value"]
    if "v" in val and "unit" in val:
        return {
            k: v for k, v in val.items()
            if k not in ("posture", "provenance", "author", "candidate_id", "confidence", "coord")
        }
    return val


@dataclass
class FieldClaim:
    """Unified internal representation of one engineering field claim."""
    subject: str
    attribute: str
    coord: dict
    value: object
    value_type: str
    basis: object = None
    provenance: object = None
    posture: str = "governing"
    author: object = None
    is_governing: bool = True
    candidate_id: object = None
    confidence: object = None
    absent_reason: object = None
    deprecations: list = dc_field(default_factory=list)

    def to_dict(self):
        out = {
            "subject": self.subject,
            "attribute": self.attribute,
            "coord": dict(self.coord),
            "value": copy.deepcopy(self.value),
            "value_type": self.value_type,
            "basis": self.basis,
            "posture": self.posture,
            "is_governing": self.is_governing,
        }
        if self.provenance is not None:
            out["provenance"] = copy.deepcopy(self.provenance)
        if self.author is not None:
            out["author"] = copy.deepcopy(self.author)
        if self.candidate_id is not None:
            out["candidate_id"] = self.candidate_id
        if self.confidence is not None:
            out["confidence"] = self.confidence
        if self.absent_reason is not None:
            out["absent_reason"] = self.absent_reason
        if self.deprecations:
            out["deprecations"] = list(self.deprecations)
        return out


def _build_claim(subject, attribute, raw_val, stage=None, case=None, prov=None,
                 posture="governing", is_governing=True, author=None,
                 candidate_id=None, confidence=None):
    basis, deps = map_legacy_basis(prov)
    if is_absent_sentinel(raw_val):
        return FieldClaim(
            subject=subject,
            attribute=attribute,
            coord={"stage": stage, "case": case},
            value=None,
            value_type="absent",
            basis=basis,
            provenance=copy.deepcopy(prov) if prov is not None else None,
            posture="absent",
            author=copy.deepcopy(author) if author is not None else None,
            is_governing=False,
            absent_reason=absent_reason(raw_val),
            deprecations=deps,
        )
    eff_case = case or _extract_case(raw_val)
    return FieldClaim(
        subject=subject,
        attribute=attribute,
        coord={"stage": stage, "case": eff_case},
        value=copy.deepcopy(raw_val),
        value_type=_classify_value_type(raw_val),
        basis=basis,
        provenance=copy.deepcopy(prov) if prov is not None else None,
        posture=posture,
        author=copy.deepcopy(author) if author is not None else None,
        is_governing=is_governing,
        candidate_id=candidate_id,
        confidence=confidence,
        deprecations=deps,
    )


def extract_candidates(raw_value, stage=None):
    """Return raw candidate entries attached to a field value (optionally filtered by stage)."""
    cands = []
    if is_candidate_envelope(raw_value):
        c_stage = (raw_value.get("coord") or {}).get("stage") if isinstance(raw_value.get("coord"), dict) else None
        if stage is None or c_stage == stage:
            cands.append(raw_value)
        return cands
    if isinstance(raw_value, dict):
        if isinstance(raw_value.get("candidates"), list):
            for c in raw_value["candidates"]:
                if not isinstance(c, dict):
                    continue
                c_stage = (c.get("coord") or {}).get("stage") if isinstance(c.get("coord"), dict) else None
                if stage is None or c_stage == stage:
                    cands.append(c)
        if is_stage_envelope(raw_value):
            for sname, sentry in raw_value["stages"].items():
                if stage is not None and sname != stage:
                    continue
                if is_candidate_envelope(sentry):
                    c_copy = dict(sentry)
                    c_copy.setdefault("coord", {"stage": sname, "case": None})
                    cands.append(c_copy)
    return cands


def normalize_field_claims(subject, attribute, raw_value, field_provenance=None, author=None):
    """Normalize any on-disk field representation into a list of FieldClaim objects."""
    claims = []
    fp_entry = field_provenance if isinstance(field_provenance, dict) else None

    # 1. Stage envelope (may also carry top-level candidates[])
    if is_stage_envelope(raw_value):
        gov_stage = raw_value["governing"]
        for sname, sentry in raw_value["stages"].items():
            sprov = stage_entry_provenance(sentry) or fp_entry
            s_author = (sentry.get("author") if isinstance(sentry, dict) else None) or author
            if is_candidate_envelope(sentry):
                sval = _strip_candidate_meta(sentry)
                claims.append(_build_claim(
                    subject, attribute, sval, stage=sname, prov=sprov,
                    posture="candidate", is_governing=False, author=s_author,
                    candidate_id=sentry.get("candidate_id"),
                    confidence=sentry.get("confidence"),
                ))
            else:
                sval = stage_entry_value(sentry)
                is_gov = (sname == gov_stage) and not is_absent_sentinel(sval)
                posture = "absent" if is_absent_sentinel(sval) else ("governing" if is_gov else "historical")
                claims.append(_build_claim(
                    subject, attribute, sval, stage=sname, prov=sprov,
                    posture=posture, is_governing=is_gov, author=s_author,
                ))
        if isinstance(raw_value.get("candidates"), list):
            for idx, c in enumerate(raw_value["candidates"]):
                if not isinstance(c, dict):
                    continue
                c_coord = c.get("coord") if isinstance(c.get("coord"), dict) else {}
                c_val = _strip_candidate_meta(c)
                c_prov = c.get("provenance") if isinstance(c.get("provenance"), dict) else fp_entry
                c_auth = c.get("author") if isinstance(c.get("author"), dict) else author
                claims.append(_build_claim(
                    subject, attribute, c_val,
                    stage=c_coord.get("stage"), case=c_coord.get("case"),
                    prov=c_prov, posture="candidate", is_governing=False, author=c_auth,
                    candidate_id=c.get("candidate_id") or f"cand-{idx + 1}",
                    confidence=c.get("confidence"),
                ))
        return claims

    # 2. Field wrapping governing_value + candidates[]
    if isinstance(raw_value, dict) and "governing_value" in raw_value and isinstance(raw_value.get("candidates"), list):
        gv = raw_value["governing_value"]
        if gv is not None or is_absent_sentinel(gv):
            claims.extend(normalize_field_claims(subject, attribute, gv, field_provenance=fp_entry, author=author))
        for idx, c in enumerate(raw_value["candidates"]):
            if not isinstance(c, dict):
                continue
            c_coord = c.get("coord") if isinstance(c.get("coord"), dict) else {}
            c_val = _strip_candidate_meta(c)
            c_prov = c.get("provenance") if isinstance(c.get("provenance"), dict) else fp_entry
            c_auth = c.get("author") if isinstance(c.get("author"), dict) else author
            claims.append(_build_claim(
                subject, attribute, c_val,
                stage=c_coord.get("stage"), case=c_coord.get("case"),
                prov=c_prov, posture="candidate", is_governing=False, author=c_auth,
                candidate_id=c.get("candidate_id") or f"cand-{idx + 1}",
                confidence=c.get("confidence"),
            ))
        return claims

    # 3. Standalone candidate envelope
    if is_candidate_envelope(raw_value):
        c_coord = raw_value.get("coord") if isinstance(raw_value.get("coord"), dict) else {}
        c_val = _strip_candidate_meta(raw_value)
        c_prov = raw_value.get("provenance") if isinstance(raw_value.get("provenance"), dict) else fp_entry
        c_auth = raw_value.get("author") if isinstance(raw_value.get("author"), dict) else author
        claims.append(_build_claim(
            subject, attribute, c_val,
            stage=c_coord.get("stage"), case=c_coord.get("case"),
            prov=c_prov, posture="candidate", is_governing=False, author=c_auth,
            candidate_id=raw_value.get("candidate_id") or "cand-1",
            confidence=raw_value.get("confidence"),
        ))
        return claims

    # 4. Bare value, typed quantity, or $absent sentinel
    claims.append(_build_claim(
        subject, attribute, raw_value, stage=None, prov=fp_entry,
        posture="absent" if is_absent_sentinel(raw_value) else "governing",
        is_governing=not is_absent_sentinel(raw_value),
        author=author,
    ))
    return claims


def entity_claims(entity, include_candidates=True):
    """Return all normalized FieldClaim objects for an entity dict."""
    if not isinstance(entity, dict):
        return []
    sid = entity.get("id") or ""
    data = entity.get("data") if isinstance(entity.get("data"), dict) else {}
    fp = entity.get("field_provenance") if isinstance(entity.get("field_provenance"), dict) else {}
    author = entity.get("provenance") if isinstance(entity.get("provenance"), dict) else None
    out = []
    for k in sorted(data.keys()):
        for cl in normalize_field_claims(sid, k, data[k], field_provenance=fp.get(k), author=author):
            if not include_candidates and cl.posture == "candidate":
                continue
            out.append(cl)
    return out


def resolve_claim(entity_or_data, path, stage=None, case=None, include_candidates=False,
                  subject="", field_provenance=None, author=None):
    """Resolve a dotted field path (with optional field@stage suffix) to a single FieldClaim.

    When include_candidates=False (default for predicates, calcs, governing reads):
    candidate claims are NEVER returned and $absent tombstones return None (not found).
    """
    if isinstance(entity_or_data, dict) and "data" in entity_or_data and isinstance(entity_or_data.get("data"), dict) and "id" in entity_or_data:
        data = entity_or_data["data"]
        subject = subject or entity_or_data.get("id") or ""
        fp_map = entity_or_data.get("field_provenance") if isinstance(entity_or_data.get("field_provenance"), dict) else {}
        author = author or (entity_or_data.get("provenance") if isinstance(entity_or_data.get("provenance"), dict) else None)
    elif isinstance(entity_or_data, dict):
        data = entity_or_data
        fp_map = field_provenance if isinstance(field_provenance, dict) else {}
    else:
        return None

    clean_path, path_stage = split_stage_selector(path)
    eff_stage = stage if stage is not None else path_stage

    parts = [p for p in str(clean_path).split(".") if p]
    if not parts:
        return None

    # Walk down to the target field, unwrapping intermediate stage/candidate/governing wrappers
    cur = data
    for idx, part in enumerate(parts):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
        is_last = (idx == len(parts) - 1)
        if not is_last:
            if is_absent_sentinel(cur):
                return None
            if is_candidate_envelope(cur):
                if not include_candidates:
                    return None
                cur = _strip_candidate_meta(cur)
            elif is_field_with_candidates(cur) and "governing_value" in cur:
                cur = cur["governing_value"]
            elif is_stage_envelope(cur):
                gov = cur["governing"]
                if gov not in cur["stages"]:
                    return None
                entry = cur["stages"][gov]
                if is_candidate_envelope(entry):
                    if not include_candidates:
                        return None
                    cur = _strip_candidate_meta(entry)
                else:
                    cur = stage_entry_value(entry)

    fp_entry = fp_map.get(clean_path) or fp_map.get(parts[0])
    claims = normalize_field_claims(subject, clean_path, cur, field_provenance=fp_entry, author=author)
    if not claims:
        return None

    # Filter by posture first
    eligible = claims if include_candidates else [c for c in claims if c.posture != "candidate"]
    if not eligible:
        return None

    if eff_stage is not None:
        matched = [c for c in eligible if c.coord.get("stage") == eff_stage]
        if case is not None:
            matched = [c for c in matched if c.coord.get("case") == case]
        return matched[0] if matched else None

    if case is not None:
        matched = [c for c in eligible if c.coord.get("case") == case]
        gov_m = [c for c in matched if c.is_governing]
        if gov_m:
            return gov_m[0]
        return matched[0] if matched else None

    gov = [c for c in eligible if c.is_governing]
    if gov:
        return gov[0]
    non_absent = [c for c in eligible if c.posture != "absent"]
    if non_absent and include_candidates:
        return non_absent[0]
    return eligible[0] if eligible[0].posture == "absent" else None


def resolve_value(entity_or_data, path, stage=None, case=None, include_candidates=False, field_provenance=None):
    """Unified value resolver returning (found: bool, value: Any, claim: FieldClaim | None).

    - Candidate claims return (False, None, None) when include_candidates=False.
    - Explicit $absent tombstones return (False, None, claim) so callers know the field is absent.
    """
    claim = resolve_claim(
        entity_or_data, path, stage=stage, case=case,
        include_candidates=include_candidates, field_provenance=field_provenance,
    )
    if claim is None:
        return False, None, None
    if claim.posture == "absent":
        return False, None, claim
    if claim.posture == "candidate" and not include_candidates:
        return False, None, None
    return True, claim.value, claim


def merge_candidate_into_field(existing_val, candidate_entry):
    """Attach a candidate claim to a field without overwriting any existing governing value."""
    cand = copy.deepcopy(candidate_entry)
    cand["posture"] = "candidate"
    if existing_val is None:
        return cand
    if is_stage_envelope(existing_val):
        out = copy.deepcopy(existing_val)
        cands = list(out.get("candidates") or [])
        cand.setdefault("candidate_id", f"cand-{len(cands) + 1}")
        cands.append(cand)
        out["candidates"] = cands
        return out
    if is_field_with_candidates(existing_val):
        out = copy.deepcopy(existing_val)
        cands = list(out.get("candidates") or [])
        cand.setdefault("candidate_id", f"cand-{len(cands) + 1}")
        cands.append(cand)
        out["candidates"] = cands
        return out
    if is_candidate_envelope(existing_val):
        first = copy.deepcopy(existing_val)
        first.setdefault("candidate_id", "cand-1")
        cand.setdefault("candidate_id", "cand-2")
        return {"governing_value": None, "candidates": [first, cand]}
    # Existing bare value or quantity -> preserve as governing_value, append candidate
    cand.setdefault("candidate_id", "cand-1")
    return {"governing_value": copy.deepcopy(existing_val), "candidates": [cand]}


def promote_candidate_in_field(existing_val, candidate_id=None, stage=None):
    """Promote a matching candidate claim to governing.

    Returns (new_field_value, promoted_candidate_dict). Raises ClaimError if not found.
    """
    if existing_val is None:
        raise ClaimError("no candidate claim found on empty field")

    if is_candidate_envelope(existing_val):
        cid = existing_val.get("candidate_id") or "cand-1"
        if candidate_id and cid != candidate_id:
            raise ClaimError(f"candidate '{candidate_id}' not found (available: {cid})")
        return copy.deepcopy(_strip_candidate_meta(existing_val)), copy.deepcopy(existing_val)

    if is_stage_envelope(existing_val):
        out = copy.deepcopy(existing_val)
        cands = list(out.get("candidates") or [])
        picked_idx = None
        for i, c in enumerate(cands):
            cid = c.get("candidate_id") or f"cand-{i + 1}"
            c_stage = (c.get("coord") or {}).get("stage") if isinstance(c.get("coord"), dict) else None
            if candidate_id and cid != candidate_id:
                continue
            if stage and c_stage != stage:
                continue
            picked_idx = i
            break
        if picked_idx is not None:
            picked = cands.pop(picked_idx)
            target_stage = stage or ((picked.get("coord") or {}).get("stage") if isinstance(picked.get("coord"), dict) else None) or out["governing"]
            from .stages import make_stage_entry
            out["stages"][target_stage] = make_stage_entry(_strip_candidate_meta(picked), provenance=picked.get("provenance"))
            out["governing"] = target_stage
            if cands:
                out["candidates"] = cands
            else:
                out.pop("candidates", None)
            return out, copy.deepcopy(picked)
        # Check candidate inside stages[sname]
        for sname, sentry in list(out["stages"].items()):
            if stage and sname != stage:
                continue
            if is_candidate_envelope(sentry):
                cid = sentry.get("candidate_id") or sname
                if candidate_id and cid != candidate_id:
                    continue
                from .stages import make_stage_entry
                out["stages"][sname] = make_stage_entry(_strip_candidate_meta(sentry), provenance=sentry.get("provenance"))
                out["governing"] = sname
                return out, copy.deepcopy(sentry)
        raise ClaimError("no matching candidate claim found on staged field")

    if is_field_with_candidates(existing_val):
        out = copy.deepcopy(existing_val)
        cands = list(out.get("candidates") or [])
        picked_idx = None
        for i, c in enumerate(cands):
            cid = c.get("candidate_id") or f"cand-{i + 1}"
            if candidate_id and cid != candidate_id:
                continue
            picked_idx = i
            break
        if picked_idx is None:
            raise ClaimError(f"candidate '{candidate_id or ''}' not found")
        picked = cands.pop(picked_idx)
        new_gov = copy.deepcopy(_strip_candidate_meta(picked))
        if cands:
            return {"governing_value": new_gov, "candidates": cands}, copy.deepcopy(picked)
        return new_gov, copy.deepcopy(picked)

    raise ClaimError("field has no candidate claims to promote")


def reject_candidate_in_field(existing_val, candidate_id=None, stage=None):
    """Remove a rejected candidate claim without altering any governing value.

    Returns (new_field_value_or_None, rejected_candidate_dict).
    """
    if existing_val is None:
        raise ClaimError("no candidate claim found on empty field")
    if is_candidate_envelope(existing_val):
        cid = existing_val.get("candidate_id") or "cand-1"
        if candidate_id and cid != candidate_id:
            raise ClaimError(f"candidate '{candidate_id}' not found")
        return None, copy.deepcopy(existing_val)
    if is_stage_envelope(existing_val):
        out = copy.deepcopy(existing_val)
        cands = list(out.get("candidates") or [])
        for i, c in enumerate(cands):
            cid = c.get("candidate_id") or f"cand-{i + 1}"
            if candidate_id and cid != candidate_id:
                continue
            picked = cands.pop(i)
            if cands:
                out["candidates"] = cands
            else:
                out.pop("candidates", None)
            return out, copy.deepcopy(picked)
        raise ClaimError("no matching candidate claim found on staged field")
    if is_field_with_candidates(existing_val):
        out = copy.deepcopy(existing_val)
        cands = list(out.get("candidates") or [])
        for i, c in enumerate(cands):
            cid = c.get("candidate_id") or f"cand-{i + 1}"
            if candidate_id and cid != candidate_id:
                continue
            picked = cands.pop(i)
            gv = out.get("governing_value")
            if cands:
                return {"governing_value": gv, "candidates": cands}, copy.deepcopy(picked)
            return gv, copy.deepcopy(picked)
        raise ClaimError("no matching candidate claim found")
    raise ClaimError("field has no candidate claims to reject")
