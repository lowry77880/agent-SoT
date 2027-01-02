"""FR-22 principal binding & bypass audit log, plus FR-26 subsystem maturity (stdlib only)."""
import hashlib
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
TIER_DATA_KEYS = ("approval_tier", "governance_tier", "criticality", "safety_critical", "commercial_commitment")

_PRINCIPAL_LOCAL = threading.local()


def get_principal_context():
    """Return current thread-local bound principal context dict (or empty dict)."""
    ctx = getattr(_PRINCIPAL_LOCAL, "ctx", None)
    return dict(ctx) if isinstance(ctx, dict) else {}


def set_principal_context(principal_type=None, assurance=None, party=None, actor=None, role=None, roles=None, token_id=None, known_parties=None, known_actors=None, external_system=None):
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
    if roles is not None:
        ctx["roles"] = tuple(roles)
    if token_id is not None:
        ctx["token_id"] = token_id
    if known_parties is not None:
        ctx["known_parties"] = tuple(known_parties)
    if known_actors is not None:
        ctx["known_actors"] = tuple(known_actors)
    if external_system is not None:
        ctx["external_system"] = str(external_system).strip()
    _PRINCIPAL_LOCAL.ctx = ctx


def clear_principal_context():
    """Reset thread-local principal context and actor_assurance to default self_asserted."""
    _PRINCIPAL_LOCAL.ctx = {}
    core.set_actor_assurance("self_asserted")


def apply_principal_defaults(event):
    """Enforce bound principal identity onto an event being sealed (never trust forged fields)."""
    ctx = get_principal_context()
    if ctx.get("actor_assurance") == "token_bound":
        if ctx.get("actor"): event["actor"] = ctx["actor"]
        _broles = ctx.get("roles") or ((ctx["role"],) if ctx.get("role") else ())
        if _broles and event.get("role") not in _broles:
            event["role"] = ctx["role"]
        if ctx.get("principal_type"): event["principal_type"] = ctx["principal_type"]
        if ctx.get("party"): event["party"] = ctx["party"]
        event["actor_assurance"] = "token_bound"
        bound_ext = ctx.get("external_system")
        p = event.get("payload") if isinstance(event.get("payload"), dict) else {}
        claimed_ext = event.get("external_system") or p.get("external_system")
        if bound_ext:
            if claimed_ext and str(claimed_ext).strip() != bound_ext:
                raise SotError(
                    f"[INV-04.external_system_principal_mismatch] claimed external_system '{claimed_ext}' "
                    f"does not match authenticated external system principal '{bound_ext}'"
                )
            event["external_system"] = bound_ext
        elif claimed_ext and event.get("type") != "external_system.registered":
            raise SotError(
                f"[INV-04.external_system_principal_mismatch] payload claims external_system '{claimed_ext}' "
                "but authenticated principal is not bound to that external system"
            )
    else:
        event["actor_assurance"] = "self_asserted"
        if event.get("principal_type") == "human":
            event.pop("principal_type", None)
    return event


def apply_revocation_event(st, ev):
    """Replay a hash-chained principal.revoked event into state['revoked_principals']."""
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    rec = {
        "event_id": ev.get("event_id"),
        "timestamp": ev.get("timestamp"),
        "event": "PRINCIPAL_REVOKED",
        "revoked_actor": p.get("revoked_actor") or ev.get("subject"),
        "revoked_token_hashes": list(p.get("revoked_token_hashes") or []),
        "revoked_by": ev.get("actor"),
        "revoked_by_role": ev.get("role"),
        "revoked_by_principal_type": ev.get("principal_type") or "self_asserted",
        "reason": p.get("reason") or ev.get("rationale") or "credential revoked",
        "hash_chained": True,
    }
    st.setdefault("revoked_principals", []).append(rec)


def revocation_log_path(root=None):
    r = root or core.ROOT
    return os.path.join(r, "events", "revoked_principals.jsonl")


def token_digest(token):
    return hashlib.sha256(str(token).encode("utf-8")).hexdigest()


def read_legacy_revocation_sidefile(root=None):
    """Read legacy unhashed revocation records from events/revoked_principals.jsonl (if any)."""
    path = revocation_log_path(root)
    if not os.path.isfile(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if s:
                out.append(json.loads(s))
    return out


def read_revoked_principals(root=None, st=None):
    """Read all revocation records from the hash-chained ledger (plus any legacy side-file entries)."""
    out = []
    if st is not None:
        out.extend(st.get("revoked_principals") or [])
    else:
        r = root or core.ROOT
        log_p = os.path.join(r, "events", "events.jsonl")
        if os.path.isfile(log_p):
            try:
                cur_st = core.cached_state() if (root is None or os.path.abspath(r) == os.path.abspath(core.ROOT)) else core.replay(core.load_events(log_p))
                out.extend(cur_st.get("revoked_principals") or [])
            except Exception:
                pass
    seen = {(r.get("revoked_actor"), tuple(r.get("revoked_token_hashes") or [])) for r in out}
    for leg in read_legacy_revocation_sidefile(root):
        key = (leg.get("revoked_actor"), tuple(leg.get("revoked_token_hashes") or []))
        if key not in seen:
            out.append(leg)
            seen.add(key)
    return out


def is_principal_revoked(token=None, actor=None, root=None, st=None):
    """Return matching revocation record if token or actor has been revoked, else None."""
    tdig = token_digest(token) if token else None
    for rec in read_revoked_principals(root=root, st=st):
        hashes = rec.get("revoked_token_hashes") or []
        if rec.get("revoked_token_hash"):
            hashes = list(hashes) + [rec["revoked_token_hash"]]
        if tdig and tdig in hashes:
            return rec
        if actor and rec.get("revoked_actor") and rec.get("revoked_actor") == actor:
            return rec
    return None


def revoke_principal(actor=None, token=None, principals_file=None, reason="",
                     revoker_actor=None, revoker_role=None, root=None):
    """Revoke an agent/principal credential via a hash-chained principal.revoked event (requires token-bound human admin/reviewer)."""
    if not actor and not token:
        raise SotError("[FR-22.revocation_target_required] revoke requires --target-actor or --target-token")
    ctx = get_principal_context()
    eff_role = ctx.get("role") or revoker_role or "observer"
    eff_actor = ctx.get("actor") or revoker_actor or f"{eff_role}-cli"
    eff_ptype = ctx.get("principal_type")
    eff_assur = ctx.get("actor_assurance") or core.get_actor_assurance()
    is_human_auth = (eff_ptype == "human" and eff_assur == "token_bound" and eff_role in ("admin", "reviewer"))
    if not is_human_auth:
        msg = (
            f"[FR-22.revocation_unauthorized] principal '{eff_actor}' "
            f"(role={eff_role!r}, principal_type={eff_ptype!r}, assurance={eff_assur!r}) is not authorized to revoke credentials; "
            f"requires token-bound human admin or reviewer"
        )
        log_bypass_attempt(
            "FR-22.revocation_unauthorized",
            {"type": "principal.revoked", "subject": actor or "token", "actor": eff_actor,
             "role": eff_role, "principal_type": eff_ptype or "agent", "actor_assurance": eff_assur},
            msg,
            root=root,
        )
        raise SotError(msg)

    hashes = []
    resolved_actor = actor
    if token:
        hashes.append(token_digest(token))
    if principals_file and os.path.isfile(principals_file):
        from .mcp_http import load_principals
        principals = load_principals(principals_file)
        for tok, info in principals.items():
            if token and tok == token and not resolved_actor:
                resolved_actor = info.get("actor")
            if actor and info.get("actor") == actor:
                d = token_digest(tok)
                if d not in hashes:
                    hashes.append(d)

    clean_reason = (reason or "").strip() or "credential revoked"
    ev = {
        "type": "principal.revoked",
        "subject": resolved_actor or f"token:{hashes[0][:12]}",
        "actor": eff_actor,
        "role": eff_role,
        "timestamp": now_iso(),
        "rationale": clean_reason,
        "evidence": [],
        "parents": [],
        "input_set": None,
        "status": "Verified",
        "payload": {
            "revoked_actor": resolved_actor,
            "revoked_token_hashes": hashes,
            "reason": clean_reason,
        },
    }
    from .schema_check import append_event
    sealed = append_event(ev)
    return {
        "event_id": sealed.get("event_id"),
        "hash": sealed.get("hash"),
        "timestamp": sealed.get("timestamp"),
        "event": "PRINCIPAL_REVOKED",
        "revoked_actor": resolved_actor,
        "revoked_token_hashes": hashes,
        "revoked_by": eff_actor,
        "revoked_by_role": eff_role,
        "revoked_by_principal_type": eff_ptype,
        "reason": clean_reason,
        "hash_chained": True,
    }


def resolve_token_principal(principals_file, token, claimed_actor=None, claimed_role=None, root=None):
    """Resolve a bearer token against a server-side principals JSON file (fail-closed)."""
    from .mcp_http import load_principals
    principals = load_principals(principals_file)
    info = principals.get(token)
    if not info:
        raise SotError("[FR-22.invalid_principal_token] [FR-22.auth_required] token not found in principals file (fail-closed)")
    rev_rec = is_principal_revoked(token=token, actor=info.get("actor"), root=root)
    if info.get("revoked") is True or rev_rec is not None:
        reason = (rev_rec.get("reason") if isinstance(rev_rec, dict) else None) or "marked revoked in principals file"
        msg = f"[FR-22.principal_revoked] principal token for '{info['actor']}' has been revoked ({reason}) (fail-closed)"
        log_bypass_attempt(
            "FR-22.principal_revoked",
            {"type": "auth.token", "subject": info["actor"], "actor": info["actor"],
             "role": info["role"], "principal_type": info.get("principal_type", "agent"),
             "actor_assurance": "token_bound"},
            msg,
            root=root,
        )
        raise SotError(msg)
    allowed_roles = tuple(info.get("roles") or (info["role"],))
    if claimed_role is not None and str(claimed_role) not in allowed_roles:
        _sec = " [FR-22.human_principal_required]" if (info.get("principal_type") != "human" and str(claimed_role) in ("approver", "qualifier", "admin")) else " [FR-22.authority_role_denied]"
        raise SotError(
            f"[FR-22.identity_binding]{_sec} claimed role '{claimed_role}' does not match "
            f"token-bound principal role(s) {list(allowed_roles)}"
        )
    if claimed_actor is not None and str(claimed_actor) != info["actor"]:
        raise SotError(
            f"[FR-22.identity_binding] claimed actor '{claimed_actor}' does not match "
            f"token-bound principal actor '{info['actor']}'"
        )
    out = dict(info)
    out["roles"] = allowed_roles
    if claimed_role is not None:
        out["role"] = str(claimed_role)
    out["known_parties"] = sorted({v.get("party") for v in principals.values() if isinstance(v, dict) and v.get("party")})
    out["known_actors"] = sorted({v.get("actor") for v in principals.values() if isinstance(v, dict) and v.get("actor")})
    return out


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


def unwrap_tier_value(val, _depth=0):
    """Unwrap candidate/stage envelopes to the underlying governing value (defense in depth)."""
    if _depth > 6 or not isinstance(val, dict):
        return val
    if val.get("posture") == "candidate":
        return None
    if isinstance(val.get("candidates"), list) and ("governing_value" in val or "stages" in val):
        if "governing_value" in val:
            return unwrap_tier_value(val.get("governing_value"), _depth + 1)
    if isinstance(val.get("$candidates"), list):
        if "value" in val:
            return unwrap_tier_value(val.get("value"), _depth + 1)
        if "governing" in val:
            return unwrap_tier_value(val.get("governing"), _depth + 1)
        return None
    if isinstance(val.get("stages"), dict) and "governing" in val:
        gov_stage = val.get("governing")
        entry = val["stages"].get(gov_stage)
        if isinstance(entry, dict) and "value" in entry:
            return unwrap_tier_value(entry.get("value"), _depth + 1)
        return unwrap_tier_value(entry, _depth + 1)
    return val


def ent_human_trigger(ent, authority_policy_mode="off"):
    """Return human-readable reason why ent requires a human principal, or None."""
    if not isinstance(ent, dict):
        return None
    d = ent.get("data") or {}
    for k in ("approval_tier", "governance_tier", "criticality"):
        raw = unwrap_tier_value(d.get(k))
        val = str(raw if raw is not None else "").strip().lower()
        if val in HUMAN_REQUIRED_TIERS:
            return f"data.{k}='{val}'"
    if unwrap_tier_value(d.get("safety_critical")) is True:
        return "data.safety_critical=true"
    if unwrap_tier_value(d.get("commercial_commitment")) is True:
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
    if ptype != "human" and not (bool(ev.get("test_mode")) and ev.get("type") not in ("store.test_mode_declared", "store.experimental_enabled", "view.exported_external")):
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


def is_http_principal_revoked(matched, token):
    """Return True (and log bypass) if an HTTP bearer token principal has been revoked."""
    if matched.get("revoked") is True or is_principal_revoked(token=token, actor=matched.get("actor")) is not None:
        log_bypass_attempt(
            "FR-22.principal_revoked",
            {"type": "mcp.http_auth", "subject": matched.get("actor"), "actor": matched.get("actor"),
             "role": matched.get("role"), "principal_type": matched.get("principal_type", "agent"),
             "actor_assurance": "token_bound"},
            f"[FR-22.principal_revoked] HTTP bearer token for '{matched.get('actor')}' has been revoked",
        )
        return True
    return False


def check_tier_protection_for_event(ev, sid, t, p, before, after, new_status, old_status, pol_mode, tier_protection, emit):
    """Reject candidate-wrapped tier keys (Round 5 CRITICAL) and enforce tier_protection."""
    if t in ("entity.created", "entity.revised") and isinstance(p.get("data"), dict):
        from .claims import is_candidate_envelope, is_field_with_candidates
        p_data = p.get("data") or {}
        for tier_key in TIER_DATA_KEYS:
            if tier_key in p_data:
                tv = p_data.get(tier_key)
                if is_candidate_envelope(tv) or is_field_with_candidates(tv) or (isinstance(tv, dict) and "$candidates" in tv):
                    emit(
                        "FR-22.tier_key_candidate_forbidden",
                        f"[FR-22.tier_key_candidate_forbidden] tier field '{tier_key}' on '{sid}' cannot be written with candidate posture",
                    )

    if tier_protection and t == "entity.revised" and before is not None and after is not None:
        from .gov_rules import _is_candidate_only_revision
        cand_only = _is_candidate_only_revision(before, p, new_status, old_status)
        if not cand_only:
            b_tags = {str(x).strip().lower() for x in (before.get("tags") or [])} & HUMAN_REQUIRED_TIERS
            a_tags = {str(x).strip().lower() for x in (after.get("tags") or [])} & HUMAN_REQUIRED_TIERS
            if b_tags and not (b_tags <= a_tags):
                removed = sorted(b_tags - a_tags)
                for code, msg in check_human_principal(ev, sid, f"strip/downgrade tier tag {removed}", trigger=f"tag '{removed[0]}'"):
                    emit(code, msg)
            if ent_requires_human(before, authority_policy_mode=pol_mode) and not ent_requires_human(after, authority_policy_mode=pol_mode):
                trig = ent_human_trigger(before, authority_policy_mode=pol_mode) or "governance_tier"
                for code, msg in check_human_principal(ev, sid, "strip/downgrade governance tier", trigger=trig):
                    emit(code, msg)
            elif ent_requires_human(before, authority_policy_mode=pol_mode):
                b_data, a_data = before.get("data") or {}, after.get("data") or {}
                for tier_key in TIER_DATA_KEYS:
                    b_raw, a_raw = b_data.get(tier_key), a_data.get(tier_key)
                    if b_raw != a_raw or unwrap_tier_value(b_raw) != unwrap_tier_value(a_raw):
                        trig = ent_human_trigger(before, authority_policy_mode=pol_mode) or f"data.{tier_key}"
                        for code, msg in check_human_principal(ev, sid, f"modify {tier_key}", trigger=trig):
                            emit(code, msg)
