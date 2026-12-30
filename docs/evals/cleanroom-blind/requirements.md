# Requirements Specification: Agent-First Engineering Source of Truth

**Document Status:** Clean-Room Requirements Specification (Stage 1 — Problem & Requirements Only)  
**Scope:** General-purpose, multi-discipline engineering source of truth designed for AI agents as primary users across the full capital-project lifecycle (concept through commissioning and startup), while keeping human engineers in charge of safety-critical and commercial decisions.  
**Grounding Basis:** Observed information behaviors in the public UK White Rose Carbon Capture and Storage (CCS) Front End Engineering Design (FEED) corpus (documents K01–K41, March 2015 – March 2016).

---

## 1. Stakeholders and Agent Personas

### 1.1 Human Stakeholders (Decision Authorities & Oversight)

1. **Lead Process / Discipline Engineer (EPC or Owner):** Accountable for technical correctness within a discipline (process, piping, mechanical, instrumentation/control, civil/structural, offshore, subsurface/reservoir, electrical). Reviews agent-prepared change impact assessments, resolves conflicts, and holds final sign-off authority on design parameters and assumptions.
2. **Process Safety / HSE Engineer:** Accountable for hazard identification (HAZID), hazard and operability studies (HAZOP), Safety Integrity Level (SIL) allocation, ALARP demonstrations, regulatory safety compliance (e.g., COMAH), and safety-critical operating limits. Must approve any change touching safety limits, relief/HIPPS protection, or hazardous-material inventories.
3. **Project / Engineering Manager (EPC & Client Oversight):** Accountable for cross-discipline consistency, interface control across commercial boundaries (e.g., Capture Power Limited vs. National Grid Carbon), schedule/cost trade-offs, value engineering governance, and phase-gate readiness.
4. **Commercial / Regulatory Manager:** Accountable for contractual battery-limit commitments, custody transfer and fiscal/regulatory metering agreements (e.g., EU ETS approvals with the Environment Agency), permitting conditions, and capital/operating cost approvals.
5. **Incoming Phase Team (New EPC Contractor & New Client Oversight Team):** Engineers and managers onboarding at a phase transition (e.g., Pre-FEED to FEED, FEED to Detailed Design/EPC, EPC to Commissioning & Startup) who did not participate in earlier phases and need rapid, trustworthy access to current design truth, open holds, assumptions, and why rejected options were ruled out.
6. **Commissioning, Startup & Operations Engineer:** Consumes verified design limits, operating philosophies, turndown/startup envelopes, and safety interlock setpoints to prepare operating procedures and execute safe startup.

### 1.2 AI Agent Personas (Primary System Users)

1. **Ingestion & Extraction Agent:** Processes incoming engineering deliverables—multi-page PDFs, scanned P&IDs/PFDs, dense equipment lists, and heat-and-material balance tables—extracting parameters, units, footnotes, stream/equipment identifiers, requirements, assumptions, decisions, and open holds while recording source location and extraction confidence.
2. **Consistency & Conflict-Detection Agent:** Continuously compares newly ingested or proposed values against existing authoritative values across documents, disciplines, and organizational scopes; detects unit mismatches, footnote overrides, stale revisions, and unpropagated late-phase decisions.
3. **Change-Impact & Ripple-Analysis Agent:** Given a proposed change to a parameter, requirement, or operating mode, traces all dependent equipment, calculations, safety studies, interface agreements, and downstream deliverables across disciplines and compiles a structured review package for human engineers.
4. **Discipline Design & Verification Agent:** Performs domain-specific engineering checks (e.g., flow assurance, material selection, overpressure protection, well sizing, dispersion compliance) by querying authoritative values, verifying that underlying assumptions still hold, and proposing new or updated design values with full provenance.
5. **Institutional-Memory & Briefing Agent:** Answers "did you consider X?" and "why is Y set to this value?" questions for incoming phase teams and review meetings, surfacing historical decisions, rejected alternatives, their rejection criteria, and the conditions under which a rejected option would warrant reconsideration.
6. **Phase-Handover & Readiness Agent:** Audits project maturity at a phase gate (or early termination), assembling a complete inventory of verified parameters, unpropagated changes, open `HOLD`/`TBC`/`TBD` items, unvalidated assumptions, and deferred scope items assigned to the next phase.

---

## 2. Use Cases (Grounded in White Rose CCS FEED)

### UC-01: Detecting Unpropagated Late-Phase Design Changes Across Documents
**Actor:** Consistency & Conflict-Detection Agent; Lead Discipline Engineer.  
**Grounding:** In K05 §3.19 (Feb 2016), a late FEED decision uprated the offshore pipeline, riser, and post-Barmston onshore section from 182 barg to 235 barg MAOP (250.5 barg MIP, capped by platform 1500# piping class at 50°C) to eliminate future offshore CO₂ booster pumps. K01 and K02 footnotes reflect 235 barg, yet K02 Table 4.12 still lists 200 barg Design Pressure and 182 barg Normal Operating Pressure, while K12, K30, K33, K34, and K37 still cite 182 barg MAOP / 200 barg MIP, and K39 still describes controlling "future booster pump suction pressure."  
**Flow:** When K05 §3.19 is ingested, the agent identifies every prior document and parameter asserting 182 barg MAOP, 200 barg MIP, or offshore booster pump controls, flags them as superseded/conflicting rather than silently overwriting them, and routes a reconciliation list to the responsible human engineers.

### UC-02: Tracing Full Provenance of a Safety-Critical Specified Value
**Actor:** Discipline Design Agent; Process Safety Engineer.  
**Grounding:** K05 §3.18 specifies a -55°C minimum design temperature for flanges and L7 bolting (-101°C) based on a CFD uncontrolled-leak analysis assuming a bolt-failure gap on a 6" flange (highest leak-area-to-metal-mass ratio, mm²/kg) to prevent brittle fracture and crack propagation.  
**Flow:** An agent verifying piping material specs queries the provenance of the -55°C flange limit and retrieves the exact causal chain: governing hazard (brittle fracture under dense-phase CO₂ leak) → CFD study assumptions (6" flange worst-case thermal inertia, constant high-pressure/low-temperature process condition) → decision record → affected component specifications.

### UC-03: Answering "Did You Consider?" Questions After a Phase Team Handover
**Actor:** Institutional-Memory Agent; Incoming Detailed Design EPC Engineer.  
**Grounding:** Across K05 §3.23, K33, K37, K39, and K41, multiple alternatives were evaluated and rejected during FEED: 4-1/2" well tubing and downhole choking (failed to prevent startup two-phase flow; severe reliability risk), distributed fibre-optic downhole sensors (feed-through wires compromised well sealing integrity), direct-pipe trenchless landfall installation (limited to 800–1500 mm vs. 600 mm pipeline), and P50 structural uncertainty depth maps (not traceable to an actual seismic interpretation).  
**Flow:** When a new EPC engineer asks whether downhole fibre optics or direct-pipe landfall were considered, the agent retrieves the rejected option, the exact technical/safety/commercial rationale, the evidence cited, and what premise would have to change to justify reopening the decision.

### UC-04: Evaluating Cross-Scope Interface Trade-Offs Between Commercial Entities
**Actor:** Change-Impact Agent; EPC & Client Engineering Managers (CPL and NGC).  
**Grounding:** K05 §3.2 (O₂ content at 10 ppmv vs. 50 ppmv) and K05 §3.11 (CO₂ export temperature at 20°C vs. 30°C/40°C) show value-engineering challenges at Terminal Point 13 (TP-13, custody transfer between CPL's Oxy Power Plant and NGC's Transport & Storage system, K02 §2.3). Relaxing export temperature to 30°C eliminates an OPP chiller (saving OPP capex/opex) but increases T&S pipeline thermal expansion stress and potential cooling at Barmston.  
**Flow:** The agent traces the proposed boundary-parameter change across both organizational scopes, identifies every affected requirement and discipline on both sides of TP-13, and produces a joint impact brief requiring dual human approval before the interface specification can change.

### UC-05: Extracting Structured Parameters and Footnote Overrides from Dense Tables
**Actor:** Ingestion & Extraction Agent.  
**Grounding:** K23 (Heat & Material Balances) contains multi-page stream tables where cells carry footnote qualifiers (e.g., Stream 21-D CO₂ pressure listed as `105 Note 1`), K24 (Equipment List) spans dozens of equipment tags (`A-1201`, `A-2301`) with paired operating and design conditions, and K02 Table 4.12 lists `200 (Note 1)` where Note 1 materially alters the mechanical design basis to 235 barg MAOP.  
**Flow:** The agent extracts each value together with its unit, operating-case qualifier, equipment/stream tag, and any attached footnote or caveat, preserving the footnote's semantic effect so no downstream agent treats a qualified value as unconditional.

### UC-06: Handling Scanned Drawings and Low-Text Engineering Deliverables
**Actor:** Ingestion & Extraction Agent; Discipline Engineer.  
**Grounding:** K31 (Transport & Storage P&IDs, 70 pages) consists largely of embedded drawing images whose text layer contains only figure captions and drawing numbers (e.g., `C001/15/28/99/GD000/0004`); K22 (PFDs) similarly combines visual schematics with sparse text.  
**Flow:** The system registers the drawing artifact, links its drawing identifier and revision metadata, records what was and was not reliably extracted from the visual content, flags unverified or low-confidence visual extractions for human confirmation, and prevents downstream agents from assuming a drawing was fully parsed when it was not.

### UC-07: Normalizing Inconsistent Units, Naming, and Identifiers Without Losing Originals
**Actor:** Consistency & Conflict-Detection Agent.  
**Grounding:** Across K01–K41, the same physical quantities appear with varied formatting and conventions (`448 MWe`, `448MWe`, `448 MW`, `450MW`; `barg`, `bar g`, `bar`; `20oC`, `50°C`; `Barmston` vs. `Bramston` typo in K05 §3.22 and K31).  
**Flow:** The system enables dimensionally consistent comparison across canonical units and canonical entity identities while preserving the exact verbatim value, unit string, and spelling from the source document for auditability.

### UC-08: Enforcing Human Approval Gates on Safety-Critical Limits and Protection Systems
**Actor:** Discipline Design Agent; Process Safety Engineer.  
**Grounding:** K12 identifies a SIL 3 HIPPS at Barmston Pumping Station protecting the offshore pipeline from booster-pump blocked discharge, SIL-rated temperature protection upstream of TP-13 (K02 §2.3), CO₂ vent dispersion limits (50 ppm above ambient at 120 m stack height protecting personnel and ASU intake, K12 §3.7), and Upper Tier COMAH 2015 classification driven by Liquid Oxygen (LOX) inventory (K05 §3.1).  
**Flow:** An agent proposing a modification that affects a SIL-rated function, relief/protection margin, dispersion endpoint, or hazardous inventory threshold is blocked from committing the change as authoritative; the system holds the proposal in a pending-approval state until an authorized human safety engineer approves or rejects it with recorded rationale.

### UC-09: Tracking Engineering Assumptions and Invalidating Dependent Work When They Change
**Actor:** Discipline Design Agent; Change-Impact Agent.  
**Grounding:** K34 assumes 75% isentropic/adiabatic pump efficiency based on a preliminary generic curve; K39 assumes 150 mD average permeability across L1B/L1A and dimensionless fracture conductivity of 10; K41 explicitly assumes two wells 5 km apart occupy the same pressure compartment within the Endurance structure.  
**Flow:** When actual vendor pump curves or appraisal well test data arrive in Detailed Design, the system marks the superseded assumption as invalidated and automatically flags every calculation, equipment sizing, and requirement that relied on it as requiring re-verification.

### UC-10: Managing Open Holds, TBCs, and Deferred Scope Across Phase Handover
**Actor:** Phase-Handover & Readiness Agent; Incoming EPC Project Manager.  
**Grounding:** Multiple documents contain explicit `HOLD`, `TBC`, and `to be determined` markers (K01, K02, K03, K12, K30, K33, K34) and explicit next-phase work lists: intelligent PIG geometric requirements (K33), Camblesforth flow turndown analysis (K34), crane pedestal fatigue, dropped-object, and thermal protection design (K37), and booster pump VSD control (K39).  
**Flow:** At FEED handover (or premature termination, as occurred in Jan 2016), the agent generates a complete, filterable register of all open holds, incomplete studies (e.g., subsystems with HAZID only vs. preliminary HAZOP in K12), and deferred EPC obligations, linked to the exact affected equipment and requirements.

### UC-11: Recording Regulatory and Commercial Decisions Affecting Physical Design
**Actor:** Commercial / Regulatory Manager; Institutional-Memory Agent.  
**Grounding:** K05 §3.22 records Environment Agency (EA) confirmation under Article 49 of EU Regulation 601/2012 that EU ETS storage metering may be located onshore at Barmston Pumping Station rather than on the offshore platform; K05 §3.1 records reducing LOX backup from four to one 300 m³ tank based on NPV value-engineering factors and COMAH implications.  
**Flow:** Regulatory rulings and commercial value-engineering approvals are captured as authoritative constraints with their external correspondence references, expiry/conditionality, and linked physical design impacts so later teams do not inadvertently violate a permit or re-add eliminated hardware.

### UC-12: Recovering Agent Working State After Context Reset or Multi-Session Execution
**Actor:** Change-Impact Agent (resuming after context compaction or session restart).  
**Grounding:** A full-chain review spanning 17+ documents (over 1,400 pages in K01–K41 alone) exceeds single-turn agent context capacity and requires multi-step, multi-agent investigation.  
**Flow:** An agent whose context is cleared mid-investigation queries the system for its active task state, previously verified facts, open conflicts, and cited source locations without re-reading entire source documents from scratch, resuming reliably from its last committed checkpoint.

### UC-13: Navigating Multi-Mode and Time-Varying Operating Envelopes
**Actor:** Discipline Design Agent; Commissioning Engineer.  
**Grounding:** K02 §2.2 and K03 define distinct operating modes (air-fired vs. oxy-fired; normal 100–75% load, flexibility high-load 310 MWe / min-load 35%, Grid Code 50–60% SEL turndown) and lifecycle-varying conditions (Year 1 vs. Year 5 vs. post-Year 10 reservoir pressure buildup, winter vs. summer ambient cases, First Load vs. 10–17 MTPA future emitter hub expansion).  
**Flow:** An agent querying "minimum operating pressure at Barmston pump discharge" receives context-qualified values (e.g., 138 barg for Year 5 winter at 171 barg reservoir pressure; 90 barg minimum well supply pressure to prevent phase separation) rather than a single context-free number.

### UC-14: Reconciling Asymmetric Safety and Design Maturity Across Subsystems
**Actor:** Process Safety Engineer; Phase-Handover Agent.  
**Grounding:** K12 Executive Summary notes that because FEED terminated early (25 Jan 2016) and risk varied by area, some Full Chain elements completed preliminary HAZOP while others only completed HAZID; open HAZID/HAZOP actions (e.g., pipeline high-point depressurization minimum temperature checks, personnel escape-set philosophy) remained open.  
**Flow:** The system tracks maturity and verification status independently per subsystem, requirement, and safety study, allowing agents and human reviewers to distinguish verified-for-construction baselines from preliminary or unverified FEED artifacts.

### UC-15: Auditing Layout and Hazard-Elimination Constraints Across Disciplines
**Actor:** Discipline Design Agent (Civil/Structural & Electrical); Process Safety Engineer.  
**Grounding:** K05 §3.4 establishes a plant-wide rule prohibiting basements and buried cable ducts on the OPP to prevent heavier-than-air CO₂ and cold O₂ accumulation—overriding standard conventional power-plant civil/electrical layout practices.  
**Flow:** When an electrical or civil design agent proposes an underground cable trench or sump during Detailed Design, the system surfaces the active plant-wide hazard-elimination constraint, blocks non-compliant adoption, and requires formal safety-engineered deviation approval if an exception is sought.

---

## 3. Functional Requirements

### 3.1 Provenance & Specification Management

**FR-01 — Complete Value Provenance**  
The system shall associate every specified engineering value with its complete provenance: source artifact identifier, revision/date, exact location within the source (page, section, table, row/column, or drawing coordinates), authoring organization/discipline, derivation method (measured, calculated, simulated, vendor-quoted, regulatory mandate, or assumed), and creation timestamp.  
- *Rationale:* Engineers and agents must verify whether a number came from a preliminary assumption (e.g., K34 75% generic pump efficiency) or a rigorous safety study (e.g., K05 §3.18 CFD leak analysis) before relying on it.  
- *Acceptance Criterion:* For 100% of stored engineering values, an agent query for provenance returns at least one traceable source location and derivation classification; the system rejects any attempt to commit a value lacking provenance.

**FR-02 — Context-Qualified Values (Modes, Cases, and Lifecycle Stages)**  
The system shall qualify engineering values by the operating mode, design case, lifecycle period, and physical boundary to which they apply (e.g., normal vs. upset, air-fired vs. oxy-fired, Year 1 vs. post-Year 10, winter vs. summer, operating vs. design vs. incidental).  
- *Rationale:* Bare numbers are dangerous in engineering; 182 barg (normal operating / initial MAOP), 200 barg (initial MIP), 235 barg (uprated MAOP), and 250.5 barg (uprated MIP) all describe the same offshore pipeline under different cases and eras.  
- *Acceptance Criterion:* When an agent queries a parameter that varies by mode, case, or lifecycle stage without specifying a filter, the system returns all applicable qualified values with their qualifiers rather than collapsing them into a single unqualified value.

**FR-03 — Footnotes, Caveats, and Conditional Qualifiers**  
The system shall preserve and attach footnotes, notes, tolerances, and applicability caveats directly to the values and requirements they modify.  
- *Rationale:* In K02 Table 4.12 and K23 Table 2.11, footnotes (`Note 1`) materially alter design pressure and stream conditions; losing a footnote silently corrupts engineering intent.  
- *Acceptance Criterion:* Any agent query returning a value that carries a footnote or caveat in its source always includes that caveat in the same response without requiring a separate lookup.

**FR-04 — Dimensional Units & Verbatim Preservation**  
The system shall represent physical quantities with explicit, dimensionally checkable units (distinguishing gauge vs. absolute pressure, electrical vs. thermal power, mole vs. mass vs. volume fraction) while retaining the exact verbatim representation from the source document.  
- *Rationale:* White Rose documents mix `barg`, `bar g`, `bar`, `MWe`, `MW`, `ppmv`, and `mol%`; silent unit confusion causes catastrophic engineering errors.  
- *Acceptance Criterion:* Given two values of the same physical dimension expressed in different compatible units, the system converts and compares them accurately and flags incompatible-dimension comparisons as errors, while returning the exact original string on demand.

**FR-05 — Canonical Entity Resolution Across Documents & Disciplines**  
The system shall maintain canonical identities for physical assets, systems, equipment tags, process streams, terminal/interface points, and locations, while mapping aliases, legacy tags, and source typos (e.g., `Barmston` / `Bramston`, `TP-13` / `Terminal Point 13`).  
- *Rationale:* Multi-contractor projects inevitably use inconsistent naming across documents; agents must aggregate all facts about the same physical asset without creating duplicate or orphaned records.  
- *Acceptance Criterion:* Querying an asset by any registered alias or equipment tag returns the unified record for that entity, including all linked values, requirements, and decisions across documents.

---

### 3.2 Requirements & Interface Management

**FR-06 — Structured Requirements Capture & Decomposition**  
The system shall capture engineering, safety, regulatory, commercial, and operational requirements with unique persistent identifiers, priority/mandatory status, owning authority, verification method, and parent-child decomposition links.  
- *Rationale:* Requirements flow from legislation (COMAH, EU ETS, IED), client Basis of Design (K02), and safety studies (K12) down to equipment datasheets and P&IDs.  
- *Acceptance Criterion:* Every requirement has a stable unique identifier, an assigned owner, a verification status, and bidirectional traceability to parent requirements and derived design values.

**FR-07 — Bidirectional Traceability (Requirements ↔ Decisions ↔ Values ↔ Verification)**  
The system shall support bidirectional traversal between requirements, design decisions, specified values, assumptions, safety studies, and verification evidence.  
- *Rationale:* Agents need to answer both "what values implement Requirement R?" (forward trace) and "which requirements are violated if Value V changes?" (backward trace).  
- *Acceptance Criterion:* From any requirement, value, assumption, or decision, an agent can retrieve all directly and transitively linked entities within bounded query depth, with each link's relationship type stated explicitly.

**FR-08 — Multi-Organization Interface & Battery-Limit Control**  
The system shall explicitly model scope boundaries and interface points between organizations, contractors, and physical subsystems (e.g., CPL OPP vs. NGC T&S at TP-13; onshore vs. offshore), including custody-transfer conditions, protective devices at the boundary, and dual-party change-approval rules.  
- *Rationale:* Cross-boundary parameters (CO₂ O₂ limit, export temperature, pressure, metering) routinely trigger disputes and rework when one party changes a basis without the other's concurrence.  
- *Acceptance Criterion:* Modifying a parameter designated as an interface parameter automatically identifies all owning parties on both sides of the boundary and requires approval from each designated authority before taking effect.

**FR-09 — Plant-Wide & Cross-Discipline Constraints**  
The system shall support global and zone-scoped design constraints (such as K05 §3.4 prohibiting basements and buried cable ducts on the OPP) that automatically apply to all subordinate systems and disciplines within their scope.  
- *Rationale:* Hazard-elimination rules must not be forgotten when a new discipline or EPC subcontractor applies standard industry templates.  
- *Acceptance Criterion:* When an agent queries constraints applicable to a specific area, building, or discipline, the system returns both local requirements and all inherited plant-wide or zone-scoped constraints.

---

### 3.3 Change Management, Revisions & Conflict Detection

**FR-10 — Immutable History & Supersession (No Silent Overwrites)**  
The system shall preserve full version history for all values, requirements, assumptions, and decisions; newer revisions shall supersede older ones via explicit supersession links rather than deleting or overwriting prior records.  
- *Rationale:* Engineers must audit how and when the design evolved, especially when reconciling documents issued months apart (e.g., K27 March 2015 vs. K01 March 2016).  
- *Acceptance Criterion:* Every historical state of any managed entity can be retrieved as of any past timestamp or project baseline, and every superseded item points to its superseding item and change record.

**FR-11 — Automated Cross-Document Conflict Detection**  
The system shall automatically detect and surface conflicts whenever two active sources assert incompatible values, requirements, or states for the same entity and operating context (e.g., 182 barg vs. 235 barg offshore pipeline MAOP across K02, K05, K12, K33, K34, and K37).  
- *Rationale:* Late-phase decisions frequently fail to propagate across all discipline reports; agents must never silently pick one value when a conflict exists.  
- *Acceptance Criterion:* Ingesting a conflicting value creates an explicit, queryable conflict record linking all competing assertions and their sources, and any agent querying that parameter is notified that an unresolved conflict exists.

**FR-12 — Change Proposal & Impact Analysis Workflow**  
The system shall support formal change proposals that remain isolated from the authoritative baseline until reviewed, and shall compute the set of affected requirements, downstream values, assumptions, interfaces, and safety studies before approval.  
- *Rationale:* Agents must be able to explore "what-if" changes (e.g., relaxing CO₂ export temperature from 20°C to 30°C) without polluting the live project baseline.  
- *Acceptance Criterion:* A proposed change does not alter authoritative baseline queries until approved; the system generates a deterministic list of all transitively dependent entities impacted by the proposal.

**FR-13 — Propagation Tracking After Approved Changes**  
When a change is approved, the system shall mark all dependent values, calculations, and linked deliverables as "stale / pending propagation" until each downstream item is explicitly re-verified or updated.  
- *Rationale:* Approving a decision in a Decision Report (like K05 §3.19) does not automatically update downstream flow assurance (K34) or safety reports (K12); tracking unpropagated items prevents silent inconsistency.  
- *Acceptance Criterion:* Immediately upon approval of a change to an upstream value or requirement, 100% of dependent items transition to a stale/re-verification-required state and appear in the open propagation queue until resolved.

**FR-14 — Baseline Snapshots & Phase-Gate Freezes**  
The system shall allow authorized human managers to establish named, immutable baselines (e.g., "Pre-FEED Freeze", "FEED Termination Snapshot — Jan 2016", "AFC Baseline") and compare any two baselines or the current working state against a baseline.  
- *Rationale:* Projects require auditable reference points for cost estimates, regulatory submissions, contractual handovers, and dispute resolution.  
- *Acceptance Criterion:* An agent can query the exact state of any parameter or requirement as of a named baseline and generate a complete delta report between any two baselines.

---

### 3.4 Decision Memory, Rejected Alternatives & Assumptions

**FR-15 — First-Class Decision & Rationale Records**  
The system shall record engineering, safety, regulatory, and commercial decisions as first-class entities capturing: decision statement, date, deciding authority, evaluation criteria (e.g., safety/ALARP, NPV/capex/opex, schedule, reliability), supporting evidence, and linked affected entities.  
- *Rationale:* Decisions like K05 §3.1 (LOX tank reduction) or K05 §3.22 (Barmston EU ETS metering) govern major physical and commercial commitments and must remain discoverable independently of narrative prose.  
- *Acceptance Criterion:* Every major design change linked to a decision can be traced to a structured decision record containing rationale, authority, and supporting evidence.

**FR-16 — Rejected Alternatives & Reconsideration Triggers**  
The system shall explicitly record rejected and deferred alternatives alongside each decision, including: description of the rejected option, concrete reasons for rejection, evidence/studies cited, and the specific assumptions or conditions that would justify reconsidering it.  
- *Rationale:* Prevents incoming EPC and client oversight teams from wasting meeting cycles re-evaluating dead ends (e.g., 4-1/2" tubing, downhole choking, fibre-optic well sensors, direct-pipe landfall, offshore booster pumps) while still enabling legitimate revisiting if underlying economics or technology change.  
- *Acceptance Criterion:* An agent querying a subsystem or topic for prior options retrieves both the selected design and all recorded rejected alternatives with their rejection reasons and reconsideration triggers.

**FR-17 — Explicit Assumption Register & Invalidation Cascading**  
The system shall maintain engineering assumptions as first-class tracked items with owner, basis, confidence/uncertainty range, validation deadline/phase, and links to all dependent values and studies; invalidating or updating an assumption shall automatically flag all dependent items.  
- *Rationale:* FEED relies heavily on assumptions (e.g., 75% pump efficiency in K34, 150 mD permeability in K39, shared pressure compartment in K41) that must be systematically validated or replaced during Detailed Design.  
- *Acceptance Criterion:* Changing an assumption's status to "invalidated" or "superseded" automatically marks 100% of linked dependent values and studies as requiring re-verification.

---

### 3.5 Ingestion of Real-World Engineering Artifacts

**FR-18 — Multi-Modal Artifact Registration & Partial Extraction Fidelity**  
The system shall accept real-world engineering artifacts—including text PDFs, scanned drawings (P&IDs, PFDs, layouts), and multi-page tables—and record for every artifact its ingestion status, extraction coverage (e.g., text-parsed, table-parsed, visually inspected, or unparsed/image-only), and per-item extraction confidence.  
- *Rationale:* Real project corpora mix rich text reports with image-only P&IDs (K31) and wide multi-page equipment tables (K23, K24). Silent partial extraction is worse than no extraction.  
- *Acceptance Criterion:* For every ingested artifact, an agent can query which pages or regions were extracted, the confidence level of each extracted item, and which regions remain unextracted or require human/visual review.

**FR-19 — Human Verification Queue for Low-Confidence Extractions**  
The system shall distinguish unverified agent-extracted assertions from human-verified engineering truth, routing low-confidence, ambiguous, or safety-critical extractions to a human verification queue before they can enter the authoritative baseline.  
- *Rationale:* OCR errors on a decimal point, unit (`barg` vs. `bara`), or equipment tag in a scanned P&ID can introduce severe safety or procurement errors.  
- *Acceptance Criterion:* No newly extracted value enters the authoritative baseline without either passing defined deterministic validation rules for non-critical data or receiving explicit human verification; unverified extractions are clearly labeled as provisional.

**FR-20 — Source Re-Ingestion & Revision Diffing**  
When a new revision of an already-ingested document arrives, the system shall align it against the prior revision, identify added, modified, and removed assertions, and surface changes without losing human annotations, verification statuses, or provenance links on unchanged items.  
- *Rationale:* Engineering documents cycle through multiple revisions (Rev A, Rev B, IFR, IFA, IFC); re-ingesting a document from scratch must not destroy prior engineering review work.  
- *Acceptance Criterion:* Re-ingesting a revised document produces a change summary against the prior revision and preserves verification records for all unchanged assertions.

---

### 3.6 Human Governance ("Engineers Stay in Charge")

**FR-21 — Classification of Safety-Critical and Commercial Authority Boundaries**  
The system shall classify every requirement, parameter, and decision by governance tier (e.g., informational/editorial, routine discipline technical, interface/cross-scope, commercial/regulatory, and safety-critical) and bind each tier to explicit human approval authorities.  
- *Rationale:* "Engineers stay in charge": AI agents may research, extract, analyze, and propose, but human engineers and managers own safety-critical and commercial accountability.  
- *Acceptance Criterion:* Every managed entity carries a governance tier; attempts by an agent to self-approve or bypass a required human approval gate are unconditionally rejected and logged.

**FR-22 — Mandatory Human Approval for Safety-Critical and Commercial Commitments**  
The system shall prevent any AI agent from autonomously finalizing changes to safety-critical limits (e.g., SIL ratings, relief/HIPPS setpoints, minimum/maximum design temperatures and pressures, hazardous inventory thresholds, dispersion limits, ALARP justifications) or binding commercial/regulatory commitments (e.g., custody-transfer specs, permit conditions, capex/opex trade-offs).  
- *Rationale:* Legal, ethical, and professional engineering liability remains strictly with licensed/authorized human engineers and project principals.  
- *Acceptance Criterion:* For all entities classified as safety-critical or commercial/regulatory, state transitions to "approved/authoritative" require cryptographic or authenticated attribution to an authorized human role, along with a recorded approval rationale.

**FR-23 — Review-Ready Decision Packages for Human Sign-Off**  
When an agent submits a change proposal, conflict resolution, or verification request for human approval, the system shall assemble a concise, self-contained review package showing: what is changing, why, exact source citations, impacted downstream items, violated or affected requirements, and any relevant historical rejected alternatives.  
- *Rationale:* Human engineers have limited review bandwidth; if agents dump raw documents on them, oversight collapses into rubber-stamping.  
- *Acceptance Criterion:* Every pending human approval item includes the diff, provenance citations, impact summary, and governing requirement links without requiring the reviewer to manually search source PDFs.

**FR-24 — Complete Attribution & Non-Repudiable Audit Trail**  
The system shall record an immutable audit log of every read-affecting state change—extractions, proposals, conflict flags, approvals, rejections, overrides, and baseline freezes—clearly distinguishing actions performed by AI agents (including agent identity/role) from actions performed by human engineers.  
- *Rationale:* Regulatory audits (HSE, EA, COMAH) and post-incident investigations require unambiguous accountability for who proposed, verified, and approved every engineering decision.  
- *Acceptance Criterion:* Given any authoritative value or approved decision, an auditor can reconstruct the complete chronological chain of agent proposals and human approvals with actor identities and timestamps.

---

### 3.7 Phase Handover, Maturity Tracking & Lifecycle Continuity

**FR-25 — Open Holds, TBC/TBD, and Deferred-Scope Management**  
The system shall track open `HOLD`, `TBC`, `TBD`, and next-phase deferred work items as first-class actionable entities linked to the exact parameters, drawings, equipment, or requirements they block, with assigned owner and required closure phase.  
- *Rationale:* White Rose FEED documents contain dozens of holds and explicit "to be completed during detailed design" obligations (K33, K34, K37, K39); burying them in prose guarantees missed scope at EPC handover.  
- *Acceptance Criterion:* An agent can query all open holds and deferred items filtered by discipline, subsystem, blocking impact, or target phase, and the system prevents marking a dependent requirement as fully verified while a blocking hold remains open.

**FR-26 — Subsystem Maturity & Verification-Level Tracking**  
The system shall track engineering and safety maturity independently per subsystem, discipline, and deliverable (e.g., Concept, Pre-FEED, FEED-Partial/HAZID-only, FEED-Complete/HAZOP-done, Detailed Design, AFC, As-Built, Commissioned).  
- *Rationale:* Real projects—especially those paused, restructured, or handed over mid-phase like White Rose—have uneven maturity across subsystems.  
- *Acceptance Criterion:* Every query for subsystem parameters or requirements can report the current maturity level and completed verification gates of that subsystem, clearly distinguishing preliminary from construction-ready data.

**FR-27 — Phase-Handover & Onboarding Briefing Generation**  
The system shall support generating structured, queryable handover packages for any subsystem, discipline, or the full project, summarizing: authoritative baseline parameters, open conflicts, unpropagated changes, open holds/deferred items, active assumptions, key decisions, and rejected alternatives.  
- *Rationale:* Enables a brand-new EPC engineering team and new client oversight team to onboard cleanly without losing institutional memory or repeating prior phase studies.  
- *Acceptance Criterion:* A handover query for any defined scope returns a complete, citation-backed inventory covering all seven categories above, with zero unlinked or provenance-free assertions.

**FR-28 — Cross-Domain & Full-Lifecycle Extensibility**  
The system shall support multiple engineering domains (process, mechanical, piping, electrical, instrumentation & control, civil/structural, offshore/marine, subsurface/geology, HSE, commercial/regulatory) and lifecycle stages (concept, pre-FEED, FEED, detailed design, procurement, construction, commissioning, startup) without hard-coding a single discipline's taxonomy.  
- *Rationale:* Real capital projects like White Rose span coal/oxy-combustion power generation, cryogenic air separation, onshore/offshore pipelines, unmanned marine platforms, and deep saline aquifer reservoirs.  
- *Acceptance Criterion:* New engineering domains, asset types, parameter classes, and lifecycle gates can be introduced and linked to existing entities without breaking existing provenance, conflict detection, or traceability queries.

---

## 4. Quality Attributes for Agent Use

Because AI agents are the primary day-to-day users of this system, non-functional quality attributes must be optimized for how agents actually operate—finite context windows, stateless restarts, concurrent execution, susceptibility to ambiguity, and high cost of silent errors.

### QA-01 — Bounded Context Cost (Token & Payload Efficiency)
- **Requirement:** Every query operation shall support progressive disclosure: returning compact, high-signal summaries, identifiers, and exact metadata first, with detailed evidence, full rationale, or raw source excerpts fetched only on explicit request. Query responses shall support filtering by scope, discipline, entity, status, and maturity, and enforce deterministic pagination/size bounds.
- **Target:** A typical single-entity lookup (authoritative value + qualifiers + caveats + conflict/staleness status + provenance pointer) shall fit in a compact, predictable payload without returning unrelated document prose; agents shall be able to locate and verify any specific fact in a 1,500+ page project corpus while consuming less than 2% of the raw corpus volume in context.

### QA-02 — Recoverability After Agent Context Loss or Session Restart
- **Requirement:** The system shall maintain durable, inspectable task and workflow state (in-progress change proposals, partially completed conflict reviews, ingestion checkpoints, verification queues, and agent-recorded working notes) externally from any individual agent's transient context window.
- **Target:** A fresh agent instance with zero prior conversation history shall be able to query the system for an interrupted workflow, reconstruct the exact state of verified facts, remaining items, and open blockers in ≤ 3 queries, and resume without duplicating completed work or re-ingesting already-processed artifacts.

### QA-03 — Unambiguous, Deterministic Addressing & Response Semantics
- **Requirement:** Every entity (value, requirement, decision, rejected alternative, assumption, conflict, hold, artifact, baseline) shall have a stable, globally unique, human- and agent-readable identifier. Queries shall have deterministic, unambiguous semantics—explicitly distinguishing "value does not exist", "value is unextracted from an image-only source", "value is provisional/unverified", "value is stale pending propagation", and "value has an active conflict".
- **Target:** Zero silent ambiguity: no query shall return an unverified, stale, or conflicted value indistinguishable from an authoritative, verified baseline value.

### QA-04 — Concurrency & Multi-Agent Isolation Safety
- **Requirement:** Multiple specialized agents (e.g., ingestion, conflict-detection, and discipline design agents) shall be able to read and submit proposals concurrently without corrupting shared state, losing updates, or creating race conditions on approvals or conflict flags.
- **Target:** Concurrent updates to the same entity or dependent entities shall be detected deterministically (optimistic concurrency / version checks), preventing lost updates and ensuring conflict detection evaluates against a consistent snapshot.

### QA-05 — Honest Uncertainty & Partial-Coverage Signaling
- **Requirement:** The system shall never fabricate completeness. When an agent queries a topic whose relevant source documents are partially parsed (e.g., image-only P&IDs in K31) or from a terminated/incomplete phase (e.g., HAZID-only subsystems in K12), the response shall explicitly report coverage gaps and confidence limits.
- **Target:** 100% of queries touching unparsed regions, provisional extractions, or open holds include explicit completeness warnings in their response metadata.

### QA-06 — Idempotency & Safe Retryability for Agent Operations
- **Requirement:** Agent write operations (ingesting an artifact, submitting a proposal, flagging a conflict, registering an assumption) shall be idempotent when retried with the same logical intent after a timeout, crash, or context reset.
- **Target:** Retrying an identical agent operation produces no duplicate entities, duplicate conflict flags, or duplicate approval requests.

### QA-07 — Explainability & Fast Human Auditability
- **Requirement:** Although agents are the primary users, every output presented to a human engineer for sign-off or oversight shall be immediately understandable without inspecting internal agent reasoning—presenting clear plain-language summaries backed by verifiable page/table/drawing citations.
- **Target:** A human discipline engineer can verify the source of any agent-presented fact or change package in a single direct jump to the cited source artifact and location.

### QA-08 — Interactive Query Latency & Scalable Ingestion Throughput
- **Requirement:** Routine point queries (value lookup, provenance trace, conflict check, rejected-option lookup) shall return fast enough to support tight multi-step agent reasoning loops, while bulk ingestion of large multi-hundred-page PDF packages executes asynchronously with queryable progress and incremental availability.
- **Target:** Point and single-hop traceability queries complete in sub-second time at project scale (tens of thousands of entities across thousands of documents); multi-hop impact analysis across a full project completes within seconds.

---

## 5. Constraints

1. **Human Accountability Is Non-Negotiable:** The system operates under the principle that licensed/authorized human engineers and project managers retain sole legal, safety, and commercial responsibility. No capability may weaken, obscure, or automate away human sign-off on safety-critical or commercial decisions.
2. **Real-World Input Messiness:** The system must operate on the actual artifacts projects produce—heterogeneous PDFs, scanned/image-only drawings (P&IDs, PFDs, isometrics), multi-page landscape tables with footnotes, inconsistent units, typos, and out-of-sync revision dates—without requiring upstream contractors or vendors to adopt a new authoring tool.
3. **Multi-Organization & Commercial Confidentiality Boundaries:** Real capital projects involve multiple legal entities (client, consortium partners, EPC contractors, subcontractors, regulators) with distinct governance procedures and potentially restricted commercial/IP visibility. The system must respect organizational ownership and approval boundaries.
4. **Domain & Lifecycle Generality:** Requirements must hold across arbitrary engineering disciplines (chemical/process, mechanical, piping, electrical, I&C, civil/structural, offshore, subsurface, safety) and across the entire project lifecycle from early concept through commissioning and startup—not solely for CCS or process engineering.
5. **Graceful Operation Under Incomplete or Terminated Phases:** Projects are frequently paused, value-engineered, restructured, or handed over mid-phase with uneven subsystem maturity; the system must remain useful and honest even when the corpus is incomplete or internally contradictory.
6. **Regulatory & Legal Auditability:** All records must preserve immutable provenance and attribution sufficient to support regulatory submissions (e.g., HSE, COMAH, Environment Agency, EU ETS), insurance/lender technical due diligence, and post-handover dispute resolution.

---

## 6. Explicit Non-Goals

To keep the system focused as an agent-first engineering source of truth, the following are explicitly **out of scope**:

1. **Not a Human-First Authoring Suite or Document Editor:** The system is not intended to replace word processors, spreadsheet editors, CAD/P&ID drafting tools, or human-first PLM portals. Human interaction is centered on concise review, approval, oversight, and exception handling—not manual day-to-day data entry.
2. **Not a Physics, Process, or Structural Simulation Engine:** The system does not execute CFD, flow assurance, reservoir modeling, pipe stress, or process simulation calculations itself. It stores, links, tracks provenance for, and validates consistency across the inputs, assumptions, and outputs produced by external engineering tools and discipline agents.
3. **Not an Autonomous Engineering Decision-Maker:** The system will never autonomously approve safety-critical limits, issue Issued-For-Construction (IFC) releases, waive regulatory requirements, or commit commercial expenditure without explicit authorized human approval.
4. **Not a Project-Scheduling, ERP, or Procurement Execution System:** The system does not manage Primavera/Gantt schedules, timesheets, purchase orders, vendor invoicing, or warehouse inventory (though it may link requirements and holds to lifecycle phases and commercial decisions).
5. **Not a Rigid Single-Discipline Ontology:** The system will not force all engineering domains into a fixed, chemical-engineering-only taxonomy that breaks when applied to civil, electrical, marine, or subsurface engineering.
6. **Not a General-Purpose Unstructured File Dump or Blind Search Engine:** Merely storing and searching raw PDF text for keyword or semantic search—without explicit provenance, unit awareness, conflict detection, supersession, or human governance—does not meet the goals of this system.
