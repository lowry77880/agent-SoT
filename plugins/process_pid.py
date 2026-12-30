"""Thin, domain-neutral-core-compatible Process P&ID & HMB plugin for agent-SoT.

Declared in a store's manifest.json via:
    "plugins": ["<path-to>/process_pid.py"]

Exports:
    ENTITY_KINDS  - process_equipment, process_line, process_instrument,
                    process_port, process_link, process_sheet, hmb_stream
    VALIDATORS    - connector direction (3-signal, pair, process-sense),
                    tag/duplicate/conflict/future-scope checks,
                    HMB locale/plausibility/mass-balance/P-T checks
    RENDERERS     - process_review_queue (risk-ordered validation queue)

Note: sot_pkg/plugins.py enforces snake_case (^[a-z][a-z0-9_]*$) on ENTITY_KINDS,
so dotted names like process.equipment are mapped to process_equipment here.
"""
from __future__ import annotations

import re
from typing import Any

from sot_pkg.claims import extract_candidates, resolve_value

ENTITY_KINDS = [
    "process_equipment",
    "process_line",
    "process_instrument",
    "process_port",
    "process_link",
    "process_sheet",
    "hmb_stream",
]

_LINE_RE = re.compile(
    r"^(?P<size_mm>\d+)-(?P<service>[A-Z]{1,4})-(?P<system>\d{2})-"
    r"(?P<sequence>\d{3,4})-(?P<piping_class>[A-Z0-9]+)-(?P<insulation>[A-Z0-9]+)-"
    r"(?P<site>[A-Z0-9]+)$"
)
_EQUIP_RE = re.compile(
    r"^(?P<discipline>\d{2})-(?P<eq_type>[A-Z]{2,4})-?(?P<sequence>\d{4,6})"
    r"(?:-(?P<members>[A-Z](?:/[A-Z])+|[A-Z]))?-(?P<site>[A-Z0-9]+)$"
)
_INST_RE = re.compile(
    r"^(?P<system>\d{2})-(?P<function>[A-Z]{2,5})-(?P<loop>[A-Z0-9]{2,5})$"
)
_LEGEND_SITES = {"D100", "D110", "D120", "D130", "D140", "D150", "D200"}


def parse_line_tag(raw: str) -> dict[str, Any]:
    s = (raw or "").strip()
    m = _LINE_RE.match(s)
    if not m:
        return {"raw": s, "parsed": False}
    d = m.groupdict()
    return {
        "raw": s,
        "parsed": True,
        "size_mm": int(d["size_mm"]),
        "service": d["service"],
        "system": d["system"],
        "sequence": d["sequence"],
        "piping_class": d["piping_class"],
        "insulation": d["insulation"],
        "site": d["site"],
        "non_standard_site": d["site"] not in _LEGEND_SITES,
    }


def parse_equipment_tag(raw: str) -> dict[str, Any]:
    s = (raw or "").strip()
    m = _EQUIP_RE.match(s)
    if not m:
        return {"raw": s, "parsed": False}
    d = m.groupdict()
    members = d["members"].split("/") if d["members"] else []
    return {
        "raw": s,
        "parsed": True,
        "discipline": d["discipline"],
        "eq_type": d["eq_type"],
        "sequence": d["sequence"],
        "members": members,
        "is_group": len(members) > 1,
        "site": d["site"],
    }


def normalize_tag_alias(raw: str) -> str:
    """Normalize optional hyphen between equipment type and sequence (03-VE-35002-D110 -> 03-VE35002-D110)."""
    p = parse_equipment_tag(raw)
    if not p.get("parsed"):
        return (raw or "").strip().upper()
    mem = f"-{'/'.join(p['members'])}" if p["members"] else ""
    return f"{p['discipline']}-{p['eq_type']}{p['sequence']}{mem}-{p['site']}"


def detect_tag_digit_mismatch(tag_a: str, tag_b: str) -> bool:
    """Detect zero-padding / digit-count discrepancies like 03-EX33002 vs 03-EX330002."""
    pa, pb = parse_equipment_tag(tag_a), parse_equipment_tag(tag_b)
    if not (pa.get("parsed") and pb.get("parsed")):
        # Also handle site-less tags like 03-EX33002 vs 03-EX330002
        ma = re.match(r"^(\d{2})-([A-Z]{2,4})-?(\d+)(?:-[A-Z0-9]+)?$", (tag_a or "").strip())
        mb = re.match(r"^(\d{2})-([A-Z]{2,4})-?(\d+)(?:-[A-Z0-9]+)?$", (tag_b or "").strip())
        if not (ma and mb):
            return False
        if ma.group(1) != mb.group(1) or ma.group(2) != mb.group(2):
            return False
        sa, sb = ma.group(3), mb.group(3)
        if sa == sb:
            return False
        return re.sub(r"0+", "0", sa) == re.sub(r"0+", "0", sb)
    if pa["discipline"] != pb["discipline"] or pa["eq_type"] != pb["eq_type"]:
        return False
    if pa["sequence"] == pb["sequence"]:
        return False
    return re.sub(r"0+", "0", pa["sequence"]) == re.sub(r"0+", "0", pb["sequence"])


def parse_instrument_tag(raw: str) -> dict[str, Any]:
    s = (raw or "").strip()
    m = _INST_RE.match(s)
    if not m:
        return {"raw": s, "parsed": False, "ambiguous": True}
    d = m.groupdict()
    ambiguous = not d["loop"].isdigit()
    return {
        "raw": s,
        "parsed": True,
        "system": d["system"],
        "function": d["function"],
        "loop": d["loop"],
        "ambiguous": ambiguous,
    }


def _eff(ent: dict[str, Any], key: str, default: Any = None) -> Any:
    """Resolve effective field value (governing if present, else first candidate)."""
    data = ent.get("data") or {}
    if key not in data:
        return default
    found, val, _ = resolve_value(data, key, include_candidates=True)
    return val if found else default


def _is_candidate_only(ent: dict[str, Any], key: str) -> bool:
    data = ent.get("data") or {}
    if key not in data:
        return False
    found_gov, _, _ = resolve_value(data, key, include_candidates=False)
    return (not found_gov) and bool(extract_candidates(data[key]))


def validate_connector_directions(st: dict[str, Any]) -> list[tuple[str, str]]:
    """Scenario 9: 3-signal consistency, cross-sheet pair check, and equipment/PFD process-sense check."""
    findings: list[tuple[str, str]] = []
    entities = st.get("entities") or {}
    conns: list[tuple[str, dict[str, Any]]] = []
    for eid, ent in entities.items():
        if ent.get("kind") == "process_port" and _eff(ent, "subtype") == "off_page_connector":
            conns.append((eid, ent))

    # Index by (sheet_drawing, line_number) and by line_number
    by_sheet_line: dict[tuple[str, str], list[tuple[str, dict[str, Any]]]] = {}
    for eid, ent in conns:
        sheet = _eff(ent, "sheet_drawing") or ""
        line = _eff(ent, "line_number") or ""
        by_sheet_line.setdefault((sheet, line), []).append((eid, ent))

        # 1) Three-signal agreement check
        sigs = _eff(ent, "direction_signals") or {}
        stated = [
            sigs.get(k) for k in ("symbol_arrow", "printed_text", "adjacent_flow_arrow")
            if sigs.get(k) in ("incoming", "outgoing")
        ]
        direction = _eff(ent, "direction")
        if len(set(stated)) > 1:
            if direction != "uncertain":
                findings.append((
                    "error",
                    f"connector_signal_disagreement: {eid} signals {sigs} disagree but direction is {direction!r} (must be 'uncertain')",
                ))
            else:
                findings.append((
                    "warning",
                    f"connector_direction_uncertain: {eid} signals {sigs} disagree; awaiting human review",
                ))

        # 2) Process-sense check (equipment logic & K22 PFD expected direction)
        expected = _eff(ent, "expected_sense_direction")
        if expected in ("incoming", "outgoing") and direction in ("incoming", "outgoing"):
            if direction != expected:
                sev = "warning" if _is_candidate_only(ent, "direction") else "error"
                findings.append((
                    sev,
                    f"connector_process_sense_conflict: {eid} ({sheet} line {line}) has direction={direction!r} "
                    f"contradicting equipment/PFD process sense {expected!r}",
                ))

    # 3) Cross-sheet pair check
    checked_pairs: set[tuple[str, str]] = set()
    for eid, ent in conns:
        sheet = _eff(ent, "sheet_drawing") or ""
        target = _eff(ent, "target_drawing")
        line = _eff(ent, "line_number") or ""
        direction = _eff(ent, "direction")
        confirmed = not _is_candidate_only(ent, "direction") and bool(_eff(ent, "pair_verified", False))

        if not target:
            findings.append(("warning", f"connector_open_target: {eid} on {sheet} has no target drawing"))
            continue

        mates = [
            (mid, ment) for (mid, ment) in by_sheet_line.get((target, line), [])
            if _eff(ment, "target_drawing") == sheet
        ]
        if not mates:
            findings.append((
                "warning",
                f"connector_missing_mate: {eid} ({sheet} -> {target}, line {line}) has no partner connector on {target}",
            ))
            if confirmed:
                findings.append((
                    "error",
                    f"connector_confirmed_without_pair: {eid} marked pair_verified without a mate on {target}",
                ))
            continue

        for mid, ment in mates:
            pair_key = tuple(sorted((eid, mid)))
            if pair_key in checked_pairs:
                continue
            checked_pairs.add(pair_key)
            mdir = _eff(ment, "direction")
            if direction == "uncertain" or mdir == "uncertain":
                findings.append((
                    "warning",
                    f"connector_pair_uncertain: {eid} ({direction}) <-> {mid} ({mdir}) on line {line}",
                ))
            elif direction == mdir:
                sev = "warning" if (_is_candidate_only(ent, "direction") and _is_candidate_only(ment, "direction")) else "error"
                findings.append((
                    sev,
                    f"connector_direction_conflict: {eid} ({sheet}) and {mid} ({target}) on line {line} "
                    f"are both {direction!r} (expected one outgoing and one incoming)",
                ))
    return findings


def validate_process_tags_and_conflicts(st: dict[str, Any]) -> list[tuple[str, str]]:
    """Scenarios 3, 4, 7, 8: ambiguous tags, duplicate tags on different types, spec-break reviews, cancelled scope."""
    findings: list[tuple[str, str]] = []
    entities = st.get("entities") or {}

    # Track tags on instruments per sheet for duplicate/repeated depiction detection
    inst_by_sheet_tag: dict[tuple[str, str], list[tuple[str, str, str]]] = {}
    for eid, ent in entities.items():
        kind = ent.get("kind")
        if kind == "process_instrument":
            tag = _eff(ent, "tag") or ""
            sheet = _eff(ent, "sheet_drawing") or ""
            subtype = _eff(ent, "subtype") or "instrument"
            loc = _eff(ent, "location") or ""
            if _eff(ent, "uncertain_reading") or parse_instrument_tag(tag).get("ambiguous"):
                findings.append((
                    "warning",
                    f"ambiguous_tag_reading: {eid} ({tag!r} on {sheet}) requires reviewer confirmation",
                ))
            if tag:
                inst_by_sheet_tag.setdefault((sheet, tag), []).append((eid, subtype, loc))

        if kind in ("process_equipment", "process_line", "process_instrument", "process_port"):
            # Check governing vs candidate conflicts across all process kinds
            data = ent.get("data") or {}
            for fname, raw in data.items():
                found_gov, gov, _ = resolve_value(data, fname, include_candidates=False)
                gov = gov if found_gov else None
                cands = extract_candidates(raw)
                if gov is not None and cands:
                    for c in cands:
                        if c.get("value") != gov:
                            findings.append((
                                "warning",
                                f"candidate_conflicts_with_governing: {eid}.{fname} governing={gov!r} vs candidate={c.get('value')!r}",
                            ))

        if kind == "process_equipment":
            # Check cancelled equipment must not be reactivated by future scope candidate
            if _eff(ent, "cancelled") and _eff(ent, "future_scope_depiction"):
                findings.append((
                    "warning",
                    f"cancelled_equipment_future_depiction: {eid} remains cancelled despite future-scope P&ID depiction",
                ))

        elif kind == "process_line":
            if _eff(ent, "spec_break_review"):
                findings.append((
                    "warning",
                    f"spec_break_review: {eid} ({_eff(ent, 'tag')}) flagged for piping-class review: {_eff(ent, 'spec_break_review')}",
                ))

    for (sheet, tag), items in inst_by_sheet_tag.items():
        if len(items) > 1:
            subtypes = {it[1] for it in items}
            eids = [it[0] for it in items]
            if len(subtypes) > 1:
                findings.append((
                    "warning",
                    f"duplicate_tag_different_type: tag {tag!r} on {sheet} used on different component types {sorted(subtypes)} ({eids})",
                ))
            else:
                findings.append((
                    "warning",
                    f"repeated_tag_depiction: tag {tag!r} on {sheet} appears {len(items)} times ({eids}); review as repeated signal depiction",
                ))
    return findings


def validate_hmb_streams(st: dict[str, Any]) -> list[tuple[str, str]]:
    """K23 HMB validation: declared per-table locale, 1000x decimal-comma trap, density plausibility, mass balance."""
    findings: list[tuple[str, str]] = []
    entities = st.get("entities") or {}
    streams: dict[str, dict[str, Any]] = {}

    for eid, ent in entities.items():
        if ent.get("kind") != "hmb_stream":
            continue
        streams[eid] = ent
        table = _eff(ent, "table") or "?"
        dec = _eff(ent, "declared_numeric_decimal")
        if dec not in (".", ","):
            findings.append((
                "error",
                f"hmb_missing_table_locale: {eid} ({table}) has no declared per-table numeric_decimal",
            ))

        phase = (_eff(ent, "phase") or "").lower()
        p_barg = _eff(ent, "pressure_barg")
        t_c = _eff(ent, "temperature_c")
        rho = _eff(ent, "density_kg_m3")
        mw = _eff(ent, "approx_mw_g_mol", 36.6)
        mf_unit = _eff(ent, "mass_flow_unit")
        mf_val = _eff(ent, "mass_flow")

        # Gas density plausibility (catches 1000x decimal-comma pressure errors like 1005 barg)
        if phase in ("gas", "vapour") and isinstance(p_barg, (int, float)) and isinstance(t_c, (int, float)) and isinstance(rho, (int, float)) and rho > 0:
            p_abs_pa = (p_barg + 1.01325) * 1e5
            t_k = t_c + 273.15
            if t_k > 0:
                rho_ideal = (p_abs_pa * (mw / 1000.0)) / (8.31446 * t_k)
                ratio = rho_ideal / rho
                if ratio > 10.0 or ratio < 0.1:
                    sev = "warning" if _is_candidate_only(ent, "pressure_barg") else "error"
                    findings.append((
                        sev,
                        f"hmb_density_plausibility_fail: {eid} ({table}) P={p_barg} barg, T={t_c} C gives ideal gas "
                        f"rho~{rho_ideal:.2f} kg/m3 vs stated {rho} kg/m3 (ratio {ratio:.1f}x; check 1000x decimal-comma error)",
                    ))

        # Flag suspicious t/h unit on huge fuel oil flow (Table 2.7 35 000 t/h)
        if mf_unit == "t/h" and isinstance(mf_val, (int, float)) and mf_val >= 1000:
            findings.append((
                "warning",
                f"hmb_unit_plausibility_review: {eid} ({table}) mass_flow={mf_val} {mf_unit} looks 1000x high (likely kg/h)",
            ))

        # Cross-document P/T envelope check
        max_p = _eff(ent, "envelope_design_pressure_barg")
        if isinstance(p_barg, (int, float)) and isinstance(max_p, (int, float)) and p_barg > max_p:
            findings.append((
                "error",
                f"hmb_pressure_exceeds_design: {eid} ({table}) operating {p_barg} barg > design {max_p} barg",
            ))

        # Mass balance closure on declared balance nodes
        bal = _eff(ent, "mass_balance_inputs")
        if isinstance(bal, list) and bal and isinstance(mf_val, (int, float)):
            in_sum = 0.0
            all_ok = True
            for src_id in bal:
                src_ent = streams.get(src_id) or entities.get(src_id)
                sv = _eff(src_ent, "mass_flow") if src_ent else None
                if not isinstance(sv, (int, float)):
                    all_ok = False
                    break
                in_sum += float(sv)
            if all_ok and mf_val > 0:
                rel_err = abs(in_sum - float(mf_val)) / float(mf_val)
                if rel_err > 0.01:
                    findings.append((
                        "error",
                        f"hmb_mass_balance_mismatch: {eid} ({table}) sum({bal})={in_sum:.1f} vs {mf_val:.1f} (err {rel_err*100:.2f}%)",
                    ))

    return findings


def _render_review_queue_md(st: dict[str, Any], snap: dict[str, Any], vs: dict[str, Any]) -> list[str]:
    all_findings: list[tuple[str, str]] = []
    for fn in VALIDATORS:
        all_findings.extend(fn(st))
    # Risk order: errors first, then warnings
    ordered = sorted(all_findings, key=lambda x: (0 if x[0] == "error" else 1, x[1]))
    lines = ["# Process P&ID & HMB Review Queue", ""]
    if not ordered:
        lines.append("No open review items.")
        return lines
    for sev, msg in ordered:
        lines.append(f"- **[{sev.upper()}]** {msg}")
    return lines


def _render_review_queue_json(st: dict[str, Any], snap: dict[str, Any], vs: dict[str, Any], base: dict[str, Any]) -> dict[str, Any]:
    all_findings: list[tuple[str, str]] = []
    for fn in VALIDATORS:
        all_findings.extend(fn(st))
    ordered = sorted(all_findings, key=lambda x: (0 if x[0] == "error" else 1, x[1]))
    base["review_queue"] = [{"severity": s, "message": m} for s, m in ordered]
    return base


VALIDATORS = [
    validate_connector_directions,
    validate_process_tags_and_conflicts,
    validate_hmb_streams,
]

RENDERERS = {
    "process_review_queue": {
        "markdown": _render_review_queue_md,
        "json": _render_review_queue_json,
    }
}
