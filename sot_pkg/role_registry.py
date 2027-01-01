"""Single canonical role registry for agent-SoT (no role enums in JSON/MCP schemas)."""

DEFAULT_GENERIC_ROLES = ("admin", "contributor", "reviewer", "observer")
DEFAULT_V3_ROLES = ("admin", "approver", "qualifier", "reviewer", "contributor", "observer")

DEFAULT_POLICY_ADMIN_ROLES = frozenset({"owner", "architect", "governance", "admin", "lead"})
DEFAULT_REVIEWER_ADMIN_ROLES = frozenset({"admin", "reviewer"})

APPROVER_PERMISSIONS = frozenset({"discover", "read", "propose", "view", "verify", "promote"})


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
        qual_roles = cq_pol.get("qualifier_roles") if isinstance(cq_pol.get("qualifier_roles"), list) and cq_pol.get("qualifier_roles") else ("qualifier", "approver", "admin")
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
