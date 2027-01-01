"""Single mandatory commit gate for every event write path in agent-SoT.

Every path that appends or replaces events in events/events.jsonl
(propose, append, bind-calc, resolve, recompute, stage-write, set-governing,
cr, approve, hold, interface, maturity, rejected-alt, principal revoke,
simulate --commit, import-delta, rebase) MUST route through this module.

Low-level log writers refuse to run unless called with the private _GATE_TOKEN.
Identity fields are enforced from the authenticated principal context only.
"""
import copy
import json
import os

from . import core
from .core import (
    SotError,
    advance_state_cache,
    cached_state,
    check_expected_head_state,
    check_expected_subject_versions,
    clone_and_apply,
    log_write_lock,
    read_json,
    seal,
    snapshot_path,
    state_head,
    state_head_prev,
    write_snapshot,
)
from .gov_principals import get_principal_context, is_principal_revoked, log_bypass_attempt
from .provenance import FieldProvenanceError, check_field_provenance_events

__all__ = [
    "enforce_principal_identity",
    "prepare_and_gate_events",
    "commit_events_locked",
    "commit_already_locked",
    "replace_log_after_gate_locked",
    "write_sealed_events_to_log",
    "validate_checkpoint_authority",
    "commit_checkpoint_locked",
]

_GATE_TOKEN = object()


def _load_manifest_dict():
    mp = os.path.join(core.ROOT, "manifest.json")
    if os.path.isfile(mp):
        try:
            doc = read_json(mp)
            return doc if isinstance(doc, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}
    return {}


def _deny(rule, ev, msg):
    log_bypass_attempt(rule, ev, msg)
    raise SotError(msg)


def enforce_principal_identity(ev, base_st, *, is_import=False):
    """Bind and verify event identity against active authenticated principal (fail-closed).

    Returns (event_to_seal, event_for_governance_eval).
    """
    ctx = get_principal_context()
    has_token = ctx.get("actor_assurance") == "token_bound"
    ev_out = copy.deepcopy(ev)
    payload = ev_out.get("payload") if isinstance(ev_out.get("payload"), dict) else {}

    # Active token-bound principal must not itself be revoked
    if has_token:
        rev = is_principal_revoked(actor=ctx.get("actor"), st=base_st)
        if rev is not None:
            _deny(
                "FR-22.principal_revoked", ev_out,
                f"[FR-22.principal_revoked] active principal '{ctx.get('actor')}' is revoked (fail-closed)",
            )

    if is_import:
        # Imported delta events: check revocation against local store state
        imp_actor = ev_out.get("actor")
        if imp_actor and is_principal_revoked(actor=imp_actor, st=base_st) is not None:
            _deny(
                "FR-22.principal_revoked", ev_out,
                f"[FR-22.principal_revoked] imported event actor '{imp_actor}' is revoked in this store (fail-closed)",
            )
        is_human_admin_importer = has_token and ctx.get("principal_type") == "human" and ctx.get("role") == "admin"
        if has_token and not is_human_admin_importer:
            # Non-admin/agent importer cannot import events claiming another actor, higher role, or human principal
            if imp_actor and str(imp_actor) != ctx["actor"]:
                _deny(
                    "FR-22.identity_binding", ev_out,
                    f"[FR-22.identity_binding] import-delta event actor '{imp_actor}' does not match "
                    f"token-bound principal '{ctx['actor']}' (fail-closed)",
                )
            if ev_out.get("role") and str(ev_out["role"]) != ctx["role"]:
                _deny(
                    "FR-22.identity_binding", ev_out,
                    f"[FR-22.identity_binding] import-delta event role '{ev_out['role']}' does not match "
                    f"token-bound principal role '{ctx['role']}' (fail-closed)",
                )
            if ev_out.get("principal_type") and str(ev_out["principal_type"]) != ctx.get("principal_type", "agent"):
                _deny(
                    "FR-22.identity_binding", ev_out,
                    f"[FR-22.identity_binding] import-delta event principal_type '{ev_out['principal_type']}' "
                    f"does not match token-bound principal_type '{ctx.get('principal_type', 'agent')}' (fail-closed)",
                )
        if not is_human_admin_importer:
            if ev_out.get("actor_assurance") == "token_bound":
                _deny(
                    "FR-22.identity_binding", ev_out,
                    "[FR-22.identity_binding] untrusted import-delta cannot import event claiming actor_assurance='token_bound' (fail-closed)",
                )
            if ev_out.get("principal_type") == "human":
                _deny(
                    "FR-22.identity_binding", ev_out,
                    "[FR-22.identity_binding] untrusted import-delta cannot import event claiming principal_type='human' (fail-closed)",
                )
        gov_ev = copy.deepcopy(ev_out)
        if not is_human_admin_importer:
            gov_ev["actor_assurance"] = "self_asserted"
            gov_ev["principal_type"] = ctx.get("principal_type", "agent") if has_token else "agent"
            gov_ev.pop("auth_method", None)
        return ev_out, gov_ev

    # Normal write path (propose, append, simulate --commit, hold, interface, cr, approve, etc.)
    if has_token:
        bound_actor = ctx["actor"]
        bound_role = ctx["role"]
        bound_ptype = ctx.get("principal_type", "agent")
        bound_party = ctx.get("party")
        def _deny_identity_base(rule, ev, msg, actor_mismatch=False):
            from .identity_errors import specific_agent_error
            specific = specific_agent_error(base_st, ev, bound_actor, bound_ptype, actor_mismatch=actor_mismatch)
            if specific:
                _deny(specific[0], ev, specific[1])
            _deny(rule, ev, msg)

        _deny_identity = _deny_identity_base
        _deny_actor_identity = lambda rule, ev, msg: _deny_identity_base(rule, ev, msg, actor_mismatch=True)


        if ev_out.get("actor") is not None and str(ev_out["actor"]) != bound_actor:
            _deny_actor_identity(
                "FR-22.identity_binding", ev_out,
                f"[FR-22.identity_binding] event actor '{ev_out['actor']}' does not match "
                f"token-bound principal '{bound_actor}' (fail-closed)",
            )
        bound_roles = tuple(ctx.get("roles") or (bound_role,))
        if ev_out.get("role") is not None and str(ev_out["role"]) not in bound_roles:
            _deny_identity(
                "FR-22.identity_binding", ev_out,
                f"[FR-22.identity_binding] event role '{ev_out['role']}' does not match "
                f"token-bound principal role(s) {list(bound_roles)} (fail-closed)",
            )
        if ev_out.get("principal_type") is not None and str(ev_out["principal_type"]) != bound_ptype:
            _deny_identity(
                "FR-22.identity_binding", ev_out,
                f"[FR-22.identity_binding] event principal_type '{ev_out['principal_type']}' does not match "
                f"token-bound principal_type '{bound_ptype}' (fail-closed)",
            )
        if ev_out.get("actor_assurance") is not None and str(ev_out["actor_assurance"]) != "token_bound":
            _deny_identity(
                "FR-22.identity_binding", ev_out,
                f"[FR-22.identity_binding] event actor_assurance '{ev_out['actor_assurance']}' does not match 'token_bound'",
            )
        ev_party = ev_out.get("party") or payload.get("party")
        if bound_party:
            if ev_party is not None and str(ev_party) != bound_party:
                _deny_identity(
                    "FR-22.identity_binding", ev_out,
                    f"[FR-22.identity_binding] event party '{ev_party}' does not match "
                    f"token-bound principal party '{bound_party}' (fail-closed)",
                )
            ev_out["party"] = bound_party
        elif ev_party and bound_ptype == "agent":
            _deny_identity(
                "FR-22.identity_binding", ev_out,
                f"[FR-22.identity_binding] agent principal '{bound_actor}' without bound party cannot forge party '{ev_party}'",
            )

        ev_out["actor"] = bound_actor
        ev_out["role"] = bound_role
        ev_out["principal_type"] = bound_ptype
        ev_out["actor_assurance"] = "token_bound"
        return ev_out, ev_out

    # Unauthenticated write path (no --principal-token): fail closed on external_system and enforced governance
    claimed_ext = ev_out.get("external_system") or payload.get("external_system")
    if claimed_ext and ev_out.get("type") != "external_system.registered":
        _deny(
            "INV-04.external_system_auth_required", ev_out,
            f"[INV-04.external_system_auth_required] write declaring external_system '{claimed_ext}' "
            "requires a token-bound principal bound to that external system (fail-closed)",
        )
    if ev_out.get("actor_assurance") == "token_bound":
        _deny(
            "FR-22.identity_binding", ev_out,
            "[FR-22.identity_binding] cannot forge actor_assurance='token_bound' without an authenticated principal token",
        )
    if ev_out.get("principal_type") == "human":
        _deny(
            "FR-22.identity_binding", ev_out,
            "[FR-22.identity_binding] cannot forge principal_type='human' without an authenticated principal token",
        )
    if ev_out.get("actor") and is_principal_revoked(actor=ev_out["actor"], st=base_st) is not None:
        _deny(
            "FR-22.principal_revoked", ev_out,
            f"[FR-22.principal_revoked] actor '{ev_out['actor']}' has been revoked (fail-closed)",
        )
    ev_out["actor_assurance"] = "self_asserted"
    ev_out.pop("principal_type", None)
    return ev_out, ev_out


def _policy_explicitly_grants_anonymous(policy, ev, base_st):
    """Return True iff policy explicitly grants this event's action to role 'anonymous' (wildcards do not count)."""
    from .governance import _as_list, _match_any
    from .policy_actions import EVENT_POLICY_ACTIONS, _granting_rule
    ev_type = ev.get("type")
    action = EVENT_POLICY_ACTIONS.get(ev_type)
    if not action:
        return False
    actions = list(action) if isinstance(action, (list, tuple, set)) else [action]
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    sid = str(ev.get("subject") or "")
    ent = (base_st.get("entities") or {}).get(sid) if isinstance(base_st, dict) else None
    kind = str(p.get("kind") or (ent.get("kind") if isinstance(ent, dict) else None) or "*")
    rules = policy.get("rules") or []
    for act in actions:
        for r in rules:
            if not isinstance(r, dict) or str(r.get("effect", "allow")).lower() != "deny":
                continue
            r_roles = _as_list(r.get("role", r.get("roles")), ("*",))
            if _match_any("anonymous", r_roles) and _match_any(act, _as_list(r.get("actions", r.get("action")), ("*",))):
                if _match_any(kind, _as_list(r.get("kinds", r.get("kind")), ("*",))) and _match_any(sid, _as_list(r.get("subjects", r.get("subject")), ("*",))):
                    return False
        granted = False
        for r in rules:
            if not isinstance(r, dict) or str(r.get("effect", "allow")).lower() == "deny":
                continue
            r_roles = _as_list(r.get("role", r.get("roles")), ())
            if "anonymous" not in r_roles:
                continue
            if not _granting_rule(r):
                continue
            if (_match_any(act, _as_list(r.get("actions", r.get("action")), ("*",)))
                    and _match_any(kind, _as_list(r.get("kinds", r.get("kind")), ("*",)))
                    and _match_any(sid, _as_list(r.get("subjects", r.get("subject")), ("*",)))):
                granted = True
                break
        if not granted:
            return False
    return True


def prepare_and_gate_events(base_st, event_list, *, expected_head=None, expected_subject_versions=None,
                            is_import=False, preserve_sealed=False):
    """Run ALL identity, schema, provenance, authority, change-control, governance, and validation checks."""
    from .cli_lifecycle import run_v2_precommit_checks
    from .governance import AuthorityError, ChangeControlError, check_authority_events, check_change_control_events
    from .predicates import evaluate_requirement_predicates
    from .schema_check import validate, validate_event_schema

    check_expected_head_state(base_st, expected_head)
    if expected_subject_versions:
        check_expected_subject_versions(base_st, expected_subject_versions)

    _, base_head_hash, base_head_seq, _ = state_head(base_st)
    prev = state_head_prev(base_st)
    sealed_list = []
    gov_eval_list = []

    from .role_registry import validate_event_role
    _mdoc_gate = _load_manifest_dict()
    for ev in event_list:
        validate_event_role(ev.get("role"), base_st=base_st, mdoc=_mdoc_gate)
        checked_ev, gov_ev = enforce_principal_identity(ev, base_st, is_import=is_import)
        if preserve_sealed:
            s = checked_ev
            gs = gov_ev
        else:
            from .test_mode import is_test_mode, stamp_test_mode_on_event
            if is_test_mode(base_st) or checked_ev.get("type") == "store.test_mode_declared":
                stamp_test_mode_on_event({"test_mode": True}, checked_ev)
            s = seal(checked_ev, prev)
            gs = s
        from .signoff_registry import enforce_protected_payload_keys
        enforce_protected_payload_keys(base_st, s)
        try:
            validate_event_schema(s)
        except Exception as _sve:
            if s.get("type") == "consumer.classified" and isinstance(s.get("payload"), dict) and s["payload"].get("consumer_class") == "display_only":
                from .governed_reads_events import ALLOWED_DISPLAY_ONLY_DEF_KEYS
                _defn = s["payload"].get("definition")
                if isinstance(_defn, dict) and (set(_defn.keys()) - ALLOWED_DISPLAY_ONLY_DEF_KEYS):
                    raise SotError(f"[INV-23.display_only_forbids_calculation] display_only definition contains disallowed key(s): {sorted(set(_defn.keys()) - ALLOWED_DISPLAY_ONLY_DEF_KEYS)}") from _sve
            raise
        sealed_list.append(s)
        gov_eval_list.append(gs)
        prev = s

    ign_reqs = {s["subject"] for s in sealed_list if s.get("type") == "requirement.defined"} or None
    mdoc = _load_manifest_dict()

    if (not is_import and isinstance(mdoc, dict)
            and str(mdoc.get("require_expected_version", "off")).lower() == "enforce"
            and not expected_subject_versions and not expected_head):
        unguarded = [s["subject"] for s in sealed_list if s.get("type") == "entity.revised"]
        if unguarded:
            raise SotError(f"stale-read protection: revision of {unguarded[0]} requires --expected-version/--if-match or --expected-head")

    fp_viols = check_field_provenance_events(base_st, sealed_list, mdoc)
    if fp_viols:
        subj = fp_viols[0].get("subject") or (sealed_list[0].get("subject") if sealed_list else "unknown")
        raise FieldProvenanceError(subj, fp_viols)

    from .signoff_registry import assert_events_classified_and_protected
    assert_events_classified_and_protected(base_st, gov_eval_list)
    auth_errs, _ = check_authority_events(base_st, gov_eval_list, mdoc)
    from .policy_actions import EVENT_POLICY_ACTIONS
    for _ev in gov_eval_list:
        if _ev.get("type") not in EVENT_POLICY_ACTIONS:
            raise SotError(f"[INV-17.unmapped_event] event type {_ev.get('type')!r} has no policy action mapping (fail-closed)")
    if auth_errs:
        subj = auth_errs[0].get("subject") or (sealed_list[0].get("subject") if sealed_list else "unknown")
        raise AuthorityError(subj, auth_errs)

    cc_errs, _ = check_change_control_events(base_st, gov_eval_list, mdoc)
    if cc_errs:
        subj = cc_errs[0].get("subject") or (sealed_list[0].get("subject") if sealed_list else "unknown")
        raise ChangeControlError(subj, cc_errs)
    from .post_handover import enforce_post_handover_change_control
    enforce_post_handover_change_control(base_st, gov_eval_list)

    run_v2_precommit_checks(base_st, gov_eval_list, mdoc)
    from .v3_gate import run_v3_precommit_checks; run_v3_precommit_checks(base_st, gov_eval_list, mdoc)

    if not is_import and isinstance(base_st, dict) and base_st.get("governance_enabled") is True:
        ctx = get_principal_context()
        if ctx.get("actor_assurance") != "token_bound":
            from .governance import load_authority_policy
            pol = load_authority_policy(mdoc=mdoc, st=base_st)
            if isinstance(pol, dict) and pol.get("mode") == "enforce":
                for _ev in gov_eval_list:
                    if not _policy_explicitly_grants_anonymous(pol, _ev, base_st):
                        _deny(
                            "FR-22.auth_required", _ev,
                            f"[FR-22.auth_required] unauthenticated write '{_ev.get('type')}' rejected: "
                            "governance is enabled with policy mode 'enforce' and no token-bound principal was provided (fail-closed)",
                        )

    base_req_viols = evaluate_requirement_predicates(base_st["entities"], st=base_st)
    touched_subjects = {s["subject"] for s in sealed_list}
    cand_st = clone_and_apply(base_st, sealed_list)
    errors, _ = validate(
        cand_st,
        ignore_req_violations=ign_reqs,
        new_events=sealed_list,
        base_head_seq=base_head_seq,
        base_head_hash=base_head_hash,
        base_req_violations=base_req_viols,
        touched_subjects=touched_subjects,
    )
    if errors:
        raise SotError("event validation failed (log unchanged):\n  " + "\n  ".join(errors))
    return sealed_list, cand_st


def write_sealed_events_to_log(sealed_list, st, *, _gate_token=None):
    """Low-level append to events/events.jsonl. Refuses calls not originating from the commit gate."""
    if _gate_token is not _GATE_TOKEN:
        raise SotError("[GATE.direct_write_forbidden] direct writes to events.jsonl are forbidden; route through commit_gate")
    from .views import materialize
    with open(core.LOG, "a", encoding="utf-8") as f:
        for s in sealed_list:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    advance_state_cache(st, core.LOG)
    if os.path.isfile(snapshot_path(core.LOG)):
        write_snapshot(st, core.LOG)
    materialize(st)


def write_atomic_batch_to_log(sealed, state, *, _gate_token=None):
    if _gate_token is not _GATE_TOKEN:
        raise SotError("[GATE.direct_write_forbidden] direct writes to events.jsonl are forbidden; route through commit_gate")
    import tempfile
    from . import snapshots

    old_mode = os.stat(core.LOG).st_mode & 0o777 if os.path.isfile(core.LOG) else 0o644
    directory = os.path.dirname(core.LOG)
    fd, tmp = tempfile.mkstemp(prefix=".events-batch-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "wb") as out:
            if os.path.isfile(core.LOG):
                with open(core.LOG, "rb") as src:
                    while True:
                        chunk = src.read(1024 * 1024)
                        if not chunk:
                            break
                        out.write(chunk)
            for ev in sealed:
                out.write((json.dumps(ev, ensure_ascii=False) + "\n").encode("utf-8"))
            out.flush()
            os.fsync(out.fileno())
        os.chmod(tmp, old_mode)
        os.replace(tmp, core.LOG)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    advance_state_cache(state, core.LOG)
    if os.path.isfile(snapshot_path(core.LOG)):
        write_snapshot(state, core.LOG)
    from .views import materialize
    materialize(state)


def commit_batch_locked():
    """Persist the current fully gated batch atomically while the caller holds the log lock."""
    from .batch_propose import _STAGED
    batch = _STAGED.get()
    if batch is None or batch["root"] != core.ROOT:
        raise SotError("[GATE.batch_invalid] no staged batch")
    write_atomic_batch_to_log(batch["events"], batch["state"], _gate_token=_GATE_TOKEN)


def commit_already_locked(base_st, event_list, *, expected_head=None, expected_subject_versions=None,
                          dry_run=False, is_import=False, preserve_sealed=False):
    """Gate and commit events while caller already holds log_write_lock()."""
    sealed_list, st = prepare_and_gate_events(
        base_st, event_list,
        expected_head=expected_head,
        expected_subject_versions=expected_subject_versions,
        is_import=is_import,
        preserve_sealed=preserve_sealed,
    )
    if not dry_run:
        write_sealed_events_to_log(sealed_list, st, _gate_token=_GATE_TOKEN)
    return sealed_list, st


def replace_log_after_gate_locked(base_st, new_events, active_merged, merged_st, *, is_import=True):
    """Gate new_events against base_st, then atomically replace active log (used by rebase)."""
    prepare_and_gate_events(base_st, new_events, is_import=is_import, preserve_sealed=True)
    from .views import materialize
    tmp_path = core.LOG + ".rebase.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        for e in active_merged:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, core.LOG)
    advance_state_cache(merged_st, core.LOG)
    if os.path.isfile(snapshot_path(core.LOG)):
        write_snapshot(merged_st, core.LOG)
    materialize(merged_st)


def commit_events_locked(event_list, *, expected_head=None, expected_subject_versions=None,
                         dry_run=False, is_import=False, preserve_sealed=False):
    """Acquire log_write_lock, check tx_id idempotency, run full commit gate, and write."""
    from .batch_propose import staged_commit
    staged = staged_commit(
        event_list, expected_head=expected_head,
        expected_subject_versions=expected_subject_versions,
        dry_run=dry_run, is_import=is_import, preserve_sealed=preserve_sealed,
    )
    if staged is not None:
        return staged
    if dry_run:
        sealed_list, _ = prepare_and_gate_events(
            cached_state(), event_list,
            expected_head=expected_head,
            expected_subject_versions=expected_subject_versions,
            is_import=is_import,
            preserve_sealed=preserve_sealed,
        )
        return sealed_list
    with log_write_lock():
        from .idempotency import check_tx_id_events, stamp_active_tx_id
        event_list = stamp_active_tx_id(event_list)
        base_st = cached_state()
        replayed = check_tx_id_events(base_st, event_list)
        if replayed is not None:
            return replayed
        sealed_list, _ = commit_already_locked(
            base_st, event_list,
            expected_head=expected_head,
            expected_subject_versions=expected_subject_versions,
            dry_run=False,
            is_import=is_import,
            preserve_sealed=preserve_sealed,
        )
        return sealed_list


def validate_checkpoint_authority(cp_body, base_st, rotate=False):
    """Validate principal identity and authority for checkpoint.sealed via AUTHORITY_TABLE BEFORE touching archive or log."""
    from .authority import evaluate_authority_table

    ev_to_seal, gov_ev = enforce_principal_identity(cp_body, base_st, is_import=False)
    errs = evaluate_authority_table(base_st, gov_ev, rotate=rotate)
    if errs:
        code, msg = errs[0]
        _deny(code, gov_ev, msg)
    from .governance import AuthorityError, load_authority_policy
    from .policy_actions import check_mapped_events
    _root_policy = load_authority_policy(st=base_st)
    if _root_policy.get("mode") == "enforce":
        _viols = check_mapped_events(base_st, [gov_ev], _root_policy)
        if _viols:
            raise AuthorityError(gov_ev.get("subject"), _viols)
    return ev_to_seal, gov_ev


def commit_checkpoint_locked(cp_body, last_ev, base_st, lp, rotate=False):
    """Seal and write a checkpoint.sealed event through the mandatory commit gate (caller holds log_write_lock)."""
    ev_to_seal, _ = validate_checkpoint_authority(cp_body, base_st, rotate=rotate)
    cp_ev = seal(ev_to_seal, last_ev)
    if rotate:
        tmp_log = lp + f".tmp.{os.getpid()}"
        with open(tmp_log, "w", encoding="utf-8") as lf:
            lf.write(json.dumps(cp_ev, ensure_ascii=False) + "\n")
            lf.flush()
            os.fsync(lf.fileno())
        os.replace(tmp_log, lp)
    else:
        with open(lp, "a", encoding="utf-8") as lf:
            lf.write(json.dumps(cp_ev, ensure_ascii=False) + "\n")
            lf.flush()
            os.fsync(lf.fileno())
    return cp_ev
