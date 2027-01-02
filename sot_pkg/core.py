"""Core event-sourced state, hashing, replay, resolution, and delta logic."""
import contextlib
import copy
import datetime as dt
try:
    import fcntl
except ImportError:  # non-POSIX fallback
    fcntl = None
import hashlib
import json
import os
import threading
import re
import zlib
from zoneinfo import ZoneInfo

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def _default_root():
    env = os.environ.get("SOT_ROOT")
    if env:
        return os.path.abspath(env)
    if os.path.isfile(os.path.join(REPO_ROOT, "manifest.json")):
        return REPO_ROOT
    brenham = os.path.join(REPO_ROOT, "fixtures", "brenham-house")
    if os.path.isfile(os.path.join(brenham, "manifest.json")):
        return brenham
    return REPO_ROOT


ROOT = _default_root()
LOG = os.path.join(ROOT, "events", "events.jsonl")


def set_root(path):
    global ROOT, LOG
    new_root = os.path.abspath(path)
    new_log = os.path.join(new_root, "events", "events.jsonl")
    if new_root == ROOT and LOG == new_log:
        return
    ROOT = new_root
    LOG = new_log
    invalidate_state_cache()
STATUSES = ["Preliminary", "Calculated", "Verified"]
DEFAULT_LAYERS = ["regulatory", "policy", "owner", "delivery"]
DEFAULT_FLOOR_LAYERS = {"regulatory", "policy"}
LAYERS = list(DEFAULT_LAYERS)
CODE_LAYERS = set(DEFAULT_FLOOR_LAYERS)
GENERIC_ROLES = ["admin", "contributor", "reviewer", "observer"]
GENERIC_PERMISSIONS = {
    "admin":       {"discover", "read", "propose", "bind-calc", "view", "verify", "promote"},
    "contributor": {"discover", "read", "propose", "bind-calc", "view"},
    "reviewer":    {"discover", "read", "propose", "view", "verify"},
    "approver":    {"discover", "read", "propose", "view", "verify", "promote"},
    "qualifier":   {"discover", "read", "propose", "view", "verify"},
    "observer":    {"discover", "read", "view"},
    "system":      {"discover", "read", "propose", "bind-calc", "view", "verify", "promote"},
}
ROLES = ["architect", "structural_engineer", "energy_modeler", "homeowner",
         "general_contractor", "inspector", "code_official",
         "admin", "contributor", "reviewer", "qualifier", "observer", "system"]
# Domain-neutral core kinds; domain plugins add their own via ENTITY_KINDS (house: wall/opening/space).
ENTITY_KINDS = ["project", "site", "assembly", "material",
                "system", "requirement", "decision", "issue", "document", "change_request", "instrument", "rejected_alternative", "hold_item", "interface_boundary", "missing_input", "equipment", "evidence", "clarification_query", "stakeholder_need", "process_line", "line_spec", "valve", "control_loop", "option_set", "finding", "approval", "change_order", "external_model", "import_debt", "plot_object", "coord_frame", "pipe_route", "reserved_zone", "calculator", "operating_case", "case_set", "deliverable"]
EVENT_TYPES = ["project.defined", "entity.created", "entity.revised", "requirement.defined",
               "input_set.defined", "input_set.promoted", "calc.bound", "calc.run_recorded", "calc.retired",
               "view.defined", "view.updated", "status.changed", "decision.recorded",
               "issue.raised", "issue.resolved", "checkpoint.sealed",
               "baseline.created", "approval.recorded", "suspect.confirmed", "waiver.granted", "waiver.closed", "unit.defined", "calibration.drift_discovered", "policy.updated", "vv.recorded", "principal.revoked", "conflict.resolved", "store.governance_enabled", "reference.recorded", "review.checked", "review.issued_for_review", "review.approved", "review.issued", "review.assumption_dispositioned", "requirement.agreed", "requirement.deleted", "baseline.signed", "fact.merged", "source.diff_recorded", "source.section_dispositioned", "source.uncovered_change_dispositioned", "requirement.clause_moved", "connectivity.linked", "connectivity.unlinked", "layout.updated", "milestone.labeled", "pid.removed", "stage.transitioned", "option_set.down_selected", "asset.renamed", "asset.replaced", "asset.rerated", "asset.decommissioned", "finding.opened", "finding.fix_submitted", "finding.accepted", "approval.dispositioned", "change_order.opened", "change_order.approved", "external_system.registered", "external_model.registered", "external_model.pushed", "external_model.pulled", "cad.geometry_updated", "import_debt.opened", "import_debt.reconciled", "spatial.frame_defined", "spatial.gravity_set", "spatial.equipment_placed", "spatial.nozzle_placed", "spatial.route_defined", "spatial.route_confirmed", "spatial.zone_defined", "spatial.check_recorded", "spatial.migrated", "fact.accepted", "fact.proposal_disposed", "consumer.classified", "view.issued", "governed_reads.migrated", "calculator.registered", "calculator.version_published", "calculator.submitted_for_review", "calculator.qualified", "calculator.deprecated", "calculator.withdrawn", "calculator.adopted", "calculator.adoption_declined", "calculator.adoption_review_opened", "calculator.withdrawal_propagated", "calculator.qualification_evidence_captured", "calculator_qualification.migrated", "cases.migrated", "case.defined", "case.override_updated", "case.activated", "case.retired", "case.reactivated", "case_set.defined", "case_set.updated", "case.not_applicable_declared", "calc.case_run_recorded", "store.test_mode_declared", "store.experimental_enabled", "view.exported_external"]
BUILTIN_RENDERERS = ["agent_brief", "requirements", "status_board",
                     "assumptions", "schedule", "staleness",
                     "traceability", "suspect", "changes", "baselines", "authority", "waivers"]
RENDERERS = list(BUILTIN_RENDERERS)
# Domain-neutral evidence kinds; regulatory kinds (code_citation/statute/ordinance) come from domain plugins.
EVIDENCE_KINDS = [
    "web_source", "document", "drawing",
    "calculation", "event", "statement", "assumption", "standard", "script",
    "entity", "calc_binding", "calc_run", "calc_spec", "binding", "decision", "issue", "note",
    "baseline", "change_request", "approval", "waiver",
]
OPS5 = ["discover", "read", "propose", "bind-calc", "view"]

# Role permissions for the 5-op contract. "verify" governs Verified; "promote" governs default_input_set promotion.
PERMISSIONS = {
    "architect":            {"discover", "read", "propose", "bind-calc", "view", "verify", "promote"},
    "structural_engineer":  {"discover", "read", "propose", "bind-calc", "view", "verify", "promote"},
    "energy_modeler":       {"discover", "read", "propose", "bind-calc", "view"},
    "homeowner":            {"discover", "read", "propose", "view", "promote"},
    "general_contractor":   {"discover", "read", "propose", "bind-calc", "view"},
    "inspector":            {"discover", "read", "propose", "view", "verify"},
    "code_official":        {"discover", "read", "propose", "view", "verify", "promote"},
    "admin":                {"discover", "read", "propose", "bind-calc", "view", "verify", "promote"},
    "qualifier":            {"discover", "read", "propose", "view", "verify"},
    "approver":             {"discover", "read", "propose", "view", "verify", "promote"},
    "contributor":          {"discover", "read", "propose", "bind-calc", "view"},
    "reviewer":             {"discover", "read", "propose", "view", "verify"},
    "observer":             {"discover", "read", "view"},
    "system":               {"discover", "read", "propose", "bind-calc", "view", "verify", "promote"},
}


ISSUE_SEVERITIES = ["info", "warning", "error", "blocker"]
_LEGACY_SEVERITY_MAP = {"low": "info", "medium": "warning", "high": "error", "critical": "blocker"}


class SotError(Exception):
    pass


class SchemaValidationError(SotError):
    def __init__(self, schema_name, violations):
        self.schema_name = schema_name
        self.violations = violations
        first = violations[0] if violations else {}
        path = first.get("path") or ""
        hint = first.get("hint") or first.get("expected") or ""
        detail = f" at {path}: {hint}" if path else ""
        super().__init__(f"{schema_name}: {len(violations)} schema violation(s){detail}")


class HeadConflictError(SotError):
    def __init__(self, expected_head, actual_head, head_event=None):
        self.expected_head = expected_head
        self.actual_head = actual_head
        self.head_event = head_event
        super().__init__(
            f"head conflict: expected {expected_head}, actual {actual_head} (head_event={head_event})"
        )


class SubjectConflictError(SotError):
    def __init__(self, subject, expected_version, actual_version, head_event=None):
        self.subject = subject
        self.expected_version = expected_version
        self.actual_version = actual_version
        self.head_event = head_event
        super().__init__(
            f"subject conflict on '{subject}': expected version {expected_version}, actual version {actual_version} (head_event={head_event})"
        )


class LeaseConflictError(SotError):
    def __init__(self, subject, existing):
        self.subject = subject
        self.existing = dict(existing or {})
        holder = self.existing.get("holder", "unknown")
        exp = self.existing.get("expires_at", "")
        super().__init__(
            f"advisory lease conflict on '{subject}': held by '{holder}' until {exp}"
        )


def subject_version(st, subject):
    """Return monotonic integer version for a subject in state st (0 if not yet created)."""
    if subject in st.get("entities", {}):
        return int(st["entities"][subject].get("version", 1))
    if subject in st.get("bindings", {}):
        return len(st["bindings"][subject].get("history") or [])
    if subject in st.get("issues", {}):
        return len(st["issues"][subject].get("history") or [])
    if subject in st.get("views", {}):
        return len(st["views"][subject].get("history") or [])
    if subject in st.get("input_sets", {}):
        return 1
    return 0


def check_expected_subject_versions(st, expected_subject_versions):
    """Verify fine-grained subject-level optimistic concurrency versions before mutating."""
    if not expected_subject_versions:
        return
    head_event = state_head(st)[0]
    for sid, exp_ver in expected_subject_versions.items():
        if exp_ver is None:
            continue
        exp = int(exp_ver)
        actual = subject_version(st, sid)
        if actual != exp:
            raise SubjectConflictError(sid, exp, actual, head_event=head_event)


def check_expected_head(events, expected_head):
    """Verify optimistic concurrency head hash (exact or >=8-char prefix) before mutating."""
    if not expected_head:
        return
    exp = str(expected_head).strip()
    actual = events[-1]["hash"] if events else None
    head_event = events[-1]["event_id"] if events else None
    if actual is None:
        if exp in ("genesis", "null", "none"):
            return
        raise HeadConflictError(exp, None, None)
    if actual == exp or (len(exp) >= 8 and actual.startswith(exp)):
        return
    raise HeadConflictError(exp, actual, head_event)


# ---------------------------------------------------------------- utilities
def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha(obj):
    return hashlib.sha256(canonical(obj).encode("utf-8")).hexdigest()


def now_iso():
    return os.environ.get("SOT_AS_OF") or dt.datetime.now(ZoneInfo("America/Chicago")).replace(microsecond=0).isoformat()


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


_JSON_WRITER = json.JSONEncoder(indent=2, ensure_ascii=False)

def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(_JSON_WRITER.encode(obj))
        f.write("\n")


def archive_dir(log_path=None):
    lp = log_path or LOG
    return os.path.join(os.path.dirname(lp), "archive")


def archive_segments(log_path=None):
    ad = archive_dir(log_path)
    if not os.path.isdir(ad):
        return []
    segs = [f for f in os.listdir(ad) if f.startswith("segment-") and f.endswith(".jsonl")]
    segs.sort()
    return [os.path.join(ad, f) for f in segs]


def _read_jsonl_file(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise SotError(f"{os.path.basename(path)} line {n}: invalid JSON: {e}")
    return out


def load_events(log_path=None, include_archive=True):
    lp = log_path or LOG
    events = []
    if include_archive:
        for seg_path in archive_segments(lp):
            events.extend(_read_jsonl_file(seg_path))
    if os.path.exists(lp):
        events.extend(_read_jsonl_file(lp))
    return events


@contextlib.contextmanager
def log_write_lock(log_path=None):
    """Acquire an exclusive POSIX advisory flock around event-log mutations."""
    lp = log_path or LOG
    lock_path = os.path.join(os.path.dirname(lp), ".events.lock")
    os.makedirs(os.path.dirname(lock_path), exist_ok=True)
    with open(lock_path, "a+", encoding="utf-8") as lf:
        if fcntl is not None:
            from .error_types import acquire_lock; acquire_lock(lf, lock_path, fcntl)
        try:
            yield
        finally:
            if fcntl is not None:
                fcntl.flock(lf.fileno(), fcntl.LOCK_UN)


def manifest():
    return read_json(os.path.join(ROOT, "manifest.json"))


def default_input_set(st=None):
    if st is not None and st.get("default_input_set"):
        return st["default_input_set"]
    return manifest().get("default_input_set")


def short(h):
    return h[:12] if isinstance(h, str) else str(h)


# ---------------------------------------------------------------- log writing

_ACTOR_ASSURANCE_LOCAL = threading.local()


def get_actor_assurance():
    return getattr(_ACTOR_ASSURANCE_LOCAL, "mode", "self_asserted")


def set_actor_assurance(mode):
    if mode not in ("self_asserted", "token_bound"):
        raise SotError(f"invalid actor_assurance '{mode}'")
    _ACTOR_ASSURANCE_LOCAL.mode = mode


def seal(event, prev):
    event = dict(event)
    if not event.get("timestamp"):
        event["timestamp"] = now_iso()
    event.setdefault("parents", [])
    event.setdefault("evidence", [])
    event.setdefault("payload", {})
    event["actor_assurance"] = get_actor_assurance()
    from .gov_principals import apply_principal_defaults; apply_principal_defaults(event)
    event["seq"] = (prev["seq"] + 1) if prev else 1
    event["event_id"] = f"evt-{event['seq']:04d}"
    event["prev_hash"] = prev["hash"] if prev else None
    event.pop("hash", None)
    event["hash"] = sha(event)
    return event


def _prov_of(ev):
    return {k: ev[k] for k in ("role", "actor", "timestamp", "rationale", "evidence")}


def _eseq(event_id):
    return int(event_id.split("-")[1])


def rfc7396_merge(base, patch):
    """RFC 7396 JSON Merge Patch: recursively merge dicts; null deletes keys; non-dict replaces."""
    if not isinstance(patch, dict):
        return copy.deepcopy(patch)
    out = copy.deepcopy(base) if isinstance(base, dict) else {}
    for k, v in patch.items():
        if v is None:
            out.pop(k, None)
        elif isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = rfc7396_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def apply_event(st, ev):
    """Apply a single event to state dict in-place. Pure and deterministic."""
    t, sid, p = ev.get("type"), ev.get("subject"), ev.get("payload", {})
    if t in ("project.defined", "entity.created", "entity.revised", "requirement.defined",
             "decision.recorded"):
        ents = st["entities"]
        if t == "entity.revised":
            if sid not in ents:
                st["errors"].append(f"{ev['event_id']}: revision of unknown entity {sid}")
                return st
            e = ents[sid]
            ver = e["version"] + 1
            data = copy.deepcopy(e["data"])
            deleted_keys = []
            from .claims import is_candidate_envelope, merge_candidate_into_field
            for k in (p.get("unset") or []):
                if k in data: data.pop(k, None); deleted_keys.append(k)
            for k, v in (p.get("data") or {}).items():
                if v is None:
                    data.pop(k, None)
                    deleted_keys.append(k)
                elif is_candidate_envelope(v):
                    cand_v = copy.deepcopy(v)
                    cand_v["author"] = {"actor": ev.get("actor"), "role": ev.get("role"), "event_id": ev.get("event_id")}
                    data[k] = merge_candidate_into_field(data.get(k), cand_v)
                else:
                    data[k] = copy.deepcopy(v)
            fp = copy.deepcopy(e.get("field_provenance") or {})
            patch_fp = p.get("field_provenance") if isinstance(p.get("field_provenance"), dict) else {}
            for dk in deleted_keys:
                if dk not in patch_fp:
                    fp.pop(dk, None)
            from .provenance import normalize_field_provenance
            if patch_fp:
                norm_pfp, _, _ = normalize_field_provenance(patch_fp)
                for fk, fv in norm_pfp.items():
                    if fv is None:
                        fp.pop(fk, None)
                    else:
                        fp[fk] = copy.deepcopy(fv)
        else:
            if sid in ents:
                st["errors"].append(f"{ev['event_id']}: create of existing entity {sid}")
                return st
            ver = 1
            from .claims import is_candidate_envelope
            data = copy.deepcopy(p.get("data", {}))
            for _ck, _cv in list(data.items()):
                if is_candidate_envelope(_cv):
                    _cv["author"] = {"actor": ev.get("actor"), "role": ev.get("role"), "event_id": ev.get("event_id")}
            raw_fp = p.get("field_provenance") if isinstance(p.get("field_provenance"), dict) else {}
            if raw_fp:
                from .provenance import normalize_field_provenance
                norm_rfp, _, _ = normalize_field_provenance(raw_fp)
                fp = {fk: copy.deepcopy(fv) for fk, fv in norm_rfp.items() if fv is not None}
            else:
                fp = {}
            default_kind = {"project.defined": "project", "requirement.defined": "requirement"}.get(t, "decision")
            e = {"id": sid, "kind": p.get("kind", default_kind), "history": [], "versions": {}}
            ents[sid] = e
        snap = {"version": ver, "status": ev["status"], "data": copy.deepcopy(data),
                "title": p.get("title", e.get("title")), "refs": list(p.get("refs", e.get("refs", []))),
                "tags": list(p.get("tags", e.get("tags", []))), "provenance": copy.deepcopy(_prov_of(ev)),
                "event_id": ev["event_id"]}
        if fp:
            snap["field_provenance"] = fp
        if ev.get("effective_at"):
            snap["effective_at"] = ev["effective_at"]
        if t == "requirement.defined":
            for ly in data.get("layers", []):
                ly.setdefault("event_id", ev["event_id"])
        e["versions"][str(ver)] = snap
        e.update({"version": ver, "status": ev["status"], "data": data, "title": snap["title"],
                  "refs": snap["refs"], "tags": snap["tags"], "provenance": snap["provenance"]})
        if fp:
            e["field_provenance"] = fp
        else:
            e.pop("field_provenance", None)
        if p.get("change_request_ref"):
            snap["change_request_ref"] = p["change_request_ref"]
            st.setdefault("cr_links", {}).setdefault(p["change_request_ref"], []).append(ev["event_id"])
        e["history"].append(ev["event_id"])
        if t == "project.defined":
            st["project"] = sid
        if e.get("kind") == "document": from .missing_inputs import auto_resolve_missing_inputs_for_document; auto_resolve_missing_inputs_for_document(st, sid, e, ev)
    elif t == "input_set.defined":
        if sid in st["input_sets"]:
            st["errors"].append(f"{ev['event_id']}: duplicate input_set.defined for immutable input set '{sid}'")
            return st
        st["input_sets"][sid] = {
            "id": sid, "kind": p.get("kind", "baseline"), "title": p.get("title", sid),
            "description": p.get("description", ""), "extends": p.get("extends"),
            "members": p.get("members", "*"), "overrides": p.get("overrides", {}),
            "status": ev["status"], "provenance": _prov_of(ev), "event_id": ev["event_id"],
            "_pin_seq": ev["seq"]}
    elif t == "input_set.promoted":
        if sid not in st["input_sets"]:
            st["errors"].append(f"{ev['event_id']}: cannot promote unknown input set '{sid}'")
            return st
        if "promote" not in store_permissions().get(ev.get("role"), set()):
            st["errors"].append(f"{ev['event_id']}: role '{ev.get('role')}' is not permitted to promote default_input_set")
            return st
        st["default_input_set"] = sid
        st["default_input_set_event"] = ev["event_id"]
    elif t == "calc.bound":
        prev_b = st["bindings"].get(sid)
        prev_runs = list(prev_b["runs"]) if prev_b else []
        prev_hist = list(prev_b["history"]) if prev_b else []
        new_b = {
            "id": sid, "purpose": p.get("purpose", prev_b["purpose"] if prev_b else ""),
            "input_set": ev.get("input_set") or p.get("input_set"),
            "engine": p.get("engine", {}), "inputs": p.get("inputs", []), "expects": p.get("expects", []),
            "input_set_hash": p.get("input_set_hash"), "input_hash": p.get("input_hash"),
            "run_state": p.get("run_state", "pending_run"), "status": ev["status"],
            "result": p.get("result"), "runs": prev_runs, "provenance": _prov_of(ev),
            "retired": False, "retired_at_event": None, "superseded_by": None,
            "history": prev_hist + [ev["event_id"]]}
        if p.get("input_contracts") is not None:
            new_b["input_contracts"] = copy.deepcopy(p["input_contracts"])
        elif prev_b and prev_b.get("input_contracts") is not None:
            new_b["input_contracts"] = copy.deepcopy(prev_b["input_contracts"])
        if p.get("output_contract") is not None:
            new_b["output_contract"] = copy.deepcopy(p["output_contract"])
        elif prev_b and prev_b.get("output_contract") is not None:
            new_b["output_contract"] = copy.deepcopy(prev_b["output_contract"])
        if new_b["run_state"] == "complete" and new_b["result"] is not None:
            new_b["runs"].append({"event_id": ev["event_id"], "timestamp": ev["timestamp"],
                                  "engine": new_b["engine"], "input_hash": new_b["input_hash"],
                                  "result": new_b["result"], "run_state": new_b["run_state"],
                                  "status": new_b["status"], "provenance": _prov_of(ev)})
        st["bindings"][sid] = new_b
    elif t == "calc.run_recorded":
        b = st["bindings"].get(sid)
        if not b:
            st["errors"].append(f"{ev['event_id']}: run recorded for unknown binding {sid}")
            return st
        b["runs"].append({"event_id": ev["event_id"], "timestamp": ev["timestamp"],
                          "engine": p.get("engine", b["engine"]), "input_hash": p.get("input_hash"),
                          "result": p.get("result"), "run_state": p.get("run_state", "complete"),
                          "status": ev["status"], "provenance": _prov_of(ev)})
        b["run_state"] = p.get("run_state", "complete")
        b["result"] = p.get("result")
        b["input_hash"] = p.get("input_hash", b["input_hash"])
        b["input_set_hash"] = p.get("input_set_hash", b["input_set_hash"])
        b["status"] = ev["status"]
        b["history"].append(ev["event_id"])
    elif t == "calc.retired":
        b = st["bindings"].get(sid)
        if not b:
            st["errors"].append(f"{ev['event_id']}: cannot retire unknown binding {sid}")
            return st
        b["retired"] = True
        b["retired_at_event"] = ev["event_id"]
        b["superseded_by"] = p.get("superseded_by")
        b["provenance"] = _prov_of(ev)
        b["history"].append(ev["event_id"])
    elif t == "view.defined":
        st["views"][sid] = {
            "id": sid, "renderer": p.get("renderer"), "input_set": ev.get("input_set") or p.get("input_set"),
            "select": p.get("select", []), "format": p.get("format", "markdown"),
            "description": p.get("description", ""), "status": ev["status"],
            "provenance": _prov_of(ev), "event_id": ev["event_id"], "history": [ev["event_id"]]}
    elif t == "view.updated":
        v = st["views"].get(sid)
        if not v:
            st["errors"].append(f"{ev['event_id']}: cannot update unknown view {sid}")
            return st
        if p.get("renderer"):
            v["renderer"] = p["renderer"]
        new_is = ev.get("input_set") or p.get("input_set")
        if new_is:
            v["input_set"] = new_is
        if "select" in p:
            v["select"] = p["select"]
        if "format" in p:
            v["format"] = p["format"]
        if "description" in p:
            v["description"] = p["description"]
        v["status"] = ev["status"]
        v["provenance"] = _prov_of(ev)
        v["event_id"] = ev["event_id"]
        v.setdefault("history", []).append(ev["event_id"])
    elif t == "status.changed":
        tgt = _find_any(st, sid)
        if tgt is None:
            st["errors"].append(f"{ev['event_id']}: status change on unknown subject {sid}")
            return st
        tgt["status"] = ev["status"]
        if "versions" in tgt:
            tgt["versions"][str(tgt["version"])]["status"] = ev["status"]
        tgt.setdefault("history", []).append(ev["event_id"])
    elif t == "issue.raised":
        affects = []
        p_data = p.get("data") if isinstance(p.get("data"), dict) else {}
        for src_obj in (p, p_data):
            for key in ("affects", "refs", "affected_entities", "affected_bindings", "about"):
                vals = src_obj.get(key)
                if isinstance(vals, list):
                    for item in vals:
                        if isinstance(item, str) and item and item not in affects:
                            affects.append(item)
        raw_sev = p.get("severity") or p_data.get("severity")
        sev = _LEGACY_SEVERITY_MAP.get(raw_sev, raw_sev) if isinstance(raw_sev, str) else "warning"
        if sev not in ISSUE_SEVERITIES:
            sev = "warning"
        summary = p.get("summary") or p.get("title") or p_data.get("summary") or p_data.get("title") or ""
        st["issues"].append({"id": sid, "input_set": ev.get("input_set"), "status": ev["status"],
                             "state": "open", "severity": sev, "affects": affects,
                             "summary": summary,
                             "provenance": _prov_of(ev), "event_id": ev["event_id"], "resolution": None})
    elif t == "issue.resolved":
        matches = [i for i in st["issues"] if i["id"] == sid]
        if not matches:
            st["errors"].append(f"{ev['event_id']}: cannot resolve unknown issue {sid}")
            return st
        iss = matches[-1]
        iss["state"] = "resolved"
        iss["status"] = ev["status"]
        iss["resolution"] = {
            "event_id": ev["event_id"],
            "resolved_by": p.get("resolved_by"),
            "summary": p.get("summary") or ev.get("rationale", ""),
            "provenance": _prov_of(ev),
        }
    elif t == "checkpoint.sealed":
        st.setdefault("checkpoints", []).append({
            "event_id": ev["event_id"],
            "seq": ev.get("seq"),
            "hash": ev.get("hash"),
            "timestamp": ev.get("timestamp"),
            "sealed_through_event": p.get("sealed_through_event"),
            "sealed_through_seq": p.get("sealed_through_seq"),
            "sealed_through_hash": p.get("sealed_through_hash"),
            "state_hash": p.get("state_hash"),
            "event_count": p.get("event_count"),
            "archive_segment": p.get("archive_segment"),
            "sig_alg": p.get("sig_alg"),
            "key_id": p.get("key_id"),
            "signature": p.get("signature"),
            "signed": bool(p.get("signature")),
            "provenance": _prov_of(ev),
        })
    elif t == "baseline.created":
        st.setdefault("baselines", {})
        if sid in st["baselines"]:
            st["errors"].append(f"{ev['event_id']}: duplicate baseline.created for '{sid}'")
            return st
        st["baselines"][sid] = {
            "id": sid,
            "title": p.get("title", sid),
            "description": p.get("description", ""),
            "input_set": ev.get("input_set") or p.get("input_set"),
            "seq": p.get("seq", ev.get("seq")),
            "event_id": ev["event_id"],
            "state_hash": p.get("state_hash") or compute_state_hash(st),
            "entity_versions": copy.deepcopy(p.get("entity_versions") or {k: v.get("version", 1) for k, v in st["entities"].items()}),
            "change_control": copy.deepcopy(p.get("change_control")),
            "status": ev["status"],
            "provenance": _prov_of(ev),
        }
    elif t == "approval.recorded":
        st.setdefault("approvals", []).append({
            "event_id": ev["event_id"],
            "subject": sid,
            "decision": p.get("decision", "approved"),
            "scope": p.get("scope"),
            "conditions": p.get("conditions"),
            "target_version": p.get("target_version"), "change_request": p.get("change_request") or ev.get("change_request"), "payload_hash": p.get("payload_hash"), "seq": ev.get("seq"),
            "actor": ev.get("actor"), "party": p.get("party") or ev.get("party"), "principal_type": ev.get("principal_type"), "actor_assurance": ev.get("actor_assurance"), "approved_targets": list((st["entities"].get(sid) or {}).get("data", {}).get("affected_targets") or (st["entities"].get(sid) or {}).get("data", {}).get("targets") or []) if (st["entities"].get(sid) or {}).get("kind") == "change_request" else ([sid] if sid in st["entities"] else []),
            "role": ev.get("role"),
            "timestamp": ev.get("timestamp"),
            "rationale": ev.get("rationale"),
            "provenance": _prov_of(ev),
        })
    elif t == "suspect.confirmed":
        fld = p.get("field") or "*"
        src_id = str(p.get("source_id") or "")
        conf_rev = str(p.get("confirmed_revision") or "")
        ckey = f"{sid}|{fld}|{src_id}|{conf_rev}"
        st.setdefault("confirmations", {})[ckey] = {
            "event_id": ev["event_id"],
            "subject": sid,
            "field": None if fld == "*" else fld,
            "source_id": src_id,
            "confirmed_revision": conf_rev,
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "timestamp": ev.get("timestamp"),
            "rationale": ev.get("rationale"),
        }
    elif t == "waiver.granted":
        st.setdefault("waivers", {})
        if sid in st["waivers"]:
            st["errors"].append(f"{ev['event_id']}: duplicate waiver.granted for '{sid}'")
            return st
        st["waivers"][sid] = {
            "id": sid,
            "requirement": p.get("requirement"),
            "targets": copy.deepcopy(p.get("targets") or []),
            "basis": copy.deepcopy(p.get("basis") or {}),
            "conditions": copy.deepcopy(p.get("conditions") or []),
            "text_conditions": copy.deepcopy(p.get("text_conditions") or []),
            "residual_risk": p.get("residual_risk", ""),
            "requested_by": p.get("requested_by"),
            "approval_ref": p.get("approval_ref"),
            "expires_at": p.get("expires_at"),
            "review_by": p.get("review_by"),
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "timestamp": ev.get("timestamp"),
            "rationale": ev.get("rationale"),
            "event_id": ev["event_id"],
            "closed": False,
            "provenance": _prov_of(ev),
        }
    elif t == "waiver.closed":
        st.setdefault("waivers", {})
        w = st["waivers"].get(sid)
        if not w:
            st["errors"].append(f"{ev['event_id']}: waiver.closed for unknown waiver '{sid}'")
            return st
        w["closed"] = True
        w["closed_event_id"] = ev["event_id"]
        w["closed_by"] = ev.get("actor")
        w["closed_role"] = ev.get("role")
        w["closed_at"] = ev.get("timestamp")
        w["fixing_cr"] = p.get("fixing_cr")
        w["close_rationale"] = ev.get("rationale")
        w["close_evidence"] = copy.deepcopy(ev.get("evidence") or [])
    elif t == "unit.defined":
        from .quantities import validate_unit_definition
        u_errs = validate_unit_definition(p)
        if u_errs:
            st["errors"].append(f"{ev['event_id']}: " + "; ".join(u_errs))
            return st
        uname = p["unit"].strip()
        st.setdefault("units", {})[uname] = {
            "unit": uname,
            "dimension": p["dimension"].strip(),
            "si_unit": (p.get("si_unit") or uname).strip(),
            "scale": float(p["scale"]),
            "offset": float(p.get("offset", 0.0)),
            "kind": p.get("kind", "linear"),
            "ref": p.get("ref"),
            "aliases": list(p.get("aliases") or []),
            "event_id": ev["event_id"],
            "provenance": _prov_of(ev),
        }
    elif t == "calibration.drift_discovered":
        inst = p.get("instrument") or sid
        since_s = p.get("out_of_tolerance_since")
        if not inst or not since_s:
            st["errors"].append(f"{ev['event_id']}: calibration.drift_discovered requires instrument and out_of_tolerance_since")
            return st
        st.setdefault("calibration_drifts", []).append({
            "event_id": ev["event_id"],
            "instrument": inst,
            "out_of_tolerance_since": since_s,
            "detected_at": p.get("detected_at") or ev.get("effective_at") or ev.get("timestamp"),
            "drift": p.get("drift"),
            "reason": p.get("reason") or ev.get("rationale"),
            "provenance": _prov_of(ev),
        })
    elif t == "vv.recorded": from .vv import apply_vv_event; apply_vv_event(st, ev)
    elif t == "policy.updated": from .policy import apply_policy_event; apply_policy_event(st, ev); st["governance_enabled"] = bool(st.get("governance_enabled") or ev.get("actor_assurance") == "token_bound")
    elif t == "principal.revoked": from .gov_principals import apply_revocation_event; apply_revocation_event(st, ev); st["governance_enabled"] = bool(st.get("governance_enabled") or ev.get("actor_assurance") == "token_bound")
    elif t == "conflict.resolved": from .gov_conflicts import apply_conflict_resolved_event; apply_conflict_resolved_event(st, ev)
    elif t == "store.governance_enabled": st["governance_enabled"], st["governance_enabled_event"] = True, ev.get("event_id")
    elif t == "reference.recorded": from .missing_inputs import apply_reference_recorded_event; apply_reference_recorded_event(st, ev)
    elif t.startswith("review."): from .review import apply_review_event; apply_review_event(st, ev)
    else:
        from .v3_registry import apply_v3_event
        if not apply_v3_event(st, ev): st["errors"].append(f"{ev.get('event_id')}: unknown event type {t}")
    if t in ("entity.revised", "calc.bound", "calc.run_recorded") and st.get("review_state"): from .review import on_content_event; on_content_event(st, ev)
    from .governed_reads_events import track_event_in_gr_history; (t in ("baseline.created", "entity.created", "entity.revised", "requirement.defined") and __import__("sot_pkg.v3_registry", fromlist=["apply_v3_post_event"]).apply_v3_post_event(st, ev)); track_event_in_gr_history(st, ev); __import__("sot_pkg.calc_qual_events", fromlist=["apply_calc_qual_event"]).apply_calc_qual_event(st, ev); __import__("sot_pkg.cases_events", fromlist=["apply_cases_event"]).apply_cases_event(st, ev); __import__("sot_pkg.test_mode", fromlist=["apply_test_mode_event"]).apply_test_mode_event(st, ev); __import__("sot_pkg.experimental", fromlist=["apply_experimental_event"]).apply_experimental_event(st, ev)
    st["event_count"] = st.get("event_count", 0) + 1
    st["head_event_id"] = ev.get("event_id")
    st["head_hash"] = ev.get("hash")
    st["head_seq"] = ev.get("seq", st["event_count"])
    return st


def replay(events, base_state=None):
    """Fold the event log (or a delta slice onto base_state) into current state. Pure and deterministic."""
    if base_state is None:
        st = {"project": None, "entities": {}, "input_sets": {}, "bindings": {}, "views": {},
              "issues": [], "checkpoints": [], "baselines": {}, "approvals": [], "confirmations": {}, "cr_links": {}, "waivers": {}, "units": {}, "calibration_drifts": [], "references": [],
              "events": list(events), "event_count": 0,
              "head_event_id": None, "head_hash": None, "head_seq": 0, "errors": [],
              "default_input_set": None, "default_input_set_event": None, "governance_enabled": False, "governance_enabled_event": None}
    else:
        st = base_state
        st.setdefault("checkpoints", [])
        st.setdefault("baselines", {})
        st.setdefault("approvals", [])
        st.setdefault("confirmations", {})
        st.setdefault("cr_links", {})
        st.setdefault("waivers", {})
        st.setdefault("units", {})
        st.setdefault("calibration_drifts", []); st.setdefault("references", [])
        if st.get("events") is not None:
            st["events"].extend(events)
    for ev in events:
        apply_event(st, ev)
    return st


def compute_state_hash(st):
    """Deterministic SHA-256 hash of canonical materialized state (independent of events[] or snapshot flags)."""
    if st.get("_retired_bindings_pruned"):
        ensure_full_bindings(st)
    materialized = {
        "project": st.get("project"),
        "default_input_set": st.get("default_input_set"),
        "default_input_set_event": st.get("default_input_set_event"),
        "entities": st.get("entities", {}),
        "input_sets": st.get("input_sets", {}),
        "bindings": st.get("bindings", {}),
        "views": st.get("views", {}),
        "issues": st.get("issues", []),
    }
    for _mk in ("baselines", "approvals", "confirmations", "waivers", "units", "calibration_drifts", "references", "review_state"):
        if st.get(_mk):
            materialized[_mk] = st[_mk]
    return sha(materialized)


def _find_any(st, sid):
    for coll in ("entities", "input_sets", "bindings", "views"):
        if sid in st[coll]:
            return st[coll][sid]
    return None


# ---------------------------------------------------------------- resolution
def _split_path_tokens(dotted):
    """Split a dotted/indexed path like 'a.b[2].c' into tokens ['a', 'b', 2, 'c']."""
    tokens = []
    for seg in str(dotted).split("."):
        if not seg:
            continue
        if "[" in seg and seg.endswith("]"):
            head, rest = seg.split("[", 1)
            if head:
                tokens.append(head)
            for bracket in rest.split("["):
                idx_s = bracket.rstrip("]")
                if idx_s.isdigit() or (idx_s.startswith("-") and idx_s[1:].isdigit()):
                    tokens.append(int(idx_s))
                else:
                    tokens.append(idx_s)
        else:
            tokens.append(seg)
    return tokens


def _set_path(obj, dotted, value):
    tokens = _split_path_tokens(dotted)
    if not tokens:
        return
    cur = obj
    for idx, tok in enumerate(tokens[:-1]):
        nxt = tokens[idx + 1]
        if isinstance(cur, list):
            li = int(tok) if isinstance(tok, str) and tok.isdigit() else tok
            if not isinstance(li, int) or li < 0 or li >= len(cur):
                raise SotError(f"path '{dotted}': list index {tok!r} out of range (len={len(cur)})")
            cur = cur[li]
        else:
            if tok not in cur or cur[tok] is None:
                cur[tok] = [] if isinstance(nxt, int) else {}
            cur = cur[tok]
    last = tokens[-1]
    if isinstance(cur, list):
        li = int(last) if isinstance(last, str) and last.isdigit() else last
        if not isinstance(li, int) or li < 0 or li >= len(cur):
            raise SotError(f"path '{dotted}': list index {last!r} out of range (len={len(cur)})")
        cur[li] = value
    else:
        cur[last] = value


def _get_path(obj, dotted):
    from .claims import is_absent_sentinel, is_candidate_envelope, is_field_with_candidates
    from .stages import is_stage_envelope, split_stage_selector, unwrap_stage_value
    base_path, stage = split_stage_selector(dotted)
    cur = obj
    for tok in _split_path_tokens(base_path):
        if isinstance(cur, dict) and tok in cur:
            cur = cur[tok]
        elif isinstance(cur, list):
            li = int(tok) if isinstance(tok, str) and (tok.isdigit() or (tok.startswith("-") and tok[1:].isdigit())) else tok
            if isinstance(li, int) and -len(cur) <= li < len(cur):
                cur = cur[li]
            else:
                return None
        else:
            return None
    if is_absent_sentinel(cur) or is_candidate_envelope(cur):
        return None
    if is_field_with_candidates(cur) and "governing_value" in cur:
        cur = cur["governing_value"]
    if stage is not None:
        ok, val, _, _ = unwrap_stage_value(cur, stage=stage)
        return val if ok else None
    return cur


def _entity_at(e, ver):
    v = e["versions"][str(ver)]
    out = {"id": e["id"], "kind": e["kind"], "version": v["version"], "title": v["title"],
           "status": v["status"], "data": copy.deepcopy(v["data"]), "refs": v["refs"], "tags": v["tags"],
           "provenance": v["provenance"], "version_event": v["event_id"], "history": list(e["history"])}
    if v.get("field_provenance"):
        out["field_provenance"] = copy.deepcopy(v["field_provenance"])
    return out


def resolve(st, set_id, _stack=()):
    if set_id == "@head": return resolve_head(st)
    if set_id not in st["input_sets"]:
        raise SotError(f"unknown input set '{set_id}'. Known: {', '.join(sorted(st['input_sets'])) or '(none)'}")
    if set_id in _stack:
        raise SotError(f"input set cycle: {' -> '.join(_stack + (set_id,))}")
    s = st["input_sets"][set_id]
    ents = {}
    if s.get("extends"):
        base = resolve(st, s["extends"], _stack + (set_id,))
        ents = {k: copy.deepcopy(v) for k, v in base["entities"].items()}
    members = s["members"]
    if members == "*":
        for eid, e in st["entities"].items():
            if eid in ents:
                continue
            pinned = None
            for v in sorted(e["versions"], key=int):
                if _eseq(e["versions"][v]["event_id"]) <= s["_pin_seq"]:
                    pinned = v
            if pinned:
                ents[eid] = _entity_at(e, pinned)
    elif members:
        for eid, ver in members.items():
            e = st["entities"].get(eid)
            if not e or str(ver) not in e["versions"]:
                raise SotError(f"input set {set_id}: member {eid}@{ver} does not exist")
            ents[eid] = _entity_at(e, ver)
    for eid, patch in (s.get("overrides") or {}).items():
        if eid not in ents:
            raise SotError(f"input set {set_id}: override targets {eid}, not a member")
        for path, val in patch.items():
            _set_path(ents[eid]["data"], path, val)
        ents[eid].setdefault("scenario_overrides", {}).update(patch)
        ents[eid]["scenario_override_set"] = set_id
    reqs = {eid: resolve_requirement(v) for eid, v in sorted(ents.items()) if v["kind"] == "requirement"}
    snap = {"input_set": set_id, "entities": {k: ents[k] for k in sorted(ents)}, "requirements": reqs}
    snap["input_set_hash"] = sha({"input_set": set_id, "entities": {
        k: {"version": v["version"], "data": v["data"]} for k, v in sorted(ents.items())}})
    snap["status_hash"] = sha({k: v["status"] for k, v in sorted(ents.items())})
    return snap


# ---------------------------------------------------------------- layered requirements
def _cmp(direction, a, b):
    """Relation of a relative to b: stricter / weaker / equal / incomparable."""
    if a == b:
        return "equal"
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    if direction in ("min", "max") and num(a) and num(b):
        better = a > b if direction == "min" else a < b
        return "stricter" if better else "weaker"
    if direction in ("min", "max") and isinstance(a, list) and isinstance(b, list):
        sa, sb = set(map(canonical, a)), set(map(canonical, b))
        if sa < sb:
            return "stricter" if direction == "max" else "weaker"
        if sb < sa:
            return "weaker" if direction == "max" else "stricter"
    return "incomparable"


def _manifest_for(root=None):
    try:
        if root is None:
            return manifest()
        mp = os.path.join(os.path.abspath(root), "manifest.json")
        return read_json(mp) if os.path.isfile(mp) else {}
    except Exception:
        return {}


def store_roles(include_system=True, root=None):
    """Single shared lookup for valid roles in this store (delegates to role_registry)."""
    from .role_registry import registered_roles
    return registered_roles(mdoc=_manifest_for(root), include_system=include_system)


def store_permissions(root=None):
    """Single shared lookup for role permissions in this store (manifest + plugins + core defaults)."""
    from .plugins import plugin_role_permissions
    m = _manifest_for(root)
    man_rp = m.get("role_permissions") if isinstance(m.get("role_permissions"), dict) else {}
    plug_rp = {}
    try:
        plug_rp = plugin_role_permissions(root=root)
    except Exception:
        plug_rp = {}
    default_ops = set(GENERIC_PERMISSIONS["observer"])  # least-privilege for undeclared custom roles
    perms = {}
    for r in store_roles(include_system=True, root=root):
        if r in man_rp and isinstance(man_rp[r], (list, tuple, set, frozenset)):
            perms[r] = set(man_rp[r])
        elif r in plug_rp:
            perms[r] = set(plug_rp[r])
        elif r in PERMISSIONS:
            perms[r] = set(PERMISSIONS[r])
        else:
            perms[r] = set(default_ops)
    return perms


def store_layers(root=None):
    """Manifest-declared requirement layer order (low -> high precedence); falls back to domain-neutral defaults."""
    ml = _manifest_for(root).get("requirement_layers")
    return list(ml) if isinstance(ml, list) and ml else list(DEFAULT_LAYERS)


def store_code_layers(root=None):
    """Layers whose values act as non-relaxable floors (manifest 'floor_layers'; domain-neutral default)."""
    fl = _manifest_for(root).get("floor_layers")
    if isinstance(fl, list):
        return set(fl)
    layers = set(store_layers(root=root))
    legacy = {"national_code", "state_local"} & layers
    if legacy:
        return legacy
    return set(DEFAULT_FLOOR_LAYERS)


def requirement_layers():
    """Alias for store_layers()."""
    return store_layers()


def floor_layers():
    """Alias for store_code_layers()."""
    return store_code_layers()


def resolve_requirement(req):
    d = req["data"]
    params = d.get("parameters") or {}
    order = requirement_layers()
    floors = floor_layers()
    layers = sorted(d.get("layers") or [], key=lambda L: order.index(L["layer"]) if L["layer"] in order else 99)
    out = {"requirement": req["id"], "title": req.get("title"), "applies_to": d.get("applies_to", []),
           "layer_order": order, "layers_present": [L["layer"] for L in layers], "parameters": {}, "conflicts": [], "resolved_overrides": []}
    for pname, pdef in params.items():
        if not isinstance(pdef, dict):
            out["parameters"][pname] = {"direction": "nominal", "unit": None, "description": None, "effective": {"value": pdef, "display": str(pdef), "winning_layer": "parameter", "status": req.get("status"), "source": None}, "code_floor": None, "trace": []}
            continue
        direction = pdef.get("direction", "nominal")
        gov, floor, trace = None, None, []
        for L in layers:
            c = L.get("claims", {}).get(pname)
            if c is None:
                continue
            lname = L["layer"]
            ov = L.get("override") or {}
            entry = {"layer": lname, "value": c.get("value"), "display": c.get("display"),
                     "intent": c.get("intent"), "status": L.get("status"),
                     "source": L.get("source"), "event_id": L.get("event_id")}
            if gov is None:
                gov = dict(entry)
                entry["outcome"] = "sets baseline"
            else:
                rel = _cmp(direction, c.get("value"), gov["value"])
                declared = bool(ov.get("declared")) or c.get("intent") == "override"
                below_floor = floor is not None and _cmp(direction, c.get("value"), floor["value"]) == "weaker"
                if rel == "equal":
                    entry["outcome"] = f"confirms {gov['layer']} (no change)"
                elif rel == "stricter":
                    entry["outcome"] = f"tightens: supersedes {gov['layer']}"
                    gov = dict(entry)
                elif lname in floors:
                    entry["outcome"] = f"adopted-code layer sets value; supersedes {gov['layer']}"
                    gov = dict(entry)
                elif declared and below_floor:
                    entry["outcome"] = f"REJECTED: {lname} override weaker than mandatory {floor['layer']} floor"
                    out["conflicts"].append({"parameter": pname, "layer": lname, "reason": entry["outcome"]})
                elif declared and lname == "builder" and ov.get("accepted_by_owner") is False:
                    entry["outcome"] = f"REJECTED BY OWNER: builder override declined; {gov['layer']} governs"
                    out["resolved_overrides"].append({"parameter": pname, "layer": lname, "disposition": "rejected_by_owner",
                                                      "governing_layer": gov["layer"]})
                elif declared and lname == "builder" and ov.get("accepted_by_owner") is not True:
                    entry["outcome"] = (f"NOT APPLIED: builder override {'relaxes' if rel == 'weaker' else 'changes'} "
                                        f"{gov['layer']} without recorded owner acceptance; {gov['layer']} governs")
                    out["conflicts"].append({"parameter": pname, "layer": lname, "reason": entry["outcome"],
                                             "needs": "owner acceptance or revised builder practice"})
                elif declared:
                    entry["outcome"] = f"{lname} override supersedes {gov['layer']}"
                    gov = dict(entry)
                elif rel == "weaker":
                    entry["outcome"] = f"weaker than {gov['layer']} and no override declared; {gov['layer']} governs"
                else:
                    entry["outcome"] = (f"incomparable with {gov['layer']}; {gov['layer']} governs unless an explicit, "
                                        "accepted override is declared")
            if lname in floors and (floor is None or _cmp(direction, c.get("value"), floor["value"]) == "stricter"):
                floor = dict(entry)
            trace.append(entry)
        out["parameters"][pname] = {"direction": direction, "unit": pdef.get("unit"), "description": pdef.get("description"),
            "effective": None if gov is None else {"value": gov["value"], "display": gov.get("display"), "winning_layer": gov["layer"], "status": gov.get("status"), "source": gov.get("source")},
            "code_floor": None if floor is None else {"value": floor["value"], "display": floor.get("display"), "layer": floor["layer"]},
            "trace": trace}
    return out


# ---------------------------------------------------------------- calculation bindings


def resolve_head(st):
    """Resolve every entity in the store at its latest version (regardless of input set)."""
    resolved = {}
    for eid, e in sorted(st["entities"].items()):
        resolved[eid] = _entity_at(e, e["version"])
    reqs = {}
    for eid, e in resolved.items():
        if e["kind"] == "requirement":
            reqs[eid] = resolve_requirement(e)
    data_hash_body = {
        eid: {"version": e["version"], "data": e["data"], "overrides": {}}
        for eid, e in sorted(resolved.items())
    }
    status_hash_body = {eid: e["status"] for eid, e in sorted(resolved.items())}
    return {
        "input_set": "@head",
        "kind": "head",
        "status": "Preliminary",
        "entities": resolved,
        "requirements": reqs,
        "input_set_hash": sha(data_hash_body),
        "status_hash": sha(status_hash_body),
        "provenance": None,
    }


def _status_counts(st):
    counts = {s: 0 for s in STATUSES}
    for coll in ("entities", "input_sets", "bindings", "views"):
        for x in st[coll].values():
            counts[x["status"]] = counts.get(x["status"], 0) + 1
    return counts


def open_issues(st):
    return [i for i in st["issues"] if i.get("state", "open") != "resolved"]


def resolved_issues(st):
    return [i for i in st["issues"] if i.get("state") == "resolved"]



def check_role(role, op):
    perms = store_permissions()
    if role not in perms:
        raise SotError(f"unknown role '{role}'. Known roles: {', '.join(store_roles(include_system=False))}")
    if op not in perms[role]:
        raise SotError(f"role '{role}' is not permitted to '{op}'")


# ---------------------------------------------------------------- projections

def _delta_scalar(v):
    if v is None or isinstance(v, (bool, int, float)):
        return v
    if isinstance(v, str):
        return v if len(v) <= 120 else v[:117] + "..."
    if isinstance(v, list):
        return f"<list:{len(v)}>"
    if isinstance(v, dict):
        return f"<object:{len(v)} keys>"
    return str(v)[:120]


def compute_delta(st, since_id, full_provenance=False):
    from .calcs_dag import binding_state
    events = ensure_events(st)
    if not any(e["event_id"] == since_id for e in events):
        raise SotError(f"unknown event_id '{since_id}' for --since")
    since_seq = _eseq(since_id)
    new_events = [e for e in events if _eseq(e["event_id"]) > since_seq]

    changed_entities = []
    ent_order = []
    ent_last_ev = {}
    ent_first_ver = {}
    new_input_sets = []
    updated_bindings = []
    seen_bind = set()
    retired_bindings = []
    updated_views = []
    opened_issues = []
    resolved_issues_list = []

    for ev in new_events:
        t, sid = ev.get("type"), ev.get("subject")
        if t in ("project.defined", "entity.created", "entity.revised", "requirement.defined", "decision.recorded"):
            if sid in st["entities"]:
                if sid not in ent_last_ev:
                    ent_order.append(sid)
                    # Determine pre-delta version from entity version history
                    e = st["entities"][sid]
                    pre_v = 0
                    for vn, snap in (e.get("versions") or {}).items():
                        if _eseq(snap.get("event_id", "evt-0")) <= since_seq:
                            pre_v = max(pre_v, int(vn))
                    ent_first_ver[sid] = pre_v
                ent_last_ev[sid] = ev
        elif t == "status.changed":
            if sid in st["entities"]:
                if sid not in ent_last_ev:
                    ent_order.append(sid)
                    e = st["entities"][sid]
                    ent_first_ver[sid] = e["version"]
                ent_last_ev[sid] = ev
            elif sid in st["bindings"] and sid not in seen_bind:
                seen_bind.add(sid)
                updated_bindings.append(sid)
        elif t == "input_set.defined":
            if sid not in new_input_sets:
                new_input_sets.append(sid)
        elif t in ("calc.bound", "calc.run_recorded"):
            if sid not in seen_bind:
                seen_bind.add(sid)
                updated_bindings.append(sid)
        elif t == "calc.retired":
            if sid not in retired_bindings:
                retired_bindings.append(sid)
        elif t in ("view.defined", "view.updated"):
            if sid not in updated_views:
                updated_views.append(sid)
        elif t == "issue.raised":
            iss = next((i for i in reversed(st["issues"]) if i["id"] == sid and i["event_id"] == ev["event_id"]), None)
            if iss:
                opened_issues.append({"id": iss["id"], "severity": iss["severity"],
                                      "affects": iss["affects"], "summary": iss["summary"]})
        elif t == "issue.resolved":
            iss = next((i for i in reversed(st["issues"]) if i["id"] == sid), None)
            res = iss["resolution"] if iss and iss.get("resolution") else {}
            resolved_issues_list.append({"id": sid, "resolved_by": res.get("resolved_by"),
                                         "summary": res.get("summary", ev.get("rationale", ""))})

    for sid in ent_order:
        e = st["entities"][sid]
        lev = ent_last_ev[sid]
        pre_v = ent_first_ver.get(sid, 0)
        old_data = (e["versions"].get(str(pre_v)) or {}).get("data") or {} if pre_v > 0 else {}
        new_data = e.get("data") or {}
        changed_fields = {}
        for k in sorted(set(old_data.keys()) | set(new_data.keys())):
            if k not in old_data:
                changed_fields[k] = {"old": None, "new": _delta_scalar(new_data[k])}
            elif k not in new_data:
                changed_fields[k] = {"old": _delta_scalar(old_data[k]), "new": None}
            elif old_data[k] != new_data[k]:
                changed_fields[k] = {"old": _delta_scalar(old_data[k]), "new": _delta_scalar(new_data[k])}
        ce = {
            "id": sid,
            "version": e["version"],
            "status": e["status"],
            "last_event_id": lev.get("event_id"),
            "role": lev.get("role"),
            "actor": lev.get("actor"),
            "rationale": lev.get("rationale"),
            "changed_fields": changed_fields,
        }
        fp = e.get("field_provenance")
        if fp:
            pk = {
                k: v.get("kind")
                for k, v in sorted(fp.items())
                if isinstance(v, dict) and v.get("kind") and (
                    k in changed_fields or v.get("kind") in ("assumed", "conflicted")
                )
            }
            if pk:
                ce["provenance_kinds"] = pk
            if full_provenance:
                ce["field_provenance"] = fp
        changed_entities.append(ce)

    active_updated = [b for b in updated_bindings if b not in retired_bindings]
    stale_bindings = []
    for bid, b in sorted(st["bindings"].items()):
        if b.get("retired"):
            continue
        try:
            bs = binding_state(st, b)
            if bs["freshness"] == "stale":
                stale_bindings.append(bid)
        except SotError:
            stale_bindings.append(bid)

    return {
        "from_event": since_id,
        "head_event": events[-1]["event_id"] if events else None,
        "new_events_count": len(new_events),
        "changed_entities": changed_entities,
        "new_input_sets": new_input_sets,
        "updated_bindings": active_updated,
        "retired_bindings": retired_bindings,
        "updated_views": updated_views,
        "opened_issues": opened_issues,
        "resolved_issues": resolved_issues_list,
        "stale_bindings": stale_bindings,
    }



_EVT_WARN_RE = re.compile(r"^(evt-[0-9]{4,}):")


def filter_warnings_since(st, warnings, since_id):
    if not since_id:
        return list(warnings), []
    if not any(e["event_id"] == since_id for e in ensure_events(st)):
        raise SotError(f"unknown event_id '{since_id}' for --since")
    cutoff = _eseq(since_id)
    active, legacy = [], []
    for w in warnings:
        m = _EVT_WARN_RE.match(w)
        if m and _eseq(m.group(1)) <= cutoff:
            legacy.append(w)
        else:
            active.append(w)
    return active, legacy




def _evidence(items):
    out = []
    for it in items or []:
        kind, _, ref = it.partition(":")
        if not ref:
            kind, ref = "statement", it
        out.append({"kind": kind, "ref": ref})
    return out


# ---------------------------------------------------------------- split modules (re-exported for backward compatibility)
from .snapshots import (  # noqa: E402,F401
    SNAPSHOT_VERSION,
    _STATE_CACHE,
    _prune_retired_binding,
    _read_tail_events,
    _try_incremental_apply,
    cached_state,
    clear_snapshot,
    ensure_events,
    ensure_full_bindings,
    hydrate_binding,
    invalidate_state_cache,
    load_snapshot,
    snapshot_path,
    advance_state_cache,
    check_expected_head_state,
    clone_and_apply,
    clone_state_shallow,
    cow_apply,
    state_cache_stats,
    state_head,
    state_head_prev,
    seal_checkpoint,
    verify_checkpoints,
    write_snapshot,
)
from .leases import (  # noqa: E402,F401
    _load_leases_unlocked,
    _now_dt,
    _parse_iso_dt,
    _prune_expired_leases,
    _save_leases_unlocked,
    acquire_lease,
    enforce_leases,
    lease_conflicts,
    lease_diagnostics,
    leases_path,
    list_leases,
    release_lease,
    respect_leases_enabled,
)
from .bundles import (  # noqa: E402,F401
    _collect_bundle_files,
    _safe_bundle_member_name,
    _sha256_bytes,
    export_bundle,
    import_bundle,
)
