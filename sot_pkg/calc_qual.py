"""v3 Calculator Qualification & Shared Calculator Versions (§3.13, INV-24). Stdlib-only."""
import copy
import json
import os

from .core import SotError

CALC_QUAL_EVENT_TYPES = frozenset({
    "calculator.registered",
    "calculator.version_published",
    "calculator.submitted_for_review",
    "calculator.qualified",
    "calculator.deprecated",
    "calculator.withdrawn",
    "calculator.adopted",
    "calculator.adoption_declined",
    "calculator.adoption_review_opened",
    "calculator.withdrawal_propagated",
    "calculator.qualification_evidence_captured",
    "calculator_qualification.migrated",
})

DEFAULT_QUALIFIER_ROLES = ("qualifier",)


def ensure_cq_state(st):
    """Ensure the v3_calc_qual container exists on replay state."""
    return st.setdefault("v3_calc_qual", {
        "enabled": False,
        "migrated_event_id": None,
        "calculators": {},
        "adoptions": {},
        "adoption_reviews": {},
        "handover_evidence": {},
        "migration_debt": [],
    })


def is_calc_qual_active(st):
    if not isinstance(st, dict):
        return False
    cq = st.get("v3_calc_qual")
    return isinstance(cq, dict) and bool(cq.get("enabled"))


def qualifier_roles(st):
    """Return allowed qualifier roles from store policy or default."""
    pol = st.get("policy") if isinstance(st, dict) and isinstance(st.get("policy"), dict) else {}
    cq_pol = pol.get("calculator_qualification") if isinstance(pol.get("calculator_qualification"), dict) else {}
    roles = cq_pol.get("qualifier_roles")
    if isinstance(roles, list) and roles:
        return [str(r).strip() for r in roles if str(r).strip()]
    return list(DEFAULT_QUALIFIER_ROLES)


def resolve_library_store(library_path, expected_store_id=None):
    """Read-only resolution of a shared calculator library store by local path + store_id. Fails closed."""
    from . import core
    lpath = str(library_path or os.environ.get("SOT_CALC_LIBRARY_PATH") or "").strip()
    if not lpath:
        raise SotError("[INV-24.library_unreachable] calculator library path not configured or provided")
    if not os.path.isdir(lpath):
        raise SotError(f"[INV-24.library_unreachable] calculator library path '{lpath}' does not exist or is unreachable")
    mpath = os.path.join(lpath, "manifest.json")
    log_path = os.path.join(lpath, "events", "events.jsonl")
    if not os.path.isfile(mpath) or not os.path.isfile(log_path):
        raise SotError(f"[INV-24.library_unreachable] calculator library at '{lpath}' is missing manifest.json or events.jsonl")
    try:
        with open(mpath, "r", encoding="utf-8") as fh:
            mdoc = json.load(fh)
    except Exception as exc:
        raise SotError(f"[INV-24.library_unreachable] failed to read library manifest at '{lpath}': {exc}") from exc
    actual_id = str(mdoc.get("store_id") or "").strip()
    exp_id = str(expected_store_id or "").strip()
    if not actual_id:
        raise SotError(
            f"[INV-24.library_unreachable] library manifest at '{lpath}' is missing required exact 'store_id'"
        )
    if not exp_id or actual_id != exp_id:
        raise SotError(
            f"[INV-24.library_unreachable] library store_id mismatch at '{lpath}': "
            f"expected '{exp_id}', got '{actual_id}'"
        )
    events = []
    try:
        with open(log_path, "r", encoding="utf-8") as fh:
            for line in fh:
                s = line.strip()
                if s:
                    events.append(json.loads(s))
    except Exception as exc:
        raise SotError(f"[INV-24.library_unreachable] failed to read library log at '{lpath}': {exc}") from exc
    # Clarification 9: verify library hash-chain integrity BEFORE any pin check
    expected_prev = None
    for idx, lev in enumerate(events, 1):
        if lev.get("seq") != idx:
            raise SotError(f"[INV-24.library_integrity_failed] library '{actual_id}' seq mismatch at index {idx}: got {lev.get('seq')}")
        if lev.get("prev_hash") != expected_prev:
            raise SotError(f"[INV-24.library_integrity_failed] library '{actual_id}' broken prev_hash chain at {lev.get('event_id')}")
        calc_h = core.sha({k: v for k, v in lev.items() if k != "hash"})
        if lev.get("hash") != calc_h:
            raise SotError(f"[INV-24.library_integrity_failed] library '{actual_id}' tampered event hash at {lev.get('event_id')}")
        expected_prev = calc_h
    prev_root = core.ROOT
    try:
        core.set_root(lpath)
        lib_st = core.replay(events)
    except Exception as exc:
        raise SotError(f"[INV-24.library_unreachable] failed to replay library store at '{lpath}': {exc}") from exc
    finally:
        core.set_root(prev_root)
    return {"store_id": actual_id, "path": os.path.abspath(lpath), "manifest": mdoc, "state": lib_st}


def verify_library_version_pin(lib_v, pinned_sha256, pinned_qual_event_id, cid, ver):
    """Verify library version record matches project's pinned code_sha256 and qualification_event_id. Fails closed."""
    if not isinstance(lib_v, dict):
        raise SotError(
            f"[INV-24.library_pin_mismatch] library no longer has pinned version '{cid}@{ver}'"
        )
    lib_sha = str(lib_v.get("code_sha256") or "").strip()
    lib_qid = str(lib_v.get("qualification_event_id") or "").strip()
    if pinned_sha256 and lib_sha != str(pinned_sha256).strip():
        raise SotError(
            f"[INV-24.library_pin_mismatch] code_sha256 mismatch for '{cid}@{ver}': "
            f"project pinned '{pinned_sha256}', library has '{lib_sha}'"
        )
    if pinned_qual_event_id and lib_qid != str(pinned_qual_event_id).strip():
        raise SotError(
            f"[INV-24.library_pin_mismatch] qualification_event_id mismatch for '{cid}@{ver}': "
            f"project pinned '{pinned_qual_event_id}', library has '{lib_qid}'"
        )


def _to_unit_val(raw, target_unit, st=None):
    """Extract numeric value from raw scalar or {value, unit} dict and convert to target_unit when units are given."""
    from .quantities import build_unit_table, convert_quantity, normalize_quantity_dict
    norm = normalize_quantity_dict(raw)
    val, unit = norm, None
    if isinstance(norm, dict) and "v" in norm:
        val, unit = norm.get("v"), norm.get("unit")
    elif isinstance(norm, dict) and "value" in norm:
        val, unit = norm.get("value"), norm.get("unit")
    if not isinstance(val, (int, float)) or isinstance(val, bool):
        return None, unit, "non-numeric input value"
    fval = float(val)
    if target_unit and unit and str(unit) != str(target_unit):
        try:
            ut = build_unit_table(st) if isinstance(st, dict) else build_unit_table({})
            conv = convert_quantity({"v": fval, "unit": str(unit)}, str(target_unit), unit_table=ut)
            return float(conv["v"]), str(target_unit), None
        except Exception as exc:
            return None, str(unit), f"unit conversion {unit} -> {target_unit} failed: {exc}"
    return fval, str(unit or target_unit or ""), None


def check_validity_envelope(envelope, calc_inputs, st=None):
    """Check calc_inputs against validity_envelope ({param: {min, max, unit}}). Unit-aware."""
    if not isinstance(envelope, dict) or not envelope:
        return {"in_envelope": True, "violations": []}
    if not isinstance(calc_inputs, dict):
        return {"in_envelope": True, "violations": []}
    violations = []
    for param, bounds in sorted(envelope.items()):
        if not isinstance(bounds, dict) or param not in calc_inputs:
            continue
        env_unit = bounds.get("unit")
        fval, actual_unit, err = _to_unit_val(calc_inputs[param], env_unit, st=st)
        if err is not None:
            violations.append({
                "param": param, "value": calc_inputs[param], "unit": actual_unit,
                "min": bounds.get("min"), "max": bounds.get("max"), "envelope_unit": env_unit,
                "reason": err,
            })
            continue
        lo, hi = bounds.get("min"), bounds.get("max")
        if lo is not None and fval < float(lo):
            violations.append({
                "param": param, "value": fval, "unit": actual_unit,
                "min": float(lo), "max": float(hi) if hi is not None else None, "envelope_unit": env_unit,
                "reason": f"{param}={fval} {actual_unit} below min {lo} {env_unit or ''}".strip(),
            })
        elif hi is not None and fval > float(hi):
            violations.append({
                "param": param, "value": fval, "unit": actual_unit,
                "min": float(lo) if lo is not None else None, "max": float(hi), "envelope_unit": env_unit,
                "reason": f"{param}={fval} {actual_unit} above max {hi} {env_unit or ''}".strip(),
            })
    return {"in_envelope": len(violations) == 0, "violations": violations}


def resolve_calculator_version(st, calc_id, version=None):
    """Single canonical lookup for a calculator version (local registry or project adoption pointer)."""
    if not isinstance(st, dict) or not calc_id:
        return None
    cq = st.get("v3_calc_qual")
    if not isinstance(cq, dict):
        return None
    # 1. Local calculator version in this store
    c = (cq.get("calculators") or {}).get(calc_id)
    if isinstance(c, dict):
        vers = c.get("versions") or {}
        if version and version in vers:
            rec = copy.deepcopy(vers[version])
            rec["source"] = "local"
            rec["calculator_id"] = calc_id
            return rec
        if not version and vers:
            last_v = sorted(vers.keys())[-1]
            rec = copy.deepcopy(vers[last_v])
            rec["source"] = "local"
            rec["calculator_id"] = calc_id
            return rec
    # 2. Adopted pointer in this project store
    ad = (cq.get("adoptions") or {}).get(calc_id)
    if isinstance(ad, dict):
        if not version or str(ad.get("version")) == str(version):
            rec = copy.deepcopy(ad)
            rec["source"] = "adopted"
            rec["calculator_id"] = calc_id
            return rec
        # Check adoption history for older pinned versions (e.g., withdrawn v1 after v2)
        for h in reversed(ad.get("history") or []):
            if str(h.get("version")) == str(version):
                rec = copy.deepcopy(h)
                rec["source"] = "adopted_prior"
                rec["calculator_id"] = calc_id
                return rec
    return None


def binding_calc_qual_state(st, b):
    """Compute qualification, staleness-on-adoption, withdrawal-suspect, and provisional envelope info for a binding."""
    if not isinstance(b, dict):
        return {}
    cid = b.get("calculator_id")
    cver = b.get("calculator_version")
    if not cid:
        eng = b.get("engine") or {}
        ename = str(eng.get("name") or "").strip()
        if ename.startswith("calculator:") or (ename and is_calc_qual_active(st)):
            cid = ename
            cver = cver or eng.get("version")
    if not cid:
        return {}
    cq = ensure_cq_state(st)
    rec = resolve_calculator_version(st, cid, cver)
    ad = (cq.get("adoptions") or {}).get(cid)
    # Clarification 3: result status is derived from current registry/adoption state, never stuck on run-time flag
    is_calc_entity = str(cid).startswith("calculator:")
    rec_sha = str((rec or {}).get("code_sha256") or "")
    b_sha = str(b.get("code_sha256") or "")
    sha_matches = (not b_sha) or (not rec_sha) or (b_sha == rec_sha)
    if rec is None:
        status_now = "unadopted" if is_calc_entity else "unqualified"
    else:
        status_now = (rec.get("status") or "unqualified") if sha_matches else "unqualified"
    adopted_changed = bool(
        isinstance(ad, dict)
        and ad.get("version")
        and cver
        and str(ad.get("version")) != str(cver)
        and not b.get("retired")
    )
    withdrawn = (status_now == "withdrawn") or bool(b.get("calculator_withdrawn"))
    env_chk = b.get("envelope_check") if isinstance(b.get("envelope_check"), dict) else {"in_envelope": True, "violations": []}
    out_of_env = env_chk.get("in_envelope") is False
    unadopted = (status_now == "unadopted")
    unqualified = status_now not in ("qualified", "deprecated", "unadopted")
    provisional_reasons = []
    if unadopted and not withdrawn:
        provisional_reasons.append("unadopted_calculator")
    elif unqualified and not withdrawn:
        provisional_reasons.append("unqualified_calculator")
    if out_of_env:
        provisional_reasons.append("outside_envelope")
    return {
        "calculator_id": cid,
        "calculator_version": cver,
        "code_sha256": b.get("code_sha256") or (rec or {}).get("code_sha256"),
        "qualification_status": status_now,
        "qualification_status_at_run": b.get("qualification_status_at_run") or status_now,
        "in_envelope": not out_of_env,
        "envelope_violations": env_chk.get("violations") or [],
        "provisional": bool(provisional_reasons),
        "provisional_reasons": provisional_reasons,
        "stale_on_adoption": adopted_changed or bool(b.get("stale_on_adoption")),
        "adopted_version": ad.get("version") if isinstance(ad, dict) else None,
        "deprecated": (status_now == "deprecated") and not withdrawn,
        "withdrawn": withdrawn,
        "withdrawal_reason": (rec or {}).get("withdrawal_reason") or b.get("withdrawal_reason"),
    }


def compute_governing_closure(st):
    """Return {governing_ids: set[str], exploratory_bindings: list[str]} for handover freeze scope (§3.13)."""
    bindings = st.get("bindings") or {}
    ents = st.get("entities") or {}
    gr = st.get("v3_governed_reads") or {}
    gov = set()
    # 1. Accepted facts & their referenced bindings/entities
    for key, rec in (gr.get("accepted") or {}).items():
        if isinstance(key, str) and "." in key:
            gov.add(key.rsplit(".", 1)[0])
        if isinstance(rec, dict):
            for f in ("subject", "entity", "binding_id", "source_binding"):
                if rec.get(f):
                    gov.add(str(rec[f]))
            for evr in (rec.get("evidence") or []):
                r = evr.get("ref") if isinstance(evr, dict) else str(evr)
                if r:
                    gov.add(r)
                    if ":" in r:
                        gov.add(r.split(":")[-1])
    # 2. Issued views
    for _vid, revs in (gr.get("issued_views") or {}).items():
        if isinstance(revs, list):
            for rev in revs:
                for _ck, pin in ((rev.get("pinned_items") or {}) if isinstance(rev, dict) else {}).items():
                    if isinstance(pin, dict):
                        for f in ("entity", "binding", "subject"):
                            if pin.get(f):
                                gov.add(str(pin[f]))
    # 3. Verified/Approved entities & bindings
    for eid, ent in ents.items():
        if isinstance(ent, dict) and ent.get("status") in ("Verified", "Approved"):
            gov.add(eid)
    for bid, b in bindings.items():
        if isinstance(b, dict) and not b.get("retired") and (b.get("verified") or b.get("status") in ("Verified", "Approved")):
            gov.add(bid)
    # 4. Transitive upstream closure across calc inputs & entity refs
    changed = True
    while changed:
        changed = False
        for item in list(gov):
            b = bindings.get(item)
            if isinstance(b, dict):
                for inp in (b.get("inputs") or []):
                    s = inp.get("selector") or inp.get("id") if isinstance(inp, dict) else str(inp)
                    if isinstance(s, str):
                        for tok in (s, s.split(":")[-1]):
                            if tok and tok not in gov and (tok in ents or tok in bindings):
                                gov.add(tok)
                                changed = True
            e = ents.get(item)
            if isinstance(e, dict):
                for r in (e.get("refs") or []):
                    if r not in gov:
                        gov.add(r)
                        changed = True
    exploratory = sorted(
        bid for bid, b in bindings.items()
        if isinstance(b, dict) and not b.get("retired") and bid not in gov
    )
    return {"governing_ids": gov, "exploratory_bindings": exploratory}


def capture_handover_qualification_evidence(st):
    """Capture self-contained qualification records relied on by this project at handover freeze."""
    cq = ensure_cq_state(st)
    evidence = []
    seen = set()
    for cid, ad in sorted((cq.get("adoptions") or {}).items()):
        if not isinstance(ad, dict):
            continue
        key = (cid, ad.get("version"))
        if key in seen:
            continue
        seen.add(key)
        evidence.append({
            "source": "library_adoption",
            "calculator_id": cid,
            "version": ad.get("version"),
            "code_sha256": ad.get("code_sha256"),
            "library_store_id": ad.get("library_store_id"),
            "library_path": ad.get("library_path"),
            "qualification_event_id": ad.get("qualification_event_id"),
            "qualifier": ad.get("qualifier"),
            "qualified_at": ad.get("qualified_at"),
            "status": ad.get("status"),
            "validity_envelope": copy.deepcopy(ad.get("validity_envelope") or {}),
            "method_basis": ad.get("method_basis"),
            "adoption_event_id": ad.get("adoption_event_id"),
        })
    for cid, c in sorted((cq.get("calculators") or {}).items()):
        for ver, vrec in sorted((c.get("versions") or {}).items()):
            if vrec.get("status") in ("qualified", "deprecated"):
                key = (cid, ver)
                if key in seen:
                    continue
                seen.add(key)
                evidence.append({
                    "source": "local",
                    "calculator_id": cid,
                    "version": ver,
                    "code_sha256": vrec.get("code_sha256"),
                    "qualification_event_id": vrec.get("qualification_event_id"),
                    "qualifier": vrec.get("qualifier"),
                    "qualified_at": vrec.get("qualified_at"),
                    "status": vrec.get("status"),
                    "validity_envelope": copy.deepcopy(vrec.get("validity_envelope") or {}),
                    "method_basis": vrec.get("method_basis"),
                })
    # Clarification 10: include any historical calculator version still referenced by a governing binding
    closure = compute_governing_closure(st)
    for bid in sorted(closure["governing_ids"]):
        b = (st.get("bindings") or {}).get(bid)
        if not isinstance(b, dict) or b.get("retired"):
            continue
        cid = b.get("calculator_id")
        cver = b.get("calculator_version")
        if cid and cver and (cid, cver) not in seen:
            vrec = resolve_calculator_version(st, cid, cver)
            if isinstance(vrec, dict):
                seen.add((cid, cver))
                evidence.append({
                    "source": vrec.get("source") or "historical_governing",
                    "calculator_id": cid,
                    "version": cver,
                    "code_sha256": vrec.get("code_sha256"),
                    "library_store_id": vrec.get("library_store_id"),
                    "qualification_event_id": vrec.get("qualification_event_id"),
                    "qualifier": vrec.get("qualifier"),
                    "qualified_at": vrec.get("qualified_at"),
                    "status": vrec.get("status"),
                    "validity_envelope": copy.deepcopy(vrec.get("validity_envelope") or {}),
                    "method_basis": vrec.get("method_basis"),
                })
    return evidence


def plan_calc_qual_migration(st):
    """Plan opt-in calculator qualification migration for a legacy store; infers nothing unrecorded."""
    debt = []
    for bid, b in sorted((st.get("bindings") or {}).items()):
        if not isinstance(b, dict) or b.get("retired"):
            continue
        eng = b.get("engine") or {}
        if not b.get("calculator_id") or b.get("qualification_status_at_run") not in ("qualified", "deprecated"):
            debt.append({
                "kind": "unqualified_legacy_binding",
                "binding_id": bid,
                "engine": copy.deepcopy(eng),
                "reason": "legacy calc binding has no recorded calculator qualification; left unqualified (inferred nothing)",
            })
    return {
        "inferred_qualifications": [],
        "migration_debt": debt,
        "legacy_bindings_count": len(debt),
    }


def _refs_to_binding_ids(val, bindings):
    out = set()
    if isinstance(val, str):
        s = val.strip()
        for tok in (s, s.split(":")[-1], s.split("@")[0]):
            if tok in bindings:
                out.add(tok)
    elif isinstance(val, dict):
        for k in ("binding_id", "calc_binding", "calc_id", "source_binding", "derived_from", "source", "sources", "ref", "document"):
            if val.get(k):
                out.update(_refs_to_binding_ids(val[k], bindings))
    elif isinstance(val, (list, tuple)):
        for it in val:
            out.update(_refs_to_binding_ids(it, bindings))
    return out


def binding_own_output_fields(st, binding_id):
    """Return {entity_id: set[field]} of fields derived from binding_id or any transitive downstream calc (Fix 2)."""
    if not isinstance(st, dict) or not binding_id:
        return {}
    bindings = st.get("bindings") or {}
    # Include binding_id plus any active sibling binding using the same calculator_id (so re-running a calc chain onto the same output fields never self-invalidates)
    owned = {binding_id}
    _b0 = bindings.get(binding_id) if isinstance(bindings.get(binding_id), dict) else None
    _cid0 = (_b0.get("calculator_id") if _b0 else None) or st.get("_pending_bind_cid")
    if _cid0:
        for _sbid, _sb in bindings.items():
            if isinstance(_sb, dict) and not _sb.get("retired") and _sb.get("calculator_id") == _cid0:
                owned.add(_sbid)
    changed = True
    while changed:
        changed = False
        for bid2, b2 in bindings.items():
            if bid2 in owned or not isinstance(b2, dict) or b2.get("retired"):
                continue
            deps = set()
            for inp in (b2.get("inputs") or []):
                s = inp.get("selector") or inp.get("id") if isinstance(inp, dict) else str(inp)
                if isinstance(s, str):
                    deps.add(s[5:] if s.startswith("calc:") else s)
            for dep in (b2.get("depends_on") or []):
                deps.add(str(dep))
            if deps & owned:
                owned.add(bid2)
                changed = True
    out = {}
    def _mark(eid, fld):
        if eid and fld:
            out.setdefault(eid, set()).add(fld)
    # 1. From entity field_provenance
    for eid, ent in (st.get("entities") or {}).items():
        if not isinstance(ent, dict):
            continue
        for fld, fp in (ent.get("field_provenance") or {}).items():
            if _refs_to_binding_ids(fp, bindings) & owned:
                _mark(eid, fld)
    # 2. From events (entity.created / entity.revised / fact.accepted)
    ev_by_id = {}
    from .core import ensure_events
    for ev in (ensure_events(st) or []):
        if ev.get("event_id"):
            ev_by_id[ev["event_id"]] = ev
        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        if t in ("entity.created", "entity.revised") and sid:
            data = p.get("data") if isinstance(p.get("data"), dict) else {}
            fp_map = p.get("field_provenance") if isinstance(p.get("field_provenance"), dict) else {}
            ev_bids = _refs_to_binding_ids(ev.get("evidence"), bindings) | _refs_to_binding_ids(p, bindings)
            for fld in data.keys():
                f_bids = _refs_to_binding_ids(fp_map.get(fld), bindings) if fld in fp_map else ev_bids
                if f_bids & owned:
                    _mark(sid, fld)
        elif t == "fact.accepted" and sid and p.get("field"):
            fld = p["field"]
            ev_bids = _refs_to_binding_ids(ev.get("evidence"), bindings) | _refs_to_binding_ids(p, bindings)
            teid = p.get("target_event_id") or p.get("proposal_event_id") or p.get("source_event_id") or p.get("event_id")
            if teid and teid in ev_by_id:
                tev = ev_by_id[teid]
                tp = tev.get("payload") if isinstance(tev.get("payload"), dict) else {}
                tfp = (tp.get("field_provenance") or {}).get(fld)
                ev_bids |= _refs_to_binding_ids(tfp, bindings) if tfp is not None else (_refs_to_binding_ids(tev.get("evidence"), bindings) | _refs_to_binding_ids(tp, bindings))
            if ev_bids & owned:
                _mark(sid, fld)
    return out


def field_calc_provenance_status(st, entity_id, field, target_event_id=None):
    """Return (statuses, root_causes, pending_rerun_proposals) propagated from calc binding(s) feeding entity_id.field (Fix 3)."""
    if not isinstance(st, dict) or not is_calc_qual_active(st):
        return [], [], []
    bindings = st.get("bindings") or {}
    if not bindings:
        return [], [], []
    ent = (st.get("entities") or {}).get(entity_id) or {}
    bids = set()
    fp = (ent.get("field_provenance") or {}).get(field)
    if fp is not None:
        bids.update(_refs_to_binding_ids(fp, bindings))
    if target_event_id:
        from .core import ensure_events
        for ev in (ensure_events(st) or []):
            if ev.get("event_id") == target_event_id:
                p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
                ev_fp = (p.get("field_provenance") or {}).get(field)
                if ev_fp is not None:
                    bids.update(_refs_to_binding_ids(ev_fp, bindings))
                else:
                    bids.update(_refs_to_binding_ids(ev.get("evidence"), bindings))
                    bids.update(_refs_to_binding_ids(p, bindings))
                break
    if not bids:
        return [], [], []
    statuses, causes, reruns = [], [], []
    for bid in sorted(bids):
        b = bindings.get(bid)
        if not isinstance(b, dict) or b.get("retired"):
            continue
        cqs = binding_calc_qual_state(st, b)
        if cqs.get("withdrawn") or b.get("suspect"):
            if "suspect" not in statuses:
                statuses.append("suspect")
            causes.append({
                "kind": "version_withdrawn" if cqs.get("withdrawn") else "calc_binding_suspect",
                "binding_id": bid,
                "calculator_id": cqs.get("calculator_id"),
                "version": cqs.get("calculator_version"),
                "reason": cqs.get("withdrawal_reason") or b.get("suspect_reason") or f"calc binding '{bid}' is suspect",
            })
        elif cqs.get("stale_on_adoption"):
            if "stale" not in statuses:
                statuses.append("stale")
            causes.append({
                "kind": "calculator_version_adopted",
                "binding_id": bid,
                "calculator_id": cqs.get("calculator_id"),
                "pinned_version": cqs.get("calculator_version"),
                "adopted_version": cqs.get("adopted_version"),
                "reason": f"calc binding '{bid}' is stale after adopting {cqs.get('calculator_id')}@{cqs.get('adopted_version')}",
            })
            for rp in (b.get("rerun_proposals") or []):
                reruns.append(dict(rp, binding_id=bid))
    return statuses, causes, reruns
