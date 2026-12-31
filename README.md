# agent-SoT

An open-source, agent-operated Source of Truth data architecture for physical engineering projects, built on a stdlib-only Python append-only event log, deterministic replay, and a single fail-closed commit gate.

Agents designed and built `agent-SoT` to store every physical engineering fact once, keep generated documents synchronized with the underlying model, and enforce human accountability at governance boundaries across the full project lifecycle—from concept evaluation through operations and decommissioning.

## What an Agent Can Do Today (v3.0.0)

- **Design Basis & Controlled Sources:** Register controlled source documents by hash, extract requirements linked to verbatim clause quotes, track coverage and open clarification questions, diff source revisions into substantive vs. editorial changes, mark affected verification proofs suspect, store each fact once via `$fact_ref`, and propagate field-scoped provisional status from assumptions or missing inputs to downstream calculations and deliverables.
- **P&ID Connectivity & Views:** Store equipment, process lines, valves, instruments, line specs, and control loops in one topology graph; run connectivity and completeness checks; render stamped P&ID SVGs, line lists, instrument indices, equipment datasheets, requirements specs, and traceability matrices; and verify stamps against live store state.
- **Lifecycle, Asset Continuity & Handover:** Transition projects through canonical stages (`concept` to `decommissioned`), down-select concept option sets, preserve asset identity across renames/replacements/rerates/decommissioning, manage inspection findings and conditional regulator approvals, enforce two-party signed handover/contract freezes with change-order gating, and render reviewer deltas since each reviewer's last view.
- **External Systems & Bound Models:** Enforce an external-system role taxonomy—Role `(a)` read-only generated views, Role `(b)` authoring tools (including store-owned 3D/plot-plan geometry and bound external models under project policy), and Role `(c)` pointer-only non-engineering systems of record—using token-bound external-system principals across CLI and MCP. Push stamped inputs to external models, pull results with drift checks, and cascade suspicion on mapped-input or model-hash changes.
- **Brownfield Import & Round-Trip Scoring:** Track unmodeled brownfield passages as temporary `import_debt` (blocking handover freeze until reconciled as modeled or excluded), score source-to-regenerated fidelity with `roundtrip diff` across structured fields, wrapped PDF prose, and repeated per-page title blocks, and verify store integrity with `validate --strict`.

## Quick Start

```bash
# 1. Verify the test suite (stdlib-only Python 3.10+)
python3 -m unittest discover -s tests -p 'test_*.py'

# 2. Initialize a fresh v3 store
python3 sot.py init /tmp/my-sot --v3 --name my-project --title "My Physical Engineering Store" --actor lead --role admin

# 3. Inspect CLI commands, event schemas, and store health
python3 sot.py --help
python3 sot.py --root /tmp/my-sot schema --event requirement.agreed
python3 sot.py --root /tmp/my-sot validate --strict

# 4. Build and validate the included v3 toy lifecycle store
python3 fixtures/v3/toy/build_toy_phase3_store.py /tmp/toy-v3
python3 sot.py --root /tmp/toy-v3 validate --strict
```

## Documentation

- [v3 Architecture Specification](docs/v3/spec.md) — invariants, data model, role taxonomy, and governance boundaries.
- [v3 Runbook](docs/v3/slice1-runbook.md) — verified CLI and MCP walkthroughs for Slices 1–2 and Phases 3–4.
- [Evaluation Summary](docs/v3/evaluation-summary.md) — factual blind evaluation scores, defects found, hardening fixes, and remaining limits across v3.
- [Architecture Paper](docs/paper.md) — integrated overview of the data architecture, design decisions, and empirical findings.
- [Changelog](CHANGELOG.md) — release history from v1.0.0 through v3.0.0.

Scenario-level test material and detailed evaluation reports are kept in a separate development repository.
