"""FR-22 principal binding & bypass audit log, plus FR-26 subsystem maturity (stdlib only)."""
import json
import os
import threading

from . import core
from .core import SotError, now_iso

MATURITY_LEVELS = (
    "concept",
    "pre_feed",
    "feed_partial_hazid",
    "feed_complete_hazop",
    "detailed_design",
    "afc",
    "as_built",
    "commissioned",
)

HUMAN_REQUIRED_TIERS = frozenset({
    "safety_critical",
    "commercial_regulatory",
    "commercial",
    "regulatory",
    "interface_cross_scope",
})
PRINCIPAL_TYPES = ("human", "agent")

_PRINCIPAL_LOCAL = threading.local()


def get_principal_context():
    """Return current thread-local bound principal context dict (or empty dict)."""
    ctx = getattr(_PRINCIPAL_LOCAL, "ctx", None)
    return dict(ctx) if isinstance(ctx, dict) else {}


def set_principal_context(principal_type=None, assurance=None, party=None, actor=None, role=None, token_id=None):
    """Set thread-local principal context and synchronize core actor_assurance."""
    if principal_type is not None and principal_type not in PRINCIPAL_TYPES:
        raise SotError(
            f"[FR-22.invalid_principal_type] invalid principal_type {principal_type!r}; expected 'human' or 'agent'"
        )
    ctx = {}
    if principal_type is not None:
        ctx["principal_type"] = principal_type
    if assurance is not None:
        ctx["actor_assurance"] = assurance
        core.set_actor_assurance(assurance)
    if party is not None:
        ctx["party"] = party
    if actor is not None:
        ctx["actor"] = actor
    if role is not None:
        ctx["role"] = role
    if token_id is not None:
        ctx["token_id"] = token_id
    _PRINCIPAL_LOCAL.ctx = ctx


def clear_principal_context():
    """Reset thread-local principal context and actor_assurance to default self_asserted."""
    _PRINCIPAL_LOCAL.ctx = {}
    core.set_actor_assurance("self_asserted")


def apply_principal_defaults(event):
    """Attach principal_type and party from thread-local bound context onto an event being sealed."""
    ctx = get_principal_context()
    if ctx.get("principal_type") and "principal_type" not in event:
        event["principal_type"] = ctx["principal_type"]
    if ctx.get("party") and "party" not in event:
        event["party"] = ctx["party"]
    return event


def resolve_token_principal(principals_file, token, claimed_actor=None, claimed_role=None):
    """Resolve a bearer token against a server-side principals JSON file (fail-closed)."""
    from .mcp_http import load_principals
    principals = load_principals(principals_file)
    info = principals.get(token)
    if not info:
        raise SotError("[FR-22.invalid_principal_token] token not found in principals file (fail-closed)")
    if claimed_role is not None and str(claimed_role) != info["role"]:
        raise SotError(
            f"[FR-22.identity_binding] claimed role '{claimed_role}' does not match "
            f"token-bound principal role '{info['role']}'"
        )
    if claimed_actor is not None and str(claimed_actor) != info["actor"]:
        raise SotError(
            f"[FR-22.identity_binding] claimed actor '{claimed_actor}' does not match "
            f"token-bound principal actor '{info['actor']}'"
        )
    return dict(info)


def audit_log_path(root=None):
    r = root or core.ROOT
    return os.path.join(r, "events", "security_audit.jsonl")


def log_bypass_attempt(rule, ev, reason, root=None):
    """Append an out-of-band bypass attempt record without mutating the main hash-chained ledger."""
    path = audit_log_path(root)
    parent = os.path.dirname(path)
    if not os.path.isdir(parent):
        return
    ctx = get_principal_context()
    rec = {
        "timestamp": now_iso(),
        "event": "GOVERNANCE_BYPASS_ATTEMPT",
        "rule": rule,
        "event_type": ev.get("type"),
        "subject": ev.get("subject"),
        "actor": ev.get("actor"),
        "role": ev.get("role"),
        "principal_type": ev.get("principal_type") or ctx.get("principal_type", "agent"),
        "actor_assurance": ev.get("actor_assurance") or core.get_actor_assurance(),
        "party": ev.get("party") or (ev.get("payload") or {}).get("party") or ctx.get("party"),
        "reason": reason,
    }
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    except OSError:
        pass


def read_bypass_audit(root=None):
    """Read all logged governance bypass attempts from events/security_audit.jsonl."""
    path = audit_log_path(root)
    if not os.path.isfile(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if s:
                out.append(json.loads(s))
    return out


def ent_human_trigger(ent, authority_policy_mode="off"):
    """Return human-readable reason why ent requires a human principal, or None."""
    if not isinstance(ent, dict):
        return None
    d = ent.get("data") or {}
    for k in ("approval_tier", "governance_tier", "criticality"):
        val = str(d.get(k, "")).strip().lower()
        if val in HUMAN_REQUIRED_TIERS:
            return f"data.{k}='{val}'"
    if d.get("safety_critical") is True:
        return "data.safety_critical=true"
    if d.get("commercial_commitment") is True:
        return "data.commercial_commitment=true"
    mode = str(authority_policy_mode or "off").strip().lower()
    if mode != "off":
        tags = sorted({str(t).strip().lower() for t in (ent.get("tags") or [])} & HUMAN_REQUIRED_TIERS)
        if tags:
            return f"tag '{tags[0]}' (authority_policy={mode})"
    return None


def ent_requires_human(ent, authority_policy_mode="off"):
    return ent_human_trigger(ent, authority_policy_mode=authority_policy_mode) is not None


def check_human_principal(ev, subject, action_desc, trigger=None):
    errs = []
    ptype = ev.get("principal_type") or get_principal_context().get("principal_type", "agent")
    assurance = ev.get("actor_assurance") or core.get_actor_assurance()
    rationale = (ev.get("rationale") or (ev.get("payload") or {}).get("rationale") or "").strip()
    trig_s = f" (triggered by {trigger})" if trigger else ""
    if ptype != "human":
        errs.append((
            "FR-22.human_principal_required",
            f"[FR-22.human_principal_required] {action_desc} for '{subject}'{trig_s} requires principal_type='human', got {ptype!r}",
        ))
    if assurance != "token_bound":
        errs.append((
            "FR-22.token_bound_assurance_required",
            f"[FR-22.token_bound_assurance_required] {action_desc} for '{subject}'{trig_s} requires token_bound assurance, got {assurance!r}",
        ))
    if not rationale:
        errs.append((
            "FR-22.rationale_required",
            f"[FR-22.rationale_required] {action_desc} for '{subject}'{trig_s} requires a non-empty approval rationale",
        ))
    return errs


def validate_maturity_fields(sid, data):
    errs = []
    if not isinstance(data, dict):
        return errs
    if "maturity_level" in data and data["maturity_level"] is not None:
        ml = data["maturity_level"]
        if not isinstance(ml, str) or ml not in MATURITY_LEVELS:
            errs.append(
                f"[FR-26.invalid_maturity_level] '{sid}' has invalid maturity_level {ml!r}; "
                f"expected one of {list(MATURITY_LEVELS)}"
            )
    if "completed_gates" in data and data["completed_gates"] is not None:
        gates = data["completed_gates"]
        if not isinstance(gates, list):
            errs.append(f"[FR-26.invalid_gate] '{sid}' completed_gates must be a list")
        else:
            for idx, g in enumerate(gates):
                if isinstance(g, str):
                    if not g.strip():
                        errs.append(f"[FR-26.invalid_gate] '{sid}' completed_gates[{idx}] must be non-empty")
                elif isinstance(g, dict):
                    gn = g.get("gate")
                    if not isinstance(gn, str) or not gn.strip():
                        errs.append(f"[FR-26.invalid_gate] '{sid}' completed_gates[{idx}] dict requires non-empty 'gate'")
                else:
                    errs.append(f"[FR-26.invalid_gate] '{sid}' completed_gates[{idx}] must be string or object with 'gate'")
    return errs


def list_subsystem_maturity(st):
    """Return sorted list of entities carrying maturity_level or completed_gates."""
    ents = st.get("entities") or {}
    out = []
    for sid, ent in sorted(ents.items()):
        if not isinstance(ent, dict):
            continue
        d = ent.get("data") or {}
        if "maturity_level" in d or "completed_gates" in d:
            out.append({
                "subject": sid,
                "kind": ent.get("kind"),
                "title": ent.get("title"),
                "status": ent.get("status"),
                "maturity_level": d.get("maturity_level"),
                "completed_gates": d.get("completed_gates") or [],
            })
    return out
