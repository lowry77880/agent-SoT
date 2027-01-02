"""Single unified 7-stage commit-gate pipeline for CLI, MCP, and batch writes.

Fixed stage order:
  1. identity_binding: identity/token binding mismatch -> FR-22.identity_binding
  2. protected_keys: protected payload keys (INV-26) & default-deny classification
  3. event_family_authority: principal authority from SIGNOFF_REGISTRY with test_mode resolved ONCE
  4. separation_of_duties: FR-29.* and INV-24.self_* BEFORE generic role denial
  5. role_denial: generic role denial (FR-22.authority_role_denied / signoff roles / policy / auth_required)
  6. change_control: post-handover & baseline change control
  7. domain_and_subject_validation: schema, provenance, v2/v3 domain validators, and full state validate()
"""
import copy

from . import core
from .core import (
    SotError,
    check_expected_head_state,
    check_expected_subject_versions,
    clone_and_apply,
    seal,
    state_head,
    state_head_prev,
)
from .gov_principals import get_principal_context, log_bypass_attempt
from .provenance import FieldProvenanceError, check_field_provenance_events

PIPELINE_STAGES = (
    "identity_binding",
    "protected_keys",
    "event_family_authority",
    "separation_of_duties",
    "role_denial",
    "change_control",
    "domain_and_subject_validation",
)


def _ev_scope(st, ev):
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    ent = (st.get("entities") or {}).get(ev.get("subject")) if isinstance(st, dict) else None
    return p.get("kind") or (ent.get("kind") if isinstance(ent, dict) else None) or "*"


def _stage1_identity_binding(base_st, event_list, mdoc, *, is_import=False, preserve_sealed=False):
    """Stage 1: role syntax + token/principal identity binding -> FR-22.identity_binding."""
    from .commit_gate import enforce_principal_identity
    from .role_registry import validate_event_role
    from .test_mode import is_test_mode, stamp_test_mode_on_event

    prev = state_head_prev(base_st)
    sealed_list = []
    gov_eval_list = []
    for ev in event_list:
        validate_event_role(ev.get("role"), base_st=base_st, mdoc=mdoc)
        checked_ev, gov_ev = enforce_principal_identity(ev, base_st, is_import=is_import)
        if preserve_sealed:
            s, gs = checked_ev, gov_ev
        else:
            if is_test_mode(base_st) or checked_ev.get("type") == "store.test_mode_declared":
                stamp_test_mode_on_event({"test_mode": True}, checked_ev)
            s = seal(checked_ev, prev)
            gs = s
        sealed_list.append(s)
        gov_eval_list.append(gs)
        prev = s
    return sealed_list, gov_eval_list


def _stage2_protected_keys(base_st, gov_eval_list):
    """Stage 2: protected payload keys (INV-26.test_mode_irreversible) & default-deny classification."""
    from .signoff_registry import assert_events_classified_and_protected
    assert_events_classified_and_protected(base_st, gov_eval_list)


def _stage3_event_family_authority(base_st, gov_eval_list):
    """Stage 3: event-family principal authority from SIGNOFF_REGISTRY (test_mode resolved ONCE)."""
    from .authority import is_store_governed
    from .gov_principals import check_human_principal
    from .signoff_registry import enforce_signoff_principal

    sim_st = copy.deepcopy(base_st) if isinstance(base_st, dict) else {}
    ctx = get_principal_context()
    for ev in gov_eval_list:
        gov_store = is_store_governed(sim_st)
        ptype = ev.get("principal_type") or ctx.get("principal_type")
        assurance = ev.get("actor_assurance") or ctx.get("actor_assurance") or core.get_actor_assurance()
        scope = _ev_scope(sim_st, ev)
        errs = []

        def _emit(code, msg):
            errs.append((code, msg))

        enforce_signoff_principal(sim_st, ev, scope, ptype, assurance, gov_store, check_human_principal, _emit)
        if errs:
            log_bypass_attempt(errs[0][0], ev, errs[0][1])
            raise SotError("; ".join(m for _, m in errs))
        # Advance minimal store governance/test_mode flags across a batch.
        t = ev.get("type")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        if t == "store.test_mode_declared" and p.get("enabled") is not False:
            sim_st["test_mode"] = True
        elif t == "store.experimental_enabled" and p.get("enabled") is not False:
            _ef = str(p.get("feature") or "").strip().lower()
            if _ef:
                sim_st.setdefault("experimental_features", {})[_ef] = True
        elif t == "store.governance_enabled" and p.get("governance_enabled") is True:
            sim_st["governance_enabled"] = True


def _stage4_separation_of_duties(base_st, gov_eval_list):
    """Stage 4: separation of duties (FR-29.*, INV-24.self_*) BEFORE generic role denial."""

    # Track review packages/assumptions and calculator authors across the batch.
    revs = copy.deepcopy(base_st.get("reviews") or {}) if isinstance(base_st, dict) else {}
    rstate = copy.deepcopy(base_st.get("review_state") or {}) if isinstance(base_st, dict) else {}
    assumps = copy.deepcopy(base_st.get("review_assumptions") or {}) if isinstance(base_st, dict) else {}
    cq = copy.deepcopy((base_st.get("calc_qual") or {"calculators": {}})) if isinstance(base_st, dict) else {"calculators": {}}
    from .review import get_deliverable_originators

    def _review_originators(subject_id):
        origs = set()
        rec = revs.get(subject_id)
        if isinstance(rec, dict) and rec.get("originator"):
            origs.add(str(rec["originator"]).strip())
        rs = rstate.get(subject_id)
        if isinstance(rs, dict) and isinstance(rs.get("originators_since_approved"), (list, tuple, set)):
            origs.update(str(x).strip() for x in rs["originators_since_approved"] if str(x).strip())
        if isinstance(base_st, dict):
            try:
                origs.update(str(x).strip() for x in (get_deliverable_originators(base_st, subject_id) or []) if str(x).strip())
            except Exception:
                pass
        return origs

    def _review_checkers(subject_id):
        chks = set()
        rec = revs.get(subject_id)
        if isinstance(rec, dict) and rec.get("checker"):
            chks.add(str(rec["checker"]).strip())
        rs = rstate.get(subject_id)
        if isinstance(rs, dict):
            chk_app = rs.get("checker_approval")
            if isinstance(chk_app, dict) and chk_app.get("actor"):
                chks.add(str(chk_app["actor"]).strip())
            chk = rs.get("check")
            if isinstance(chk, dict) and chk.get("result") == "pass" and chk.get("actor"):
                chks.add(str(chk["actor"]).strip())
        return chks

    for ev in gov_eval_list:
        t = ev.get("type")
        sid = ev.get("subject")
        actor = str(ev.get("actor") or "").strip()
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}

        if t == "review.issued_for_review":
            orig = str(p.get("originator") or actor).strip()
            revs[sid] = {"originator": orig, "checker": None}
            for a in (p.get("assumptions") or []):
                if isinstance(a, dict) and a.get("assumption_id"):
                    assumps[a["assumption_id"]] = {"originator": orig, "review_id": sid}

        elif t == "review.checked":
            origs = _review_originators(sid)
            if actor and actor in origs:
                raise SotError(
                    f"[FR-29.self_check_denied] actor '{actor}' is an originator of review '{sid}' "
                    "and cannot check their own work"
                )
            revs.setdefault(sid, {"originator": next(iter(origs), None), "checker": None})["checker"] = actor

        elif t == "review.approved":
            origs = _review_originators(sid)
            chks = _review_checkers(sid)
            stage = str(p.get("stage") or "approver").strip().lower()
            if actor and actor in origs:
                raise SotError(
                    f"[FR-29.originator_approval_denied] actor '{actor}' is an originator of review '{sid}' "
                    "and cannot approve their own work"
                )
            if stage != "checker" and actor and actor in chks:
                raise SotError(
                    f"[FR-29.same_checker_and_approver] actor '{actor}' checked review '{sid}' "
                    "and cannot also approve it (checker and approver must be distinct)"
                )

        elif t == "review.assumption_dispositioned":
            origs = _review_originators(sid)
            arec = assumps.get(sid)
            if isinstance(arec, dict) and arec.get("originator"):
                origs.add(str(arec["originator"]).strip())
            if actor and actor in origs:
                raise SotError(
                    f"[FR-29.originator_assumption_denied] actor '{actor}' is an originator of assumption '{sid}' "
                    "and cannot disposition their own assumption"
                )

        elif t == "calculator.registered":
            c = cq["calculators"].setdefault(sid, {"authors": [], "versions": {}})
            if actor and actor not in c["authors"]:
                c["authors"].append(actor)

        elif t == "calculator.version_published":
            c = cq["calculators"].setdefault(sid, {"authors": [], "versions": {}})
            ver = str(p.get("version") or "").strip()
            if ver:
                c.setdefault("versions", {})[ver] = {"author": actor}

        elif t == "calculator.qualified":
            c = cq["calculators"].get(sid) or {}
            ver = str(p.get("version") or "").strip()
            vrec = (c.get("versions") or {}).get(ver) if isinstance(c.get("versions"), dict) else None
            authors = set(c.get("authors") or [])
            if isinstance(vrec, dict) and vrec.get("author"):
                authors.add(vrec["author"])
            if actor and actor in authors:
                raise SotError(
                    f"[INV-24.self_qualification_forbidden] calculator author '{actor}' cannot qualify their own calculator '{sid}@{ver}'"
                )

        elif t == "calculator.deprecated":
            c = cq["calculators"].get(sid) or {}
            ver = str(p.get("version") or "").strip()
            vrec = (c.get("versions") or {}).get(ver) if isinstance(c.get("versions"), dict) else None
            authors = set(c.get("authors") or [])
            if isinstance(vrec, dict) and vrec.get("author"):
                authors.add(vrec["author"])
            if actor and actor in authors:
                raise SotError(
                    f"[INV-24.self_deprecation_forbidden] calculator author '{actor}' cannot deprecate their own calculator '{sid}@{ver}'"
                )


def _stage5_role_denial(base_st, gov_eval_list, mdoc, *, is_import=False):
    """Stage 5: generic role denial, authority policy, and unauthenticated enforce-mode rejection."""
    from .authority import is_store_governed
    from .commit_gate import _deny, _policy_explicitly_grants_anonymous
    from .governance import AuthorityError, check_authority_events, load_authority_policy
    from .policy_actions import EVENT_POLICY_ACTIONS
    from .signoff_registry import enforce_signoff_role

    sim_st = copy.deepcopy(base_st) if isinstance(base_st, dict) else {}
    for ev in gov_eval_list:
        if ev.get("type") not in EVENT_POLICY_ACTIONS:
            raise SotError(f"[INV-17.unmapped_event] event type {ev.get('type')!r} has no policy action mapping (fail-closed)")
        gov_store = is_store_governed(sim_st)
        scope = _ev_scope(sim_st, ev)
        errs = []

        def _emit(code, msg):
            errs.append((code, msg))

        enforce_signoff_role(sim_st, ev, scope, gov_store, _emit)
        if errs:
            log_bypass_attempt(errs[0][0], ev, errs[0][1])
            raise SotError("; ".join(m for _, m in errs))
        t = ev.get("type")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        if t == "store.governance_enabled" and p.get("governance_enabled") is True:
            sim_st["governance_enabled"] = True

    auth_errs, _ = check_authority_events(base_st, gov_eval_list, mdoc)
    if auth_errs:
        subj = auth_errs[0].get("subject") or (gov_eval_list[0].get("subject") if gov_eval_list else "unknown")
        raise AuthorityError(subj, auth_errs)

    if not is_import and isinstance(base_st, dict) and base_st.get("governance_enabled") is True:
        ctx = get_principal_context()
        if ctx.get("actor_assurance") != "token_bound":
            pol = load_authority_policy(mdoc=mdoc, st=base_st)
            if isinstance(pol, dict) and pol.get("mode") == "enforce":
                for ev in gov_eval_list:
                    if not _policy_explicitly_grants_anonymous(pol, ev, base_st):
                        _deny(
                            "FR-22.auth_required", ev,
                            f"[FR-22.auth_required] unauthenticated write '{ev.get('type')}' rejected: "
                            "governance is enabled with policy mode 'enforce' and no token-bound principal was provided (fail-closed)",
                        )


def _stage6_change_control(base_st, gov_eval_list, mdoc):
    """Stage 6: post-handover & baseline change control."""
    from .governance import ChangeControlError, check_change_control_events
    from .post_handover import enforce_post_handover_change_control

    cc_errs, _ = check_change_control_events(base_st, gov_eval_list, mdoc)
    if cc_errs:
        subj = cc_errs[0].get("subject") or (gov_eval_list[0].get("subject") if gov_eval_list else "unknown")
        raise ChangeControlError(subj, cc_errs)
    enforce_post_handover_change_control(base_st, gov_eval_list)


def _stage7_domain_and_subject_validation(base_st, sealed_list, gov_eval_list, mdoc, *,
                                          expected_head=None, expected_subject_versions=None, is_import=False):
    """Stage 7: schema, provenance, v2/v3 domain checks, and full state validate()."""
    from .cli_lifecycle import run_v2_precommit_checks
    from .predicates import evaluate_requirement_predicates
    from .schema_check import validate, validate_event_schema
    from .v3_gate import run_v3_precommit_checks

    for s in sealed_list:
        try:
            validate_event_schema(s)
        except Exception as _sve:
            if s.get("type") == "consumer.classified" and isinstance(s.get("payload"), dict) and s["payload"].get("consumer_class") == "display_only":
                from .governed_reads_events import ALLOWED_DISPLAY_ONLY_DEF_KEYS
                _defn = s["payload"].get("definition")
                if isinstance(_defn, dict) and (set(_defn.keys()) - ALLOWED_DISPLAY_ONLY_DEF_KEYS):
                    raise SotError(
                        f"[INV-23.display_only_forbids_calculation] display_only definition contains disallowed key(s): "
                        f"{sorted(set(_defn.keys()) - ALLOWED_DISPLAY_ONLY_DEF_KEYS)}"
                    ) from _sve
            raise

    fp_viols = check_field_provenance_events(base_st, sealed_list, mdoc)
    if fp_viols:
        subj = fp_viols[0].get("subject") or (sealed_list[0].get("subject") if sealed_list else "unknown")
        raise FieldProvenanceError(subj, fp_viols)

    run_v2_precommit_checks(base_st, gov_eval_list, mdoc)
    run_v3_precommit_checks(base_st, gov_eval_list, mdoc)

    _, base_head_hash, base_head_seq, _ = state_head(base_st)
    ign_reqs = {s["subject"] for s in sealed_list if s.get("type") == "requirement.defined"} or None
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
    return cand_st


def run_gate_pipeline(base_st, event_list, mdoc, *, expected_head=None, expected_subject_versions=None,
                      is_import=False, preserve_sealed=False):
    """Execute the single 7-stage commit-gate pipeline and return (sealed_list, cand_st)."""
    check_expected_head_state(base_st, expected_head)
    if expected_subject_versions:
        check_expected_subject_versions(base_st, expected_subject_versions)
    if (not is_import and isinstance(mdoc, dict)
            and str(mdoc.get("require_expected_version", "off")).lower() == "enforce"
            and not expected_subject_versions and not expected_head):
        unguarded = [e.get("subject") for e in event_list if isinstance(e, dict) and e.get("type") == "entity.revised"]
        if unguarded:
            raise SotError(f"stale-read protection: revision of {unguarded[0]} requires --expected-version/--if-match or --expected-head")

    sealed_list, gov_eval_list = _stage1_identity_binding(
        base_st, event_list, mdoc, is_import=is_import, preserve_sealed=preserve_sealed
    )
    _stage2_protected_keys(base_st, gov_eval_list)
    _stage3_event_family_authority(base_st, gov_eval_list)
    _stage4_separation_of_duties(base_st, gov_eval_list)
    _stage5_role_denial(base_st, gov_eval_list, mdoc, is_import=is_import)
    _stage6_change_control(base_st, gov_eval_list, mdoc)
    cand_st = _stage7_domain_and_subject_validation(
        base_st, sealed_list, gov_eval_list, mdoc,
        expected_head=expected_head,
        expected_subject_versions=expected_subject_versions,
        is_import=is_import,
    )
    return sealed_list, cand_st
