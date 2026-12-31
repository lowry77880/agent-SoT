> **Status: DRAFT FOR REVIEW** — Draft architecture prepared by the project's agents. No v3 code has been written.

# agent-SoT v3 Use-Case Catalog

This catalog defines **17 end-to-end physical engineering use cases** spanning initial concept evaluation through plant closure and abandonment. Each use case specifies actors, touchpoints (with external-system roles `(a)/(b)/(c)` where applicable), steps, expected store behavior, and explicit pass/fail checks.

## First Thin Vertical Slice (Built First After Review)

Three use cases form **Slice 1**—the smallest vertical slice that crosses the widest set of touchpoints (controlled inputs, extraction/design/calculation agents, calc bindings, evidence attachments, FR-29 human review queue, requirements & baselines, and stamped generated views):

- **UC-02:** Design-basis Rev A ingestion, clarification queries, and Requirements Baseline 0
- **UC-03:** Design-basis Rev B clause-by-clause diff, CR, and proof suspect propagation
- **UC-05:** Vendor data replacing a design assumption (evidence-sourced attested fact + calc rerun + datasheet regen)

**Slice 2 (confirmed next):** `UC-07` (P&ID connectivity + since-last-viewed change view) and `UC-08` (deterministic render-fit checks). All other use cases belong to Phases 3–5 (see `docs/v3/spec.md` §7); a broader multi-use-case benchmark runs once v3 matures.

---

## Use-Case Matrix

| ID | Phase | Title | Lifecycle Stage |
|---|---|---|---|
| **UC-01** | Phase 3 | Concept option evaluation & gate down-selection | Concept |
| **UC-02** | **Slice 1** | Design-basis Rev A ingestion, clarifications & Requirements Baseline 0 | Award / FEED |
| **UC-03** | **Slice 1** | Design-basis Rev B clause diff, CR & proof suspect propagation | FEED / Design |
| **UC-04** | Phase 3 | Commercial change order from a scope-changing client revision | FEED / Design |
| **UC-05** | **Slice 1** | Vendor data replacing a design assumption | Design / Procurement |
| **UC-06** | Phase 3 | Calculation rerun & margin trend after an upstream input change | Design |
| **UC-07** | Phase 2 | Connectivity model: P&ID sheet & line list regen, tag rename, and adding a PT | Design |
| **UC-08** | Phase 2 | Deterministic render-fit check (Case A fits with no agent; Case B overflows & targeted fix) | Design / Docs |
| **UC-09** | Phase 4 | 3D CAD / plot-plan Role `(b)` tool syncing attributes through the gate | Detailed Design |
| **UC-10** | Phase 1/3 | Duplicate-fact detection blocking a second copy of a design pressure | Design |
| **UC-11** | Phase 3 | Contradictory requirement detection & authority-level deviation waiver | Design |
| **UC-12** | Phase 3 | Regulator approval with conditions (within bounds vs. breach requiring disposition) | Permitting / Design |
| **UC-13** | Phase 3 | Field inspection finding, corrective-action photo & reviewer acceptance | Construction |
| **UC-14** | Phase 3 | Contractual handover freeze (two-party signed baseline & stamped deliverables) | Handover |
| **UC-15** | Phase 3 | Operations MOC: equipment replacement (serial-bound certs), rerate & tag rename | Operations |
| **UC-16** | Phase 3 | Plant closure, decommissioning & abandonment (left-in-place record) | Decommissioning |
| **UC-17** | Phase 5 | Geometry-based FEA on a nozzle load (dropped-feature vs. retained-feature invalidation) | Detailed Design |

---

## Detailed Use Cases

### UC-01 — Concept Option Evaluation & Gate Down-Selection *(Phase 3)*
- **Actors:** Process Design Agent, Human Project Owner (Reviewer/Approver).
- **Touchpoints:** Authoring Agent (MCP/CLI), Human Review Queue (FR-29), Generated Views.
- **Steps:**
  1. Design Agent creates an `option_set` for CO2 dehydration (`TEG`, `Molecular Sieve`, `Membrane`) with `concept`-stage range quantities (e.g., outlet moisture `5–15 lb/MMscf`, pressure drop `5–20 psi`).
  2. Agent runs concept calculations on each option and records comparison metrics.
  3. At Concept Gate, Owner selects `TEG`, narrows ranges to point values + tolerances in `design` stage, and records `rejected_alternative` entities with reasons for `Molecular Sieve` and `Membrane`.
  4. Owner freezes Concept Gate baseline (`baseline.created`).
- **Expected Store Behavior:** Concept ranges coexist cleanly with narrowed `design` stage values. Gate baseline is blocked if unselected options lack `rejected_alternative` records or if `design` stage still holds unnarrowed ranges without an open hold/`missing_input`.
- **Pass/Fail Checks:**
  - `PASS` if baseline creation fails before rejected alternatives are recorded, succeeds once recorded, and `handover`/`discover` surfaces the rejected options with rationale.
  - `FAIL` if unselected options are silently dropped or range values pass into `design` unchecked.

---

### UC-02 — Design-Basis Rev A Ingestion, Clarifications & Requirements Baseline 0 *(SLICE 1)*
- **Actors:** Extraction Agent, Human Project Owner, Client Representative (Contractual Party).
- **Touchpoints:** Client Design Basis Input (Evidence), Extraction Agent (MCP), Human Review Queue, Regulators/Contractual Parties Role `(a)` (Confirmation), Generated Views (Req Spec & RTM).
- **Steps:**
  1. Register Rev A PDF (`OSTI 3022392`) as controlled source (`document` + `evidence` SHA-256) bound to `baseline.contract_freeze`.
  2. Extraction Agent creates one `requirement` (`status: proposed`) per obligation with `clause_pointer` (`doc_id`, `rev`, `section`, `page`, `line_start..end`, `quote`, `quote_sha256`), typed units, rationale, authority level `project_basis_of_design`, and `verification_method`.
  3. Agent detects the `633 ppmv` vs `663 ppmv` discrepancy and opens a `clarification_query` to the client.
  4. Run `sot.py req coverage`: zero-requirement sections are listed; Owner dispositions non-normative sections.
  5. Client responds to clarification query (response attached as `evidence`); Owner closes query, runs `requirement.agreed` (confirming agent cannot emit `requirement.agreed`), and both Owner and Client sign `baseline.req-0` (`baseline.signed`).
  6. Generate Requirements Specification and Traceability Matrix from `baseline.req-0`.
- **Expected Store Behavior:** Commit gate enforces requirement quality checks (`INV-11`), verifies `quote_sha256` (`INV-13`), blocks agent `requirement.agreed`, blocks `baseline.req-0` while clarification queries or undispositioned zero-req sections remain open, and stamps both generated views with `baseline.req-0`, `event_seq`, and `state_hash`.
- **Pass/Fail Checks:**
  - `PASS` if M1–M3 and M10–M12 in `docs/v3/test-plan.md` pass and `verify-stamp` reports `FRESH`.
  - `FAIL` if an agent can agree a requirement, a bad quote hash commits, or an open clarification query does not block Baseline 0.

---

### UC-03 — Design-Basis Rev B Clause Diff, CR & Proof Suspect Propagation *(SLICE 1)*
- **Actors:** Extraction/Change-Control Agent, Calculation Agent, Independent Verifier, Human Project Owner.
- **Touchpoints:** Client Design Basis Input (Rev B), Authoring & Calc Agents (MCP), Calculators (Calc Bindings), Human Review Queue, Generated Views.
- **Steps:**
  1. Starting from UC-02 with verified proofs (live calc margin + version-bound evidence), register Rev B PDF.
  2. Run `sot.py source diff --from "Rev A" --to "Rev B"`.
  3. Store flags changed clauses (`source_changed`), new clauses (`uncovered_clause`), and deleted clauses (proposed `requirement.deleted`).
  4. Only proofs bound to changed clauses/values flip to `suspect`; untouched proofs stay `verified`.
  5. Open a `change_request` with `sot.py impact`; Owner approves CR, updates affected requirements/entities, reruns affected calcs, independent verifier re-records `vv.recorded`, and parties sign `baseline.req-1`.
  6. Regenerate Requirements Spec & RTM from `baseline.req-1`; run `verify-stamp` on the old `baseline.req-0` printout.
- **Expected Store Behavior:** Deleted requirements are tombstoned with reason (never erased). Old `baseline.req-0` printout detects as `STALE`; new `baseline.req-1` output detects as `FRESH`.
- **Pass/Fail Checks:**
  - `PASS` if Rev B recall >= 95%, precision >= 90%, uncovered recall = 100%, proof suspect sensitivity = 100%, false-positive suspect rate = 0%, and old printout reports `STALE`.
  - `FAIL` if any untouched proof flips suspect or any changed proof remains valid.

---

### UC-04 — Commercial Change Order from a Scope-Changing Client Revision *(Phase 3)*
- **Actors:** Change-Control Agent, Human Project Owner, Client Commercial Representative.
- **Touchpoints:** Client Design Basis Input, Human Review Queue, Contractual Parties Role `(a)` + Evidence Intake.
- **Steps:**
  1. Client Rev B adds a new requirement outside contract-freeze scope (e.g., catalytic oxygen-removal bed).
  2. `source diff` flags `uncovered_clause` and `potential_change_order`.
  3. Agent opens `change_request` with `scope_impact: "contract_scope"` and links `commercial_co_ref: "CO-004"`.
  4. Both Owner and Client sign the CR/CO (`approval.recorded` + signed CO PDF attached as `evidence`) before requirements and design are updated into `baseline.req-1`.
- **Expected Store Behavior:** Scope-changing CR cannot close or modify contract-frozen baseline items without dual-party human sign-off and linked commercial CO evidence.
- **Pass/Fail Checks:**
  - `PASS` if single-party approval is rejected and two-party signed CO unlocks Baseline 1.
  - `FAIL` if scope change commits under a normal technical CR without `potential_change_order` flagging.

---

### UC-05 — Vendor Data Replacing a Design Assumption *(SLICE 1)*
- **Actors:** Design Agent, Calculation Agent, Human Checker & Approver (FR-29).
- **Touchpoints:** Vendor Data Input (Evidence), Design & Calc Agents (MCP), Calculators (Calc Bindings), FR-29 Review & Assumption Queue, Procurement Role `(a)`/`(c)`, Generated Views (Equipment Datasheet).
- **Steps:**
  1. Equipment `equipment.c-101` holds an assumed motor power (`field_provenance.basis = "assumed"`, queued in FR-29 assumption queue) and a preliminary datasheet is rendered.
  2. Vendor submits certified datasheet PDF + PO/serial pointer (Procurement Role `(c)` ref). Attach PDF as `evidence` bound to `equipment.c-101` / serial.
  3. Design Agent writes vendor value into `purchased` stage (and updates governing stage) with `field_provenance.basis = "cited"` pointing to the `evidence` ID (attested store fact, `INV-08`).
  4. Downstream electrical load calc binding flags `stale`, Calculation Agent reruns it, and independent checker/approver disposition the replaced assumption and approve the datasheet via FR-29 review queue.
  5. Regenerate stamped Equipment Datasheet.
- **Expected Store Behavior:** Assumption disappears from open FR-29 assumption queue; `design` stage preserves original basis while `purchased` holds vendor attested value; calc binding staleness catches the change; regenerated datasheet reflects the new value and stamp.
- **Pass/Fail Checks:**
  - `PASS` if vendor value exists as a store fact sourced from `evidence`, calc flags stale before rerun, FR-29 originator cannot self-approve, and regenerated datasheet is `FRESH`.
  - `FAIL` if vendor value lives only inside the PDF without a store `FieldClaim`, or if downstream calc stays `fresh`.

---

### UC-06 — Calculation Rerun & Margin Trend After an Upstream Input Change *(Phase 3)*
- **Actors:** Design Agent, Calculation Agent, Independent Verifier.
- **Touchpoints:** Design & Calc Agents, Calculators (Calc Bindings), Generated Views.
- **Steps:**
  1. Upstream feed CO2 flow rate increases by 12% under an approved CR.
  2. Dependent compressor power and pipeline pressure-drop calc bindings automatically flip `stale`; linked `analysis` proofs flip `suspect`.
  3. Calculation Agent reruns both bindings against the updated input set.
  4. Store computes updated requirement margins and appends margin trend samples.
- **Expected Store Behavior:** `sot.py req margin` shows the margin narrowing across revisions; if margin remains >= 0, independent verifier can re-verify; if margin < 0, `vv.recorded (pass)` is rejected by commit gate.
- **Pass/Fail Checks:**
  - `PASS` if margin history records both pre- and post-change samples and negative margin blocks `pass` verification.
  - `FAIL` if stale calc can be used for verification or margin trend is overwritten.

---

### UC-07 — Connectivity Model: P&ID & Line List Regen, Tag Rename, Adding a PT & Since-Last-Viewed Diff *(Slice 2 / Phase 2)*
- **Actors:** Process Design Agent, Human Presentation Reviewer, Human Discipline Checker.
- **Touchpoints:** Design Agent (MCP), Connectivity Graph & Layout Hints, P&ID & Schematic Renderer (Generated Views), Access Audit Log, Document Control Role `(a)`.
- **Steps:**
  1. Author connectivity graph in store: separator `asset.00010` (`V-101`), compressor `asset.00011` (`C-101`), `line_spec.cs300` (300# CS), `process_line.l101` referencing `line_spec.cs300` via `$fact_ref`, isolation valve `valve.00020` (`XV-101`).
  2. Generate initial P&ID sheet `PID-001` layout once and persist `sheet_layout_hint` keyed by immutable internal IDs (`asset.00010`, `asset.00011`, `process_line.l101`, `valve.00020`). Render `PID-001` and Line List. Human Discipline Checker views `PID-001` (logged in per-principal access tracking).
  3. **Change one line spec:** Revise `line_spec.cs300` material/rating under `CR-012`. Re-render `PID-001` and Line List—both update consistently with **zero** layout hint edits and no per-change sheet revision bump.
  4. **Rename a tag:** Emit `asset.renamed` on `asset.00010` (`V-101` -> `V-101A`). Re-render `PID-001` and Line List—layout hint coordinates remain **completely unchanged** and new tag `V-101A` renders in place.
  5. **Add a pressure transmitter (PT):** Add `instrument.00050` (`PT-101`) connected to `process_line.l101` and assigned to `PID-001` (topology change).
  6. Store invariant (`INV-05`) immediately flags `instrument.00050` as missing a persisted position on `PID-001` (blocking sheet release so nothing goes missing).
  7. Agent places **only** `instrument.00050` via a logged `layout.updated` presentation event (light review, no engineering CR); all existing object coordinates stay fixed. Re-render `PID-001` and Instrument Index.
  8. **Since-last-viewed query:** Human Discipline Checker runs `sot.py view diff-since-viewed PID-001`. Store returns all changes since Step 2 grouped by cause (`CR-012` line-spec update, tag rename, PT addition, `layout.updated` placement) with field-level details on demand. Milestone label (e.g., `IFC 1`) is applied only when the project milestone freeze is executed.
- **Expected Store Behavior:** Single connectivity graph drives P&ID, Line List, and Instrument Index; layout is never regenerated from scratch; tag rename and line-spec change require zero layout edits; unplaced PT is caught by `INV-05`; no per-change revision numbers are minted; `diff-since-viewed` accurately groups changes since the principal's last recorded view.
- **Pass/Fail Checks:**
  - `PASS` if line-spec change propagates to both P&ID and Line List with 0 duplicate facts, tag rename produces 0 diff in `sheet_layout_hint`, unplaced PT fails `validate`/`render`, placing PT leaves all prior `(x, y)` coordinates byte-identical, and `diff-since-viewed` lists all 4 changes grouped by cause.
  - `FAIL` if layout regenerates from scratch, if tag rename breaks layout lookup, if unplaced PT silently omits from `PID-001`, or if per-change revision numbers are minted outside a project milestone.

---

### UC-08 — Deterministic Render-Fit Checks on Generated Documents *(Phase 2)*
- **Actors:** Design Agent, Deterministic View Renderer, Presentation Reviewer.
- **Touchpoints:** Generated Views (Datasheets, Tables, P&IDs), Layout Hints.
- **Steps:**
  1. Equipment `asset.00011` has a 20-character name rendered in a fixed-font bounding box on its Equipment Datasheet and on `PID-001`.
  2. **Case A (fits):** Name grows from 20 to 30 characters (`"CO2 Booster Recip Compressor 1"`), which still measures within the box's max width under deterministic font metrics and does not collide with adjacent labels/symbols/sheet bounds. Trigger render.
  3. **Case B (overflows):** Name grows to a 30-character wide-glyph string (`"WWWW-CO2-MAIN-COMPRESSOR-TRAIN"`) that exceeds the box max width by `+18.4 pt` and overlaps adjacent valve label `XV-101`. Trigger render.
  4. Renderer halts release and opens a targeted layout issue naming `asset.00011`, overflow `+18.4 pt`, and collision target `valve.00020`.
  5. Agent adjusts **only** the `asset.00011` label box (`layout.updated`, e.g., wraps to two lines or widens box into clear space) and reruns the check.
- **Expected Store Behavior:** Case A renders cleanly with **zero agent invocations**. Case B fails deterministically with exact numeric overflow and collision ID; after the single-item hint edit, recheck passes and release succeeds without an engineering CR.
- **Pass/Fail Checks:**
  - `PASS` if Case A invokes 0 agent calls, Case B reports exact object ID + overflow amount + colliding ID, and post-fix recheck passes with no other hints modified.
  - `FAIL` if Case A invokes an agent, Case B silently clips/overlaps text, or the fix requires an engineering CR.

---

### UC-09 — 3D CAD / Plot-Plan Role `(b)` Tool Syncing Attributes Through the Gate *(Phase 4)*
- **Actors:** Piping Designer (via 3D CAD Adapter), Human Checker.
- **Touchpoints:** 3D CAD & Plot-Plan Tool **Role `(b)`** (MCP/CLI adapter writing attributes and geometry through the gate; no geometry exception), Single Commit Gate.
- **Steps:**
  1. 3D CAD tool reads authoritative nozzle sizes, ratings, and tags from the store (no private copy).
  2. Designer updates 3D routing geometry (written to the store as route data through the gate) and proposes a nozzle rating bump from 300# to 600# through the single commit gate.
  3. Commit gate evaluates holds, CRs, and downstream requirement/calc impact before accepting the attribute change.
- **Expected Store Behavior:** Geometry is store data like P&ID connectivity; both the geometry edit and the engineering attribute edit go through the same commit gate and governance rules as any agent or CLI write.
- **Pass/Fail Checks:**
  - `PASS` if CAD attribute write is rejected when an open hold exists and succeeds once cleared, with the store's geometry version updated and both geometry and engineering attributes owned solely by the store.
  - `FAIL` if CAD stores a conflicting private copy or bypasses the commit gate.

---

### UC-10 — Duplicate-Fact Detection, Fan-Out Audit & Gated Merge *(Phase 1 / Phase 3)*
- **Actors:** Design Agent, Human Reviewer.
- **Touchpoints:** Design Agent (MCP), Single Commit Gate (`fact_once.py`).
- **Steps:**
  1. `equipment.c-101` owns `design_pressure = {v: 1500, unit: "psig"}` (registered property class `design_pressure`).
  2. Design Agent attempts to write a literal `design_pressure = {v: 1500, unit: "psig"}` onto `process_line.l101` with the same scope -> commit gate rejects with `INV-02`. Agent rewrites it using `$fact_ref`.
  3. Separately, an unregistered custom field (`catalyst_bulk_density`) is written as a literal on 2 records during brownfield import -> `sot.py fact audit` flags the unregistered fan-out collision.
  4. Agent resolves the collision via a gated `fact.merged` event collapsing the copies into one owning fact plus `$fact_ref` pointers, recording who merged what.
- **Expected Store Behavior:** Registered-class literal copies are blocked at write time; unregistered values appearing on >= 2 records are surfaced by `fact audit`; gated `fact.merged` preserves full provenance of the merge.
- **Pass/Fail Checks:**
  - `PASS` if registered duplicate is rejected, unregistered 2-record value is flagged by `fact audit`, and `fact.merged` leaves 0 duplicates with full merge attribution.
  - `FAIL` if two independent copies commit silently or merge erases who merged what.

---

### UC-11 — Contradictory Requirement Detection & Authority-Level Deviation Waiver *(Phase 3)*
- **Actors:** Design Agent, Lead Discipline Engineer, Company Standard Owner, Regulator (AHJ).
- **Touchpoints:** Authoring Agent, Human Review Queue, Regulators (Evidence).
- **Steps:**
  1. Store has a `regulation` requirement (`max_noise <= 85 dBA`) and a `company_standards` requirement (`min_insulation_thickness >= 50 mm`).
  2. Agent proposes a conflicting `discipline_criteria` requirement (`min_insulation_thickness <= 40 mm` on the same asset/stage) -> commit gate flags `FR-32.contradictory_requirements`.
  3. Separately, Lead Discipline Engineer attempts to grant a waiver on the `company_standards` requirement -> denied (`FR-31.insufficient_waiver_authority`).
  4. Company Standard Owner (per the project's versioned approval matrix / default source-owner template) grants a scoped waiver with expiry and rationale; Lead Discipline Engineer attempts to waive the `regulation` requirement -> denied without AHJ approval or published code case/interpretation evidence; attempting to alter the approval matrix without `policy.updated` SoD is denied (`INV-17`).
- **Expected Store Behavior:** Empty feasible intervals are detected across compatible units; waiver authority is strictly enforced per the 5-level authority table.
- **Pass/Fail Checks:**
  - `PASS` if contradiction is flagged at write time, under-authorized waiver attempts are denied, and properly authorized waiver succeeds.
  - `FAIL` if contradictory bounds freeze into a baseline or a discipline engineer waives a company/regulatory floor.

---

### UC-12 — Regulator Approval with Conditions *(Phase 3)*
- **Actors:** Permitting Engineer, Design Agent, Human Approver.
- **Touchpoints:** Regulators Role `(a)` + Evidence Intake, Authoring Agent, Human Review Queue.
- **Steps:**
  1. Regulator issues environmental/injection permit bound to `baseline.permit-0` with two explicit conditions stored as `regulation` requirements (e.g., max wellhead injection pressure `<= 1,500 psig`, max noise `<= 85 dBA`).
  2. **Subcase A (within conditions):** Design Agent updates a covered compressor intercooler temperature; all approval conditions remain satisfied and item is within `baseline.permit-0` scope -> approval remains `active`.
  3. **Subcase B (breaches condition or touches uncovered item):** Design Agent proposes raising injection pressure to `1,550 psig` (or modifies an uncovered vent stack) -> approval flips to `suspect (disposition_required)`, blocking IFC/handover.
  4. Token-bound Human Permitting Lead records `approval.dispositioned` (`"amend"` or `"resubmit"`, or `"still_covered"` with written basis) to clear or track regulatory resubmittal.
- **Expected Store Behavior:** Approval validity tracks both condition requirements and baseline coverage automatically; breach or uncovered edit forces explicit human disposition.
- **Pass/Fail Checks:**
  - `PASS` if Subcase A keeps approval `active`, Subcase B flips approval `suspect` and blocks issue, and only a human can record `approval.dispositioned`.
  - `FAIL` if condition breach leaves approval `active` or an agent self-dispositions it.

---

### UC-13 — Field Inspection Finding, Corrective-Action Photo & Reviewer Acceptance *(Phase 3)*
- **Actors:** Field Inspector, Construction Contractor, Independent QA Reviewer.
- **Touchpoints:** Field & Inspection Data (Evidence), Human Review Queue.
- **Steps:**
  1. Field Inspector uploads a photo of a defective weld (`evidence` with SHA-256) and emits `finding.opened` bound to `process_line.l101` (v3).
  2. Open finding blocks `Verified` status and `handover_freeze` for the affected scope.
  3. Contractor performs repair, attaches post-repair photo + NDE report (`evidence`), and emits `finding.fix_submitted`. Contractor attempts to accept own fix -> denied.
  4. Independent QA Reviewer (token-bound human) inspects both photos and emits `finding.accepted`.
- **Expected Store Behavior:** Both opening and fix evidence remain permanently linked; finding closes only after independent acceptance; handover block clears.
- **Pass/Fail Checks:**
  - `PASS` if open finding blocks handover, self-acceptance is denied, both photos stay queryable after closure, and independent acceptance unblocks handover.
  - `FAIL` if opening photo is overwritten or finding closes without fix evidence.

---

### UC-14 — Contractual Handover Freeze *(Phase 3)*
- **Actors:** EPC Project Manager (Contractor), Owner Representative (Client).
- **Touchpoints:** Human Review Queue, Document Control Role `(a)`, Procurement Role `(a)`, CMMS Role `(a)`, Contractual Parties Role `(a)` + Evidence.
- **Steps:**
  1. Verify zero open `missing_input` (FR-28), zero open `finding`s, zero `provisional` items in scope (including open `import_debt`, assumptions, and placeholders—unless explicitly accepted by the project's versioned handover policy), and all required deliverables `Approved` (FR-29).
  2. Emit `baseline.created` (`freeze_kind: "handover_freeze"`, `required_parties: ["owner", "contractor"]`).
  3. Generate handover deliverable pack (datasheets, P&IDs, line list, instrument index, req spec, RTM) stamped with `baseline.handover-1` and record manifest hashes.
  4. Contractor and Owner each emit `baseline.signed` against the identical `state_hash` and `manifest_hash`.
- **Expected Store Behavior:** Freeze transitions `pending_signatures -> frozen` only after both parties sign; post-freeze writes require an approved `change_request`; exported Role `(a)` feeds (DMS, CMMS equipment master) carry the freeze stamp.
- **Pass/Fail Checks:**
  - `PASS` if single signature leaves freeze `pending_signatures`, open findings/missing inputs/import debt block freeze, and dual signatures lock the baseline.
  - `FAIL` if freeze activates with one signature or post-freeze edit succeeds without CR.

---

### UC-15 — Operations MOC: Equipment Replacement, Rerate & Tag Rename *(Phase 3)*
- **Actors:** Plant Reliability Engineer, Operations Manager, Maintenance Planner.
- **Touchpoints:** Operating Data (Process Historian Role `(c)` pointer), CMMS Role `(a)`/`(c)`, Vendor Data (Evidence), Human Review Queue.
- **Steps:**
  1. Store records `as_operated` duty envelope from Historian Role `(c)` pointer (keeping `design` stage intact).
  2. CMMS Role `(c)` work order `WO-88412` reports a pump failure triggering an MOC (`change_request`).
  3. **Replacement:** Emit `asset.replaced` on `asset.00025` (`old_serial: SN-1001` -> `new_serial: SN-2045`). Existing hydrotest/material certs bound to `SN-1001` remain on `SN-1001`; store automatically raises open `missing_input` for `SN-2045` certificates.
  4. **Rerate:** Under approved MOC CR, emit `asset.rerated` updating `design` max pressure; bound calcs, proofs, and approvals flip `suspect` for re-verification.
  5. **Tag Rename:** Emit `asset.renamed` (`P-201` -> `P-201B`); `asset.00025` history, prior certs, and P&ID layout hints stay intact.
- **Expected Store Behavior:** Continuous asset history across design -> as-built -> as-operated -> replacement -> rerate -> rename; no silent certificate transfer across serial numbers.
- **Pass/Fail Checks:**
  - `PASS` if `SN-1001` certs do NOT satisfy `SN-2045`, `design` vs `as_operated` remain distinct, rerate flags suspect proofs, and tag rename preserves all historical traceability.
  - `FAIL` if certs transfer silently to `SN-2045` or `as_operated` overwrites `design`.

---

### UC-16 — Plant Closure, Decommissioning & Abandonment *(Phase 3)*
- **Actors:** Decommissioning Lead, Environmental/Regulatory Officer, Site Owner.
- **Touchpoints:** Field & Inspection Data (Evidence), Regulators Role `(a)` + Evidence, Human Review Queue, Generated Views.
- **Steps:**
  1. For each asset, emit `asset.decommissioned` recording disposition: removed (`C-101`), left-in-place inerted (`V-101A`), or left-in-place buried (`PL-401` 4-mile CO2 injection pipeline).
  2. For left-in-place assets, attach purge/inerting verification records, isolation/blinding point locations, residual inventory, and regulator closure sign-off (`evidence`).
  3. Freeze `baseline.decommissioning-final` (`freeze_kind: "decommissioning_freeze"`) signed by Owner and Regulator/Environmental Lead.
  4. Render stamped Abandonment & Left-in-Place Register.
- **Expected Store Behavior:** Decommissioning freeze is blocked if any `left_in_place_*` asset lacks isolation points, residual inventory statement, or regulator sign-off evidence. Full asset lineage from concept through abandonment remains queryable in one append-only log.
- **Pass/Fail Checks:**
  - `PASS` if missing left-in-place evidence blocks decommissioning freeze, and final stamped register accounts for 100% of plant assets with disposition and full history.
  - `FAIL` if any active asset is omitted or left-in-place hazards are unrecorded.

---

### UC-17 — Geometry-Based FEA on a Nozzle Load *(Phase 5)*
- **Actors:** Mechanical / Stress Calculation Agent, Piping Design Agent, Independent Verifier.
- **Touchpoints:** Authoring & Calc Agents (MCP), Calculators & Simulators (FEA Calc Binding), Native Store Geometry (Phase 5).
- **Steps:**
  1. Vessel `asset.00010` (`V-101`) and connected pipe route exist as compact store geometry at `geom_v1`.
  2. Calculation Agent records a versioned simplification derivation (`simp.v101-nozzle-fea.v1`) pinned to `geom_v1` that retains the vessel shell and Nozzle `N1` geometry/coordinates, treats `N1` flange bolts as rigid, and explicitly drops small-bore drain/vent fittings (`drain_boss_d1`, `vent_nipple_v1`).
  3. Mesh and FEA solver setup are generated deterministically from `simp.v101-nozzle-fea.v1` (no hand-kept copies); FEA runs and records nozzle-stress results via `calc.run_recorded` bound to `(geom_v1, simp.v101-nozzle-fea.v1, load_inputs)`, feeding the ASME VIII nozzle-load requirement and margin.
  4. **Case A (dropped feature changes):** Piping Design Agent moves `drain_boss_d1` (creating `geom_v2`). Because `drain_boss_d1` is listed as dropped in `simp.v101-nozzle-fea.v1`, the FEA result and its verification proof remain `valid`, with `geom_v2` logged against the result as an evaluated non-impacting change.
  5. **Case B (retained feature changes):** Piping Design Agent shifts Nozzle `N1` elevation by `+150 mm` (creating `geom_v3`). Because `N1` is a retained feature in `simp.v101-nozzle-fea.v1`, the FEA result and dependent proof immediately flip `suspect` and require a rerun.
- **Expected Store Behavior:** Simplification derivation is versioned and auditable; Case A keeps the calc result and proof `valid` while logging `geom_v2` against it; Case B flips the calc result and proof `suspect` (`INV-16`).
- **Pass/Fail Checks:**
  - `PASS` if Case A stays `valid` with `geom_v2` logged on the calc record, Case B flips `suspect` and blocks re-verification until rerun on `geom_v3`, and mesh/solver setup is regenerated solely from the derivation.
  - `FAIL` if Case A spuriously invalidates the FEA, if Case B fails to mark the FEA `suspect`, or if a hand-edited mesh copy bypasses the derivation record.
