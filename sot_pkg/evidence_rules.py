"""Documented evidence rules for strict validation and policy administration.

Strict validation warns when an event presenting engineering facts has no evidence.
The following events are exempt because their own recorded content or approval trail
is their basis. Any evidence supplied for them must still satisfy the event schema.
"""
import copy
import json

from .core import SotError

ADMINISTRATIVE_EVIDENCE_RULES = {
    "policy.updated": "Administrative policy decision; the actor, rationale, and any approval or change-request reference are recorded in the event.",
    "store.governance_enabled": "Administrative enablement of governance; recorded by the enabling administrator with a rationale.",
    "principal.revoked": "Administrative credential revocation; recorded by the revoking administrator with a rationale.",
    "checkpoint.sealed": "Administrative integrity checkpoint derived from the existing hash chain.",
}

PID_EVIDENCE_EXEMPT_EVENTS = frozenset({
    "layout.updated", "connectivity.linked", "connectivity.unlinked", "pid.removed", "milestone.labeled",
})


def evidence_not_applicable(ev, st, mdoc=None):
    """Return a documented reason if this event does not require separate evidence, else None."""
    t = ev.get("type")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    if t in ADMINISTRATIVE_EVIDENCE_RULES:
        return ADMINISTRATIVE_EVIDENCE_RULES[t]

    from .v3_registry import is_v3_store
    from .pid_graph import PID_ENTITY_KINDS
    if not is_v3_store(st, mdoc):
        return None
    kind = p.get("kind") or (st.get("entities") or {}).get(ev.get("subject"), {}).get("kind")
    if t in PID_EVIDENCE_EXEMPT_EVENTS or (t in ("entity.created", "entity.revised") and kind in PID_ENTITY_KINDS):
        return "Designer-originated P&ID authoring, presentation metadata, or milestone labeling."
    details = p.get("details")
    if (t == "issue.raised" and isinstance(details, dict)
            and details.get("category") == "layout_task"
            and details.get("sheet_id") and details.get("problem_key")
            and str(ev.get("subject") or "").startswith(f"issue.layout.{str(details.get('sheet_id')).lower()}.")):
        return "System-generated layout task; the deterministic fit-check findings are recorded in payload.details."
    return None


def parse_policy_evidence(items):
    """Normalize kind:ref, plain statements, JSON objects/arrays, and evidence dictionaries."""
    from .plugins import available_evidence_kinds
    if items is None:
        return []
    if isinstance(items, (str, dict)):
        items = [items]
    kinds = set(available_evidence_kinds())

    def normalize(item):
        if isinstance(item, dict):
            if not isinstance(item.get("kind"), str) or not item.get("kind") or not isinstance(item.get("ref"), str) or not item["ref"].strip():
                raise SotError("policy evidence object requires non-empty string fields 'kind' and 'ref'")
            return copy.deepcopy(item)
        s = str(item or "").strip()
        if not s:
            raise SotError("policy evidence must not be empty")
        if s[:1] in "{[":
            try:
                parsed = json.loads(s)
            except json.JSONDecodeError as exc:
                raise SotError(f"invalid JSON in policy evidence: {exc}")
            return parsed
        kind, sep, ref = s.partition(":")
        if sep and kind in kinds:
            if not ref.strip():
                raise SotError(f"policy evidence '{s}' requires a reference after '{kind}:'")
            return {"kind": kind, "ref": ref}
        return {"kind": "statement", "ref": s}

    out = []
    for item in items:
        value = normalize(item)
        if isinstance(value, list):
            for entry in value:
                if not isinstance(entry, dict):
                    raise SotError("policy evidence JSON array must contain evidence objects")
                out.append(normalize(entry))
        else:
            out.append(value)
    return out
