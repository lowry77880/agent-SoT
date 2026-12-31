"""In-log governance policy (policy.updated events, time-travel, SoD & migrate-policy) (v2.0-alpha.3).

Fixes M4 structurally: authority_policy changes become hash-chained policy.updated events in
events.jsonl so policy history is auditable and time-travelable with --as-of.
Legacy manifest.json / authority_policy_file continues to work as a fallback when no
policy.updated event exists in the log yet. Once in-log policy exists, it governs.
"""
import copy
import json
import os

from . import core
from .core import SotError, canonical, now_iso, sha, store_permissions

__all__ = [
    "DEFAULT_POLICY_SUBJECT",
    "DEFAULT_POLICY_ADMIN_ROLES",
    "normalize_policy_dict",
    "active_policy_from_state",
    "policy_history_from_state",
    "apply_policy_event",
    "check_policy_update_authority",
    "read_manifest_raw_policy",
    "build_policy_updated_event",
]

DEFAULT_POLICY_SUBJECT = "policy.authority"
DEFAULT_POLICY_ADMIN_ROLES = frozenset({"owner", "architect", "governance", "admin", "lead"})

_DEFAULT_SOURCE_TRUST_TIERS = (
    "regulator",
    "client_spec",
    "approved_design",
    "standard",
    "vendor_data",
    "calculated",
    "assumption",
)


def _normalize_sod(val):
    if val is True:
        return {
            "conflict_resolution": True,
            "change_approval": True,
            "waiver_approval": True,
            "policy_update": True,
            "candidate_confirmation": True,
        }
    if isinstance(val, dict):
        return {
            "conflict_resolution": bool(val.get("conflict_resolution", False)),
            "change_approval": bool(val.get("change_approval", False)),
            "waiver_approval": bool(val.get("waiver_approval", False)),
            "policy_update": bool(val.get("policy_update", val.get("change_approval", False))),
            "candidate_confirmation": bool(val.get("candidate_confirmation", True)),
        }
    return {
        "conflict_resolution": False,
        "change_approval": False,
        "waiver_approval": False,
        "policy_update": False,
        "candidate_confirmation": True,
    }


def normalize_policy_dict(raw, source="log", event_id=None, seq=None):
    """Validate and normalize a raw authority_policy dict into canonical form."""
    from .governance import AuthorityError
    if not isinstance(raw, dict):
        raise AuthorityError("policy", [{
            "guard": "authority_policy",
            "message": "policy payload must be a JSON object (fail-closed)",
        }])
    raw_mode = raw.get("mode", "off")
    mode = str(raw_mode).lower()
    if mode not in ("off", "warn", "enforce"):
        raise AuthorityError("policy", [{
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
        tiers = list(_DEFAULT_SOURCE_TRUST_TIERS)
    rules = raw.get("rules") if isinstance(raw.get("rules"), list) else []
    sod = _normalize_sod(raw.get("separation_of_duties"))
    read_scopes = raw.get("read_scopes") if isinstance(raw.get("read_scopes"), dict) else {}
    policy_admins = raw.get("policy_admins")
    if isinstance(policy_admins, list) and policy_admins:
        admins = [str(r).strip() for r in policy_admins if isinstance(r, str) and r.strip()]
    else:
        admins = sorted(DEFAULT_POLICY_ADMIN_ROLES)
    out = {
        "configured": True,
        "source": source,
        "mode": mode,
        "source_trust_tiers": tiers,
        "rules": copy.deepcopy(rules),
        "separation_of_duties": sod,
        "read_scopes": copy.deepcopy(read_scopes),
        "allow_floor_waivers": bool(raw.get("allow_floor_waivers", False)),
        "policy_admins": admins,
    }
    for k, v in raw.items():
        if k not in out and k not in ("configured", "source", "event_id", "seq"):
            out[k] = copy.deepcopy(v)
    if event_id is not None:
        out["event_id"] = event_id
    if seq is not None:
        out["seq"] = seq
    return out


def active_policy_from_state(st):
    """Return active in-log normalized policy dict from materialized state, or None."""
    if isinstance(st, dict) and isinstance(st.get("policy"), dict):
        return st["policy"]
    return None


def policy_history_from_state(st):
    """Return chronological list of in-log policy.updated entries from state."""
    if isinstance(st, dict) and isinstance(st.get("policy_history"), list):
        return list(st["policy_history"])
    return []


def apply_policy_event(st, ev):
    """Apply a policy.updated event to materialized state in-place."""
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    raw_pol = p.get("policy")
    if not isinstance(raw_pol, dict):
        st["errors"].append(f"{ev.get('event_id')}: policy.updated payload.policy must be a JSON object")
        return st
    try:
        norm = normalize_policy_dict(
            raw_pol, source="log", event_id=ev.get("event_id"), seq=ev.get("seq"),
        )
    except Exception as exc:
        st["errors"].append(f"{ev.get('event_id')}: invalid policy.updated: {exc}")
        return st
    st["policy"] = norm
    st.setdefault("policy_history", []).append({
        "event_id": ev.get("event_id"),
        "seq": ev.get("seq"),
        "subject": ev.get("subject") or DEFAULT_POLICY_SUBJECT,
        "timestamp": ev.get("timestamp"),
        "actor": ev.get("actor"),
        "role": ev.get("role"),
        "rationale": ev.get("rationale"),
        "migration_source": p.get("migration_source"),
        "approval_ref": p.get("approval_ref"),
        "change_request_ref": p.get("change_request_ref"),
        "policy_hash": sha(raw_pol)[:16],
        "policy": copy.deepcopy(raw_pol),
    })
    return st


def _is_policy_admin(role, current_policy=None):
    if not role:
        return False
    if isinstance(current_policy, dict) and isinstance(current_policy.get("policy_admins"), list):
        if role in current_policy["policy_admins"]:
            return True
    if role in DEFAULT_POLICY_ADMIN_ROLES:
        return True
    perms = store_permissions().get(role, set())
    return bool(perms & {"approve", "govern", "policy"})


def check_policy_update_authority(st, ev, mdoc=None):
    """Enforce authority and separation of duties before appending a policy.updated event."""
    from .governance import AuthorityError, load_authority_policy
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    raw_pol = p.get("policy")
    # Fail-closed validation of the proposed policy itself
    normalize_policy_dict(raw_pol, source="log")
    from .policy_actions import validate_principal_rules
    validate_principal_rules(raw_pol)

    cur_policy = active_policy_from_state(st) or load_authority_policy(mdoc=mdoc, st=st)
    role = ev.get("role")
    actor = ev.get("actor") or role
    subject = ev.get("subject") or DEFAULT_POLICY_SUBJECT

    if not _is_policy_admin(role, cur_policy):
        raise AuthorityError(subject, [{
            "guard": "policy_authority",
            "role": role,
            "message": f"role '{role}' is not authorized to update governance policy (allowed: {cur_policy.get('policy_admins')})",
        }])

    has_existing_in_log = active_policy_from_state(st) is not None
    is_migration = (p.get("migration_source") == "manifest") and not has_existing_in_log
    if is_migration:
        return []

    sod = (cur_policy or {}).get("separation_of_duties") or {}
    needs_sod = has_existing_in_log or bool(sod.get("policy_update")) or bool(sod.get("change_approval"))
    if not needs_sod:
        return []

    approval_ref = p.get("approval_ref")
    cr_ref = p.get("change_request_ref")

    if approval_ref:
        approvals = st.get("approvals") if isinstance(st, dict) else []
        match = None
        for ap in reversed(approvals or []):
            if ap.get("event_id") == approval_ref and ap.get("decision") == "approved":
                match = ap
                break
        if match is None:
            raise AuthorityError(subject, [{
                "guard": "policy_sod",
                "message": f"policy.updated approval_ref '{approval_ref}' not found or not an 'approved' approval.recorded event",
            }])
        from .gov_conflicts import is_approval_record_authentic, store_has_governance
        if store_has_governance(st) and (match.get("subject") != subject or not is_approval_record_authentic(st, match)):
            raise AuthorityError(subject, [{
                "guard": "policy_authority",
                "message": f"policy.updated approval_ref '{approval_ref}' must be an authentic token-bound human approval on '{subject}'",
            }])
        ap_actor = match.get("actor") or match.get("role")
        if ap_actor == actor:
            raise AuthorityError(subject, [{
                "guard": "separation_of_duties",
                "message": f"separation of duties violation: actor '{actor}' cannot self-approve policy.updated (approval_ref '{approval_ref}')",
            }])
        if not _is_policy_admin(match.get("role"), cur_policy):
            raise AuthorityError(subject, [{
                "guard": "policy_authority",
                "message": f"approver role '{match.get('role')}' on '{approval_ref}' is not authorized to approve policy updates",
            }])
        return []

    if cr_ref:
        ent = (st.get("entities") or {}).get(cr_ref) if isinstance(st, dict) else None
        if not ent or ent.get("kind") != "change_request":
            raise AuthorityError(subject, [{
                "guard": "policy_sod",
                "message": f"policy.updated change_request_ref '{cr_ref}' does not reference a valid change_request",
            }])
        cdata = ent.get("data") or {}
        if cdata.get("cr_status") != "approved":
            raise AuthorityError(subject, [{
                "guard": "policy_sod",
                "message": f"change request '{cr_ref}' has status '{cdata.get('cr_status')}' (must be 'approved')",
            }])
        cr_targets = list(cdata.get("affected_targets") or cdata.get("targets") or [])
        if subject not in cr_targets:
            raise AuthorityError(subject, [{
                "guard": "policy_sod",
                "message": f"change request '{cr_ref}' must target '{subject}' (found targets={cr_targets})",
            }])
        from .gov_conflicts import is_approval_record_authentic, store_has_governance
        if store_has_governance(st):
            auth_apps = [
                ap for ap in (st.get("approvals") or [])
                if ap.get("subject") == cr_ref
                and is_approval_record_authentic(st, ap)
                and _is_policy_admin(ap.get("role"), cur_policy)
                and (ap.get("actor") or ap.get("role")) != actor
            ]
            if not auth_apps:
                raise AuthorityError(subject, [{
                    "guard": "separation_of_duties",
                    "message": f"change request '{cr_ref}' requires an authentic token-bound human policy-admin approval from an actor distinct from '{actor}'",
                }])
            return []
        approver = cdata.get("approved_by") or cdata.get("approver")
        if not approver or approver == actor:
            raise AuthorityError(subject, [{
                "guard": "separation_of_duties",
                "message": f"separation of duties violation: change request '{cr_ref}' requires a distinct approver from '{actor}'",
            }])
        return []

    raise AuthorityError(subject, [{
        "guard": "separation_of_duties",
        "message": (
            "updating an active governance policy requires an approval_ref (from 'sot.py approve policy.authority ...') "
            "or approved change_request_ref signed by a different actor"
        ),
    }])


def read_manifest_raw_policy(mdoc=None, root=None):
    """Read raw authority_policy dict from manifest.json or authority_policy_file, or None."""
    base_root = root or core.ROOT
    if mdoc is None:
        mp = os.path.join(base_root, "manifest.json")
        mdoc = core.read_json(mp) if os.path.isfile(mp) else {}
    if not isinstance(mdoc, dict):
        return None
    if isinstance(mdoc.get("authority_policy"), dict):
        return copy.deepcopy(mdoc["authority_policy"])
    p = mdoc.get("authority_policy_file")
    if isinstance(p, str) and p.strip():
        fpath = p if os.path.isabs(p) else os.path.join(base_root, p)
        if not os.path.isfile(fpath):
            raise SotError(f"configured authority_policy_file '{p}' does not exist")
        raw = core.read_json(fpath)
        if not isinstance(raw, dict):
            raise SotError(f"configured authority_policy_file '{p}' must contain a JSON object")
        return copy.deepcopy(raw)
    return None


def _policy_evidence(evidence):
    if not evidence:
        return []
    from .evidence_rules import parse_policy_evidence
    return parse_policy_evidence(evidence)


def build_policy_updated_event(policy_dict, role, actor=None, rationale=None, subject=DEFAULT_POLICY_SUBJECT,
                               approval_ref=None, change_request_ref=None, migration_source=None,
                               evidence=None, timestamp=None):
    """Construct an unsealed policy.updated event dict."""
    payload = {"policy": copy.deepcopy(policy_dict)}
    if approval_ref:
        payload["approval_ref"] = approval_ref
    if change_request_ref:
        payload["change_request_ref"] = change_request_ref
    if migration_source:
        payload["migration_source"] = migration_source
    return {
        "type": "policy.updated",
        "subject": subject or DEFAULT_POLICY_SUBJECT,
        "actor": actor or role,
        "role": role,
        "timestamp": timestamp or now_iso(),
        "rationale": rationale or "Update governance authority policy",
        "evidence": _policy_evidence(evidence),
        "parents": [],
        "input_set": None,
        "status": "Verified",
        "payload": payload,
    }
