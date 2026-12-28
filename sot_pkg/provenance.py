"""First-class field-level provenance and opt-in manifest guards (v1.4).

Entities may carry an optional top-level `field_provenance` map keyed by field name:
  {
    "design_pressure_barg": {
      "kind": "sourced" | "assumed" | "conflicted" | "derived",
      "sources": [{"doc": "...", "page": "...", "ref": "..."}],
      "competing": [...],
      "rationale": "...",
      "decision_ref": "decision.wr17_maop_resolution"
    }
  }

Opt-in manifest.json guards:
  - "require_field_provenance": true
      Rejects any new or changed data field lacking a field_provenance entry
      (and requires a non-empty rationale when kind == "assumed").
  - "protect_sourced_fields": "require_decision_ref"
      Rejects overwriting or deleting a field whose previous provenance kind is
      "sourced" unless the write carries a non-empty decision_ref.
"""
import copy

from .core import SotError

__all__ = [
    "FIELD_PROVENANCE_KINDS",
    "FieldProvenanceError",
    "validate_field_provenance_entry",
    "merge_field_provenance",
    "check_field_provenance_events",
    "validate_store_field_provenance",
    "compact_provenance_tags",
]

FIELD_PROVENANCE_KINDS = ("sourced", "assumed", "conflicted", "derived")

_ENTITY_EVENT_TYPES = (
    "project.defined",
    "entity.created",
    "entity.revised",
    "requirement.defined",
    "decision.recorded",
)


class FieldProvenanceError(SotError):
    """Raised when a write violates field-level provenance rules or manifest guards."""

    def __init__(self, subject, violations):
        self.subject = subject
        self.violations = list(violations or [])
        summary = "; ".join(v.get("message", str(v)) for v in self.violations[:3])
        super().__init__(f"field provenance violation on {subject}: {summary}")


def _strict_eq(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    return a == b


def validate_field_provenance_entry(field, entry):
    """Validate shape of one field_provenance entry. Returns list of error strings."""
    errs = []
    if not isinstance(entry, dict):
        return [f"field_provenance.{field}: entry must be an object"]
    kind = entry.get("kind")
    if kind not in FIELD_PROVENANCE_KINDS:
        errs.append(
            f"field_provenance.{field}.kind: must be one of {list(FIELD_PROVENANCE_KINDS)}, got {kind!r}"
        )
    if "sources" in entry and entry["sources"] is not None and not isinstance(entry["sources"], list):
        errs.append(f"field_provenance.{field}.sources: must be a list")
    if "competing" in entry and entry["competing"] is not None and not isinstance(entry["competing"], list):
        errs.append(f"field_provenance.{field}.competing: must be a list")
    if "rationale" in entry and entry["rationale"] is not None and not isinstance(entry["rationale"], str):
        errs.append(f"field_provenance.{field}.rationale: must be a string")
    if "decision_ref" in entry and entry["decision_ref"] is not None and not isinstance(entry["decision_ref"], str):
        errs.append(f"field_provenance.{field}.decision_ref: must be a string")
    return errs


def merge_field_provenance(base_fp, patch_fp, deleted_data_keys=None):
    """Merge patch field_provenance onto base_fp (None deletes an entry)."""
    out = copy.deepcopy(base_fp) if isinstance(base_fp, dict) else {}
    if deleted_data_keys:
        for dk in deleted_data_keys:
            if not (isinstance(patch_fp, dict) and dk in patch_fp):
                out.pop(dk, None)
    if isinstance(patch_fp, dict):
        for k, v in patch_fp.items():
            if v is None:
                out.pop(k, None)
            else:
                out[k] = copy.deepcopy(v)
    return out


def _has_decision_ref(entry, payload):
    if isinstance(entry, dict) and isinstance(entry.get("decision_ref"), str) and entry["decision_ref"].strip():
        return True
    if isinstance(payload, dict) and isinstance(payload.get("decision_ref"), str) and payload["decision_ref"].strip():
        return True
    return False


def check_field_provenance_events(base_st, sealed_events, mdoc):
    """Check structural validity and opt-in manifest provenance guards on a batch of events.

    Returns a list of violation dicts:
      {"subject": ..., "field": ..., "guard": ..., "message": ...}
    """
    if not sealed_events:
        return []
    require_fp = bool(isinstance(mdoc, dict) and mdoc.get("require_field_provenance"))
    protect_sourced = (
        isinstance(mdoc, dict) and mdoc.get("protect_sourced_fields") == "require_decision_ref"
    )

    # Track rolling (data, field_provenance) per entity across the batch
    cur_data = {}
    cur_fp = {}
    for eid, e in (base_st.get("entities") or {}).items():
        cur_data[eid] = copy.deepcopy(e.get("data") or {})
        cur_fp[eid] = copy.deepcopy(e.get("field_provenance") or {})

    violations = []
    for ev in sealed_events:
        t = ev.get("type")
        if t not in _ENTITY_EVENT_TYPES:
            continue
        sid = ev.get("subject")
        p = ev.get("payload") or {}
        patch_fp = p.get("field_provenance")
        if patch_fp is not None:
            if not isinstance(patch_fp, dict):
                violations.append({
                    "subject": sid, "field": None, "guard": "schema",
                    "message": f"{sid}: field_provenance must be a JSON object",
                })
                patch_fp = {}
            else:
                for fk, fv in sorted(patch_fp.items()):
                    if fv is None:
                        continue
                    for err in validate_field_provenance_entry(fk, fv):
                        violations.append({
                            "subject": sid, "field": fk, "guard": "schema",
                            "message": f"{sid}: {err}",
                        })

        pdata = p.get("data") if isinstance(p.get("data"), dict) else {}
        prev_data = cur_data.get(sid, {}) if t == "entity.revised" else {}
        prev_fp = cur_fp.get(sid, {}) if t == "entity.revised" else {}
        deleted_keys = [k for k, v in pdata.items() if v is None] if t == "entity.revised" else []
        next_fp = merge_field_provenance(prev_fp, patch_fp, deleted_data_keys=deleted_keys)

        # Compute next_data
        next_data = copy.deepcopy(prev_data)
        for k, v in pdata.items():
            if v is None:
                next_data.pop(k, None)
            else:
                next_data[k] = copy.deepcopy(v)

        # Guard 1: protect_sourced_fields == "require_decision_ref"
        if protect_sourced and t == "entity.revised":
            for k, new_val in sorted(pdata.items()):
                if k.startswith("_"):
                    continue
                old_entry = prev_fp.get(k)
                if not (isinstance(old_entry, dict) and old_entry.get("kind") == "sourced"):
                    continue
                had_old = k in prev_data
                old_val = prev_data.get(k)
                changed = (new_val is None and had_old) or (
                    new_val is not None and (not had_old or not _strict_eq(new_val, old_val))
                )
                if changed:
                    new_entry = next_fp.get(k)
                    if not _has_decision_ref(new_entry, p):
                        violations.append({
                            "subject": sid,
                            "field": k,
                            "guard": "protect_sourced_fields",
                            "message": (
                                f"{sid}.{k}: cannot overwrite sourced field without a non-empty "
                                f"decision_ref (protect_sourced_fields=require_decision_ref)"
                            ),
                        })

        # Guard 2: require_field_provenance == True
        if require_fp:
            for k, new_val in sorted(pdata.items()):
                if k.startswith("_") or new_val is None:
                    continue
                is_new_or_changed = (
                    t != "entity.revised"
                    or k not in prev_data
                    or not _strict_eq(new_val, prev_data.get(k))
                )
                if not is_new_or_changed:
                    continue
                entry = next_fp.get(k)
                if not isinstance(entry, dict) or entry.get("kind") not in FIELD_PROVENANCE_KINDS:
                    violations.append({
                        "subject": sid,
                        "field": k,
                        "guard": "require_field_provenance",
                        "message": (
                            f"{sid}.{k}: missing field_provenance entry for new/changed field "
                            f"(require_field_provenance=true)"
                        ),
                    })
                elif entry.get("kind") == "assumed" and not (
                    isinstance(entry.get("rationale"), str) and entry["rationale"].strip()
                ):
                    violations.append({
                        "subject": sid,
                        "field": k,
                        "guard": "require_field_provenance",
                        "message": (
                            f"{sid}.{k}: field_provenance with kind='assumed' requires a non-empty rationale"
                        ),
                    })

        cur_data[sid] = next_data
        cur_fp[sid] = next_fp

    return violations


def validate_store_field_provenance(st, mdoc):
    """Validate field_provenance across all entities in materialized state.

    Returns (errors, warnings).
    """
    errors, warnings = [], []
    require_fp = bool(isinstance(mdoc, dict) and mdoc.get("require_field_provenance"))
    protect_sourced = (
        isinstance(mdoc, dict) and mdoc.get("protect_sourced_fields") == "require_decision_ref"
    )

    for eid, e in sorted((st.get("entities") or {}).items()):
        fp = e.get("field_provenance")
        if fp is not None:
            if not isinstance(fp, dict):
                errors.append(f"{eid}: field_provenance must be an object")
                fp = {}
            else:
                for fk, fv in sorted(fp.items()):
                    for err in validate_field_provenance_entry(fk, fv):
                        errors.append(f"{eid}: {err}")
        else:
            fp = {}

        if require_fp:
            edata = e.get("data") if isinstance(e.get("data"), dict) else {}
            if e.get("kind") == "project" and e.get("version") == 1 and set(edata.keys()) <= {"domain", "name"}:
                edata = {}
            for k in sorted(edata.keys()):
                if k.startswith("_") or edata[k] is None:
                    continue
                entry = fp.get(k)
                if not isinstance(entry, dict) or entry.get("kind") not in FIELD_PROVENANCE_KINDS:
                    errors.append(
                        f"{eid}.{k}: missing field_provenance entry (require_field_provenance=true)"
                    )
                elif entry.get("kind") == "assumed" and not (
                    isinstance(entry.get("rationale"), str) and entry["rationale"].strip()
                ):
                    errors.append(
                        f"{eid}.{k}: field_provenance kind='assumed' requires a non-empty rationale"
                    )

        if protect_sourced:
            versions = e.get("versions") or {}
            vnums = sorted((int(k) for k in versions.keys() if str(k).isdigit()))
            for idx in range(1, len(vnums)):
                prev_v = versions[str(vnums[idx - 1])]
                cur_v = versions[str(vnums[idx])]
                prev_fp = prev_v.get("field_provenance") or {}
                cur_fp_v = cur_v.get("field_provenance") or {}
                prev_d = prev_v.get("data") or {}
                cur_d = cur_v.get("data") or {}
                for k, old_entry in sorted(prev_fp.items()):
                    if k.startswith("_"):
                        continue
                    if not (isinstance(old_entry, dict) and old_entry.get("kind") == "sourced"):
                        continue
                    if k in prev_d and (k not in cur_d or not _strict_eq(cur_d.get(k), prev_d.get(k))):
                        new_entry = cur_fp_v.get(k)
                        if not (isinstance(new_entry, dict) and isinstance(new_entry.get("decision_ref"), str) and new_entry["decision_ref"].strip()):
                            errors.append(
                                f"{eid}@{vnums[idx]}.{k}: sourced field overwritten without decision_ref "
                                f"(protect_sourced_fields=require_decision_ref)"
                            )

    return errors, warnings


def compact_provenance_tags(entity):
    """Return compact {field: '[kind]'} map for an entity.

    Reads native entity['field_provenance'] first, with backward-compatible fallback
    to legacy data._provenance (used in v1.3 stores such as White Rose Cycle 1).
    """
    if not isinstance(entity, dict):
        return {}
    fp = entity.get("field_provenance")
    if not isinstance(fp, dict) or not fp:
        edata = entity.get("data")
        if isinstance(edata, dict) and isinstance(edata.get("_provenance"), dict):
            fp = edata["_provenance"]
        else:
            return {}
    tags = {}
    for k in sorted(fp.keys()):
        v = fp[k]
        if isinstance(v, dict):
            kind = v.get("kind") or v.get("status")
            if isinstance(kind, str) and kind:
                tags[k] = f"[{kind}]"
        elif isinstance(v, str) and v:
            tags[k] = f"[{v}]"
    return tags
