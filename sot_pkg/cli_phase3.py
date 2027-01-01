"""CLI subcommands for agent-SoT v3 Phase 3 (lifecycle stages, option sets, assets, findings, approvals, change orders, alerts; stdlib only)."""
import argparse
import json
import os

from .approvals_v3 import VALID_DISPOSITIONS, compute_expiry_alerts, unsettled_approvals
from .asset_lineage import DECOMMISSION_DISPOSITIONS, missing_replacement_certs
from .commit_gate import commit_events_locked
from .core import SotError, cached_state
from .findings_v3 import open_findings
from .handover_v3 import active_frozen_baselines
from .lifecycle_v3 import (
    STAGE_ALIASES,
    STAGE_PHASE_MAP,
    V3_LIFECYCLE_STAGES,
    compute_as_built_deviations,
    current_project_stage,
    normalize_stage_name,
)

PHASE3_VERB_SUBS = (
    ("stage", "transition"),
    ("stage", "status"),
    ("option-set", "create"),
    ("option-set", "down-select"),
    ("asset", "rename"),
    ("asset", "replace"),
    ("asset", "rerate"),
    ("asset", "decommission"),
    ("finding", "open"),
    ("finding", "submit-fix"),
    ("finding", "accept"),
    ("approval", "create"),
    ("approval", "disposition"),
    ("status", "alerts"),
    ("change-order", "open"),
    ("change-order", "approve"),
)

_STAGE_CHOICES = sorted(set(V3_LIFECYCLE_STAGES) | set(STAGE_ALIASES.keys()))


def _out(obj):
    print(json.dumps(obj, indent=2, ensure_ascii=False))


def _parse_json_arg(raw, label, allow_file=False):
    if raw is None:
        return None
    if isinstance(raw, (dict, list)):
        return raw
    try:
        if allow_file:
            from .cli_args import load_json_arg
            return load_json_arg(raw)
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SotError(f"invalid JSON for {label}: {exc}")


def _collect_evidence_args(a, payload):
    """Populate evidence_id(s) and evidence_artifact(s) on payload from repeatable CLI flags."""
    eids = []
    raw_eids = getattr(a, "evidence_id", None)
    if isinstance(raw_eids, list):
        for item in raw_eids:
            for part in str(item or "").split(","):
                if part.strip():
                    eids.append(part.strip())
    elif isinstance(raw_eids, str) and raw_eids.strip():
        for part in raw_eids.split(","):
            if part.strip():
                eids.append(part.strip())
    if len(eids) == 1:
        payload["evidence_id"] = eids[0]
    elif len(eids) > 1:
        payload["evidence_ids"] = eids

    arts = []
    raw_arts = getattr(a, "evidence_artifact", None)
    if isinstance(raw_arts, list):
        for item in raw_arts:
            parsed = _parse_json_arg(item, "--evidence-artifact")
            if isinstance(parsed, list):
                arts.extend(parsed)
            elif parsed is not None:
                arts.append(parsed)
    elif raw_arts is not None:
        parsed = _parse_json_arg(raw_arts, "--evidence-artifact")
        if isinstance(parsed, list):
            arts.extend(parsed)
        elif parsed is not None:
            arts.append(parsed)
    if len(arts) == 1:
        payload["evidence_artifact"] = arts[0]
    elif len(arts) > 1:
        payload["evidence_artifacts"] = arts


def _commit_one(ev_type, subject, payload, a, extra_ev=None):
    ev = {
        "type": ev_type,
        "subject": subject,
        "actor": a.actor or a.role,
        "role": a.role,
        "rationale": a.rationale,
        "status": "Preliminary",
        "evidence": [],
        "payload": payload,
    }
    if extra_ev:
        ev.update(extra_ev)
    if getattr(a, "change_order", None):
        payload["change_order"] = a.change_order
        ev["change_request"] = a.change_order
    if getattr(a, "dry_run", False):
        _out({"dry_run": True, "event": ev})
        return 0
    res = commit_events_locked([ev])
    _out({"committed": True, "event_id": res[0]["event_id"], "type": ev_type, "subject": subject})
    return 0


def cmd_stage_transition(a):
    payload = {"to_stage": normalize_stage_name(a.to_stage)}
    if a.from_stage:
        payload["from_stage"] = normalize_stage_name(a.from_stage)
    if a.as_built_deviations:
        payload["as_built_deviations"] = _parse_json_arg(a.as_built_deviations, "--as-built-deviations")
    return _commit_one("stage.transitioned", a.subject, payload, a)


def cmd_stage_status(a):
    st = cached_state()
    ents = st.get("entities") or {}
    open_sets = [
        {"id": eid, "state": (e.get("data") or {}).get("state", "open"), "selected_option": (e.get("data") or {}).get("selected_option")}
        for eid, e in sorted(ents.items()) if e.get("kind") == "option_set"
    ]
    devs = {}
    for eid, e in sorted(ents.items()):
        d = compute_as_built_deviations(e)
        if d:
            devs[eid] = d
    _out({
        "current_stage": current_project_stage(st),
        "canonical_stages": list(V3_LIFECYCLE_STAGES),
        "stage_phase_map": STAGE_PHASE_MAP,
        "stage_history": st.get("v3_stage_history") or [],
        "option_sets": open_sets,
        "as_built_deviations": devs,
    })
    return 0



def cmd_option_set_create(a):
    opts = _parse_json_arg(a.options, "--options", allow_file=True)
    if not isinstance(opts, list) or not opts:
        raise SotError("--options must be a non-empty JSON array of strings or {id, name?, ...} objects")
    payload = {
        "kind": "option_set",
        "title": a.title or a.option_set_id,
        "data": {"state": "open", "options": opts},
    }
    return _commit_one("entity.created", a.option_set_id, payload, a, extra_ev={"evidence": [{"kind": "statement", "ref": a.rationale}]})


def cmd_approval_create(a):
    data = {"state": "active"}
    if a.bound_entities:
        data["bound_entities"] = [x.strip() for x in a.bound_entities.split(",") if x.strip()]
    if a.bound_baseline:
        data["bound_baseline_id"] = a.bound_baseline
    if a.conditions:
        raw_c = str(a.conditions).strip()
        if raw_c.startswith("[") or raw_c.startswith("{"):
            parsed = _parse_json_arg(raw_c, "--conditions")
            data["approval_conditions"] = parsed if isinstance(parsed, list) else [parsed]
        else:
            data["approval_conditions"] = [x.strip() for x in raw_c.split(",") if x.strip()]
    if a.supersedes:
        data["supersedes"] = a.supersedes
    if a.expires_at:
        data["expires_at"] = a.expires_at
    if a.warn_before_days is not None:
        data["warn_before_days"] = int(a.warn_before_days)
    if a.authority:
        data["authority"] = a.authority
    payload = {"kind": "approval", "title": a.title or a.approval_id, "data": data}
    return _commit_one("entity.created", a.approval_id, payload, a, extra_ev={"evidence": [{"kind": "statement", "ref": a.authority or a.rationale}]})

def cmd_option_set_down_select(a):
    rej = _parse_json_arg(a.rejected, "--rejected")
    payload = {"selected_option": a.selected, "selection_rationale": a.rationale}
    if isinstance(rej, list):
        payload["rejected_options"] = rej
    elif isinstance(rej, dict):
        payload["rejected_reasons"] = rej
    else:
        raise SotError("--rejected must be a JSON object {option_id: reason} or array [{option_id, reason}]")
    return _commit_one("option_set.down_selected", a.option_set_id, payload, a)


def cmd_asset_rename(a):
    return _commit_one("asset.renamed", a.entity_id, {"new_tag": a.new_tag}, a)


def cmd_asset_replace(a):
    payload = {"new_serial": a.new_serial}
    if a.old_serial:
        payload["old_serial"] = a.old_serial
    if a.required_certs:
        rc = str(a.required_certs).strip()
        if rc.startswith("["):
            payload["required_cert_types"] = _parse_json_arg(rc, "--required-certs")
        else:
            payload["required_cert_types"] = [x.strip() for x in rc.split(",") if x.strip()]
    return _commit_one("asset.replaced", a.entity_id, payload, a)


def cmd_asset_rerate(a):
    updates = _parse_json_arg(a.updates, "--updates")
    if not isinstance(updates, dict) or not updates:
        raise SotError("--updates must be a non-empty JSON object")
    payload = {
        "design_updates": updates,
        "justification": a.rationale,
        "change_request": a.change_request,
    }
    return _commit_one("asset.rerated", a.entity_id, payload, a, extra_ev={"change_request": a.change_request})


def cmd_asset_decommission(a):
    payload = {"disposition": a.disposition}
    if a.residual_inventory:
        payload["residual_inventory"] = a.residual_inventory
    if a.isolation_points:
        payload["isolation_points"] = _parse_json_arg(a.isolation_points, "--isolation-points")
    if a.location_ref:
        payload["location_ref"] = a.location_ref
    if a.signoff_evidence:
        raw_se = str(a.signoff_evidence).strip()
        if raw_se.startswith("{"):
            art = _parse_json_arg(raw_se, "--signoff-evidence")
            slug = "".join(c if c.isalnum() or c in "_-" else "_" for c in a.entity_id.lower())
            ev_id = f"evidence.decomm_signoff_{slug}"
            ev_ent = {
                "type": "entity.created", "subject": ev_id,
                "actor": a.actor or a.role, "role": a.role, "rationale": a.rationale,
                "status": "Preliminary", "evidence": [{"kind": "statement", "ref": art.get("uri") or ev_id}],
                "payload": {
                    "kind": "evidence", "title": f"Decommissioning Signoff for {a.entity_id}",
                    "data": {"evidence_type": "regulator_approval", "claim": a.rationale, "artifact": art, "state": "active"},
                },
            }
            payload["regulatory_signoff_evidence"] = ev_id
            decomm_ev = {
                "type": "asset.decommissioned", "subject": a.entity_id,
                "actor": a.actor or a.role, "role": a.role, "rationale": a.rationale,
                "status": "Preliminary", "evidence": [], "payload": payload,
            }
            if getattr(a, "change_order", None):
                payload["change_order"] = a.change_order
                decomm_ev["change_request"] = a.change_order
            if getattr(a, "dry_run", False):
                _out({"dry_run": True, "events": [ev_ent, decomm_ev]})
                return 0
            res = commit_events_locked([ev_ent, decomm_ev])
            _out({"committed": True, "event_id": res[-1]["event_id"], "evidence_id": ev_id, "type": "asset.decommissioned", "subject": a.entity_id})
            return 0
        payload["regulatory_signoff_evidence"] = raw_se
    return _commit_one("asset.decommissioned", a.entity_id, payload, a)


def cmd_finding_open(a):
    payload = {"target_entity": a.target, "claim": a.claim}
    _collect_evidence_args(a, payload)
    return _commit_one("finding.opened", a.finding_id, payload, a)


def cmd_finding_submit_fix(a):
    payload = {"fix_summary": a.summary or a.rationale}
    _collect_evidence_args(a, payload)
    return _commit_one("finding.fix_submitted", a.finding_id, payload, a)


def cmd_finding_accept(a):
    return _commit_one("finding.accepted", a.finding_id, {"acceptance_note": a.rationale}, a)


def cmd_approval_disposition(a):
    payload = {"disposition": a.disposition, "rationale": a.rationale}
    return _commit_one("approval.dispositioned", a.approval_id, payload, a)


def cmd_status_alerts(a):
    st = cached_state()
    as_of_val = a.as_of or os.environ.get("SOT_AS_OF")
    exp = compute_expiry_alerts(st, as_of=as_of_val)
    _out({
        "as_of": exp["as_of"],
        "expired": exp["expired"],
        "expiring_soon": exp["expiring_soon"],
        "open_findings": open_findings(st),
        "unsettled_approvals": unsettled_approvals(st),
        "missing_replacement_certs": missing_replacement_certs(st),
        "frozen_baselines": [
            {"baseline_id": b["baseline_id"], "freeze_kind": b.get("freeze_kind"), "freeze_state": b.get("freeze_state")}
            for b in active_frozen_baselines(st)
        ],
        "operational_divergences": [
            d for d in __import__("sot_pkg.stages", fromlist=["check_stage_divergence"]).check_stage_divergence(st)
            if d.get("divergent_stage") == "as_operated"
        ],
        "total_expiry_alerts": exp["total_alerts"],
    })
    return 0


def cmd_change_order_open(a):
    payload = {"title": a.title, "status": a.status}
    if a.baseline:
        payload["baseline_id"] = a.baseline
    if a.scope:
        payload["scope_summary"] = a.scope
    if a.source_diff_ref:
        payload["source_diff_ref"] = a.source_diff_ref
    if getattr(a, "required_parties", None):
        payload["required_parties"] = [x.strip() for x in a.required_parties.split(",") if x.strip()]
    return _commit_one("change_order.opened", a.co_id, payload, a)


def cmd_change_order_approve(a):
    payload = {"approval_note": a.rationale}
    if getattr(a, "party", None):
        payload["party"] = a.party
    return _commit_one("change_order.approved", a.co_id, payload, a)


def _add_write_args(ap, include_co=False):
    ap.add_argument("--role", required=True)
    ap.add_argument("--actor")
    ap.add_argument("--rationale", required=True)
    if include_co:
        ap.add_argument("--change-order", help="approved change_order ID (required after handover/contract freeze)")
    ap.add_argument("--dry-run", action="store_true")


def _configure_subparser(ap, key):
    if key == ("stage", "transition"):
        ap.add_argument("subject")
        ap.add_argument("--to", dest="to_stage", required=True, choices=_STAGE_CHOICES,
                        help="target stage (canonical or project-phase alias: pre_feed/feed/detailed_design/construction/operations/closure)")
        ap.add_argument("--from", dest="from_stage", choices=_STAGE_CHOICES)
        ap.add_argument("--as-built-deviations")
        _add_write_args(ap)
        return cmd_stage_transition
    if key == ("stage", "status"):
        ap.add_argument("--json", action="store_true", default=True)
        return cmd_stage_status
    if key == ("option-set", "create"):
        ap.add_argument("option_set_id")
        ap.add_argument("--title")
        ap.add_argument("--options", required=True, help="JSON array or @file of option IDs or objects [{id, name?, description?, ...}] (key must be 'id')")
        _add_write_args(ap)
        return cmd_option_set_create
    if key == ("option-set", "down-select"):
        ap.add_argument("option_set_id")
        ap.add_argument("--selected", required=True)
        ap.add_argument("--rejected", required=True, help="JSON object {option_id: reason} or array [{option_id, reason}]")
        _add_write_args(ap)
        return cmd_option_set_down_select
    if key == ("asset", "rename"):
        ap.add_argument("entity_id")
        ap.add_argument("--new-tag", required=True)
        _add_write_args(ap, include_co=True)
        return cmd_asset_rename
    if key == ("asset", "replace"):
        ap.add_argument("entity_id")
        ap.add_argument("--new-serial", required=True)
        ap.add_argument("--old-serial")
        ap.add_argument("--required-certs", help="CSV list (e.g. vendor_test_cert,hydrotest_cert) or JSON array of required cert types")
        _add_write_args(ap, include_co=True)
        return cmd_asset_replace
    if key == ("asset", "rerate"):
        ap.add_argument("entity_id")
        ap.add_argument("--updates", required=True)
        ap.add_argument("--change-request", required=True)
        _add_write_args(ap, include_co=True)
        return cmd_asset_rerate
    if key == ("asset", "decommission"):
        ap.add_argument("entity_id")
        ap.add_argument("--disposition", required=True, choices=list(DECOMMISSION_DISPOSITIONS))
        ap.add_argument("--residual-inventory")
        ap.add_argument("--isolation-points")
        ap.add_argument("--location-ref")
        ap.add_argument("--signoff-evidence", help="registered evidence entity ID, or inline JSON artifact {sha256, uri?} (auto-registers evidence atomically)")
        _add_write_args(ap, include_co=True)
        return cmd_asset_decommission
    if key == ("finding", "open"):
        ap.add_argument("finding_id")
        ap.add_argument("--target", required=True)
        ap.add_argument("--claim", required=True)
        ap.add_argument("--evidence-id", action="append", default=None, help="registered evidence entity ID (repeatable)")
        ap.add_argument("--evidence-artifact", action="append", default=None, help="evidence artifact JSON object or array (repeatable)")
        _add_write_args(ap)
        return cmd_finding_open
    if key == ("finding", "submit-fix"):
        ap.add_argument("finding_id")
        ap.add_argument("--summary")
        ap.add_argument("--evidence-id", action="append", default=None, help="registered evidence entity ID (repeatable)")
        ap.add_argument("--evidence-artifact", action="append", default=None, help="evidence artifact JSON object or array (repeatable)")
        _add_write_args(ap)
        return cmd_finding_submit_fix
    if key == ("finding", "accept"):
        ap.add_argument("finding_id")
        _add_write_args(ap)
        return cmd_finding_accept
    if key == ("approval", "create"):
        ap.add_argument("approval_id")
        ap.add_argument("--title")
        ap.add_argument("--bound-entities", help="comma-separated entity IDs covered by this approval")
        ap.add_argument("--bound-baseline", help="baseline ID this approval is bound to")
        ap.add_argument("--conditions", help="CSV of requirement IDs or JSON array of inline conditions [{target, field, op, value, unit?}]")
        ap.add_argument("--supersedes", help="prior approval ID settled/superseded by this replacement permit")
        ap.add_argument("--expires-at", help="ISO-8601 expiry timestamp")
        ap.add_argument("--warn-before-days", type=int)
        ap.add_argument("--authority", help="issuing regulator / authority")
        _add_write_args(ap)
        return cmd_approval_create
    if key == ("approval", "disposition"):
        ap.add_argument("approval_id")
        ap.add_argument("--disposition", required=True, choices=list(VALID_DISPOSITIONS))
        _add_write_args(ap)
        return cmd_approval_disposition
    if key == ("status", "alerts"):
        ap.add_argument("--as-of")
        ap.add_argument("--json", action="store_true", default=True)
        return cmd_status_alerts
    if key == ("change-order", "open"):
        ap.add_argument("co_id")
        ap.add_argument("--title", required=True)
        ap.add_argument("--baseline")
        ap.add_argument("--scope")
        ap.add_argument("--source-diff-ref")
        ap.add_argument("--status", default="potential", choices=["potential", "open"])
        ap.add_argument("--required-parties", help="optional CSV of required approving parties (e.g. contractor,owner)")
        _add_write_args(ap)
        return cmd_change_order_open
    ap.add_argument("co_id")
    ap.add_argument("--party", help="optional approving party label (defaults to token-bound principal party)")
    _add_write_args(ap)
    return cmd_change_order_approve


def build_phase3_subparser(key):
    verb, sub = key
    ap = argparse.ArgumentParser(prog=f"sot.py {verb} {sub}")
    fn = _configure_subparser(ap, key)
    return ap, fn


def register_phase3_subparsers(sp):
    """Register v3 Phase 3 command groups on the main CLI parser so --help and group help list them."""
    groups = {
        "stage": ("v3 lifecycle stage status & gate transitions", [("transition", "transition project/entity lifecycle stage"), ("status", "show current stage, phase mapping, option sets, and as-built deviations")]),
        "option-set": ("v3 concept option-set creation & down-selection", [("create", "create a concept option_set with strict {id, ...} options[]"), ("down-select", "record human down-selection and preserve losing options as rejected_alternative records")]),
        "asset": ("v3 asset continuity: rename, replace, rerate, decommission", [("rename", "history-preserving tag rename on an immutable asset_id"), ("replace", "record physical serial replacement and flag missing replacement certs"), ("rerate", "CR-backed design rerate with suspect propagation and approval re-evaluation"), ("decommission", "record decommissioning disposition (policy-governed per INV-17)")]),
        "finding": ("v3 inspection finding lifecycle: open, submit-fix, accept", [("open", "open an inspection finding with opening evidence"), ("submit-fix", "submit corrective-action fix with one or more evidence artifacts"), ("accept", "independent human reviewer acceptance of submitted fix")]),
        "approval": ("v3 regulator approval creation & disposition", [("create", "register a regulator approval with bound entities/baseline, conditions[], and optional supersedes"), ("disposition", "human disposition (still_covered|amend|resubmit) for a suspect approval")]),
        "change-order": ("v3 post-freeze change orders: open, approve", [("open", "open a potential or draft change order"), ("approve", "human approval authorizing post-freeze engineering edits")]),
        "status": ("v3 store operational & compliance alerts", [("alerts", "list expiry, open findings, unsettled approvals, missing certs, and frozen baselines")]),
    }
    for verb, (ghelp, subs) in groups.items():
        gp = sp.add_parser(verb, help=ghelp)
        gsp = gp.add_subparsers(dest=f"{verb.replace('-', '_')}_cmd", required=True)
        for sub, shelp in subs:
            sub_ap = gsp.add_parser(sub, help=shelp)
            fn = _configure_subparser(sub_ap, (verb, sub))
            sub_ap.set_defaults(fn=fn)
