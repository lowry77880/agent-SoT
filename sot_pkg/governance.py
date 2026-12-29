"""v1.7 Governance layer: authority & hierarchy, change management & baselines,
requirements traceability, specified-value provenance & document register,
approvals, and suspect-value propagation. Pure Python stdlib."""

import copy
import fnmatch
import json
import os

from . import core
from .core import SotError, short

AUTHORITY_ACTIONS = (
    "assert",
    "supersede",
    "resolve_conflict",
    "approve_change",
    "waive_requirement",
    "approve",
    "baseline",
    "read",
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


def load_authority_policy(mdoc=None, root=None):
    """Load and normalize authority_policy from manifest.json or authority_policy_file."""
    base_root = root or core.ROOT
    if mdoc is None:
        mp = os.path.join(base_root, "manifest.json")
        if os.path.isfile(mp):
            try:
                mdoc = core.read_json(mp)
            except (OSError, json.JSONDecodeError):
                mdoc = {}
        else:
            mdoc = {}
    raw = None
    if isinstance(mdoc, dict):
        if isinstance(mdoc.get("authority_policy"), dict):
            raw = mdoc["authority_policy"]
        elif isinstance(mdoc.get("authority_policy_file"), str):
            p = mdoc["authority_policy_file"]
            fpath = p if os.path.isabs(p) else os.path.join(base_root, p)
            if os.path.isfile(fpath):
                try:
                    raw = core.read_json(fpath)
                except (OSError, json.JSONDecodeError):
                    raw = {}
    if not isinstance(raw, dict):
        raw = {}
    mode = str(raw.get("mode", "off")).lower()
    if mode not in ("off", "warn", "enforce"):
        mode = "off"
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
        "mode": mode,
        "rules": rules,
        "read_scopes": read_scopes,
        "source_trust_tiers": tiers,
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
    if not _match_any(field, fields):
        return False
    return True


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
    for r in rules:
        if str(r.get("effect", "allow")).lower() != "deny":
            if _rule_matches(r, role, action, kind, subject, field):
                return True, ""
    target = f"{kind}:{subject}" + (f".{field}" if field != "*" else "")
    return False, f"role '{role}' is not authorized for '{action}' on {target}"


def check_authority_events(base_st, sealed_events, mdoc=None, root=None):
    """Check a batch of events against authority_policy. Returns (errors, warnings)."""
    policy = load_authority_policy(mdoc=mdoc, root=root)
    mode = policy["mode"]
    if mode == "off" or not policy["rules"] or not sealed_events:
        return [], []

    # Track entity kinds and field_provenance as events in the batch apply.
    ent_kinds = {eid: e.get("kind", "entity") for eid, e in base_st.get("entities", {}).items()}
    ent_fp = {eid: copy.deepcopy(e.get("field_provenance") or {}) for eid, e in base_st.get("entities", {}).items()}
    ent_data = {eid: copy.deepcopy(e.get("data") or {}) for eid, e in base_st.get("entities", {}).items()}

    viols = []

    def _check(ev, action, kind, subject, field="*"):
        ok, reason = check_action_allowed(policy, ev.get("role", ""), action, kind=kind, subject=subject, field=field)
        if not ok:
            viols.append({
                "event_id": ev.get("event_id"),
                "subject": subject,
                "field": None if field == "*" else field,
                "role": ev.get("role"),
                "action": action,
                "guard": "authority_policy",
                "message": reason,
            })

    for ev in sealed_events:
        t = ev.get("type")
        sid = ev.get("subject", "")
        p = ev.get("payload") or {}
        if t in ("project.defined", "entity.created", "requirement.defined", "decision.recorded"):
            default_kind = {"project.defined": "project", "requirement.defined": "requirement"}.get(t, "decision")
            kind = p.get("kind", default_kind)
            _check(ev, "assert", kind, sid, "*")
            if t == "decision.recorded" or p.get("resolves_conflict"):
                _check(ev, "resolve_conflict", kind, sid, "*")
            ent_kinds[sid] = kind
            ent_data[sid] = copy.deepcopy(p.get("data") or {})
            ent_fp[sid] = copy.deepcopy(p.get("field_provenance") or {})
        elif t == "entity.revised":
            kind = ent_kinds.get(sid, p.get("kind", "entity"))
            pdata = p.get("data") if isinstance(p.get("data"), dict) else {}
            pfp = p.get("field_provenance") if isinstance(p.get("field_provenance"), dict) else {}
            prev_data = ent_data.get(sid) or {}
            prev_fp = ent_fp.get(sid) or {}

            # Governance-specific status transitions
            if kind == "change_request" and pdata.get("cr_status") == "approved" and prev_data.get("cr_status") != "approved":
                _check(ev, "approve_change", kind, sid, "cr_status")
            if kind == "requirement" and pdata.get("req_status") == "waived" and prev_data.get("req_status") != "waived":
                _check(ev, "waive_requirement", kind, sid, "req_status")

            checked_fields = list(pdata.keys()) or list(pfp.keys()) or ["*"]
            for fk in checked_fields:
                _check(ev, "supersede", kind, sid, fk)
                old_entry = prev_fp.get(fk) if isinstance(prev_fp.get(fk), dict) else {}
                new_entry = pfp.get(fk) if isinstance(pfp.get(fk), dict) else {}
                if old_entry.get("kind") == "conflicted" and new_entry.get("kind") and new_entry.get("kind") != "conflicted":
                    _check(ev, "resolve_conflict", kind, sid, fk)
            # Update shadow state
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
            ent_fp[sid] = merged_fp
        elif t == "issue.resolved":
            _check(ev, "resolve_conflict", "issue", sid, "*")
        elif t == "approval.recorded":
            target_kind = ent_kinds.get(sid, "entity")
            decision = str(p.get("decision", "approved")).lower()
            _check(ev, "approve", target_kind, sid, "*")
            if target_kind == "change_request" and decision == "approved":
                _check(ev, "approve_change", target_kind, sid, "*")
            if target_kind == "requirement" and decision == "waived":
                _check(ev, "waive_requirement", target_kind, sid, "*")
        elif t == "baseline.created":
            _check(ev, "baseline", "baseline", sid, "*")
        elif t == "suspect.confirmed":
            target_kind = ent_kinds.get(sid, "entity")
            fld = p.get("field") or "*"
            ok_s, _ = check_action_allowed(policy, ev.get("role", ""), "supersede", kind=target_kind, subject=sid, field=fld)
            ok_a, _ = check_action_allowed(policy, ev.get("role", ""), "approve", kind=target_kind, subject=sid, field=fld)
            if not (ok_s or ok_a):
                _check(ev, "approve", target_kind, sid, fld)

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


def load_change_control(st, mdoc=None):
    """Resolve effective post-baseline change control config."""
    lb = latest_baseline(st)
    if lb is None:
        return {"mode": "off", "kinds": ["*"], "fields": ["*"], "baseline_id": None, "baseline_seq": None}
    cc = {}
    if isinstance(mdoc, dict) and isinstance(mdoc.get("change_control"), dict):
        cc = dict(mdoc["change_control"])
    if isinstance(lb.get("change_control"), dict) and lb["change_control"].get("mode"):
        cc = dict(lb["change_control"])
    mode = str(cc.get("mode", "off")).lower()
    if mode not in ("off", "warn", "enforce"):
        mode = "off"
    return {
        "mode": mode,
        "kinds": _as_list(cc.get("kinds"), ("*",)),
        "fields": _as_list(cc.get("fields"), ("*",)),
        "baseline_id": lb["id"],
        "baseline_seq": lb.get("seq"),
    }


def _cr_covers_subject(cr_entity, subject):
    targets = (cr_entity.get("data") or {}).get("affected_targets") or []
    if not targets:
        return True
    for t in targets:
        if isinstance(t, str) and (t == subject or fnmatch.fnmatchcase(subject, t)):
            return True
        if isinstance(t, dict):
            ts = t.get("subject")
            if ts and (ts == subject or fnmatch.fnmatchcase(subject, str(ts))):
                return True
    return False


def check_change_control_events(base_st, sealed_events, mdoc=None):
    """Enforce approved CR references on post-baseline supersessions."""
    cc = load_change_control(base_st, mdoc=mdoc)
    if cc["mode"] == "off" or not sealed_events:
        return [], []
    viols = []
    ents = base_st.get("entities") or {}
    # Also allow a CR approved earlier in the same batch (rare, but clean)
    cr_states = {
        eid: (e.get("data") or {}).get("cr_status")
        for eid, e in ents.items()
        if e.get("kind") == "change_request"
    }
    for ev in sealed_events:
        t = ev.get("type")
        sid = ev.get("subject", "")
        p = ev.get("payload") or {}
        if t == "entity.revised" and sid in cr_states:
            pdata = p.get("data") or {}
            if "cr_status" in pdata:
                cr_states[sid] = pdata["cr_status"]
            continue
        if t != "entity.revised":
            continue
        ent = ents.get(sid)
        if not ent:
            continue
        kind = ent.get("kind", "entity")
        # Never block editing a change_request itself
        if kind == "change_request":
            continue
        if not _match_any(kind, cc["kinds"]):
            continue
        changed_fields = list((p.get("data") or {}).keys()) or list((p.get("field_provenance") or {}).keys())
        if changed_fields and not any(_match_any(fk, cc["fields"]) for fk in changed_fields):
            continue
        cr_ref = p.get("change_request_ref")
        if not cr_ref:
            viols.append({
                "event_id": ev.get("event_id"),
                "subject": sid,
                "guard": "change_control",
                "baseline_id": cc["baseline_id"],
                "message": (
                    f"{sid} ({kind}) is under change control since baseline '{cc['baseline_id']}'; "
                    f"revision requires an approved change_request_ref"
                ),
            })
            continue
        cr_ent = ents.get(cr_ref)
        if not cr_ent or cr_ent.get("kind") != "change_request":
            viols.append({
                "event_id": ev.get("event_id"),
                "subject": sid,
                "guard": "change_control",
                "baseline_id": cc["baseline_id"],
                "message": f"{sid}: change_request_ref '{cr_ref}' does not reference a change_request entity",
            })
            continue
        cr_status = cr_states.get(cr_ref)
        if cr_status not in ("approved", "implemented"):
            viols.append({
                "event_id": ev.get("event_id"),
                "subject": sid,
                "guard": "change_control",
                "baseline_id": cc["baseline_id"],
                "message": f"{sid}: change request '{cr_ref}' has status '{cr_status}' (must be 'approved' or 'implemented')",
            })
            continue
        if not _cr_covers_subject(cr_ent, sid):
            viols.append({
                "event_id": ev.get("event_id"),
                "subject": sid,
                "guard": "change_control",
                "baseline_id": cc["baseline_id"],
                "message": f"{sid}: change request '{cr_ref}' affected_targets does not include '{sid}'",
            })
    if cc["mode"] == "enforce":
        return viols, []
    return [], viols


def compute_impact_analysis(st, targets, fields=None):
    """Compute downstream dependencies of one or more target subjects (entities or calc bindings)."""
    from .predicates import REF_OPS, parse_constraint_ref, requirement_targets

    target_list = [t for t in (targets if isinstance(targets, (list, tuple, set)) else [targets]) if t]
    target_set = set(target_list)
    ents = st.get("entities") or {}

    bindings = []
    affected_binding_ids = set(t for t in target_set if t in (st.get("bindings") or {}))
    for bid, b in sorted((st.get("bindings") or {}).items()):
        if b.get("retired"):
            continue
        hit = False
        for inp in b.get("inputs") or []:
            if not isinstance(inp, dict):
                continue
            eid = inp.get("entity") or inp.get("subject")
            if eid in target_set:
                hit = True
                break
            sel = str(inp.get("selector") or "")
            if any(
                sel == t or sel.startswith(t + ".")
                or sel == f"id:{t}" or sel.startswith(f"id:{t}.")
                or sel == f"calc:{t}" or sel.startswith(f"calc:{t}.")
                for t in target_set
            ):
                hit = True
                break
        if hit:
            affected_binding_ids.add(bid)
            bindings.append({
                "id": bid,
                "input_set": b.get("input_set"),
                "run_state": b.get("run_state"),
                "purpose": b.get("purpose", ""),
            })

    reqs = []
    seen_reqs = set()
    calc_req_affected_fields = []
    for eid, e in sorted(ents.items()):
        if e.get("kind") != "requirement":
            continue
        d = e.get("data") or {}
        rels = []
        # 1. Explicit allocations
        for alloc in d.get("allocations") or []:
            if isinstance(alloc, dict) and alloc.get("subject") in target_set:
                if not fields or not alloc.get("field") or alloc.get("field") in fields:
                    rels.append(f"allocated:{alloc.get('subject')}" + (f".{alloc['field']}" if alloc.get("field") else ""))
        # 2. Predicate targets
        ptargets = requirement_targets(d, entities=ents, self_id=eid)
        for pt in sorted(set(ptargets) & target_set):
            rels.append(f"predicate:{pt}")
        # 3. Calc-bound constraints referencing a target or affected binding
        for c in d.get("constraints") or []:
            if not isinstance(c, dict) or c.get("op") not in REF_OPS:
                continue
            rkind, rid_ref, rkey = parse_constraint_ref(c, c.get("field") or "", ents)
            if rkind == "calc" and rid_ref in affected_binding_ids:
                rels.append(f"calc_ref:{rid_ref}.{rkey}")
                for pt in ptargets:
                    if pt not in target_set:
                        calc_req_affected_fields.append({
                            "subject": pt,
                            "field": c.get("field"),
                            "via_binding": rid_ref,
                            "via_requirement": eid,
                        })
        # 4. Refs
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
            })

    ref_ents = []
    derived_fields = []
    open_conflicts = []
    for eid, e in sorted(ents.items()):
        refs = [r.get("id") if isinstance(r, dict) else r for r in (e.get("refs") or [])]
        links_target = any(r in target_set for r in refs)
        if eid not in target_set and links_target:
            ref_ents.append({"id": eid, "kind": e.get("kind"), "title": e.get("title") or eid})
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
                # Also catch fields whose sources cite a target document
                for s in entry.get("sources") or []:
                    sdoc = s.get("document") if isinstance(s, dict) else s
                    if sdoc in target_set and eid not in target_set:
                        derived_fields.append({"subject": eid, "field": fk, "via_document": sdoc})
                # Also catch fields whose calc basis references a target or affected binding
                basis = entry.get("basis")
                if isinstance(basis, dict) and basis.get("binding") in affected_binding_ids and eid not in target_set:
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
        if sub in ents and sub not in seen_re and sub not in target_set:
            seen_re.add(sub)
            ref_ents.append({"id": sub, "kind": ents[sub].get("kind"), "title": ents[sub].get("title") or sub})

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


def compute_suspect_items(st):
    """Deterministically compute all suspect values, allocations, and verifications."""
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

    return items


def build_traceability_matrix(st, snap=None):
    """Build source doc -> requirement -> allocated design values -> verification matrix."""
    ents = (snap or st).get("entities") or {}
    suspects = compute_suspect_items(st)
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
        v_status = verif.get("status", "unverified")
        v_susp = eid in suspect_verifs
        if v_status == "passed" and not v_susp:
            verified_count += 1

        row_susp = (eid in suspect_req_src) or (eid in suspect_calc_reqs) or v_susp or any(a["suspect"] for a in alloc_rows)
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
                "method": verif.get("method"),
                "status": v_status,
                "evidence": verif.get("evidence") or [],
                "suspect": v_susp,
            },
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
        })
    return {"count": len(crs), "by_status": by_status, "change_requests": crs}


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
            "changed_since": drift["changed_count"],
            "added_since": drift["added_count"],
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
