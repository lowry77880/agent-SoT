# agent-SoT

An open-source, agent-operated Source of Truth data architecture for physical engineering projects, built on a stdlib-only Python append-only event log, deterministic replay, and a single fail-closed commit gate.

Agents designed and built `agent-SoT` to store every physical engineering fact once, keep generated documents synchronized with the underlying model, and enforce human accountability at governance boundaries across the full project lifecycle—from concept evaluation through operations and decommissioning.

Explore the [project site](https://lowry77880.github.io/agent-SoT/) and the [Architecture viewer](https://lowry77880.github.io/agent-SoT/viewer.html).

## What an Agent Can Do Today (v3.4.0)

- **Unified Commit-Gate Governance, Test Mode & External Export (`INV-26`, Stable):** Enforce human sign-off across every event family via a single 7-stage commit gate and default-deny sign-off registry; optionally declare irreversible store-level test mode (`store declare-test-mode` / `init --test-mode`) with watermarked internal renders and human-only external release export (`view export --external`) carrying clean bodies and hashed manifests.
- **Multi-Case Operating Envelopes (`INV-25`, Experimental):** Store base physical engineering facts once, represent operating cases as sparse overrides, and run calculation bindings across case sets to derive operating envelopes. Disabled by default in v3.4.0 (`EXPERIMENTAL.feature_not_enabled`); opt in as a human admin with `store enable-experimental --feature multicase` (multi-case read outputs carry `experimental: true`; see `docs/known-gaps.md`).
- **Design Basis & Controlled Sources:** Register controlled source documents by hash, extract requirements linked to verbatim clause quotes, track coverage and open clarification questions, diff source revisions into substantive vs. editorial changes, mark affected verification proofs suspect, store each fact once via `$fact_ref`, and propagate field-scoped provisional status from assumptions or missing inputs to downstream calculations and deliverables.
- **P&ID Connectivity & Views:** Store equipment, process lines, valves, instruments, line specs, and control loops in one topology graph; run connectivity and completeness checks; render stamped P&ID SVGs, line lists, instrument indices, equipment datasheets, requirements specs, and traceability matrices; and verify stamps against live store state.
- **Lifecycle, Asset Continuity & Handover:** Transition projects through canonical stages (`concept` to `decommissioned`), down-select concept option sets, preserve asset identity across renames/replacements/rerates/decommissioning, manage inspection findings and conditional regulator approvals, enforce two-party signed handover/contract freezes with change-order gating, and render reviewer deltas since each reviewer's last view.
- **External Systems & Bound Models:** Enforce an external-system role taxonomy—Role `(a)` read-only generated views, Role `(b)` authoring tools (including store-owned 3D/plot-plan geometry and bound external models under project policy), and Role `(c)` pointer-only non-engineering systems of record—using token-bound external-system principals across CLI and MCP. Push stamped inputs to external models, pull results with drift checks, and cascade suspicion on mapped-input or model-hash changes.
- **Native Spatial Geometry & Deterministic Checks:** Store rigid coordinate frames, explicit gravity vectors, equipment primitive shapes, nozzles on P&ID ports, pipe routes, and reserved zones; run deterministic `route_connection`, `clash`, `clearance`, and `slope` checks driven by versioned requirements with feature-scoped staleness and clash handover gating; migrate legacy geometry opt-in; and render stamped Plan and Isometric SVG + table views.
- **Calculator Qualification & Shared Calculator Versions:** Maintain shared libraries of immutable, independently human-qualified physical engineering calculator versions, adopt them across project stores by store ID and code hash with validity-envelope and live withdrawal enforcement, propagate staleness and rerun proposals onto governed reads, and capture self-contained qualification evidence at handover freeze for offline replay.
- **Governed Reads & Consumer Classification:** Resolve every physical engineering field through explicit read modes (`governing`, `head`, `baseline:<id>` with explicit `absent_from_baseline` reporting), require human acceptance for governing values while surfacing pending proposals and dispositions, separate `display_only` callouts from `judgement` calculations and issued view snapshots, enforce post-handover change-order gating, and migrate pre-3.2 stores opt-in.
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

## Exit Codes and Error Classification

The CLI writes classification errors as JSON to stderr. Rejected simulations include the same fields in their JSON result on stdout. MCP includes them in the tool-result content JSON, or in `error.data` for JSON-RPC protocol errors.

| Exit code | `error_class` | Meaning |
|---|---|---|
| 0 | — | Success |
| 1 | — | Diagnostic findings, such as validation errors, stale views, or failed integrity checks |
| 2 | `rejected` | Governance or input rejection, including invalid command arguments |
| 3 | `rejected` | Conflict rejection (concurrent head, subject version, lease, delta, or idempotency) |
| 4 | `infrastructure` | I/O failure, missing file, or unreachable remote service (`error_type: io`) |
| 5 | `infrastructure` | Timed out waiting for the event-log write lock (`error_type: lock_timeout`) |
| 6 | `infrastructure` | JSON or text decoding failure (`error_type: parse`) |
| 7 | `infrastructure` | Unexpected exception (`error_type: unexpected`) |

`rule_code` gives the primary rule and `rule_codes` lists all matching rules. Existing rejection exit codes 2 and 3 are unchanged. An infrastructure failure never counts as evidence that a governance rule rejected a write.

```json
{
  "ok": false,
  "error_class": "infrastructure",
  "error_type": "lock_timeout",
  "error": "timed out after 30s waiting for event-log lock: /tmp/my-sot/events/.events.lock",
  "rule_code": "INFRA.lock_timeout",
  "rule_codes": [
    "INFRA.lock_timeout"
  ],
  "exit_code": 5
}
```

The event-log write lock waits up to 30 seconds by default. Set `SOT_LOCK_TIMEOUT` to change this in seconds; a negative value waits indefinitely. After an infrastructure failure, resolve the underlying I/O, lock, or data problem and retry the same request. After a rejection, correct the request or obtain the required authorization.

## Documentation

- [Requirements Specification](docs/requirements-specification.md) — implementation-neutral requirements, traceability to tests and known gaps, and blind conformance scoring.
- [v3 Architecture Specification](docs/v3/spec.md) — invariants, data model, role taxonomy, and governance boundaries.
- [v3 Runbook](docs/v3/slice1-runbook.md) — verified CLI and MCP walkthroughs for Slices 1–2 and Phases 3–5.
- [Evaluation Summary](docs/v3/evaluation-summary.md) — factual blind evaluation scores, defects found, hardening fixes, and remaining limits across v3.
- [Architecture Paper](docs/paper.md) — integrated overview of the data architecture, design decisions, and empirical findings.
- [Changelog](CHANGELOG.md) — release history from v1.0.0 through v3.4.0.

Scenario-level test material and detailed evaluation reports are kept in a separate development repository.
