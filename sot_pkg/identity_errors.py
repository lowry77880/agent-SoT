"""Specific authorization errors for authenticated agents whose claims also fail identity binding."""
import json

from .core import SotError


def _obj(v):
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except ValueError:
            return {}
    return v if isinstance(v, dict) else {}


def specific_agent_error(st, ev, actor, principal_type, *, actor_mismatch=False):
    """Return (code, message), or None when the original identity-binding error applies."""
    if principal_type != "agent" or not isinstance(st, dict) or not isinstance(ev, dict):
        return None
    t = ev.get("type")
    if not isinstance(t, str):
        return None
    p = _obj(ev.get("payload"))
    if t == "calculator.qualified":
        sid = ev.get("subject") or p.get("calculator_id")
        cqs = st.get("v3_calc_qual") or {}
        calcs = cqs.get("calculators") or {}
        c = calcs.get(sid) if isinstance(sid, str) else None
        vers = (c or {}).get("versions") or {}
        v = vers.get(str(p.get("version") or "").strip())
        if isinstance(v, dict) and v.get("author") and actor and str(v["author"]).strip() == str(actor).strip():
            code = "INV-24.self_qualification_forbidden"
            return code, f"[{code}] author '{actor}' cannot qualify their own calculator version '{sid}@{p.get('version')}'"
    if actor_mismatch:
        return None
    from .signoff_registry import SIGNOFF_REGISTRY
    entry = SIGNOFF_REGISTRY.get(t) or {}
    cls = entry.get("class")
    if cls not in ("signoff", "human_only"):
        return None
    if entry.get("init_exempt") and p.get("mode") == "init":
        return None
    if cls == "signoff" and st.get("test_mode"):
        return None
    if cls == "signoff":
        from .v3_registry import is_v3_store
        from . import core
        try:
            mdoc = core.manifest()
        except Exception:
            mdoc = None
        if not st.get("governance_enabled") and not is_v3_store(st, mdoc):
            return None
    code = "FR-22.human_principal_required"
    return code, f"[{code}] {t} for '{ev.get('subject')}' requires principal_type='human', got 'agent' ('{actor}')"


def raise_cli_agent_error(a, pfile, tok):
    """Reclassify an early CLI binding rejection without allowing the rejected write."""
    from .core import cached_state
    from .mcp_http import load_principals
    info = load_principals(pfile).get(tok)
    if not isinstance(info, dict) or info.get("principal_type", "agent") != "agent":
        return
    actor = info.get("actor")
    claimed_actor = getattr(a, "actor", None)
    mismatch = claimed_actor is not None and str(claimed_actor) != actor
    t = getattr(a, "type", None)
    cmd = getattr(a, "cmd", None)
    payload = _obj(getattr(a, "payload", None)) or _obj(getattr(a, "data", None))
    evs = []
    if getattr(a, "cq_sub", None) == "qualify":
        evs.append({"type": "calculator.qualified", "subject": getattr(a, "calculator_id", None),
                    "payload": {"version": getattr(a, "version", None)}})
    elif cmd in ("propose", "append") or (t and hasattr(a, "subject")):
        ev = {"type": t, "subject": getattr(a, "subject", None), "payload": payload}
        evs.append(ev)
        batch = getattr(a, "batch", None)
        if isinstance(batch, str):
            try:
                batch = json.loads(batch)
            except ValueError:
                batch = None
        if isinstance(batch, list):
            evs.extend(e for e in batch if isinstance(e, dict))
    try:
        st = cached_state()
    except Exception:
        return
    for ev in evs:
        eactor = ev.get("actor")
        emismatch = mismatch or (eactor is not None and str(eactor) != actor)
        err = specific_agent_error(st, ev, actor, "agent", actor_mismatch=emismatch)
        if err:
            raise SotError(err[1])
