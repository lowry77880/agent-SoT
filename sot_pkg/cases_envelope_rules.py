"""Explicit envelope-rule contract for INV-25 multi-case bindings. Stdlib-only."""
import copy

from .core import SotError, _get_path, sha
from .quantities import is_quantity

REQUIRED_CODE = "INV-25.envelope_rule_required"


def is_numeric_output(v):
    return is_quantity(v) or (isinstance(v, (int, float)) and not isinstance(v, bool))


def has_explicit_op(rule):
    if isinstance(rule, dict):
        return rule.get("op") not in (None, "")
    if rule is None or rule == "":
        return False
    return True


def numeric_fields(result):
    if not isinstance(result, dict):
        return set()
    return {k for k, v in result.items() if isinstance(k, str) and is_numeric_output(v)}


def declared_outputs(st, b, *, include_library=False):
    """Return (known output names, known numeric/quantity output names) before any case run."""
    known = set()
    numeric = set()

    def add_result(res):
        if isinstance(res, dict):
            for k, v in res.items():
                if isinstance(k, str):
                    known.add(k)
                    if is_numeric_output(v):
                        numeric.add(k)

    def add_contract(contract):
        if isinstance(contract, dict):
            for k, spec in contract.items():
                if not isinstance(k, str):
                    continue
                known.add(k)
                if isinstance(spec, dict):
                    kind = str(spec.get("kind") or spec.get("type") or "").lower()
                    if spec.get("unit") or spec.get("dimension") or kind in ("number", "numeric", "quantity", "integer", "float"):
                        numeric.add(k)

    add_contract(b.get("output_contract"))
    add_result(b.get("result"))
    engine = b.get("engine") if isinstance(b.get("engine"), dict) else {}
    name = engine.get("name") or ""
    cid = b.get("calculator_id") or (name if str(name).startswith("calculator:") else None)
    cver = b.get("calculator_version") or engine.get("version")
    if cid and cver and isinstance(st, dict):
        from .calc_qual import resolve_calculator_version, resolve_library_store

        def add_calc(rec):
            if not isinstance(rec, dict):
                return
            add_contract(rec.get("output_contract"))
            schema = rec.get("output_schema")
            if isinstance(schema, dict):
                props = schema.get("properties") if isinstance(schema.get("properties"), dict) else schema
                for k, spec in props.items():
                    if isinstance(k, str) and isinstance(spec, dict):
                        known.add(k)
                        typ = spec.get("type")
                        if (isinstance(typ, str) and typ in ("number", "integer")) or spec.get("unit") or spec.get("dimension"):
                            numeric.add(k)
            for rc in rec.get("reference_cases") or []:
                if isinstance(rc, dict):
                    add_result(rc.get("expected") or rc.get("outputs") or {})

        try:
            rec = resolve_calculator_version(st, cid, cver)
            add_calc(rec)
            if include_library and isinstance(rec, dict) and not rec.get("reference_cases") and rec.get("library_path"):
                lib = resolve_library_store(rec.get("library_path"), rec.get("library_store_id"))
                add_calc(resolve_calculator_version(lib.get("state"), cid, cver))
        except SotError:
            # An empty rule set is still rejected below unless nonnumeric outputs are known.
            pass
    for f in b.get("migration_output_fields") or []:
        known.add(f)
        numeric.add(f)
    return known, numeric


def _reject(sid, missing, unknown=False):
    if unknown:
        fields = "<unknown output fields>"
        hint = " No output metadata is available; name each numeric/quantity output to aggregate in envelope_rules."
    else:
        fields = ", ".join(sorted(missing))
        hint = ""
    raise SotError(
        f"[{REQUIRED_CODE}] multi-case calc.bound '{sid}' requires an explicit envelope rule "
        f"(min, max, range, or rule); missing fields: {fields}.{hint}"
    )


def validate_required_envelope_rules(st, sid, p, rules):
    migration = p.get("cases_migration")
    if migration is not None:
        legacy = migration.get("legacy_binding_ids") if isinstance(migration, dict) else None
        valid = isinstance(legacy, list) and sid not in (st.get("bindings") or {})
        if valid:
            for bid in legacy:
                lb = (st.get("bindings") or {}).get(bid) if isinstance(bid, str) else None
                if not isinstance(lb, dict) or lb.get("case_set"):
                    valid = False
                    break
        if not valid:
            raise SotError(
                f"[{REQUIRED_CODE}] multi-case calc.bound '{sid}' has an invalid cases_migration marker; "
                "declare explicit envelope rules for the output fields"
            )

    missing = {f for f, rule in rules.items() if not has_explicit_op(rule)}
    if missing:
        _reject(sid, missing)
    if rules or migration is not None:
        return
    probe = dict(p)
    known, numeric = declared_outputs(st, probe, include_library=True)
    if numeric:
        _reject(sid, numeric)
    if known:
        # All known outputs are nonnumeric; there is nothing to aggregate.
        return
    # A rebound calculation can reveal its outputs through the previous binding.
    prev = (st.get("bindings") or {}).get(sid)
    if isinstance(prev, dict):
        for cr in (prev.get("case_results") or {}).values():
            if isinstance(cr, dict):
                numeric.update(numeric_fields(cr.get("result")))
        if numeric:
            _reject(sid, numeric)
    _reject(sid, set(), unknown=True)


def unruled_fields(st, binding, participating):
    """Fields whose envelope must explicitly report that no aggregation rule exists."""
    rules = binding.get("envelope_rules") or {}
    out = {f for f, rule in rules.items() if not has_explicit_op(rule)}
    migrated = bool(binding.get("cases_migration"))
    migrated_gap = migrated and bool(binding.get("envelope_rule_gap"))
    if not rules or migrated_gap:
        case_results = binding.get("case_results") or {}
        for cid in participating:
            cr = case_results.get(cid) or {}
            out.update(numeric_fields(cr.get("result")))
        if migrated_gap or not out:
            _, numeric = declared_outputs(st, binding) if (migrated_gap or not case_results or not rules) else (set(), set())
            out.update(numeric)
    out = {f for f in out if f not in rules or not has_explicit_op(rules[f])}
    return sorted(out)


def add_unruled_outputs(st, binding, participating, outputs, field_hashes, mhash, missing_cases, stale_cases, provisional_cases, na_cases):
    rules = binding.get("envelope_rules") or {}
    if rules and not binding.get("envelope_rule_gap") and all(has_explicit_op(r) for r in rules.values()):
        return False
    fields = unruled_fields(st, binding, participating)
    case_results = binding.get("case_results") or {}
    for f in fields:
        per_case = {}
        for cid in participating:
            raw = (case_results.get(cid) or {}).get("result") or {}
            val = _get_path(raw, f)
            if val is not None:
                per_case[cid] = copy.deepcopy(val)
        entry = {
            "op": None,
            "value": None,
            "aggregate": None,
            "reason": "no_envelope_rule",
            "per_case_values": per_case,
            "governing_cases": [],
            "tie": False,
            "complete": False,
            "unit": None,
            "missing_cases": sorted(set(missing_cases) | {cid for cid in participating if cid not in per_case}),
            "stale_cases": list(stale_cases),
            "provisional_cases": list(provisional_cases),
            "na_cases": list(na_cases),
        }
        outputs[f] = entry
        field_hashes[f] = sha({"field": f, "entry": entry, "membership_hash": mhash})
    # No aggregation was declared at all, even if the output names are not yet known.
    if fields:
        return True
    if not rules:
        known, _ = declared_outputs(st, binding)
        for cid in participating:
            res = (case_results.get(cid) or {}).get("result")
            if isinstance(res, dict):
                known.update(res.keys())
        return not known or bool(binding.get("envelope_rule_gap"))
    return False


def apply_migration_rule_state(st, ev, b):
    p = ev.get("payload") or {}
    sid = ev.get("subject")
    rules = b.get("envelope_rules") or {}
    issue_id = f"issue.envelope_rules.{sid}"
    migration = p.get("cases_migration")
    gap = None
    if isinstance(migration, dict):
        b["cases_migration"] = copy.deepcopy(migration)
        fields = []
        for bid in migration.get("legacy_binding_ids") or []:
            lb = (st.get("bindings") or {}).get(bid) or {}
            _, numeric = declared_outputs(st, lb)
            fields.extend(numeric)
        _, own = declared_outputs(st, p)
        fields.extend(own)
        recorded = p.get("envelope_rule_gap")
        if isinstance(recorded, dict):
            fields.extend(recorded.get("fields") or [])
        missing = sorted({f for f in fields if f not in rules or not has_explicit_op(rules[f])})
        b["migration_output_fields"] = sorted(set(fields))
        if not rules or isinstance(recorded, dict):
            gap = {"status": "open", "reason": "no_envelope_rule", "fields": missing}
            b["envelope_rule_gap"] = copy.deepcopy(gap)

    issues = st.get("issues")
    if not isinstance(issues, list):
        return
    existing = [i for i in issues if isinstance(i, dict) and i.get("id") == issue_id and i.get("state", "open") != "resolved"]
    prov = {k: ev.get(k) for k in ("role", "actor", "timestamp", "rationale", "evidence")}
    if gap is not None:
        detail = ", ".join(gap["fields"]) if gap["fields"] else "numeric/quantity outputs (not yet known)"
        for i in existing:
            i["state"] = "resolved"
            i["resolution"] = {"event_id": ev.get("event_id"), "resolved_by": ev.get("actor"), "summary": "Superseded by rebound calculation", "provenance": prov}
        issues.append({
            "id": issue_id,
            "input_set": ev.get("input_set") or p.get("input_set"),
            "status": ev.get("status"),
            "state": "open",
            "severity": "warning",
            "affects": [sid],
            "summary": f"Migrated multi-case binding '{sid}' has no envelope rule for: {detail}. Rebind with explicit envelope_rules.",
            "reason": "no_envelope_rule",
            "fields": list(gap["fields"]),
            "provenance": prov,
            "event_id": ev.get("event_id"),
            "resolution": None,
        })
    elif rules and all(has_explicit_op(r) for r in rules.values()):
        for i in existing:
            i["state"] = "resolved"
            i["status"] = ev.get("status")
            i["resolution"] = {
                "event_id": ev.get("event_id"),
                "resolved_by": ev.get("actor"),
                "summary": f"Explicit envelope rules declared for '{sid}'",
                "provenance": prov,
            }


def envelope_rule_warnings(st):
    warnings = []
    for bid, b in sorted((st.get("bindings") or {}).items()):
        if not isinstance(b, dict) or b.get("retired") or not b.get("case_set"):
            continue
        rules = b.get("envelope_rules") or {}
        if rules and not b.get("envelope_rule_gap") and all(has_explicit_op(r) for r in rules.values()):
            continue
        participating = [
            cid for cid, cr in sorted((b.get("case_results") or {}).items())
            if isinstance(cr, dict) and cr.get("result") is not None
        ]
        fields = unruled_fields(st, b, participating)
        if fields or b.get("envelope_rule_gap"):
            detail = ", ".join(fields) if fields else "numeric/quantity outputs (not yet known)"
            warnings.append(
                f"[INV-25.no_envelope_rule] multi-case binding '{bid}' has no envelope rule for: {detail}; "
                "per-case values are reported without an aggregate"
            )
        elif not rules:
            known, _ = declared_outputs(st, b)
            for cid in participating:
                res = b["case_results"][cid].get("result")
                if isinstance(res, dict):
                    known.update(res.keys())
            if not known:
                warnings.append(
                    f"[INV-25.no_envelope_rule] multi-case binding '{bid}' has no envelope rules; "
                    "no aggregate will be inferred"
                )
    return warnings
