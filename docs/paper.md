# agent-SoT v3.4.0: A Data Architecture for Agent-Operated Physical Engineering Projects

## Abstract

Physical engineering projects still organize their authoritative records as human-readable documents—basis-of-design PDFs, spreadsheets, P&ID drawings, equipment datasheets, and simulator files—where the same physical parameter is copied across dozens of artifacts and reconciled manually. `agent-SoT` is an open-source, stdlib-only Python data architecture designed and built by agents to serve as a single Source of Truth for autonomous and human-supervised physical engineering work. Built on an append-only SHA-256 hash-chained event log, deterministic state replay, and a unified 7-stage fail-closed commit gate, v3.4.0 unifies controlled design-basis ingestion, single-source fact storage (`$fact_ref`), store-owned P&ID connectivity and 3D spatial modeling, governed reads (`governing`, `head`, `baseline:<id>`), qualified calculator registries, default-deny family sign-off governance, irreversible store-level test mode with human-only external document export, full-lifecycle asset continuity through handover and decommissioning, token-bound external-system principals, and opt-in experimental multi-case operating envelopes. Across v3 development—culminating in a nine-run blind evaluation campaign for v3.4.0—the architecture drove CORE security misses to zero and cleared CORE with zero security and zero product misses at Run 9, while explicitly gating multi-case operating envelopes as experimental behind human-admin opt-in until four confirmed calculation/envelope defects are resolved.

---

## 1. Motivation: Why Document-Centric Stores Fail Autonomous Agents

Physical engineering projects rely on interdependent parameters—operating pressures, temperatures, flow rates, line specs, vessel materials, plot coordinates, and regulatory limits—that evolve from concept evaluation through procurement, construction, operations, and closure. When those values live inside disconnected documents:

1. **Duplicate facts drift silently.** Copying a design pressure into a datasheet, a line list, a calculation workbook, and a simulator input file guarantees silent divergence after the next revision.
2. **Stale deliverables look authoritative.** An exported PDF or drawing carries no machine-verifiable link to the baseline or event sequence that produced it.
3. **Governance boundaries blur.** Agents can propose revisions, run calculations, and flag contradictions, while legal and technical accountability (approving requirements baselines, signing handover freezes, qualifying calculators, accepting governing facts, releasing external documents, or issuing change orders) must remain token-bound to named human principals.
4. **External tools hoard private state.** Simulators, CAD tools, and plant historians either overwrite store values without provenance or lock design data inside opaque binary files.

`agent-SoT` addresses these failure modes by treating the structured store—not any single drawing or document—as the primary record, and generating human-readable views on demand with cryptographic stamps.

---

## 2. System Architecture

### 2.1 Append-Only Hash-Chained Log & Unified 7-Stage Commit Gate

Every mutation enters the store through one fail-closed 7-stage commit-gate pipeline (`commit_events_locked` / `gate_pipeline.py`) shared identically by CLI commands, MCP server tools, and atomic batch writes. The pipeline validates schemas, enforces protected payload keys, checks token-bound principal identity and family sign-off authorization, evaluates v3 domain invariants, seals monotonic sequence numbers and SHA-256 hash-chain links, and appends to `events/events.jsonl`. Materialized entity JSON files, bindings, and views are deterministic projections regenerated from the log; history is immutable.

### 2.2 Identity, Default-Deny Sign-Off Governance, Test Mode & External Export

Governance decisions are separated from routine agent contributions via a single default-deny sign-off registry (`signoff_registry.py`) that classifies every registered event type by object family or explicit reasoned override, paired with token-bound principal identities (`principals.json`). Human-only transitions—agreeing to or deleting requirements, checking/approving reviews, qualifying calculators, accepting governing facts, transitioning lifecycle stages, granting waivers, approving change orders, and signing handover freezes—require a token-bound human principal with the canonical role. Generic edit paths cannot smuggle protected keys (`test_mode`, `governance_enabled`) or overwrite human-controlled fields.

For training and sandboxed workflows, a human admin can irreversibly declare store-level **test mode** (`store declare-test-mode` or `init --test-mode`), which stamps `test_mode: true` on subsequent events, permits agent sign-offs inside the sandbox, and watermarks internal view renders. Releasing any document outside the store (`view export --external`) always requires a token-bound human principal even in test mode, strips internal banners from the exported body, and records a cryptographically hashed manifest (`view.exported_external`) with distinct agent vs. human sign-off counts. Registered external systems are likewise modeled as token-bound principals carrying an `external_system` binding derived from authentication rather than event payloads.

### 2.3 Design Basis, Fact-Once Storage & Governed Reads

- **Controlled sources & revision diffing:** Source documents are registered by content hash. Extracted requirements bind to verbatim clause pointers (`doc_id`, `revision`, `section`, `quote_sha256`), while ambiguous or missing clauses become `clarification_query` entities. Revision diffing classifies clause changes and flips affected verification proofs to `suspect`.
- **Single-source facts (`$fact_ref`) & provisional propagation:** Canonical parameters live on one owning entity; other entities reference them via `$fact_ref` pointers. Open assumptions, missing inputs, open `import_debt`, and suspect bound external-model outputs propagate field-scoped provisional status only to downstream consumers that read those fields.
- **Governed reads (`governing`, `head`, `baseline:<id>`):** Governed-reads stores separate accepted engineering values from unaccepted candidate proposals. By default (`read_mode` omitted or `governing`), reads return only accepted governing values (`null` / `candidate-only` for never-accepted values, and the latest accepted value after unaccepted revisions or calculation rebinds) while exposing newer unaccepted values in `pending_proposals`. `head` reads return the latest values with unaccepted fields and calculation results marked `provisional`; `baseline:<id>` reads replay immutable baseline snapshots.
- **Calculator qualification:** Calculators are registered, versioned by code SHA-256 with method basis, validity envelopes, and reference cases, qualified by human qualifiers, and adopted into projects with stale/suspect propagation on new adoptions or withdrawals.

### 2.4 Store-Owned Connectivity, Spatial Geometry & Stamped Views

P&ID topology (equipment, process lines, valves, instruments, line specs, control loops) and store-owned 3D/plot-plan coordinates and spatial routing (`geometry_3d`, spatial frames, nozzles, zones, and clearance checks) live as structured entities rather than private CAD copies. Deterministic renderers generate P&ID SVGs, line lists, instrument indices, equipment datasheets, requirements specifications, traceability matrices, and `geometry_layout` tables—each carrying an embedded `(baseline_id, event_seq, state_hash)` stamp verifiable by `view verify-stamp`. Per-reviewer access tracking enables `view delta` summaries showing only what changed since a reviewer's last read.

### 2.5 Full Lifecycle, Asset Continuity, External Models & Experimental Multi-Case Envelopes

- **Lifecycle & handover freeze:** Projects progress through canonical lifecycle stages (`concept` through `decommissioned`) with asset lineage events, inspection findings, and conditional regulator approvals. A two-party signed `handover_freeze` or `contract_freeze` enforces change control by default: baseline mutations require an approved `change_order`, while additive `as_operated` readings and findings remain permitted.
- **External-system role taxonomy & brownfield round-trip:** External systems are declared in `manifest.external_systems` as Role `(a)` read-only view, Role `(b)` authoring tool / bound external model with hash-pinned `input_map`/`output_map` drift detection, or Role `(c)` pointer-only non-engineering system of record. Unmodeled legacy passages are tracked as `import_debt` and audited via `roundtrip diff`.
- **Multi-case operating envelopes (Experimental in v3.4.0):** Sparse operating-case overrides, dynamic/explicit case sets, selective per-case calculation execution, and derived operating envelopes (`INV-25`) are included in v3.4.0 as an **experimental** feature disabled by default (`EXPERIMENTAL.feature_not_enabled`). A human admin must explicitly opt in via `store enable-experimental --feature multicase`, and all multi-case read outputs carry `experimental: true`.

---

## 3. Empirical Evaluation Summary

Across v3 development, every major capability was evaluated using independent blind physical-engineering scenarios (with scenario files and SHA-256-verified answer keys kept in a separate development repository, and Phase 1 blind execution logs committed and pushed before opening any key):

| Phase / Release | Blind Runs | Outcome & Key Architectural Lesson |
|---|---|---|
| **Slice 1** (Design basis, fact-once, stamps) | 2 blind runs | Passed blind Rev B / Rev C checks; verbatim clause pointers and embedded view stamps caught document drift reliably. |
| **Slice 2** (P&ID connectivity, layout, deltas) | 2 blind runs | Clean P&ID connectivity, policy checks, and reviewer deltas; store-owned topology eliminated drawing-to-list discrepancies. |
| **Phase 3** (Lifecycle, assets, handover) | 2 blind runs | Exposed approval supersession, rerate suspicion visibility, and generic-edit bypasses; closed with structural tests. |
| **Phase 4** (External systems, bound models, 3D, brownfield) | 2 blind runs | Making external systems token-bound principals achieved 7/7 must-reject, 8/8 role, 6/6 binding, and clean strict validation on Run 2. |
| **Phase 5 & v3.1–v3.3** (Spatial, governed reads, calc qualification) | 6 blind runs (2 per subsystem) | Consolidated duplicated gate checks onto shared helpers; hardened CLI/MCP parity and field-scoped provenance. |
| **v3.4.0 Campaign** (Unified gate, test mode, external export, read semantics, multi-case) | **9 blind runs** | Drove security misses from multiple (Run 1) and 1–2 sign-off bypasses (Runs 2–4) down to **zero** via the default-deny family sign-off registry and unified 7-stage gate (Runs 5, 6, 8, and CORE in Run 9). Run 8 uncovered calculation-binding read-semantics defects (`baseline:`, `governing`, `head`, default mode, and rebound governing reads), which were patched immediately on `main` in **v3.3.5** and **v3.3.6**. At **Run 9 (Redcliff Cement Works, `de71c54`)**, **CORE passed with 0 security misses and 0 product misses** (66/66 must-reject probes refused with `Δ=0`, 5/5 CORE stores clean on `validate --strict`, 3 harness-only misses backed by command-deviation evidence), while **MULTI-CASE failed** with confirmed unit/selector/guard defects and was gated as experimental per the pre-committed release rule. |

The v3.4.0 release passes the complete stdlib-only automated unit and acceptance test suite across Python 3.10–3.13 with zero external Python dependencies beyond the standard library (and optional `pdftotext` for PDF extraction).

---

## 4. Honest Limitations & Tradeoffs

- **Multi-case operating envelopes are experimental in v3.4.0:** Disabled by default behind human-admin opt-in (`store enable-experimental --feature multicase`) due to confirmed Run 9 defects: un-normalized override units passed to external calculators in `cases run`, missing compatible-unit (`kW`→`MW`) envelope conversion, `@cases` selector failure in `recompute`, empty dynamic case sets not triggering `missing_declared_inputs`, out-of-envelope `approve` not rejected, and empty `pending_proposals` on governing reads after per-case rerun. See `docs/known-gaps.md`.
- **Heuristic PDF extraction:** `roundtrip diff` relies on `pdftotext` text extraction plus heuristic line-wrap joining and repeated-line title-block detection; scanned/image-only PDFs (requiring OCR) and multi-column or complex drawing-callout layouts are out of scope.
- **Non-graphical 3D geometry output:** `geometry_layout` produces a stamped tabular listing of store-owned coordinates and attributes rather than rendered 3D CAD drawings.
- **Simulated external adapters:** External model bindings are tested against deterministic fake simulators rather than live proprietary physical engineering simulators.
- **Single-field approval conditions:** Deterministic `approval_conditions[]` evaluate scalar/quantity comparisons on target entities; compound multi-entity or temporal regulatory conditions require an explicit human disposition.

---

## 5. Reproducibility & Quick Start

```bash
# Run the complete stdlib-only unit test suite
python3 -m unittest discover -s tests -p 'test_*.py'

# Run the acceptance test suite
PYTHONPATH=tests:tests/acceptance python3 -m unittest discover -s tests/acceptance -p 'test_*.py'

# Build and strictly validate the included v3 toy store
python3 fixtures/v3/toy/build_toy_phase3_store.py /tmp/toy-v3
python3 sot.py --root /tmp/toy-v3 validate --strict
```

For full command walkthroughs, invariants, known gaps, and evaluation metrics, see `docs/v3/spec.md`, `docs/v3/slice1-runbook.md`, `docs/v3/evaluation-summary.md`, and `docs/known-gaps.md`.
