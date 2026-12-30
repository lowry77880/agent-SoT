"""MCP resources, resource templates, subscription notifications, and prompts.

Split out of sot_pkg/mcp_server.py in Cycle 36; re-exported by sot_pkg.mcp_server and sot.py.
"""
import json
import os
import urllib.parse

from . import core
from .core import (
    _get_path,
    archive_dir,
    cached_state,
    default_input_set,
    ensure_events,
    hydrate_binding,
    list_leases,
    manifest,
    open_issues,
    read_json,
    resolve,
    resolve_requirement,
    state_head,
    verify_checkpoints,
)
from .views import build_index, render

__all__ = [
    "_CORE_PROMPTS",
    "_list_mcp_resources",
    "_read_mcp_resource",
    "_list_mcp_resource_templates",
    "_lineage_touched",
    "_resource_updated_notifications",
    "_list_mcp_prompts",
    "_prompt_ctx",
    "_get_mcp_prompt",
]


def _list_mcp_resources():
    st = cached_state()
    resources = [
        {
            "uri": "sot://manifest",
            "name": "Store Manifest",
            "description": "Store manifest, agent contract, roles, schemas, and declared domain plugins.",
            "mimeType": "application/json",
        },
        {
            "uri": "sot://index",
            "name": "Live Store Index",
            "description": "Materialized live index (head hash, counts, active entities, input sets, bindings, views, open issues).",
            "mimeType": "application/json",
        },
        {
            "uri": "sot://checkpoints",
            "name": "Checkpoints & Archive Manifest",
            "description": "Sealed checkpoint anchors, archive segments, and live hash-chain verification summary.",
            "mimeType": "application/json",
        },
        {
            "uri": "sot://leases",
            "name": "Advisory Subject Leases",
            "description": "Active non-blocking multi-agent advisory subject claims with TTL (.leases.json).",
            "mimeType": "application/json",
        },
    ]
    for vid, v in sorted(st["views"].items()):
        fmt = v.get("format", "markdown")
        resources.append({
            "uri": f"sot://views/{vid}",
            "name": vid,
            "description": f"Live projection ({v['renderer']}, input_set={v['input_set']}).",
            "mimeType": "application/json" if fmt == "json" else "text/markdown",
        })
    return resources


def _read_mcp_resource(uri):
    if not isinstance(uri, str) or not uri.startswith("sot://"):
        return None, f"Unknown resource URI: {uri}"
    parsed = urllib.parse.urlparse(uri)
    host = parsed.netloc
    path = parsed.path.lstrip("/")
    qs = urllib.parse.parse_qs(parsed.query)
    role = (qs.get("role") or [None])[0]
    def _scoped_st():
        from .acl import cached_scoped_state
        return cached_scoped_state(role=role)

    if host == "manifest" and not path:
        text = json.dumps(manifest(), indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "index" and not path:
        idx_path = os.path.join(core.ROOT, "views", "index.json")
        if os.path.isfile(idx_path):
            idx = read_json(idx_path)
        else:
            from .calcs_dag import binding_state
            st = cached_state()
            idx = build_index(st, [binding_state(st, b) for b in st["bindings"].values()])
        text = json.dumps(idx, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "checkpoints" and not path:
        st = cached_state()
        head_evt, head_hash, _, ev_count = state_head(st)
        ver = verify_checkpoints()
        arch_man_path = os.path.join(archive_dir(core.LOG), "manifest.json")
        arch_man = read_json(arch_man_path) if os.path.isfile(arch_man_path) else None
        payload = {
            "head_event": head_evt,
            "log_head": head_hash,
            "event_count": ev_count,
            "verification": ver,
            "archive_manifest": arch_man,
        }
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "lineage" and path:
        from .lineage import lineage
        try:
            g = lineage(urllib.parse.unquote(path), depth=int((qs.get("depth") or [2])[0]),
                        direction=(qs.get("direction") or ["both"])[0], include_events=False,
                        since=(qs.get("since") or [None])[0])
        except (core.SotError, ValueError) as e:
            return None, str(e)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(g, ensure_ascii=False)}]}, None

    if host == "context-pack" and path:
        from .context import context_pack
        try:
            pack = context_pack(urllib.parse.unquote(path), budget=int((qs.get("budget") or [2000])[0]),
                                depth=int((qs.get("depth") or [2])[0]), since=(qs.get("since") or [None])[0], role=role)
        except (core.SotError, ValueError) as e:
            return None, str(e)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(pack, ensure_ascii=False)}]}, None

    if host == "delta" and not path:
        from .sync import export_delta
        since = (qs.get("since") or [None])[0]
        try:
            delta = export_delta(since=since)
        except core.SotError as e:
            return None, str(e)
        if (qs.get("meta") or ["0"])[0] in ("1", "true"):
            delta = {k: v for k, v in delta.items() if k != "events"}  # cheap probe (fork discovery / head check)
        text = json.dumps(delta, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "leases" and not path:
        leases, pruned = list_leases()
        payload = {"count": len(leases), "expired_pruned": pruned, "leases": leases}
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "leases" and path:
        subj = urllib.parse.unquote(path)
        leases, _ = list_leases(subject=subj)
        payload = {"subject": subj, "held": bool(leases), "lease": leases[0] if leases else None}
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "views" and path:
        st = _scoped_st()
        fmt = (qs.get("format") or [None])[0]
        set_id = (qs.get("input_set") or [None])[0]
        full = ((qs.get("full") or ["false"])[0].lower() in ("1", "true", "yes"))
        try:
            text = render(st, path, set_id=set_id, fmt=fmt, full=full)
        except Exception as e:
            return None, str(e)
        eff_fmt = fmt or (st["views"].get(path) or {}).get("format", "markdown")
        mime = "application/json" if eff_fmt == "json" else "text/markdown"
        return {"contents": [{"uri": uri, "mimeType": mime, "text": text}]}, None

    if host == "entities" and path:
        st = _scoped_st()
        if role:
            from .acl import assert_subject_readable
            try:
                assert_subject_readable(st, path, role=role)
            except core.SotError as e:
                return None, str(e)
        set_id = (qs.get("input_set") or [None])[0]
        ver = (qs.get("version") or [None])[0]
        field = (qs.get("field") or [None])[0]
        if set_id:
            eff_set = default_input_set(st) if set_id == "default" else set_id
            try:
                snap = resolve(st, eff_set)
            except Exception as e:
                return None, str(e)
            ent = snap["entities"].get(path)
            if ent is None:
                return None, f"Entity '{path}' not found in input set '{eff_set}'"
            payload = dict(ent)
            payload["_input_set"] = eff_set
        else:
            ent = st["entities"].get(path)
            if ent is None:
                return None, f"Unknown entity: {path}"
            if ver is not None:
                vs = ent.get("versions", {}).get(str(ver))
                if vs is None:
                    return None, f"Entity '{path}' has no version {ver}"
                payload = dict(vs)
                payload["id"] = path
                payload["kind"] = ent["kind"]
            else:
                payload = {k: v for k, v in ent.items() if k != "versions"}
                payload["available_versions"] = sorted((int(k) for k in ent.get("versions", {})), reverse=False)
        if field:
            val = _get_path(payload, field)
            if val is None:
                val = _get_path(payload.get("data", {}), field)
            if val is None:
                return None, f"Field '{field}' not found on entity '{path}'"
            payload = {"id": path, "field": field, "value": val}
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "bindings" and path:
        from .calcs_dag import binding_state
        st = _scoped_st()
        b = hydrate_binding(st, path)
        if b is None:
            return None, f"Unknown binding: {path}"
        bs = binding_state(st, b)
        payload = {"binding": b, "state": bs}
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "requirements" and path:
        st = _scoped_st()
        set_id = (qs.get("input_set") or [None])[0]
        if set_id:
            eff_set = default_input_set(st) if set_id == "default" else set_id
            try:
                snap = resolve(st, eff_set)
            except Exception as e:
                return None, str(e)
            ent = snap["entities"].get(path)
        else:
            ent = st["entities"].get(path)
        if ent is None or ent.get("kind") != "requirement":
            return None, f"Unknown requirement: {path}"
        payload = {
            "id": path,
            "title": ent.get("title"),
            "status": ent.get("status"),
            "version": ent.get("version"),
            "data": ent.get("data", {}),
            "effective": resolve_requirement(ent),
        }
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "input-sets" and path:
        st = cached_state()
        eff_set = default_input_set(st) if path == "default" else path
        iset = st["input_sets"].get(eff_set)
        if iset is None:
            return None, f"Unknown input set: {path}"
        snap = resolve(st, eff_set)
        payload = {
            "input_set": {k: v for k, v in iset.items() if not k.startswith("_")},
            "input_set_hash": snap["input_set_hash"],
            "entity_count": len(snap["entities"]),
            "entities": {eid: {"kind": e["kind"], "version": e["version"], "status": e["status"]}
                         for eid, e in sorted(snap["entities"].items())},
        }
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    return None, f"Unknown resource URI: {uri}"


def _list_mcp_resource_templates():
    return [
        {
            "uriTemplate": "sot://entities/{id}",
            "name": "Entity Record",
            "description": "Read any entity by ID; supports ?input_set=<set>&version=<n>&field=<dotted.path>.",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://bindings/{id}",
            "name": "Calculation Binding",
            "description": "Read any calculation binding with live freshness, input_hash, and dependency state.",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://requirements/{id}",
            "name": "Layered Requirement",
            "description": "Read a requirement entity plus its effective layered resolution (?input_set=<set>).",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://input-sets/{id}",
            "name": "Input Set Snapshot",
            "description": "Read an input set definition (or 'default') with its resolved hash and entity versions.",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://leases/{subject}",
            "name": "Subject Lease",
            "description": "Read the active advisory lease (holder, role, expiry, remaining_seconds) for one subject; held=false if free.",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://lineage/{subject}{?depth,direction,since}",
            "name": "Live Provenance Lineage",
            "description": "Upstream/downstream lineage graph for a subject; ?since=<evt> adds an impact preview. Subscribers are notified when any node in the graph changes.",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://context-pack/{subject}{?budget,depth,since}",
            "name": "Token-Budgeted Context Pack",
            "description": "One-op deterministic pack of the provenance-linked subgraph (subject, leases, open issues, entities/bindings/input sets, events) within ?budget=<tokens>; carries truncation metadata + head_event/log_head; ?since=<evt> packs only changed items.",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://delta{?since,meta}",
            "name": "Verified Delta (pull sync)",
            "description": "Self-verifying hash-chained event slice after ?since=<evt|hash|last-checkpoint> (spans rotated archives); feed to import-delta.",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://views/{id}",
            "name": "Live View Projection",
            "description": "Render any view by ID; supports ?format=json|markdown&input_set=<set>&full=true.",
            "mimeType": "text/markdown",
        },
    ]


def _lineage_touched(st, subject, qs, changed_subjects):
    """True if any node of subject's lineage graph (at the subscribed depth/direction) changed."""
    from .lineage import lineage
    if subject in changed_subjects:
        return True
    try:
        g = lineage(subject, depth=int((qs.get("depth") or [2])[0]), direction=(qs.get("direction") or ["both"])[0],
                    include_events=False, st=st)
    except (core.SotError, ValueError):
        return True  # subject vanished or bad params: let the subscriber re-read and see the error
    return bool(changed_subjects & set(g["nodes"]))


def _resource_updated_notifications(subscriptions, prev_count, new_st):
    """Compute sorted MCP notifications/resources/updated payloads for subscribed URIs affected by new events."""
    if not subscriptions:
        return []
    evs = ensure_events(new_st)
    new_events = evs[prev_count:] if prev_count < len(evs) else []
    if not new_events:
        return []
    changed_subjects = {ev.get("subject") for ev in new_events if ev.get("subject")}
    changed_types = {ev.get("type") for ev in new_events}
    has_promoted = "input_set.promoted" in changed_types
    has_entity_change = bool(changed_types & {
        "project.defined", "entity.created", "entity.revised",
        "requirement.defined", "decision.recorded", "status.changed",
    })
    notifs = []
    for uri in sorted(subscriptions):
        parsed = urllib.parse.urlparse(uri)
        if parsed.scheme != "sot":
            continue
        host = parsed.netloc
        path = parsed.path.lstrip("/")
        qs = urllib.parse.parse_qs(parsed.query)
        impacted = False
        if host in ("index", "views"):
            impacted = True
        elif host == "manifest":
            impacted = has_promoted
        elif host == "checkpoints":
            impacted = "checkpoint.sealed" in changed_types
        elif host == "entities" and path:
            set_q = (qs.get("input_set") or [None])[0]
            impacted = (path in changed_subjects) or (set_q in changed_subjects) or (set_q == "default" and has_promoted)
        elif host == "requirements" and path:
            set_q = (qs.get("input_set") or [None])[0]
            impacted = (path in changed_subjects) or (set_q in changed_subjects) or (set_q == "default" and has_promoted)
        elif host == "bindings" and path:
            impacted = (path in changed_subjects) or has_entity_change
        elif host == "input-sets" and path:
            impacted = (path in changed_subjects) or (path == "default" and (has_promoted or has_entity_change))
        elif host == "delta" and not path:
            impacted = True  # any appended event extends the delta (drives sync --watch)
        elif host in ("lineage", "context-pack") and path:
            impacted = _lineage_touched(new_st, urllib.parse.unquote(path), qs, changed_subjects)
        if impacted:
            notifs.append({
                "jsonrpc": "2.0",
                "method": "notifications/resources/updated",
                "params": {"uri": uri},
            })
    return notifs




_CORE_PROMPTS = [
    {
        "name": "role-review",
        "description": "Domain-neutral, role-scoped review workflow grounded in live store state, active input set, and open issues.",
        "arguments": [
            {"name": "role", "description": "Acting role (default: first manifest role)", "required": False},
            {"name": "input_set", "description": "Target input set id (default: store default_input_set)", "required": False},
            {"name": "since_event", "description": "Optional event_id for an incremental delta review", "required": False},
        ],
    },
]


def _list_mcp_prompts():
    """Core (domain-neutral) prompts plus prompts contributed by manifest-declared domain plugins."""
    from .plugins import plugin_prompts
    out = [dict(p) for p in _CORE_PROMPTS]
    for p in plugin_prompts():
        out.append({"name": p["name"], "description": p.get("description", ""), "arguments": list(p.get("arguments") or [])})
    return out


def _prompt_ctx():
    st = cached_state()
    m = manifest()
    head_evt, head_hash, _, ev_count = state_head(st)
    return {
        "st": st, "manifest": m, "title": m.get("title") or m.get("name") or "sot-store",
        "default_input_set": default_input_set(st), "head_event": head_evt, "log_head": head_hash,
        "event_count": ev_count, "open_issues": open_issues(st),
        "preliminary": sorted(eid for eid, e in st["entities"].items() if e.get("status") == "Preliminary"),
    }


def _get_mcp_prompt(name, arguments=None):
    from .plugins import plugin_prompts
    args = arguments if isinstance(arguments, dict) else {}
    ctx = _prompt_ctx()
    if name == "role-review":
        roles = ctx["manifest"].get("roles") or ["reviewer"]
        role = args.get("role") or roles[0]
        target_set = args.get("input_set") or ctx["default_input_set"] or "default"
        since_evt = args.get("since_event")
        hh = (ctx["log_head"] or "")[:12]
        step1 = (f"1. Call `delta` with `since={since_evt}` to see what changed since your last review.\n" if since_evt else
                 f"1. Read `sot://views/view.agent_brief?input_set={target_set}` and `sot://input-sets/{target_set}`.\n")
        text = (
            f"You are acting as `{role}` reviewing **{ctx['title']}** (head: `{ctx['head_event']}`, {ctx['event_count']} events, input_set: `{target_set}`).\n\n"
            f"Live store snapshot:\n- Open issues: {len(ctx['open_issues'])}\n"
            f"- Preliminary entities ({len(ctx['preliminary'])}): {', '.join(ctx['preliminary'][:10]) or 'none'}\n\n"
            f"Workflow:\n{step1}"
            f"2. Run `check_stale` (`active_only=true`) and `query` `kind=binding` on `{target_set}` to confirm calculations are fresh.\n"
            f"3. Test changes with `simulate` (dry run) before proposing; commit with `expected_head={hh}`."
        )
        return {"description": "Role-scoped review workflow grounded in current store state.",
                "messages": [{"role": "user", "content": {"type": "text", "text": text}}]}, None
    for p in plugin_prompts():
        if p["name"] == name:
            return p["render"](ctx, args), None
    return None, f"Unknown prompt: {name}"
