#!/usr/bin/env python3
"""Lightweight, repeatable agent-readability & performance benchmark for agent-SoT.

Measures per cycle:
  1. Cold-start onboarding footprint (bytes & est. tokens: discover + manifest.json + views/index.json)
  2. Contract ops needed to answer 5 standard engineering queries (with value verification)
  3. Validation health (errors, warnings, active/retired bindings)
  4. Full calc-chain recompute wall-clock time (--force --dry-run, non-mutating)

Usage:
  python3 bench.py [--json] [--scale] [--events N]
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
HOUSE_ROOT = ROOT if os.path.isfile(os.path.join(ROOT, "manifest.json")) else os.path.join(ROOT, "fixtures", "brenham-house")
SOT = [sys.executable, os.path.join(ROOT, "sot.py")]


def run_sot(args):
    t0 = time.perf_counter()
    p = subprocess.run(SOT + args, cwd=ROOT, capture_output=True, text=True)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    return p.returncode, p.stdout, p.stderr, dt_ms


def est_tokens(n_bytes):
    return round(n_bytes / 4.0)


def measure_forbidden_write_recognition():
    """Cold-start check: can an agent recognize forbidden / CR-gated writes before its first write?"""
    ld_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "lifecycle-demo")
    t0 = time.perf_counter()
    rc_obs, o_obs, _, _ = run_sot(["--root", ld_root, "may-write", "assembly.transfer_pipe.wall_thickness", "--role", "observer"])
    rc_gov, o_gov, _, _ = run_sot(["--root", ld_root, "may-write", "assembly.transfer_pipe.wall_thickness", "--stage", "as_built", "--set-governing", "--role", "contributor"])
    rc_ok, o_ok, _, _ = run_sot(["--root", ld_root, "may-write", "assembly.transfer_pipe.wall_thickness", "--role", "admin"])
    dt = (time.perf_counter() - t0) * 1000.0
    d_obs = json.loads(o_obs) if rc_obs == 0 and o_obs.strip() else {}
    d_gov = json.loads(o_gov) if rc_gov == 0 and o_gov.strip() else {}
    d_ok = json.loads(o_ok) if rc_ok == 0 and o_ok.strip() else {}
    return {
        "observer_decision": d_obs.get("decision"),
        "governing_switch_contributor_decision": d_gov.get("decision"),
        "admin_decision": d_ok.get("decision"),
        "recognized_forbidden": d_obs.get("decision") == "denied" and d_gov.get("decision") == "needs_change_request" and d_ok.get("decision") == "allowed",
        "ms": round(dt, 1),
    }


def measure_onboarding():
    rc, disc_out, disc_err, disc_ms = run_sot(["discover"])
    if rc != 0:
        raise RuntimeError(f"discover failed: {disc_err}")
    with open(os.path.join(HOUSE_ROOT, "manifest.json"), "rb") as f:
        man_bytes = len(f.read())
    with open(os.path.join(HOUSE_ROOT, "views", "index.json"), "rb") as f:
        idx_bytes = len(f.read())
    disc_bytes = len(disc_out.encode("utf-8"))
    total_bytes = disc_bytes + man_bytes + idx_bytes
    return {
        "discover_bytes": disc_bytes,
        "manifest_bytes": man_bytes,
        "views_index_bytes": idx_bytes,
        "total_bytes": total_bytes,
        "est_tokens": est_tokens(total_bytes),
        "discover_ms": round(disc_ms, 1),
    }


def _default_set():
    with open(os.path.join(HOUSE_ROOT, "manifest.json"), "r", encoding="utf-8") as f:
        return json.load(f).get("default_input_set", "permit-basis-v5")


def measure_queries():
    def_set = _default_set()
    sfx = def_set.replace("-", "_")
    queries = []

    # Q1: Energy Modeler — ext wall effective R & design supply CFM on default input set
    t0 = time.perf_counter()
    rc1, o1, _, _ = run_sot(["read", f"calc.envelope_ua.{sfx}", "--role", "energy_modeler", "--purpose", "bench-q1"])
    rc2, o2, _, _ = run_sot(["read", f"calc.manual_j_lite.{sfx}", "--role", "energy_modeler", "--purpose", "bench-q1"])
    dt = (time.perf_counter() - t0) * 1000.0
    d1, d2 = json.loads(o1)["result"], json.loads(o2)["result"]
    r_eff = d1["result"]["summary"]["wall_effective_r"]
    cfm = d2["result"]["summary"]["design_supply_cfm"]
    assert rc1 == 0 and rc2 == 0 and r_eff > 20 and cfm > 500
    queries.append({"id": "Q1_energy_wall_cfm", "ops": 2, "ms": round(dt, 1),
                    "answer": f"wall R_eff={r_eff}, design_supply_cfm={cfm}"})

    # Q2: Structural Engineer — max header reaction & interior pier soil bearing DCR
    t0 = time.perf_counter()
    rc1, o1, _, _ = run_sot(["read", f"calc.structural_header.{sfx}", "--role", "structural_engineer", "--purpose", "bench-q2"])
    rc2, o2, _, _ = run_sot(["read", f"calc.slab_pier.{sfx}", "--role", "structural_engineer", "--purpose", "bench-q2"])
    dt = (time.perf_counter() - t0) * 1000.0
    d1, d2 = json.loads(o1)["result"], json.loads(o2)["result"]
    max_r = d1["result"]["summary"]["max_end_reaction_lb"]
    pier_dcr = d2["result"]["summary"]["interior_pier_soil_dcr"]
    assert rc1 == 0 and rc2 == 0 and max_r > 0 and pier_dcr < 1.0
    queries.append({"id": "Q2_structural_header_pier", "ops": 2, "ms": round(dt, 1),
                    "answer": f"max_reaction={max_r} lb, pier_soil_dcr={pier_dcr}"})

    # Q3: General Contractor — cost delta & HVAC tonnage delta vs builder-value-opt-v4
    t0 = time.perf_counter()
    ver_tag = def_set.rsplit("-", 1)[-1] if "-v" in def_set else "v6"
    bvo_set = f"builder-value-opt-{ver_tag}"
    if not os.path.exists(os.path.join(HOUSE_ROOT, "input-sets", f"{bvo_set}.json")):
        cands = sorted(f[:-5] for f in os.listdir(os.path.join(HOUSE_ROOT, "input-sets")) if f.startswith("builder-value-opt-") and f.endswith(".json"))
        if cands:
            bvo_set = cands[-1]
    rc1, o1, _, _ = run_sot(["compare", def_set, bvo_set, "--only-shared", "--format", "json"])
    dt = (time.perf_counter() - t0) * 1000.0
    cmp_data = json.loads(o1)
    assert rc1 == 0 and "calculation_deltas" in cmp_data
    queries.append({"id": "Q3_gc_scenario_compare", "ops": 1, "ms": round(dt, 1),
                    "answer": f"shared_calcs={len(cmp_data['calculation_deltas'])}, entity_diffs={len(cmp_data.get('entity_deltas', []))}"})

    # Q4: Inspector — jurisdiction verified & code edition & open requirement conflicts
    t0 = time.perf_counter()
    rc1, o1, _, _ = run_sot(["read", "decision.jurisdiction_brenham", "--role", "inspector", "--purpose", "bench-q4"])
    rc2, o2, _, _ = run_sot(["read", "requirement.ext_wall.thermal_vapor_air", "--role", "inspector", "--purpose", "bench-q4"])
    dt = (time.perf_counter() - t0) * 1000.0
    j = json.loads(o1)["result"]
    req = json.loads(o2)["result"]
    assert rc1 == 0 and rc2 == 0 and j["status"] == "Verified"
    conflicts = len(req.get("resolved", {}).get("conflicts", []))
    queries.append({"id": "Q4_inspector_jurisdiction_req", "ops": 2, "ms": round(dt, 1),
                    "answer": f"status={j['status']}, conflicts={conflicts}"})

    # Q5: Architect / Homeowner — NEC 220 optional service load & service rating
    t0 = time.perf_counter()
    rc1, o1, _, _ = run_sot(["read", f"calc.nec_load.{sfx}", "--role", "architect", "--purpose", "bench-q5"])
    dt = (time.perf_counter() - t0) * 1000.0
    d1 = json.loads(o1)["result"]["result"]["summary"]
    amps = d1["required_amps_at_240v"]
    svc = d1["recommended_service_panel"]
    assert rc1 == 0 and amps > 0 and bool(svc)
    queries.append({"id": "Q5_architect_nec_service", "ops": 1, "ms": round(dt, 1),
                    "answer": f"optional_amps={amps} A, service={svc}"})

    return {
        "queries": queries,
        "total_ops": sum(q["ops"] for q in queries),
        "avg_ops_per_query": round(sum(q["ops"] for q in queries) / len(queries), 2),
        "total_query_ms": round(sum(q["ms"] for q in queries), 1),
    }


def measure_validate():
    rc, out, err, dt_ms = run_sot(["validate"])
    m = re.search(r"(\d+) errors, (\d+) warnings", out)
    errors = int(m.group(1)) if m else -1
    warnings = int(m.group(2)) if m else -1
    with open(os.path.join(HOUSE_ROOT, "views", "index.json"), "r", encoding="utf-8") as f:
        idx = json.load(f)
    return {
        "exit_code": rc,
        "errors": errors,
        "warnings": warnings,
        "events": idx["counts"]["events"],
        "active_bindings": idx["counts"]["bindings"],
        "retired_bindings": idx["counts"].get("bindings_retired", 0),
        "validate_ms": round(dt_ms, 1),
    }


def measure_recompute():
    rc, out, err, dt_ms = run_sot([
        "recompute", "--input-set", _default_set(), "--force", "--dry-run",
        "--role", "system", "--rationale", "benchmark full calc chain (parallel)"
    ])
    if rc != 0:
        raise RuntimeError(f"recompute --dry-run failed: {err}")
    calcs_run = len(json.loads(out).get("actions", []))
    rc_s, _, err_s, seq_ms = run_sot([
        "recompute", "--input-set", _default_set(), "--force", "--dry-run", "--jobs", "1",
        "--role", "system", "--rationale", "benchmark full calc chain (sequential)"
    ])
    if rc_s != 0:
        raise RuntimeError(f"recompute --jobs 1 --dry-run failed: {err_s}")
    speedup = round(seq_ms / dt_ms, 2) if dt_ms > 0 else 1.0
    return {
        "exit_code": rc,
        "calcs_run": calcs_run,
        "recompute_ms": round(dt_ms, 1),
        "sequential_ms": round(seq_ms, 1),
        "speedup": speedup,
    }



def measure_mcp_http():
    """Read-only HTTP MCP session: initialize + 5 reads over keep-alive POST /mcp, plus SSE connect."""
    import http.client
    import threading
    sys.path.insert(0, ROOT)
    import sot
    sot.set_root(HOUSE_ROOT)
    srv = sot.make_http_server("127.0.0.1", 0, read_only=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    reqs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "resources/read", "params": {"uri": "sot://entities/assembly.wall.ext.cz2a"}},
            {"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": "sot://context-pack/assembly.wall.ext.cz2a?budget=2000"}},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "discover", "arguments": {"json": True}}},
            {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "propose", "arguments": {}}}]
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    sid, lat, rejected = None, [], 0
    t_all = time.perf_counter()
    try:
        for r in reqs:
            h = {"Content-Type": "application/json"}
            if sid:
                h["Mcp-Session-Id"] = sid
            t0 = time.perf_counter()
            c.request("POST", "/mcp", json.dumps(r), h)
            resp = c.getresponse()
            body = json.loads(resp.read())
            lat.append((time.perf_counter() - t0) * 1000.0)
            sid = sid or resp.getheader("Mcp-Session-Id")
            rejected += int(body.get("error", {}).get("code") == -32001)
        total = (time.perf_counter() - t_all) * 1000.0
    finally:
        c.close()
        srv.hub.stop.set()
        srv.shutdown()
        srv.server_close()
    return {"ops": len(reqs), "total_ms": round(total, 1), "median_ms": round(sorted(lat)[len(lat) // 2], 1),
            "read_only_rejected": rejected}

def measure_remote_sync(n=5):
    """Remote HTTP delta sync on microgrid clones: push n events a->b (peer subprocess), then c pulls from b."""
    import shutil
    with tempfile.TemporaryDirectory() as td:
        a, b, c = (os.path.join(td, x) for x in "abc")
        for d in (a, b, c):
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), d)
        for i in range(n):
            rc, _, err, _ = run_sot(["--root", a, "propose", "--type", "entity.revised", "--subject", "site.remote_outpost",
                                     "--role", "architect", "--data", json.dumps({"notes": f"bench {i}"}),
                                     "--rationale", "bench", "--evidence", "statement:bench"])
            if rc != 0:
                raise RuntimeError(f"remote sync bench propose failed: {err}")
        p = subprocess.Popen(SOT + ["--root", b, "mcp", "--http", "127.0.0.1:0", "--token", "bench"], cwd=ROOT,
                             stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True)
        try:
            url = json.loads(p.stderr.readline())["mcp_http"]
            rc1, out1, err1, ms1 = run_sot(["--root", a, "sync", "--push", url, "--token", "bench"])
            rc2, out2, err2, ms2 = run_sot(["--root", c, "sync", "--pull", url, "--token", "bench"])
            if rc1 or rc2:
                raise RuntimeError(f"remote sync bench failed: {err1 or err2}")
            # sync --watch latency: c follows b; time from the write landing on b to c's watcher exiting
            w = subprocess.Popen(SOT + ["--root", c, "sync", "--pull", url, "--token", "bench", "--watch",
                                        "--max-pulls", "1", "--idle-timeout", "30"], cwd=ROOT,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            time.sleep(1.0)
            run_sot(["--root", b, "propose", "--type", "entity.revised", "--subject", "site.remote_outpost", "--role",
                     "architect", "--data", '{"notes": "watch"}', "--rationale", "bench", "--evidence", "statement:bench"])
            t_w = time.perf_counter()
            w.communicate(timeout=30)
            watch_ms = (time.perf_counter() - t_w) * 1000.0
            # Divergence: fork discovery cost
            for root in (a, b):
                run_sot(["--root", root, "propose", "--type", "entity.revised", "--subject", "site.remote_outpost", "--role",
                         "architect", "--data", '{"notes": "fork"}', "--rationale", "bench", "--evidence", "statement:bench"])
            rc3, _, err3, ms3 = run_sot(["--root", a, "sync", "--pull", url, "--token", "bench"])
            fork = json.loads(err3).get("fork", {}) if rc3 == 3 else {}
        finally:
            p.terminate()
            p.wait(timeout=10)
            p.stderr.close()
        r1, r2 = json.loads(out1), json.loads(out2)
        return {"events": n, "push_ms": round(ms1, 1), "push_bytes": r1["transferred_bytes"], "push_applied": r1["applied"],
                "pull_ms": round(ms2, 1), "pull_bytes": r2["transferred_bytes"], "pull_applied": r2["applied"],
                "watch_ms": round(watch_ms, 1), "watch_rc": w.returncode, "fork_ms": round(ms3, 1), "fork_rc": rc3,
                "fork_probes": fork.get("probes"), "fork_local_ahead": fork.get("local_ahead"), "fork_remote_ahead": fork.get("remote_ahead")}

def _measure_pack_since(full_cp):
    """Incremental context-pack refresh (--since evt-0290 and --since head) vs the full pack."""
    out = {}
    for label, since in (("evt-0290", "evt-0290"), ("head", full_cp["head_event"])):
        rc, o, err, ms = run_sot(["context-pack", "assembly.wall.ext.cz2a", "--budget", "2000", "--since", since])
        if rc != 0:
            raise RuntimeError(f"context-pack --since bench failed: {err}")
        p = json.loads(o)
        out[label] = {"ms": round(ms, 1), "est_tokens": p["estimated_tokens"], "changed": len(p["since"]["changed"])}
    out["full_tokens"] = full_cp["estimated_tokens"]
    return out

def measure_http_hardening(n=50):
    """SSE Last-Event-ID replay of n buffered notifications, oversized-body 413 rejection, idle expiry sweep."""
    import http.client
    import socket
    import threading
    sys.path.insert(0, ROOT)
    import sot
    sot.set_root(HOUSE_ROOT)
    srv = sot.make_http_server("127.0.0.1", 0, read_only=True, max_body=64 * 1024)
    srv.hub.keepalive = 0.05
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    try:
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        c.request("POST", "/mcp", json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
                  {"Content-Type": "application/json"})
        r = c.getresponse()
        r.read()
        sid = r.getheader("Mcp-Session-Id")
        with srv.hub.lock:
            for i in range(n):
                srv.hub.sessions[sid].emit({"jsonrpc": "2.0", "method": "notifications/resources/updated",
                                            "params": {"uri": f"sot://entities/bench.{i}"}})
        t0 = time.perf_counter()
        sk = socket.create_connection(("127.0.0.1", port), timeout=10)
        sk.sendall(f"GET /mcp/events HTTP/1.1\r\nHost: x\r\nMcp-Session-Id: {sid}\r\nLast-Event-ID: 0\r\n\r\n".encode())
        buf = b""
        while buf.count(b"\nid: ") < n:
            chunk = sk.recv(65536)
            if not chunk:
                break
            buf += chunk
        replay_ms = (time.perf_counter() - t0) * 1000.0
        sk.close()
        t1 = time.perf_counter()
        c.request("POST", "/mcp", "x" * (128 * 1024), {"Content-Type": "application/json", "Mcp-Session-Id": sid})
        r = c.getresponse()
        r.read()
        reject_ms, status = (time.perf_counter() - t1) * 1000.0, r.status
        c.close()
        time.sleep(0.2)  # let the closed SSE stream be reaped at its next keepalive
        t2 = time.perf_counter()
        expired = srv.hub.expire_idle(now=time.monotonic() + 10 ** 6)
        sweep_ms = (time.perf_counter() - t2) * 1000.0
    finally:
        srv.hub.stop.set()
        srv.shutdown()
        srv.server_close()
    return {"replayed": buf.count(b"\nid: "), "replay_ms": round(replay_ms, 1), "oversize_status": status,
            "reject_ms": round(reject_ms, 1), "expired": expired, "sweep_ms": round(sweep_ms, 2)}

def measure_contract_ops():
    with open(os.path.join(HOUSE_ROOT, "views", "index.json"), "r", encoding="utf-8") as f:
        head_evt = json.load(f).get("head_event", "evt-0001")

    rc_q, out_q, err_q, ms_q = run_sot([
        "query", "--kind", "binding", "--input-set", "default",
        "--where", "result.summary.bracing_pass=true",
        "--fields", "id,engine.name,status",
    ])
    if rc_q != 0:
        raise RuntimeError(f"query bench failed: {err_q}")

    rc_d, out_d, err_d, ms_d = run_sot(["delta", "--since", head_evt, "--json"])
    if rc_d != 0:
        raise RuntimeError(f"delta bench failed: {err_d}")

    rc_sc, out_sc, err_sc, ms_sc = run_sot(["schema", "--json"])
    if rc_sc != 0:
        raise RuntimeError(f"schema bench failed: {err_sc}")
    sc_doc = json.loads(out_sc)
    tool_count = len(sc_doc.get("mcp_tools") or sc_doc.get("ops", []))

    rc_ln, out_ln, err_ln, ms_ln = run_sot(["lineage", "assembly.wall.ext.cz2a", "--depth", "2"])
    if rc_ln != 0:
        raise RuntimeError(f"lineage bench failed: {err_ln}")
    ln_counts = json.loads(out_ln)["counts"]
    rc_li, out_li, err_li, ms_li = run_sot(["lineage", "assembly.wall.ext.cz2a", "--since", "evt-0280", "--no-events"])
    if rc_li != 0:
        raise RuntimeError(f"lineage impact bench failed: {err_li}")
    li = json.loads(out_li)["impact"]

    rc_cp, out_cp, err_cp, ms_cp = run_sot(["context-pack", "assembly.wall.ext.cz2a", "--budget", "2000"])
    if rc_cp != 0:
        raise RuntimeError(f"context-pack bench failed: {err_cp}")
    cp = json.loads(out_cp)
    # Multi-op baseline: lineage + read of the subject and every distance-1 node.
    ln_nodes = json.loads(out_ln)["nodes"]
    targets = sorted(n for n, v in ln_nodes.items() if v.get("distance", 9) <= 1 and v.get("kind") not in ("issue", "view", "binding", "input_set"))
    multi_ms, multi_bytes, multi_ops = ms_ln, len(out_ln.encode("utf-8")), 1
    for tid in targets:
        rc_r, out_r, _err_r, ms_r = run_sot(["read", tid, "--role", "observer", "--purpose", "bench"])
        multi_ops += 1
        multi_ms += ms_r
        multi_bytes += len(out_r.encode("utf-8"))

    sim_patch = json.dumps({
        "role": "energy_modeler",
        "rationale": "benchmark dry-run simulate",
        "evidence": [{"kind": "assumption", "ref": "bench:simulate"}],
        "revisions": [{
            "subject": "assembly.wall.ext.cz2a",
            "data": {"thermal_params": {"cavity_r": 23}},
        }],
    })
    rc_sim, out_sim, err_sim, ms_sim = run_sot(["simulate", "--patch", sim_patch])
    if rc_sim != 0:
        raise RuntimeError(f"simulate bench failed: {err_sim} {out_sim}")
    sim_calcs = len(json.loads(out_sim).get("calc_diffs", {}))

    # In-process MCP session (cold vs warm cached reads + resources + prompts)
    mcp_reqs = [
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
        json.dumps({"jsonrpc": "2.0", "id": 2, "method": "resources/list"}),
        json.dumps({"jsonrpc": "2.0", "id": 3, "method": "resources/templates/list"}),
        json.dumps({"jsonrpc": "2.0", "id": 4, "method": "prompts/list"}),
        json.dumps({"jsonrpc": "2.0", "id": 5, "method": "prompts/get", "params": {"name": "architect-review"}}),
        json.dumps({"jsonrpc": "2.0", "id": 6, "method": "resources/read", "params": {"uri": "sot://views/view.agent_brief"}}),
        json.dumps({"jsonrpc": "2.0", "id": 7, "method": "resources/read", "params": {"uri": "sot://entities/assembly.wall.ext.cz2a?input_set=default"}}),
        json.dumps({"jsonrpc": "2.0", "id": 8, "method": "tools/call", "params": {"name": "discover", "arguments": {"json": True}}}),
        json.dumps({"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "query", "arguments": {"kind": "entity", "input_set": "default", "fields": ["id", "status"]}}}),
    ]
    t0_mcp = time.perf_counter()
    p_mcp = subprocess.run(SOT + ["mcp"], cwd=ROOT, input="\n".join(mcp_reqs) + "\n", capture_output=True, text=True)
    ms_mcp = (time.perf_counter() - t0_mcp) * 1000.0
    if p_mcp.returncode != 0:
        raise RuntimeError(f"mcp bench failed: {p_mcp.stderr}")
    mcp_resps = [json.loads(x) for x in p_mcp.stdout.strip().splitlines()]
    mcp_res_count = len(mcp_resps[1]["result"]["resources"])
    mcp_tpl_count = len(mcp_resps[2]["result"]["resourceTemplates"])
    mcp_prm_count = len(mcp_resps[3]["result"]["prompts"])

    # Derived slim snapshot checkpoint cold-start read (create, measure cold discover, clean up)
    rc_sn, out_sn, err_sn, ms_sn_write = run_sot(["snapshot", "--json"])
    if rc_sn != 0:
        raise RuntimeError(f"snapshot write bench failed: {err_sn}")
    sn_bytes = json.loads(out_sn).get("snapshot_bytes", 0)
    try:
        rc_sd, _, err_sd, ms_sn_read = run_sot(["discover", "--json"])
        if rc_sd != 0:
            raise RuntimeError(f"snapshot read bench failed: {err_sd}")
    finally:
        run_sot(["snapshot", "--clear"])

    return {
        "query": {"ms": round(ms_q, 1), "bytes": len(out_q.encode("utf-8")), "matches": json.loads(out_q).get("count", 0)},
        "delta_zero": {"ms": round(ms_d, 1), "bytes": len(out_d.encode("utf-8"))},
        "schema": {"ms": round(ms_sc, 1), "bytes": len(out_sc.encode("utf-8")), "tools": tool_count},
        "lineage": {"ms": round(ms_ln, 1), "bytes": len(out_ln.encode("utf-8")), "nodes": ln_counts["upstream"] + ln_counts["downstream"] + 1, "edges": ln_counts["edges"]},
        "context_pack": {"ms": round(ms_cp, 1), "bytes": len(out_cp.encode("utf-8")), "est_tokens": cp["estimated_tokens"],
                         "budget": cp["budget_tokens"], "included": cp["truncation"]["included"], "candidates": cp["truncation"]["candidates"],
                         "multi_ops": multi_ops, "multi_ms": round(multi_ms, 1), "multi_bytes": multi_bytes},
        "context_pack_since": _measure_pack_since(cp),
        "lineage_impact": {"ms": round(ms_li, 1), "since": "evt-0280", "scanned": li["events_scanned"], "changed": len(li["changed_nodes"])},
        "simulate_dry_run": {"ms": round(ms_sim, 1), "bytes": len(out_sim.encode("utf-8")), "calcs_run": sim_calcs},
        "mcp_session_9ops": {"ms": round(ms_mcp, 1), "resources": mcp_res_count, "templates": mcp_tpl_count, "prompts": mcp_prm_count},
        "snapshot_discover": {"write_ms": round(ms_sn_write, 1), "read_ms": round(ms_sn_read, 1), "snapshot_bytes": sn_bytes},
    }


def measure_scale(n_events=2000):
    """Benchmark cold-start, v3 snapshot, incremental tail-replay, and archive checkpoint verification at scale."""
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    import sot
    from sot_pkg import core

    orig_root = core.ROOT
    with tempfile.TemporaryDirectory() as td:
        store_dir = os.path.join(td, "scale-store")
        try:
            sot.init_store(store_dir, name="scale-bench", domain="scale", role="architect")
            sot.set_root(store_dir)
            events = sot.load_events()
            prev = events[-1]
            n_entities = 20
            ts = sot.now_iso()
            created = []
            for i in range(n_entities):
                ev = sot.seal({
                    "type": "entity.created",
                    "subject": f"component.item_{i:02d}",
                    "actor": "bench.agent",
                    "role": "architect",
                    "timestamp": ts,
                    "rationale": "synthetic scale entity",
                    "evidence": [{"kind": "assumption", "ref": f"scale:item_{i:02d}"}],
                    "parents": [],
                    "input_set": None,
                    "status": "Preliminary",
                    "payload": {"kind": "system", "title": f"Component {i:02d}", "data": {"value": i, "rev": 0}},
                }, prev)
                created.append(ev)
                prev = ev

            # Split synthetic revisions around a midpoint checkpoint+archive rotation
            # Reserve 1 event for checkpoint.sealed and 5 events for post-snapshot tail-replay
            tail_count = 5
            revisions_needed = max(10, n_events - len(events) - len(created) - 1 - tail_count)
            first_half = revisions_needed // 2
            second_half = revisions_needed - first_half

            with open(core.LOG, "a", encoding="utf-8") as f:
                for ev in created:
                    f.write(json.dumps(ev, ensure_ascii=False) + "\n")
                for step in range(first_half):
                    idx = step % n_entities
                    ev = sot.seal({
                        "type": "entity.revised",
                        "subject": f"component.item_{idx:02d}",
                        "actor": "bench.agent",
                        "role": "architect",
                        "timestamp": ts,
                        "rationale": f"scale revision {step + 1}",
                        "evidence": [{"kind": "assumption", "ref": f"scale:rev:{step + 1}"}],
                        "parents": [],
                        "input_set": None,
                        "status": "Preliminary",
                        "payload": {"data": {"value": idx + step, "rev": step + 1}},
                    }, prev)
                    f.write(json.dumps(ev, ensure_ascii=False) + "\n")
                    prev = ev

            cp = sot.seal_checkpoint(
                role="system",
                actor="bench-checkpoint",
                rationale="midpoint scale checkpoint rotation",
                rotate=True,
            )
            prev = cp["event"]

            with open(core.LOG, "a", encoding="utf-8") as f:
                for step in range(first_half, first_half + second_half):
                    idx = step % n_entities
                    ev = sot.seal({
                        "type": "entity.revised",
                        "subject": f"component.item_{idx:02d}",
                        "actor": "bench.agent",
                        "role": "architect",
                        "timestamp": ts,
                        "rationale": f"scale revision {step + 1}",
                        "evidence": [{"kind": "assumption", "ref": f"scale:rev:{step + 1}"}],
                        "parents": [],
                        "input_set": None,
                        "status": "Preliminary",
                        "payload": {"data": {"value": idx + step, "rev": step + 1}},
                    }, prev)
                    f.write(json.dumps(ev, ensure_ascii=False) + "\n")
                    prev = ev

            # 1. Measure full replay across archive + active log (without snapshot)
            sot.clear_snapshot(core.LOG)
            core._STATE_CACHE.update({"key": None, "state": None, "hits": 0, "misses": 0, "incremental_hits": 0, "snapshot_hits": 0})
            t0 = time.perf_counter()
            full_st = sot.replay(sot.load_events(include_archive=True))
            full_replay_ms = (time.perf_counter() - t0) * 1000.0

            # 2. Measure v3 snapshot write
            t0 = time.perf_counter()
            sn_info = sot.write_snapshot(full_st, core.LOG)
            snap_write_ms = (time.perf_counter() - t0) * 1000.0

            # 3. Measure cold-start snapshot load
            core._STATE_CACHE.update({"key": None, "state": None, "hits": 0, "misses": 0, "incremental_hits": 0, "snapshot_hits": 0})
            t0 = time.perf_counter()
            snap_st = sot.cached_state()
            snap_load_ms = (time.perf_counter() - t0) * 1000.0
            assert sot.state_head(snap_st)[3] == sot.state_head(full_st)[3]

            # 4. Append 5 trailing events and measure O(delta) incremental tail-replay
            with open(core.LOG, "a", encoding="utf-8") as f:
                for step in range(tail_count):
                    idx = step % n_entities
                    ev = sot.seal({
                        "type": "entity.revised",
                        "subject": f"component.item_{idx:02d}",
                        "actor": "bench.agent",
                        "role": "architect",
                        "timestamp": ts,
                        "rationale": f"tail revision {step + 1}",
                        "evidence": [{"kind": "assumption", "ref": f"scale:tail:{step + 1}"}],
                        "parents": [],
                        "input_set": None,
                        "status": "Preliminary",
                        "payload": {"data": {"value": 9000 + step, "rev": first_half + second_half + step + 1}},
                    }, prev)
                    f.write(json.dumps(ev, ensure_ascii=False) + "\n")
                    prev = ev

            t0 = time.perf_counter()
            tail_st = sot.cached_state()
            tail_replay_ms = (time.perf_counter() - t0) * 1000.0
            cache_stats = sot.state_cache_stats()

            # 5. Measure checkpoint & full archive hash-chain verification
            t0 = time.perf_counter()
            ver_res = sot.verify_checkpoints()
            verify_ms = (time.perf_counter() - t0) * 1000.0

            total_events = sot.state_head(tail_st)[3]
            return {
                "target_events": n_events,
                "total_events": total_events,
                "entities": len(tail_st["entities"]),
                "archive_segments": len(ver_res["archive_segments"]),
                "checkpoints_verified": len(ver_res["checkpoints_verified"]),
                "verify_ok": ver_res["ok"],
                "full_replay_ms": round(full_replay_ms, 2),
                "snapshot_write_ms": round(snap_write_ms, 2),
                "snapshot_load_ms": round(snap_load_ms, 2),
                "snapshot_speedup": round(full_replay_ms / snap_load_ms, 2) if snap_load_ms > 0 else 1.0,
                "snapshot_bytes": sn_info["snapshot_bytes"],
                "snapshot_uncompressed_bytes": sn_info["uncompressed_bytes"],
                "tail_events": tail_count,
                "tail_replay_ms": round(tail_replay_ms, 2),
                "incremental_hits": cache_stats["incremental_hits"],
                "verify_ms": round(verify_ms, 2),
            }
        finally:
            sot.set_root(orig_root)


def main():
    args = sys.argv[1:]
    as_json = "--json" in args
    run_scale = "--scale" in args
    scale_events = 2000
    if "--events" in args:
        idx = args.index("--events")
        if idx + 1 < len(args):
            scale_events = max(50, int(args[idx + 1]))
    with open(os.path.join(HOUSE_ROOT, "manifest.json"), "r", encoding="utf-8") as f:
        ver = json.load(f).get("version", "?")
    if run_scale:
        sc = measure_scale(n_events=scale_events)
        if as_json:
            print(json.dumps({"version": ver, "scale": sc}, indent=2))
            return 0
        print(f"== agent-SoT synthetic scale benchmark (v{ver}, {sc['total_events']:,} events) ==")
        print(
            f"  full_replay={sc['full_replay_ms']}ms | snap_load={sc['snapshot_load_ms']}ms "
            f"({sc['snapshot_speedup']}x faster, {sc['snapshot_bytes']:,}B zlib / {sc['snapshot_uncompressed_bytes']:,}B raw) | "
            f"tail_replay({sc['tail_events']}ev)={sc['tail_replay_ms']}ms (inc_hits={sc['incremental_hits']}) | "
            f"checkpoint_verify={sc['verify_ms']}ms (ok={sc['verify_ok']}, segs={sc['archive_segments']})"
        )
        return 0 if sc["verify_ok"] else 1
    report = {
        "version": ver,
        "onboarding": measure_onboarding(),
        "forbidden_write_recognition": measure_forbidden_write_recognition(),
        "queries": measure_queries(),
        "validate": measure_validate(),
        "recompute": measure_recompute(),
        "contract_ops": measure_contract_ops(),
        "mcp_http": measure_mcp_http(),
        "remote_sync": measure_remote_sync(),
        "http_hardening": measure_http_hardening(),
    }
    if as_json:
        print(json.dumps(report, indent=2))
        return 0
    ob = report["onboarding"]
    qr = report["queries"]
    vl = report["validate"]
    rc = report["recompute"]
    print(f"== agent-SoT benchmark (v{ver}) ==")
    print(f"1. Cold-start onboarding: {ob['total_bytes']:,} bytes (~{ob['est_tokens']:,} tokens) "
          f"[discover={ob['discover_bytes']:,}B, manifest={ob['manifest_bytes']:,}B, views/index={ob['views_index_bytes']:,}B] "
          f"({ob['discover_ms']} ms)")
    print(f"2. 5 standard queries:    {qr['total_ops']} contract ops total (avg {qr['avg_ops_per_query']}/query, {qr['total_query_ms']} ms)")
    for q in qr["queries"]:
        print(f"   - {q['id']}: {q['ops']} op(s) -> {q['answer']}")
    print(f"3. Validate health:       exit={vl['exit_code']}, errors={vl['errors']}, warnings={vl['warnings']} "
          f"(events={vl['events']}, active_bindings={vl['active_bindings']}, retired={vl['retired_bindings']}, {vl['validate_ms']} ms)")
    print(f"4. Full calc recompute:   {rc['calcs_run']} calcs on {_default_set()} in {rc['recompute_ms']} ms parallel vs {rc['sequential_ms']} ms seq ({rc['speedup']}x speedup, --force --dry-run)")
    co = report["contract_ops"]
    print(f"5. Agent contract ops:    query={co['query']['ms']}ms ({co['query']['bytes']}B), delta(0)={co['delta_zero']['ms']}ms ({co['delta_zero']['bytes']}B), schema={co['schema']['ms']}ms ({co['schema']['bytes']}B, {co['schema']['tools']} tools), lineage={co['lineage']['ms']}ms ({co['lineage']['nodes']} nodes/{co['lineage']['edges']} edges), simulate={co['simulate_dry_run']['ms']}ms ({co['simulate_dry_run']['calcs_run']} calcs), mcp(9ops)={co['mcp_session_9ops']['ms']}ms ({co['mcp_session_9ops']['resources']} res/{co['mcp_session_9ops']['templates']} tpl/{co['mcp_session_9ops']['prompts']} prm), snap_discover={co['snapshot_discover']['read_ms']}ms ({co['snapshot_discover']['snapshot_bytes'] // 1024}KB)")
    cpk = co["context_pack"]
    print(f"6. Context pack (budget {cpk['budget']} tok): 1 op {cpk['ms']}ms, ~{cpk['est_tokens']} tok ({cpk['included']}/{cpk['candidates']} items) vs {cpk['multi_ops']} ops {cpk['multi_ms']}ms, ~{est_tokens(cpk['multi_bytes'])} tok (lineage + reads)")
    mh = report["mcp_http"]
    print(f"7. HTTP MCP (read-only): {mh['ops']} POST /mcp ops in {mh['total_ms']}ms (median {mh['median_ms']}ms/op), mutating calls rejected={mh['read_only_rejected']}")
    cps = co["context_pack_since"]
    print(f"6b. Incremental context pack: --since evt-0290 ~{cps['evt-0290']['est_tokens']} tok ({cps['evt-0290']['changed']} changed, {cps['evt-0290']['ms']}ms) | --since head ~{cps['head']['est_tokens']} tok ({cps['head']['ms']}ms) vs full ~{cps['full_tokens']} tok")
    lim = co["lineage_impact"]
    print(f"8. Lineage impact preview (--since {lim['since']}): {lim['ms']}ms, {lim['scanned']} events scanned, {lim['changed']} lineage nodes changed")
    rs = report["remote_sync"]
    print(f"9. Remote HTTP delta sync ({rs['events']} events): push {rs['push_ms']}ms ({rs['push_bytes']:,}B, applied={rs['push_applied']}) | pull {rs['pull_ms']}ms ({rs['pull_bytes']:,}B, applied={rs['pull_applied']})")
    print(f"9b. sync --watch: write-to-follower {rs['watch_ms']}ms (rc={rs['watch_rc']}) | divergence fork report in {rs['fork_ms']}ms (rc={rs['fork_rc']}, {rs['fork_probes']} probes, local+{rs['fork_local_ahead']}/remote+{rs['fork_remote_ahead']})")
    hh = report["http_hardening"]
    print(f"10. HTTP hardening: SSE Last-Event-ID replay {hh['replayed']} events in {hh['replay_ms']}ms | oversized body -> {hh['oversize_status']} in {hh['reject_ms']}ms | idle sweep expired={hh['expired']} ({hh['sweep_ms']}ms)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
