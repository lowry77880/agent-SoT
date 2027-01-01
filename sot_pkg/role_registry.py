"""Single canonical role registry for agent-SoT (no role enums in JSON/MCP schemas)."""

DEFAULT_GENERIC_ROLES = ("admin", "contributor", "reviewer", "observer")
DEFAULT_V3_ROLES = ("admin", "approver", "qualifier", "reviewer", "contributor", "observer")

DEFAULT_POLICY_ADMIN_ROLES = frozenset({"owner", "architect", "governance", "admin", "lead"})
DEFAULT_REVIEWER_ADMIN_ROLES = frozenset({"admin", "reviewer"})

APPROVER_PERMISSIONS = frozenset({"discover", "read", "propose", "view", "verify", "promote"})
QUALIFIER_PERMISSIONS = frozenset({"discover", "read", "propose", "view", "verify"})

DEFAULT_APPROVER_ROLES = frozenset({"approver", "admin", "reviewer"})
DEFAULT_VERIFIER_ROLES = frozenset({"approver", "admin", "reviewer", "qualifier"})
DEFAULT_REVIEW_ROLES = frozenset({"approver", "admin", "reviewer"})

STRICT_HUMAN_GATE_EVENTS = frozenset({
    "approval.recorded",
    "vv.recorded",
    "review.approved",
    "review.issued",
    "review.assumption_dispositioned",
})


def authorized_roles_for_gate(op, st=None):
    """Single canonical role-set lookup for approve/verify/review gates."""
    pol = (st.get("policy") if isinstance(st, dict) and isinstance(st.get("policy"), dict) else None) or {}
    if op == "approve":
        roles = set(DEFAULT_APPROVER_ROLES)
        gr = pol.get("governed_reads") if isinstance(pol.get("governed_reads"), dict) else {}
        if isinstance(gr.get("acceptor_roles"), list):
            roles.update(str(r).strip() for r in gr["acceptor_roles"] if str(r or "").strip())
        if isinstance(pol.get("policy_admins"), list):
            roles.update(str(r).strip() for r in pol["policy_admins"] if str(r or "").strip())
        return frozenset(roles)
    if op == "verify":
        roles = set(DEFAULT_VERIFIER_ROLES)
        cq = pol.get("calculator_qualification") if isinstance(pol.get("calculator_qualification"), dict) else {}
        if isinstance(cq.get("qualifier_roles"), list):
            roles.update(str(r).strip() for r in cq["qualifier_roles"] if str(r or "").strip())
        return frozenset(roles)
    if op == "review":
        roles = set(DEFAULT_REVIEW_ROLES)
        gr = pol.get("governed_reads") if isinstance(pol.get("governed_reads"), dict) else {}
        if isinstance(gr.get("acceptor_roles"), list):
            roles.update(str(r).strip() for r in gr["acceptor_roles"] if str(r or "").strip())
        return frozenset(roles)
    return frozenset()


def enforce_strict_gate_authorization(st, ev, scope, ptype, assurance, gov_store, check_human_fn, emit_fn):
    """Enforce token-bound human + single role registry for approve/verify/review on governed or v3 stores (unless test_mode)."""
    t = ev.get("type")
    if t not in STRICT_HUMAN_GATE_EVENTS:
        return
    from .v3_registry import is_v3_store
    from .test_mode import is_test_mode
    from . import core
    _mdoc = None
    try:
        _mdoc = core.manifest()
    except Exception:
        pass
    if not (gov_store or is_v3_store(st, _mdoc)):
        return
    sid, role = ev.get("subject"), ev.get("role")
    gate_op = "approve" if t == "approval.recorded" else ("verify" if t == "vv.recorded" else "review")
    if not is_test_mode(st):
        if ptype != "human" or assurance != "token_bound":
            for code, msg in check_human_fn(ev, sid, f"{t} ({scope})", trigger=f"authority_table:{t}"):
                emit_fn(code, msg)
    gate_roles = authorized_roles_for_gate(gate_op, st=st)
    if role not in gate_roles:
        emit_fn(
            "FR-22.authority_role_denied",
            f"[FR-22.authority_role_denied] role '{role}' cannot perform '{t}' on '{sid}' ({scope}); allowed={sorted(gate_roles)}",
        )


def default_init_roles(v3=False):
    return list(DEFAULT_V3_ROLES if v3 else DEFAULT_GENERIC_ROLES)


def registered_roles(mdoc=None, st=None, include_system=True):
    """Return the ordered list of valid roles for a store from manifest + store policy + registry defaults."""
    m = mdoc if isinstance(mdoc, dict) else {}
    raw = m.get("roles")
    is_v3 = bool(m.get("v3_enabled")) or (
        isinstance(st, dict) and bool(st.get("v3_enabled") or (isinstance(st.get("v3_governed_reads"), dict) and st["v3_governed_reads"].get("enabled")))
    )
    if isinstance(raw, list) and raw:
        base = [r for r in raw if isinstance(r, str) and r]
    else:
        base = list(DEFAULT_V3_ROLES if is_v3 else DEFAULT_GENERIC_ROLES)

    out = []
    for r in base:
        if r == "system" and not include_system:
            continue
        if r not in out:
            out.append(r)

    # On v3 stores, always include governed_reads acceptor_roles (default: approver, admin)
    if is_v3:
        pol = (st.get("policy") if isinstance(st, dict) and isinstance(st.get("policy"), dict) else None) or {}
        gr_pol = pol.get("governed_reads") if isinstance(pol.get("governed_reads"), dict) else {}
        acc_roles = gr_pol.get("acceptor_roles") if isinstance(gr_pol.get("acceptor_roles"), list) and gr_pol.get("acceptor_roles") else ("approver", "admin")
        cq_pol = pol.get("calculator_qualification") if isinstance(pol.get("calculator_qualification"), dict) else {}
        qual_roles = cq_pol.get("qualifier_roles") if isinstance(cq_pol.get("qualifier_roles"), list) and cq_pol.get("qualifier_roles") else ("qualifier",)
        for r in list(acc_roles) + list(qual_roles):
            rs = str(r or "").strip()
            if rs and rs not in out and (include_system or rs != "system"):
                out.append(rs)

    # Include any roles explicitly referenced in store policy rules or policy_admins
    if isinstance(st, dict) and isinstance(st.get("policy"), dict):
        pol = st["policy"]
        for r in (pol.get("policy_admins") or []):
            rs = str(r or "").strip()
            if rs and rs not in out and (include_system or rs != "system"):
                out.append(rs)

    if include_system and "system" not in out:
        out.append("system")
    return out


def validate_event_role(role, base_st=None, mdoc=None):
    """Validate an event's acting role against the single role registry; raise GATE.unknown_role if unknown."""
    from .core import SotError
    r = str(role or "").strip()
    known = registered_roles(mdoc=mdoc, st=base_st, include_system=True)
    if not r or r not in known:
        public_known = [k for k in known if k != "system"]
        raise SotError(
            f"[GATE.unknown_role] unknown role '{r}'. Known roles: {', '.join(public_known)}"
        )
    return r


STRICT_HUMAN_GATE_EVENTS = frozenset({
    "approval.recorded",
    "vv.recorded",
    "review.approved",
    "review.issued",
    "review.assumption_dispositioned",
})
