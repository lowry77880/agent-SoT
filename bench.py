#!/usr/bin/env python3
"""Lightweight, repeatable agent-readability & performance benchmark for house-sot.

Measures per cycle:
  1. Cold-start onboarding footprint (bytes & est. tokens: discover + manifest.json + views/index.json)
  2. Contract ops needed to answer 5 standard engineering queries (with value verification)
  3. Validation health (errors, warnings, active/retired bindings)
  4. Full calc-chain recompute wall-clock time (--force --dry-run, non-mutating)

Usage:
  python3 bench.py [--json]
"""
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
SOT = [sys.executable, os.path.join(ROOT, "sot.py")]


def run_sot(args):
    t0 = time.perf_counter()
    p = subprocess.run(SOT + args, cwd=ROOT, capture_output=True, text=True)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    return p.returncode, p.stdout, p.stderr, dt_ms


def est_tokens(n_bytes):
    return round(n_bytes / 4.0)


def measure_onboarding():
    rc, disc_out, disc_err, disc_ms = run_sot(["discover"])
    if rc != 0:
        raise RuntimeError(f"discover failed: {disc_err}")
    with open(os.path.join(ROOT, "manifest.json"), "rb") as f:
        man_bytes = len(f.read())
    with open(os.path.join(ROOT, "views", "index.json"), "rb") as f:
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
    with open(os.path.join(ROOT, "manifest.json"), "r", encoding="utf-8") as f:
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
    if not os.path.exists(os.path.join(ROOT, "input-sets", f"{bvo_set}.json")):
        cands = sorted(f[:-5] for f in os.listdir(os.path.join(ROOT, "input-sets")) if f.startswith("builder-value-opt-") and f.endswith(".json"))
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
    with open(os.path.join(ROOT, "views", "index.json"), "r", encoding="utf-8") as f:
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
        "--role", "system", "--rationale", "benchmark full calc chain"
    ])
    if rc != 0:
        raise RuntimeError(f"recompute --dry-run failed: {err}")
    calcs_run = len(json.loads(out).get("actions", []))
    return {
        "exit_code": rc,
        "calcs_run": calcs_run,
        "recompute_ms": round(dt_ms, 1),
    }


def main():
    as_json = "--json" in sys.argv[1:]
    with open(os.path.join(ROOT, "manifest.json"), "r", encoding="utf-8") as f:
        ver = json.load(f).get("version", "?")
    report = {
        "version": ver,
        "onboarding": measure_onboarding(),
        "queries": measure_queries(),
        "validate": measure_validate(),
        "recompute": measure_recompute(),
    }
    if as_json:
        print(json.dumps(report, indent=2))
        return 0
    ob = report["onboarding"]
    qr = report["queries"]
    vl = report["validate"]
    rc = report["recompute"]
    print(f"== house-sot benchmark (v{ver}) ==")
    print(f"1. Cold-start onboarding: {ob['total_bytes']:,} bytes (~{ob['est_tokens']:,} tokens) "
          f"[discover={ob['discover_bytes']:,}B, manifest={ob['manifest_bytes']:,}B, views/index={ob['views_index_bytes']:,}B] "
          f"({ob['discover_ms']} ms)")
    print(f"2. 5 standard queries:    {qr['total_ops']} contract ops total (avg {qr['avg_ops_per_query']}/query, {qr['total_query_ms']} ms)")
    for q in qr["queries"]:
        print(f"   - {q['id']}: {q['ops']} op(s) -> {q['answer']}")
    print(f"3. Validate health:       exit={vl['exit_code']}, errors={vl['errors']}, warnings={vl['warnings']} "
          f"(events={vl['events']}, active_bindings={vl['active_bindings']}, retired={vl['retired_bindings']}, {vl['validate_ms']} ms)")
    print(f"4. Full calc recompute:   {rc['calcs_run']} calcs on {_default_set()} in {rc['recompute_ms']} ms (--force --dry-run)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
