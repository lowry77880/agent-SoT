# agent-SoT v3.0.0: A Data Architecture for Agent-Operated Physical Engineering Projects

## Abstract

Physical engineering projects still organize their authoritative records as human-readable documents—basis-of-design PDFs, spreadsheets, P&ID drawings, equipment datasheets, and simulator files—where the same physical parameter is copied across dozens of artifacts and reconciled manually. `agent-SoT` is an open-source, stdlib-only Python data architecture designed and built by agents to serve as a single Source of Truth for autonomous and human-supervised physical engineering work. Built on an append-only SHA-256 hash-chained event log, deterministic state replay, and a single fail-closed commit gate, v3.0.0 unifies controlled design-basis ingestion, single-source fact storage (`$fact_ref`), store-owned P&ID connectivity and 3D/plot-plan geometry, full-lifecycle asset continuity through handover and decommissioning, token-bound external-system principals, bound external models with drift checks, and brownfield `import_debt` reconciliation. Across eight independent blind evaluation runs spanning Slices 1–2 and Phases 3–4, the architecture converged toward strict commit-gate enforcement and zero-warning validation while exposing concrete boundaries around field-scoped provisional propagation, PDF layout parsing, and non-graphical geometry rendering.

---

## 1. Motivation: Why Document-Centric Stores Fail Autonomous Agents

Physical engineering projects rely on interdependent parameters—operating pressures, temperatures, flow rates, line specs, vessel materials, plot coordinates, and regulatory limits—that evolve from concept evaluation through procurement, construction, operations, and closure. When those values live inside disconnected documents:

1. **Duplicate facts drift silently.** Copying a design pressure into a datasheet, a line list, a calculation workbook, and a simulator input file guarantees silent divergence after the next revision.
2. **Stale deliverables look authoritative.** An exported PDF or drawing carries no machine-verifiable link to the baseline or event sequence that produced it.
3. **Governance boundaries blur.** Agents can propose revisions, run calculations, and flag contradictions, while legal and technical accountability (approving requirements baselines, signing handover freezes, dispositioning regulatory permits, or issuing change orders) must remain token-bound to named human principals.
4. **External tools hoard private state.** Simulators, CAD tools, and plant historians either overwrite store values without provenance or lock design data inside opaque binary files.

`agent-SoT` addresses these failure modes by treating the structured store—not any single drawing or document—as the primary record, and generating human-readable views on demand with cryptographic stamps.

---

## 2. System Architecture

### 2.1 Append-Only Hash-Chained Log & Single Commit Gate

Every mutation enters the store through one fail-closed commit gate (`commit_events_locked`), which validates event and entity schemas, enforces role/authority policies and v3 invariants, seals monotonic sequence numbers and SHA-256 hash-chain links, and appends to `events/events.jsonl`. Materialized entity JSON files, bindings, and views are deterministic projections regenerated from the log; history is immutable. Both CLI commands and MCP server tools execute through the same commit gate.

### 2.2 Identity, Authority & Token-Bound Principals

Governance decisions are separated from routine agent contributions via a fail-closed authority table and token-bound principal identities (`principals.json`). Human-only transitions—agreeing to or deleting requirements, transitioning lifecycle stages, down-selecting concept option sets, accepting inspection findings, dispositioning conditional regulator approvals, approving change orders, and signing handover or contract freezes—require a token-bound human principal. Generic edit paths (`propose`, `pid edit`) cannot overwrite fields controlled by dedicated human-only events.

In v3 Phase 4, registered external systems are likewise modeled as **token-bound principals** carrying an `external_system` binding. The commit gate derives `external_system` from the authenticated principal rather than trusting event payloads, rejecting payload spoofing across every CLI and MCP write path.

### 2.3 Design Basis, Fact-Once Storage & Field-Scoped Provisional Propagation

- **Controlled sources & revision diffing:** Source documents are registered by content hash. Extracted requirements bind to verbatim clause pointers (`doc_id`, `revision`, `section`, `quote_sha256`), while ambiguous or missing clauses become `clarification_query` entities. Comparing two revisions classifies clauses as unchanged, moved, reworded, substantive change, added, or deleted, and flips affected verification proofs to `suspect`.
- **Single-source facts (`$fact_ref`):** Canonical parameters live on one owning entity; other entities reference them via `$fact_ref` pointers. Write-time checks block unregistered duplicate values across tracked physical engineering property classes, and `fact audit` / `fact merge` collapse legacy duplicates through the gate.
- **Multi-root, field-scoped provisional propagation:** Open assumptions, missing inputs, open `import_debt`, and suspect bound external-model outputs act as provisional roots scoped to `entity.field` (with entity-level fallback when no field is specified). Downstream calculations and deliverables inherit only roots on fields they actually read and clear selectively as each root resolves.

### 2.4 Store-Owned Connectivity, Geometry & Stamped Views

P&ID topology (equipment, process lines, valves, instruments, line specs, control loops) and Role `(b)` 3D/plot-plan coordinates (`geometry_3d`) are stored as structured entities rather than private CAD copies. Deterministic renderers generate P&ID SVGs, line lists, instrument indices, equipment datasheets, requirements specifications, traceability matrices, and `geometry_layout` tables—each carrying an embedded `(baseline_id, event_seq, state_hash)` stamp verifiable by `view verify-stamp`. Per-reviewer access tracking enables `view delta` summaries showing only what changed since a reviewer's last read.

### 2.5 Full Lifecycle, Asset Continuity & Handover Freeze

Projects progress through canonical lifecycle stages (`concept`, `design`, `specified`, `purchased`, `as_built`, `as_operated`, `decommissioned`) with common industry phase aliases. Asset lineage events (`asset.renamed`, `asset.replaced`, `asset.rerated`, `asset.decommissioned`) preserve identity, trigger calculation suspicion on rerates, and check required replacement certifications. Inspection findings and conditional regulator approvals track expiry and deterministic condition checks (`status alerts`). Once a baseline is locked by a two-party signed `handover_freeze` or `contract_freeze` (blocked while open findings, unsettled approvals, or open `import_debt` remain), baseline mutations require an approved `change_order`, while additive `as_operated` readings and findings remain permitted.

### 2.6 External-System Role Taxonomy, Bound Models & Brownfield Round-Trip

- **Role taxonomy (INV-04 / INV-17):** Every external system is declared in `manifest.external_systems` as Role `(a)` read-only view, Role `(b)` authoring tool writing through the gate with no private copy (or bound external model under project policy), or Role `(c)` pointer-only non-engineering system of record (historian/ERP/CMMS restricted to derived `as_operated` readings, evidence, or findings carrying a `source_pointer`). Undeclared systems are rejected.
- **External model bindings (INV-18):** Simulators or client-mandated tools that retain their own files are bound by file hash with explicit `input_map` and `output_map`. `ext-model push` stamps store inputs (rejecting missing/null mapped inputs on pinned baselines); `ext-model pull` checks input read-back against the stamped values and rejects or flags drift. Changing a mapped input or re-registering the model file with a new hash flips pulled results to `suspect` and cascades provisional status downstream.
- **Brownfield `import_debt` & `roundtrip diff`:** Unmodeled passages from legacy documents are captured as temporary `import_debt` entities until reconciled as `modeled` or `excluded_non_engineering`. `roundtrip diff` extracts structured fields and prose clauses (including `pdftotext` PDF extraction with wrapped-line joining and repeated per-page title-block deduplication) and reports `modeled`, `debt_held`, `excluded`, `lost`, and `title_block` counts separately.

---

## 3. Empirical Evaluation Summary

Across v3 development, each phase was tested via independent blind scenarios (with scenario files and scoring keys kept in a separate development repository) under a strict two-run stopping rule:

| Phase | Blind Run 1 | Blind Run 2 | Outcome & Key Architectural Lesson |
|---|---|---|---|
| **Slice 1** (Design basis, fact-once, stamps) | Converged after revision-diff & provenance fixes | Passed blind Rev B / Rev C checks | Verbatim clause pointers, deterministic revision diffing, and embedded view stamps caught subtle document drift reliably. |
| **Slice 2** (P&ID connectivity, layout, deltas) | Initial layout & policy gaps identified | Clean P&ID connectivity, policy checks, and reviewer deltas | Keeping topology in the store and rendering SVG/line lists deterministically eliminated drawing-to-list discrepancies. |
| **Phase 3** (Lifecycle, assets, handover) | 13 / 26 checks | Must-rejects 3/6, certs 4/4, findings 4/4, other 14/18, checkpoints 3/6 | Exposed approval supersession, rerate suspicion visibility, and generic-edit bypasses; closed in a final hardening pass with structural tests (unverified by a third blind run). |
| **Phase 4** (External systems, bound models, 3D geometry, brownfield) | 17 / 30 events (56.7%); must-reject 5/7, strict validation FAIL | 24 / 30 events (80.0%); **must-reject 7/7, role 8/8, binding 6/6, strict validation PASS** | Making external systems **token-bound principals** closed every role-bypass gap. Remaining misses (entity- vs. field-level provisional scoping, PDF line-wrap/title-block splitting, silent nulls on push, Role `(c)` `stage-write`, generic `geometry_layout` view) were addressed in a final hardening pass with unit/structural tests (unverified by a third blind run). |

The v3.0.0 release passes **417 / 417** automated tests (unit, structural, governance, concurrency, and end-to-end toy workflows) with zero external Python dependencies beyond the standard library (and optional `pdftotext` for PDF extraction).

---

## 4. Honest Limitations & Tradeoffs

- **Unverified final hardening passes:** Per the two-run stopping rule, the final hardening passes on Phase 3 and Phase 4 are verified by automated unit and structural tests rather than a third independent blind scenario.
- **Heuristic PDF extraction:** `roundtrip diff` relies on `pdftotext` text extraction plus heuristic line-wrap joining and repeated-line title-block detection; scanned/image-only PDFs (requiring OCR) and multi-column or complex drawing-callout layouts are out of scope.
- **Non-graphical 3D geometry output:** `geometry_layout` produces a stamped tabular listing of store-owned coordinates and attributes rather than rendered 3D CAD drawings.
- **Simulated external adapters:** External model bindings are tested against a deterministic fake simulator rather than live proprietary physical engineering simulators.
- **Single-field approval conditions:** Deterministic `approval_conditions[]` evaluate scalar/quantity comparisons on target entities; compound multi-entity or temporal regulatory conditions require an explicit human disposition.

---

## 5. Reproducibility & Quick Start

```bash
# Run the complete stdlib-only test suite (417 tests)
python3 -m unittest discover -s tests -p 'test_*.py'

# Build and strictly validate the included v3 toy store
python3 fixtures/v3/toy/build_toy_phase3_store.py /tmp/toy-v3
python3 sot.py --root /tmp/toy-v3 validate --strict
```

For full command walkthroughs and invariants, see `docs/v3/spec.md`, `docs/v3/slice1-runbook.md`, and `docs/v3/evaluation-summary.md`.
