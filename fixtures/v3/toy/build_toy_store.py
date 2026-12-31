#!/usr/bin/env python3
"""Build a fresh store from the synthetic toy design basis (Rev A).

Usage: python3 fixtures/v3/toy/build_toy_store.py [--store /tmp/agent-sot-toy]
Refuses to overwrite an existing directory.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import sot  # noqa: E402,F401
from sot_pkg.commit_gate import commit_events_locked  # noqa: E402
from sot_pkg.core import cached_state, set_root  # noqa: E402
from sot_pkg.req_quality import sha256_text  # noqa: E402
from sot_pkg.source_diff import compute_coverage_report, parse_source_document  # noqa: E402
from sot_pkg.store_init import init_store  # noqa: E402

HERE = Path(__file__).resolve().parent
TOY_A = HERE / "coverage" / "coverage-rev-a.txt"
DOC_ID = "document.toy-coverage"

REQUIREMENTS = [
    ("req.toy.pressure", "1500 psig", "Max discharge pressure shall not exceed 1500 psig.", [{"field": "p", "op": "<=", "value": 1500, "unit": "psig"}]),
    ("req.toy.water", "30 lb/MMscf", "Max water content shall not exceed 30 lb/MMscf.", [{"field": "w", "op": "<=", "value": 30, "unit": "lb/MMscf"}]),
    ("req.toy.inlet-temp", "80 °F", "Inlet gas temperature shall be 80 °F.", [{"field": "t", "op": "==", "value": 80, "unit": "degF"}]),
    ("req.toy.wet-bulb", "78.2 °F", "Cooling wet bulb temperature shall be 78.2 °F.", [{"field": "wb", "op": "==", "value": 78.2, "unit": "degF"}]),
    ("req.toy.no-sparing", "not be spared", "Major rotating equipment shall not be spared.", []),
    ("req.toy.inst-air", "60 to 100 psig", "Instrument air shall be supplied at 60 to 100 psig.", [{"field": "ia", "op": ">=", "value": 60, "unit": "psig"}]),
    ("req.toy.strainer", "startup strainer", "A temporary startup strainer shall be installed upstream.", []),
]


def build(store):
    store = Path(store).resolve()
    if store.exists():
        raise SystemExit(f"Refusing to overwrite existing path: {store}")
    init_store(str(store), name="toy-store", title="Synthetic toy store")
    mp = store / "manifest.json"
    m = json.loads(mp.read_text(encoding="utf-8"))
    m.update({
        "schema_version": "3.0",
        "v3_enabled": True,
        "store_id": "toy-store",
        "layers": ["regulation", "codes_and_standards", "company_standards", "project_basis_of_design", "discipline_criteria"],
        "floor_layers": ["regulation", "codes_and_standards"],
    })
    mp.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")

    source = os.path.relpath(TOY_A, ROOT)
    reg = subprocess.run(
        [sys.executable, str(ROOT / "sot.py"), "--root", str(store), "source", "register", DOC_ID,
         "--file", source, "--rev", "Rev A", "--role", "contributor",
         "--rationale", "Register synthetic toy design basis Rev A"],
        cwd=str(ROOT), capture_output=True, text=True,
    )
    if reg.returncode:
        raise SystemExit(reg.stdout + reg.stderr)

    set_root(str(store))
    parsed = parse_source_document(str(TOY_A))

    def pointer(needle):
        for s in parsed["sections"]:
            for c in s["clauses"]:
                if needle.lower() in c["quote"].lower():
                    return {
                        "doc_id": DOC_ID, "revision": "Rev A", "section": s["name"],
                        "page": c["page"], "line_start": c["line_start"], "line_end": c["line_end"],
                        "quote": c["quote"], "quote_sha256": sha256_text(c["quote"]),
                    }
        raise RuntimeError(f"Could not find clause: {needle}")

    events = []

    def add(kind, subject, payload):
        events.append({
            "type": kind, "subject": subject, "role": "contributor", "actor": "extraction-agent",
            "rationale": "Extract synthetic toy design basis", "status": "Preliminary",
            "evidence": [{"kind": "document", "ref": f"{DOC_ID}:Rev A"}], "payload": payload,
        })

    for rid, needle, statement, constraints in REQUIREMENTS:
        data = {
            "statement": statement, "authority_level": "project_basis_of_design",
            "lifecycle_state": "proposed", "verification_method": "analysis" if constraints else "inspection",
            "rationale": "Synthetic Rev A design basis", "clause_pointer": pointer(needle),
            "constraints": constraints,
        }
        if constraints:
            data["acceptance_criterion"] = "Confirmed by analysis against the stated constraint."
        else:
            data["acceptance_criterion"] = "Confirmed by inspection."
        add("requirement.defined", rid, {"title": rid, "data": data})

    cp_a, cp_b = pointer("40 psig"), pointer("45 psig")
    add("entity.created", "cq.toy.pressure-discrepancy", {
        "kind": "clarification_query",
        "title": "Discrepancy: 40 psig vs 45 psig inlet pressure",
        "data": {
            "status": "open", "clause_pointer": cp_a, "conflicting_clause_pointer": cp_b,
            "question": "Section 4 says the minimum inlet pressure is 40 psig, whereas Table 1 says 45 psig. Which value governs?",
        },
    })
    commit_events_locked(events)
    return {"store_dir": str(store), "coverage": compute_coverage_report(cached_state(), DOC_ID, "Rev A")}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--store", default="/tmp/agent-sot-toy", help="New directory for the generated store")
    args = ap.parse_args()
    print(json.dumps(build(args.store), indent=2, ensure_ascii=False))
