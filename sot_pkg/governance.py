"""v1.7 Governance layer: authority & hierarchy, change management & baselines,
requirements traceability, specified-value provenance & document register,
approvals, and suspect-value propagation. Pure Python stdlib."""

import copy
import fnmatch
import json
import os

from . import core
from .core import SotError, short
from .waivers import (
    _iso_gt,
    evaluate_all_waivers,
    evaluate_waiver_state,
    is_violation_waived,
    render_waivers_data,
    render_waivers_md,
    waiver_matches_violation,
)

AUTHORITY_ACTIONS = (
    "assert",
    "supersede",
    "resolve_conflict",
    "approve_change",
    "waive_requirement",
    "approve",
    "baseline",
    "read", "verify_requirement", "remove", "connect", "layout", "source", "calculate", "view", "administer",
)

DEFAULT_SOURCE_TRUST_TIERS = (
    "regulator",
    "client_spec",
    "approved_design",
    "standard",
    "vendor_data",
    "calculated",
    "assumption",
)

CR_STATUSES = (
    "proposed",
    "assessed",
    "approved",
    "rejected",
    "implemented",
    "verified",
    "closed",
)

CR_TRANSITIONS = {
    "proposed": {"assessed", "approved", "rejected"},
    "assessed": {"approved", "rejected"},
    "approved": {"implemented", "rejected", "closed"},
    "rejected": {"proposed"},
    "implemented": {"verified", "closed"},
    "verified": {"closed"},
    "closed": set(),
}

REQ_STATUSES = ("draft", "approved", "superseded", "waived")
VERIFICATION_METHODS = ("analysis", "inspection", "test", "demonstration")
VERIFICATION_STATUSES = ("unverified", "passed", "failed", "waived")
APPROVAL_DECISIONS = ("approved", "rejected", "waived", "conditional")


class AuthorityError(SotError):
    """Raised when a write violates the store's declarative authority policy in enforce mode."""

    def __init__(self, subject, violations):
        self.subject = subject
        self.violations = list(violations)
        lines = [f"authority policy violation on {subject}:"]
        for v in self.violations:
            lines.append(f"  - {v['message']}")
        super().__init__("\n".join(lines))


class ChangeControlError(SotError):
    """Raised when a post-baseline revision lacks an approved change request in enforce mode."""

    def __init__(self, subject, violations):
        self.subject = subject
        self.violations = list(violations)
        lines = [f"change control violation on {subject}:"]
        for v in self.violations:
            lines.append(f"  - {v['message']}")
        super().__init__("\n".join(lines))


# ---------------------------------------------------------------------------
# 1. Authority & Hierarchy
# ---------------------------------------------------------------------------

def _as_list(val, default=("*",)):
    if val is None:
        return list(default)
    if isinstance(val, str):
        return [val]
    if isinstance(val, (list, tuple, set)):
        return [str(x) for x in val] if val else list(default)
    return list(default)


def _match_any(value, patterns):
    v = str(value)
    for pat in patterns:
        if pat == "*" or fnmatch.fnmatchcase(v, str(pat)):
            return True
    return False


def _normalize_sod(val):
    if val is True:
        return {"conflict_resolution": True, "change_approval": True, "waiver_approval": True}
    if isinstance(val, dict):
        return {
            "conflict_resolution": bool(val.get("conflict_resolution", False)),
            "change_approval": bool(val.get("change_approval", False)),
            "waiver_approval": bool(val.get("waiver_approval", False)),
        }
    return {"conflict_resolution": False, "change_approval": False, "waiver_approval": False}


def load_authority_policy(mdoc=None, root=None, st=None):
    """Load and normalize authority_policy: in-log policy.updated governs when present,
    falling back to manifest.json or authority_policy_file for legacy stores.

    Fails closed (raises AuthorityError) if a policy or policy file is configured in
    manifest.json but missing, unreadable, malformed, or declares an invalid mode.
    """
    from .policy import DEFAULT_POLICY_ADMIN_ROLES, active_policy_from_state
    base_root = root or core.ROOT
    if st is not None:
        in_log = active_policy_from_state(st)
        if in_log is not None:
            return in_log
    elif root is None and mdoc is None and os.path.isfile(core.LOG):
        try:
            in_log = active_policy_from_state(core.cached_state())
            if in_log is not None:
                return in_log
        except Exception:
            pass
    if mdoc is None:
        mp = os.path.join(base_root, "manifest.json")
        if os.path.isfile(mp):
            try:
                mdoc = core.read_json(mp)
            except (OSError, json.JSONDecodeError) as exc:
                raise AuthorityError("manifest", [{
                    "guard": "authority_policy",
                    "message": f"failed to read manifest.json: {exc}",
                }])
        else:
            mdoc = {}
    configured = False
    raw = None
    if isinstance(mdoc, dict):
        if "authority_policy" in mdoc and mdoc["authority_policy"] is not None:
            configured = True
            if not isinstance(mdoc["authority_policy"], dict):
                raise AuthorityError("manifest", [{
                    "guard": "authority_policy",
                    "message": "authority_policy in manifest.json must be a JSON object (fail-closed)",
                }])
            raw = mdoc["authority_policy"]
        elif "authority_policy_file" in mdoc and mdoc["authority_policy_file"] is not None:
            configured = True
            p = mdoc["authority_policy_file"]
            if not isinstance(p, str) or not p.strip():
                raise AuthorityError("manifest", [{
                    "guard": "authority_policy",
                    "message": "authority_policy_file in manifest.json must be a non-empty path (fail-closed)",
                }])
            fpath = p if os.path.isabs(p) else os.path.join(base_root, p)
            if not os.path.isfile(fpath):
                raise AuthorityError("manifest", [{
                    "guard": "authority_policy",
                    "message": f"configured authority_policy_file '{p}' does not exist (fail-closed)",
                }])
            try:
                raw = core.read_json(fpath)
            except (OSError, json.JSONDecodeError) as exc:
                raise AuthorityError("manifest", [{
                    "guard": "authority_policy",
                    "message": f"configured authority_policy_file '{p}' is unreadable or invalid JSON: {exc} (fail-closed)",
                }])
            if not isinstance(raw, dict):
                raise AuthorityError("manifest", [{
                    "guard": "authority_policy",
                    "message": f"configured authority_policy_file '{p}' must contain a JSON object (fail-closed)",
                }])
    if not configured:
        raw = {}
    raw_mode = raw.get("mode", "off")
    mode = str(raw_mode).lower()
    if mode not in ("off", "warn", "enforce"):
        raise AuthorityError("manifest", [{
            "guard": "authority_policy",
            "message": f"invalid authority_policy mode '{raw_mode}' (must be off, warn, or enforce; fail-closed)",
        }])
    tiers_raw = raw.get("source_trust_tiers")
    if isinstance(tiers_raw, list) and tiers_raw:
        tiers = []
        for item in tiers_raw:
            if isinstance(item, str):
                tiers.append(item)
            elif isinstance(item, dict) and item.get("tier"):
                tiers.append(str(item["tier"]))
    else:
        tiers = list(DEFAULT_SOURCE_TRUST_TIERS)
    rules = raw.get("rules") if isinstance(raw.get("rules"), list) else []
    read_scopes = raw.get("read_scopes") if isinstance(raw.get("read_scopes"), dict) else {}
    return {
        "source": "manifest",
        "mode": mode,
        "rules": rules,
        "read_scopes": read_scopes,
        "source_trust_tiers": tiers,
        "separation_of_duties": _normalize_sod(raw.get("separation_of_duties")),
        "allow_floor_waivers": bool(raw.get("allow_floor_waivers", False)),
        "policy_admins": raw.get("policy_admins") if isinstance(raw.get("policy_admins"), list) else sorted(DEFAULT_POLICY_ADMIN_ROLES),
    }


def _rule_matches(rule, role, action, kind, subject, field):
    if not isinstance(rule, dict):
        return False
    roles = _as_list(rule.get("role", rule.get("roles")), ("*",))
    if not _match_any(role, roles):
        return False
    actions = _as_list(rule.get("actions", rule.get("action")), ("*",))
    if not _match_any(action, actions):
        return False
    kinds = _as_list(rule.get("kinds", rule.get("kind")), ("*",))
    if not _match_any(kind, kinds):
        return False
    subjects = _as_list(rule.get("subjects", rule.get("subject")), ("*",))
    if not _match_any(subject, subjects):
        return False
    fields = _as_list(rule.get("fields", rule.get("field")), ("*",))
    if "principal_type" in rule:
        from .policy_actions import context_principal_type; return _match_any(field, fields) and rule["principal_type"] == context_principal_type()
    return _match_any(field, fields)


def check_action_allowed(policy, role, action, kind="*", subject="*", field="*"):
    """Evaluate declarative authority rules for (role, action, kind, subject, field)."""
    if not isinstance(policy, dict) or policy.get("mode") == "off":
        return True, ""
    rules = policy.get("rules") or []
    if not rules:
        return True, ""
    # Explicit deny always wins.
    for r in rules:
        if str(r.get("effect", "allow")).lower() == "deny":
            if _rule_matches(r, role, action, kind, subject, field):
                target = f"{kind}:{subject}" + (f".{field}" if field != "*" else "")
                return False, f"role '{role}' explicitly denied '{action}' on {target}"
    if role == "system":
        return True, ""
    from .policy_actions import _granting_rule
    for r in rules:
        if str(r.get("effect", "allow")).lower() != "deny":
            if _rule_matches(r, role, action, kind, subject, field) and _granting_rule(r):
                return True, ""
    target = f"{kind}:{subject}" + (f".{field}" if field != "*" else "")
    return False, f"role '{role}' is not authorized for '{action}' on {target}"


def _constraints_relaxed(prev_data, new_data):
    """Return True if new_data removes or numerically relaxes constraints vs prev_data."""
    if "constraints" not in new_data and "cases" not in new_data:
        return False
    old_cs = [c for c in (prev_data.get("constraints") or []) if isinstance(c, dict)]
    new_cs = [c for c in (new_data.get("constraints") or prev_data.get("constraints") or []) if isinstance(c, dict)]
    if len(new_cs) < len(old_cs):
        return True
    old_by_key = {(c.get("field"), c.get("op"), c.get("case")): c for c in old_cs}
    new_by_key = {(c.get("field"), c.get("op"), c.get("case")): c for c in new_cs}
    for key, oc in old_by_key.items():
        if key not in new_by_key:
            return True
        nc = new_by_key[key]
        op = oc.get("op")
        ov, nv = oc.get("value"), nc.get("value")
        if isinstance(ov, (int, float)) and isinstance(nv, (int, float)) and not isinstance(ov, bool) and not isinstance(nv, bool):
            if op in (">=", ">", "gte", "gt") and nv < ov:
                return True
            if op in ("<=", "<", "lte", "lt") and nv > ov:
                return True
    return False


def _entity_creator(e):
    vers = e.get("versions") if isinstance(e, dict) else None
    if isinstance(vers, dict) and "1" in vers:
        prov = vers["1"].get("provenance")
        if isinstance(prov, dict) and prov.get("actor"):
            return prov["actor"]
    prov = (e.get("provenance") or {}) if isinstance(e, dict) else {}
    return prov.get("actor")


def _conflict_actors_map(base_st):
    """Map (entity_id, field) -> actor who most recently marked that field conflicted."""
    out = {}
    for eid, e in (base_st.get("entities") or {}).items():
        vers = e.get("versions") or {}
        for vkey in sorted((int(k) for k in vers if str(k).isdigit())):
            vsnap = vers[str(vkey)]
            fp = vsnap.get("field_provenance") or {}
            act = (vsnap.get("provenance") or {}).get("actor")
            for fk, entry in fp.items():
                if isinstance(entry, dict) and entry.get("kind") == "conflicted" and act:
                    out[(eid, fk)] = act
    return out


def check_authority_events(base_st, sealed_events, mdoc=None, root=None):
    from .policy import check_policy_update_authority
    for _pev in sealed_events or ():
        if _pev.get("type") == "policy.updated":
            check_policy_update_authority(base_st, _pev, mdoc=mdoc)
    """Check a batch of events against authority_policy. Returns (errors, warnings)."""
    policy = load_authority_policy(mdoc=mdoc, root=root, st=base_st)
    mode = policy["mode"]
    if mode == "off" or not sealed_events:
        return [], []
    sod = policy.get("separation_of_duties") or {}
    has_rules = bool(policy["rules"])

    ent_kinds = {eid: e.get("kind", "entity") for eid, e in base_st.get("entities", {}).items()}
    ent_fp = {eid: copy.deepcopy(e.get("field_provenance") or {}) for eid, e in base_st.get("entities", {}).items()}
    ent_status = {eid: e.get("status") for eid, e in base_st.get("entities", {}).items()}
    ent_data = {eid: copy.deepcopy(e.get("data") or {}) for eid, e in base_st.get("entities", {}).items()}
    ent_creators = {eid: _entity_creator(e) for eid, e in base_st.get("entities", {}).items()}
    conflict_actors = _conflict_actors_map(base_st)
    floors = set(core.store_code_layers())

    viols = []

    def _add_viol(ev, action, subject, message, field=None, guard="authority_policy"):
        viols.append({
            "event_id": ev.get("event_id"),
            "subject": subject,
            "field": None if field == "*" else field,
            "role": ev.get("role"),
            "action": action,
            "guard": guard,
            "message": message,
        })

    def _check(ev, action, kind, subject, field="*"):
        if not has_rules:
            return
        ok, reason = check_action_allowed(policy, ev.get("role", ""), action, kind=kind, subject=subject, field=field)
        if not ok:
            _add_viol(ev, action, subject, reason, field=field)

    for ev in sealed_events:
        t = ev.get("type")
        sid = ev.get("subject", "")
        p = ev.get("payload") or {}
        actor = ev.get("actor")

        if t in ("project.defined", "entity.created", "requirement.defined", "decision.recorded"):
            default_kind = {"project.defined": "project", "requirement.defined": "requirement"}.get(t, "decision")
            kind = p.get("kind", default_kind)
            pdata = p.get("data") if isinstance(p.get("data"), dict) else {}
            pfp = p.get("field_provenance") if isinstance(p.get("field_provenance"), dict) else {}
            _check(ev, "assert", kind, sid, "*")
            if t == "decision.recorded" or p.get("resolves_conflict"):
                _check(ev, "resolve_conflict", kind, sid, "*")

            # Close M3 bypass: creating a CR already in approved/post-approval status
            if kind == "change_request":
                init_cr_status = pdata.get("cr_status")
                if init_cr_status in ("approved", "implemented", "verified", "closed"):
                    _check(ev, "approve_change", kind, sid, "cr_status")
                    if sod.get("change_approval"):
                        _add_viol(
                            ev, "approve_change", sid,
                            f"separation of duties: actor '{actor}' cannot create change_request '{sid}' already in status '{init_cr_status}'",
                            field="cr_status", guard="separation_of_duties",
                        )
            # Close W4 bypass: creating an already-waived requirement or waived verification
            if kind == "requirement":
                if str(pdata.get("req_status", "")).lower() == "waived":
                    _check(ev, "waive_requirement", kind, sid, "req_status")
                verif = pdata.get("verification")
                if isinstance(verif, dict) and str(verif.get("status", "")).lower() == "waived":
                    _check(ev, "waive_requirement", kind, sid, "verification")

            ent_kinds[sid] = kind
            ent_data[sid] = copy.deepcopy(pdata)
            ent_fp[sid] = copy.deepcopy(pfp)
            ent_status[sid] = ev.get("status")
            ent_creators[sid] = actor
            for fk, fv in pfp.items():
                if isinstance(fv, dict) and fv.get("kind") == "conflicted" and actor:
                    conflict_actors[(sid, fk)] = actor

        elif t == "entity.revised":
            kind = ent_kinds.get(sid, p.get("kind", "entity"))
            pdata = p.get("data") if isinstance(p.get("data"), dict) else {}
            pfp = p.get("field_provenance") if isinstance(p.get("field_provenance"), dict) else {}
            prev_data = ent_data.get(sid) or {}
            prev_fp = ent_fp.get(sid) or {}

            # Governance-specific CR transitions & widening protection (M3, C1, C7, M5)
            if kind == "change_request":
                old_s, new_s = prev_data.get("cr_status", "proposed"), pdata.get("cr_status")
                if new_s is not None and new_s != old_s:
                    allowed_next = CR_TRANSITIONS.get(old_s, set())
                    if new_s not in allowed_next:
                        _add_viol(ev, "approve_change", sid, f"invalid CR status transition on {sid}: '{old_s}' -> '{new_s}' (allowed: {sorted(allowed_next)})", field="cr_status", guard="cr_workflow")
                    if new_s == "approved":
                        _check(ev, "approve_change", kind, sid, "cr_status")
                        creator = ent_creators.get(sid) or prev_data.get("requester")
                        if sod.get("change_approval") and actor and creator and actor == creator:
                            _add_viol(ev, "approve_change", sid, f"separation of duties: actor '{actor}' cannot approve their own change request '{sid}'", field="cr_status", guard="separation_of_duties")
                if old_s in ("approved", "implemented", "verified", "closed"):
                    if "affected_targets" in pdata or "approved_fields" in pdata:
                        _check(ev, "approve_change", kind, sid, "affected_targets")

            # Governance-specific requirement waiver paths (W4)
            if kind == "requirement":
                if str(pdata.get("req_status", "")).lower() == "waived" and str(prev_data.get("req_status", "")).lower() != "waived":
                    _check(ev, "waive_requirement", kind, sid, "req_status")
                old_verif = prev_data.get("verification") if isinstance(prev_data.get("verification"), dict) else {}
                new_verif = pdata.get("verification") if isinstance(pdata.get("verification"), dict) else {}
                if str(new_verif.get("status", "")).lower() == "waived" and str(old_verif.get("status", "")).lower() != "waived":
                    _check(ev, "waive_requirement", kind, sid, "verification")
                if str(prev_data.get("req_status", "")).lower() == "approved" and _constraints_relaxed(prev_data, pdata):
                    _check(ev, "waive_requirement", kind, sid, "constraints")

            # Close M3 bypass + P4-1: pure candidate intake uses normal write ("assert"), governed edits use "supersede"
            from .candidate_ops import candidate_only_revision_fields
            is_pure_cand, cand_flds, gov_flds = candidate_only_revision_fields(ev, prev_data, prev_fp, prev_status=ent_status.get(sid))
            cand_set = set(cand_flds) if is_pure_cand else set()
            checked_fields = sorted(set(pdata.keys()) | set(pfp.keys())) or ["*"]
            if not is_pure_cand and "*" in gov_flds and "*" not in checked_fields:
                _check(ev, "supersede", kind, sid, "*")
            for fk in checked_fields:
                if fk in cand_set:
                    if has_rules and not (check_action_allowed(policy, ev.get("role", ""), "assert", kind=kind, subject=sid, field=fk)[0] or check_action_allowed(policy, ev.get("role", ""), "supersede", kind=kind, subject=sid, field=fk)[0]):
                        _check(ev, "assert", kind, sid, fk)
                else:
                    _check(ev, "supersede", kind, sid, fk)
                old_entry = prev_fp.get(fk) if isinstance(prev_fp.get(fk), dict) else {}
                new_entry = pfp.get(fk) if isinstance(pfp.get(fk), dict) else {}
                if old_entry.get("kind") == "conflicted" and new_entry.get("kind") and new_entry.get("kind") != "conflicted":
                    _check(ev, "resolve_conflict", kind, sid, fk)
                    if sod.get("conflict_resolution") and actor and conflict_actors.get((sid, fk)) == actor:
                        _add_viol(ev, "resolve_conflict", sid, f"separation of duties: actor '{actor}' cannot resolve conflict they introduced on {sid}.{fk}", field=fk, guard="separation_of_duties")

            merged_d = dict(prev_data)
            for k, v in pdata.items():
                if v is None:
                    merged_d.pop(k, None)
                else:
                    merged_d[k] = v
            ent_data[sid] = merged_d
            merged_fp = dict(prev_fp)
            for k, v in pfp.items():
                if v is None:
                    merged_fp.pop(k, None)
                else:
                    merged_fp[k] = v
                    if isinstance(v, dict) and v.get("kind") == "conflicted" and actor:
                        conflict_actors[(sid, k)] = actor
            ent_fp[sid] = merged_fp; ent_status[sid] = ev.get("status", ent_status.get(sid))

        elif t == "issue.resolved":
            _check(ev, "resolve_conflict", "issue", sid, "*")

        elif t == "approval.recorded":
            target_kind = ent_kinds.get(sid, "entity")
            decision = str(p.get("decision", "approved")).lower()
            _check(ev, "approve", target_kind, sid, "*")
            if target_kind == "change_request" and decision == "approved":
                _check(ev, "approve_change", target_kind, sid, "*")
                creator = ent_creators.get(sid) or (ent_data.get(sid) or {}).get("requester")
                if sod.get("change_approval") and actor and creator and actor == creator:
                    _add_viol(
                        ev, "approve_change", sid,
                        f"separation of duties: actor '{actor}' cannot approve their own change request '{sid}'",
                        guard="separation_of_duties",
                    )
            if target_kind == "requirement" and decision == "waived":
                _check(ev, "waive_requirement", target_kind, sid, "*")

        elif t == "waiver.granted":
            req_id = p.get("requirement") or sid
            _check(ev, "waive_requirement", "requirement", req_id, "*")
            req_d = ent_data.get(req_id) or {}
            # Floor-layer protection unless explicitly allowed by policy
            from .predicates import _layer_info
            _, is_floor = _layer_info(req_d, floors)
            if is_floor and not policy.get("allow_floor_waivers"):
                _add_viol(
                    ev, "waive_requirement", req_id,
                    f"requirement '{req_id}' is on a mandatory floor layer; waivers require allow_floor_waivers=true in authority_policy",
                    guard="floor_waiver_policy",
                )
            req_by = p.get("requested_by")
            if sod.get("waiver_approval") and actor and req_by and actor == req_by:
                _add_viol(
                    ev, "waive_requirement", req_id,
                    f"separation of duties: actor '{actor}' cannot approve a waiver they requested ('{sid}')",
                    guard="separation_of_duties",
                )

        elif t == "waiver.closed":
            req_id = ((base_st.get("waivers") or {}).get(sid) or {}).get("requirement") or sid
            if has_rules:
                ok_w, _ = check_action_allowed(policy, ev.get("role", ""), "waive_requirement", kind="requirement", subject=req_id, field="*")
                ok_a, _ = check_action_allowed(policy, ev.get("role", ""), "approve", kind="requirement", subject=req_id, field="*")
                ok_c, _ = check_action_allowed(policy, ev.get("role", ""), "approve_change", kind="change_request", subject="*", field="*")
                if not (ok_w or ok_a or ok_c):
                    _check(ev, "waive_requirement", "requirement", req_id, "*")

        elif t == "baseline.created":
            _check(ev, "baseline", "baseline", sid, "*")

        elif t == "suspect.confirmed":
            target_kind = ent_kinds.get(sid, "entity")
            fld = p.get("field") or "*"
            if has_rules:
                ok_s, _ = check_action_allowed(policy, ev.get("role", ""), "supersede", kind=target_kind, subject=sid, field=fld)
                ok_a, _ = check_action_allowed(policy, ev.get("role", ""), "approve", kind=target_kind, subject=sid, field=fld)
                if not (ok_s or ok_a):
                    _check(ev, "approve", target_kind, sid, fld)

    from .policy_actions import check_mapped_events; viols.extend(check_mapped_events(base_st, sealed_events, policy))
    if mode == "enforce":
        return viols, []
    return [], viols


def filter_read_scope(policy, role, entity_id, entity):
    """Apply role-scoped read filtering for context_pack.

    Returns (visible: bool, filtered_entity: dict | None, redacted_fields: int).
    """
    if not role or not isinstance(policy, dict):
        return True, entity, 0
    kind = entity.get("kind", "entity") if isinstance(entity, dict) else "entity"
    # Check explicit read deny rules in authority_policy.rules
    for r in policy.get("rules") or []:
        if str(r.get("effect", "allow")).lower() == "deny":
            if _rule_matches(r, role, "read", kind, entity_id, "*"):
                return False, None, 0

    scopes = policy.get("read_scopes") or {}
    scope = scopes.get(role)
    if not isinstance(scope, dict):
        return True, entity, 0

    deny_kinds = _as_list(scope.get("deny_kinds"), ())
    if deny_kinds and _match_any(kind, deny_kinds):
        return False, None, 0
    allow_kinds = _as_list(scope.get("allow_kinds"), ())
    if allow_kinds and not _match_any(kind, allow_kinds):
        return False, None, 0

    deny_subjects = _as_list(scope.get("deny_subjects"), ())
    if deny_subjects and _match_any(entity_id, deny_subjects):
        return False, None, 0
    allow_subjects = _as_list(scope.get("allow_subjects"), ())
    if allow_subjects and not _match_any(entity_id, allow_subjects):
        return False, None, 0

    deny_fields = _as_list(scope.get("deny_fields"), ())
    allow_fields = _as_list(scope.get("allow_fields"), ())
    if not deny_fields and not allow_fields:
        return True, entity, 0

    data = entity.get("data") if isinstance(entity.get("data"), dict) else {}
    fp = entity.get("field_provenance") if isinstance(entity.get("field_provenance"), dict) else {}
    new_data = {}
    new_fp = {}
    redacted = 0
    for k, v in data.items():
        if deny_fields and _match_any(k, deny_fields):
            redacted += 1
            continue
        if allow_fields and not _match_any(k, allow_fields):
            redacted += 1
            continue
        new_data[k] = v
        if k in fp:
            new_fp[k] = fp[k]
    out = dict(entity)
    out["data"] = new_data
    if fp:
        out["field_provenance"] = new_fp
    return True, out, redacted


def source_trust_rank(policy, source_ref, st=None):
    """Return (rank_index, tier_name) where lower rank_index = higher trust."""
    tiers = list((policy or {}).get("source_trust_tiers") or DEFAULT_SOURCE_TRUST_TIERS)
    doc_type = None
    doc_id = None
    if isinstance(source_ref, dict):
        doc_id = source_ref.get("document") or source_ref.get("ref")
        doc_type = source_ref.get("doc_type") or source_ref.get("tier")
    elif isinstance(source_ref, str):
        doc_id = source_ref
    if not doc_type and doc_id and isinstance(st, dict):
        doc_ent = st.get("entities", {}).get(doc_id)
        if doc_ent and doc_ent.get("kind") == "document":
            doc_type = (doc_ent.get("data") or {}).get("doc_type")
    if doc_type:
        dt = str(doc_type).lower()
        for idx, t in enumerate(tiers):
            if t.lower() == dt:
                return idx, t
    # Heuristic keyword fallback when source is a free-text citation
    txt = str(doc_id or source_ref or "").lower()
    keyword_map = (
        ("regulator", ("permit", "regulator", "code", "statute", "iecc", "epa", "osha", "hse")),
        ("client_spec", ("client", "owner_spec", "bod", "basis_of_design", "spec")),
        ("approved_design", ("approved", "issued_for", "ifc", "feed", "design_doc")),
        ("standard", ("iso", "asme", "astm", "ieee", "ansi", "api", "nfpa", "standard")),
        ("vendor_data", ("vendor", "brochure", "datasheet", "catalog", "quote")),
        ("calculated", ("calc", "simulation", "model", "derived")),
        ("assumption", ("assum", "estimate", "placeholder", "guess")),
    )
    for tier_name, kws in keyword_map:
        if any(kw in txt for kw in kws):
            for idx, t in enumerate(tiers):
                if t.lower() == tier_name:
                    return idx, t
    return len(tiers), "unclassified"


def suggest_conflict_resolutions(st, snap, mdoc=None):
    """Rank competing values on conflicted fields using source_trust_tiers."""
    policy = load_authority_policy(mdoc=mdoc)
    suggestions = []
    for eid in sorted((snap or {}).get("entities", {})):
        ent = snap["entities"][eid]
        fp = ent.get("field_provenance") if isinstance(ent, dict) else None
        if not isinstance(fp, dict):
            continue
        for fk in sorted(fp):
            entry = fp[fk]
            if not isinstance(entry, dict) or entry.get("kind") != "conflicted":
                continue
            comp = entry.get("competing") or []
            ranked = []
            for item in comp:
                src = item.get("source") if isinstance(item, dict) else item
                val = item.get("value") if isinstance(item, dict) else item
                rank, tier = source_trust_rank(policy, src, st=st)
                ranked.append({"value": val, "source": src, "tier": tier, "rank": rank})
            ranked.sort(key=lambda x: x["rank"])
            winner = ranked[0] if ranked else None
            suggestions.append({
                "subject": eid,
                "field": fk,
                "current_value": (ent.get("data") or {}).get(fk),
                "suggested": winner,
                "ranked": ranked,
            })
    return suggestions


# ---------------------------------------------------------------------------
# 2. Change Management, Baselines & Impact Analysis
# ---------------------------------------------------------------------------

def latest_baseline(st):
    """Return the most recent baseline dict by seq, or None."""
    bmap = st.get("baselines") or {}
    if not bmap:
        return None
    return max(bmap.values(), key=lambda b: (b.get("seq", 0), b.get("id", "")))


def load_active_baselines(st, mdoc=None):
    """Return all active baselines with effective change_control scopes (composable across disciplines)."""
    bmap = st.get("baselines") or {}
    if not bmap:
        return []
    manifest_cc = mdoc.get("change_control") if (isinstance(mdoc, dict) and isinstance(mdoc.get("change_control"), dict)) else {}
    active = []
    for bl in sorted(bmap.values(), key=lambda b: (b.get("seq", 0), b.get("id", ""))):
        if bl.get("retired"):
            continue
        bl_cc = bl.get("change_control") if isinstance(bl.get("change_control"), dict) else {}
        merged = dict(manifest_cc)
        if bl_cc.get("mode"):
            merged.update(bl_cc)
        mode = str(merged.get("mode", "off")).lower()
        if mode not in ("off", "warn", "enforce"):
            mode = "off"
        if mode == "off":
            continue
        active.append({
            "baseline_id": bl["id"],
            "baseline_seq": bl.get("seq"),
            "mode": mode,
            "kinds": _as_list(merged.get("kinds"), ("*",)),
            "fields": _as_list(merged.get("fields"), ("*",)),
            "subjects": _as_list(merged.get("subjects"), ("*",)),
            "discipline": merged.get("discipline") or bl.get("discipline"),
            "block_overlapping_crs": bool(merged.get("block_overlapping_crs", False)),
        })
    return active


def load_change_control(st, mdoc=None):
    """Resolve effective post-baseline change control summary (backward-compatible single dict + active_baselines)."""
    active = load_active_baselines(st, mdoc=mdoc)
    if not active:
        lb = latest_baseline(st)
        return {
            "mode": "off",
            "kinds": ["*"],
            "fields": ["*"],
            "subjects": ["*"],
            "baseline_id": lb["id"] if lb else None,
            "baseline_seq": lb.get("seq") if lb else None,
            "active_baselines": [],
        }
    modes = [a["mode"] for a in active]
    eff_mode = "enforce" if "enforce" in modes else "warn"
    last = active[-1]
    return {
        "mode": eff_mode,
        "kinds": last["kinds"],
        "fields": last["fields"],
        "subjects": last["subjects"],
        "baseline_id": last["baseline_id"],
        "baseline_seq": last["baseline_seq"],
        "active_baselines": active,
    }


def _cr_target_entries(cr_entity):
    """Return normalized list of (subject_pattern, field_patterns_or_none) for a CR."""
    data = (cr_entity.get("data") or {}) if isinstance(cr_entity, dict) else {}
    targets = data.get("affected_targets") or []
    approved_fields = data.get("approved_fields")
    entries = []
    for t in targets:
        if isinstance(t, str):
            f_pats = None
            if isinstance(approved_fields, dict) and t in approved_fields:
                f_pats = _as_list(approved_fields[t], ("*",))
            elif isinstance(approved_fields, list) and approved_fields:
                f_pats = [str(x) for x in approved_fields]
            entries.append((t, f_pats))
        elif isinstance(t, dict) and t.get("subject"):
            sub = str(t["subject"])
            tf = t.get("fields") if t.get("fields") is not None else t.get("field")
            f_pats = _as_list(tf, ("*",)) if tf is not None else None
            if f_pats is None:
                if isinstance(approved_fields, dict) and sub in approved_fields:
                    f_pats = _as_list(approved_fields[sub], ("*",))
                elif isinstance(approved_fields, list) and approved_fields:
                    f_pats = [str(x) for x in approved_fields]
            entries.append((sub, f_pats))
    return entries


def _cr_covers_subject(cr_entity, subject):
    entries = _cr_target_entries(cr_entity)
    if not entries:
        return True
    for pat, _ in entries:
        if pat == subject or fnmatch.fnmatchcase(subject, pat):
            return True
    return False


def _cr_covers_change(cr_entity, subject, changed_fields):
    """Return (ok, reason) verifying that cr_entity covers both subject and all changed_fields."""
    entries = _cr_target_entries(cr_entity)
    if not entries:
        return True, ""
    matching = [(pat, fpats) for (pat, fpats) in entries if pat == subject or fnmatch.fnmatchcase(subject, pat)]
    if not matching:
        return False, f"affected_targets does not include '{subject}'"
    if not changed_fields:
        return True, ""
    # If any matching target entry has explicit field restrictions, every changed field must be allowed
    if any(fpats is not None for _, fpats in matching):
        allowed_pats = []
        for _, fpats in matching:
            if fpats is None:
                return True, ""
            allowed_pats.extend(fpats)
        disallowed = [fk for fk in changed_fields if not _match_any(fk, allowed_pats)]
        if disallowed:
            return False, f"approved fields {allowed_pats} do not authorize modifying {disallowed} on '{subject}'"
    return True, ""


def _scopes_overlap(entries_a, entries_b):
    """Return list of overlapping (subject, field_desc) between two CR target entry lists."""
    overlaps = []
    for sa, fa in entries_a:
        for sb, fb in entries_b:
            sub_hit = (
                sa == sb
                or sa == "*"
                or sb == "*"
                or fnmatch.fnmatchcase(sa, sb)
                or fnmatch.fnmatchcase(sb, sa)
            )
            if not sub_hit:
                continue
            if fa is None or fb is None or "*" in fa or "*" in fb:
                overlaps.append({"subject": sa if sa != "*" else sb, "fields": fa or fb or ["*"]})
            else:
                shared = [x for x in fa if any(x == y or fnmatch.fnmatchcase(x, y) or fnmatch.fnmatchcase(y, x) for y in fb)]
                if shared:
                    overlaps.append({"subject": sa if sa != "*" else sb, "fields": sorted(set(shared))})
    return overlaps


def governance_summary(st, mdoc=None):
    """Return a compact governance summary for discover/schema orientation (F-20)."""
    if mdoc is None:
        try:
            mdoc = core.manifest()
        except Exception:
            mdoc = {}
    auth_mode = "off"
    sod_on = False
    try:
        pol = load_authority_policy(mdoc=mdoc)
        auth_mode = pol.get("mode", "off")
        sod = pol.get("separation_of_duties") or {}
        sod_on = any(bool(v) for v in sod.values())
    except AuthorityError:
        auth_mode = "error"
    cc = load_change_control(st, mdoc=mdoc)
    bls = []
    for bl in cc.get("active_baselines") or []:
        item = {"id": bl["baseline_id"], "mode": bl["mode"]}
        if bl.get("discipline"):
            item["discipline"] = bl["discipline"]
        if bl.get("subjects") and bl["subjects"] != ["*"]:
            item["subjects"] = bl["subjects"]
        if bl.get("kinds") and bl["kinds"] != ["*"]:
            item["kinds"] = bl["kinds"]
        bls.append(item)
    from .provenance import require_provenance_mode
    prov_mode = require_provenance_mode(mdoc) or "off"
    out = {
        "authority_policy": auth_mode,
        "change_control": cc.get("mode", "off"),
        "active_baselines": bls,
        "require_field_provenance": prov_mode,
    }
    if sod_on:
        out["separation_of_duties"] = True
    return out


def subject_change_control(st, subject, mdoc=None):
    """Return whether a subject is covered by one or more active change-control baselines (F-20)."""
    active_bls = load_active_baselines(st, mdoc=mdoc)
    if not active_bls:
        return {"under_change_control": False, "mode": "off", "baselines": []}
    ent = (st.get("entities") or {}).get(subject)
    if not ent:
        return {"under_change_control": False, "mode": "off", "baselines": []}
    kind = ent.get("kind", "entity")
    if kind == "change_request":
        return {"under_change_control": False, "mode": "off", "baselines": []}
    matched = []
    for bl in active_bls:
        if not _match_any(kind, bl["kinds"]):
            continue
        if not _match_any(subject, bl["subjects"]):
            continue
        matched.append(bl)
    if not matched:
        return {"under_change_control": False, "mode": "off", "baselines": []}
    mode = "enforce" if any(b["mode"] == "enforce" for b in matched) else "warn"
    return {
        "under_change_control": True,
        "mode": mode,
        "baselines": [b["baseline_id"] for b in matched],
    }


def detect_overlapping_crs(st, candidate_cr=None):
    """Detect overlapping open change requests on the same target/field."""
    open_statuses = {"proposed", "assessed", "approved"}
    ents = st.get("entities") or {}
    open_crs = []
    for eid, e in sorted(ents.items()):
        if e.get("kind") != "change_request":
            continue
        cstatus = (e.get("data") or {}).get("cr_status", "proposed")
        if cstatus in open_statuses:
            open_crs.append((eid, cstatus, _cr_target_entries(e)))
    if candidate_cr is not None:
        cid, cstatus, centries = candidate_cr
        if cstatus in open_statuses:
            open_crs = [x for x in open_crs if x[0] != cid]
            open_crs.append((cid, cstatus, centries))
            open_crs.sort(key=lambda x: x[0])

    overlaps = []
    for i in range(len(open_crs)):
        id_a, st_a, ent_a = open_crs[i]
        if not ent_a:
            continue
        for j in range(i + 1, len(open_crs)):
            id_b, st_b, ent_b = open_crs[j]
            if not ent_b:
                continue
            hits = _scopes_overlap(ent_a, ent_b)
            if hits:
                overlaps.append({
                    "cr_a": id_a,
                    "cr_a_status": st_a,
                    "cr_b": id_b,
                    "cr_b_status": st_b,
                    "overlaps": hits,
                })
    return overlaps


def check_change_control_events(base_st, sealed_events, mdoc=None):
    """Enforce approved CR references across all active composable baselines."""
    active_bls = load_active_baselines(base_st, mdoc=mdoc)
    if not active_bls or not sealed_events:
        return [], []
    errs = []
    warns = []
    ents = base_st.get("entities") or {}
    cr_states = {
        eid: (e.get("data") or {}).get("cr_status")
        for eid, e in ents.items()
        if e.get("kind") == "change_request"
    }
    cr_ents = {
        eid: copy.deepcopy(e)
        for eid, e in ents.items()
        if e.get("kind") == "change_request"
    }
    block_overlap = any(bl.get("block_overlapping_crs") for bl in active_bls)

    for ev in sealed_events:
        t = ev.get("type")
        sid = ev.get("subject", "")
        p = ev.get("payload") or {}

        # Track CR creations / revisions and detect overlapping open CRs (C2)
        if t == "entity.created" and p.get("kind") == "change_request":
            pdata = p.get("data") or {}
            cstatus = pdata.get("cr_status", "proposed")
            cr_states[sid] = cstatus
            cand_ent = {"id": sid, "kind": "change_request", "data": pdata}
            cr_ents[sid] = cand_ent
            ov = [
                o for o in detect_overlapping_crs(base_st, candidate_cr=(sid, cstatus, _cr_target_entries(cand_ent)))
                if o["cr_a"] == sid or o["cr_b"] == sid
            ]
            for o in ov:
                other = o["cr_b"] if o["cr_a"] == sid else o["cr_a"]
                msg = f"overlapping open change request: '{sid}' overlaps with '{other}' on {o['overlaps']}"
                rec = {"event_id": ev.get("event_id"), "subject": sid, "guard": "overlapping_cr", "message": msg}
                (errs if block_overlap else warns).append(rec)
            continue

        if t == "entity.revised" and sid in cr_states:
            pdata = p.get("data") or {}
            if "cr_status" in pdata:
                cr_states[sid] = pdata["cr_status"]
            if sid in cr_ents:
                merged_d = dict(cr_ents[sid].get("data") or {})
                merged_d.update(pdata)
                cr_ents[sid]["data"] = merged_d
            continue

        if t != "entity.revised":
            continue
        ent = ents.get(sid)
        if not ent:
            continue
        kind = ent.get("kind", "entity")
        if kind == "change_request":
            continue
        from .candidate_ops import candidate_only_revision_fields
        is_pure_cand, _, changed_fields = candidate_only_revision_fields(ev, ent.get("data"), ent.get("field_provenance"), prev_status=ent.get("status"))
        if is_pure_cand: continue

        # Check against EVERY active baseline whose scope matches (composable discipline baselines, C6)
        matching_bls = []
        for bl in active_bls:
            if not _match_any(kind, bl["kinds"]):
                continue
            if not _match_any(sid, bl["subjects"]):
                continue
            if changed_fields and not any(_match_any(fk, bl["fields"]) for fk in changed_fields):
                continue
            matching_bls.append(bl)
        if not matching_bls:
            continue

        # Use strictest matching baseline mode
        enforcing_bls = [b for b in matching_bls if b["mode"] == "enforce"]
        gov_bl = enforcing_bls[0] if enforcing_bls else matching_bls[0]
        target_bucket = errs if gov_bl["mode"] == "enforce" else warns

        cr_ref = p.get("change_request_ref")
        if not cr_ref:
            target_bucket.append({
                "event_id": ev.get("event_id"),
                "subject": sid,
                "guard": "change_control",
                "baseline_id": gov_bl["baseline_id"],
                "message": (
                    f"{sid} ({kind}) is under change control since baseline '{gov_bl['baseline_id']}'; "
                    f"revision requires an approved change_request_ref"
                ),
            })
            continue
        cr_ent = cr_ents.get(cr_ref)
        if not cr_ent or cr_ent.get("kind") not in ("change_request", "change_order"):
            target_bucket.append({
                "event_id": ev.get("event_id"),
                "subject": sid,
                "guard": "change_control",
                "baseline_id": gov_bl["baseline_id"],
                "message": f"{sid}: change_request_ref '{cr_ref}' does not reference a change_request entity",
            })
            continue
        cr_status = cr_states.get(cr_ref) or ((cr_ent.get("data") or {}).get("status") if cr_ent.get("kind") == "change_order" else None)
        if cr_status not in ("approved", "implemented"):
            target_bucket.append({
                "event_id": ev.get("event_id"),
                "subject": sid,
                "guard": "change_control",
                "baseline_id": gov_bl["baseline_id"],
                "message": f"{sid}: change request '{cr_ref}' has status '{cr_status}' (must be 'approved' or 'implemented')",
            })
            continue
        ok_cov, cov_reason = _cr_covers_change(cr_ent, sid, changed_fields)
        if not ok_cov:
            target_bucket.append({
                "event_id": ev.get("event_id"),
                "subject": sid,
                "guard": "change_control",
                "baseline_id": gov_bl["baseline_id"],
                "message": f"{sid}: change request '{cr_ref}' {cov_reason}",
            })
    return errs, warns


def compute_impact_analysis(st, targets, fields=None):
    """Compute transitive downstream dependencies of one or more target subjects (entities or calc bindings)."""
    from .predicates import REF_OPS, parse_constraint_ref, requirement_constraints_with_cases, requirement_targets
    from .v3_registry import clause_pointer_relations

    target_list = [t for t in (targets if isinstance(targets, (list, tuple, set)) else [targets]) if t]
    direct_set = set(target_list)
    ents = st.get("entities") or {}
    all_bindings = st.get("bindings") or {}

    # Transitive BFS expansion across bindings, requirements, child reqs, refs, and document citations
    visited_targets = set(direct_set)
    affected_binding_ids = {t for t in direct_set if t in all_bindings}
    depth_map = {t: 0 for t in direct_set}
    frontier = set(direct_set)
    max_depth = 0
    depth = 0

    while frontier and depth < 12:
        depth += 1
        next_frontier = set()
        # 1. Bindings depending on frontier (entities or calc: upstream bindings)
        for bid, b in sorted(all_bindings.items()):
            if b.get("retired") or bid in affected_binding_ids:
                continue
            hit = False
            for inp in b.get("inputs") or []:
                if not isinstance(inp, dict):
                    continue
                eid = inp.get("entity") or inp.get("subject")
                if eid in frontier:
                    hit = True
                    break
                sel = str(inp.get("selector") or "")
                if any(
                    sel == t or sel.startswith(t + ".")
                    or sel == f"id:{t}" or sel.startswith(f"id:{t}.")
                    or sel == f"calc:{t}" or sel.startswith(f"calc:{t}.")
                    for t in frontier
                ):
                    hit = True
                    break
            if hit:
                affected_binding_ids.add(bid)
                if bid not in visited_targets:
                    visited_targets.add(bid)
                    depth_map[bid] = depth
                    next_frontier.add(bid)

        # 2. Entities & requirements referencing frontier or affected bindings
        for eid, e in sorted(ents.items()):
            if eid in visited_targets:
                continue
            d = e.get("data") or {}
            refs = [r.get("id") if isinstance(r, dict) else r for r in (e.get("refs") or [])]
            linked = any(r in frontier for r in refs) or bool(clause_pointer_relations(d, frontier))
            if not linked and e.get("kind") == "requirement":
                if d.get("parent_id") in frontier:
                    linked = True
                if not linked and any(isinstance(a, dict) and a.get("subject") in frontier for a in (d.get("allocations") or [])):
                    linked = True
                if not linked:
                    ptargets = requirement_targets(d, entities=ents, self_id=eid)
                    if set(ptargets) & frontier:
                        linked = True
                    else:
                        for c, _ in requirement_constraints_with_cases(d):
                            if c.get("op") in REF_OPS:
                                rkind, rid_ref, _ = parse_constraint_ref(c, c.get("field") or "", ents)
                                if rkind == "calc" and rid_ref in frontier:
                                    linked = True
                                    break
            if not linked:
                fp = e.get("field_provenance") or {}
                if isinstance(fp, dict):
                    for entry in fp.values():
                        if not isinstance(entry, dict):
                            continue
                        for s in entry.get("sources") or []:
                            sdoc = s.get("document") if isinstance(s, dict) else s
                            if sdoc in frontier:
                                linked = True
                                break
                        basis = entry.get("basis")
                        if not linked and isinstance(basis, dict) and basis.get("binding") in frontier:
                            linked = True
                        if linked:
                            break
            if linked:
                visited_targets.add(eid)
                depth_map[eid] = depth
                next_frontier.add(eid)

        # 3. Entities targeted by calc-bound requirements whose binding is in frontier
        for eid, e in sorted(ents.items()):
            if e.get("kind") != "requirement":
                continue
            d = e.get("data") or {}
            ptargets = requirement_targets(d, entities=ents, self_id=eid)
            for c, _ in requirement_constraints_with_cases(d):
                if c.get("op") in REF_OPS:
                    rkind, rid_ref, _ = parse_constraint_ref(c, c.get("field") or "", ents)
                    if rkind == "calc" and rid_ref in frontier:
                        for pt in ptargets:
                            if pt not in visited_targets and pt in ents:
                                visited_targets.add(pt)
                                depth_map[pt] = depth
                                next_frontier.add(pt)

        if next_frontier:
            max_depth = depth
        frontier = next_frontier

    target_set = visited_targets

    bindings = []
    for bid in sorted(affected_binding_ids):
        b = all_bindings.get(bid)
        if b and not b.get("retired"):
            bindings.append({
                "id": bid,
                "input_set": b.get("input_set"),
                "run_state": b.get("run_state"),
                "purpose": b.get("purpose", ""),
                "hop": depth_map.get(bid, 1),
            })

    reqs = []
    seen_reqs = set()
    calc_req_affected_fields = []
    for eid, e in sorted(ents.items()):
        if e.get("kind") != "requirement":
            continue
        d = e.get("data") or {}
        rels = []
        if d.get("parent_id") in target_set:
            rels.append(f"child_of:{d['parent_id']}")
        for alloc in d.get("allocations") or []:
            if isinstance(alloc, dict) and alloc.get("subject") in target_set:
                if not fields or not alloc.get("field") or alloc.get("field") in fields:
                    rels.append(f"allocated:{alloc.get('subject')}" + (f".{alloc['field']}" if alloc.get("field") else ""))
        ptargets = requirement_targets(d, entities=ents, self_id=eid)
        for pt in sorted(set(ptargets) & target_set):
            rels.append(f"predicate:{pt}")
        for c, _ in requirement_constraints_with_cases(d):
            if not isinstance(c, dict) or c.get("op") not in REF_OPS:
                continue
            rkind, rid_ref, rkey = parse_constraint_ref(c, c.get("field") or "", ents)
            if rkind == "calc" and rid_ref in affected_binding_ids:
                rels.append(f"calc_ref:{rid_ref}.{rkey}")
                for pt in ptargets:
                    if pt not in direct_set:
                        calc_req_affected_fields.append({
                            "subject": pt,
                            "field": c.get("field"),
                            "via_binding": rid_ref,
                            "via_requirement": eid,
                        })
        rels.extend(clause_pointer_relations(d, target_set))
        for r in e.get("refs") or []:
            rid = r.get("id") if isinstance(r, dict) else r
            if rid in target_set or rid in affected_binding_ids:
                rels.append(f"ref:{rid}")
        if rels and eid not in seen_reqs:
            seen_reqs.add(eid)
            reqs.append({
                "id": eid,
                "title": e.get("title") or d.get("statement") or eid,
                "version": e.get("version", 1),
                "req_status": d.get("req_status", e.get("status")),
                "relations": sorted(set(rels)),
                "hop": depth_map.get(eid, 1),
            })

    ref_ents = []
    derived_fields = []
    open_conflicts = []
    for eid, e in sorted(ents.items()):
        refs = [r.get("id") if isinstance(r, dict) else r for r in (e.get("refs") or [])]
        links_target = any(r in target_set for r in refs)
        if eid not in direct_set and (links_target or (eid in visited_targets and e.get("kind") != "requirement")):
            ref_ents.append({"id": eid, "kind": e.get("kind"), "title": e.get("title") or eid, "hop": depth_map.get(eid, 1)})
        fp = e.get("field_provenance") or {}
        if isinstance(fp, dict):
            for fk, entry in sorted(fp.items()):
                if not isinstance(entry, dict):
                    continue
                if eid in target_set or links_target:
                    if entry.get("kind") == "conflicted":
                        open_conflicts.append({
                            "subject": eid,
                            "field": fk,
                            "competing_count": len(entry.get("competing") or []),
                        })
                if links_target and (entry.get("kind") == "derived" or entry.get("origin") == "calculated"):
                    derived_fields.append({"subject": eid, "field": fk})
                for s in entry.get("sources") or []:
                    sdoc = s.get("document") if isinstance(s, dict) else s
                    if sdoc in target_set and eid not in direct_set:
                        derived_fields.append({"subject": eid, "field": fk, "via_document": sdoc})
                basis = entry.get("basis")
                if isinstance(basis, dict) and basis.get("binding") in affected_binding_ids and eid not in direct_set:
                    derived_fields.append({
                        "subject": eid,
                        "field": fk,
                        "via_binding": basis["binding"],
                        "output": basis.get("output"),
                    })

    seen_df = {(d["subject"], d["field"], d.get("via_binding"), d.get("via_requirement")) for d in derived_fields}
    seen_re = {r["id"] for r in ref_ents}
    for cdf in calc_req_affected_fields:
        key = (cdf["subject"], cdf["field"], cdf.get("via_binding"), cdf.get("via_requirement"))
        if key not in seen_df:
            seen_df.add(key)
            derived_fields.append(cdf)
        sub = cdf["subject"]
        if sub in ents and sub not in seen_re and sub not in direct_set:
            seen_re.add(sub)
            ref_ents.append({"id": sub, "kind": ents[sub].get("kind"), "title": ents[sub].get("title") or sub, "hop": depth_map.get(sub, 1)})

    open_issues = []
    for iss in core.open_issues(st):
        aff = iss.get("affects") or []
        if any(a in target_set for a in aff):
            open_issues.append({
                "id": iss["id"],
                "severity": iss.get("severity"),
                "summary": iss.get("summary", ""),
            })

    affected_baselines = []
    for bl_id, bl in sorted((st.get("baselines") or {}).items()):
        evers = bl.get("entity_versions") or {}
        if any(t in evers for t in target_set):
            affected_baselines.append({
                "id": bl_id,
                "seq": bl.get("seq"),
                "state_hash": short(bl.get("state_hash", "")),
            })

    return {
        "targets": target_list,
        "transitive_targets": sorted(visited_targets - direct_set),
        "max_depth": max_depth,
        "requirements": reqs,
        "bindings": bindings,
        "derived_fields": derived_fields,
        "referencing_entities": ref_ents,
        "open_conflicts": open_conflicts,
        "open_issues": open_issues,
        "baselines": affected_baselines,
        "summary": {
            "requirements": len(reqs),
            "bindings": len(bindings),
            "derived_fields": len(derived_fields),
            "referencing_entities": len(ref_ents),
            "open_conflicts": len(open_conflicts),
            "open_issues": len(open_issues),
            "baselines": len(affected_baselines),
            "transitive_targets": len(visited_targets - direct_set),
            "max_depth": max_depth,
        },
    }


def baseline_drift(st, baseline_id):
    """Compare current entity versions against a frozen baseline."""
    bl = (st.get("baselines") or {}).get(baseline_id)
    if not bl:
        raise SotError(f"unknown baseline '{baseline_id}'")
    frozen = bl.get("entity_versions") or {}
    ents = st.get("entities") or {}
    changed = []
    added = []
    for eid in sorted(ents):
        cur_v = ents[eid].get("version", 1)
        if eid not in frozen:
            added.append({"id": eid, "kind": ents[eid].get("kind"), "version": cur_v})
        elif frozen[eid] != cur_v:
            changed.append({
                "id": eid,
                "kind": ents[eid].get("kind"),
                "baseline_version": frozen[eid],
                "current_version": cur_v,
            })
    return {
        "baseline_id": baseline_id,
        "seq": bl.get("seq"),
        "state_hash": bl.get("state_hash"),
        "changed_entities": changed,
        "added_entities": added,
        "changed_count": len(changed),
        "added_count": len(added),
    }


# ---------------------------------------------------------------------------
# 3. Suspect Queue & Requirements Traceability Matrix
# ---------------------------------------------------------------------------

def _conf_key(subject, field, source_id, revision):
    return f"{subject}|{field or '*'}|{source_id}|{revision}"


def _is_confirmed(st, subject, field, source_id, revision):
    confs = st.get("confirmations") or {}
    if _conf_key(subject, field, source_id, str(revision)) in confs:
        return True
    if field and _conf_key(subject, "*", source_id, str(revision)) in confs:
        return True
    return False


def check_requirement_parent_cycles(st):
    """Return list of error strings for any parent_id cycles among requirement entities (R3)."""
    ents = st.get("entities") or {}
    errors = []
    reported = set()
    for eid in sorted(ents):
        e = ents[eid]
        if e.get("kind") != "requirement":
            continue
        seen = []
        cur = eid
        while cur:
            if cur in seen:
                cyc = tuple(sorted(seen[seen.index(cur):]))
                if cyc not in reported:
                    reported.add(cyc)
                    errors.append(f"requirement parent_id cycle detected: {' -> '.join(seen[seen.index(cur):] + [cur])}")
                break
            seen.append(cur)
            ce = ents.get(cur)
            if not ce or ce.get("kind") != "requirement":
                break
            cur = (ce.get("data") or {}).get("parent_id")
    return errors


def _entity_last_seq(ent):
    hist = ent.get("history") or []
    if not hist:
        return 0
    try:
        return core._eseq(hist[-1])
    except (ValueError, IndexError, TypeError):
        return 0


def _verification_passed_seq(req_ent):
    """Return the event seq when verification.status was most recently set to 'passed'."""
    vers = req_ent.get("versions") or {}
    passed_seq = 0
    for vnum in sorted((int(k) for k in vers if str(k).isdigit())):
        vsnap = vers[str(vnum)]
        verif = (vsnap.get("data") or {}).get("verification")
        if isinstance(verif, dict) and str(verif.get("status", "")).lower() == "passed":
            ev_id = vsnap.get("event_id")
            if ev_id:
                try:
                    passed_seq = core._eseq(ev_id)
                except (ValueError, IndexError, TypeError):
                    pass
    return passed_seq


def compute_suspect_items(st, eval_time=None):
    """Deterministically compute all suspect values, allocations, verifications, waivers, and CR flags."""
    now_s = eval_time or core.now_iso()
    ents = st.get("entities") or {}
    docs = {
        eid: str((e.get("data") or {}).get("revision"))
        for eid, e in ents.items()
        if e.get("kind") == "document" and (e.get("data") or {}).get("revision") is not None
    }
    items = []

    # A. Document revision drift on entity field_provenance
    for eid in sorted(ents):
        e = ents[eid]
        fp = e.get("field_provenance") or {}
        if isinstance(fp, dict):
            for fk in sorted(fp):
                entry = fp[fk]
                if not isinstance(entry, dict):
                    continue
                for s in entry.get("sources") or []:
                    if not isinstance(s, dict):
                        continue
                    doc_id = s.get("document")
                    cited_rev = s.get("revision")
                    if doc_id in docs and cited_rev is not None:
                        cur_rev = docs[doc_id]
                        if str(cited_rev) != cur_rev and not _is_confirmed(st, eid, fk, doc_id, cur_rev):
                            items.append({
                                "kind": "document_revision",
                                "subject": eid,
                                "field": fk,
                                "origin": entry.get("origin") or entry.get("kind"),
                                "source_id": doc_id,
                                "cited_revision": str(cited_rev),
                                "current_revision": cur_rev,
                                "reason": f"specified/sourced from {doc_id}@{cited_rev}, superseded by {doc_id}@{cur_rev}",
                                "confirm_cmd": f"sot.py confirm-suspect {eid} --field {fk} --source {doc_id} --revision {cur_rev}",
                            })

        # B. Requirement source document drift & requirement supersession/version drift
        if e.get("kind") == "requirement":
            d = e.get("data") or {}
            src = d.get("source")
            if isinstance(src, dict):
                doc_id = src.get("document")
                cited_rev = src.get("revision")
                if doc_id in docs and cited_rev is not None:
                    cur_rev = docs[doc_id]
                    if str(cited_rev) != cur_rev and not _is_confirmed(st, eid, "source", doc_id, cur_rev):
                        items.append({
                            "kind": "requirement_source_revision",
                            "subject": eid,
                            "field": "source",
                            "source_id": doc_id,
                            "cited_revision": str(cited_rev),
                            "current_revision": cur_rev,
                            "reason": f"requirement {eid} cites {doc_id}@{cited_rev}, superseded by {doc_id}@{cur_rev}",
                            "confirm_cmd": f"sot.py confirm-suspect {eid} --field source --source {doc_id} --revision {cur_rev}",
                        })

            req_ver = int(e.get("version", 1))
            req_status = str(d.get("req_status", "")).lower()
            superseded_by = d.get("superseded_by")
            for alloc in d.get("allocations") or []:
                if not isinstance(alloc, dict) or not alloc.get("subject"):
                    continue
                asub = alloc["subject"]
                afld = alloc.get("field") or "*"
                conf_v = int(alloc.get("confirmed_req_version", 1))
                if req_status == "superseded":
                    rev_token = f"superseded:{superseded_by or req_ver}"
                    if not _is_confirmed(st, asub, afld, eid, rev_token):
                        items.append({
                            "kind": "requirement_allocation",
                            "subject": asub,
                            "field": None if afld == "*" else afld,
                            "source_id": eid,
                            "cited_revision": f"v{conf_v}",
                            "current_revision": rev_token,
                            "reason": f"allocated requirement {eid} was superseded" + (f" by {superseded_by}" if superseded_by else ""),
                            "confirm_cmd": f"sot.py confirm-suspect {asub}" + (f" --field {afld}" if afld != "*" else "") + f" --source {eid} --revision {rev_token}",
                        })
                elif req_ver > conf_v:
                    rev_token = f"v{req_ver}"
                    if not _is_confirmed(st, asub, afld, eid, rev_token):
                        items.append({
                            "kind": "requirement_allocation",
                            "subject": asub,
                            "field": None if afld == "*" else afld,
                            "source_id": eid,
                            "cited_revision": f"v{conf_v}",
                            "current_revision": rev_token,
                            "reason": f"allocated requirement {eid} revised from v{conf_v} to v{req_ver}",
                            "confirm_cmd": f"sot.py confirm-suspect {asub}" + (f" --field {afld}" if afld != "*" else "") + f" --source {eid} --revision {rev_token}",
                        })

            verif = d.get("verification")
            if isinstance(verif, dict) and str(verif.get("status", "")).lower() == "passed":
                v_ver = int(verif.get("verified_req_version", 1))
                if req_status == "superseded" or req_ver > v_ver:
                    rev_token = f"superseded:{superseded_by or req_ver}" if req_status == "superseded" else f"v{req_ver}"
                    if not _is_confirmed(st, eid, "verification", eid, rev_token):
                        items.append({
                            "kind": "requirement_verification",
                            "subject": eid,
                            "field": "verification",
                            "source_id": eid,
                            "cited_revision": f"v{v_ver}",
                            "current_revision": rev_token,
                            "reason": f"verification passed at v{v_ver}, requirement {eid} is now {rev_token}",
                            "confirm_cmd": f"sot.py confirm-suspect {eid} --field verification --source {eid} --revision {rev_token}",
                        })

    # C. Calc-bound requirement violations (and stale/unrun calc bindings)
    from .predicates import (
        REF_OPS,
        _strict_eq,
        evaluate_requirement_predicates,
        extract_binding_output,
        parse_constraint_ref,
        requirement_targets,
    )

    bindings = st.get("bindings") or {}
    seen_calc_suspects = set()

    def _binding_run_rev(b):
        if not isinstance(b, dict):
            return "missing"
        runs = b.get("runs") or []
        if runs:
            return str(runs[-1].get("event_id") or f"run:{len(runs)}")
        hist = b.get("history") or []
        return str(hist[-1]) if hist else "unrun"

    for v in evaluate_requirement_predicates(ents, st=st):
        bid = v.get("ref_binding")
        if not bid:
            continue
        b = bindings.get(bid)
        run_rev = _binding_run_rev(b)
        tid = v["target"]
        fld = v["field"]
        rid = v["requirement_id"]
        out_key = v.get("ref_output")
        rev_token = f"{v.get('binding_state', 'stale')}:{run_rev}" if v.get("unverified") else run_rev
        seen_calc_suspects.add((tid, fld, bid))
        if not _is_confirmed(st, tid, fld, bid, rev_token):
            items.append({
                "kind": "calc_requirement_violated",
                "subject": tid,
                "field": fld,
                "requirement_id": rid,
                "source_id": bid,
                "output": out_key,
                "expected": v.get("expected"),
                "actual": v.get("actual"),
                "unverified": bool(v.get("unverified")),
                "cited_revision": run_rev,
                "current_revision": rev_token,
                "reason": f"calc_requirement_violated ({rid}): {v['reason']}",
                "confirm_cmd": f"sot.py confirm-suspect {tid} --field {fld} --source {bid} --revision {rev_token}",
            })

    # D1. Specified/designed fields whose recorded calc basis changed after recompute
    for eid in sorted(ents):
        e = ents[eid]
        fp = e.get("field_provenance") or {}
        if not isinstance(fp, dict):
            continue
        for fk in sorted(fp):
            entry = fp[fk]
            if not isinstance(entry, dict):
                continue
            basis = entry.get("basis")
            if not isinstance(basis, dict) or not basis.get("binding") or not basis.get("output"):
                continue
            bid = basis["binding"]
            out_key = basis["output"]
            if (eid, fk, bid) in seen_calc_suspects:
                continue
            b = bindings.get(bid)
            if not isinstance(b, dict) or b.get("retired"):
                continue
            found_cur, cur_val = extract_binding_output(b.get("result"), out_key)
            if not found_cur:
                continue
            val_at_time = basis.get("value_at_time")
            if val_at_time is not None and not _strict_eq(cur_val, val_at_time):
                run_rev = _binding_run_rev(b)
                seen_calc_suspects.add((eid, fk, bid))
                if not _is_confirmed(st, eid, fk, bid, run_rev):
                    items.append({
                        "kind": "calc_basis_changed",
                        "subject": eid,
                        "field": fk,
                        "source_id": bid,
                        "output": out_key,
                        "value_at_time": val_at_time,
                        "current_value": cur_val,
                        "cited_revision": str(basis.get("run_event_id") or val_at_time),
                        "current_revision": run_rev,
                        "reason": f"calc_basis_changed: {bid}.{out_key} changed from {val_at_time!r} to {cur_val!r}",
                        "confirm_cmd": f"sot.py confirm-suspect {eid} --field {fk} --source {bid} --revision {run_rev}",
                    })

    # D2. Requirement-allocated/targeted fields whose referenced calc output changed between runs
    for rid in sorted(ents):
        req = ents[rid]
        if req.get("kind") != "requirement":
            continue
        rdata = req.get("data") or {}
        targets = requirement_targets(rdata, entities=ents, self_id=rid)
        for c in rdata.get("constraints") or []:
            if not isinstance(c, dict) or c.get("op") not in REF_OPS:
                continue
            fld = c.get("field")
            if not isinstance(fld, str) or not fld:
                continue
            rkind, bid, out_key = parse_constraint_ref(c, fld, ents)
            if rkind != "calc":
                continue
            b = bindings.get(bid)
            if not isinstance(b, dict) or b.get("retired"):
                continue
            runs = b.get("runs") or []
            if len(runs) < 2:
                continue
            prev_found, prev_val = extract_binding_output(runs[-2].get("result"), out_key)
            cur_found, cur_val = extract_binding_output(runs[-1].get("result"), out_key)
            if not (prev_found and cur_found) or _strict_eq(prev_val, cur_val):
                continue
            run_rev = _binding_run_rev(b)
            prev_rev = str(runs[-2].get("event_id") or f"run:{len(runs) - 1}")
            for tid in targets:
                if tid not in ents or (tid, fld, bid) in seen_calc_suspects:
                    continue
                seen_calc_suspects.add((tid, fld, bid))
                if not _is_confirmed(st, tid, fld, bid, run_rev):
                    items.append({
                        "kind": "calc_basis_changed",
                        "subject": tid,
                        "field": fld,
                        "requirement_id": rid,
                        "source_id": bid,
                        "output": out_key,
                        "value_at_time": prev_val,
                        "current_value": cur_val,
                        "cited_revision": prev_rev,
                        "current_revision": run_rev,
                        "reason": f"calc_basis_changed ({rid}): {bid}.{out_key} changed from {prev_val!r} to {cur_val!r}",
                        "confirm_cmd": f"sot.py confirm-suspect {tid} --field {fld} --source {bid} --revision {run_rev}",
                    })

    # E. R4: Verification flagged when allocated/targeted design values change after verification passed
    for eid in sorted(ents):
        e = ents[eid]
        if e.get("kind") != "requirement":
            continue
        d = e.get("data") or {}
        verif = d.get("verification")
        if not (isinstance(verif, dict) and str(verif.get("status", "")).lower() == "passed"):
            continue
        v_seq = _verification_passed_seq(e)
        if not v_seq:
            continue
        alloc_subs = []
        for alloc in d.get("allocations") or []:
            if isinstance(alloc, dict) and alloc.get("subject"):
                alloc_subs.append((alloc["subject"], alloc.get("field")))
        if not alloc_subs:
            for tid in requirement_targets(d, entities=ents, self_id=eid):
                alloc_subs.append((tid, None))
        seen_r4 = set()
        for asub, afld in alloc_subs:
            if (asub, afld) in seen_r4 or asub not in ents:
                continue
            seen_r4.add((asub, afld))
            tent = ents[asub]
            t_seq = _entity_last_seq(tent)
            if t_seq > v_seq:
                t_ver = tent.get("version", 1)
                rev_token = f"{asub}@v{t_ver}"
                if not _is_confirmed(st, eid, "verification", asub, rev_token):
                    items.append({
                        "kind": "requirement_verification",
                        "subject": eid,
                        "field": "verification",
                        "source_id": asub,
                        "cited_revision": f"seq:{v_seq}",
                        "current_revision": rev_token,
                        "reason": f"allocated design entity {asub} revised to v{t_ver} after {eid} verification passed",
                        "confirm_cmd": f"sot.py confirm-suspect {eid} --field verification --source {asub} --revision {rev_token}",
                    })

    # F. R3: Parent requirement changes propagate to child requirements
    for eid in sorted(ents):
        e = ents[eid]
        if e.get("kind") != "requirement":
            continue
        d = e.get("data") or {}
        pid = d.get("parent_id")
        if not pid or pid not in ents:
            continue
        pent = ents[pid]
        if pent.get("kind") != "requirement":
            continue
        p_ver = int(pent.get("version", 1))
        p_status = str((pent.get("data") or {}).get("req_status", "")).lower()
        c_seq = _entity_last_seq(e)
        p_seq = _entity_last_seq(pent)
        if p_status == "superseded" or p_seq > c_seq:
            rev_token = f"superseded:v{p_ver}" if p_status == "superseded" else f"v{p_ver}"
            if not _is_confirmed(st, eid, "parent_id", pid, rev_token):
                items.append({
                    "kind": "parent_requirement_changed",
                    "subject": eid,
                    "field": "parent_id",
                    "source_id": pid,
                    "cited_revision": f"seq:{c_seq}",
                    "current_revision": rev_token,
                    "reason": f"parent requirement {pid} changed ({rev_token}) after child {eid} was last updated",
                    "confirm_cmd": f"sot.py confirm-suspect {eid} --field parent_id --source {pid} --revision {rev_token}",
                })

    # G. V3: Stale retained provenance (field value changed without refreshing field_provenance)
    from .provenance import DEFAULT_PROVENANCE_EXEMPT_KEYS, DEFAULT_PROVENANCE_EXEMPT_KINDS
    for eid in sorted(ents):
        e = ents[eid]
        if e.get("kind") in DEFAULT_PROVENANCE_EXEMPT_KINDS:
            continue
        vers = e.get("versions") or {}
        vnums = sorted((int(k) for k in vers if str(k).isdigit()))
        if len(vnums) < 2:
            continue
        prev_v = vers[str(vnums[-2])]
        cur_v = vers[str(vnums[-1])]
        prev_d = prev_v.get("data") or {}
        cur_d = cur_v.get("data") or {}
        prev_fp = prev_v.get("field_provenance") or {}
        cur_fp = cur_v.get("field_provenance") or {}
        for fk in sorted(cur_d.keys()):
            if fk.startswith("_") or fk in DEFAULT_PROVENANCE_EXEMPT_KEYS or cur_d[fk] is None:
                continue
            if fk in prev_d and not _strict_eq(cur_d[fk], prev_d[fk]):
                old_e = prev_fp.get(fk)
                cur_e = cur_fp.get(fk)
                if isinstance(old_e, dict) and cur_e == old_e:
                    rev_token = f"v{vnums[-1]}"
                    if not _is_confirmed(st, eid, fk, "stale_provenance", rev_token):
                        items.append({
                            "kind": "stale_provenance",
                            "subject": eid,
                            "field": fk,
                            "source_id": "stale_provenance",
                            "cited_revision": f"v{vnums[-2]}",
                            "current_revision": rev_token,
                            "reason": f"{eid}.{fk} changed from {prev_d[fk]!r} to {cur_d[fk]!r} at v{vnums[-1]} without refreshing field_provenance",
                            "confirm_cmd": f"sot.py confirm-suspect {eid} --field {fk} --source stale_provenance --revision {rev_token}",
                        })

    # H. C2, C3, C5: Overlapping open CRs, rejected CRs with partial implementation, expired temporary CRs
    cr_links = st.get("cr_links") or {}
    for ov in detect_overlapping_crs(st):
        rev_token = f"{ov['cr_a']}:{ov['cr_b']}"
        if not _is_confirmed(st, ov["cr_a"], "affected_targets", ov["cr_b"], rev_token):
            impl_ids = []
            for cid_chk in (ov["cr_a"], ov["cr_b"]):
                cent = ents.get(cid_chk) or {}
                cd = cent.get("data") or {}
                if cd.get("linked_events") or cr_links.get(cid_chk):
                    impl_ids.append(cid_chk)
            hint = ""
            if impl_ids:
                hint = f" (hint: {impl_ids[0]} already has linked events; run 'sot.py cr transition {impl_ids[0]} --to implemented' or '--to closed' if complete)"
            items.append({
                "kind": "overlapping_change_request",
                "subject": ov["cr_a"],
                "field": "affected_targets",
                "source_id": ov["cr_b"],
                "cited_revision": ov["cr_a_status"],
                "current_revision": rev_token,
                "reason": f"open CR {ov['cr_a']} overlaps with open CR {ov['cr_b']} on {ov['overlaps']}{hint}",
                "confirm_cmd": f"sot.py confirm-suspect {ov['cr_a']} --field affected_targets --source {ov['cr_b']} --revision {rev_token}",
            })
    for eid in sorted(ents):
        e = ents[eid]
        if e.get("kind") != "change_request":
            continue
        d = e.get("data") or {}
        cstatus = d.get("cr_status", "proposed")
        linked = sorted(set(list(d.get("linked_events") or []) + list(cr_links.get(eid) or [])))
        if cstatus == "rejected" and linked:
            rev_token = f"rejected:{len(linked)}"
            if not _is_confirmed(st, eid, "cr_status", eid, rev_token):
                items.append({
                    "kind": "cr_partial_implementation_rejected",
                    "subject": eid,
                    "field": "cr_status",
                    "source_id": eid,
                    "linked_events": linked,
                    "cited_revision": "implemented",
                    "current_revision": rev_token,
                    "reason": f"rejected CR {eid} has {len(linked)} partially implemented event(s) requiring reversal or review: {', '.join(linked)}",
                    "confirm_cmd": f"sot.py confirm-suspect {eid} --field cr_status --source {eid} --revision {rev_token}",
                })
        cr_exp = d.get("expires_at")
        if cr_exp and cstatus not in ("closed", "rejected") and _iso_gt(now_s, cr_exp):
            rev_token = f"expired:{cr_exp}"
            if not _is_confirmed(st, eid, "expires_at", eid, rev_token):
                items.append({
                    "kind": "cr_expired",
                    "subject": eid,
                    "field": "expires_at",
                    "source_id": eid,
                    "cited_revision": cr_exp,
                    "current_revision": rev_token,
                    "reason": f"temporary CR {eid} expired at {cr_exp} (status: {cstatus})",
                    "confirm_cmd": f"sot.py confirm-suspect {eid} --field expires_at --source {eid} --revision {rev_token}",
                })

    # I. W2-W8: Scoped waiver suspect items & parent/child waiver hierarchy mismatches
    raw_viols = evaluate_requirement_predicates(ents, st=st, apply_waivers=False, eval_time=now_s)
    eval_waivers = evaluate_all_waivers(st, eval_time=now_s, raw_violations=raw_viols)
    active_waived_reqs = {w["requirement"] for w in eval_waivers.values() if w["state"] == "active"}
    for wid, w in eval_waivers.items():
        wstate = w["state"]
        req_id = w.get("requirement") or wid
        if wstate == "expired":
            items.append({
                "kind": "waiver_expired",
                "subject": req_id,
                "field": "waiver",
                "waiver_id": wid,
                "source_id": wid,
                "cited_revision": str(w.get("expires_at") or ""),
                "current_revision": "expired",
                "reason": f"waiver {wid} on {req_id} expired at {w.get('expires_at')}; original violation is active again",
                "confirm_cmd": f"sot.py waiver close {wid} --role safety_reviewer --rationale 'Close or re-grant expired waiver'",
            })
        elif wstate == "needs_reapproval":
            if w.get("condition_violations"):
                items.append({
                    "kind": "waiver_condition_violated",
                    "subject": req_id,
                    "field": "waiver",
                    "waiver_id": wid,
                    "source_id": wid,
                    "cited_revision": "active",
                    "current_revision": "condition_violated",
                    "reason": f"waiver {wid} on {req_id} condition violated: {w['condition_violations'][0]['reason']}",
                    "confirm_cmd": f"sot.py waiver grant --id {wid}.v2 --requirement {req_id} ...",
                })
            if w.get("basis_reasons"):
                items.append({
                    "kind": "waiver_basis_changed",
                    "subject": req_id,
                    "field": "waiver",
                    "waiver_id": wid,
                    "source_id": wid,
                    "cited_revision": "pinned_basis",
                    "current_revision": "needs_reapproval",
                    "reason": f"waiver {wid} on {req_id} needs reapproval: {'; '.join(w['basis_reasons'])}",
                    "confirm_cmd": f"sot.py waiver grant --id {wid}.v2 --requirement {req_id} ...",
                })
        elif wstate == "ready_to_close":
            items.append({
                "kind": "waiver_ready_to_close",
                "subject": req_id,
                "field": "waiver",
                "waiver_id": wid,
                "source_id": wid,
                "cited_revision": "active",
                "current_revision": "ready_to_close",
                "reason": f"waiver {wid} on {req_id} is ready to close (underlying requirement now passes)",
                "confirm_cmd": f"sot.py waiver close {wid} --role safety_reviewer --rationale 'Root cause resolved'",
            })
        elif wstate == "active" and w.get("review_due"):
            rev_token = f"review_due:{w.get('review_by')}"
            if not _is_confirmed(st, req_id, "waiver_review", wid, rev_token):
                items.append({
                    "kind": "waiver_review_due",
                    "subject": req_id,
                    "field": "waiver_review",
                    "waiver_id": wid,
                    "source_id": wid,
                    "cited_revision": str(w.get("review_by") or ""),
                    "current_revision": rev_token,
                    "reason": f"waiver {wid} on {req_id} passed review_by date {w.get('review_by')}",
                    "confirm_cmd": f"sot.py confirm-suspect {req_id} --field waiver_review --source {wid} --revision {rev_token}",
                })

    # W6: Parent/child waiver hierarchy mismatch
    for eid in sorted(ents):
        e = ents[eid]
        if e.get("kind") != "requirement":
            continue
        pid = (e.get("data") or {}).get("parent_id")
        if not pid or pid not in ents:
            continue
        p_waived = pid in active_waived_reqs
        c_waived = eid in active_waived_reqs
        if p_waived != c_waived:
            rev_token = f"parent={p_waived}:child={c_waived}"
            if not _is_confirmed(st, eid, "waiver_hierarchy", pid, rev_token):
                items.append({
                    "kind": "waiver_hierarchy_mismatch",
                    "subject": eid,
                    "field": "waiver_hierarchy",
                    "source_id": pid,
                    "cited_revision": "aligned",
                    "current_revision": rev_token,
                    "reason": f"waiver hierarchy mismatch between parent {pid} (waived={p_waived}) and child {eid} (waived={c_waived}); explicit disposition required",
                    "confirm_cmd": f"sot.py confirm-suspect {eid} --field waiver_hierarchy --source {pid} --revision {rev_token}",
                })

    # J. Legacy waiver review flag (req_status=='waived' or verification.status=='waived' without scoped waiver)
    all_waived_reqs = {w["requirement"] for w in eval_waivers.values()}
    for eid in sorted(ents):
        e = ents[eid]
        if e.get("kind") != "requirement":
            continue
        d = e.get("data") or {}
        is_leg = str(d.get("req_status", "")).lower() == "waived" or (
            isinstance(d.get("verification"), dict) and str(d["verification"].get("status", "")).lower() == "waived"
        )
        if is_leg and eid not in all_waived_reqs:
            rev_token = f"legacy_v{e.get('version', 1)}"
            if not _is_confirmed(st, eid, "legacy_waiver", eid, rev_token):
                items.append({
                    "kind": "legacy_waiver",
                    "subject": eid,
                    "field": "legacy_waiver",
                    "source_id": eid,
                    "cited_revision": "v1.7",
                    "current_revision": rev_token,
                    "reason": f"requirement {eid} uses legacy waiver status without a scoped waiver record (review required)",
                    "confirm_cmd": f"sot.py confirm-suspect {eid} --field legacy_waiver --source {eid} --revision {rev_token}",
                })

    from .temporal import compute_temporal_and_calibration_suspects; from .vv import verification_suspect_items
    items.extend(compute_temporal_and_calibration_suspects(st)); items.extend(verification_suspect_items(st, eval_time=eval_time))
    from .artifacts import artifact_change_suspect_items; from .review import compute_issued_downstream_suspect_items
    items.extend(artifact_change_suspect_items(st)); items.extend(compute_issued_downstream_suspect_items(st)); items.extend(__import__("sot_pkg.governed_reads", fromlist=["governed_binding_suspect_items"]).governed_binding_suspect_items(st))
    return items


def build_traceability_matrix(st, snap=None, eval_time=None):
    """Build source doc -> requirement -> allocated design values -> verification matrix."""
    now_s = eval_time or core.now_iso()
    ents = (snap or st).get("entities") or {}
    suspects = compute_suspect_items(st, eval_time=now_s)
    eval_waivers = evaluate_all_waivers(st, eval_time=now_s)
    waivers_by_req = {}
    for w in eval_waivers.values():
        waivers_by_req.setdefault(w.get("requirement"), []).append(w)
    suspect_allocs = {
        (s["subject"], s.get("field") or "*", s["source_id"])
        for s in suspects
        if s["kind"] == "requirement_allocation"
    }
    suspect_verifs = {s["subject"] for s in suspects if s["kind"] == "requirement_verification"}
    suspect_req_src = {s["subject"] for s in suspects if s["kind"] == "requirement_source_revision"}
    suspect_doc_fields = {(s["subject"], s.get("field")) for s in suspects if s["kind"] == "document_revision"}
    suspect_calc_fields = {
        (s["subject"], s.get("field"))
        for s in suspects
        if s["kind"] in ("calc_requirement_violated", "calc_basis_changed")
    }
    suspect_calc_reqs = {
        s.get("requirement_id")
        for s in suspects
        if s.get("requirement_id") and s["kind"] in ("calc_requirement_violated", "calc_basis_changed")
    }

    children_map = {}
    for eid, e in ents.items():
        if e.get("kind") == "requirement":
            pid = (e.get("data") or {}).get("parent_id")
            if pid:
                children_map.setdefault(pid, []).append(eid)

    rows = []
    traced_source = 0
    allocated_count = 0
    verified_count = 0
    suspect_rows = 0

    for eid in sorted(ents):
        e = ents[eid]
        if e.get("kind") != "requirement":
            continue
        d = e.get("data") or {}
        src = d.get("source")
        src_label = None
        if isinstance(src, dict) and src.get("document"):
            src_label = src["document"]
            if src.get("revision"):
                src_label += f"@{src['revision']}"
            if src.get("clause"):
                src_label += f" ({src['clause']})"
            traced_source += 1
        elif isinstance(src, str) and src:
            src_label = src
            traced_source += 1

        alloc_rows = []
        for alloc in d.get("allocations") or []:
            if not isinstance(alloc, dict) or not alloc.get("subject"):
                continue
            asub = alloc["subject"]
            afld = alloc.get("field")
            target_ent = ents.get(asub)
            val = None
            origin = None
            basis = None
            source_ref = None
            if target_ent and afld:
                val = (target_ent.get("data") or {}).get(afld)
                fp_entry = (target_ent.get("field_provenance") or {}).get(afld)
                if isinstance(fp_entry, dict):
                    origin = fp_entry.get("origin") or fp_entry.get("kind")
                    if isinstance(fp_entry.get("basis"), dict):
                        basis = fp_entry["basis"]
                    srcs = fp_entry.get("sources") or []
                    if srcs and isinstance(srcs[0], dict) and srcs[0].get("document"):
                        s0 = srcs[0]
                        source_ref = s0["document"] + (f"@{s0['revision']}" if s0.get("revision") else "")
            is_susp = (
                (asub, afld or "*", eid) in suspect_allocs
                or (asub, afld) in suspect_doc_fields
                or (asub, afld) in suspect_calc_fields
            )
            alloc_rows.append({
                "subject": asub,
                "field": afld,
                "value": val,
                "origin": origin,
                "basis": basis,
                "source_ref": source_ref,
                "suspect": is_susp,
            })
        if alloc_rows:
            allocated_count += 1

        verif = d.get("verification") if isinstance(d.get("verification"), dict) else {}
        if e.get("vv_results"): from .vv import effective_verification; verif = effective_verification(st, eid, verif, eval_time=now_s)
        v_status = verif.get("status", "unverified")
        v_susp = eid in suspect_verifs
        req_waivers = waivers_by_req.get(eid, [])
        has_open_waiver = any(w["state"] in ("active", "needs_reapproval", "expired", "ready_to_close") for w in req_waivers)
        is_legacy_waived = str(d.get("req_status", "")).lower() == "waived" or v_status == "waived"
        # Never count a waived requirement as verified_clean
        if v_status == "passed" and not v_susp and not has_open_waiver and not is_legacy_waived:
            verified_count += 1

        waiver_susp = any(s.get("subject") == eid and str(s.get("kind", "")).startswith("waiver_") for s in suspects)
        row_susp = (eid in suspect_req_src) or (eid in suspect_calc_reqs) or v_susp or waiver_susp or any(a["suspect"] for a in alloc_rows)
        if row_susp:
            suspect_rows += 1

        rows.append({
            "requirement_id": eid,
            "version": e.get("version", 1),
            "title": e.get("title") or eid,
            "statement": d.get("statement") or e.get("title") or "",
            "req_status": d.get("req_status", e.get("status")),
            "parent_id": d.get("parent_id"),
            "children": sorted(children_map.get(eid, [])),
            "source": src_label,
            "source_suspect": eid in suspect_req_src,
            "allocations": alloc_rows,
            "verification": {
                "method": verif.get("method"), "status": v_status,
                "evidence": verif.get("evidence") or [], "suspect": v_susp,
                **({"plans": verif["plans"]} if "plans" in verif else {}),
            },
            "waivers": [
                {
                    "id": w["id"],
                    "state": w["state"],
                    "approver": w.get("actor"),
                    "conditions": w.get("conditions") or [],
                    "expires_at": w.get("expires_at"),
                    "residual_risk": w.get("residual_risk", ""),
                }
                for w in req_waivers
            ],
            "suspect": row_susp,
        })

    return {
        "rows": rows,
        "summary": {
            "total_requirements": len(rows),
            "traced_to_source": traced_source,
            "allocated": allocated_count,
            "verified_clean": verified_count,
            "suspect_requirements": suspect_rows,
            "total_suspect_items": len(suspects),
            "waivers_open": sum(1 for w in eval_waivers.values() if w["state"] in ("active", "needs_reapproval", "expired", "ready_to_close")),
            "waivers_active": sum(1 for w in eval_waivers.values() if w["state"] == "active"),
            "waivers_expired": sum(1 for w in eval_waivers.values() if w["state"] == "expired"),
            "waivers_needs_reapproval": sum(1 for w in eval_waivers.values() if w["state"] == "needs_reapproval"),
            "waivers_ready_to_close": sum(1 for w in eval_waivers.values() if w["state"] == "ready_to_close"),
        },
    }


# ---------------------------------------------------------------------------
# 4. Governance View Data & Markdown Renderers
# ---------------------------------------------------------------------------

def render_traceability_data(st, snap):
    return build_traceability_matrix(st, snap=snap)


def render_traceability_md(st, snap, vs=None):
    mat = build_traceability_matrix(st, snap=snap)
    s = mat["summary"]
    lines = [
        "# Requirements Traceability Matrix",
        f"Requirements: **{s['total_requirements']}** | Traced to source: **{s['traced_to_source']}** | "
        f"Allocated: **{s['allocated']}** | Verified clean: **{s['verified_clean']}** | Suspect: **{s['suspect_requirements']}**",
        "",
    ]
    if not mat["rows"]:
        lines.append("_No requirements defined in this store._")
        return lines
    lines.append("| Requirement | Source Doc | Status | Allocated Values | Verification |")
    lines.append("|---|---|---|---|---|")
    for r in mat["rows"]:
        req_col = f"`{r['requirement_id']}` v{r['version']}"
        if r["parent_id"]:
            req_col += f" (child of `{r['parent_id']}`)"
        src_col = (r["source"] or "—") + (" **[SUSPECT]**" if r["source_suspect"] else "")
        alloc_parts = []
        for a in r["allocations"]:
            lbl = f"`{a['subject']}" + (f".{a['field']}" if a["field"] else "") + "`"
            if a["value"] is not None:
                lbl += f"={a['value']}"
            if a["origin"]:
                lbl += f" [{a['origin']}]"
            if a.get("basis"):
                b0 = a["basis"]
                b_val = b0.get("value_at_time")
                b_txt = f"calc {b0.get('binding')}.{b0.get('output')}" + (f"={b_val}" if b_val is not None else "")
                src_txt = f" ({a['source_ref']})" if a.get("source_ref") else ""
                lbl += f" ({b_txt} -> {a['value']}{src_txt})"
            if a["suspect"]:
                lbl += " **[SUSPECT]**"
            alloc_parts.append(lbl)
        alloc_col = "; ".join(alloc_parts) if alloc_parts else "—"
        v = r["verification"]
        v_col = f"{v['method'] or '—'}: {v['status']}" + (" **[SUSPECT]**" if v["suspect"] else "")
        lines.append(f"| {req_col} | {src_col} | {r['req_status']} | {alloc_col} | {v_col} |")
    return lines


def render_suspect_data(st, snap):
    items = compute_suspect_items(st)
    return {
        "count": len(items),
        "items": items,
        "confirmations_count": len(st.get("confirmations") or {}),
    }


def render_suspect_md(st, snap, vs=None):
    data = render_suspect_data(st, snap)
    lines = [
        "# Suspect Values & Re-Confirmation Queue",
        f"Suspect items: **{data['count']}** | Historical confirmations: **{data['confirmations_count']}**",
        "",
    ]
    if not data["items"]:
        lines.append("_No suspect values. All specified values, allocations, and verifications are aligned with current revisions._")
        return lines
    for it in data["items"]:
        target = f"`{it['subject']}" + (f".{it['field']}" if it.get("field") else "") + "`"
        lines.append(f"- **[{it['kind']}]** {target}: {it['reason']}")
        lines.append(f"  - Clear with: `{it['confirm_cmd']}`")
    return lines


def render_changes_data(st, snap):
    ents = (snap or st).get("entities") or {}
    approvals = st.get("approvals") or []
    cr_links = st.get("cr_links") or {}
    crs = []
    by_status = {}
    for eid in sorted(ents):
        e = ents[eid]
        if e.get("kind") != "change_request":
            continue
        d = e.get("data") or {}
        st_val = d.get("cr_status", "proposed")
        by_status[st_val] = by_status.get(st_val, 0) + 1
        cr_apps = [a for a in approvals if a.get("subject") == eid]
        linked = sorted(set(list(d.get("linked_events") or []) + list(cr_links.get(eid) or [])))
        crs.append({
            "id": eid,
            "version": e.get("version", 1),
            "title": e.get("title") or eid,
            "cr_status": st_val,
            "requester": d.get("requester") or (e.get("provenance") or {}).get("actor"),
            "rationale": d.get("rationale") or (e.get("provenance") or {}).get("rationale"),
            "affected_targets": d.get("affected_targets") or [],
            "impact_summary": (d.get("impact_analysis") or {}).get("summary"),
            "approvals": cr_apps,
            "linked_events": linked,
            "needs_cleanup": bool(st_val == "rejected" and linked),
        })
    overlaps = detect_overlapping_crs(st)
    return {"count": len(crs), "by_status": by_status, "overlapping_crs": overlaps, "change_requests": crs}


def render_changes_md(st, snap, vs=None):
    data = render_changes_data(st, snap)
    lines = [
        "# Change Requests",
        f"Total CRs: **{data['count']}** | By status: " + (
            ", ".join(f"{k}={v}" for k, v in sorted(data["by_status"].items())) or "none"
        ),
        "",
    ]
    if not data["change_requests"]:
        lines.append("_No change requests recorded._")
        return lines
    for cr in data["change_requests"]:
        targets = ", ".join(
            t["subject"] if isinstance(t, dict) else str(t)
            for t in cr["affected_targets"]
        ) or "—"
        imp = cr.get("impact_summary")
        imp_str = (
            f"reqs={imp.get('requirements', 0)}, bindings={imp.get('bindings', 0)}, refs={imp.get('referencing_entities', 0)}"
            if isinstance(imp, dict) else "not assessed"
        )
        lines.append(f"- **`{cr['id']}`** [{cr['cr_status']}] — {cr['title']}")
        lines.append(f"  - Requester: {cr['requester']} | Targets: {targets} | Impact: {imp_str}")
        lines.append(f"  - Approvals: {len(cr['approvals'])} | Linked events: {len(cr['linked_events'])}")
    return lines


def render_baselines_data(st, snap):
    bmap = st.get("baselines") or {}
    mdoc = core.manifest()
    cc = load_change_control(st, mdoc=mdoc)
    rows = []
    for bid in sorted(bmap, key=lambda k: bmap[k].get("seq", 0)):
        bl = bmap[bid]
        drift = baseline_drift(st, bid)
        rows.append({
            "id": bid,
            "title": bl.get("title") or bid,
            "seq": bl.get("seq"),
            "event_id": bl.get("event_id"),
            "state_hash": bl.get("state_hash"),
            "input_set": bl.get("input_set"),
            "entity_count": len(bl.get("entity_versions") or {}),
            "change_control": bl.get("change_control"),
            "freeze_kind": bl.get("freeze_kind"), "status": bl.get("status"), "required_parties": bl.get("required_parties") or [], "signatures": bl.get("signatures") or {}, "qualification_evidence": bl.get("qualification_evidence") or [],
            "changed_since": drift["changed_count"], "added_since": drift["added_count"],
            "provenance": bl.get("provenance"),
        })
    return {"count": len(rows), "active_change_control": cc, "baselines": rows}


def render_baselines_md(st, snap, vs=None):
    data = render_baselines_data(st, snap)
    cc = data["active_change_control"]
    lines = [
        "# Frozen Baselines & Change Control",
        f"Baselines: **{data['count']}** | Active change control: **{cc['mode']}**"
        + (f" (since `{cc['baseline_id']}`)" if cc.get("baseline_id") else ""),
        "",
    ]
    if not data["baselines"]:
        lines.append("_No baselines frozen yet._")
        return lines
    for b in data["baselines"]:
        lines.append(
            f"- **`{b['id']}`** (seq {b['seq']}, state `{short(b['state_hash'])}`, "
            f"{b['entity_count']} entities, +{b['added_since']} added / {b['changed_since']} revised since)"
        )
    return lines


def render_authority_data(st, snap):
    mdoc = core.manifest()
    policy = load_authority_policy(mdoc=mdoc)
    suggestions = suggest_conflict_resolutions(st, snap, mdoc=mdoc)
    return {
        "mode": policy["mode"],
        "rules_count": len(policy["rules"]),
        "rules": policy["rules"],
        "read_scopes": policy["read_scopes"],
        "source_trust_tiers": policy["source_trust_tiers"],
        "conflict_suggestions": suggestions,
    }


def render_authority_md(st, snap, vs=None):
    data = render_authority_data(st, snap)
    lines = [
        "# Authority Policy & Source Trust Hierarchy",
        f"Mode: **{data['mode']}** | Rules: **{data['rules_count']}** | Read scopes: **{len(data['read_scopes'])}**",
        f"Source trust tiers (highest → lowest): `{' > '.join(data['source_trust_tiers'])}`",
        "",
    ]
    if data["rules"]:
        lines.append("## Rules")
        for r in data["rules"]:
            eff = r.get("effect", "allow")
            lines.append(
                f"- [{eff}] role={r.get('role', r.get('roles', '*'))} "
                f"actions={r.get('actions', r.get('action', '*'))} "
                f"kinds={r.get('kinds', '*')} fields={r.get('fields', '*')}"
            )
        lines.append("")
    if data["conflict_suggestions"]:
        lines.append("## Conflict Resolution Suggestions (by Source Trust Tier)")
        for s in data["conflict_suggestions"]:
            w = s.get("suggested")
            w_str = f"{w['value']} ({w['tier']}, source={w['source']})" if w else "no candidate"
            lines.append(f"- `{s['subject']}.{s['field']}`: suggested **{w_str}**")
    else:
        lines.append("_No open field conflicts to rank._")
    return lines


def apply_simulate_governance_checks(base_st, new_sealed, mdoc, val_errors, val_all_warnings):
    """Run authority and change-control checks inside simulate without bloating simulate.py."""
    auth_errs, auth_warns = check_authority_events(base_st, new_sealed, mdoc)
    for av in auth_errs:
        msg = f"authority violation: {av['message']}"
        if msg not in val_errors:
            val_errors.append(msg)
    for aw in auth_warns:
        msg = f"authority warning: {aw['message']}"
        if msg not in val_all_warnings:
            val_all_warnings.append(msg)
    cc_errs, cc_warns = check_change_control_events(base_st, new_sealed, mdoc)
    for cv in cc_errs:
        msg = f"change control violation: {cv['message']}"
        if msg not in val_errors:
            val_errors.append(msg)
    for cw in cc_warns:
        msg = f"change control warning: {cw['message']}"
        if msg not in val_all_warnings:
            val_all_warnings.append(msg)


def apply_supersedes_calc(st, payload, specs):
    """Apply --supersedes-calc specs into payload['field_provenance'][field]['basis']."""
    from .predicates import extract_binding_output
    fp_map = dict(payload.get("field_provenance") if isinstance(payload.get("field_provenance"), dict) else {})
    data_keys = [k for k in (payload.get("data") or {}).keys() if (payload.get("data") or {}).get(k) is not None]
    for spec in specs:
        if "=" in spec:
            fld, _, rhs = spec.partition("=")
            fld = fld.strip()
        else:
            rhs = spec
            if len(data_keys) == 1:
                fld = data_keys[0]
            else:
                raise SotError(
                    f"--supersedes-calc '{spec}' is ambiguous with {len(data_keys)} fields in --data; "
                    "use '<field>=<binding>:<output>'"
                )
        if ":" not in rhs:
            raise SotError(f"--supersedes-calc '{spec}' must be '<binding>:<output>' or '<field>=<binding>:<output>'")
        bid, _, out_key = rhs.partition(":")
        bid, out_key = bid.strip(), out_key.strip()
        b = (st.get("bindings") or {}).get(bid)
        if not b:
            raise SotError(f"unknown calc binding '{bid}' for --supersedes-calc")
        found_val, val_at_time = extract_binding_output(b.get("result"), out_key)
        if not found_val:
            raise SotError(f"calc binding '{bid}' has no output '{out_key}' (run the calc first)")
        run_ev_id = b["runs"][-1]["event_id"] if b.get("runs") else (b["history"][-1] if b.get("history") else None)
        existing_fp = dict(fp_map.get(fld) or {})
        existing_fp.setdefault("kind", "sourced")
        existing_fp.setdefault("origin", "specified")
        existing_fp["basis"] = {
            "binding": bid,
            "output": out_key,
            "value_at_time": val_at_time,
            **({"run_event_id": run_ev_id} if run_ev_id else {}),
        }
        fp_map[fld] = existing_fp
    payload["field_provenance"] = fp_map


def post_recompute_calc_diagnostics(post_st, recorded_bids):
    """Return (calc_violations, calc_suspects) triggered by recorded_bids after recompute."""
    from .predicates import evaluate_requirement_predicates
    calc_viols = [
        v for v in evaluate_requirement_predicates(post_st["entities"], st=post_st)
        if v.get("ref_binding") in recorded_bids
    ]
    calc_suspects = [
        s for s in compute_suspect_items(post_st)
        if s.get("source_id") in recorded_bids
    ]
    return calc_viols, calc_suspects
