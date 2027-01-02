"""v3 Requirement quality checks (INV-11), clause-pointer integrity (INV-13), margins, contradictions, and baseline gates (stdlib only)."""
import hashlib
import os
import re

from .core import SotError
from .fact_once import get_entity_field_resolved
from .v3_registry import V3_DEFAULT_LAYERS, is_v3_store

VALID_VERIFICATION_METHODS = frozenset({"analysis", "inspection", "test", "demonstration"})
VALID_UNCOVERED_CHANGE_DISPOSITIONS = frozenset({
    "new_requirement",
    "propose_tombstone",
    "no_obligation",
    "linked_existing_requirement",
})
VAGUE_TERMS_RE = re.compile(
    r"\b(adequate|sufficient|best\s+practice|appropriate|reasonable|as\s+needed|satisfactory|good\s+engineering)\b",
    re.IGNORECASE,
)
SHALL_RE = re.compile(r"\bshall\b", re.IGNORECASE)
_NUM_RE = re.compile(r"[-+]?\d+(?:,\d{3})*(?:\.\d+)?")


def sha256_text(text):
    """Return canonical 'sha256:<hex>' digest of UTF-8 text."""
    return "sha256:" + hashlib.sha256(str(text).encode("utf-8")).hexdigest()


def _normalize_ws(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _extract_req_statement(data):
    for k in ("statement", "text", "requirement", "obligation", "description"):
        v = data.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def check_requirement_quality(ev, base_st, mdoc=None):
    """Commit-gate INV-11 quality checks for requirements on v3 stores."""
    if not is_v3_store(base_st, mdoc):
        return
    t = ev.get("type")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    sid = ev.get("subject")
    if t == "requirement.defined":
        data = p.get("data") if isinstance(p.get("data"), dict) else {}
    elif t == "entity.created" and p.get("kind") == "requirement":
        data = p.get("data") if isinstance(p.get("data"), dict) else {}
    elif t == "entity.revised":
        existing = (base_st.get("entities") or {}).get(sid)
        if not existing or existing.get("kind") != "requirement":
            return
        data = dict(existing.get("data") or {})
        data.update(p.get("data") if isinstance(p.get("data"), dict) else {})
    else:
        return

    # Skip quality re-checks on already-tombstoned requirements unless un-deleting
    if data.get("deleted") is True:
        return

    stmt = _extract_req_statement(data)
    # 1. Singular: flag multiple 'shall' obligations
    shalls = SHALL_RE.findall(stmt)
    if len(shalls) > 1:
        raise SotError(
            f"[INV-11.not_singular] requirement '{sid}' contains {len(shalls)} 'shall' clauses; "
            "split compound obligations into one requirement per obligation"
        )

    # 2. Verifiable: constraints[] or measurable acceptance_criterion or quantitative parameters
    constraints = data.get("constraints") if isinstance(data.get("constraints"), list) else []
    params = data.get("parameters") if isinstance(data.get("parameters"), dict) else {}
    acc = str(data.get("acceptance_criterion") or "").strip()
    has_measurable = bool(constraints) or bool(params) or bool(acc)
    if not has_measurable:
        raise SotError(
            f"[INV-11.not_verifiable] requirement '{sid}' must declare constraints[], parameters, "
            "or a measurable acceptance_criterion"
        )
    if not constraints and not params:
        # Check acceptance_criterion / statement for vague unquantified terms
        if VAGUE_TERMS_RE.search(stmt) and not _NUM_RE.search(acc) and not _NUM_RE.search(stmt):
            m = VAGUE_TERMS_RE.search(stmt)
            raise SotError(
                f"[INV-11.not_verifiable] requirement '{sid}' uses vague term '{m.group(0)}' "
                "without measurable numeric bounds or acceptance criterion"
            )

    # 3. Units: every numeric threshold in constraints[] or parameters must carry a unit
    for idx, c in enumerate(constraints):
        if not isinstance(c, dict):
            continue
        val = c.get("value")
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            unit = c.get("unit")
            if not isinstance(unit, str) or not unit.strip():
                raise SotError(
                    f"[INV-11.missing_unit] requirement '{sid}' constraint[{idx}] has numeric value {val} without a typed unit"
                )
        elif isinstance(val, dict) and "v" in val:
            if not isinstance(val.get("unit"), str) or not val["unit"].strip():
                raise SotError(
                    f"[INV-11.missing_unit] requirement '{sid}' constraint[{idx}] quantity is missing 'unit'"
                )
    for pk, pv in params.items():
        if isinstance(pv, dict) and "value" in pv and isinstance(pv["value"], (int, float)) and not isinstance(pv["value"], bool):
            if not isinstance(pv.get("unit"), str) or not pv["unit"].strip():
                raise SotError(
                    f"[INV-11.missing_unit] requirement '{sid}' parameter '{pk}' has numeric value without a typed unit"
                )

    # 4. Rationale: non-empty
    rat = str(data.get("rationale") or ev.get("rationale") or "").strip()
    if not rat:
        raise SotError(f"[INV-11.missing_rationale] requirement '{sid}' requires a non-empty rationale")

    # 5. Verification method
    vm = str(data.get("verification_method") or "").strip().lower()
    vp = data.get("verification_plan") if isinstance(data.get("verification_plan"), list) else []
    if vm:
        if vm not in VALID_VERIFICATION_METHODS:
            raise SotError(
                f"[INV-11.invalid_verification_method] requirement '{sid}' verification_method '{vm}' "
                f"must be one of {sorted(VALID_VERIFICATION_METHODS)}"
            )
    elif not vp:
        raise SotError(
            f"[INV-11.missing_verification_method] requirement '{sid}' must declare verification_method "
            f"({', '.join(sorted(VALID_VERIFICATION_METHODS))}) or verification_plan[]"
        )

    # 6. Authority level validation (when declared on v3 store)
    auth_lvl = data.get("authority_level")
    if auth_lvl is not None and str(auth_lvl).strip() not in V3_DEFAULT_LAYERS:
        raise SotError(
            f"[INV-11.invalid_authority_level] requirement '{sid}' authority_level '{auth_lvl}' "
            f"must be one of {V3_DEFAULT_LAYERS}"
        )


def check_clause_pointer_integrity(ev, base_st, mdoc=None):
    """Commit-gate INV-13 check: verify clause_pointer shape, quote_sha256, and presence in registered source."""
    if not is_v3_store(base_st, mdoc):
        return
    t = ev.get("type")
    if t not in ("requirement.defined", "entity.created", "entity.revised"):
        return
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    data = p.get("data") if isinstance(p.get("data"), dict) else {}
    cp = data.get("clause_pointer")
    if cp is None:
        return
    sid = ev.get("subject")
    if not isinstance(cp, dict):
        raise SotError(f"[INV-13.invalid_clause_pointer] '{sid}' clause_pointer must be an object")
    required = ("doc_id", "revision", "section", "page", "line_start", "line_end", "quote", "quote_sha256")
    missing = [k for k in required if cp.get(k) is None or (isinstance(cp.get(k), str) and not cp[k].strip())]
    if missing:
        raise SotError(f"[INV-13.invalid_clause_pointer] '{sid}' clause_pointer missing fields: {', '.join(missing)}")

    quote = str(cp["quote"])
    claimed = str(cp["quote_sha256"]).strip()
    expected = sha256_text(quote)
    expected_hex = expected.split(":", 1)[1]
    if claimed not in (expected, expected_hex):
        raise SotError(
            f"[INV-13.invalid_quote_sha256] '{sid}' clause_pointer quote_sha256 mismatch: "
            f"claimed {claimed}, expected {expected}"
        )

    # Verify quote exists in registered controlled source revision if file is accessible
    doc_ent = (base_st.get("entities") or {}).get(cp["doc_id"])
    if doc_ent and doc_ent.get("kind") == "document":
        revs = (doc_ent.get("data") or {}).get("revisions") or {}
        rev_rec = revs.get(str(cp["revision"]))
        if isinstance(rev_rec, dict) and rev_rec.get("source_path") and os.path.isfile(rev_rec["source_path"]):
            from .source_diff import load_source_text
            full_text = load_source_text(rev_rec["source_path"])
            if quote not in full_text and _normalize_ws(quote) not in _normalize_ws(full_text):
                raise SotError(
                    f"[INV-13.quote_not_in_source] '{sid}' clause_pointer quote does not resolve "
                    f"in '{cp['doc_id']}' revision '{cp['revision']}'"
                )


def check_requirement_lifecycle_rules(ev, base_st, mdoc=None):
    """Commit-gate FR-33 & INV-11 lifecycle rules: human-only agreement, tombstone-only deletion."""
    t = ev.get("type")
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}

    if t == "requirement.agreed":
        is_human = __import__("sot_pkg.signoff_registry", fromlist=["is_effective_human_principal"]).is_effective_human_principal(base_st, ev)
        if not is_human:
            raise SotError(
                f"[FR-33.agent_cannot_agree_requirement] requirement.agreed on '{sid}' requires a "
                "token-bound human principal; agents may only propose requirements"
            )
        ent = (base_st.get("entities") or {}).get(sid)
        if not ent or ent.get("kind") != "requirement":
            raise SotError(f"[FR-33.unknown_requirement] requirement.agreed target '{sid}' is not a requirement")
        if (ent.get("data") or {}).get("deleted") is True:
            raise SotError(f"[INV-11.requirement_deleted] cannot agree tombstoned requirement '{sid}'")

    elif t == "requirement.deleted":
        is_human = __import__("sot_pkg.signoff_registry", fromlist=["is_effective_human_principal"]).is_effective_human_principal(base_st, ev)
        if not is_human:
            raise SotError(
                f"[FR-33.agent_cannot_delete_requirement] requirement.deleted on '{sid}' requires a "
                "token-bound human principal; agents may only propose deletion"
            )
        ent = (base_st.get("entities") or {}).get(sid)
        if not ent or ent.get("kind") != "requirement":
            raise SotError(f"[INV-11.unknown_requirement] requirement.deleted target '{sid}' is not a requirement")
        edata = ent.get("data") or {}
        if edata.get("deleted") is True or str(edata.get("lifecycle_state") or "").lower() == "deleted":
            raise SotError(
                f"[INV-11.tombstone_immutable] requirement '{sid}' is already tombstoned; "
                "tombstones are immutable and cannot be deleted again"
            )
        reason = str(p.get("reason") or ev.get("rationale") or "").strip()
        if not reason:
            raise SotError(f"[INV-11.delete_requires_reason] requirement.deleted on '{sid}' requires a non-empty reason")

    elif t == "requirement.clause_moved":
        ent = (base_st.get("entities") or {}).get(sid)
        if not ent or ent.get("kind") != "requirement":
            raise SotError(f"[INV-13.unknown_requirement] requirement.clause_moved target '{sid}' is not a requirement")
        edata = ent.get("data") or {}
        if edata.get("deleted") is True or str(edata.get("lifecycle_state") or "").lower() == "deleted":
            raise SotError(f"[INV-11.tombstone_immutable] requirement '{sid}' is tombstoned and fully immutable")
        old_cp = edata.get("clause_pointer") if isinstance(edata.get("clause_pointer"), dict) else None
        new_cp = p.get("clause_pointer") or p.get("updated_clause_pointer")
        if not isinstance(new_cp, dict):
            raise SotError(f"[INV-13.invalid_clause_pointer] requirement.clause_moved on '{sid}' requires clause_pointer")
        if old_cp is not None:
            if new_cp.get("doc_id") != old_cp.get("doc_id") or new_cp.get("quote_sha256") != old_cp.get("quote_sha256"):
                raise SotError(
                    f"[INV-13.move_must_preserve_quote] requirement.clause_moved on '{sid}' must preserve doc_id "
                    "and quote_sha256; text edits cannot use a pure move event"
                )

    elif t == "source.uncovered_change_dispositioned":
        cid = str(p.get("change_id") or "").strip()
        disp = str(p.get("disposition") or "").strip()
        rat = str(ev.get("rationale") or p.get("rationale") or "").strip()
        if not cid:
            raise SotError("[INV-13.invalid_disposition] source.uncovered_change_dispositioned requires change_id")
        if disp not in VALID_UNCOVERED_CHANGE_DISPOSITIONS:
            raise SotError(
                f"[INV-13.invalid_disposition] disposition '{disp}' must be one of "
                f"{sorted(VALID_UNCOVERED_CHANGE_DISPOSITIONS)}"
            )
        if not rat:
            raise SotError("[INV-13.missing_rationale] source.uncovered_change_dispositioned requires a non-empty rationale")

    elif t == "entity.created" and p.get("kind") == "clarification_query":
        pdata = p.get("data") if isinstance(p.get("data"), dict) else {}
        st_val = str(pdata.get("status") or "open").strip().lower()
        if st_val != "open":
            is_human = __import__("sot_pkg.signoff_registry", fromlist=["is_effective_human_principal"]).is_effective_human_principal(base_st, ev)
            if not is_human:
                raise SotError(
                    f"[FR-33.agent_cannot_close_clarification_query] creating closed/dispositioned "
                    f"clarification_query '{sid}' requires a token-bound human principal"
                )

    elif t == "entity.revised":
        ent = (base_st.get("entities") or {}).get(sid)
        if ent and ent.get("kind") == "requirement":
            edata = ent.get("data") or {}
            pdata = p.get("data") if isinstance(p.get("data"), dict) else {}
            if edata.get("deleted") is True or str(edata.get("lifecycle_state") or "").lower() == "deleted":
                raise SotError(
                    f"[INV-11.tombstone_immutable] requirement '{sid}' is tombstoned and fully immutable; "
                    "statement and fields cannot be modified"
                )
            # Prevent erasing a requirement via entity.revised
            if pdata.get("erased") is True or str(pdata.get("lifecycle_state") or "").lower() == "erased":
                raise SotError(
                    f"[INV-11.requirement_never_erased] requirement '{sid}' cannot be erased; "
                    "use requirement.deleted to tombstone with reason"
                )
        elif ent and ent.get("kind") == "clarification_query":
            pdata = p.get("data") if isinstance(p.get("data"), dict) else {}
            closing_status = "status" in pdata and str(pdata.get("status") or "").strip().lower() != "open"
            setting_disp = "disposition" in pdata and bool(str(pdata.get("disposition") or "").strip())
            if closing_status or setting_disp:
                is_human = __import__("sot_pkg.signoff_registry", fromlist=["is_effective_human_principal"]).is_effective_human_principal(base_st, ev)
                if not is_human:
                    raise SotError(
                        f"[FR-33.agent_cannot_close_clarification_query] closing or dispositioning "
                        f"clarification_query '{sid}' requires a token-bound human principal; "
                        "agents may only propose closure"
                    )


def _to_si_number(val, unit):
    """Best-effort conversion to SI scalar for contradiction/margin checks."""
    try:
        from .quantities import convert_value
        # Use quantities.py SI conversion when unit is known
        res = convert_value(float(val), str(unit))
        if isinstance(res, tuple) and len(res) == 2:
            return float(res[0]), str(res[1])
    except Exception:
        pass
    return float(val), str(unit or "").strip().lower()


def check_contradictory_requirements(st, mdoc=None):
    """Detect contradictory numeric bounds across active requirements targeting the same (target, field)."""
    ents = st.get("entities") or {}
    buckets = {}  # (target, field, op_cond, stage) -> list of (req_id, op, val, unit, si_val, si_unit)
    for rid, ent in sorted(ents.items()):
        if not isinstance(ent, dict) or ent.get("kind") != "requirement":
            continue
        d = ent.get("data") or {}
        if d.get("deleted") is True or d.get("lifecycle_state") in ("deleted", "superseded"):
            continue
        app = d.get("applicability") if isinstance(d.get("applicability"), dict) else {}
        op_cond = ",".join(sorted(str(x) for x in (app.get("operating_conditions") or ["normal"])))
        stage = str(d.get("stage") or "design").lower()
        for c in (d.get("constraints") or []):
            if not isinstance(c, dict):
                continue
            target = c.get("target") or d.get("target") or "*"
            field = c.get("field")
            op = c.get("op")
            val = c.get("value")
            unit = c.get("unit") or ""
            if isinstance(val, dict) and "v" in val:
                unit = val.get("unit") or unit
                val = val["v"]
            if not field or op not in ("<=", "<", ">=", ">", "==") or not isinstance(val, (int, float)):
                continue
            si_v, si_u = _to_si_number(val, unit)
            buckets.setdefault((str(target), str(field), op_cond, stage, si_u), []).append((rid, op, float(val), unit, si_v))

    errors = []
    for (target, field, op_cond, stage, si_u), items in sorted(buckets.items()):
        lowers = [(rid, si_v, op, raw_v, u) for rid, op, raw_v, u, si_v in items if op in (">=", ">", "==")]
        uppers = [(rid, si_v, op, raw_v, u) for rid, op, raw_v, u, si_v in items if op in ("<=", "<", "==")]
        for lr, lv, lop, lraw, lu in lowers:
            for ur, uv, uop, uraw, uu in uppers:
                if lr == ur:
                    continue
                contradict = (lv > uv) or (lv == uv and (lop == ">" or uop == "<"))
                if contradict:
                    errors.append(
                        f"[FR-32.contradictory_requirements] '{lr}' ({field} {lop} {lraw} {lu}) contradicts "
                        f"'{ur}' ({field} {uop} {uraw} {uu}) on target '{target}' ({op_cond}/{stage})"
                    )
    return errors


def compute_requirement_margin(st, req_id):
    """Compute numeric margin for a requirement against its allocated entity field or bound calc."""
    ent = (st.get("entities") or {}).get(req_id)
    if not ent or ent.get("kind") != "requirement":
        raise SotError(f"unknown requirement '{req_id}'")
    d = ent.get("data") or {}
    results = []
    for c in (d.get("constraints") or []):
        if not isinstance(c, dict):
            continue
        target = c.get("target") or d.get("target")
        field = c.get("field")
        op = c.get("op")
        lim = c.get("value")
        lim_unit = c.get("unit") or ""
        if isinstance(lim, dict) and "v" in lim:
            lim_unit = lim.get("unit") or lim_unit
            lim = lim["v"]
        if not target or not field or not isinstance(lim, (int, float)):
            continue
        actual_raw = get_entity_field_resolved(st, target, field)
        # Also allow reading from a calc binding result if target is a binding ID
        if actual_raw is None and target in (st.get("bindings") or {}):
            res = (st["bindings"][target].get("result") or {})
            actual_raw = res.get(field)
        if actual_raw is None:
            results.append({"target": target, "field": field, "status": "unmeasured", "limit": lim, "unit": lim_unit})
            continue
        if isinstance(actual_raw, dict) and "v" in actual_raw:
            act_v, act_u = float(actual_raw["v"]), actual_raw.get("unit") or lim_unit
        elif isinstance(actual_raw, (int, float)):
            act_v, act_u = float(actual_raw), lim_unit
        else:
            continue
        if op in ("<=", "<"):
            margin = float(lim) - act_v
            passed = (act_v <= float(lim)) if op == "<=" else (act_v < float(lim))
        elif op in (">=", ">"):
            margin = act_v - float(lim)
            passed = (act_v >= float(lim)) if op == ">=" else (act_v > float(lim))
        else:
            margin = 0.0 if act_v == float(lim) else -abs(act_v - float(lim))
            passed = act_v == float(lim)
        pct = (margin / abs(float(lim)) * 100.0) if float(lim) != 0 else None
        results.append({
            "target": target,
            "field": field,
            "op": op,
            "limit": float(lim),
            "actual": act_v,
            "unit": act_u,
            "margin": round(margin, 6),
            "margin_pct": round(pct, 2) if pct is not None else None,
            "pass": passed,
        })
    return {"req_id": req_id, "margins": results}


def check_baseline_readiness(ev, base_st, mdoc=None):
    """Commit-gate checks for v3 requirements_baseline / handover_freeze and baseline.signed."""
    t = ev.get("type")
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}

    if t == "baseline.signed":
        is_human = __import__("sot_pkg.signoff_registry", fromlist=["is_effective_human_principal"]).is_effective_human_principal(base_st, ev)
        if not is_human:
            raise SotError(f"[INV-06.human_signature_required] baseline.signed on '{sid}' requires a token-bound human principal")
        bl = (base_st.get("baselines") or {}).get(sid)
        if not bl:
            raise SotError(f"[INV-06.unknown_baseline] baseline.signed targets unknown baseline '{sid}'")
        party = str(p.get("party") or ev.get("party") or "").strip()
        req_parties = list(bl.get("required_parties") or [])
        if not party:
            raise SotError(f"[INV-06.missing_party] baseline.signed on '{sid}' requires party")
        if req_parties and party not in req_parties:
            raise SotError(f"[INV-06.invalid_party] party '{party}' is not in required_parties {req_parties} for '{sid}'")
        sig_hash = str(p.get("state_hash") or bl.get("state_hash") or "").strip()
        if sig_hash != bl.get("state_hash"):
            raise SotError(
                f"[INV-06.state_hash_mismatch] baseline.signed state_hash '{sig_hash}' "
                f"does not match baseline '{sid}' state_hash '{bl.get('state_hash')}'"
            )
        return

    if t != "baseline.created":
        return
    freeze_kind = str(p.get("freeze_kind") or "").strip().lower()
    if not freeze_kind:
        return

    ents = base_st.get("entities") or {}
    if freeze_kind == "requirements_baseline":
        # 1. Block if any clarification_query is open
        open_cqs = [
            eid for eid, e in sorted(ents.items())
            if e.get("kind") == "clarification_query" and str((e.get("data") or {}).get("status") or "open").lower() == "open"
        ]
        if open_cqs:
            raise SotError(
                f"[INV-13.open_clarification_query] cannot freeze requirements baseline '{sid}' while "
                f"clarification queries remain open: {', '.join(open_cqs)}"
            )
        # 1b. Block if any uncovered_change item remains open (undispositioned)
        bound_srcs = [s for s in (p.get("bound_sources") or []) if isinstance(s, dict) and s.get("doc_id")]
        disps = base_st.get("uncovered_change_dispositions") or {}
        open_ucs = []
        for cid, uc in sorted((base_st.get("uncovered_changes") or {}).items()):
            if not isinstance(uc, dict):
                continue
            if cid in disps or str(uc.get("status") or "open").lower() != "open":
                continue
            if bound_srcs:
                matches_bound = any(
                    uc.get("doc_id") == s.get("doc_id")
                    and (not s.get("revision") or str(uc.get("to_rev")) == str(s.get("revision")))
                    for s in bound_srcs
                )
                if not matches_bound:
                    continue
            open_ucs.append(cid)
        if open_ucs:
            raise SotError(
                f"[INV-13.open_uncovered_change] cannot freeze requirements baseline '{sid}' while "
                f"open uncovered_change item(s) remain undispositioned: {', '.join(open_ucs[:5])}"
            )
        # 2. Block if any active requirement is not agreed
        unagreed = [
            eid for eid, e in sorted(ents.items())
            if e.get("kind") == "requirement"
            and (e.get("data") or {}).get("deleted") is not True
            and str((e.get("data") or {}).get("lifecycle_state") or "proposed").lower() not in ("agreed", "baselined", "verified", "waived")
        ]
        if unagreed:
            raise SotError(
                f"[INV-11.unagreed_requirement_blocks_baseline] cannot freeze requirements baseline '{sid}' with "
                f"un-agreed requirements: {', '.join(unagreed[:5])}"
            )
        # 3. Block if any bound source has undispositioned zero-requirement sections
        for src in (p.get("bound_sources") or []):
            if not isinstance(src, dict) or not src.get("doc_id") or not src.get("revision"):
                continue
            from .source_diff import compute_coverage_report
            cov = compute_coverage_report(base_st, src["doc_id"], src["revision"])
            if cov.get("undispositioned_zero_req_sections"):
                secs = ", ".join(cov["undispositioned_zero_req_sections"][:5])
                raise SotError(
                    f"[INV-13.uncovered_section] cannot freeze requirements baseline '{sid}' while "
                    f"zero-requirement sections remain undispositioned in {src['doc_id']} {src['revision']}: {secs}"
                )
        # 4. Block if contradictory requirements exist
        contras = check_contradictory_requirements(base_st, mdoc)
        if contras:
            raise SotError(contras[0])

    if freeze_kind == "handover_freeze":
        from .provisional import compute_provisional_status
        from .calc_qual import compute_governing_closure, is_calc_qual_active
        prov = compute_provisional_status(base_st)
        pitems = dict(prov.get("provisional_items") or {})
        if is_calc_qual_active(base_st) and pitems:
            expl = set(compute_governing_closure(base_st)["exploratory_bindings"])
            pitems = {k: v for k, v in pitems.items() if k not in expl}
        if pitems:
            raise SotError(
                f"[INV-14.provisional_blocks_handover] cannot freeze handover baseline '{sid}' while "
                f"{len(pitems)} provisional item(s) remain"
            )
