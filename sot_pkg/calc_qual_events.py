"""Commit-gate validation and deterministic replay for Calculator Qualification (§3.13, INV-24)."""
import copy; from .perf_cache import lazy_copy as _lazy_copy

from .calc_qual import (
    CALC_QUAL_EVENT_TYPES,
    binding_calc_qual_state,
    capture_handover_qualification_evidence,
    check_validity_envelope,
    ensure_cq_state,
    is_calc_qual_active,
    qualifier_roles,
    resolve_calculator_version,
    resolve_library_store,
    verify_library_version_pin,
)
from .core import SotError
from .lifecycle_v3 import bump_entity_version, make_initial_entity


def _has_frozen_handover(st):
    from .post_handover import has_enforced_handover_freeze
    return has_enforced_handover_freeze(st)


def _co_is_approved(st, co_id):
    if not co_id:
        return False
    co = (st.get("entities") or {}).get(co_id)
    if not isinstance(co, dict) or co.get("kind") != "change_order":
        return False
    st_val = str((co.get("data") or {}).get("co_status") or co.get("status") or "").lower()
    return st_val in ("approved", "verified")


def _extract_calc_ref_from_binding_payload(p, existing_b=None):
    cid = p.get("calculator_id")
    cver = p.get("calculator_version")
    csha = p.get("code_sha256")
    eng = p.get("engine") if isinstance(p.get("engine"), dict) else {}
    if not cid and isinstance(eng.get("name"), str) and eng["name"].startswith("calculator:"):
        cid = eng["name"]
    if not cver and cid:
        cver = eng.get("version")
    if isinstance(existing_b, dict):
        cid = cid or existing_b.get("calculator_id")
        cver = cver or existing_b.get("calculator_version")
        csha = csha or existing_b.get("code_sha256")
    return cid, cver, csha


def _check_live_library_not_withdrawn(st, b, label):
    """Live library check at verification/approval time so withdrawal never depends on last sync."""
    cid = b.get("calculator_id")
    cver = str(b.get("calculator_version") or "")
    if not cid or not cver:
        return
    cq = ensure_cq_state(st)
    ad = (cq.get("adoptions") or {}).get(cid)
    if not isinstance(ad, dict):
        return
    lpath = ad.get("library_path")
    lsid = ad.get("library_store_id")
    if not lpath and not lsid:
        return
    lib = resolve_library_store(lpath, lsid)
    lib_v = resolve_calculator_version(lib["state"], cid, cver)
    pinned_sha = b.get("code_sha256") or (ad.get("code_sha256") if str(ad.get("version") or "") == cver else "")
    pinned_qid = ad.get("qualification_event_id") if str(ad.get("version") or "") == cver else ""
    verify_library_version_pin(lib_v, pinned_sha, pinned_qid, cid, cver)
    if lib_v.get("status") == "withdrawn":
        raise SotError(
            f"[INV-24.version_withdrawn] live library check failed for '{label}': '{cid}@{cver}' is withdrawn in library '{lsid}'"
        )


def _check_binding_verifiable(st, b, label, allow_working_basis=False, operating_case=None):
    """Gate rule: verify/approve/accept enforces live library check, qualification, and envelope.
    Withdrawn is ALWAYS rejected (even with working_basis). Unqualified/unadopted/out-of-envelope
    are rejected unless allow_working_basis=True (fact.accepted --working-basis).
    """
    cqs = binding_calc_qual_state(st, b)
    if not cqs:
        return
    if cqs.get("withdrawn"):
        raise SotError(
            f"[INV-24.version_withdrawn] cannot verify/approve {label}: "
            f"calculator {cqs['calculator_id']}@{cqs['calculator_version']} has been withdrawn"
        )
    _check_live_library_not_withdrawn(st, b, label)
    if not allow_working_basis:
        if cqs.get("qualification_status") == "unadopted":
            raise SotError(
                f"[INV-24.unadopted_calculator] cannot verify/approve {label}: "
                f"calculator {cqs['calculator_id']}@{cqs['calculator_version']} is not adopted in this project"
            )
        if cqs.get("qualification_status") not in ("qualified", "deprecated"):
            raise SotError(
                f"[INV-24.unqualified_calculator] cannot verify/approve {label}: "
                f"calculator {cqs['calculator_id']}@{cqs['calculator_version']} has status '{cqs['qualification_status']}' (must be qualified)"
            )
        if not cqs.get("in_envelope", True):
            viols = "; ".join(v.get("reason", str(v)) for v in (cqs.get("envelope_violations") or []))
            raise SotError(
                f"[INV-24.outside_validity_envelope] cannot verify/approve {label}: "
                f"inputs outside validity envelope ({viols})"
            )
        if b.get("case_set"):
            from .cases_events import check_multicase_validity_envelope
            check_multicase_validity_envelope(st, b, operating_case=operating_case, allow_working_basis=allow_working_basis, label=label)


def _find_referenced_bindings(st, ev):
    """Find calc bindings referenced directly or via proposal/field provenance on vv.recorded, approval.recorded, or fact.accepted."""
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    bindings = st.get("bindings") or {}
    seen = set()
    out = []
    def _add(cand):
        if not isinstance(cand, str) or not cand.strip():
            return
        for tok in (cand.strip(), cand.strip().split(":")[-1], cand.strip().split("@")[0]):
            if tok in bindings and tok not in seen:
                seen.add(tok)
                out.append((tok, bindings[tok]))
    _add(sid)
    for key in ("binding_id", "calc_binding", "calc_id", "derived_from", "source_binding"):
        _add(p.get(key))
    for ref in (ev.get("evidence") or []):
        _add(ref.get("ref") if isinstance(ref, dict) else str(ref))
    if ev.get("type") == "fact.accepted":
        fld = p.get("field")
        peid = p.get("target_event_id") or p.get("proposal_event_id") or p.get("source_event_id") or p.get("event_id")
        # Trace referenced proposal event or pending proposals for (sid, fld)
        gr = st.get("v3_governed_reads") or {}
        cand_eids = [peid] if peid else []
        if fld and sid:
            for pr in (gr.get("proposals") or {}).get(f"{sid}.{fld}", []):
                if isinstance(pr, dict) and pr.get("event_id"):
                    cand_eids.append(pr["event_id"])
        # Fix 1: scope strictly to the target field's own proposal event(s) & field_provenance — never unrelated fields on the same entity
        from .core import ensure_events; _all_evs = ensure_events(st) or []
        target_evs = [e for e in _all_evs if e.get("event_id") in cand_eids]
        if not target_evs and fld:
            # Fall back ONLY to the latest event that explicitly wrote this exact field
            for old_ev in reversed(_all_evs):
                if old_ev.get("subject") == sid and old_ev.get("type") in ("entity.created", "entity.revised"):
                    op = old_ev.get("payload") if isinstance(old_ev.get("payload"), dict) else {}
                    if isinstance(op.get("data"), dict) and fld in op["data"]:
                        target_evs = [old_ev]
                        break
        for old_ev in target_evs:
            op = old_ev.get("payload") if isinstance(old_ev.get("payload"), dict) else {}
            fp_map = op.get("field_provenance") if isinstance(op.get("field_provenance"), dict) else {}
            fp = fp_map.get(fld) if fld else None
            from .calc_qual import _refs_to_binding_ids
            if fp is not None:
                for _b in sorted(_refs_to_binding_ids(fp, bindings)):
                    _add(_b)
            else:
                for _b in sorted(_refs_to_binding_ids(op, bindings) | _refs_to_binding_ids(old_ev.get("evidence"), bindings)):
                    _add(_b)
        ent = (st.get("entities") or {}).get(sid) or {}
        fp_ent = (ent.get("field_provenance") or {}).get(fld) if fld else None
        if fp_ent is not None:
            from .calc_qual import _refs_to_binding_ids
            for _b in sorted(_refs_to_binding_ids(fp_ent, bindings)):
                _add(_b)
    return out


def validate_calc_qual_events(base_st, sealed_list):
    """Validate calculator qualification events and result-verification gates before commit."""
    sim_st = _lazy_copy(base_st)
    for ev in sealed_list:
        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        role = str(ev.get("role") or "")
        actor = str(ev.get("actor") or "")

        if t == "calculator_qualification.migrated":
            qroles = set(qualifier_roles(sim_st)) | {"admin", "approver", "system"}
            if role not in qroles:
                raise SotError(
                    f"[INV-24.migration_requires_authority] calculator_qualification.migrated requires role in {sorted(qroles)}, got '{role}'"
                )
            apply_calc_qual_event(sim_st, ev)
            continue

        if t in CALC_QUAL_EVENT_TYPES and not is_calc_qual_active(sim_st):
            raise SotError(
                f"[INV-24.not_migrated] '{t}' requires calculator qualification to be enabled "
                f"(run 'calc-qual migrate --apply' on legacy stores)"
            )

        cq = ensure_cq_state(sim_st)

        if t == "calculator.registered":
            if not str(sid).startswith("calculator:"):
                raise SotError(f"[INV-24.invalid_calculator_id] calculator subject '{sid}' must start with 'calculator:'")

        elif t == "calculator.version_published":
            c = cq["calculators"].get(sid)
            if not isinstance(c, dict):
                raise SotError(f"[INV-24.unknown_calculator] calculator '{sid}' must be registered before publishing versions")
            ver = str(p.get("version") or "").strip()
            sha = str(p.get("code_sha256") or "").strip()
            if not ver or not sha:
                raise SotError("[INV-24.missing_version_metadata] version and code_sha256 are required")
            if ver in (c.get("versions") or {}):
                raise SotError(
                    f"[INV-24.version_immutable] calculator '{sid}' version '{ver}' already exists and is immutable"
                )
            if not str(p.get("method_basis") or "").strip():
                raise SotError("[INV-24.missing_version_metadata] method_basis is required")
            if not isinstance(p.get("validity_envelope"), dict):
                raise SotError("[INV-24.missing_version_metadata] validity_envelope dict is required")
            if not isinstance(p.get("reference_cases"), list) or not p["reference_cases"]:
                raise SotError("[INV-24.missing_version_metadata] at least one reference_case is required")

        elif t == "calculator.submitted_for_review":
            c = cq["calculators"].get(sid) or {}
            ver = str(p.get("version") or "").strip()
            vrec = (c.get("versions") or {}).get(ver)
            if not isinstance(vrec, dict):
                raise SotError(f"[INV-24.unknown_version] unknown calculator version '{sid}@{ver}'")
            if vrec.get("status") != "draft":
                raise SotError(
                    f"[INV-24.invalid_lifecycle_transition] cannot submit '{sid}@{ver}' for review from status '{vrec.get('status')}'"
                )

        elif t == "calculator.qualified":
            from .test_mode import is_test_mode
            if str(ev.get("principal_type") or "").strip().lower() == "agent" and not is_test_mode(sim_st):
                raise SotError(f"[FR-22.human_principal_required] {t} requires a token-bound human principal, got agent '{actor}'")
            qroles = qualifier_roles(sim_st)
            if role not in qroles:
                raise SotError(
                    f"[INV-24.qualifier_authority_required] calculator.qualified requires role in {qroles}, got '{role}'"
                )
            c = cq["calculators"].get(sid) or {}
            ver = str(p.get("version") or "").strip()
            vrec = (c.get("versions") or {}).get(ver)
            if not isinstance(vrec, dict):
                raise SotError(f"[INV-24.unknown_version] unknown calculator version '{sid}@{ver}'")
            if vrec.get("status") not in ("draft", "under_review"):
                raise SotError(
                    f"[INV-24.invalid_lifecycle_transition] cannot qualify '{sid}@{ver}' from status '{vrec.get('status')}'"
                )
            if vrec.get("author") and actor and str(vrec["author"]).strip() == actor.strip():
                raise SotError(
                    f"[INV-24.self_qualification_forbidden] author '{actor}' cannot qualify their own calculator version '{sid}@{ver}'"
                )
            rcases = vrec.get("reference_cases") or []
            if not rcases or any(not bool(rc.get("passed")) for rc in rcases):
                raise SotError(
                    f"[INV-24.reference_cases_not_passed] all reference_cases must pass before qualifying '{sid}@{ver}'"
                )

        elif t == "calculator.deprecated":
            if str(ev.get("principal_type") or "").strip().lower() == "agent":
                raise SotError(f"[FR-22.human_principal_required] {t} requires a token-bound human principal, got agent '{actor}'")
            allowed_dep = list(dict.fromkeys(list(qualifier_roles(sim_st)) + ["admin"]))
            if role not in allowed_dep:
                raise SotError(
                    f"[INV-24.qualifier_authority_required] calculator.deprecated requires role in {allowed_dep}, got '{role}'"
                )
            c = cq["calculators"].get(sid) or {}
            ver = str(p.get("version") or "").strip()
            vrec = (c.get("versions") or {}).get(ver)
            if not isinstance(vrec, dict):
                raise SotError(f"[INV-24.unknown_version] unknown calculator version '{sid}@{ver}'")
            if vrec.get("author") and actor and str(vrec["author"]).strip() == actor.strip():
                raise SotError(
                    f"[INV-24.self_deprecation_forbidden] author '{actor}' may withdraw but may not deprecate '{sid}@{ver}'"
                )
            if vrec.get("status") != "qualified":
                raise SotError(
                    f"[INV-24.invalid_lifecycle_transition] can only deprecate a qualified version (got '{vrec.get('status')}')"
                )

        elif t == "calculator.withdrawn":
            if str(ev.get("principal_type") or "").strip().lower() == "agent":
                raise SotError(f"[FR-22.human_principal_required] {t} requires a token-bound human principal, got agent '{actor}'")
            allowed_wd = list(dict.fromkeys(list(qualifier_roles(sim_st)) + ["admin"]))
            if role not in allowed_wd:
                raise SotError(
                    f"[INV-24.qualifier_authority_required] calculator.withdrawn requires role in {allowed_wd}, got '{role}'"
                )
            if not str(p.get("reason") or "").strip():
                raise SotError("[INV-24.withdrawal_reason_required] withdrawing a calculator version requires a reason")
            c = cq["calculators"].get(sid) or {}
            ver = str(p.get("version") or "").strip()
            vrec = (c.get("versions") or {}).get(ver)
            if not isinstance(vrec, dict):
                raise SotError(f"[INV-24.unknown_version] unknown calculator version '{sid}@{ver}'")
            if vrec.get("status") == "withdrawn":
                raise SotError(f"[INV-24.invalid_lifecycle_transition] '{sid}@{ver}' is already withdrawn")

        elif t == "calculator.adopted":
            if "code" in p or "source_code" in p or "implementation" in p:
                raise SotError(
                    "[INV-24.adoption_must_be_pointer_only] project adoption must be a pointer+hash, never a copy of calculator code"
                )
            if _has_frozen_handover(sim_st):
                co_ref = p.get("change_order_ref") or p.get("change_order")
                if not _co_is_approved(sim_st, co_ref):
                    raise SotError(
                        "[INV-24.change_order_required_after_handover] adopting a calculator version after handover freeze requires an approved change_order"
                    )
            lib = resolve_library_store(p.get("library_path"), p.get("library_store_id"))
            lib_v = resolve_calculator_version(lib["state"], sid, str(p.get("version") or ""))
            if not isinstance(lib_v, dict):
                raise SotError(
                    f"[INV-24.unknown_version] library '{lib['store_id']}' has no version '{p.get('version')}' for '{sid}'"
                )
            if lib_v.get("status") == "withdrawn":
                raise SotError(
                    f"[INV-24.version_withdrawn] cannot adopt withdrawn version '{sid}@{p.get('version')}' from library '{lib['store_id']}'"
                )
            if lib_v.get("status") != "qualified":
                raise SotError(
                    f"[INV-24.cannot_adopt_unqualified] cannot adopt '{sid}@{p.get('version')}' with library status '{lib_v.get('status')}' (must be qualified)"
                )
            req_sha = str(p.get("code_sha256") or "").strip()
            req_qid = str(p.get("qualification_event_id") or "").strip()
            verify_library_version_pin(lib_v, req_sha, req_qid, sid, str(p.get("version") or ""))
            prev_ad = (cq.get("adoptions") or {}).get(sid)
            if isinstance(prev_ad, dict) and str(prev_ad.get("version") or "") == str(p.get("version") or ""):
                verify_library_version_pin(lib_v, prev_ad.get("code_sha256"), prev_ad.get("qualification_event_id"), sid, str(p.get("version") or ""))

        elif t == "calculator.qualification_evidence_captured":
            if not str(p.get("baseline_id") or "").strip() or not isinstance(p.get("records"), list):
                raise SotError("[INV-24.invalid_evidence_record] calculator.qualification_evidence_captured requires baseline_id and records list")

        elif t == "calculator.adoption_declined":
            if not str(p.get("reason") or "").strip():
                raise SotError("[INV-24.decline_reason_required] declining a calculator version requires a non-empty reason")

        elif t in ("calc.bound", "calc.run_recorded"):
            existing_b = (sim_st.get("bindings") or {}).get(sid)
            cid, cver, csha = _extract_calc_ref_from_binding_payload(p, existing_b=existing_b)
            if cid and is_calc_qual_active(sim_st):
                vrec = resolve_calculator_version(sim_st, cid, cver)
                if t == "calc.bound":
                    if isinstance(vrec, dict):
                        vstatus = str(vrec.get("status") or "").lower()
                        if vstatus == "withdrawn":
                            raise SotError(f"[INV-24.version_withdrawn] cannot bind withdrawn calculator '{cid}@{cver}'")
                        if vstatus not in ("qualified", "deprecated"):
                            raise SotError(f"[INV-24.unqualified_calculator] cannot bind unqualified/draft calculator '{cid}@{cver}' (status={vstatus!r})")
                    elif p.get("case_set") or cid in ((sim_st.get("v3_calc_qual") or {}).get("calculators") or {}):
                        raise SotError(f"[INV-24.unqualified_calculator] cannot bind unqualified or unknown calculator '{cid}@{cver}'")
                if isinstance(vrec, dict):
                    exp_sha = str(vrec.get("code_sha256") or "")
                    if csha and exp_sha and str(csha) != exp_sha:
                        raise SotError(
                            f"[INV-24.code_hash_mismatch] runtime code_sha256 '{csha}' does not match registered/adopted hash '{exp_sha}' for '{cid}@{cver}'"
                        )
                    if str(ev.get("status") or "") == "Verified":
                        env_chk = check_validity_envelope(vrec.get("validity_envelope"), p.get("calc_inputs"), st=sim_st)
                        tmp_b = dict(existing_b or {}, calculator_id=cid, calculator_version=cver, qualification_status_at_run=vrec.get("status"), envelope_check=env_chk)
                        _check_binding_verifiable(sim_st, tmp_b, sid)
            if t == "calc.bound" and is_calc_qual_active(sim_st) and isinstance(p.get("envelope_rules"), dict):
                for _ef, _er in p["envelope_rules"].items():
                    if isinstance(_er, dict) and str(_er.get("op") or "").lower() == "rule":
                        _rc = _er.get("rule_calc") or _er.get("calculator_id") or _er.get("calculator")
                        _rv = _er.get("rule_calc_version") or _er.get("calculator_version") or _er.get("version")
                        if _rc and "@" in str(_rc) and not _rv:
                            _rc, _rv = str(_rc).split("@", 1)
                        _rvrec = resolve_calculator_version(sim_st, _rc, _rv) if _rc else None
                        _rvs = str((_rvrec or {}).get("status") or "").lower() if isinstance(_rvrec, dict) else ""
                        if _rvs == "withdrawn":
                            raise SotError(f"[INV-24.version_withdrawn] envelope rule '{_ef}' references withdrawn calculator '{_rc}@{_rv}'")
                        if not isinstance(_rvrec, dict) or _rvs not in ("qualified", "deprecated"):
                            raise SotError(f"[INV-24.unqualified_calculator] envelope rule '{_ef}' references unqualified/draft calculator '{_rc}@{_rv}' (status={_rvs or 'unknown'!r})")

        elif t in ("vv.recorded", "approval.recorded", "fact.accepted"):
            if is_calc_qual_active(sim_st):
                is_approving = (
                    t == "vv.recorded"
                    or t == "fact.accepted"
                    or (t == "approval.recorded" and str(p.get("decision") or "").lower() == "approved")
                )
                if is_approving:
                    allow_wb = (t == "fact.accepted" and bool(p.get("as_working_basis")))
                    _oc = p.get("operating_case") or p.get("case_id")
                    from .cases import effective_binding_membership_hash
                    for bid, b in _find_referenced_bindings(sim_st, ev):
                        _check_binding_verifiable(sim_st, b, f"{t} referencing {bid}", allow_working_basis=allow_wb, operating_case=_oc)
                        if isinstance(b, dict) and b.get("case_set") and _oc in (None, "", "@envelope"):
                            _cur_mh = effective_binding_membership_hash(sim_st, b)
                            _rec_mh = b.get("last_run_membership_hash")
                            if _cur_mh and _rec_mh and _rec_mh != _cur_mh:
                                raise SotError(f"[INV-25.envelope_incomplete] cannot {t} for '{bid}': case_set membership changed since run; rerun required")

        if t in CALC_QUAL_EVENT_TYPES or t in ("calc.bound", "calc.run_recorded"):
            apply_calc_qual_event(sim_st, ev)


def apply_calc_qual_event(st, ev):
    """Apply calculator qualification events and binding/handover annotations during deterministic replay."""
    t = ev.get("type")
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}

    if t == "calculator.qualification_evidence_captured":
        cq = ensure_cq_state(st)
        bid = str(p.get("baseline_id") or sid or "")
        recs = copy.deepcopy(p.get("records") or [])
        cq.setdefault("handover_evidence", {})[bid] = {"event_id": ev.get("event_id"), "records": recs}
        bs = (st.get("baselines") or {}).get(bid)
        if isinstance(bs, dict):
            bs["qualification_evidence"] = copy.deepcopy(recs)
            bs["qualification_evidence_event_id"] = ev.get("event_id")
        return True

    if t in ("calc.bound", "calc.run_recorded"):
        b = (st.get("bindings") or {}).get(sid)
        if isinstance(b, dict):
            cid, cver, csha = _extract_calc_ref_from_binding_payload(p, existing_b=b)
            if cid:
                b["calculator_id"] = cid
                b["calculator_version"] = cver
                vrec = resolve_calculator_version(st, cid, cver)
                b["code_sha256"] = csha or (vrec or {}).get("code_sha256")
                qstatus = (vrec or {}).get("status") or "unqualified"
                b["qualification_status_at_run"] = qstatus
                calc_inputs = p.get("calc_inputs") if isinstance(p.get("calc_inputs"), dict) else b.get("calc_inputs")
                if isinstance(calc_inputs, dict):
                    b["calc_inputs"] = copy.deepcopy(calc_inputs)
                env = (vrec or {}).get("validity_envelope") if isinstance(vrec, dict) else None
                env_chk = check_validity_envelope(env, calc_inputs, st=st)
                b["envelope_check"] = env_chk
                reasons = []
                if qstatus not in ("qualified", "deprecated"):
                    reasons.append("unqualified_calculator")
                if not env_chk.get("in_envelope", True):
                    reasons.append("outside_envelope")
                b["provisional"] = bool(b.get("provisional")) or bool(reasons)
                b["provisional_reasons"] = reasons
                if qstatus == "withdrawn":
                    b["calculator_withdrawn"] = True
                    b["suspect"] = True
                    b["suspect_reason"] = f"calculator {cid}@{cver} withdrawn"
                else:
                    b["stale_on_adoption"] = False
        return False

    if t not in CALC_QUAL_EVENT_TYPES:
        return False

    cq = ensure_cq_state(st)
    ents = st.setdefault("entities", {})

    if t == "calculator_qualification.migrated":
        cq["enabled"] = True
        cq["migrated_event_id"] = ev.get("event_id")
        cq["migration_debt"] = copy.deepcopy(p.get("migration_debt") or [])
        return True

    if t == "calculator.registered":
        rec = {
            "id": sid,
            "title": p.get("title") or sid,
            "description": p.get("description") or "",
            "owner_discipline": p.get("discipline") or "process",
            "versions": {},
            "registered_event_id": ev.get("event_id"),
            "registered_by": ev.get("actor"),
        }
        cq["calculators"][sid] = rec
        ents[sid] = make_initial_entity(sid, "calculator", rec["title"], ev.get("status", "Preliminary"), copy.deepcopy(rec), ev)
        return True

    if t == "calculator.version_published":
        ver = str(p["version"])
        vrec = {
            "version": ver,
            "code_sha256": str(p["code_sha256"]),
            "method_basis": str(p.get("method_basis") or ""),
            "validity_envelope": copy.deepcopy(p.get("validity_envelope") or {}),
            "reference_cases": copy.deepcopy(p.get("reference_cases") or []),
            "known_limits": list(p.get("known_limits") or []),
            "author": ev.get("actor"),
            "author_role": ev.get("role"),
            "status": "draft",
            "published_event_id": ev.get("event_id"),
            "published_at": ev.get("timestamp"),
        }
        c = cq["calculators"].setdefault(sid, {"id": sid, "title": sid, "versions": {}})
        c["versions"][ver] = vrec
        if sid in ents:
            ents[sid]["data"] = copy.deepcopy(c)
            bump_entity_version(ents[sid], ev)
        return True

    if t == "calculator.submitted_for_review":
        ver = str(p["version"])
        vrec = cq["calculators"][sid]["versions"][ver]
        vrec["status"] = "under_review"
        vrec["review_submitted_event_id"] = ev.get("event_id")
        if sid in ents:
            ents[sid]["data"] = copy.deepcopy(cq["calculators"][sid])
            bump_entity_version(ents[sid], ev)
        return True

    if t == "calculator.qualified":
        ver = str(p["version"])
        vrec = cq["calculators"][sid]["versions"][ver]
        vrec["status"] = "qualified"
        vrec["qualifier"] = ev.get("actor")
        vrec["qualifier_role"] = ev.get("role")
        vrec["qualification_event_id"] = ev.get("event_id")
        vrec["qualified_at"] = ev.get("timestamp")
        if sid in ents:
            ents[sid]["data"] = copy.deepcopy(cq["calculators"][sid])
            bump_entity_version(ents[sid], ev)
        return True

    if t == "calculator.deprecated":
        ver = str(p["version"])
        vrec = cq["calculators"][sid]["versions"][ver]
        vrec["status"] = "deprecated"
        vrec["deprecated_event_id"] = ev.get("event_id")
        vrec["deprecation_reason"] = p.get("reason") or ev.get("rationale")
        if sid in ents:
            ents[sid]["data"] = copy.deepcopy(cq["calculators"][sid])
            bump_entity_version(ents[sid], ev)
        return True

    if t in ("calculator.withdrawn", "calculator.withdrawal_propagated"):
        ver = str(p["version"])
        reason = str(p.get("reason") or ev.get("rationale") or "withdrawn")
        if sid in cq["calculators"] and ver in (cq["calculators"][sid].get("versions") or {}):
            vrec = cq["calculators"][sid]["versions"][ver]
            vrec["status"] = "withdrawn"
            vrec["withdrawal_reason"] = reason
            vrec["withdrawn_event_id"] = ev.get("event_id")
            if sid in ents:
                ents[sid]["data"] = copy.deepcopy(cq["calculators"][sid])
                bump_entity_version(ents[sid], ev)
        if sid in cq["adoptions"]:
            ad = cq["adoptions"][sid]
            if str(ad.get("version")) == ver:
                ad["status"] = "withdrawn"
                ad["withdrawal_reason"] = reason
            for h in (ad.get("history") or []):
                if str(h.get("version")) == ver:
                    h["status"] = "withdrawn"
                    h["withdrawal_reason"] = reason
        # Mark all dependent bindings suspect
        for _bid, b in sorted((st.get("bindings") or {}).items()):
            if not isinstance(b, dict) or b.get("retired"):
                continue
            if b.get("calculator_id") == sid and str(b.get("calculator_version")) == ver:
                b["calculator_withdrawn"] = True
                b["withdrawal_reason"] = reason
                b["suspect"] = True
                b["suspect_reason"] = f"calculator {sid}@{ver} withdrawn: {reason}"
        return True

    if t == "calculator.adoption_review_opened":
        if p.get("current_version_deprecated") and isinstance(cq["adoptions"].get(sid), dict) and cq["adoptions"][sid].get("status") == "qualified":
            cq["adoptions"][sid]["status"] = "deprecated"
        ver = str(p["version"])
        key = f"{sid}@{ver}"
        cq["adoption_reviews"][key] = {
            "calculator_id": sid,
            "version": ver,
            "code_sha256": p.get("code_sha256"),
            "library_store_id": p.get("library_store_id"),
            "library_path": p.get("library_path"),
            "status": "open",
            "opened_event_id": ev.get("event_id"),
        }
        return True

    if t == "calculator.adopted":
        ver = str(p["version"])
        prev = cq["adoptions"].get(sid)
        hist = list(prev.get("history") or []) if isinstance(prev, dict) else []
        if isinstance(prev, dict) and str(prev.get("version")) != ver:
            was_rollback = any(str(h.get("version")) == ver for h in hist)
            prev_copy = {k: v for k, v in prev.items() if k != "history"}
            hist.append(prev_copy)
            if was_rollback:
                pver = str(prev.get("version"))
                cq["adoption_reviews"][f"{sid}@{pver}"] = {
                    "calculator_id": sid,
                    "version": pver,
                    "library_store_id": prev.get("library_store_id"),
                    "status": "adopted_then_rolled_back",
                    "label": "adopted then rolled back",
                    "superseded_by_version": ver,
                    "resolved_event_id": ev.get("event_id"),
                }
        ad_rec = {
            "calculator_id": sid,
            "version": ver,
            "code_sha256": str(p["code_sha256"]),
            "library_store_id": str(p.get("library_store_id") or ""),
            "library_path": str(p.get("library_path") or ""),
            "qualification_event_id": p.get("qualification_event_id"),
            "qualifier": p.get("qualifier"),
            "qualified_at": p.get("qualified_at"),
            "method_basis": p.get("method_basis"),
            "validity_envelope": copy.deepcopy(p.get("validity_envelope") or {}),
            "status": "qualified",
            "adoption_event_id": ev.get("event_id"),
            "adopted_by": ev.get("actor"),
            "change_order_ref": p.get("change_order_ref") or p.get("change_order"),
            "rerun_proposals": copy.deepcopy(p.get("rerun_proposals") or []),
            "history": hist,
        }
        cq["adoptions"][sid] = ad_rec
        # Close matching open review alert
        key = f"{sid}@{ver}"
        if key in cq["adoption_reviews"]:
            cq["adoption_reviews"][key]["status"] = "adopted"
            cq["adoption_reviews"][key]["resolved_event_id"] = ev.get("event_id")
        # Mark dependent calc bindings on older versions stale & attach rerun proposal diffs
        rerun_map = {rp.get("binding_id"): rp for rp in (p.get("rerun_proposals") or []) if isinstance(rp, dict) and rp.get("binding_id")}
        for bid, b in sorted((st.get("bindings") or {}).items()):
            if not isinstance(b, dict) or b.get("retired"):
                continue
            if b.get("calculator_id") == sid and str(b.get("calculator_version")) == ver:
                b["stale_on_adoption"] = False
            elif b.get("calculator_id") == sid and str(b.get("calculator_version")) != ver:
                b["stale_on_adoption"] = True
                b["adopted_version"] = ver
                if bid in rerun_map:
                    rp = rerun_map[bid]
                    b.setdefault("rerun_proposals", []).append({
                        "event_id": ev.get("event_id"),
                        "new_version": ver,
                        "new_code_sha256": str(p["code_sha256"]),
                        "old_result": copy.deepcopy(b.get("result")),
                        "new_result": copy.deepcopy(rp.get("new_result")),
                        "diff": {"old": copy.deepcopy(b.get("result")), "new": copy.deepcopy(rp.get("new_result"))},
                        "status": "proposed",
                    })
        # (d) Propagate adoption staleness transitively downstream through the calc DAG
        stale_ids = {bid for bid, b in (st.get("bindings") or {}).items() if isinstance(b, dict) and not b.get("retired") and b.get("stale_on_adoption")}
        changed = True
        while changed:
            changed = False
            produced = set(stale_ids)
            for sbid in stale_ids:
                sb = (st.get("bindings") or {}).get(sbid) or {}
                for out_ref in (sb.get("outputs") or sb.get("targets") or []):
                    oid = out_ref.get("id") if isinstance(out_ref, dict) else str(out_ref)
                    if oid:
                        produced.add(oid)
            for bid2, b2 in sorted((st.get("bindings") or {}).items()):
                if bid2 in stale_ids or not isinstance(b2, dict) or b2.get("retired"):
                    continue
                in_refs = set()
                for inp in (b2.get("inputs") or []):
                    iid = inp.get("id") if isinstance(inp, dict) else str(inp)
                    if iid:
                        in_refs.add(iid)
                for dep in (b2.get("depends_on") or []):
                    if dep:
                        in_refs.add(str(dep))
                if in_refs & produced:
                    b2["stale_on_adoption"] = True
                    b2["adopted_version"] = ver
                    b2["stale_upstream"] = sorted(in_refs & produced)
                    stale_ids.add(bid2)
                    changed = True
        # Reconcile Phase 4: mark bound external_model linked to this calculator suspect on adoption (not publish)
        for _mid, ment in sorted(ents.items()):
            if ment.get("kind") == "external_model":
                md = ment.get("data") or {}
                if (md.get("metadata") or {}).get("calculator_id") == sid:
                    md["suspect"] = True
                    md["suspect_reason"] = f"adopted calculator {sid}@{ver} ({ev.get('event_id')})"
        return True

    if t == "calculator.adoption_declined":
        ver = str(p["version"])
        key = f"{sid}@{ver}"
        cq["adoption_reviews"][key] = {
            "calculator_id": sid,
            "version": ver,
            "library_store_id": p.get("library_store_id"),
            "status": "declined",
            "reason": str(p.get("reason") or ""),
            "declined_by": ev.get("actor"),
            "resolved_event_id": ev.get("event_id"),
        }
        return True

    return False
