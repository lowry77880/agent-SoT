# Requirements Specification: Source of Truth for Physical Engineering Projects

**Status:** Baseline v1.0 (aligned with `agent-SoT` v3.4.0 — CORE stable, Multi-Case experimental)
**Companion Brief:** [Blind Design Brief](challenge/blind-design-brief.md)

---

## 1. Purpose and Scope

This specification defines what any conforming Source of Truth (SoT) data architecture for **physical engineering** projects (plants, buildings, pipelines, vessels, infrastructure, and equipment) must do. It is intentionally **implementation-neutral**: requirements state externally observable behavior, invariants, and data contracts rather than any specific programming language, CLI syntax, or storage engine.

The specification is designed to serve two purposes:

1. **Contract for agent-operated physical engineering records:** Define the baseline capabilities required so autonomous AI agents can read, calculate, propose, and orient safely alongside human engineers who retain legal and technical accountability.
2. **Seed for a shared Data Context Protocol (DCP):** Establish a common contract so agents can discover meaning, units, and lineage, respect permissions, distinguish frozen baselines from live work, request exactly the slice of data they need, and surface deltas—turning traditional documents and drawings into generated renderings rather than competing sources of truth.

**Scope boundaries:** This specification covers structured engineering facts, calculations, provenance, governance, baselines, lifecycle continuity, and agent interfaces. It does not mandate specific proprietary CAD/CAE file formats, enterprise identity providers, or graphical rendering engines.

---

## 2. Terms and Definitions

| Term | Definition |
|---|---|
| **Store** | The authoritative, self-contained structured record for a physical engineering project (or shared engineering library). |
| **Event Log** | An append-only, hash-chained sequence of immutable records from which current and historical store states are deterministically reconstructed. |
| **Entity** | A uniquely identified engineering object (equipment, line, instrument, requirement, spatial zone, deliverable, etc.) owning structured attributes. |
| **Fact** | A single authoritative attribute value held on one owning entity; all other uses reference it rather than duplicating it. |
| **Quantity** | A numeric value paired with an explicit engineering unit and physical dimension. |
| **Evidence** | An immutable external or internal reference (content-hashed document, verbatim clause pointer, test certificate, inspection record, or calculation run) supporting a claim or sign-off. |
| **Baseline** | A named, immutable snapshot of store state at a specific event sequence and state hash. |
| **Handover Freeze** | A contractual or milestone baseline signed by required parties after which modifications require an approved change order. |
| **Read Mode** | The visibility lens applied to a read: `governing` (accepted values only), `head` (latest values, with unaccepted items marked provisional), or `baseline:<id>` (frozen snapshot). |
| **Provisional** | Status indicating a value is unaccepted or depends on an unresolved assumption, missing input, open import debt, or suspect model output. |
| **Stale / Suspect** | Status indicating a derived calculation, verification, or deliverable is out of date because an input, source clause, or calculator version changed. |
| **Change Order** | A formally approved authorization permitting scoped modifications after a handover or contract freeze. |
| **Calculator** | A versioned, hash-pinned computational procedure with declared method basis, validity envelope, and reference cases. |
| **Operating Case / Case Set / Envelope** | *(Experimental)* A named sparse override set representing an operating condition, a dynamic or explicit grouping of cases, and the derived bounding result across those cases. |
| **Test Mode** | An irreversible store-level sandbox declaration allowing agent sign-offs for training or rehearsal while watermarking internal outputs. |
| **External Release** | An audited, human-authorized export of a rendered view outside the store boundary with a clean body and cryptographic manifest. |

---

## 3. Actors and Principals

Every write and governed read executes under an authenticated **principal** with an explicit type and role:

1. **Human Principals (`human`):** Named individuals authenticated through a verifiable token or credential bound to their identity and role (`contributor`, `reviewer`/`checker`, `verifier`/`qualifier`, `approver`, `admin`/`owner`). Humans hold exclusive authority over engineering judgement calls (approvals, checks, verifications, calculator qualifications, governing-value acceptances, waivers, handover freezes, change orders, and external releases).
2. **AI Agent Principals (`agent`):** Autonomous software actors that orient, query, ingest candidates, execute deterministic calculations, propose revisions, and raise conflicts or staleness flags. Agents may not execute human-only judgement calls in production stores; in irreversibly declared test-mode stores, agent sign-offs are permitted only with explicit agent attribution and intact separation of duties.
3. **External System Principals (`external_system`):** Outside software tools declared in the store with exactly one role:
   - **Role (a) — Generated View:** Read-only downstream consumer (document control, portals, regulators).
   - **Role (b) — Authoring Tool / Bound Model:** Writes engineering updates through the single commit gate without retaining an ungoverned private copy, or operates as a hash-pinned bound external model with input/output drift checks.
   - **Role (c) — Pointer-Only System of Record:** Authoritative for non-engineering or high-volume operational data (historian, ERP, CMMS); the store references records via pointers and accepts only derived operational readings, findings, or evidence.

---

## 4. Requirements

Status values in the **Trace** column:
- **Verified:** Proven by automated test(s) in `tests/` or `tests/acceptance/`.
- **Partial:** Partially implemented/verified; remaining gap documented in `docs/known-gaps.md`.
- **Open:** Not yet implemented or contradicted by current code; documented in `docs/known-gaps.md`.

---

### 4.1 Record Integrity and the Event Log (`SOT-LOG`)

| ID | Requirement ("shall") | Priority | Rationale | Verification | Trace |
|---|---|---|---|---|---|
| `SOT-LOG-001` | The store shall record every state mutation in an append-only, tamper-evident, hash-chained event log with monotonic sequence numbers. | Must | Prevents silent overwrites and supports full historical auditability (Brief FM-8). | test | **Verified:** `tests/test_sot.py`, `tests/test_v1_6.py` |
| `SOT-LOG-002` | The store shall reconstruct identical materialized state deterministically by replaying the event log from genesis to any sequence number. | Must | Ensures projections and views are reproducible and never drift from history (Brief FM-2, FM-8). | test | **Verified:** `tests/test_sot.py`, `tests/test_v1_3.py`, `tests/acceptance/test_multicaseh.py` |
| `SOT-LOG-003` | The store shall route every write from every interface through a single fail-closed commit gate that rejects invalid or unauthorized mutations with zero log changes. | Must | Eliminates side-door bypasses that caused sign-off leaks in early blind runs (Brief FM-6). | test | **Verified:** `tests/test_v3_4_run6_consolidation.py`, `tests/test_v3_3_3_signoff_gate.py` |
| `SOT-LOG-004` | The store shall execute multi-event proposal batches atomically so that either all events pass the full commit gate and commit in order or none commit. | Must | Prevents half-updated records during concurrent or multi-step agent writes (Brief FM-5). | test | **Verified:** `tests/test_v3_3_1_batch_perf.py`, `tests/test_v3_4_run2_fixes.py` |
| `SOT-LOG-005` | The store shall serialize concurrent writes with bounded locking and support optimistic concurrency guards on log head and subject version. | Must | Prevents silent lost updates when multiple agents write simultaneously (Brief FM-5). | test | **Verified:** `tests/test_v1_2.py`, `tests/test_v2_0_alpha2.py`, `tests/test_error_classification.py` |
| `SOT-LOG-006` | The store shall support client idempotency keys that deduplicate identical retries and reject mismatched payloads under the same key. | Must | Makes agent retries safe after network or transport timeouts without duplicating events (Brief FM-5). | test | **Verified:** `tests/test_v2_0_alpha3.py`, `tests/test_v3_3_1_batch_perf.py` |
| `SOT-LOG-007` | The store shall support cryptographically signed checkpoints and external hash anchoring to detect offline log truncation or rewriting. | Should | Provides independent tamper evidence at contractual milestones (Brief FM-8). | test | **Verified:** `tests/test_v1_6.py` |
| `SOT-LOG-008` | Read, query, validation, and orientation operations shall never mutate the event log or materialized engineering state. | Must | Prevents observation from corrupting audit trails (verified across all blind checkpoints). | test | **Verified:** `tests/test_v2_0_alpha3.py`, `tests/acceptance/test_multicaseh.py` |

---

### 4.2 Single-Source Facts, Units, and Spatial/Connectivity Data (`SOT-DAT`)

| ID | Requirement ("shall") | Priority | Rationale | Verification | Trace |
|---|---|---|---|---|---|
| `SOT-DAT-001` | The store shall hold each canonical engineering fact on one owning entity, allow other entities to reference it by pointer, and detect unregistered duplicate facts across tracked property classes. | Must | Eliminates silent divergence between copied numbers across artifacts (Brief FM-1, FM-2). | test | **Verified:** `tests/test_v3_slice1.py` |
| `SOT-DAT-002` | The store shall record disagreements between sources as explicit conflict records and require governed resolution with rationale rather than silently picking a winner. | Must | Makes source contradictions visible until resolved by an authorized actor (Brief FM-1). | test | **Verified:** `tests/test_v1_7.py`, `tests/test_v1_8.py`, `tests/test_v3_4_run3_fixes.py` |
| `SOT-DAT-003` | The store shall represent physical engineering quantities with explicit numeric value, unit, and physical dimension, performing deterministic conversion only between compatible dimensions. | Must | Enables agents to consume values without guessing units or silently mixing scales (DCP core). | test | **Verified:** `tests/test_v2_0_alpha1.py` |
| `SOT-DAT-004` | The store shall reject incompatible unit or dimension assignments and comparisons at write time. | Must | Prevents catastrophic unit-mismatch errors before they enter calculations or specs. | test | **Verified:** `tests/test_v2_0_alpha1.py`, `tests/test_v2_0_alpha2.py` |
| `SOT-DAT-005` | The store shall allow projects to register custom domain units with explicit conversion factors to canonical dimensions. | Should | Accommodates industry-specific physical engineering units without hard-coding. | test | **Verified:** `tests/test_v2_0_alpha1.py`, `tests/test_v2_0_alpha2.py` |
| `SOT-DAT-006` | The store shall own process connectivity topology (equipment, lines, valves, instruments, loops, line specs) as structured data separated from non-authoritative drawing layout metadata. | Must | Eliminates P&ID-to-line-list discrepancies while keeping layout purely presentational (Brief FM-2). | test | **Verified:** `tests/test_v3_slice2.py`, `tests/test_process_pid_plugin.py` |
| `SOT-DAT-007` | The store shall own 3D and plot-plan spatial geometry (frames, gravity, placements, nozzles, routes, zones) and enforce frame-invariant spatial and clearance checks. | Should | Keeps spatial coordination data queryable and prevents geometry drift across tools. | test | **Verified:** `tests/test_v3_phase5_s1.py`, `tests/test_v3_phase5_s1_contracts.py`, `tests/test_v3_phase5_s1_explicit.py` |
| `SOT-DAT-008` | The store shall enforce entity-level holds and seals at the commit gate, blocking prohibited modifications until the hold is lifted under authority. | Must | Protects vendor-pending or locked items from premature edits. | test | **Verified:** `tests/test_hold_enforcement.py` |

---

### 4.3 Provenance, Lineage, Evidence, and Provisional Propagation (`SOT-PRV`)

| ID | Requirement ("shall") | Priority | Rationale | Verification | Trace |
|---|---|---|---|---|---|
| `SOT-PRV-001` | Every committed event shall record actor, role, principal type, timestamp, rationale, and supporting evidence references. | Must | Eliminates orphan numbers whose origin and authority cannot be reconstructed (Brief FM-3, FM-7). | test | **Partial:** `tests/test_sot.py`, `tests/test_v3_slice2_policy.py`, `tests/test_timestamp_compat.py`; remaining gap in `docs/known-gaps.md` (REQ-GAP-1) |
| `SOT-PRV-002` | The store shall record engineering decisions with rationale, considered alternatives, and rejection reasons in queryable structured form so rejected options remain visible. | Must | Prevents discarded design options from resurfacing without revisiting why they failed (Brief FM-3, FM-4). | test | **Verified:** `tests/test_sot.py`, `tests/test_v1_4.py`, `tests/test_v3_phase3.py` |
| `SOT-PRV-003` | The store shall register controlled external source documents by content hash and bind extracted requirements to verifiable verbatim clause pointers. | Must | Anchors requirements directly to trustworthy source text rather than untraceable paraphrases (Brief FM-7). | test | **Verified:** `tests/test_v3_slice1.py`, `tests/test_v3_slice1_rework.py` |
| `SOT-PRV-004` | The store shall diff consecutive source document revisions, classify clause changes (unchanged, moved, reworded, substantive, added, deleted), and flag affected verifications as suspect. | Must | Detects upstream basis-of-design drift automatically (Brief FM-2). | test | **Verified:** `tests/test_v3_slice1.py`, `tests/test_v3_slice1_rework.py` |
| `SOT-PRV-005` | The store shall enforce independent, evidence-backed requirement verification and governed waivers with expiry and explicit scope. | Must | Prevents unverified or silently waived requirements from passing milestone gates (Brief FM-6, FM-7). | test | **Verified:** `tests/test_requirement_verification.py`, `tests/test_v1_8.py`, `tests/test_v3_3_4_security_patch.py` |
| `SOT-PRV-006` | The store shall propagate provisional status from open assumptions, missing inputs, open import debt, and suspect external-model outputs at field scope to downstream consumers reading those fields. | Must | Surfaces uncertainty selectively without contaminating unrelated fields on the same entity. | test | **Verified:** `tests/test_v3_slice1.py`, `tests/test_v3_phase4.py` |
| `SOT-PRV-007` | The store shall maintain a structured missing-input register tracking unresolved upstream data dependencies and blocking premature closure. | Must | Gives agents an explicit work queue of what is missing before calculations or reviews close (Brief FM-9). | test | **Verified:** `tests/test_missing_inputs.py` |

---

### 4.4 Governance, Sign-Off, and Separation of Duties (`SOT-GOV`)

| ID | Requirement ("shall") | Priority | Rationale | Verification | Trace |
|---|---|---|---|---|---|
| `SOT-GOV-001` | The store shall bind every governed write to an authenticated principal token and reject payload-supplied actor, role, or external-system spoofing. | Must | Stops agents or callers from impersonating human approvers or other systems (Brief FM-6). | test | **Partial:** `tests/test_cr_governance.py`, `tests/test_security_auth_fail_closed.py`, `tests/test_v3_phase4.py`; remaining gap in `docs/known-gaps.md` (REQ-GAP-2) |
| `SOT-GOV-002` | The store shall classify every registered write type in a single default-deny governance registry (standard, sign-off, or human-only) so newly added event types cannot bypass authorization. | Must | Closed structural sign-off leaks uncovered in Blind Runs 2–3 where individual event types were omitted from ad-hoc checks. | test | **Verified:** `tests/test_v3_3_3_signoff_gate.py`, `tests/test_v3_4_run6_consolidation.py` |
| `SOT-GOV-003` | In production stores, the commit gate shall reject any agent principal attempting a human-only judgement call (approvals, reviews, verifications, qualifications, governing acceptances, waivers, freezes, change orders) across every write path including batches. | Must | Enforces human legal and technical accountability structurally rather than by convention (Brief FM-6). | test | **Verified:** `tests/test_v3_3_2.py`, `tests/test_v3_3_3_signoff_gate.py`, `tests/test_v3_3_4_security_patch.py`, `tests/acceptance/test_multicaseh.py` |
| `SOT-GOV-004` | The store shall enforce separation of duties so the same actor cannot originate and check, check and approve, self-qualify a calculator, or self-approve a policy update. | Must | Prevents single-actor rubber-stamping in both production and test-mode stores (Brief FM-6). | test | **Verified:** `tests/test_review_chain.py`, `tests/test_v3_calc_qual.py`, `tests/test_v3_4_run6_consolidation.py` |
| `SOT-GOV-005` | The store shall reject protected store-policy keys (such as test-mode or governance flags) anywhere inside raw payloads of non-dedicated write types before field normalization. | Must | Closed a payload-smuggling vector found in Blind Run 3 where stripped keys escaped rejection. | test | **Verified:** `tests/test_v3_3_3_signoff_gate.py`, `tests/test_v3_3_4_security_patch.py`, `tests/test_v3_4_run2_fixes.py` |
| `SOT-GOV-006` | The store shall enforce multi-party distinct-actor approval on controlled targets belonging to a declared interface boundary. | Must | Prevents one party from unilaterally altering cross-organization interfaces (Brief FM-6, FM-8). | test | **Verified:** `tests/test_cr_governance.py` |
| `SOT-GOV-007` | The store shall govern project authority policies as versioned store data and log every rejected authorization bypass attempt out-of-band without mutating the engineering event log. | Must | Separates mechanism from project procedures while preserving tamper-free security audit trails. | test | **Verified:** `tests/test_v2_0_beta4.py`, `tests/test_v2_0_beta5.py`, `tests/test_cr_governance.py` |
| `SOT-GOV-008` | The store shall support federated enterprise identity (OIDC/SSO) for human principal authentication in addition to file-backed tokens. | Should | Needed for multi-organization production deployments beyond local token files. | inspection | **Open:** `docs/known-gaps.md` (Clean-Room Governance Adoption — host/future work) |

---

### 4.5 Read Semantics and Freeze at Handover (`SOT-RD`)

| ID | Requirement ("shall") | Priority | Rationale | Verification | Trace |
|---|---|---|---|---|---|
| `SOT-RD-001` | On governed-reads stores, the default read mode (when `read_mode` is omitted or `governing`) shall return only accepted values, returning `null` with `candidate-only` status and listing unaccepted values in `pending_proposals` when no acceptance exists. | Must | Prevents agents from silently consuming unaccepted proposals or calculation results (Blind Run 8 gap patched in v3.3.5/v3.3.6). | test | **Verified:** `tests/test_v3_governed_reads.py`, `tests/test_v3_3_5_read_semantics.py`, `tests/test_v3_3_6_governing_reads.py` |
| `SOT-RD-002` | Governing reads shall retain the latest accepted value after subsequent unaccepted revisions or calculation rebinds and expose newer unaccepted values in `pending_proposals` until accepted. | Must | Prevents newer unaccepted runs from silently overwriting accepted design values (patched in v3.3.6). | test | **Verified:** `tests/test_v3_governed_reads_fixes.py`, `tests/test_v3_3_6_governing_reads.py` |
| `SOT-RD-003` | Head reads (`read_mode: head`) shall return the latest committed values and explicitly mark unaccepted fields and calculation results as `provisional`. | Must | Lets working agents see in-flight numbers while clearly distinguishing them from accepted basis (patched in v3.3.5). | test | **Verified:** `tests/test_v3_3_5_read_semantics.py`, `tests/test_v3_governed_reads.py` |
| `SOT-RD-004` | Baseline reads (`read_mode: baseline:<id>`) shall deterministically replay the immutable state at that baseline for entities, fields, and calculation bindings, unaffected by later head writes. | Must | Allows agents and auditors to tell frozen baselines apart from live data (Brief FM-8; patched in v3.3.5). | test | **Verified:** `tests/test_v3_governed_reads.py`, `tests/test_v3_3_5_read_semantics.py`, `tests/test_v3_4_run8_fixes.py` |
| `SOT-RD-005` | Point reads shall include inline status flags (`stale`, `suspect`, `provisional`, `conflicted`, `held`, `candidate-only`) and root causes without requiring separate status queries. | Must | Prevents agents from acting on compromised data they did not think to double-check (Brief FM-2, FM-9). | test | **Verified:** `tests/test_cr_reads.py`, `tests/test_v3_governed_reads.py`, `tests/test_v3_governed_reads_fixes.py` |
| `SOT-RD-006` | The store shall support two-party signed handover and contract freezes and block freezing while open findings, unsettled approvals, or open import debt remain. | Must | Ensures clean, auditable contractual handovers with no hidden liabilities (Brief FM-8). | test | **Verified:** `tests/test_v3_phase3.py`, `tests/test_v3_phase3_fixes_and_e2e.py`, `tests/test_v3_phase4.py` |
| `SOT-RD-007` | Once a handover or contract freeze is signed, the store shall enforce change-order control by default on frozen-scope mutations while permitting additive operational readings and inspection findings. | Must | Prevents silent post-handover drift (Blind Run 7 showed freeze must default to enforced change control). | test | **Verified:** `tests/test_v3_phase3.py`, `tests/test_v3_4_run7_fixes.py`, `tests/acceptance/test_multicaseh.py` |

---

### 4.6 Calculations and Qualification (`SOT-CLC`)

| ID | Requirement ("shall") | Priority | Rationale | Verification | Trace |
|---|---|---|---|---|---|
| `SOT-CLC-001` | The store shall pin each calculation binding to a named input set, tool identifier/version, code hash, and explicit input selectors, marking the binding stale whenever any selected input changes. | Must | Prevents stale calculation results from masquerading as current after upstream edits (Brief FM-2). | test | **Verified:** `tests/test_sot.py`, `tests/test_v2_0_alpha4.py`, `tests/test_v3_calc_qual.py` |
| `SOT-CLC-002` | The store shall deliver one canonical structured input payload to external calculators and reject results when declared inputs are missing or unconsumed. | Must | Eliminates silent partial calculations discovered in Blind Run 8. | test | **Verified:** `tests/test_v3_4_run8_fixes.py` |
| `SOT-CLC-003` | The store shall validate calculation input selector syntax before log replay and support explicit cross-input-set calculation references while failing closed on ambiguous or unknown targets. | Must | Gives fast, unambiguous selector errors and prevents silent cross-set mismatches. | test | **Verified:** `tests/test_v3_3_1_selectors.py`, `tests/test_v3_4_additions.py` |
| `SOT-CLC-004` | The store shall maintain a versioned calculator registry capturing code SHA-256, method basis, validity envelope, and reference-case verification results prior to human qualification. | Must | Ensures calculations rely on traceable, qualified engineering methods (Brief FM-7). | test | **Verified:** `tests/test_v3_calc_qual.py` |
| `SOT-CLC-005` | Project adoption of a shared library calculator shall verify the library event log's hash-chain integrity and exact version/hash pin before accepting the adoption. | Must | Prevents tampered or drifting shared calculators from entering a project store. | test | **Verified:** `tests/test_v3_calc_qual.py`, `tests/test_v3_4_run4_fixes.py` |
| `SOT-CLC-006` | Adopting a newer calculator version or withdrawing a qualified version shall propagate `stale` or `suspect` status to dependent bindings without silently overwriting their governing results. | Must | Preserves governing traceability until reruns are explicitly reviewed and accepted (Brief FM-2). | test | **Verified:** `tests/test_v3_calc_qual.py` |
| `SOT-CLC-007` | The store shall check calculation inputs against the adopted calculator's validity envelope and reject acceptance of out-of-envelope results without governed disposition. | Must | Prevents extrapolating engineering correlations beyond their qualified physical range. | test | **Verified:** `tests/test_v3_calc_qual.py`, `tests/test_v3_4_run4_fixes.py` |

---

### 4.7 Change Control, Views, Stamps, and Deltas (`SOT-CHG`)

| ID | Requirement ("shall") | Priority | Rationale | Verification | Trace |
|---|---|---|---|---|---|
| `SOT-CHG-001` | Generated views (datasheets, specifications, schedules, P&ID sheets, matrices) shall embed a machine-verifiable stamp containing baseline, event sequence, and state hash. | Must | Makes stale or detached printouts detectable on sight (Brief FM-2, DCP core). | test | **Verified:** `tests/test_v3_slice1.py`, `tests/test_v3_slice2.py` |
| `SOT-CHG-002` | The store shall track per-reviewer read watermarks and compute delta summaries showing only changes since a reviewer's or agent's previous read. | Must | Avoids re-reading entire deliverables on every revision (Brief FM-9, DCP core). | test | **Verified:** `tests/test_v3_slice2.py`, `tests/test_cr_reads.py` |
| `SOT-CHG-003` | The store shall enforce a structured deliverable review chain with an assumption disposition queue and reject unrecognized review decision values with an actionable hint listing valid choices. | Must | Prevents silent assumption slip-through and ambiguous review outcomes (hardened after Blind Run 8). | test | **Verified:** `tests/test_review_chain.py`, `tests/test_v3_4_run8_fixes.py` |
| `SOT-CHG-004` | The store shall manage formal change orders linking rationale, scope, and human approval to post-freeze mutations. | Must | Provides full management-of-change auditability after baseline freeze (Brief FM-8). | test | **Verified:** `tests/test_v1_7.py`, `tests/test_v3_phase3.py`, `tests/test_v3_4_run7_fixes.py` |
| `SOT-CHG-005` | Controlled requirement deletion and clause movement shall require governed authorization and preserve full historical traceability. | Must | Prevents silent dropping of contractual requirements. | test | **Verified:** `tests/test_v3_slice1.py`, `tests/test_v3_slice1_rework.py` |
| `SOT-CHG-006` | The store shall cascade staleness automatically across arbitrary user-defined dependency edges in addition to built-in calculation, source-clause, and allocation links. | Should | Extends staleness awareness to custom cross-discipline relationships. | inspection | **Partial:** `tests/test_cr_reads.py`; remaining gap in `docs/known-gaps.md` (FR-13 / QA-03) |

---

### 4.8 Test Mode and External Export (`SOT-TST`)

| ID | Requirement ("shall") | Priority | Rationale | Verification | Trace |
|---|---|---|---|---|---|
| `SOT-TST-001` | The store shall allow a token-bound human admin to declare store-level test mode irreversibly and shall reject any attempt to disable test mode or declare it as an agent or non-admin. | Must | Prevents production stores from disguising agent-signed sandbox work as human-approved engineering. | test | **Verified:** `tests/test_v3_4_additions.py`, `tests/test_v3_4_run2_fixes.py`, `tests/acceptance/test_multicaseh.py` |
| `SOT-TST-002` | In test mode, committed events shall be stamped with `test_mode: true` and explicit `principal_type`, permitting agent sign-offs while preserving separation-of-duties rules. | Must | Enables realistic autonomous rehearsal and evaluation without eroding SoD discipline. | test | **Verified:** `tests/test_v3_4_additions.py`, `tests/test_v3_4_run4_fixes.py` |
| `SOT-TST-003` | In test mode, internal rendered views, view stamps, validation outputs, and handover freezes shall carry visible test-mode watermarks or `test_only: true` flags. | Must | Ensures test-mode artifacts cannot be mistaken for production engineering deliverables. | test | **Verified:** `tests/test_v3_4_additions.py`, `tests/test_v3_4_run2_fixes.py` |
| `SOT-TST-004` | External document export shall always require a token-bound human principal (even in test mode) and shall write zero output or companion files when rejected, leaving any pre-existing target file untouched. | Must | Guarantees no agent can release unreviewed files outside the store boundary (verified 100% across Blind Runs 2–9). | test | **Verified:** `tests/test_v3_4_additions.py`, `tests/test_v3_4_run2_fixes.py`, `tests/acceptance/test_multicaseh.py` |
| `SOT-TST-005` | Authorized external exports shall strip internal test-mode banners from the document body, record an immutable export event, and emit a manifest with matching SHA-256 hash, `test_mode` flag, and distinct agent vs. human sign-off counts. | Must | Gives external recipients clean deliverables paired with verifiable provenance and sign-off transparency. | test | **Verified:** `tests/test_v3_4_additions.py`, `tests/test_v3_4_run4_fixes.py`, `tests/acceptance/test_multicaseh.py` |

---

### 4.9 Interfaces, Parity, Error Classification, and Agent Discovery (`SOT-API`)

| ID | Requirement ("shall") | Priority | Rationale | Verification | Trace |
|---|---|---|---|---|---|
| `SOT-API-001` | The store shall provide equivalent read, write, and governance enforcement across CLI and structured agent protocol (MCP) interfaces. | Must | Ensures agents using MCP cannot bypass rules enforced on CLI, nor suffer missing capabilities. | test | **Verified:** `tests/test_v3_4_fix_round.py`, `tests/test_v3_4_run2_fixes.py`, `tests/test_v3_4_run3_fixes.py` |
| `SOT-API-002` | The store shall expose a fast orientation summary (project metadata, settled vs. open items, maturity, alerts, and next actions) without requiring a full log read. | Must | Lets newly joined agents orient in one call (Brief FM-9, DCP core). | test | **Verified:** `tests/test_cr_reads.py`, `tests/test_read_ergonomics.py`, `tests/test_cr_governance.py` |
| `SOT-API-003` | The store shall support targeted structured queries by identifier, alias, kind, field, and batch lookup so agents request only the slice of data they need. | Must | Minimizes context bloat and supports exact-slice DCP retrieval (Brief FM-9). | test | **Verified:** `tests/test_cr_reads.py`, `tests/test_read_ergonomics.py`, `tests/test_v3_4_run8_fixes.py` |
| `SOT-API-004` | The store shall distinguish governance rejections (returning specific machine-readable rule codes) from infrastructure failures (I/O, lock timeout, parse, unexpected) via distinct error classes and exit codes. | Must | Prevents infrastructure errors from being misinterpreted as governance rejections (or vice versa). | test | **Verified:** `tests/test_error_classification.py`, `tests/test_rejection_structure.py` |
| `SOT-API-005` | The store shall provide self-describing command/tool schemas and actionable error hints when callers omit required arguments or pass invalid vocabulary values. | Should | Reduces agent trial-and-error and harness friction observed across blind runs. | test | **Verified:** `tests/test_v3_3_1.py`, `tests/test_v3_4_additions.py`, `tests/test_v3_4_run8_fixes.py` |
| `SOT-API-006` | The store shall support multi-field atomic candidate confirmation and core orphan-link validation for typed entity links. | Should | Reduces boilerplate when confirming multi-field ingested databoxes and protects topology links. | inspection | **Partial:** `tests/test_p4_candidate_gaps.py`; remaining gap in `docs/known-gaps.md` (P4-6) |
| `SOT-API-007` | The store shall push proactive notifications to subscribed agents when previously read facts or dependencies go stale, are superseded, or change. | May | Reduces polling overhead for long-running multi-agent workflows (DCP delta surfacing). | analysis | **Open:** not implemented or tested (pull-based delta queries only today) |

---

### 4.10 Full Project Lifecycle, Assets, and Brownfield Reconciliation (`SOT-LCY`)

| ID | Requirement ("shall") | Priority | Rationale | Verification | Trace |
|---|---|---|---|---|---|
| `SOT-LCY-001` | The store shall track canonical project lifecycle stages (`concept` through `decommissioned`) and per-subsystem maturity gates with human-governed transitions. | Must | Aligns data authority with real physical engineering phase gates (Brief FM-8). | test | **Verified:** `tests/test_v3_phase3.py`, `tests/test_cr_governance.py` |
| `SOT-LCY-002` | The store shall preserve asset identity across renames, replacements, rerates, and decommissioning, triggering calculation suspicion on rerates and checking required replacement certifications. | Must | Prevents loss of equipment history across procurement and operations (Brief FM-8). | test | **Verified:** `tests/test_v3_phase3.py`, `tests/test_v3_phase3_hardening.py` |
| `SOT-LCY-003` | The store shall track inspection findings and conditional regulatory approvals with deterministic expiry and condition-check alerts. | Must | Prevents expired permits or unresolved inspection findings from passing unnoticed. | test | **Verified:** `tests/test_v3_phase3.py`, `tests/test_v3_phase3_fixes_and_e2e.py` |
| `SOT-LCY-004` | The store shall enforce declared external-system roles (a/b/c), reject undeclared systems, and verify input read-back against stamped hashes when pulling results from bound external models. | Must | Stops simulators and historians from silently overwriting store facts or returning drifted outputs (Brief FM-1, FM-7). | test | **Verified:** `tests/test_v3_phase4.py`, `tests/test_security_auth_fail_closed.py` |
| `SOT-LCY-005` | The store shall capture unmodeled passages from legacy brownfield documents as explicit `import_debt` entities until reconciled and report `modeled`, `debt_held`, `excluded`, and `lost` counts on round-trip audits. | Must | Makes brownfield ingestion gaps visible rather than silently dropping legacy requirements. | test | **Verified:** `tests/test_v3_phase4.py` |
| `SOT-LCY-006` | The store shall extract text from scanned/image-only PDFs via OCR and render graphical 3D CAD views directly from store geometry. | May | Useful for legacy paper archives and visual checking, but outside current stdlib-only scope. | inspection | **Open:** `docs/paper.md` (§4 Honest Limitations) |

---

### 4.11 Multi-Case Operating Envelopes — EXPERIMENTAL (`SOT-MC`)

> **Experimental Status:** Multi-case operating envelopes are **disabled by default** in v3.4.0 and gated behind explicit human-admin opt-in. Six defects confirmed in Blind Run 9 remain open (tracked below and in `docs/known-gaps.md`).

| ID | Requirement ("shall") | Priority | Rationale | Verification | Trace |
|---|---|---|---|---|---|
| `SOT-MC-001` | The store shall reject multi-case writes with a specific rule code and opt-in hint unless a token-bound human admin has enabled the experimental multi-case feature, and shall mark all multi-case read outputs with `experimental: true`. | Must | Prevents production projects from silently relying on known-defective experimental behavior. | test | **Verified:** `tests/test_v3_4_experimental_gating.py` |
| `SOT-MC-002` | The store shall represent operating cases as sparse acyclic overrides inheriting from base facts, validate allowed categories against project policy, and require human authority for case activation, retirement, reactivation, and N/A dispositions. | Must | Avoids duplicating entire equipment datasets per operating condition (Brief FM-1, FM-6). | test | **Verified:** `tests/test_v3_multi_case.py`, `tests/test_v3_4_run2_fixes.py`, `tests/test_v3_4_run3_fixes.py` |
| `SOT-MC-003` | The store shall support dynamic and explicit case sets with deterministic membership hashes and execute only stale or affected cases during incremental multi-case calculation runs. | Must | Keeps multi-case recalculation deterministic and avoids unnecessary re-runs. | test | **Verified:** `tests/test_v3_multi_case.py`, `tests/test_v3_4_run5_fixes.py` |
| `SOT-MC-004` | Multi-case calculation execution shall normalize sparse case override quantities to the declared base or calculator contract unit before invoking external calculators. | Must | Passing raw un-normalized override numbers (e.g., `kg/min` or `t/h` as `kg/s`) produced physically invalid results in Blind Run 9. | test | **Open (contradicted by code):** `docs/known-gaps.md` (v3.4.0 Experimental Multi-Case — E03.7) |
| `SOT-MC-005` | Multi-case envelope derivation shall convert compatible output units (such as `kW` to `MW`) into the declared envelope rule's target unit before computing bounding values. | Must | Missing compatible-unit conversion corrupted governing envelope values in Blind Run 9. | test | **Open (contradicted by code):** `docs/known-gaps.md` (v3.4.0 Experimental Multi-Case — E03.8) |
| `SOT-MC-006` | Downstream calculation bindings referencing per-case outputs via `@cases` selectors shall resolve and recompute cleanly without failing or leaving bindings stale. | Must | Blind Run 9 showed `@cases` bound cleanly but failed during recomputation, leaving strict validation warnings. | test | **Open (contradicted by code):** `docs/known-gaps.md` (v3.4.0 Experimental Multi-Case — E09.3) |
| `SOT-MC-007` | Multi-case calculation execution against a dynamic case set resolving to zero active cases shall reject with `missing_declared_inputs` rather than succeeding with zero mutations. | Must | Prevents silent no-op runs when a dynamic case filter matches nothing (Blind Run 9 — E10.4). | test | **Open (contradicted by code):** `docs/known-gaps.md` (v3.4.0 Experimental Multi-Case — E10.4) |
| `SOT-MC-008` | The store shall reject approval or governing acceptance of an operating case whose calculation results fall outside the calculator's validity envelope across every approval command path. | Must | In Blind Run 9, governing acceptance rejected out-of-envelope cases, but generic `approve` accepted one (E14.3). | test | **Partial (contradicted on `approve`):** `tests/test_v3_4_run4_fixes.py`; gap in `docs/known-gaps.md` (E14.3) |
| `SOT-MC-009` | Governing reads on a multi-case binding after an unaccepted per-case rerun shall expose the newer unaccepted value in `pending_proposals` until accepted. | Must | In Blind Run 9, governing reads after an uprated per-case rerun returned empty `pending_proposals` (E19.4b). | test | **Open (contradicted by code):** `docs/known-gaps.md` (v3.4.0 Experimental Multi-Case — E19.4b) |

---

## 5. Traceability Summary

| Group | Code | Total | Verified | Partial | Open | Scope |
|---|---|---:|---:|---:|---:|---|
| Record Integrity & Event Log | `SOT-LOG` | 8 | 8 | 0 | 0 | CORE (Stable) |
| Single-Source Facts, Units & Spatial/Connectivity | `SOT-DAT` | 8 | 8 | 0 | 0 | CORE (Stable) |
| Provenance, Lineage, Evidence & Provisional | `SOT-PRV` | 7 | 6 | 1 | 0 | CORE (Stable) |
| Governance, Sign-Off & Separation of Duties | `SOT-GOV` | 8 | 6 | 1 | 1 | CORE (Stable) |
| Read Semantics & Handover Freeze | `SOT-RD` | 7 | 7 | 0 | 0 | CORE (Stable) |
| Calculations & Qualification | `SOT-CLC` | 7 | 7 | 0 | 0 | CORE (Stable) |
| Change Control, Views, Stamps & Deltas | `SOT-CHG` | 6 | 5 | 1 | 0 | CORE (Stable) |
| Test Mode & External Export | `SOT-TST` | 5 | 5 | 0 | 0 | CORE (Stable) |
| Interfaces, Parity, Errors & Discovery | `SOT-API` | 7 | 5 | 1 | 1 | CORE (Stable) |
| Full Lifecycle, Assets & Brownfield | `SOT-LCY` | 6 | 5 | 0 | 1 | CORE (Stable) |
| Multi-Case Operating Envelopes | `SOT-MC` | 9 | 3 | 1 | 5 | **EXPERIMENTAL** |
| **Total (CORE)** | — | **69** | **62** | **4** | **3** | **58 of 60 CORE Must requirements verified** |
| **Total (All Groups)** | — | **78** | **65** | **5** | **8** | — |

---

## 6. Conformance and Blind Evaluation Scoring

An implementation claims **CORE conformance** to this specification when every **Must** requirement in groups `SOT-LOG` through `SOT-LCY` is satisfied. **Experimental conformance** for `SOT-MC` is evaluated separately and must remain opt-in until all `SOT-MC` Must requirements pass.

Conformance is verified through **two-phase blind evaluations** in addition to unit and acceptance test suites:

1. **Phase 1 (Blind Execution):** An independent physical engineering scenario (multi-store, multi-actor, covering CLI and structured agent-protocol paths) is executed against the target commit without access to the scoring key. Complete command logs, responses, read-only checkpoint audits, and friction notes are committed and pushed before opening any key.
2. **Phase 2 (Key-Verified Scoring):** A SHA-256-verified scoring key is opened and scored strictly against the committed Phase 1 log. Every miss is classified as **security** (unauthorized write, leaked file, or broken isolation), **product** (incorrect state, missing rejection, or wrong rule code), or **harness** (command-syntax deviation backed by exact command evidence).
3. **Release Bars:**
   - **Security misses:** `0` (100% refusal with zero log mutations and zero leaked output files across all must-reject probes).
   - **Overall events:** `>= 90%` of scored scenario events passing all steps.
   - **Checkpoints:** `>= 5 / 6` passing with **100% zero-mutation read integrity** and CLI/protocol parity.
   - **Strict validation:** Clean (`0` errors, `0` blocking warnings) across all intended-final stores.
   - **Gating rule:** Any subsystem failing the stable release bar must be either fixed and re-verified or explicitly gated behind human-admin opt-in as `EXPERIMENTAL` with open defects published in `docs/known-gaps.md`.
