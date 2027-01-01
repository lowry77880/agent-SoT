"""v3 Phase 4: External model bindings (INV-18), push/pull drift checks, suspect propagation, and deterministic fake simulator."""
import copy; from .perf_cache import lazy_copy as _lazy_copy
import hashlib
import json

from .core import SotError, sha
from .external_systems_v3 import _manifest_external_systems, project_allows_external_deliverable
from .lifecycle_v3 import bump_entity_version, make_initial_entity
from .v3_registry import is_v3_store


def _get_field(ent, field_path):
    """Read a possibly dotted field path from entity['data']."""
    cur = (ent or {}).get("data") or {}
    for part in str(field_path).split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _set_field(ent, field_path, val):
    """Write a possibly dotted field path inside entity['data']."""
    cur = ent.setdefault("data", {})
    parts = str(field_path).split(".")
    for part in parts[:-1]:
        nxt = cur.get(part)
        if not isinstance(nxt, dict):
            nxt = {}
            cur[part] = nxt
        cur = nxt
    cur[parts[-1]] = copy.deepcopy(val)


def _normalize_val(v):
    """Canonical comparable representation for deterministic drift checks."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return round(float(v), 9)
    if isinstance(v, dict) and "value" in v and isinstance(v["value"], (int, float)):
        out = dict(v)
        out["value"] = round(float(v["value"]), 9)
        return out
    return v


def _validate_field_map(fmap, label, allow_empty=False):
    if not isinstance(fmap, dict) or (not allow_empty and not fmap):
        raise SotError(f"[INV-18.invalid_mapping] {label} must be a {'dict' if allow_empty else 'non-empty dict'} of model_key -> {{entity, field}}")
    for k, spec in fmap.items():
        if not isinstance(spec, dict) or not spec.get("entity") or not spec.get("field"):
            raise SotError(
                f"[INV-18.invalid_mapping] {label}['{k}'] must specify non-empty 'entity' and 'field'"
            )


def extract_mapped_inputs(st, input_map, input_set=None, strict=False):
    """Resolve current (or input_set-pinned) store values for every mapped model input.
    When strict=True (e.g. ext-model push), missing entities or null fields are rejected explicitly."""
    ents = (st or {}).get("entities") or {}
    if input_set and input_set != "@head":
        if input_set not in ((st or {}).get("input_sets") or {}):
            raise SotError(f"[INV-18.unknown_input_set] unknown input_set '{input_set}'")
        from .calcs_dag import resolve
        snap = resolve(st, input_set)
        ents = snap.get("entities") or {}
    out = {}
    missing = []
    for mkey, spec in sorted((input_map or {}).items()):
        ent = ents.get(spec["entity"])
        val = _get_field(ent, spec["field"]) if ent is not None else None
        if strict and (ent is None or val is None):
            missing.append(f"{mkey} ({spec['entity']}.{spec['field']})")
        out[mkey] = copy.deepcopy(val)
    if strict and missing:
        scope = f"input_set '{input_set}'" if input_set else "current store"
        raise SotError(
            f"[INV-18.missing_mapped_input] cannot push null mapped input(s) missing from {scope}: {', '.join(missing)}"
        )
    return out


def compute_push_stamp(st, baseline_id=None):
    """Build deterministic (baseline_id, event_seq, state_hash) stamp for an external model push."""
    head_seq = int((st or {}).get("event_count") or len((st or {}).get("events") or []))
    state_hash = sha({
        "entities": {
            eid: {"v": e.get("version"), "d": e.get("data")}
            for eid, e in sorted(((st or {}).get("entities") or {}).items())
        },
        "event_seq": head_seq,
    })
    return {
        "baseline_id": baseline_id or "head",
        "event_seq": head_seq,
        "state_hash": state_hash,
    }


def check_input_drift(expected_inputs, readback_inputs):
    """Compare stamped store inputs against simulator read-back inputs. Returns list of diff dicts."""
    diffs = []
    for k in sorted(set(expected_inputs.keys()) | set(readback_inputs.keys())):
        exp = expected_inputs.get(k)
        got = readback_inputs.get(k)
        if _normalize_val(exp) != _normalize_val(got):
            diffs.append({"input": k, "store_value": exp, "readback_value": got})
    return diffs


def check_external_model_events(base_st, sealed_list, mdoc=None):
    """Commit-gate checks for external_model.registered, external_model.pushed, and external_model.pulled (INV-18)."""
    if not is_v3_store(base_st, mdoc):
        return
    sim_reg = _manifest_external_systems(base_st, mdoc=mdoc)
    sim_ents = _lazy_copy(base_st.get("entities") or {})

    for ev in sealed_list:
        t = ev.get("type")
        p = ev.get("payload") or {}
        sid = ev.get("subject")

        if t == "external_model.registered":
            sys_id = str(p.get("system_id") or "").strip()
            if sys_id not in sim_reg:
                raise SotError(
                    f"[INV-04.undeclared_external_system] external_model '{sid}' references undeclared system '{sys_id}'"
                )
            ok, reason = project_allows_external_deliverable(
                base_st, sim_reg[sys_id], deliverable_class=p.get("deliverable_class"), mdoc=mdoc
            )
            if not ok:
                raise SotError(reason)
            mfile = p.get("model_file")
            if not isinstance(mfile, dict) or not str(mfile.get("sha256") or "").strip():
                raise SotError(
                    f"[INV-18.model_hash_required] external_model.registered '{sid}' requires model_file.sha256"
                )
            _validate_field_map(p.get("input_map"), "input_map")
            _validate_field_map(p.get("output_map"), "output_map", allow_empty=True)
            sim_ents[sid] = make_initial_entity(
                sid, "external_model", p.get("title") or sid, ev.get("status", "Preliminary"),
                {
                    "system_id": sys_id,
                    "model_file": copy.deepcopy(mfile),
                    "input_map": copy.deepcopy(p["input_map"]),
                    "output_map": copy.deepcopy(p["output_map"]),
                    "deliverable_class": p.get("deliverable_class"),
                    "metadata": copy.deepcopy(p.get("metadata") or {}),
                    "suspect": False,
                    "provisional": False,
                    "pushes": {},
                },
                ev,
            )

        elif t == "external_model.pushed":
            ent = sim_ents.get(sid)
            if not ent or ent.get("kind") != "external_model":
                raise SotError(f"[INV-18.unknown_model] unknown external_model '{sid}'")
            stamp = p.get("stamp")
            if not isinstance(stamp, dict) or not stamp.get("state_hash") or stamp.get("event_seq") is None:
                raise SotError(f"[INV-18.stamp_required] external_model.pushed '{sid}' requires stamp (baseline_id, event_seq, state_hash)")
            transport = str(p.get("transport") or "mcp")
            if transport not in ("mcp", "manual_sheet"):
                raise SotError(f"[INV-18.invalid_transport] transport must be 'mcp' or 'manual_sheet', got '{transport}'")
            if not isinstance(p.get("pushed_inputs"), dict):
                raise SotError(f"[INV-18.inputs_required] external_model.pushed '{sid}' requires pushed_inputs dict")
            ent["data"].setdefault("pushes", {})[stamp["state_hash"]] = {
                "stamp": copy.deepcopy(stamp),
                "pushed_inputs": copy.deepcopy(p["pushed_inputs"]),
                "transport": transport,
            }

        elif t == "external_model.pulled":
            ent = sim_ents.get(sid)
            if not ent or ent.get("kind") != "external_model":
                raise SotError(f"[INV-18.unknown_model] unknown external_model '{sid}'")
            d = ent.get("data") or {}
            stamp = p.get("stamp")
            if not isinstance(stamp, dict) or not stamp.get("state_hash"):
                raise SotError(f"[INV-18.stamp_required] external_model.pulled '{sid}' requires input stamp")
            model_sha = str(p.get("model_sha256") or "").strip()
            if not model_sha:
                raise SotError(f"[INV-18.model_hash_required] external_model.pulled '{sid}' requires model_sha256")
            if model_sha != (d.get("model_file") or {}).get("sha256") and not p.get("allow_model_update"):
                raise SotError(
                    f"[INV-18.model_hash_mismatch] pulled model_sha256 '{model_sha}' does not match registered "
                    f"hash '{(d.get('model_file') or {}).get('sha256')}' for '{sid}'"
                )
            readback = p.get("readback_inputs")
            if not isinstance(readback, dict):
                raise SotError(f"[INV-18.readback_required] external_model.pulled '{sid}' requires readback_inputs dict")
            outputs = p.get("outputs")
            if not isinstance(outputs, dict):
                raise SotError(f"[INV-18.outputs_required] external_model.pulled '{sid}' requires outputs dict")
            drift_mode = str(p.get("drift_mode") or "reject")
            if drift_mode not in ("reject", "provisional"):
                raise SotError(f"[INV-18.invalid_drift_mode] drift_mode must be 'reject' or 'provisional', got '{drift_mode}'")

            # Resolve expected inputs at stamp (prefer recorded push for that stamp, else live extraction)
            pushes = d.get("pushes") or {}
            push_rec = pushes.get(stamp["state_hash"])
            if not push_rec:
                raise SotError(
                    f"[INV-18.unknown_push_stamp] stamp '{stamp['state_hash']}' was not pushed for external_model '{sid}'"
                )
            diffs = check_input_drift(push_rec["pushed_inputs"], readback)
            if diffs and drift_mode == "reject":
                names = ", ".join(f"{x['input']} (store={x['store_value']!r} vs readback={x['readback_value']!r})" for x in diffs)
                raise SotError(
                    f"[INV-18.input_drift_detected] read-back inputs drifted from stamped store values on '{sid}': {names}"
                )


def apply_external_model_event(st, ev):
    """Fold external_model.registered / pushed / pulled into state."""
    t = ev.get("type")
    p = ev.get("payload") or {}
    sid = ev.get("subject")
    ents = st.setdefault("entities", {})

    if t == "external_model.registered":
        new_sha = (p.get("model_file") or {}).get("sha256")
        if sid in ents:
            prev = ents[sid].get("data") or {}
            prev_pull = prev.get("last_pull")
            prev_sha = (prev_pull or {}).get("model_sha256") or (prev.get("model_file") or {}).get("sha256")
            hash_changed = bool(prev_pull and prev_sha and new_sha and prev_sha != new_sha)
            prev["system_id"] = p["system_id"]
            prev["model_file"] = copy.deepcopy(p["model_file"])
            prev["input_map"] = copy.deepcopy(p["input_map"])
            prev["output_map"] = copy.deepcopy(p["output_map"])
            prev["deliverable_class"] = p.get("deliverable_class")
            prev["metadata"] = copy.deepcopy(p.get("metadata") or {})
            if hash_changed and not p.get('published_only'):
                prev["suspect"] = True
                prev["suspect_reason"] = f"model file re-registered with new hash ({prev_sha[:12]} -> {new_sha[:12]})"
                for _ok, ospec in (prev.get("output_map") or {}).items():
                    tgt = ents.get(ospec.get("entity"))
                    if tgt and isinstance((tgt.get("data") or {}).get("_model_outputs"), dict):
                        mo = tgt["data"]["_model_outputs"].get(ospec.get("field"))
                        if isinstance(mo, dict) and mo.get("model_id") == sid:
                            mo["suspect"] = True
            bump_entity_version(ents[sid], ev)
        else:
            data = {
                "system_id": p["system_id"],
                "model_file": copy.deepcopy(p["model_file"]),
                "input_map": copy.deepcopy(p["input_map"]),
                "output_map": copy.deepcopy(p["output_map"]),
                "deliverable_class": p.get("deliverable_class"),
                "metadata": copy.deepcopy(p.get("metadata") or {}),
                "suspect": False,
                "suspect_reason": None,
                "provisional": False,
                "drift_detected": False,
                "drift_diffs": [],
                "pushes": {},
                "last_push": None,
                "last_pull": None,
            }
            ents[sid] = make_initial_entity(sid, "external_model", p.get("title") or sid, ev.get("status", "Preliminary"), data, ev)
        return True

    if t == "external_model.pushed":
        ent = ents[sid]
        d = ent.setdefault("data", {})
        rec = {
            "stamp": copy.deepcopy(p["stamp"]),
            "input_set": p.get("input_set"),
            "transport": p.get("transport") or "mcp",
            "pushed_inputs": copy.deepcopy(p["pushed_inputs"]),
            "sheet_sha256": p.get("sheet_sha256"),
            "event_id": ev.get("event_id"),
            "timestamp": ev.get("timestamp"),
        }
        d.setdefault("pushes", {})[p["stamp"]["state_hash"]] = rec
        d["last_push"] = rec
        bump_entity_version(ent, ev)
        return True

    if t == "external_model.pulled":
        ent = ents[sid]
        d = ent.setdefault("data", {})
        push_rec = (d.get("pushes") or {}).get(p["stamp"]["state_hash"], {})
        diffs = check_input_drift(push_rec.get("pushed_inputs") or {}, p.get("readback_inputs") or {})
        is_prov = bool(diffs)
        if p.get("allow_model_update") and p.get("model_sha256"):
            d.setdefault("model_file", {})["sha256"] = p["model_sha256"]
        pull_rec = {
            "stamp": copy.deepcopy(p["stamp"]),
            "model_sha256": p["model_sha256"],
            "readback_inputs": copy.deepcopy(p["readback_inputs"]),
            "outputs": copy.deepcopy(p["outputs"]),
            "drift_detected": is_prov,
            "drift_diffs": diffs,
            "provisional": is_prov,
            "event_id": ev.get("event_id"),
            "timestamp": ev.get("timestamp"),
        }
        d["last_pull"] = pull_rec
        d["drift_detected"] = is_prov
        d["drift_diffs"] = diffs
        d["provisional"] = is_prov
        # Clean pull clears suspect (unless input already drifted or store moved since stamp)
        cur_inputs = extract_mapped_inputs(st, d.get("input_map") or {})
        post_diffs = check_input_drift(cur_inputs, p.get("readback_inputs") or {})
        if post_diffs and not is_prov:
            d["suspect"] = True
            d["suspect_reason"] = "store inputs changed after push stamp"
        else:
            d["suspect"] = False
            d["suspect_reason"] = None
        # Write mapped outputs into store-owned target entities
        for okey, spec in (d.get("output_map") or {}).items():
            if okey not in p["outputs"]:
                continue
            tgt_id = spec["entity"]
            if tgt_id in ents:
                _set_field(ents[tgt_id], spec["field"], p["outputs"][okey])
                td = ents[tgt_id].setdefault("data", {})
                td.setdefault("_model_outputs", {})[spec["field"]] = {
                    "model_id": sid,
                    "event_id": ev.get("event_id"),
                    "provisional": is_prov,
                    "suspect": bool(d["suspect"]),
                }
                if is_prov:
                    td["provisional"] = True
                    td.setdefault("provisional_roots", [])
                    if sid not in td["provisional_roots"]:
                        td["provisional_roots"].append(sid)
                else:
                    roots = [r for r in (td.get("provisional_roots") or []) if r != sid]
                    if roots:
                        td["provisional_roots"] = roots
                    else:
                        td.pop("provisional_roots", None)
                        if not (td.get("import_debt_roots") or []):
                            td["provisional"] = False
                bump_entity_version(ents[tgt_id], ev)
        bump_entity_version(ent, ev)
        return True

    return False


def propagate_external_model_suspect(st, ev):
    """Post-event hook: whenever any mapped store input changes, flip bound external_model results to suspect."""
    t = ev.get("type")
    if t not in ("entity.revised", "asset.rerated", "cad.geometry_updated"):
        return
    subj = ev.get("subject")
    ents = st.get("entities") or {}
    for mid, ment in ents.items():
        if ment.get("kind") != "external_model":
            continue
        md = ment.get("data") or {}
        if not md.get("last_pull"):
            continue
        imap = md.get("input_map") or {}
        touched = [
            f"{spec['entity']}.{spec['field']}"
            for _k, spec in imap.items()
            if spec.get("entity") == subj
        ]
        if not touched:
            continue
        cur_inputs = extract_mapped_inputs(st, imap)
        last_rb = (md.get("last_pull") or {}).get("readback_inputs") or {}
        diffs = check_input_drift(cur_inputs, last_rb)
        if diffs:
            md["suspect"] = True
            md["suspect_reason"] = f"mapped input changed via {t} ({ev.get('event_id')}): {', '.join(d['input'] for d in diffs)}"
            for _ok, ospec in (md.get("output_map") or {}).items():
                tgt = ents.get(ospec.get("entity"))
                if tgt and isinstance((tgt.get("data") or {}).get("_model_outputs"), dict):
                    mo = tgt["data"]["_model_outputs"].get(ospec.get("field"))
                    if isinstance(mo, dict) and mo.get("model_id") == mid:
                        mo["suspect"] = True


class FakeProcessSimulator:
    """Deterministic fake process simulator (e.g. heat-exchanger / separator case) for Phase 4 tests & toy runs."""

    def __init__(self, case_name="hx_case_v1", thermo_package="Peng-Robinson", cp_kj_kg_k=2.4):
        self.case_name = case_name
        self.thermo_package = thermo_package
        self.cp_kj_kg_k = float(cp_kj_kg_k)

    def model_sha256(self):
        spec = json.dumps({
            "case_name": self.case_name,
            "thermo_package": self.thermo_package,
            "cp_kj_kg_k": self.cp_kj_kg_k,
        }, sort_keys=True)
        return hashlib.sha256(spec.encode("utf-8")).hexdigest()

    def run(self, pushed_inputs, override_inputs=None):
        """Execute deterministic duty/pressure calc; optional override_inputs simulates unapproved local file edits (drift)."""
        actual_inputs = copy.deepcopy(pushed_inputs)
        if override_inputs:
            actual_inputs.update(override_inputs)
        flow = float(actual_inputs.get("mass_flow_kg_s", 0.0))
        t_in = float(actual_inputs.get("t_in_c", 0.0))
        t_out = float(actual_inputs.get("t_out_c", 0.0))
        p_in = float(actual_inputs.get("p_in_bar", 0.0))
        duty_kw = round(flow * self.cp_kj_kg_k * (t_out - t_in), 4)
        p_out_bar = round(max(0.0, p_in - 0.35), 4)
        return {
            "model_sha256": self.model_sha256(),
            "readback_inputs": actual_inputs,
            "outputs": {
                "duty_kw": duty_kw,
                "p_out_bar": p_out_bar,
            },
        }
