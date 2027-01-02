> **Status: SLICE 1 IMPLEMENTED (`v3/slice1`)** — Slice 1 (design-basis ingestion, revision comparison, and assumption replacement) is implemented and verified on branch `v3/slice1` (`docs/v3/slice1-runbook.md`); Phases 2–5 remain design specification.

# agent-SoT v3 Specification

**Scope:** Open-source, agent-operated Source of Truth (data architecture) for physical engineering projects, from initial concept evaluation through plant closure and abandonment.

Scenario-level test material and detailed evaluation reports are kept in a separate development repository.

**Baseline reference:** `agent-SoT v2.0.0` (`main` at commit `dfb1668`, frozen 2026-12-30). Every "reused" or "extended" claim below is grounded in the v2.0.0 schemas (`schemas/*.schema.json`), core package (`sot_pkg/`), and architecture docs (`ARCHITECTURE.md`, `docs/paper.md`, `docs/known-gaps.md`, `docs/security/KNOWN-ISSUES.md`).

---

## Architecture Overview (Review Summary)

### Core Idea

In v2, `agent-SoT` proved that write-time governance of a shared physical engineering record works for cooperative agents and humans: one commit gate, an append-only SHA-256 hash-chained event log (`events/events.jsonl`), token-bound identity, a missing-input register (FR-28), a deliverable review chain with an assumption queue (FR-29), and change control. However, v2 still operated alongside static source documents as a governed index over them (`docs/paper.md` §2.1, §4.7).

v3 changes the center of gravity:

1. **The store is the record.** Every physical engineering fact is stored once. Everything else references it. A duplicate-fact check flags the same physical quantity held in two places so agents never synchronize copies across documents and drawings.
2. **Documents are generated views, never stored authorities.** Datasheets, calculations, schedules, requirement specifications, traceability matrices, line lists, instrument indices, cause-and-effect tables, and P&ID sheets are rendered from the store and stamped with the baseline version and event sequence they came from. Any stale printout is detectable on sight.
3. **Contractual handover is a signed store freeze.** Handover is a baseline signed by both parties; handed-over documents are generated from that freeze.
4. **There is no external P&ID authoring tool.** P&ID engineering content lives in the store as a connectivity graph (equipment, nozzles/ports, lines, valves, instruments, connections, control loops, line specs). Sheet layout (symbol positions, routing hints) is stored separately as non-authoritative presentation metadata with zero engineering meaning.
5. **Every external system has one explicit role.** Outside systems are views of the store by default. Each external system is assigned exactly one of three roles: **(a) Generated view**, **(b) Authoring tool writing through the single commit gate with no private copy**, or **(c) System of record for non-engineering or high-volume data** that the store references but does not copy. The only exception to store-owned facts is **evidence documents** (signed contracts, vendor certificates, regulator approvals, inspection photos). 3D model and plot-plan geometry are treated exactly like P&ID and CAD data: the store owns the geometry as data, renders views from it, and any CAD tool is a Role (b) authoring tool writing through the gate.
6. **The store supplies the mechanism; each project's procedures supply the policy.** Approval matrices, deviation authority, escalation rules, and milestone revision labeling are versioned project data ingested at contract award or phase handover—never hard-coded in the store. They are enforced by the single commit gate and changed only through governed policy updates with separation of duties (reusing v2's `policy.updated` SoD). Each policy ships with a clearly marked default template for projects that supply none.
7. **Governance stays intact—with honest limits.** The single commit gate, token-bound identity, FR-29 review chain, FR-28 missing-input register, and change control carry forward unchanged in principle. As documented in `docs/security/KNOWN-ISSUES.md`, the v2 commit gate reliably stops mistakes by cooperative agents and humans, but is not proven against a determined adversary; the clean-room kernel on branch `kernel/cleanroom` remains paused after red-team rounds 6–8 (`kernel/STATUS.md`).

### Diagram 1: Full Physical Engineering Workflow & Touchpoints

Every write enters through the single commit gate. No touchpoint keeps a private copy of an engineering fact. External systems carry their mandatory role tag `(a)`, `(b)`, or `(c)`.

```mermaid
flowchart LR
  subgraph Inputs["Inputs (Read / Ingest / Evidence)"]
    IN_BOD["Client Design Basis<br/>(Rev A / Rev B)<br/>[Evidence + Import]"]
    IN_STD["Codes & Standards<br/>[Evidence + Import]"]
    IN_VDR["Vendor Data & Certs<br/>[Evidence + Import]"]
    IN_FLD["Field & Inspection Data<br/>[Evidence + Import]"]
    IN_OPS["Operating Data<br/>(from Historian)<br/>[Fact Extract + Pointer]"]
  end

  subgraph Agents["Authoring Agents (MCP / CLI)"]
    AG_EXT["Extraction Agent"]
    AG_DES["Design Agent"]
    AG_CAL["Calculation Agent"]
  end

  subgraph Compute["Calculators, Simulators & Spatial Checks"]
    CALC["Deterministic Engines<br/>(via Calc Bindings)"]
    SPATIAL["[Future Roadmap] Spatial Checker<br/>Clashes, Clearances, Slope,<br/>Supports, Access, Haz-Area Sep."]
  end

  subgraph Human["Human Review & Approval"]
    REV["Review Queue (FR-29)<br/>Checker / Approver / Owner"]
  end

  subgraph Core["agent-SoT Hub"]
    GATE{{"Single Commit Gate<br/>(Auth + Authority Table +<br/>Invariants + Duplicate-Fact Check)"}}
    LOG[("Append-Only Hash-Chained Log<br/>events/events.jsonl<br/>+ Materialized State<br/>+ Connectivity Graph")]
    GATE --> LOG
  end

  subgraph Views["Generated Views (Stamped Outputs)"]
    V_DOC["Datasheets, Req Specs,<br/>Traceability Matrix, Schedules"]
    V_PID["P&ID Sheets, PFD View,<br/>Line List, Instrument Index,<br/>Cause & Effect Tables"]
    V_3D["[Future Roadmap] On-Demand<br/>2D Drawings, 3D Views & Animations<br/>(Human Checking + Highlighted Fails)"]
  end

  subgraph Ext["External Systems — Role (a), (b), or (c)"]
    EXT_CAD["3D CAD & Plot-Plan Tools<br/>Role (b): Authoring via Gate<br/>(Geometry owned by store, like P&ID)"]
    EXT_DC["Document Control<br/>Role (a): Generated View<br/>+ Evidence Archive"]
    EXT_PROC["Procurement<br/>Role (a): Specs View<br/>Role (c): POs & Costs"]
    EXT_CMMS["Maintenance / CMMS<br/>Role (a): Equipment View<br/>Role (c): Work-Order History"]
    EXT_HIST["Process Historian<br/>Role (c): Time-Series SoR"]
    EXT_REG["Regulators & Contractual Parties<br/>Role (a): Handover / Submittal Views<br/>+ Signed Evidence Intake"]
  end

  IN_BOD -->|evidence + import| GATE
  IN_STD -->|evidence + import| GATE
  IN_VDR -->|evidence + import| GATE
  IN_FLD -->|evidence + import| GATE
  IN_OPS -->|attested facts + ptr| GATE

  AG_EXT <-->|read / propose via MCP| GATE
  AG_DES <-->|read / propose via MCP| GATE
  AG_CAL <-->|read / bind via MCP| GATE

  LOG -->|pinned input_set| CALC
  CALC -->|calc.run_recorded| GATE
  LOG -.->|"future: compact geometry"| SPATIAL
  SPATIAL -.->|"check results"| GATE
  LOG -.->|"future: human check views"| V_3D

  LOG -->|review queue| REV
  REV -->|check / approve / agree / waive| GATE

  LOG -->|baseline-stamped render| V_DOC
  LOG -->|graph + layout hints| V_PID

  LOG -->|read attrs| EXT_CAD
  EXT_CAD -->|write attr changes| GATE
  V_DOC -->|stamped deliverables| EXT_DC
  V_PID -->|stamped sheets| EXT_DC
  V_DOC -->|generated specs| EXT_PROC
  EXT_PROC -.->|PO / serial ref| IN_VDR
  V_DOC -->|equipment master| EXT_CMMS
  EXT_CMMS -.->|failure trigger| IN_FLD
  EXT_HIST -.->|as-operated summary| IN_OPS
  V_DOC -->|frozen handover pack| EXT_REG
  EXT_REG -->|approvals / signed freeze| IN_BOD
```

### Diagram 2: Core Data Model (Including Connectivity Graph)

```mermaid
erDiagram
  PROJECT ||--o{ ASSET : contains
  ASSET ||--o{ FACT_CLAIM : "owns (fact-once)"
  ASSET ||--o{ STAGE_VALUE : "concept..decommissioned"
  ASSET ||--o{ ASSET_LINEAGE : "replace / rerate / rename"

  STAKEHOLDER_NEED ||--o{ REQUIREMENT : "validates / derives"
  CONTROLLED_SOURCE ||--o{ CLAUSE_POINTER : "Rev A / Rev B spans"
  CLAUSE_POINTER ||--o{ REQUIREMENT : "sources"
  REQUIREMENT ||--o{ VERIFICATION_RECORD : "proven by"
  REQUIREMENT ||--o{ CLARIFICATION_QUERY : "raises on ambiguity"
  REQUIREMENT ||--o{ WAIVER : "deviates via authority"

  EVIDENCE_RECORD ||--o{ FACT_CLAIM : "attests value"
  EVIDENCE_RECORD ||--o{ VERIFICATION_RECORD : "supports proof"
  EVIDENCE_RECORD ||--o{ FINDING : "opens / fixes"
  EVIDENCE_RECORD ||--o{ REQUIREMENT : "approval conditions"

  CONNECTIVITY_NODE ||--o{ PORT_NOZZLE : has
  PORT_NOZZLE ||--o{ LINE_EDGE : connects
  LINE_EDGE ||--o{ INLINE_COMPONENT : contains
  LINE_EDGE }o--|| LINE_SPEC : "references"
  INSTRUMENT ||--o{ CONTROL_LOOP : "measures / actuates"
  SHEET_LAYOUT_HINT }o--o{ CONNECTIVITY_NODE : "non-authoritative XY"

  BASELINE ||--o{ GENERATED_VIEW : "stamps version & hash"
  BASELINE ||--o{ EVIDENCE_RECORD : "bound approvals / freeze"
  CALC_BINDING ||--o{ FACT_CLAIM : "derives / checks margin"
```

### Diagram 3: How a Write Flows

```mermaid
flowchart TD
  A["Actor (Agent, Human, or Role-(b) Tool)<br/>CLI / MCP + Bearer Token"] --> B["Optional Preflight:<br/>may-write & simulate"]
  B --> C["Single Commit Gate (commit_gate.py)"]
  C --> D{"Token-Bound Identity &<br/>Authority Table Check"}
  D -->|Deny| X1["Reject (fail-closed)"]
  D -->|Allow| E{"Governance Rules:<br/>Holds, CRs, FR-28 Missing Inputs,<br/>FR-29 Review / SoD, Waiver Authority"}
  E -->|Violation| X2["Reject with Rule Code"]
  E -->|Pass| F{"v3 Data Invariants:<br/>Typed Units, Duplicate-Fact Check,<br/>Req Quality, Evidence Bindings"}
  F -->|Violation| X3["Reject or Flag (per policy)"]
  F -->|Pass| G["Append Canonical JSON Event<br/>to events/events.jsonl<br/>(seq, prev_hash, sha256)"]
  G --> H["Deterministic Materialization<br/>(Entities, Graph, Baselines)"]
  H --> I["Suspect Propagation:<br/>Calcs, Proofs, Evidence,<br/>Approval Conditions, Views"]
```

### Diagram 4: How a Document Is Generated from the Store

```mermaid
flowchart LR
  S[("Materialized Store State")] --> P["Pin Selection:<br/>Signed Baseline OR Named Input Set<br/>(records baseline_id, head_seq, head_hash)"]
  P --> R["Deterministic View Renderer<br/>(Datasheet / Req Spec / RTM /<br/>Line List / Instrument Index / P&ID)"]
  LH["Non-Authoritative Layout Hints<br/>(P&ID sheet XY / routing only)"] -.->|optional, zero eng. meaning| R
  R --> OUT["Rendered Deliverable<br/>(Markdown / JSON / SVG / PDF)"]
  OUT --> ST["Mandatory Provenance Stamp:<br/>baseline_id, event_seq, state_hash,<br/>rendered_at, view_spec_id"]
  ST --> CHK["Staleness Check:<br/>Compare stamp against current head<br/>or target baseline -> Fresh / Stale"]
```

### Diagram 5: Design-Basis Rev A to Rev B Flow

```mermaid
flowchart TD
  R1["Client submits Design Basis Rev A<br/>at Contract Award"] --> R2["Register Controlled Source (Rev A)<br/>SHA-256 hash + Bind to Contract Freeze"]
  R2 --> R3["Extraction Agent:<br/>1 Requirement per Obligation<br/>+ Clause Pointer (doc, rev, sec, page, line, quote, hash)"]
  R3 --> R4["Coverage Report (sections with 0 reqs)<br/>+ Clarification Queries (ambiguous clauses -> Client)"]
  R4 --> R5["Owner Agrees (human only)<br/>+ Client Confirms -> Requirements Baseline 0"]
  R5 --> R6["Design & Verification:<br/>Live Calc Margin OR Version-Bound Evidence<br/>(Independent Verifier)"]
  R6 --> R7["Client issues Design Basis Rev B"]
  R7 --> R8["Clause-by-Clause Diff (Rev A vs Rev B)"]
  R8 --> C1["Changed Clauses -> Flag Linked Reqs + Suspect Proofs"]
  R8 --> C2["New Clauses -> Flag as Uncovered"]
  R8 --> C3["Deleted Clauses -> Propose Deletion (never erase)"]
  C1 & C2 & C3 --> CR["Change Request + Impact Analysis<br/>(Scope Change -> Flag Potential Commercial Change Order)"]
  CR --> CO["Two-Party Sign-Off (Commercial CO if scope changed)<br/>-> Requirements Baseline 1"]
```

### Summary of v3 Decisions Mapped to v2

| # | v3 Decision / Capability | v2.0.0 Status (`dfb1668`) | v3 Status | Concrete Mapping |
|---|---|---|---|---|
| 1 | **Store is the record (fact-once + duplicate-fact check)** | `FieldClaim` (`claims.py`), typed quantities (`quantities.py`), single primary log | **Extended + New** | Reuse `FieldClaim` & `quantities.py`; add canonical `fact_ref` pointers and write-time duplicate-fact detector. |
| 2 | **Documents are generated views with baseline stamps** | `views.py` (14 renderers), `view-spec.schema.json`, `projections/` | **Extended** | Extend `view-spec.schema.json` and renderers with mandatory baseline/seq/hash stamp, staleness verifier, and document-class contracts; forbid storing generated deliverables as primary authorities. |
| 3 | **Contractual handover as signed store freeze** | `baseline.created` event, `handover.py` summary, `approval.recorded` | **Extended** | Extend `baseline.created` with `freeze_kind`, dual-party cryptographic/token sign-off, immutable freeze lock, and rendered handover manifest. |
| 4 | **Full lifecycle (concept through abandonment) & asset continuity** | `stages.py` (`design/specified/purchased/as_built`), `rejected_alternative`, `aliases.py`, bi-temporal `effective_at` | **Extended + New** | Extend stages (`concept`, `as_operated`, `decommissioned`); add concept ranges/option sets; add asset continuity lineage (replace, rerate, rename, left-in-place abandonment) keeping design basis vs as-operated distinct. |
| 5 | **Lossless round-trip per document class & import debt** | `coverage.py` (per-page extraction states), `missing_inputs.py` | **New** | Add document-class round-trip specs, greenfield/brownfield diff scorer, and `import_debt` source-passage ledger paid down to zero. |
| 6 | **Connectivity model (P&ID in SoT, no external P&ID tool)** | None (v2 had flat entities + `refs[]`) | **New** | Add connectivity graph (equipment, nozzles/ports, lines, valves, instruments, connections, loops, line specs) + P&ID/PFD/line-list/instrument-index/C&E renderers + separate non-authoritative sheet layout hints. |
| 7 | **External-system role model `(a)/(b)/(c)` + exceptions** | Partial (`artifacts.py` `$artifact`, MCP/CLI transports) | **New** | Codify external-system registry with mandatory role `(a)` view, `(b)` gate-writing authoring tool, or `(c)` non-engineering/high-volume SoR; evidence documents are the only exception; geometry is store-owned like P&ID data. |
| 8 | **Evidence model (bindings, findings, approval conditions, expiry)** | `$artifact` (`artifacts.py`), `vv.py`, `temporal.py` calibration windows, `issue.raised`/`resolved` | **Extended + New** | Promote `evidence` to first-class entity kind with claim/version/serial/baseline bindings, finding->fix->acceptance lifecycle, approval conditions stored as requirements with human disposition on breach, and pre-expiry alerts. |
| 9 | **Requirements management (5 neutral levels, quality, needs, margins, contradictions)** | `requirement.schema.json` (4 layers), `predicates.py`, `waivers.py`, `vv.py` | **Extended + New** | Replace default layers with 5 neutral authority levels + per-level deviation authority; add write-time quality checks, `stakeholder_need` kind, margin trend tracking, applicability/effectivity, contradiction detector, and full owner-agreed lifecycle. |
| 10 | **Design-basis Rev A -> Rev B storyboard & change orders** | `document` entity, `change_request`, `impact`, `vv.py` suspect | **Extended + New** | Add clause-pointer schema with quote hash, extraction coverage report, `clarification_query`, clause-level Rev A/B diff engine, and commercial change-order linkage. |
| 11 | **Governance (single gate, identity, FR-28, FR-29, change control)** | `commit_gate.py`, `authority.py`, `gov_principals.py`, `missing_inputs.py`, `review.py` | **Reused + Extended** | Reuse gate, identity, FR-28, FR-29, holds, interfaces, CRs; register new v3 event types and entity kinds in `AUTHORITY_TABLE` fail-closed. |

### Design Decisions (2026-12-30)

The project's agents settled these decisions on 2026-12-30, informed by a discussion with the maintainer about how typical physical engineering projects work. The branch's commit history records how the draft evolved.

| Topic | Decision | Where Specified |
|---|---|---|
| **Mechanism vs. policy** | Store supplies mechanism; project procedures (approval matrices, escalation rules, revision labels) are ingested as versioned project data enforced by the gate, mutable only via `policy.updated` SoD, with clearly marked default templates. | Overview, `INV-17`, §3.2, §3.5, §3.8 |
| **Q1 — Duplicate-fact keys** | Registered, extensible list of property classes; also flag any unregistered value referenced by >= 2 records; store-wide collision audit + gated merge (`fact.merged`) recording who merged what. | §3.1, `INV-02` |
| **Q2 — Deviation authority** | Never hard-coded; driven by project approval matrix keyed by deviation type, phase, authority level, discipline, and value thresholds, with a default source-owner fallback template. | §3.8, `INV-12` |
| **Q3 — Provisional work & blocking** | Work proceeds until truly blocked; placeholders, assumptions, and open `import_debt` mark values `provisional` and propagate downstream with root-item pointers; graph-computed blast radius drives root-cause tickets and escalation; handover requires zero provisional items unless project policy explicitly accepts them. | §3.5, `INV-14` |
| **Q4 — Revisions & access tracking** | No per-change revision numbers (event log holds history); project-defined milestone labels only; extend v2 HTTP audit log with per-principal view access tracking for "changes since I last viewed" grouped by cause. | §3.2, §3.6, `INV-03`, `INV-05` |
| **Q5 — First slice** | Slice 1 covers design-basis ingestion, revision comparison, and replacing assumptions with vendor data; Slice 2 covers P&ID connectivity, generated-document render checks, and a since-last-viewed change view; broader testing follows once v3 matures. | §7 |

---

## 1. Goals and Non-Goals

### 1.1 Goals

1. **Single-entry physical engineering record.** Eliminate manual synchronization of engineering values across datasheets, calculations, schedules, specifications, and P&IDs by storing each fact once and generating all document views from the store.
2. **Full-asset lifecycle continuity.** Track a physical asset continuously from initial concept ranges and down-selected options through FEED, detailed design, procurement, construction, as-built, operations (rerates, replacements, renames), and decommissioning/abandonment.
3. **Verifiable contractual and regulatory traceability.** Bind requirements to exact source clauses, bind proofs to live calculations or version-pinned evidence, bind approvals to reviewed baselines and explicit conditions, and execute contractual handover as a two-party signed store freeze.
4. **Measurable lossless round-trip.** Define per-document-class regeneration tests so greenfield generation and brownfield ingestion are verified quantitatively rather than assumed.
5. **Zero-dependency core preserved.** Keep core `sot_pkg/` pure Python 3.10+ stdlib (preserving `test_stdlib_only_imports` and `sot_pkg/` module discipline from `AGENTS.md`). Optional renderers (e.g., SVG/PDF P&ID layout or PDF export) may emit standard text formats (SVG, HTML, Markdown, JSON, CSV) using stdlib alone, with external format converters kept strictly outside the core store.

### 1.2 Non-Goals

1. **Not a traditional interactive CAD GUI.** 3D piping/equipment models and plot-plan geometry follow the same rule as P&ID data: the store owns the spatial data (equipment envelopes, nozzle coordinates, routes, members), and 2D/3D views are rendered from it. Until the Phase 5 spatial model is built, a CAD tool may author geometry only as a Role (b) tool writing through the gate with no private authoritative copy; the end state removes the need for a CAD authoring tool.
2. **Not a process historian, ERP, or CMMS replacement.** High-volume time-series telemetry, purchase-order accounting/costs, and maintenance work-order logs remain in their respective Role `(c)` systems of record. The store extracts only the engineering facts that matter (e.g., as-operated duty envelope, delivered serial number, failure event triggering an MOC) with a pointer back to the source record.
3. **Not a general document management system (DMS).** Static narrative documents and superseded PDFs are not stored as primary authorities. Only evidence records (signed contracts, vendor certificates, regulator approvals, inspection photos, controlled client inputs) are stored as content-addressed artifacts. 3D and plot-plan geometry are store data, not files.
4. **Not proven against a determined adversary.** Consistent with `CHANGELOG.md` (2.0.0) and `docs/security/KNOWN-ISSUES.md`, v3 inherits v2's commit-gate governance, which stops cooperative mistakes and all previously reported bypasses, but has open Round 5 findings (items 2–7 in `docs/security/KNOWN-ISSUES.md`) and is not claimed to be adversarially hardened. The clean-room kernel (`kernel/STATUS.md` on `kernel/cleanroom`, paused after Round 8) is a separate track and is not a prerequisite for v3's data-architecture work.

---

## 2. Full Physical Engineering Workflow & Touchpoint Model

The store and its single commit gate sit at the center of the physical engineering workflow. Every internal component and external system interacts with the store as a client.

### 2.1 External-System Role Taxonomy

By default, every external system is a view of the store: any external system with no registered role is treated as read-only (writes are rejected), and registering a system without a role is rejected. Registered external systems authenticate as token-bound principals (bound to `external_system` in the principals registry): every write made under that identity passes through the Role `(a)/(b)/(c)` gate checks regardless of which CLI or MCP command produced it. `external_system` is derived from the authenticated principal and never trusted from a payload; any payload claiming an `external_system` that does not match the authenticated principal is rejected. Every external system must be registered in the store manifest (`manifest.external_systems[]`) with **exactly one** of three roles:

- **Role `(a)` — Generated view:** Receives stamped read-only outputs rendered from the store (e.g., document control transmittals, procurement technical specifications, CMMS equipment master records, regulator submittal packs). May never mutate engineering facts locally and treat them as authoritative.
- **Role `(b)` — Authoring tool writing through the gate with no private copy:** Reads authoritative engineering attributes (tags, sizes, ratings, design conditions) from the store and writes any attribute changes back through the single commit gate (e.g., 3D CAD / plot-plan tools). Holds no private authoritative copy of engineering facts.
- **Role `(c)` — System of record for non-engineering or high-volume data:** Owns non-engineering or high-volume records that the store references but does not copy (process historian time series, procurement purchase orders and costs, CMMS work-order history). The store records only the engineering facts derived from it (as-operated duty, delivered serial number, failure triggering a design change) with an explicit pointer back to the source record.

**Only one exception exists outside store-owned facts (evidence); geometry is listed here to make clear it is not one:**
1. **Evidence documents:** Signed contracts, regulator approvals, vendor test certificates, inspection photos, and controlled client input documents (stored as hash-addressed evidence records; attested values extracted into store facts).
2. **3D and plot-plan geometry are not an exception.** They are handled like P&ID data: the store owns the geometry, views are rendered, and any CAD tool used before Phase 5 is a Role `(b)` authoring tool writing through the gate with no private copy.

*(Note: P&ID tools are intentionally absent. P&ID engineering data is stored natively in the SoT connectivity model and rendered on demand.)*

### 2.2 Touchpoint Matrix

| Touchpoint | Direction | Interface | External Role | v2 Status | v3 Change |
|---|---|---|---|---|---|
| **Client Design Basis (Rev A / Rev B)** | Attaches evidence; imports clauses | File import (`$artifact`) + CLI/MCP | Evidence exception | Extended (`document`, `artifact`) | New controlled-source registration, clause-pointer extraction, Rev A/B diff |
| **Codes & Standards** | Attaches evidence; imports clauses | File import + CLI/MCP | Evidence exception | Partial (`evidence.kind=standard`) | Bound to authority level `codes_and_standards` with clause pointers |
| **Vendor Data & Certificates** | Attaches evidence; writes attested facts through gate | File import + CLI/MCP | Evidence exception | Partial (`artifacts.py`, `stages.py`) | Serial-bound evidence entity, attested `FieldClaim` sourcing, assumption replacement |
| **Field & Inspection Data** | Attaches evidence; writes findings & as-built stages through gate | File import + CLI/MCP | Evidence exception | Partial (`issue.raised`, `stages.py`) | Finding -> fix evidence -> reviewer acceptance lifecycle |
| **Operating Data (Historian extract)** | Writes extracted operating facts + external pointer through gate | CLI/MCP import | From Role `(c)` | Partial (`temporal.py`) | `as_operated` stage + Role `(c)` source pointer (no raw time-series copy) |
| **Extraction Agent** | Reads source passages; writes proposed requirements & import debt through gate | MCP (`lean`/`full`) | Internal client | Extended | New clause-pointer tools, coverage report, clarification query creation; cannot `agree` |
| **Design Agent** | Reads context-pack/graph; writes proposed entities, connectivity, & CRs through gate | MCP / CLI | Internal client | Reused + Extended | Connectivity graph writes, duplicate-fact preflight, stage writes |
| **Calculation Agent** | Reads pinned input sets; binds & records deterministic calc runs through gate | MCP / CLI | Internal client | Reused (`calcs_dag.py`) | Margin trend recording, live-calc verification proofs |
| **Calculators & Simulators** | Reads pinned `input_set` snapshot (and full or simplified store geometry in Phase 5); writes `calc.run_recorded` through gate | Calc binding (`binding.schema.json`) | Internal client | Reused (`calcs_dag.py`, `set_bindings.py`) | Extended with margin evaluation against requirements; Phase 5 adds geometry-based CFD/FEA bindings with versioned simplification derivations |
| **Human Review & Approval Queue** | Reads queue; writes `review.*`, `requirement.agreed`, `waiver.granted`, `baseline.created` through gate | CLI / MCP (token-bound human) | Internal client | Reused + Extended (`review.py`, `review_queue.py`) | Adds requirement agreement, clarification disposition, finding acceptance, approval-condition disposition, two-party freeze sign-off |
| **Generated Views & Documents** | Reads pinned baseline/input set; emits stamped outputs | Generated output (`views.py`) | Internal projection | Extended | Mandatory baseline/seq/hash stamp, staleness verifier, per-class round-trip checks |
| **P&ID & Schematic Renderer** | Reads connectivity graph + non-authoritative layout hints; emits P&ID, PFD, line list, instrument index, C&E | Generated output (new) | Internal projection | **New** | Replaces external P&ID tool; deterministic SVG/JSON/MD views from one graph |
| **3D CAD & Plot-Plan Tools** | Reads tags/sizes/ratings/geometry; writes attribute and geometry edits through gate | MCP / CLI / adapter | **Role `(b)`** | **New** | Geometry and attributes both written through the commit gate; never a private copy |
| **Document Control (DMS)** | Receives stamped generated deliverables; archives evidence PDFs | Generated output + file ref | **Role `(a)`** (+ evidence archive) | **New** | Transmittal register of stamped views; never authoritative over store |
| **Procurement System** | Receives generated technical specs `(a)`; owns POs & commercial costs `(c)` | Generated output / pointer | **Role `(a)`** (specs) & **Role `(c)`** (POs/costs) | **New** | Store emits specs; PO number & delivered serial referenced back as pointer/fact |
| **Maintenance System (CMMS)** | Receives generated equipment master `(a)`; owns work-order history `(c)` | Generated output / pointer | **Role `(a)`** (equipment) & **Role `(c)`** (work orders) | **New** | Store emits equipment/tag records; failure triggering MOC references CMMS WO ID |
| **Process Historian** | Referenced only; never copied into store | Pointer URI / query ref | **Role `(c)`** | **New** | Store holds only attested `as_operated` envelope facts with historian query pointer |
| **Regulators & Contractual Parties** | Receives frozen baseline handover packs; supplies signed approvals & freezes | Generated output + evidence intake | **Role `(a)`** (+ evidence intake) | Extended | Two-party signed baseline freeze; approval conditions parsed into requirements |

*(Clarification on dual-function enterprise suites such as Procurement and CMMS: the external-system registry registers the **technical-spec / equipment-master feed** as a Role `(a)` view endpoint and the **commercial PO / work-order ledger** as a separate Role `(c)` system-of-record endpoint so every registered endpoint has exactly one role.)*

### 2.3 Geometry-Based Calculators (CFD, FEA, and Similar)

Calculators that operate on physical geometry (CFD, FEA, pipe-stress, and similar solvers) consume either full store geometry or a simplified geometry derived from it:

- **Simplification is a recorded, versioned derivation:** The simplification record pins the exact source geometry version and lists every removal and idealization explicitly (e.g., small fittings dropped, a nozzle treated as rigid, symmetry planes applied). Mesh and solver setup are generated deterministically from that derivation—never maintained as hand-kept copies.
- **Results return as calc results:** Outputs commit via `calc.run_recorded`, bound to the source geometry version, the simplification derivation ID/version, and the operating/load inputs, and feed directly into requirement verification and margin tracking.
- **Invalidation follows what the simplification kept:** A geometry change touching any retained feature flips the calc result (and dependent proofs) to `suspect` and requires a rerun. A geometry change touching only dropped features leaves the calc result `valid`, with the ignored geometry change logged against the result for audit.

---

### 2.4 External Model Bindings (Simulators, Client-Mandated CAD, and Other Tools That Keep Their Own Files)

Some tools keep their own files and are run by hand or through an MCP adapter: a process simulator case, or, when a client requires it, CAD drawings, 3D models, or deliverables produced in the client's own tools instead of rendered by the store. They are allowed near term as **bound external models**, never as a second record:

1. **Register the model.** The model file is registered as a `$artifact` (content hash) with a binding that maps each model input and output to a store field (e.g., feed composition, column pressure, exchanger duty). The store remains the owner of every mapped value.
2. **Push.** Before a run, the store exports the pinned `input_set` values for the mapped inputs (by MCP or as a generated input sheet for a manual run), stamped with `(baseline_id, event_seq, state_hash)`.
3. **Pull.** After the run, results come back through the commit gate as `calc.run_recorded`, carrying the input stamp, the model file hash, and a read-back of the model's actual input values. Manual and MCP runs use the same contract; only the transport differs.
4. **Drift check (deterministic).** On pull, the read-back inputs are compared with the store values at the stamp. A mismatch (someone edited the case file directly) rejects the result or records it as provisional with the differing inputs listed, so the private copy cannot silently become authoritative.
5. **Staleness.** When any mapped store input changes, results from that binding go `suspect` and propagate provisional flags downstream (Q3 rules) until a rerun is pulled. Unmapped internal settings (thermo package, convergence options) are recorded as binding metadata; changing them is a model-file change with a new hash. When a binding's model file is re-registered with a new hash, every result pulled under the old hash flips to `suspect` until it is re-run, and that model-hash change propagates downstream exactly like a mapped-input change (downstream calcs and deliverables become provisional/suspect).

6. **Project choice, not a fixed rule.** Store-rendered views are the default. A project's procedures (INV-17) can register any tool or deliverable class as a bound external model instead, for example when a client wants drawings kept in their CAD system. Content the store doesn't model (drawing linework, annotation layout) stays in the bound file, tracked by hash; every engineering value on it is mapped, checked for drift, and owned by the store. A project can move a deliverable class from external to store-rendered later without losing history.

This is the flexibility hook; it does not create a second record, because the store owns every mapped value and the external file holds only what the store doesn't model.

## 3. Data Model (Entities, Events, and v2 Mapping)

In v2.0.0 (`dfb1668`), the store has **34 event types** (`schemas/event.schema.json`) and **18 entity kinds** (`schemas/entity.schema.json`), all folded deterministically into materialized state (`entities/`, `input-sets/`, `bindings/`, `views/`). v3 keeps the single append-only SHA-256 hash-chained log (`events/events.jsonl`) as the sole primary record and extends the schema cleanly.

### 3.1 Fact-Once Store & Duplicate-Fact Check (Decision 1)

- **Reused from v2:** `FieldClaim` (`sot_pkg/claims.py`), canonical typed quantities (`sot_pkg/quantities.py`: `{v, unit, tol?, unc?, atm_ref?}` with SI normalization and dimension checks), and `field_provenance` (`basis`, `sources[]`, `competing[]`).
- **New in v3 — Canonical Fact Reference (`$fact_ref`):** Any entity field that needs to display or use another entity's fact stores a reference instead of copying the value:
  ```json
  {"$fact_ref": {"entity": "equipment.c-101", "field": "design_pressure", "stage": "design"}}
  ```
  `unwrap_stage_value()` / `resolve_fact()` dereferences `$fact_ref` at read, calc, predicate, and view-render time (with cycle detection).
- **New in v3 — Duplicate-Fact Checker, Registered Property Classes & Gated Merge (`sot_pkg/fact_once.py`):**
  - **Registered property classes:** `semantic_key` (`(asset_or_stream_scope, property_class, operating_case, stage)`) is enforced across a registered, extensible list of physical engineering property classes *(Slice 1: `asset_or_stream_scope` is keyed by explicit `fact_scope` / `asset_scope` / `stream_scope` / `scope` / `service` fields on the entity)* (design pressure, design temperature, operating pressure/temperature, flow rate, composition, pressure/flange ratings, material class, nozzle size, duty, etc.) maintained in project policy and grown over time.
  - **Unregistered-value fan-out check:** Even outside registered property classes, any unregistered literal value referenced or repeated across 2 or more records is flagged as a candidate duplicate so shared facts cannot proliferate silently.
  - **Store-wide collision audit & gated merge (`fact.merged` event, NEW):** Agents can run `sot.py fact audit` to list all duplicate-fact collisions store-wide and resolve each through a gated `fact.merged` write that collapses duplicates into one canonical owning fact plus `$fact_ref` pointers on all consumers, permanently recording who merged what and why.
  - Policy knob `duplicate_fact_policy`: `"error"` (default on v3 stores) or `"warn"` (during brownfield migration).
  - **Explicit non-duplicates:** Coexisting lifecycle stages of the same field (`concept`, `design`, `as_built`, `as_operated`) and distinct operating cases (`normal`, `minimum`, `peak`, `upset`) are NOT duplicates; they are distinct dimensions of one fact envelope.

### 3.2 Generated Views & Staleness Stamps (Decision 2)

- **Reused from v2:** `schemas/view-spec.schema.json`, `sot_pkg/views.py` (14 renderers including `requirements`, `traceability`, `schedule`, `status_board`, `assumptions`, `suspect`, `baselines`).
- **Extended in v3 — View Spec & Mandatory Stamp:**
  - `view.defined` / `view.updated` gain `document_class` (e.g., `requirements_spec`, `traceability_matrix`, `equipment_datasheet`, `line_list`, `instrument_index`, `cause_and_effect`, `pid_sheet`, `pfd_view`, `calc_sheet`, `handover_manifest`) and `baseline_ref` (optional pinned baseline ID; if omitted, renders from `@head` and marks output `UNBASELINED DRAFT`).
  - Every rendered view carries a machine-readable and human-visible **Provenance Stamp**:
    ```json
    {
      "store_id": "toy-store",
      "view_id": "view.req_spec",
      "document_class": "requirements_spec",
      "baseline_id": "baseline.req-0",
      "event_seq": 142,
      "state_hash": "sha256:...",
      "rendered_at": "2026-12-30T19:45:00-06:00",
      "status": "BASELINED"
    }
    ```
  - **New CLI/MCP command:** `sot.py view verify-stamp <file-or-stamp-json>` compares the stamp's `baseline_id`, `event_seq`, and `state_hash` against the current store and reports `FRESH`, `STALE (N newer events / superseding baseline)`, or `TAMPERED (hash mismatch)` *(Slice 1 renders stamped `requirements_spec`, `traceability_matrix`, and `equipment_datasheet`; Slice 2 adds stamped SVG `pid_sheet`, `line_list`, `instrument_index`, deterministic `view fit-check`, `view mark-viewed`, and `view diff-since-viewed`)*.
  - **Anti-hoarding rule:** `document` entities in v3 are restricted to controlled external inputs (client BoD, standards) and evidence records. Registering a generated view output back into the store as an authoritative `document` is rejected by the commit gate (`FR-30.generated_view_not_authority`).
  - **No per-change revision numbering; milestone-only labels:** The append-only event log (`seq`, `event_id`, `state_hash`) already holds exact history. Revision labels (`Rev A`, `IFC 1`, etc.) are project-specific policy data (with a clearly marked default template) applied only at project-defined milestones—ideally major handover freezes—never bumped on every individual edit.
  - **Per-principal access tracking & "changes since I last viewed" (extends v2 HTTP audit log):** The store records when each authenticated principal last viewed each view (`view.accessed` / extended audit log). Any human or agent can query `sot.py view diff-since-viewed <view_id>` ("show the changes to PFD 123 since I last viewed it"), returning every change to objects on that view since their last access, grouped by cause (`change_request`, `commercial_co`, root provisional/blocking item, `vendor_update`, or `layout.updated`) with full field-level details on demand.
  - **Deterministic Render-Fit Checks (all generated views, including P&IDs, datasheets, and tables):**
    - Every rendered label, datasheet field, or table cell has a bounding box defined in its presentation hints with a fixed font and maximum width.
    - On every render, text is measured using deterministic font metrics (no heuristic or LLM-guessed sizing).
    - Three mandatory checks run automatically: **(1) Box fit** (text fits within its bounding box without clipping or unpermitted overflow), **(2) Collision-free** (text box does not overlap other labels, symbols, or lines), and **(3) Sheet bounds** (box stays within printable sheet/page margins). Datasheet fields and multi-column table overflow receive the exact same checks.
    - **Zero-agent fast path:** If all checks pass, the document renders deterministically with no agent invoked.
    - **Targeted layout issue on failure:** Any failure opens a structured layout issue naming the exact object ID, the overflow amount (e.g., `+14.2 pt` horizontal), and the colliding object/boundary ID. An agent adjusts **only** that presentation hint (logged as `layout.updated`, exempt from engineering CRs), and the render-fit check reruns until clean.

### 3.3 Contractual Handover as a Signed Store Freeze (Decision 3)

- **Reused from v2:** `baseline.created` event, `approval.recorded` event, `sot_pkg/handover.py`, FR-28 missing-input baseline block (`FR-28.missing_input_blocks_baseline`).
- **Extended in v3 — Signed Freeze Baselines:**
  - Extend `baseline.created` payload with:
    - `freeze_kind`: `"internal_gate" | "requirements_baseline" | "contract_freeze" | "handover_freeze" | "decommissioning_freeze"`
    - `required_parties[]`: list of party IDs (e.g., `["owner", "contractor"]` or `["seller", "buyer"]`) that must sign before the freeze becomes `effective`.
    - `bound_sources[]`: controlled external documents (e.g., Design Basis Rev A) hashed and bound to this freeze.
    - `rendered_deliverables[]`: manifest of `(view_id, document_class, output_sha256)` rendered from this exact freeze.
  - **New event:** `baseline.signed` — recorded by a token-bound human principal representing one of `required_parties[]`, binding their signature to `(baseline_id, state_hash, manifest_hash)`. A two-party freeze transitions from `pending_signatures` to `frozen` only when all `required_parties[]` have signed the identical `state_hash`.
  - Once `frozen`, the baseline snapshot is immutable; any post-freeze change requires a `change_request` (and commercial change order if contractual scope changes).

### 3.4 Full Lifecycle & Asset Continuity (Decision 4)

- **Reused from v2:** `sot_pkg/stages.py` (`{governing, stages}` envelope), `rejected_alternative` entity kind (`sot_pkg/gov_rules.py`), `sot_pkg/aliases.py` (`aliases[]`), bi-temporal `effective_at`/`effective_until` (`sot_pkg/temporal.py`).
- **Extended in v3 — Lifecycle Stage Vocabulary:**
  - Default `manifest.lifecycle_stages` expands from 4 stages (`design`, `specified`, `purchased`, `as_built`) to 7 stages:
    `["concept", "design", "specified", "purchased", "as_built", "as_operated", "decommissioned"]`
  - **Design basis vs. as-operated separation:** `design` (governing design basis) and `as_operated` (attested operating values from Role `(c)` historian/field) coexist in the same field envelope and are never overwritten by one another. Requirements and predicates specify which stage they check (defaulting to `design` for design verification and `as_operated` for operating-envelope monitoring).
- **New in v3 — Concept Evaluation Structures:**
  - **Range values in `concept` stage:** Typed quantities allow explicit concept ranges `{"min": ..., "max": ..., "nominal"?: ..., "unit": "..."}` during `concept` stage; gate transition to `design` requires narrowing ranges to point values (with tolerance) or recording an open hold / `missing_input`.
  - **Option sets (`option_set` entity kind, NEW):** Groups competing concept alternatives (`options[]`, evaluation criteria, gate target). Selecting one option at a gate automatically requires recording `rejected_alternative` entities (reused from v2) with documented reasons for every unselected option before the gate baseline can freeze.
- **New in v3 — Asset Continuity & Lineage:**
  - Every physical asset has a permanent, opaque **Asset Identity** (`asset_id`, e.g., `asset.00042`) separate from its human-facing **Tag** (e.g., `C-101`, stored in `data.tag` + `aliases[]`).
  - **New events:**
    - `asset.renamed` — updates active `tag`, appends prior tag to `aliases[]` with `effective_until`, preserves all historical refs and links without breaking traceability.
    - `asset.replaced` — links `old_serial` (retiring/removed) to `new_serial` on the same `asset_id` (or successor `asset_id`), keeping all serial-bound vendor certificates attached to `old_serial` and flagging missing certificates for `new_serial` as open `missing_input` items.
    - `asset.rerated` — records a governed rerate under an approved `change_request` (MOC), updating `design` basis values while preserving prior design basis in history and flagging bound calculations, proofs, and approvals as suspect.
    - `asset.decommissioned` — transitions asset to `decommissioned` stage and records **abandonment disposition**: `"removed" | "left_in_place_inerted" | "left_in_place_buried" | "transferred"`, including exact residual inventory, isolation/blinding points, location reference, and regulatory sign-off evidence.

### 3.5 Lossless Round-Trip & Temporary Import Debt (Decision 5)

- **Reused from v2:** `sot_pkg/coverage.py` (per-page extraction states), `sot_pkg/missing_inputs.py`.
- **New in v3 — Document-Class Round-Trip Contracts:**
  - Each `document_class` declares a **round-trip contract** defining:
    - Required structured fields (tags, quantities, units, clauses, notes, title block, revision history).
    - **Greenfield rule:** Generate the document from the store; modify a store fact; regenerate; verify the change propagates everywhere and non-target content is byte-stable.
    - **Brownfield rule:** Ingest an existing document into the store, then regenerate it from the store and run a structured diff (`sot.py roundtrip diff <source> <regenerated>`) measuring **recovery rate** (facts/clauses recovered vs. lost). Content held only as `import_debt` counts as "held, not recovered": the diff reports fully modeled, debt-held, excluded, and lost as separate counts. Content explicitly excluded as non-engineering at import gets its own `excluded` count with a recorded reason (neither lost nor open debt).
- **New in v3 — Temporary Import Debt, Provisional Propagation & Blast-Radius Escalation (`import_debt` entity kind + `sot_pkg/provisional.py`):**
  - Any content in an ingested brownfield document that the current store schema cannot yet model is recorded as an `import_debt` item holding a linked source passage (`{doc_id, rev, page, span_text, quote_sha256}`, `reason`, `target_schema_item`, `status: "open" | "modeled" | "excluded_non_engineering"`). It is temporary debt to be paid down to zero—never a permanent storage bucket.
  - **Work proceeds until it truly cannot (`provisional` vs. `blocked`):** Placeholders, undispositioned assumptions, and open `import_debt` mark affected store values as `provisional` rather than halting work prematurely. `provisional` status is multi-root and propagates automatically across the dependency graph to every downstream calculation, drawing, and deliverable: provisional roots and dependency edges are scoped at the field level (`entity.field`, with entity-level fallback when no field is given) so a calc or deliverable inherits only roots on the fields it actually reads and clears when those roots clear; an item stays provisional until every active root cause on it is cleared, and provisional status lists each active root. A **true block** (such as a hard safety/regulatory hold or missing mandatory input that prevents computation) marks everything downstream `blocked` with the same root-item pointer.
  - **Graph-computed blast radius & project-policy escalation:** The store computes **blast radius** directly from the dependency graph: downstream item count, affected deliverables, and proximity to the next project gate. Escalation follows the project's versioned escalation rules (with a clearly marked default template) keyed to blast radius and project phase.
  - **Root-cause ticket grouping & matrix routing:** Provisional and blocking items emit priority/severity tickets grouped by **root cause** (so one human decision clears all dependent downstream items), sorted by blast radius. Low-severity tickets route through the project approval matrix to discipline leads to prevent human review bottlenecks.
  - **Handover gate rule:** A `handover_freeze` requires zero `provisional` items (including open `import_debt`, assumptions, and placeholders) within its scope, unless the project's versioned policy rules explicitly accept specific provisional items.
- **Drawings:** For P&IDs, the store owns 100% of engineering content via the connectivity model (Section 3.6). 3D models and plot plans are handled the same way: the store owns both the engineering attributes and the geometry, and drawings are rendered views.

### 3.6 Connectivity Model — Native P&ID in the SoT (NEW in v3)

There is no external P&ID authoring tool. P&ID engineering content is stored directly in the store as a typed connectivity graph, and sheets/lists are generated views.

- **New entity kinds:**
  - `equipment` (or existing `system`/`assembly` tagged as connectivity node): owns `nozzles[]` (`port_id`, `size`, `rating`, `facing`, `service`).
  - `process_line`: `line_number`, `from_port`, `to_port`, `line_spec_ref`, `nominal_size`, `fluid_service`, `insulation`, `heat_tracing`, `inline_components[]` (ordered list of valves, reducers, blind flanges, relief devices).
  - `line_spec`: piping material class (`class_code`, `material`, `corrosion_allowance`, `pressure_rating`, `temp_limits`, `nde_class`). Referenced by `process_line` via `$fact_ref`—never copied onto each line.
  - `valve`: tag, type (gate, globe, check, control, PSV), fail position, size/rating (referenced from line/spec unless reducer-bounded).
  - `instrument` *(Reused from v2 `schemas/entity.schema.json`, extended)*: tag (ISA-5.1), function, measured variable, `connected_to` (line or nozzle), `loop_ref`, `calibration_window` (reused from v2 `temporal.py`).
  - `control_loop`: `loop_id`, `sensors[]`, `controller`, `final_elements[]`, `interlocks[]` (cause-and-effect rows: trigger condition, action, SIL/trip tier).
- **New event:** `connectivity.linked` / `connectivity.unlinked` (or validated inside `entity.created`/`entity.revised` with graph-integrity checks at the commit gate).
- **Generated views from the single connectivity graph:**
  1. **P&ID sheet** (SVG/JSON)
  2. **PFD-level view** (collapsed by major equipment & process stream)
  3. **Line list** (table of every `process_line` with dereferenced `line_spec` properties)
  4. **Instrument index** (table of every `instrument` and `control_loop`)
  5. **Cause-and-effect (C&E) table** (derived from `control_loop.interlocks[]`)
- **Non-authoritative layout hints (`sheet_layout_hint`, NEW, logged presentation metadata):**
  - **Generated once and persisted:** Initial sheet layout is generated once and persisted; it is never regenerated from scratch on subsequent renders.
  - **Keyed by stable internal object IDs, never tags:** Every symbol position `(x, y)`, orientation, and polyline bend point is keyed by the object's immutable internal ID (e.g., `asset.00042`, `inst.00108`), never by its human-facing tag. A tag rename (`asset.renamed`) or any attribute edit (such as a `line_spec` change) re-renders immediately with zero layout edits.
  - **Topology-only layout work + no-missing-object invariant:** Only a topology change (adding or reassigning an object on a sheet) creates layout work. Any connectivity object assigned to a sheet without a persisted position is flagged by an invariant (`INV-05`), so nothing can silently go missing from a drawing. An agent places only the newly added object while all existing object coordinates remain fixed.
  - **Logged presentation events, exempt from engineering change control:** Layout edits are appended as presentation events (`layout.updated`), subject to light presentation review only, and exempt from engineering change requests (`change_request`) and engineering suspect propagation. They carry **zero engineering meaning**.
  - **Milestone-only sheet labels & since-last-viewed diffs (no per-change sheet revision):** Consistent with §3.2, P&ID sheets do not bump revision numbers on every edit (nor carry sub-revisions for layout tweaks). The event log tracks exact history, project policy applies revision labels only at defined milestones (e.g., handover freezes), and per-principal access tracking (`diff-since-viewed`) surfaces all engineering and presentation changes to a sheet since the viewer last opened it, grouped by cause.

### 3.7 Evidence Model (Decision 6)

- **Reused from v2:** `sot_pkg/artifacts.py` (`$artifact` with `sha256`, `uri`, `mime`, `bytes`), `sot_pkg/vv.py` (independent `vv.recorded`), `sot_pkg/temporal.py` (calibration validity windows and `calibration.drift_discovered`), `issue.raised` / `issue.resolved`.
- **New in v3 — First-Class `evidence` Entity Kind & Lifecycle:**
  - `evidence` entity fields:
    - `artifact`: canonical `$artifact` (`sha256`, `uri`, `mime`, `bytes`)
    - `evidence_type`: `"signed_contract" | "vendor_test_cert" | "regulator_approval" | "inspection_photo" | "calibration_cert" | "client_source" | "lab_report"`
    - `claim`: plain-language statement of what this evidence supports
    - `bindings[]`: exact version-pinned targets — `{kind: "entity_version", entity_id, version, fields[]}` | `{kind: "asset_serial", asset_id, serial_number}` | `{kind: "baseline", baseline_id, state_hash}`
    - `valid_from`, `expires_at`, `warn_before_days` (for expiring calibrations, permits, certifications)
    - `approval_conditions[]`: references to `requirement` entities extracted from a regulator/client approval
    - `state`: `"active" | "suspect" | "expired" | "superseded" | "revoked"`
  - **Attested values rule:** Evidence never holds a design or measured value that the store does not own. Any value attested by a certificate or report is written as a store `FieldClaim` with `field_provenance.basis = "measured"` (or `"cited"`) pointing to the `evidence` entity ID.
  - **Inspection Finding Lifecycle (`finding` entity kind, NEW; replaces informal `issue` for field non-conformances):**
    - `finding.opened` — attaches opening evidence (e.g., inspection photo), binds to affected asset/entity version.
    - `finding.fix_submitted` — attaches corrective-action evidence (e.g., post-repair photo / NDE report). Both opening and fix evidence are retained permanently.
    - `finding.accepted` — token-bound independent human reviewer (not the submitter) accepts the fix; only then does the finding close. Open findings block handover freeze and affected `Verified` transitions.
  - **Bound-value change & suspect propagation:** Any revision to a bound entity field or baseline flags the `evidence` record `suspect` (and cascades to any `vv.recorded` proof citing it).
  - **Approval conditions & human disposition (`approval.dispositioned`, NEW event):**
    - Conditions attached to a `regulator_approval` are stored as `requirement` entities (`authority_level = "regulation"`).
    - If a design change stays within all approval-condition requirements AND touches only items covered by the approval's bound baseline, the approval remains `active`.
    - If a change violates an approval condition OR modifies an entity outside the approval's covered scope, the approval flips to `suspect (disposition_required)` and blocks affected gate/issue transitions until a token-bound human records `approval.dispositioned` with one of: `"still_covered"` (with written rationale), `"amend"`, or `"resubmit"`.
  - **Pre-expiry alerting:** `sot.py validate` and `discover` flag any active evidence within `warn_before_days` of `expires_at` (`expiring_soon`), and flag `expired` past `expires_at` (invalidating dependent proofs).
  - **Equipment replacement & serial binding:** Certificates bound via `asset_serial` remain attached to the old serial number when `asset.replaced` runs; they never silently transfer to the replacement serial.

### 3.8 Requirements Management (Decision 7)

- **Reused from v2:** `schemas/requirement.schema.json` (layered override resolution, declarative `constraints[]` predicates, `verification_plan[]`, `verification_method`), `sot_pkg/predicates.py` (unit-aware tolerance/uncertainty checks), `sot_pkg/vv.py` (independent verifier `vv.recorded`), `sot_pkg/waivers.py` (scoped waivers).
- **Extended in v3 — Five Neutral Authority Levels & Project-Data Deviation Matrix:**
  - Replace v2's 4 default layers (`regulatory`, `policy`, `owner`, `delivery`) with 5 neutral physical engineering authority levels (lowest to highest precedence; stricter always wins; floor levels enforce hard rejection): `regulation`, `codes_and_standards`, `company_standards`, `project_basis_of_design`, `discipline_criteria`.
  - **Nothing is hard-coded:** Deviation authority is governed by the project's ingested deviation procedure and approval matrix (versioned project data, mutable only via `policy.updated` SoD), keyed by `(deviation_type, phase, authority_level, discipline, value_thresholds)`.
  - **Default fallback template** *(used only when a project supplies no approval matrix; clearly marked as default template)* routes each deviation to the owner of the requirement's source:

    | Precedence | Authority Level | Floor? | Default Template — Who May Grant a Deviation |
    |---|---|---|---|
    | 1 (highest) | `regulation` (code adopted into law or permit) | Yes (hard floor) | Authority Having Jurisdiction (AHJ), or a published code case / official code interpretation (with external evidence) |
    | 2 | `codes_and_standards` (standard invoked in contract) | Yes (code floor) | Client (token-bound human principal) |
    | 3 | `company_standards` | Configurable | Company Standard Owner (token-bound human principal) |
    | 4 | `project_basis_of_design` | No | Both Client and Contractor (two-party sign-off) |
    | 5 (lowest) | `discipline_criteria` | No | Lead Discipline Engineer (token-bound human principal) |

  - `waiver.granted` (reused from v2, extended) evaluates the active project approval matrix (or fallback template) for the requirement's `(deviation_type, phase, authority_level, discipline, value_thresholds)` and rejects under-authorized attempts (`FR-31.insufficient_waiver_authority`).
- **New in v3 — Stakeholder Needs vs. Requirements:**
  - New entity kind `stakeholder_need`: captures high-level owner/client/regulator intent (e.g., "Operate unattended 24/7 with remote monitoring").
  - **Validation** checks that requirements satisfy `stakeholder_need`s; **Verification** checks that the physical design satisfies `requirement`s. Keeping them distinct prevents unmeasurable needs from masquerading as verifiable requirements.
- **New in v3 — Write-Time Requirement Quality Checks (`sot_pkg/req_quality.py`):**
  - Every `requirement` write is checked at the commit gate for:
    1. **Singular:** One obligation per requirement (flags compound obligations containing multiple "shall" clauses or unrelated parameters).
    2. **Verifiable:** Has a declarative `constraint` predicate or explicit measurable `acceptance_criterion` (flags vague terms like "adequate", "sufficient", "best practice" without measurable bounds).
    3. **Units:** Every numeric threshold carries a valid typed unit (`quantities.py`).
    4. **Rationale:** Non-empty `rationale` explaining why the requirement exists.
    5. **Verification method:** Declared `verification_method` (`analysis | inspection | test | demonstration`) or `verification_plan[]`.
- **New in v3 — Margin Tracking & Trends:**
  - For every numeric requirement constraint evaluated against a governing entity field or live calc binding output, the store computes **margin** (`(limit - actual)` or `(actual - limit)` normalized to constraint unit, plus percentage margin) via `sot.py req margin <req_id>` *(Slice 1 computes current margin on demand; historical margin trend series belong to Phase 3, including historical margin trends)*.
- **New in v3 — Applicability & Effectivity:**
  - Requirements carry `applicability`: `{phases: [...], operating_conditions: [...], asset_tags?: [...]}` plus bi-temporal `effective_at` / `effective_until` (reused from v2 `temporal.py`). Predicates evaluate only when the target matches applicability and effective window.
- **New in v3 — Contradictory Constraint Detector:**
  - At write time and during `validate`, compares all active requirements targeting the same `(entity_or_kind, field, operating_condition, stage)` in SI base units. Flags empty feasible intervals (e.g., `max <= 100 psig` combined with `min >= 120 psig`) or mutually exclusive `==`/`in` sets (`FR-32.contradictory_requirements`).
- **Extended in v3 — Requirement Lifecycle (Never Erased):**
  - `captured` (statement, units, owner, rationale, authority level, source clause or need) -> `proposed` (agent or human) -> `agreed` (**human owner only** via new `requirement.agreed` event; agents are denied `FR-33.agent_cannot_agree_requirement`) -> `baselined` (pinned in a gate baseline; subsequent edits require a `change_request` + impact analysis) -> closed as `verified` (independent `vv.recorded`), `waived` (at matching authority level), `superseded` (pointing to successor ID), or `deleted` (tombstoned via `requirement.deleted` with mandatory reason—never erased from the log).
  - Two-way traceability: up to `stakeholder_need` or `clause_pointer`; down to allocated entities, live design values with margin, and verification proof.
  - Both the **Requirements Specification** and **Traceability Matrix** are generated views (`views.py`).

### 3.9 Controlled Sources and Revision Structures (Decision 8)

- **Controlled source registration:** Client Design Basis Rev A is ingested as a `document` + `evidence` (`evidence_type: "client_source"`) with file SHA-256 and bound to `baseline.contract_freeze`.
- **Clause-level pointer (`clause_pointer` object, NEW):**
  ```json
  {
    "doc_id": "document.toy-pdb",
    "revision": "Rev A",
    "section": "3.2",
    "page": 6,
    "line_start": 14,
    "line_end": 18,
    "quote": "The maximum water content limit in the injected CO2 is 30 lb/MMscf...",
    "quote_sha256": "sha256:..."
  }
  ```
- **Extraction coverage report (`sot.py req coverage <doc_id> <rev>`, NEW):** Lists every numbered section/table in the controlled source, count of extracted requirements, count of clarification queries, and explicitly flags every section that yielded zero requirements (requiring either extraction or a human `"non_normative_section"` disposition).
- **Clarification query (`clarification_query` entity kind, NEW):** Opened when a source clause is ambiguous, missing units, or internally contradictory (e.g., two sections stating different values for the same limit). Tracks `clause_pointer`, `question`, `client_response`, `response_evidence_ref`, and `status: "open" | "answered" | "closed"`. Open clarification queries block freezing Requirements Baseline 0 unless explicitly waived/held.
- **Requirements Baseline 0:** Signed via `baseline.created` (`freeze_kind: "requirements_baseline"`, `required_parties: ["owner", "client"]`) + `baseline.signed`.
- **Proof of fulfillment:** Uses v2 `vv.recorded` (independent verifier) bound to either (a) a live `calc.bound` output with positive margin (`method: "analysis"`) or (b) a version-pinned `evidence` entity (`method: "inspection" | "test" | "demonstration"`). Automatically flips `suspect` when bound design values, calc inputs, or source clauses change.
- **Rev B Clause-by-Clause Diff (`sot.py source diff <doc_id> --from "Rev A" --to "Rev B" [--record --role <role>]`, NEW; Slice 1 uses `pdftotext -layout` for PDFs and records `source.diff_recorded` when `--record` or `--role` is supplied):**
  - Aligns clauses by section/heading and quote hash.
  - **Changed clauses:** Flags every linked requirement as `source_changed` and marks its verification proof `suspect`.
  - **New clauses:** Flags as `uncovered_clause` (blocking next baseline until extracted or dispositioned).
  - **Deleted clauses:** Proposes `requirement.deleted` (never auto-deletes or erases).
  - **Scope-change detection:** Any Rev B addition, deletion, or threshold tightening on a contract-frozen baseline automatically raises a `potential_change_order` flag.
- **Commercial Change Order linkage:** `change_request` (reused from v2) gains `commercial_co_ref`, `scope_impact: "none" | "cost_or_schedule" | "contract_scope"`, and `required_signoffs: ["owner", "client"]` for two-party approval.

### 3.10 Governance Carried Forward (Decision 9)

- **Reused unchanged in principle from v2.0.0:**
  - Single commit gate (`sot_pkg/commit_gate.py`) and fail-closed `AUTHORITY_TABLE` (`sot_pkg/authority.py`) — extended with every new v3 event type and entity kind.
  - Token-bound human vs. agent principals (`sot_pkg/gov_principals.py`) and irreversible governed mode (`store.governance_enabled`).
  - FR-28 Missing-Input Register (`sot_pkg/missing_inputs.py`) — blocks `Verified` and `baseline.created` on open missing inputs.
  - FR-29 Deliverable Review Chain & Assumption Review Queue (`sot_pkg/review.py`, `sot_pkg/review_queue.py`) — `Draft -> Checked -> Issued for Review -> Approved -> Issued (IFD | IFC)`, independent checker & distinct approver, originator self-check/self-approval blocked, completeness gate.
  - Change control: `change_request`, `hold_item`, `interface_boundary` (dual-party approval), `waiver.granted`/`waiver.closed`, `conflict.resolved`, `tx_id` payload-hash idempotency.
- **Honest security statement:** As recorded in `docs/security/KNOWN-ISSUES.md` and `CHANGELOG.md` (2.0.0), this gate stops cooperative mistakes and every bypass reported through Round 4 plus the Round 5 critical finding, but Round 5 items 2–7 remain open and the gate is not proven against a determined adversary. The clean-room kernel (`kernel/STATUS.md` on `kernel/cleanroom`) is paused after Round 8 (1 critical, 5 high) and will only be resumed as a separate security track.

### 3.11 Native Spatial Geometry & Deterministic Spatial Checks (Phase 5 — Slice 1)

Phase 5 replaces loosely typed v3.0.0 geometry objects with typed spatial facts written directly through the commit gate. The P&ID connectivity graph (§3.6) remains the **only** record of what connects to what; spatial facts describe where objects are and what volume they occupy. Changing a pipe route never modifies process connectivity.

- **Coordinate frames (`coord_frame`):**
  - At most one root frame per project (`parent_frame: null`). Optional child frames (area, building, module, skid) store a rigid transformation relative to `parent_frame`: 3D `translation` (converted to metres) and proper `rotation` (`euler_deg: [rx, ry, rz]`, `quaternion: [x, y, z, w]`, or 3×3 matrix `matrix`).
  - Commit gate rejects frame cycles (`INV-19.frame_cycle`), scaling or mirroring (`det(R) != +1` or `R^T R != I`, `INV-19.non_rigid_transform`), missing/unknown parent frames (`INV-19.invalid_frame`), and any attempt to store derived world coordinates (`INV-19.world_coords_stored`).
  - Every spatial input declares `unit` (any built-in length unit convertible to metres) and `frame_id`. Internal storage is canonically in metres. World coordinates are derived on demand and never stored as a second fact.
  - **Gravity:** Stored once as an explicit project 3-vector in the root frame (`m/s^2`, e.g., `[0, 0, -9.80665]` or `[0, 0, 0]` for zero-g). Gravity-dependent checks return `not_applicable` when `|g| == 0`.
- **Stored spatial facts (stored once -> derived on demand):**
  - **Equipment placement & primitive shapes:** Stored on existing `equipment` entities under `data.spatial` (keyed by stage: `design` vs. `as_built` so as-built geometry never overwrites design geometry, `INV-20.as_built_overwrite_forbidden`): `frame_id`, `origin` (metres), `rotation`, and `shapes[]` in the equipment's local frame. Supported Slice 1 primitives:
    - `box`: `{type: "box", id, offset, size: [dx, dy, dz]}`
    - `cylinder`: `{type: "cylinder", id, offset, radius, height, axis: "x"|"y"|"z"}`
    - `cone`: `{type: "cone", id, offset, bottom_radius, top_radius, height, axis: "x"|"y"|"z"}`
    - `sphere`: `{type: "sphere", id, offset, radius}`
    - **Offset convention:** For every primitive type (`box`, `cylinder`, `cone`, `sphere`), `offset` is the **centre** of the shape, not its base, expressed in the equipment's local frame (or the reserved zone's local frame). If omitted, it defaults to `[0, 0, 0]`. A `box` extends `dx/2`, `dy/2`, `dz/2` on either side of that centre along its local axes. A `cylinder` or `cone` extends `height/2` on either side along its `axis` (default `z`); for a cone, `bottom_radius` is at `offset - axis * height/2` and `top_radius` is at `offset + axis * height/2`. A `sphere` is centred on `offset`. To place a cylinder or cone with its base at local point `B`, set `offset = B + axis * height/2`.
    - **Dimensions:** Dimensions must be finite and greater than zero. A zero or negative dimension is malformed and is rejected at the commit gate with `INV-19.invalid_dimension`, and nothing is stored. This applies to every box `size` component, cylinder `radius` and `height`, cone `height`, sphere `radius`, arc `radius`, and pipe outer diameter on `line_spec` / `process_line`, across all write paths. Two exceptions: one of a cone's two end radii may be zero to form a pointed apex (the other must be positive, and neither may be negative); and pipe insulation thickness may be zero to mean an uninsulated pipe (negative insulation is rejected with the same code). Coordinates, offsets, and tolerances are not shape dimensions and may be zero (coordinates and offsets may also be negative).
    - Derived on demand: world-space primitive geometry and axis-aligned bounding box (AABB).
    - Replacing an asset (`asset.replaced`) flags its spatial facts `needs_review: true` until confirmed.
  - **Nozzles / ports:** Position (`position: [x, y, z]` in equipment frame, metres) and unit outward `direction: [dx, dy, dz]` stored on an existing entity's declared port (`entity_ports(ent)`). World position and direction are derived through the equipment and frame chain.
  - **Pipe routes (`pipe_route`):** Linked to an existing `process_line` (`line_id`) and its connected endpoint ports (`start_port: {entity_id, port_id}`, `end_port: {entity_id, port_id}`). Contains ordered `segments[]` with stable `segment_id`s in a declared `frame_id`:
    - `straight`: `{segment_id, kind: "straight", start: [x,y,z], end: [x,y,z]}`
    - `arc`: `{segment_id, kind: "arc", start: [x,y,z], end: [x,y,z], center: [x,y,z], normal: [nx,ny,nz], radius}`
    - **Topology vs. geometric endpoint mismatch:** A route whose `start_port` or `end_port` are not the ports connected to its `line_id` in the P&ID connectivity graph is a reference error and is **rejected at write time** with `INV-20.route_endpoint_not_connected` (along with unknown entities/ports or invalid/non-contiguous segments). By contrast, a route referencing the correct connected ports whose geometric endpoints miss those ports beyond tolerance is **accepted and stored**; `route_connection` then reports `fail` with reason `endpoint_gap_exceeds_tolerance`. Rerouting to the port positions makes a later check pass. Storage itself never changes connectivity.
    - Pipe outer diameter (`od_m`) and insulation thickness (`insulation_m`) are resolved from the linked `process_line` / `line_spec` (never duplicated on the route; add OD to `line_spec` once if missing).
    - **Equipment-move propagation:** Moving an equipment entity updates its derived nozzle world positions and automatically flags every attached `pipe_route` segment as `review_status: "needs_review"` (field-scoped to the attached route segments, not unrelated entities) until explicitly confirmed (`spatial.route_confirmed`) or rerouted (`spatial.route_defined`). An atomic commit batch may carry the equipment move together with its reroutes, leaving the rerouted segments clean. **Move flagging has no minimum displacement:** any change to the equipment's stored position, orientation, or frame flags every segment of every attached route, even when the displacement is smaller than the endpoint tolerance. While flagged, `route_connection` reports `fail` (`segments_need_review` if the endpoints remain within tolerance). `spatial.route_confirmed` sets the named segments, or all segments if `segment_ids` is omitted, back to `review_status: "ok"`; confirming an unknown segment is rejected with `INV-20.invalid_route` and leaves the flags unchanged. Confirmation clears only the review flag; the geometric endpoint check still applies. Rewriting the identical placement does not flag routes.
  - **Reserved zones (`reserved_zone`):** Volumes typed as `maintenance`, `lifting`, `access`, or `hazardous_area`, defined with `frame_id`, `origin`, `rotation`, `shapes[]`, and optional `owner_entity_id`.
- **New Entity Kinds (Phase 5 Slice 1):** `coord_frame`, `pipe_route`, `reserved_zone`.
- **New Event Types & Payload Schemas (Phase 5 Slice 1):**
  - `spatial.frame_defined` (subject: `frame_id`): `{parent_frame: str|null, translation: [x,y,z], rotation?: {euler_deg|quaternion|matrix}, unit: str, description?: str}`
  - `spatial.gravity_set` (subject: `project_id` or `"store"`): `{vector: [gx, gy, gz], unit?: "m/s2"}`
  - `spatial.equipment_placed` (subject: `equipment_id`): `{frame_id: str, origin: [x,y,z], rotation?: {...}, shapes: [...], unit: str, stage?: "design"|"as_built"}`
  - `spatial.nozzle_placed` (subject: `equipment_id`): `{port_id: str, position: [x,y,z], direction: [dx,dy,dz], unit: str}`
  - `spatial.route_defined` (subject: `route_id`): `{line_id: str, frame_id: str, start_port: {entity_id, port_id}, end_port: {entity_id, port_id}, segments: [...], unit: str}`
  - `spatial.route_confirmed` (subject: `route_id`): `{segment_ids?: [str], note?: str}`
  - `spatial.zone_defined` (subject: `zone_id`): `{zone_type: "maintenance"|"lifting"|"access"|"hazardous_area", frame_id: str, origin: [x,y,z], rotation?: {...}, shapes: [...], unit: str, owner_entity_id?: str}`
  - `spatial.check_recorded` (subject: `check_run_id`): `{check_type: "route_connection"|"clash"|"clearance"|"slope"|"all", results: [...], feature_versions: {...}, frame_versions: {...}, policy_version: str, summary: {...}}`
  - `spatial.migrated` (subject: `entity_id`): `{source_event_id?: str, outcome: "converted"|"import_debt", target_ids?: [str], debt_id?: str, reason?: str}`
- **Governance & Write-Path Parity:** All spatial writes pass through `sot_pkg/commit_gate.py`. Every event type is mapped in `AUTHORITY_TABLE` and `policy_actions.py` before enabled, and permissions derive from authenticated identity. Generic `entity.created` / `entity.revised`, Role `(b)` `cad.geometry_updated`, CLI (`sot.py spatial ...`), and MCP tools enforce the exact same spatial validation rules.
- **Deterministic Spatial Checks (Slice 1) & Result Semantics:**
  - Every check returns one of four statuses: `pass`, `fail`, `unknown`, or `not_applicable`. Missing geometry, missing OD/insulation where required, or unsupported shapes return `unknown`—never a false `pass`.
  - **Spatial limits from standard `requirement.defined` records:** Tolerances and limits are resolved from active versioned `requirement` entities using the standard requirement schema (`data.constraints[]` entries `{field, op, value, unit?}` and/or `data.parameters`, including layered parameter overrides) with length units converted through `sot_pkg.quantities` and slope units converted to dimensionless ratio (`m/m`, `%`, `mm/m`, `in/ft`). Canonical limit field names:
    - `endpoint_tolerance_m` (aliases: `endpoint_tolerance`, `route_endpoint_tolerance`, `tolerance_m`, `tolerance`; default `0.01 m`)
    - `min_clash_gap_m` (aliases: `min_clash_gap`, `clash_gap`, `clash_gap_m`; default `0.0 m`)
    - `min_clearance_gap_m` (aliases: `min_clearance_gap`, `clearance_gap`, `clearance_margin`, `clearance_margin_m`; default `0.0 m`)
    - `min_slope` (aliases: `slope`, `line_slope`, `pipe_slope`, `minimum_slope`; default `None`)
    - Requirements without specific entity targets (or targeting `*` / kind names) apply store-wide; requirements whose `target` / `targets` / `applies_to` reference a specific `pipe_route`, `process_line`, `equipment`, or `reserved_zone` override the store-wide limit for that entity or pair. Revising or adding a spatial-limit requirement changes both the pinned requirement hash in `feature_versions` and `policy_version`, marking dependent recorded checks `stale: true`.
  - **Four Slice 1 checks:**
    1. `route_connection`: verifies each `pipe_route` starts at `start_port` and ends at `end_port` (matching its linked `process_line`'s connectivity graph endpoints) within tolerance, and has no unconfirmed `needs_review` segments.
    2. `clash`: checks interference between equipment primitives and pipe route swept volumes (using pipe `od_m + 2 * insulation_m`). Uses exact analytical primitive/capsule distance for supported primitives, conservative bounding-box fallback otherwise, and `unknown` for unsupported or missing shapes.
    3. `clearance`: checks intrusion of equipment or pipe routes (excluding a zone's own `owner_entity_id` when designated) into `maintenance` and `lifting` `reserved_zone` volumes.
    4. `slope`: checks each `pipe_route` segment's slope against the project gravity vector. Returns `not_applicable` when `|g| == 0`, `unknown` when gravity is unset, `not_applicable` when no slope requirement applies, and `pass`/`fail` against the requirement minimum slope otherwise.
  - **Feature-scoped invalidation & `--target` semantics:** Each recorded check pins `feature_versions` (including contributing spatial-limit requirement IDs) and `frame_versions` **only** for the spatial entities and frames it actually evaluated (never for `not_applicable` results such as routes without a slope requirement or zero-gravity slope checks), plus `policy_version`. On pairwise checks (`clash`, `clearance`), `--target A,B` (two or more targets) uses **AND semantics**: only pairs where both entities are in the target set are evaluated and pinned. A single `--target A` evaluates and pins `A` against every other eligible spatial object.
  - **Clashes, waivers & handover:** Active clash failures open `finding` records (with `finding_type: "spatial_clash"`) and block `handover_freeze` (`INV-21.clash_blocks_handover`) unless project policy explicitly accepts clashes (`policy.allow_spatial_clashes_at_handover: true`) or an approved deviation (`waiver.granted`) covers the clash or its `spatial_clash` finding ID. A waiver granted on a clash finding ID satisfies both the finding check and the live-clash handover check for that same pair, and `waiver list` keeps that waiver `active` (never `ready_to_close`) while the clash or finding remains open.
  - **Strict validation governed-state policy:** `validate --strict` reports properly governed, tracked state as `info` rather than a blocking warning: an open finding covered by an active approved waiver, and open `import_debt` properly linked to a source passage and reason. Ungoverned anomalies (unwaived open findings, unlinked provisional placeholders/assumptions, unsettled approvals) remain blocking warnings. Requirement constraints on spatial-check-only fields (such as `min_slope` or `endpoint_tolerance_m`) that are evaluated by deterministic spatial checks rather than stored directly on target entities do not emit missing-field predicate warnings.
- **Opt-In Migration:** Existing v2/v3 stores replay unchanged and signed baselines are never rewritten. When a project opts in (`sot.py spatial migrate`), legacy `cad.geometry_updated` / `plot_object` geometry is converted into typed Phase 5 spatial facts only when `unit`, `frame_id`, and geometric meaning are explicitly known; ambiguous or unmodelable legacy geometry is left intact and linked as `import_debt` (`import_debt.opened` + `spatial.migrated` with `outcome: "import_debt"`).
- **Stamped Spatial Views:** `sot.py spatial view --kind plan|iso` generates deterministic SVG plus a structured summary table directly from derived world geometry, stamped with `(baseline_id, event_seq, state_hash)` per `INV-03`, with failed check items highlighted.

### 3.12 Governed Reads, Shared Read Resolver & Consumer Classification

Earlier phases routed every write through one commit gate, while normal reads still returned the newest recorded value—including preliminary proposals—leaving callers to gather warnings separately. Governed reads introduce **one shared read resolver** (`sot_pkg/governed_reads.py`) used by the CLI, MCP, context packs, bulk queries, calculators, spatial checks, and views. The append-only event log remains the only primary record, and **reading never writes engineering state**.

- **Read Modes (`--read-mode` / `read_mode`):**
  1. **`governing` (default when governed reads are enabled):** For each `(entity_id, field, stage, operating_case)`, returns the latest value accepted through the approval process (`fact.accepted`, version-pinned `review.approved` / `approval.recorded`, or a signed baseline `baseline.signed`). A value accepted after the latest baseline governs immediately upon acceptance without waiting for the next baseline. A signed baseline supplies the governing value for each field it froze until an approved change replaces that field.
  2. **`head` (explicit):** Returns the newest recorded value with its inline status. Intended for authoring and exploratory what-if work. Any calculation, binding, or output produced from `head` records `read_mode: "head"` and is marked `provisional` (tracked as `[info:governed]` in `validate --strict`). Every read surface (`read`, `query`, `batch-get`, `context-pack`, `governed-reads resolve`, and MCP `read`, `query`, `governed_resolve`) uses one shared response-envelope builder; MCP `read` and `query` accept `read_mode`, and MCP exposes `governed_dispose`.
  3. **`baseline:<id>` (explicit):** Returns the values and status captured by that immutable baseline snapshot. Later events never alter historical baseline reads.
  - **Non-governing proposals:** Refused, rejected, withdrawn, or superseded proposals (`fact.proposal_disposed`) never become governing.
  - **Explicit activation only (`governed_reads.migrated`):** Governed reads NEVER auto-activate implicitly on a `fact.accepted`, `fact.proposal_disposed`, `consumer.classified`, or `view.issued` event. A store activates governed reads solely via a `governed_reads.migrated` event. New v3 stores created by `sot.py init --v3` include `governed_reads.migrated` at genesis so governed is the default going forward. On an unmigrated store, `fact.accepted`, `fact.proposal_disposed`, `consumer.classified`, `view.issued`, and any explicit `--read-mode` / `read_mode` argument are rejected with `INV-23.not_migrated`.
  - **Acceptance superseding & conflict handling (no client-set conflict flag):** `fact.accepted` names the prior governing acceptance it supersedes (`supersedes_event_id`, or `base_version`, or `supersedes_event_ids` when resolving a conflict). In the online CLI and MCP paths, an acceptance whose base does not match the current governing acceptance is rejected as a conflict (`INV-23.acceptance_conflict`, exit code 3). A caller can never opt in to creating a conflict. The `conflicted` inline status arises strictly from the store's own acceptance DAG when two or more recorded `fact.accepted` events both supersede the same prior (as occurs during offline sync / divergent event-log merge, currently a backlog gap); the resolver then returns `value: null`, `status: "conflicted"`, and lists every divergent acceptance in `root_causes`.
  - **Acceptance authority & acceptor roles:** Non-human (agent) principals attempting `fact.accepted` are rejected under the single global authority rule `FR-22.human_principal_required`. A human principal who lacks an acceptor role is rejected under `INV-23.acceptance_requires_authority`. Allowed acceptor roles come from store policy `governed_reads.acceptor_roles`, defaulting to `["approver", "admin"]`. `reviewer` is NOT included by default so review and acceptance stay separate.
  - **Post-handover acceptance:** After a `handover_freeze` baseline is signed, accepting a change (`fact.accepted`) requires an approved `change_order` (`INV-23.change_order_required_after_handover`) on both CLI and MCP.
  - **Schema registry & opt-in migration:** Stores do not carry a per-store copy of `event.schema.json`; event validation uses the code's schema registry keyed by `manifest.schema_version`. `governed-reads migrate --apply` records the schema upgrade (`3.2`), removes any legacy per-store `schemas/event.schema.json` copy, and requires human `admin`/`approver` authority (`INV-23.migration_requires_authority`). For `approval.recorded` history, **only `decision == "approved"` records count, and `decision == "rejected"` records never count**. `decision == "conditional"` records count only after every condition is closed by a recorded `approval.dispositioned` closure event (with `conditions_closed: true` or `condition_status: "closed"`) or an explicit closing `approval.recorded` (`decision == "approved"`); open conditionals go to `migration_debt`.

- **Per-Field Response Shape:**
  Every resolved field carries:
  - `value` and `unit` (or `null` when `candidate-only`, `conflicted`, or `blocked`);
  - `read_mode`, `fact_version` (`event_id`, `seq`, `entity_version`, `stage`, `operating_case`), and `governing_source` (the acceptance or signed baseline that makes it governing);
  - `fact_ref` (`{"entity", "field"}` when resolved through a `$fact_ref` pointer, else `null`);
  - `status` (primary inline status) and `statuses` (all active flags from `none`, `provisional`, `suspect`, `stale`, `conflicted`, `held`, `blocked`, `candidate-only`) with `root_causes[]` pointing to each root cause;
  - `pending_proposals[]` listing every newer unaccepted proposal with its `value`, `unit`, `evidence`, `proposer`, and `event_id`.
  - **Compact mode (`--compact`):** May shorten provenance fields, but never omits `status`, `statuses`, `root_causes`, or `pending_proposals`.
  - **`$fact_ref` resolution & error handling:** References resolve under the active `read_mode` and propagate provisional/suspect/conflicted/held/candidate-only root causes from the target. A `$fact_ref` to a `candidate-only` target resolves as `status: "candidate-only"` with `value: null` and `governing_source: null`, and that `candidate-only` status propagates to the referring entity. Reference cycles (`INV-23.fact_ref_cycle`) and missing targets (`INV-23.fact_ref_missing`) return `status: "blocked"` with an explicit root cause (never a silent fallback).
  - **No accepted value yet (`candidate-only`):** Under `governing` mode, a field with only unaccepted proposals returns `value: null`, `status: "candidate-only"`, and exposes the preliminary value(s) in `pending_proposals[]`. An assumption explicitly accepted by a human as a working basis governs (`value` returned) while remaining marked `provisional`.

- **Consumer Classification (`display_only` vs. `judgement`):**
  Because one fact can feed both kinds of consumer, classification is stored per consumer (or per item within a mixed view/entity) in the store via `consumer.classified`, with defaults by kind from versioned project policy (`policy.governed_reads.consumer_defaults`). Unclassified consumers default to `judgement`.
  - **`display_only`:** `$fact_ref` rendering with no stored copy and no physical engineering transformation beyond unit conversion and formatting (e.g., PFD/P&ID callouts, line-list entries, H&MB report figures repeating a stored fact). A `display_only` definition is enforced by a strict allowlist schema (both in `schemas/event.schema.json` with `additionalProperties: false` and in the commit gate): it may contain ONLY `fact_ref`, `unit`, `format`, `label`, and `precision`. Any other key is rejected with `INV-23.display_only_forbids_calculation`. Live views follow the governing value, apply the stored classification's `unit`, `precision`, and `format` automatically without requiring CLI flags, match issued `pinned_items` by one canonical item key everywhere, and mark items `changed_since_last_issue: true` whenever the governing value differs from the last issued revision. `format` is a documented subset of Python's format-spec (e.g., `".1f"`, `".0f"`, `",.2f"`, `".3g"`, `"d"`, or braced `"{:.1f}"`). `previous_issued_value` is reported in the display unit (`previous_issued_unit`), together with the raw issued quantity in `previous_issued_raw`. Viewing a change never clears `changed_since_last_issue`; only issuing a new revision (`view.issued` / `review.issued`) clears it. `view.issued` pins every listed item (both `display_only` and `judgement`) at issue, and `show-issued` returns all of them. In a mixed view, any unclassified item defaults to `judgement`. A live `judgement` item never auto-follows a governing change: it continues to show the value from its last approved computation/issue with `status: "suspect"` until revised and approved.
  - **`judgement`:** Design decisions or calculations that produce a new physical engineering value (e.g., vessel design pressure, relief sizing, H&MB calculations, CFD/FEA results). Bindings pin exact input versions and `read_mode`. When a governing input changes, only dependent judgement bindings become `suspect`. An agent may propose a revision or rerun a deterministic calculator as a candidate proposal; the result governs only after approval.
  - **Reclassification governance:** Changing a `judgement` consumer to `display_only` is a governed change requiring token-bound human approver/admin authority (`INV-23.reclassification_requires_governance`) so review cannot be bypassed.

- **Issued Revisions & External Bindings:**
  - Issuing a revision (`view.issued` or `review.issued`) pins the resolved governing values and fact versions at issue. Issued revisions remain permanently pinned; only live views auto-follow later governing acceptances. Reissuing follows the normal review chain.
  - External-system pulls enter as candidates unless project policy explicitly defines an acceptance procedure. Drift checks compare external data against the same `read_mode` recorded in the binding stamp.

- **Opt-In Migration (`governed_reads.migrated`):**
  - **Calculator Provenance on `fact.accepted` (`INV-24`):** When an accepted fact derives from a calculation binding, `fact.accepted` enforces `INV-24`: withdrawn calculator versions are always rejected (`INV-24.version_withdrawn`); unqualified, unadopted, or out-of-envelope calculation results are rejected for normal acceptance, and may only be accepted with explicit `--working-basis` (`--as-working-basis`), which governs while remaining marked `provisional`.
  - Existing v3 stores adopt governed reads via an explicit opt-in migration (`sot.py governed-reads migrate --apply`). Migration infers acceptance **only** from existing approval, acceptance, and signed baseline records tied to exact versions—never treating a value as accepted merely because it is current. Ambiguous unaccepted values are preserved and reported as `migration_debt`. Existing pinned baselines and issued revisions remain unchanged. Older non-v3 (v1/v2) read behavior is unchanged.

### 3.13 Calculator Qualification & Shared Calculator Versions (`INV-24`)

Physical engineering calculations depend on versioned calculation tools and shared engineering calculators. Earlier phases pinned tool names and hashes on calculation bindings (`calc.bound`) and external models (`external_model.registered`), but did not distinguish a draft or agent-authored calculator from an independently qualified version, nor govern how shared calculator updates roll out across projects. Calculator qualification extends the single commit gate, the shared role registry (`sot_pkg/role_registry.py`), the calc DAG (`sot_pkg/calcs_dag.py`), and the governed-reads response envelope (`sot_pkg/governed_reads_envelope.py`) without introducing a second calculator registry or duplicated role list.

- **Calculator Entity & Immutable Versions:**
  - A calculator is a first-class `calculator` entity (`calculator:<id>`, registered via `calculator.registered`).
  - Each version is published via `calculator.version_published` and is **immutable** once recorded: `version`, `code_sha256` (exact SHA-256 of the calculator code/artifact), `method_basis` (standard, correlation, or engineering basis), `validity_envelope` (mapping each bounded input parameter to `{min, max, unit}` with **inclusive bounds** (`min <= value <= max`); input values are unit-converted to the envelope's declared unit via `sot_pkg/quantities.py` before comparing), `reference_cases[]` (test cases with inputs, expected outputs, tolerances, and pass/fail status), `known_limits[]`, and `author` (captured from the publishing principal's identity). Re-publishing an existing `(calculator_id, version)` with any changed content or hash is rejected (`INV-24.version_immutable`).
  - Agent-created calculators enter as `draft` with their reference cases and follow the exact same qualification path as human-authored calculators.

- **Qualification Lifecycle & Independent Qualifier Role:**
  - Per-version lifecycle: `draft` → `under_review` (`calculator.submitted_for_review`) → `qualified` (`calculator.qualified`) → `deprecated` (`calculator.deprecated`) | `withdrawn` (`calculator.withdrawn`).
  - Qualification requires a token-bound **human** principal whose role is in store policy `calculator_qualification.qualifier_roles` (default `["qualifier"]` only — `admin` and `approver` do not qualify by default so qualification stays a distinct competence; stores may extend the list via `policy.updated`, sourced from `sot_pkg/role_registry.py`—never hard-coded in JSON or MCP schemas) after all `reference_cases` pass (`INV-24.reference_cases_not_passed`). **Identity is checked before role:** an agent principal attempting a human-only action (`calculator.qualified`, `calculator.deprecated`, `calculator.withdrawn`) is rejected under `FR-22.human_principal_required` even if it supplies a qualifier role; a human principal without a role in `qualifier_roles` is rejected under `INV-24.qualifier_authority_required`.
  - **No self-qualification:** The version's author (human or agent, matched by authenticated actor/principal identity) can never qualify their own version (`INV-24.self_qualification_forbidden`).
  - **Deprecation vs. withdrawal:** Deprecating a qualified version (`calculator.deprecated`) prevents **new** project adoptions (`INV-24.cannot_adopt_unqualified`), while projects that already adopted it keep working with **no `suspect` flag**, and their new bindings to that version remain allowed and carry an inline `"deprecated"` info status. Withdrawing a version (`calculator.withdrawn`, requiring a reason) marks all dependent calculation bindings and results **`suspect`** in the store and in every adopting project (`INV-24.version_withdrawn`).

- **Results Gate, Envelope Check & Governed-Reads Envelope:**
  - Every `calc.bound` and `calc.run_recorded` referencing a calculator version pins `calculator_id`, `calculator_version`, `code_sha256`, `qualification_status_at_run`, and `envelope_check` (unit-aware comparison of run inputs against `validity_envelope`).
  - If the runtime `code_sha256` does not match the registered or adopted version's `code_sha256`, the commit gate rejects the write fail-closed (`INV-24.code_hash_mismatch`).
  - Results produced with an **unqualified** calculator version (`draft`, `under_review`, or unadopted) or with **out-of-envelope** inputs are permitted to be recorded as exploratory/preliminary runs, but automatically carry inline status **`provisional`** with explicit root causes (`unqualified_calculator` and/or `outside_envelope`) surfaced through the shared governed-reads envelope (`sot_pkg/governed_reads_envelope.py`).
  - **Verification & approval gate:** `vv.recorded` (verification), `approval.recorded` (`decision == "approved"`), and `fact.accepted` referencing a calculation binding or result are rejected fail-closed unless the calculator version is `qualified` for the project (`INV-24.unqualified_calculator`), not withdrawn (`INV-24.version_withdrawn`), and all run inputs lie inside `validity_envelope` (`INV-24.outside_validity_envelope`).

- **Shared Library Store & Project Adoption:**
  - Shared calculators live in a standard v3 library store using the **exact same single commit gate**. A project resolves a library store by a documented local filesystem path plus expected `library_store_id` (configured in project policy/manifest or supplied via `--library-path` / `SOT_CALC_LIBRARY_PATH`). Library identity is resolved **strictly by exact `manifest.store_id` match** (no `manifest.name` fallback). If the path is missing, unreadable, lacks `manifest.store_id`, or `manifest.store_id` does not equal `library_store_id`, the operation fails closed with `INV-24.library_unreachable`. At both adoption and sync (`calc-qual sync-library`), the project verifies that the library's version record (`code_sha256` and `qualification_event_id`) matches what the project pinned; any mismatch fails closed with `INV-24.library_pin_mismatch`.
  - A project's adoption record (`calculator.adopted`) stores **only a pointer plus hash** (`library_store_id`, `library_path`, `calculator_id`, `version`, `code_sha256`, `qualification_event_id`)—never a copy of the calculator code or version body. Adopting a withdrawn version is rejected with `INV-24.version_withdrawn`; adopting any other non-qualified version (`draft`, `under_review`, `deprecated`) is rejected with `INV-24.cannot_adopt_unqualified`.
  - **Publish vs. Adopt (reconciling Phase 4 model-hash rule):** Publishing a new qualified version in the library **never** alters project results or flips them suspect. Instead, syncing or checking the library opens an `adoption_review` alert (`calculator.adoption_review_opened`) visible in alerts/discover without changing any existing result. Only an explicit governed project decision changes project state:
    - **Adopt (`calculator.adopted`):** Marks directly dependent calculation bindings and everything **transitively downstream in the calc DAG** `stale` (and triggers Phase 4 bound-model suspect on adoption rather than on publish), and records deterministic reruns as **computed replay-state read projections** (`binding.rerun_proposals`, carrying `old_result` / `new_result` / `diff`, `status: "proposed"`). Those replay-state rerun diffs are **not governing facts**: a rerun result becomes governing only when committed as a normal proposal (`bind-calc` / `calc.run_recorded`) and accepted/approved through the commit gate.
    - **Decline (`calculator.adoption_declined`):** Requires a non-empty `reason` (`INV-24.decline_reason_required`) and clears the open review alert until a newer qualified version is published.
    - **Post-freeze adoption:** After a `handover_freeze` baseline is signed, `calculator.adopted` requires an approved `change_order` (`INV-24.change_order_required_after_handover`).
  - **Handover freeze evidence capture:** When a `handover_freeze` baseline is created, the project commits an explicit `calculator.qualification_evidence_captured` event directly into **the project's own event log** (atomically with `baseline.created`), carrying the full qualification details of every relied-on adopted calculator version (`calculator_id`, `version`, `code_sha256`, `library_store_id`, `qualification_event_id`, `qualifier`, `qualified_at`, `method_basis`, `validity_envelope`). Replay populates `baseline.qualification_evidence` purely from that logged event—never by touching the library—so a frozen store replays and validates cleanly even after the library store is completely deleted.
  - **Cross-project withdrawal propagation:** Withdrawal enforcement **does not depend on when someone last synced**. Whenever a result is verified or approved (`vv.recorded`, `approval.recorded` approved, `fact.accepted`, or `Verified` binding) or a version is adopted (`calculator.adopted`), the commit gate checks the library's current status for that version live: if withdrawn, it rejects with `INV-24.version_withdrawn`; if the library is unreachable, it fails closed with `INV-24.library_unreachable`; if the pinned `(code_sha256, qualification_event_id)` mismatches, it fails closed with `INV-24.library_pin_mismatch`. `calc-qual sync-library` still pulls review items (`calculator.adoption_review_opened`) and propagates `suspect` status (`calculator.withdrawal_propagated`) for reads.

- **Opt-In Migration (`calculator_qualification.migrated`):**
  - Existing v3.2.0 stores replay unchanged without rewriting history. `calc-qual migrate` previews and `calc-qual migrate --apply` (requiring human `admin`/`approver`/`qualifier` authority, `INV-24.migration_requires_authority`) activates calculator qualification (`schema_version: "3.3"`). Migration **deletes or rewrites no legacy approvals** and **infers nothing that is not explicitly recorded**: legacy `calc.bound` bindings lacking a qualified calculator version are listed in `migration_debt` (`unqualified_legacy_binding`), show `provisional` (`unqualified_calculator`) on reads until their calculator is registered, qualified, and adopted, and verifying or approving new results from those unregistered/unqualified calculators is refused (`INV-24.unqualified_calculator`).

- **Subject Registry, Provenance, Rollback, Integrity & Precedence Rules:**
  - **Active from genesis & single schema version:** New `init --v3` stores enable calculator qualification from genesis and source `manifest.json` `schema_version` and genesis event `schema_version` from the single schema registry (`sot_pkg/schema_registry.py`, `"3.3"`).
  - **Single subject registry (`sot_pkg/subject_registry.py`):** Verification (`vv.recorded`), approval (`approval.recorded` / `sot.py approve`), acceptance (`fact.accepted`), and proposal target checks all route through one subject registry. Calculation bindings (`calc.*`) are first-class verifiable and approvable subjects; `INV-24` rules execute directly on them.
  - **Explicit input selectors & single input hash:** Every `calc.bound` must declare explicit `--input` selector(s); implicit wildcard `*` is removed and rejected (`INV-24.missing_input_selectors`). **Field-scoped selectors** (`{"selector": "id:<entity>", "fields": [...]}`) are the recommended form; when a whole-entity `id:<entity>` selector is used, the binding's own derived output fields (and any downstream-derived fields tracing back to it) are excluded from its input hash and suspect trigger to prevent self-invalidation, while changes to unrelated input fields still mark the binding stale. Recorded and current input hashes use one canonical function (`calcs_dag.compute_binding_input_hash`) across `bind-calc`, `--record-run`, `check-stale`, and `validate`.
  - **Exploratory unadopted runs & derived status:** A project may record an exploratory result from a library version it has not adopted; that result is `provisional` (`unadopted_calculator`) and cannot be verified, approved, or normally accepted (`INV-24.unadopted_calculator`), though explicit `--working-basis` acceptance is allowed and stays marked `provisional`. Result status is **derived, not stored**: once the exact `(calculator_id, version, code_sha256)` is qualified and adopted and inputs are in-envelope, `provisional` clears automatically (normal verification is still required).
  - **Reruns & governing read after adoption-staleness:** A rerun keeps the same binding ID (`bind-calc --record-run`) so downstream DAG links do not change. A governing read on an adoption-stale or suspect binding—and on any entity field fed by that binding (`governed-reads resolve`, `read`, MCP `read`)—returns the last accepted value with propagated `stale` / `suspect` status and surfaces `pending_rerun_proposals` inline. `read baseline.<id>` resolves baselines directly; `baseline list` includes `signatures` and `qualification_evidence`; `calc-qual show` includes `adoption_history` (with `adopted_then_rolled_back`) and `change_order_ref`; `validate --strict --json` keeps `[info:*]` items exclusively in `info` (never in `warnings`).
  - **Handover freeze scope & post-handover adoption evidence:** `handover_freeze` is blocked only by provisional items inside the **governing closure** (items referenced by accepted facts, verified/approved data, or issued views, plus their transitive upstream inputs). Exploratory calcs outside the governing closure never govern, do not block freeze, and are captured as `exploratory_calcs` info. Handover evidence (`calculator.qualification_evidence_captured`) covers every calculator version referenced by any governing result (including historical versions whose results still govern); post-handover adoptions (with an approved change order) atomically write their own `calculator.qualification_evidence_captured` event so offline replay/validation stays self-contained.
  - **Rollback & sync decision idempotency:** Re-adopting an older, still-qualified version is a normal `calculator.adopted` (downstream goes stale; reruns come back as proposals; re-adopting a withdrawn version is rejected with `INV-24.version_withdrawn`). The superseded newer version is marked `adopted_then_rolled_back` ("adopted then rolled back"). `sync-library` never reopens review for any already-decided version (`adopted`, `declined`, `adopted_then_rolled_back`); review opens only for newly published versions.
  - **Deprecate vs. withdraw authority:** Both require a human principal (`FR-22.human_principal_required`) holding `qualifier` (or policy `qualifier_roles`) or `admin` in the library store (`INV-24.qualifier_authority_required`). The author may withdraw (conservative) but may **not** deprecate (`INV-24.self_deprecation_forbidden`).
  - **Library hash-chain integrity:** `resolve_library_store` verifies the library's event hash chain (`seq`, `prev_hash`, `hash`) **before** pin verification; any tampering fails closed with `INV-24.library_integrity_failed`.
  - **Fixed rule-precedence order:** `identity (FR-22)` → `role/authority` → `subject existence/registry` → `freeze/change-order` → `library integrity (INV-24.library_integrity_failed)` → `library pin (INV-24.library_pin_mismatch)` → `qualification/withdrawal` → `envelope (INV-24.outside_validity_envelope)` → `conflict (exit 3)`.
  - **Unified evidence syntax:** CLI `propose`, `bind-calc`, `governed-reads accept`, `calc-qual`, and MCP tools share one parser (`subject_registry.parse_evidence_items`) accepting `kind:ref` strings, plain strings, JSON object/array strings, or `{"kind","ref"}` objects.

---

### 3.14 Multi-Case Operating Envelopes (`INV-25`) & Store-Level Test Mode (`INV-26`, FR-22)

Physical engineering designs must hold across multiple operating cases (normal, turndown, peak, startup, upset, emergency, ambient, or uncertain feedstocks) without duplicating base entities or calculation bindings.

- **Sparse Operating Cases (`operating_case`) & Case Sets (`case_set`):** Base facts are stored once. Registered `operating_case` records (`draft -> active | retired`, built-in `case.normal`) carry only sparse acyclic overrides over base or a parent case, validated against entity existence and policy-locked fields. `case_set` groups active cases dynamically (by category/scope query with deterministic `membership_hash`) or explicitly (with required rationale). Lifecycle transitions (`case.activated`, `case.retired`, `case.reactivated`, `case.not_applicable_declared`) require human approver authority; post-handover changes require an approved `change_order`.
- **Single Multi-Case Binding & Scoped Staleness:** A single `calc.bound` binds a `case_set` and `envelope_rules` (`min`, `max`, `range`, or qualified `rule`). `calc.case_run_recorded` records per-case results with per-case field-scoped `case_input_hash` and per-case `INV-24` validity-envelope checks, deriving a unit-checked envelope (`quantities.py`; ties reported in sorted ID order; missing/stale/provisional cases never silently dropped). Editing one case's override marks only that case (and any case extending it) plus the derived envelope stale; unaffected cases stay fresh and are skipped on recompute.
- **Explicit Envelope Rules (`INV-25.envelope_rule_required`):** Envelope rules are never inferred; in particular, the store never defaults numeric outputs to `max`, which would be non-conservative for minimum-governed quantities such as NPSH available, minimum flow, and minimum wall thickness. A new `calc.bound` with a `case_set` must declare an explicit operation (`min`, `max`, `range`, or `rule`) for every numeric/quantity output it aggregates. The fields named in `envelope_rules` select the outputs to aggregate; a caller may select a subset of a calculator's outputs. If `envelope_rules` is missing or empty, all known numeric/quantity outputs are missing rules, unless the calculator is known to produce only nonnumeric outputs. The commit gate rejects the binding with `INV-25.envelope_rule_required` and names the missing fields. Existing historical bindings replay unchanged. For an existing or migrated binding with no rule for a field, `outputs[field]` contains `per_case_values`, `aggregate: null`, `value: null`, and `reason: "no_envelope_rule"`; that field and the envelope are incomplete, and `validate --strict` reports an `INV-25.no_envelope_rule` warning naming the binding and fields.
- **Explicit & Cross-Input-Set Selectors:** Downstream consumers select multi-case outputs via `calc:<id>@envelope[:field]`, `@case:<cid>[:field]`, `@cases`, or `@current[:field]` regardless of consumer `input_set` (unqualified `calc:<id>` on a multi-case binding fails closed with `INV-25.ambiguous_selector`). Legacy bindings across input sets are addressed via `calc:<input_set>/<binding>` (fail-closed on unknown/ambiguous targets).
- **Opt-In Migration:** Activated explicitly via `cases.migrated` (included at genesis on `init --v3`); `cases migrate` previews legacy `input_set` / sibling binding migrations with `inferred_approvals: 0`. `cases_migrate` (`cases migrate --envelope-rules`, alias `--rules`) accepts an optional rules argument and stores only the supplied rules. If it creates a multi-case binding without rules, it records the gap as an open issue (`issue.envelope_rules.<binding-id>`) and in the binding event's `envelope_rule_gap`; no rule is inferred from the legacy binding's inputs.
- **Store-Level Test Mode (`INV-26`, FR-22) & External Release Path:** A token-bound human admin may irreversibly declare test mode via `store.test_mode_declared` (or `init --v3 --test-mode`). It can never be turned off. In test mode, agent principals may review, approve, verify, qualify, and govern cases (each event stamped `principal_type: "agent"` and `test_mode: true`) while separation of duties (e.g. `INV-24.self_qualification_forbidden`) remains enforced. Generated views, stamps, baselines, and `validate` outputs carry visible `TEST MODE` watermarks/flags; handover freezes are marked `test_only: true`. Releasing a document externally via `view export --external` requires a token-bound human principal, omits the `TEST MODE` watermark from the body, writes an audit manifest (with `test_mode`, view stamp hash, output SHA-256, and agent vs. human sign-off counts), and logs `view.exported_external`.

## 4. Invariants (Stated Precisely)

Every invariant below is machine-checked at the commit gate (`commit_gate.py`) and verified by `sot.py validate` and replay.

| ID | Invariant | Enforcement Point |
|---|---|---|
| **INV-01** | **Single primary log:** `events/events.jsonl` is the only primary record; all materialized views, entities, connectivity graphs, and rendered documents are deterministic functions of the log. | Replay & `materialize` (v2 reused) |
| **INV-02** | **Fact-once (registered classes + fan-out + gated merge):** No two entity fields in the same `(asset_or_stream_scope, property_class, stage, operating_case)` for any registered property class may hold independent literal values; any unregistered value repeated across >= 2 records is flagged; collisions resolve only via a gated `fact.merged` event recording who merged what into one fact plus `$fact_ref` pointers. | Commit gate + `fact audit` (v3 new) |
| **INV-03** | **Generated views are never primary authorities, carry milestone stamps, & pass render-fit checks:** No rendered view output may be registered as an authoritative `document` entity; every rendered view carries a verifiable `(baseline_id, event_seq, state_hash)` stamp (with project-defined milestone revision labels only—no per-change revision numbers), passes deterministic font-metric render-fit checks, and logs per-principal access for `diff-since-viewed`. | Commit gate + `views.py` + audit log (v3 new) |
| **INV-04** | **External-system role exclusivity:** Every registered external system endpoint has exactly one role: `(a)` generated view, `(b)` gate-writing authoring tool with no private copy, or `(c)` non-engineering/high-volume SoR referenced by pointer only. The only exception is evidence documents; geometry is store-owned data. Tools a project registers as bound external models (Section 2.4) are Role `(b)` with the INV-18 drift check. | Manifest schema + commit gate (v3 new) |
| **INV-05** | **P&ID layout hints & completeness:** P&ID layout hints are generated once, persisted, keyed by immutable internal object ID (never tag), carry zero engineering fields, and are logged as `layout.updated` presentation events exempt from engineering CRs. Every connectivity object assigned to a sheet must have a persisted position (no missing objects on a drawing); no per-change sheet revision numbers are generated. | Schema check + commit gate + renderer (v3 new) |
| **INV-06** | **Two-party signed freeze immutability:** A contractual handover or requirements freeze baseline is `frozen` only when all `required_parties[]` have signed the identical `state_hash`. Frozen snapshots are immutable; subsequent edits require an approved `change_request`. | Commit gate (v3 extended) |
| **INV-07** | **Asset continuity & serial binding:** Renaming a tag never changes `asset_id` or breaks historical references. Replacing equipment keeps serial-bound evidence on `old_serial` and never transfers it to `new_serial`. `design` and `as_operated` stages never overwrite each other. | Commit gate + `stages.py` (v3 new) |
| **INV-08** | **Evidence never owns unmodeled design values:** Every attested numeric or technical value supported by an `evidence` record must exist as a store `FieldClaim` sourcing that `evidence` ID. | Commit gate + `validate` (v3 new) |
| **INV-09** | **Finding closure requires fix evidence + independent acceptance:** A `finding` cannot close without attached corrective-action evidence AND a `finding.accepted` event from a token-bound human reviewer distinct from the fix submitter. Both opening and fix evidence remain permanently linked. | Commit gate (v3 new) |
| **INV-10** | **Approval-condition gating:** If a design change breaches any `requirement` linked as an approval condition, or modifies an entity outside the approval's bound baseline scope, the approval flips `suspect` and blocks affected gate/issue transitions until a human records `approval.dispositioned` (`still_covered` / `amend` / `resubmit`). | Commit gate + suspect engine (v3 new) |
| **INV-11** | **Requirement quality & owner-only agreement:** Every requirement passes write-time quality checks (singular, verifiable, typed units, rationale, verification method). Agents may `propose` requirements; only a token-bound human owner may emit `requirement.agreed`. Requirements are never erased (only `verified`, `waived`, `superseded`, or tombstoned `deleted` with reason). | Commit gate (v3 new) |
| **INV-12** | **Policy-driven waiver authority & contradiction freedom:** Every waiver is authorized against the project's versioned approval matrix keyed by `(deviation_type, phase, authority_level, discipline, value_thresholds)` (or clearly marked default source-owner template when none is supplied). Contradictory active constraints on the same `(target, field, condition, stage)` are rejected or flagged before baseline freeze. | Commit gate + `validate` (v3 extended) |
| **INV-13** | **Clause-pointer integrity & coverage:** Every requirement extracted from a controlled source carries a valid `clause_pointer` whose `quote_sha256` matches the source revision's text. Zero-requirement sections and uncovered Rev B clauses block baseline freeze until extracted or human-dispositioned. | Commit gate + `source diff` (v3 new) |
| **INV-14** | **Provisional propagation, blast-radius escalation & handover clearance:** Placeholders, assumptions, and open `import_debt` propagate `provisional` status downstream with root-item pointers (true blocks propagate `blocked`); escalation tickets group by root cause and sort by graph-computed blast radius; `handover_freeze` requires zero provisional items in scope unless explicitly accepted by project policy. | Dependency graph + commit gate (v3 new) |
| **INV-15** | **Single commit gate & fail-closed authority table:** Every mutation passes through `commit_gate.py`; any event type or entity kind not listed in `AUTHORITY_TABLE` is denied. FR-28 missing inputs and FR-29 review/SoD rules apply across all v3 deliverables. | `commit_gate.py` + `authority.py` (v2 reused) |
| **INV-16** | **Geometry-simplification derivation & feature-scoped invalidation:** Every geometry-based calc (CFD/FEA) binds to an exact source geometry version and, when simplified, to a recorded versioned simplification derivation listing all removals and idealizations; mesh and solver setup are generated from it, never hand-kept copies. Changes to retained features mark the calc result `suspect`; changes solely to dropped features keep the result `valid` with the change logged against it. | Calc binding + suspect engine (v3 Phase 5) |
| **INV-17** | **Mechanism vs. project policy:** The store enforces mechanism; project approval matrices, escalation rules, and milestone revision labeling are ingested as versioned project data (with clearly marked default templates when omitted) and may be modified only via `policy.updated` with separation of duties. | Commit gate + `policy.py` (v3 new) |
| **INV-18** | **External model binding drift check:** Any tool that keeps its own file (simulator, client-mandated CAD or deliverable tool; run manually or via MCP) binds mapped inputs/outputs to store fields; every result pulled back carries the input stamp, model hash, and input read-back, and is rejected or marked provisional if read-back inputs differ from store values at the stamp. Mapped-input changes mark results `suspect`. | Calc binding + commit gate (v3 new) |
| **INV-19** | **Coordinate frame tree, rigid transforms & unit integrity:** At most one root frame per project; child frames store rigid translation+rotation (no cycles, scaling, or mirroring). Inputs declare unit and frame; internal lengths are metres; world coordinates are derived on demand and never stored. Gravity is an explicit root-frame 3-vector (may be zero). | Commit gate + `spatial_v3.py` (Phase 5 Slice 1) |
| **INV-20** | **Spatial facts tied to connectivity & equipment-move review propagation:** Equipment shapes, nozzles, and pipe routes bind to existing P&ID entities/ports; routes never alter connectivity; OD and insulation resolve from `line_spec`/`process_line`. Moving equipment moves its nozzles and field-scopes attached route segments as `needs_review` until confirmed or rerouted (atomic batch supported). As-built geometry never overwrites design geometry. | Commit gate + `spatial_v3.py` (Phase 5 Slice 1) |
| **INV-21** | **Honest deterministic spatial checks, feature-scoped invalidation & handover clash gate:** Checks (`route_connection`, `clash`, `clearance`, `slope`) return `pass | fail | unknown | not_applicable` (never a false pass; `slope` returns `not_applicable` at zero g). Limits come from versioned requirements. Recorded checks pin exact feature, frame, and policy versions so unrelated edits do not invalidate them. Active clash findings block `handover_freeze` unless policy-accepted or waived. | `spatial_checks.py` + `handover_v3.py` (Phase 5 Slice 1) |
| **INV-22** | **Opt-in spatial migration without history rewrite or guessing:** Legacy v3 geometry replays unchanged and signed baselines are never rewritten. Opt-in migration converts legacy geometry only when unit, frame, and meaning are known; ambiguous or unmodelable geometry is preserved and linked as `import_debt`. | `spatial_checks.py` + commit gate (Phase 5 Slice 1) |
| **INV-23** | **Governed reads, shared read resolver & consumer classification:** Every read path (CLI, MCP, context packs, bulk queries, calculators, spatial checks, views) resolves through one read-only shared resolver supporting `governing` (default), `head`, and `baseline:<id>` modes with inline status, root causes, and pending proposals. `display_only` consumers forbid calculations beyond unit conversion/formatting, `judgement`→`display_only` reclassification is governed, `head` outputs are marked `provisional`, issued revisions stay pinned, and opt-in migration infers acceptance only from real version-pinned approval/baseline records. | `governed_reads.py` + commit gate (v3 Governed Reads) |
| **INV-24** | **Calculator qualification, immutable versions & shared library adoption:** Every calculator version is immutable (code hash, method basis, unit-aware validity envelope, reference cases, limits) and follows `draft -> under_review -> qualified -> deprecated | withdrawn`. Qualification requires a token-bound human with a qualifier role from `role_registry.py` (author can never self-qualify) after reference cases pass. Runtime code-hash mismatch fails closed; unqualified or out-of-envelope results are allowed only as `provisional` via the governed-reads envelope and cannot be verified/approved. Projects adopt library versions by pointer+hash (fail-closed if library unreachable); publish opens an adoption-review alert without changing results, adopt marks dependent bindings stale and records rerun diff proposals, decline requires a reason, post-freeze adoption requires a change order, handover freeze captures qualification evidence, withdrawal marks dependent results suspect across all adopting projects (deprecation does not), and legacy stores migrate opt-in without inferring unrecorded qualification. | `calc_qual.py` + `commit_gate.py` (v3 Calculator Qualification) |
| **INV-25** | **Multi-case operating envelopes, scoped staleness & cross-input-set selectors:** Base facts are stored once; registered `operating_case` records hold sparse acyclic overrides with human-governed lifecycles and post-freeze `change_order` gating. One `calc_binding` over a `case_set` (dynamic `membership_hash` or explicit with rationale) computes per-case field-scoped `case_input_hash` and per-case `INV-24` validity checks, deriving unit-checked `min`/`max`/`range`/`rule` envelopes from explicitly declared rules (missing rules reject new bindings with `INV-25.envelope_rule_required`; existing or migrated fields without rules report per-case values with `aggregate: null` and `reason: "no_envelope_rule"`) (ties in sorted ID order; no silent drops). Downstream consumers use explicit `@envelope`/`@case:`/`@cases`/`@current` or cross-input-set `calc:<input_set>/<binding>` selectors (fail-closed on unknown/ambiguous targets); envelope acceptance requires all active non-N/A cases fresh, in-envelope, and accepted; legacy stores migrate opt-in via `cases.migrated`. | `cases.py` + `cases_events.py` + `cases_dag.py` + `commit_gate.py` (v3.4 Multi-Case) |
| **INV-26** | **Irreversible store-level test mode (FR-22) & human-only external export:** A token-bound human admin may irreversibly declare `store.test_mode_declared` (or `init --v3 --test-mode`); agents cannot enable it and it can never be turned off. In test mode, agent sign-offs are permitted with `principal_type: "agent"` and `test_mode: true` while separation of duties holds, and views/stamps/baselines/`validate` carry `TEST MODE` watermarks (handover freezes marked `test_only: true`). `view export --external` always requires a token-bound human principal, omits the body watermark, records a manifest with stamp/file hashes and agent vs. human sign-off counts, and logs `view.exported_external`. | `test_mode.py` + `gov_principals.py` + `commit_gate.py` (v3.4 Test Mode) |

---

## 5. Agent Workflows

### 5.1 Design-Basis Extraction Agent (Rev A)
1. Orient via `discover --json` and `may-write` preflight.
2. Verify controlled source `document` + `evidence` (Rev A) is registered and bound to `contract_freeze`.
3. Parse sections/tables; for each obligation, emit `requirement.defined` (`status: proposed`, singular, typed unit, rationale, verification method, `clause_pointer` with `quote_sha256`).
4. For ambiguous or contradictory clauses (e.g., conflicting units/numbers), open a `clarification_query` instead of guessing.
5. Run `sot.py req coverage <doc_id> "Rev A"`; confirm every section either produced requirements or is queued for human `"non_normative_section"` review.
6. Hand off to human owner for `requirement.agreed` and two-party `baseline.signed` (Requirements Baseline 0).

### 5.2 Design & Connectivity Agent
1. Read `context-pack` for target subsystem and check open `missing_input` / `hold_item` / `import_debt`.
2. Before writing a value, check whether another entity already owns that fact; if so, write `$fact_ref` instead of a literal copy (INV-02).
3. Author equipment, nozzles, `line_spec`, `process_line`, valves, instruments, and `control_loop` records via `simulate` -> commit gate.
4. Update non-authoritative sheet layout hints only for visual legibility; never embed engineering notes in layout hints.
5. Submit deliverables to the FR-29 review queue (`review check` -> `review issue --purpose IFD|IFC`).

### 5.3 Calculation Agent
1. Select a pinned `input_set` or baseline; bind deterministic calculator via `calc.bound` with typed `input_contracts` and `output_contract`.
2. Run engine; record `calc.run_recorded` through the gate.
3. Evaluate linked requirement constraints; verify margin and margin trend; if independent from the design author, record `vv.recorded` (`method: "analysis"`) pointing to the live calc binding.
4. On any upstream revision, inspect `suspect` queue, rerun stale bindings, and report margin regressions.

### 5.4 Rev B / Change-Control Agent
1. Register Rev B as controlled source; run `sot.py source diff <doc_id> --from "Rev A" --to "Rev B"`.
2. Review generated flags: `source_changed` requirements, `uncovered_clause` additions, proposed deletions, and `potential_change_order` flags.
3. Run `sot.py impact` across allocated entities, calc bindings, connectivity lines, and active proofs.
4. Open a `change_request` (linking `commercial_co_ref` if scope changed) and route to human review queue for two-party approval and Requirements Baseline 1 freeze.

---

## 6. Migration from v2.0.0

v3 must not break existing v1/v2 fixture stores or historical ledgers (`tests/test_repo_invariants.py::TestRepoInvariants.test_fixture_stores_integrity` and `test_v1_golden_outputs`).

1. **Backward-compatible replay:** Existing v2.0.0 `events/events.jsonl` logs replay unmodified under v3. New v3 invariants (INV-02 duplicate-fact check, INV-11 requirement quality, 5-level authority layers) activate when `manifest.schema_version >= "3.0"` (or via explicit `sot.py migrate-v3` opt-in).
2. **Authority-layer migration (`sot.py migrate-v3 --layers`):** Maps v2 default layers deterministically without rewriting history (appends a `policy.updated` event):
   - `regulatory` -> `regulation`
   - `policy` -> `codes_and_standards` (or `company_standards`, chosen explicitly during migration)
   - `owner` -> `project_basis_of_design`
   - `delivery` -> `discipline_criteria`
3. **Lifecycle-stage migration:** Existing `{governing, stages}` envelopes (`design`, `specified`, `purchased`, `as_built`) remain valid subsets of the 7-stage v3 vocabulary (`concept`..`decommissioned`).
4. **Evidence migration:** Existing `$artifact` fields remain valid; `sot.py migrate-v3 --evidence` can optionally promote key artifact refs into first-class `evidence` entities with version bindings.
5. **Brownfield document migration:** Legacy projects with static PDFs ingest them via the round-trip pipeline, tracking unmodeled content in `import_debt` until paid down to zero.

---

## 7. Phased Build Order (Smallest Vertical Slice First)

No code is written until the owner reviews this draft. After sign-off, build proceeds in narrow, testable vertical slices:

### Phase 1 (Slice 1 — Confirmed) — Design-Basis & Vendor-Data Core
*Validates design-basis ingestion, revision comparison, and replacement of assumptions with vendor data. Broader lifecycle testing follows once v3 matures.*
1. **Fact-once & `$fact_ref` + duplicate-fact check** (`sot_pkg/fact_once.py`).
2. **Requirements v3 core:** 5 neutral authority levels + deviation authority, `stakeholder_need`, write-time quality checks, `requirement.agreed` (human-only), `requirement.deleted` (tombstone), `clause_pointer` with `quote_sha256`, `clarification_query`, margin calculation, contradiction detector.
3. **Controlled-source Rev A/B diff & coverage report:** `sot.py req coverage`, `sot.py source diff`, `potential_change_order` flagging.
4. **Evidence v3 core:** First-class `evidence` entity with entity-version/baseline bindings, attested `FieldClaim` sourcing, suspect propagation on bound-value change.
5. **Stamped generated views:** Mandatory `(baseline_id, event_seq, state_hash)` stamp on Requirements Spec, Traceability Matrix, and Datasheet renderers + `sot.py view verify-stamp` + `FR-30` anti-hoarding check.
6. **Two-party signed baseline freeze:** `baseline.signed` event for Requirements Baseline 0 / 1.

### Phase 2 (Slice 2 — Confirmed) — Connectivity Model, Native P&ID & Since-Last-Viewed Access Tracking
*Validates connectivity modeling, tracking tag changes, generated P&IDs and line lists, since-last-viewed changes, and deterministic render checks.*
1. Connectivity entities (`equipment` nozzles, `line_spec`, `process_line`, `valve`, extended `instrument`, `control_loop`) + graph integrity checks at commit gate.
2. Non-authoritative `sheet_layout_hint` store + deterministic font-metric render-fit checks.
3. Deterministic renderers: P&ID sheet (SVG/JSON), PFD-level view, Line List, Instrument Index, Cause-and-Effect table—all generated from one graph with milestone-only revision labels.
4. Per-principal view access tracking (extending v2's HTTP audit log) and `sot.py view diff-since-viewed` grouped by cause.

### Phase 3 — Full Lifecycle, Asset Continuity, Findings & Regulator Approvals
*Validates concept selection, change orders, calculation reruns, duplicate-fact handling, deviations, conditional approvals, inspection findings, contractual handover, and operational changes.*
1. 7-stage lifecycle (`concept` ranges, `option_set` down-selection, `as_operated`, `decommissioned`).
2. Asset continuity events (`asset.renamed`, `asset.replaced` with serial-bound cert retention, `asset.rerated`, `asset.decommissioned` with left-in-place record).
3. Inspection `finding` lifecycle (`finding.opened` -> `finding.fix_submitted` -> `finding.accepted`).
4. Regulator `approval_conditions[]` -> requirement links + `approval.dispositioned` workflow + pre-expiry alerts.

### Phase 4 — External-System Adapters & Brownfield Round-Trip
*Validates deterministic render checks and brownfield ingestion.*
1. External-system role registry (`(a)/(b)/(c)`) enforced in manifest & commit gate.
2. Role `(b)` 3D CAD / plot-plan adapter writing attributes and geometry through the gate (no private copy).
3. `import_debt` entity kind + `sot.py roundtrip diff` scorer for brownfield PDFs.

### Phase 5 — Native Spatial Geometry & Deterministic Spatial Checks (Approved Dec 31, 2026)
*Executed in three narrow vertical slices; core remains Python 3.10+ stdlib-only with solid-modeling/solver adapters outside core.*
1. **Slice 1 (Active) — Frames, Equipment, Nozzles, Routes, Checks, Migration & Views:** Root/child rigid coordinate frames, explicit gravity vector (including zero-g), equipment placement with primitive shapes (`box`, `cylinder`, `cone`, `sphere`), nozzle/port placement on P&ID ports, pipe routes (`straight`/`arc` segments) linked to connectivity with OD/insulation from `line_spec`/`process_line`, equipment-move review flagging (plus atomic move+reroute), reserved zones, the four deterministic checks (`route_connection`, `clash`, `clearance`, `slope`) with feature-scoped invalidation and handover clash gating, opt-in migration with `import_debt` for ambiguous legacy geometry, and stamped Plan + Isometric SVG/table views.
2. **Slice 2 (Planned) — Inline Components, Structure & Additional Checks:** Valves/fittings/instruments positioned along named route segments, structural members and support points, operator access zones, support spacing, operator access, and hazardous-area separation checks.
3. **Slice 3 (Planned) — Simplification Records & Geometry-Based Calculator Bindings:** Versioned simplification derivations (retained/removed/idealized features) and CFD/FEA/pipe-stress bindings with feature-scoped invalidation (`INV-16`).


#### Policy Keys & Migration Mapping (§3.14, v3.4.0 Fix Round)
- `policy.operating_cases.locked_fields`: list of field names (or `<entity_id>.<field>`) that operating cases may not override (`INV-25.override_forbidden_field`).
- `policy.operating_cases.allowed_categories`: optional project-declared list of allowed operating-case categories; when omitted, case categories are open non-empty strings consistent with `case-set --categories`.
- `cases migrate --apply [--case-map JSON] [--case-set ID] [--binding-id ID]`: materializes mapped sparse operating cases, case set, and multi-case binding with `inferred_approvals: 0`.
- Quantity normalization: canonical typed quantities use `{"v": number, "unit": string}` (`quantities.normalize_quantity_dict`); `{"value": number, "unit": string}` is normalized through the same single function across both `INV-24` and `INV-25`.
