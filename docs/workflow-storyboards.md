# Hard-Science and Physical-Engineering Workflow Storyboards

> **Status:** 2026-12-29 audit against **`v1.8.1`** and the [**`v2` design proposal (RFC)**](design/v2-proposal.md).
> **Companion docs:** [`docs/known-gaps.md`](known-gaps.md) (69 existing cases + 16 new workflow gaps `S1`–`S16`) · [`docs/test-cases/workflow-cases.md`](test-cases/workflow-cases.md) (32 concrete test cases).

## Plain-English Summary

`agent-SoT` was stress-tested first on a house design, a microgrid, and the White Rose CCS pipeline testbed. Those caught 69 real edge cases (`V1`–`W8` in [`docs/known-gaps.md`](known-gaps.md)), and the [`v2` proposal](design/v2-proposal.md) addresses the model-level ones (units, lifecycle stages, bi-temporal facts, entity identity, project books, phase-gate handovers, rollback, document control, and derived observations).

To see what a domain-neutral Source of Truth would **still miss** outside those fixtures, we storyboarded **13 realistic multi-step workflows** across process plants, civil/structural, rotating equipment, electrical, instrumentation & control, commissioning, field as-builts, experimental laboratories, CFD/FEA simulation, materials QA/QC, regulatory permitting, plant operations, and multi-company engineering.

**What we found:**
- Most core governance, provenance, change-control, and waiver steps are already **handled** in `v1.8.1` or **planned in `v2`**.
- **16 genuinely new gaps (`S1`–`S16`)** surfaced—4 **P0**, 9 **P1**, and 3 **P2**. The biggest missing pieces are:
  1. **Measurement uncertainty vs engineering tolerance (`S1`, P0)** — lab and test data carry confidence intervals and GUM uncertainty propagation, not just pass/fail tolerance bands.
  2. **Calibration validity windows and retroactive drift invalidation (`S2`, P0)** — discovering an instrument drifted on day 85 must flag every measurement taken since the last good check.
  3. **External large binary artifacts by content hash (`S5`, P0)** — CAD models, 500 MB meshes, scanned P&IDs, and red-line photos must be hash-pinned outside `events.jsonl` and verified on read.
  4. **Conditional approvals, hold points, and gate blockers (`S7`, P0)** — PSSR hold points, Special Inspector witness points, Cat A punch items, and pre-commencement permit conditions must physically block downstream transitions until cleared.
  5. **Structured non-scalar data (`S3`, P1)**, **set-level aggregations & cross-field ordering (`S9`, P1)**, **multi-party witness attestations (`S8`, P1)**, **bilateral confidential interfaces (`S11`, P1)**, and **Operations-to-Design feedback across sealed phase books (`S12`, P1)**.

---

## How to Read the Storyboards

Each workflow step is classified against both **`v1.8.1`** (shipping today) and **`v2`** (as written in [`docs/design/v2-proposal.md`](design/v2-proposal.md)):

| Tag | Meaning |
| --- | --- |
| **`handled`** | Enforced or cleanly represented in `v1.8.1` today. |
| **`partial`** | Workable with manual conventions, but not enforced or missing a key check. |
| **`planned-in-v2`** | Explicitly covered by a Pivot in `docs/design/v2-proposal.md`. |
| **`gap`** | Not covered by `v1.8.1`, existing `known-gaps.md` (`V1`–`W8`), or `v2-proposal.md`; tracked as a new `S1`–`S16` gap below. |

---

## WF-01: Process Plant — HAZOP / LOPA Action Closeout & Management of Change (MOC)

**Plain English:** A safety review finds an overpressure hazard on an offshore CO₂ filter train. Engineers size a Safety Instrumented Function (SIF), issue a Management of Change (MOC) package with a Pre-Startup Safety Review (PSSR) hold point, witness the factory test, and clear the plant for startup.

**Actors:** Process Safety Lead, Process Engineer, SIS/I&C Engineer, Third-Party Witness, Plant Manager.
**Key Documents:** P&ID (e.g., White Rose K31 `C001/15/28/99/GD200/0009`), HAZOP Worksheet, LOPA Calc, MOC Package, PSSR Checklist (OSHA 29 CFR 1910.119).

| # | Actor & Action | Artifact | What Can Go Wrong | v1.8.1 | v2 Planned | Ref / Gap |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Process Safety Lead opens HAZOP node on offshore filter train and logs overpressure scenario | HAZOP Worksheet | Scenario logged in free text without linking to governed P&ID revision | partial | planned-in-v2 | D7, Pivot 8 |
| 2 | Safety Engineer runs LOPA calc to determine required SIL-2 SIF, crediting BPCS alarm + relief valve | LOPA Calc | Credited BPCS alarm shares the same pressure transmitter as the SIF (common-cause failure) | gap | gap | **S16** |
| 3 | Safety Lead assigns HAZOP action with due date and PSSR hold point blocking startup | Action Item | Action closed later without linking verification evidence | partial | partial | R4, **S7** |
| 4 | Process & SIS Engineers propose MOC (CR) to add transmitter `35-PT-010` and trip valve `35-HCV-012` | MOC / CR | Concurrent CR alters same filter MAOP while MOC is open | handled | handled | C1, C2 |
| 5 | Plant Manager approves MOC **conditionally**: "Approved subject to witnessed FAT and PSSR walkdown" | Conditional Approval | System treats MOC as fully cleared for startup before hold points are met | gap | gap | **S7** |
| 6 | Drafter updates P&ID and SIS Engineer updates trip logic | P&ID Rev + Logic | P&ID revision flags dependent calcs; unrevisioned citations missed in v1 | partial | planned-in-v2 | D5, D7, Pivot 8 |
| 7 | Vendor runs FAT on SIS logic solver; Owner + Third-Party Witness both sign test sheet | FAT Cert | Only one internal approver recorded; multi-party witness attestation unsupported | gap | gap | **S8** |
| 8 | Field crew installs valve and transmitter; commissioning runs loop check | Loop Check | Installed valve serial differs from spec or tag misprinted (`012` vs `D12`) | partial | planned-in-v2 | V2, I3, Pivot 2/4 |
| 9 | PSSR team walks down installation and signs off the PSSR hold point | PSSR Sign-off | Startup authorized while PSSR hold point is still open | gap | gap | **S7** |
| 10 | Plant Manager closes MOC; PSSR evidence linked; temporary bypasses removed | MOC Closure | Self-approval by requester attempted | handled | handled | M5, C7 |

**Takeaway:** Core MOC change control (`C1`–`C9`, `M5`) is strong, but **hold-point gate blocking (`S7`)**, **multi-party witness signatures (`S8`)**, and **safety-layer independence checks (`S16`)** are missing.

---

## WF-02: Structural / Civil — Load Cases, Code Edition Change & RFI to Field Change

**Plain English:** A structural engineer designs a foundation and steel frame under ASCE 7-16. Mid-project, an annex is added under ASCE 7-22. During construction, the crew hits a buried utility, files an RFI, and gets a field change requiring a Special Inspector rebar witness before the concrete pour.

**Actors:** Structural Engineer of Record (EOR), Geotechnical Engineer, General Contractor, Special Inspector.
**Key Documents:** Geotech Report, Structural Calc Book (ASCE 7-16 & ASCE 7-22), IFC Drawings, RFI, Field Change Directive (FCD), Inspection Report.

| # | Actor & Action | Artifact | What Can Go Wrong | v1.8.1 | v2 Planned | Ref / Gap |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Geotech Engineer issues allowable soil bearing capacity and seismic site class | Geotech Report | Bare numbers lack units (`psf` vs `kPa`) | gap | planned-in-v2 | V8, Pivot 1 |
| 2 | Structural EOR evaluates multi-load-case combinations (Dead, Live, Wind, Seismic) | Calc Book | Governing case shifts when wind load increases | handled | planned-in-v2 | W1, Pivot 1 |
| 3 | Project adds a new annex governed by **ASCE 7-22** while original building stays on **ASCE 7-16** | Project Basis | Calc mixes ASCE 7-22 wind factors with ASCE 7-16 seismic factors on same building | gap | gap | T4, **S13** |
| 4 | EOR baselines IFC structural drawings for construction | IFC Baseline | Unauthorized post-baseline edit attempted | handled | handled | C6, M3 |
| 5 | Contractor hits buried pipe during excavation, attaches site photo and files RFI | RFI + Photo | Large geotagged photo cannot be stored cleanly in `events.jsonl` | gap | gap | M12, **S5** |
| 6 | EOR reviews RFI and issues Field Change Directive revising footing depth and stirrup spacing | FCD / CR | Informal email answer updates field without updating structural calc | handled | handled | C1, K5 |
| 7 | EOR places **Mandatory Hold Point**: "No concrete pour until Special Inspector verifies rebar" | Hold Point | Crew records pour event while hold point is still open | gap | gap | **S7** |
| 8 | Special Inspector inspects rebar in field and co-signs inspection report with Contractor | Inspection Cert | Single-actor approval doesn't distinguish independent licensed witness | gap | gap | **S8** |
| 9 | Concrete poured; cylinder break test results arrive 28 days later (backdated to pour date) | Break Test | Late 28-day test overwrites newer state or loses pour-date effective time | gap | planned-in-v2 | T2, Pivot 3 |
| 10 | As-built footing dimensions recorded alongside design dimensions | As-Built | As-built overwrites design value in v1 | gap | planned-in-v2 | V2, Pivot 2 |

**Takeaway:** **Coexisting code editions per subsystem (`S13`)**, **content-addressed photo/PDF references (`S5`)**, **pour hold points (`S7`)**, and **licensed witness attestation (`S8`)** are the gaps.

---

## WF-03: Mechanical / Rotating Equipment — Vendor Datasheet Iterations & FAT/SAT vs Spec

**Plain English:** A rotating equipment engineer specifies a centrifugal pump (API 610). The vendor iterates through datasheets and a 7-point performance curve, passes an "Approved with Comments" review, runs a witnessed Factory Acceptance Test (FAT) on calibrated gauges, and completes Site Acceptance Testing (SAT).

**Actors:** Rotating Equipment Engineer, Vendor Application Engineer, QA Inspector, Owner Witness, Commissioning Lead.
**Key Documents:** Inquiry Datasheet, Vendor Rev 1/2 Datasheets, H-Q / NPSH Performance Curve, Gauge Calibration Certs, FAT Report, SAT Report.

| # | Actor & Action | Artifact | What Can Go Wrong | v1.8.1 | v2 Planned | Ref / Gap |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Engineer issues Inquiry Datasheet with rated flow, head, NPSHa, and efficiency floor | Datasheet Rev 0 | Units mixed (`gpm` vs `m³/h`, `ft` vs `m`) | gap | planned-in-v2 | V8, Pivot 1 |
| 2 | Vendor submits Rev 1 Datasheet with a **7-point H-Q / NPSHr / efficiency curve** | Curve Table | Only single rated point fits scalar fields; runout & MCSF points uncheckable | gap | gap | **S3** |
| 3 | Engineer returns Rev 1 **"Approved with Comments" (AWC)** with 6 numbered comments | Review Sheet | Vendor treats AWC as unconditional release without dispositioning all 6 comments | partial | partial | D9, **S7**, **S15** |
| 4 | Vendor submits Rev 2 Certified Datasheet closing all 6 comments | Datasheet Rev 2 | Comment #4 quietly dropped; no completeness check verifies all 6 addressed | gap | gap | **S15** |
| 5 | Shop prepares FAT test stand with flowmeter `FM-04` and pressure gauge `PG-12` | Cal Certs | `PG-12` calibration expired 14 days before FAT; test accepted anyway | gap | gap | **S2** |
| 6 | Vendor runs 5-point FAT; measured head is 1.8% below rated (within API 610 ±3%) with ±1.5% gauge uncertainty | FAT Data | Near-limit measurement classified "pass" without uncertainty guard band | gap | gap | V7, **S1** |
| 7 | Owner Witness & Vendor QA co-sign FAT report with conditional punch item (seal flush piping) | FAT Cert | Multi-party witness attestation & conditional shipment hold not enforced | gap | gap | **S7**, **S8** |
| 8 | Pump ships and is installed; vendor substitutes mechanical seal model ("or equal") | Substitution CR | Substitution recorded without re-checking pressure/temperature requirements | partial | planned-in-v2 | V9, Pivot 2 |
| 9 | Commissioning runs SAT; measured vibration and head compared to FAT baseline & design | SAT Report | No side-by-side comparison across `designed`, `fat_tested`, and `sat_measured` curves | gap | partial | V2, **S3** |
| 10 | SAT vibration exceeds alarm threshold; NCR opened | NCR / Issue | Existing issue & conflict tracking handles the flag once values are entered | handled | handled | V5, V6 |

**Takeaway:** Rotating equipment exposes **multi-point curve governance (`S3`)**, **calibration expiry checks (`S2`)**, **uncertainty guard bands (`S1`)**, **comment-closure completeness (`S15`)**, and **witnessed conditional releases (`S7`, `S8`)**.

---

## WF-04: Electrical — Load List Growth to Transformer Resize & Protection Settings

**Plain English:** Discipline leads add motors and heat tracing to an electrical load list. Total demand crosses 80% of transformer capacity, forcing a transformer resize that increases downstream fault current and invalidates relay protection settings and arc-flash labels.

**Actors:** Electrical Engineer, Mechanical/Process Leads, Protection Engineer, Switchgear Vendor.
**Key Documents:** Electrical Load List, Single-Line Diagram (SLD), Short-Circuit & Arc-Flash Study, Relay Time-Current Coordination (TCC) Curves, Relay Settings Sheet.

| # | Actor & Action | Artifact | What Can Go Wrong | v1.8.1 | v2 Planned | Ref / Gap |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Electrical Engineer establishes load list summing 18 motors with continuous/intermittent diversity factors | Load List | Aggregate calc binds to 18 named IDs; adding motor #19 does **not** mark calc stale | gap | gap | **S9** |
| 2 | Mechanical Lead adds a 150 kW booster pump entity and 40 kW heat-tracing entity | New Entities | Transformer sizing calc still reports `fresh` because new entities aren't in `depends_on` | gap | gap | **S9** |
| 3 | Electrical re-runs load sum; demand reaches 860 kVA on a 1000 kVA transformer (>80% design margin) | Sizing Calc | Requirement violation flagged once calc runs | handled | handled | R2, K5 |
| 4 | Electrical raises CR to resize transformer `TX-101` from 1000 kVA (Z=5.75%) to 1500 kVA (Z=6.0%) | CR | Multi-hop impact analysis finds downstream MCC bus | handled | handled | C9 |
| 5 | Protection Engineer re-runs short-circuit study in external solver (ETAP/SKM); fault current rises 42% | Study Output | External solver version, model file hash, and binary output aren't pinned | gap | gap | K1, **S5**, **S6** |
| 6 | Protection Engineer updates relay pickup & time-dial settings (TCC curves) for 12 feeders | TCC Curves | Time-current curve is a multi-point function, not a scalar; coordination margin unchecked | gap | gap | **S3** |
| 7 | Upstream breaker trip curve must stay strictly above downstream feeder curve across fault range | Coordination | Cross-entity curve/ordering invariant cannot be expressed | gap | gap | **S3**, **S9** |
| 8 | Field tech injects test current to verify relay settings; Witness signs test sheet | Injection Test | Calibration window of secondary-injection test set unchecked | gap | gap | **S2**, **S8** |
| 9 | Arc-flash incident energy labels updated and verified against PPE limits | Label Schedule | Old labels remain active unless tied to new study version | handled | handled | R4, K5 |

**Takeaway:** Electrical workflows expose **dynamic set-level aggregation (`S9`)** (adding a new load must automatically stale the aggregate calc!), **TCC curve storage (`S3`)**, and **external solver pinning (`S5`, `S6`)**.

---

## WF-05: Instrumentation & Control — Cause & Effect Matrix & Alarm Setpoints vs Process Data

**Plain English:** Process and I&C engineers define alarm and trip setpoints and a Cause & Effect (C&E) shutdown matrix. Later, process raises the normal operating pressure, threatening alarm margins, and Operations temporarily shelves an alarm during maintenance.

**Actors:** I&C Engineer, Process Engineer, DCS/SIS Programmer, Operations Lead.
**Key Documents:** P&ID, Alarm Rationalization Sheet (ISA-18.2), Cause & Effect (C&E) Matrix, DCS/SIS Export, Override Log.

| # | Actor & Action | Artifact | What Can Go Wrong | v1.8.1 | v2 Planned | Ref / Gap |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Process defines normal operating pressure, L/H alarms, LL/HH trips, PSV set pressure, and MAOP | Alarm Sheet | Units/pressure base confusion (`barg` vs `bara`) | gap | planned-in-v2 | V8, Pivot 1 |
| 2 | I&C enforces monotonic hierarchy: `LL < L < Normal < H < HH < PSV <= MAOP` with min deadband | Hierarchy Rule | No cross-field ordering predicate; `HH` can be set above `PSV` silently | gap | gap | **S9** |
| 3 | I&C builds Cause & Effect matrix mapping 40 initiators to 25 final elements (valves, trips) | C&E Matrix | Many-to-many truth table cannot be governed cleanly as structured data | gap | gap | **S3** |
| 4 | Process raises normal operating pressure via CR; `H` alarm is now within 1 bar of normal | CR | Downstream `H`/`HH` margin check doesn't fire without cross-field predicate | gap | gap | **S9** |
| 5 | A transmitter tag is renumbered (`35-PT-010` → `35-PT-010A`) | Tag Rename | C&E matrix rows referencing old tag break silently in v1 | partial | planned-in-v2 | I3, Pivot 4 |
| 6 | DCS programmer exports PLC logic file and links it to approved C&E revision | PLC Binary | Binary export hash not pinned as external artifact | gap | gap | **S5** |
| 7 | Commissioning runs end-to-end functional trip test (witnessed) | Trip Test | Witness signature + calibration of pressure calibrator unchecked | gap | gap | **S2**, **S8** |
| 8 | Operations puts `35-PT-010 HH` on a **24-hour temporary safety override/bypass** during maintenance | Override Log | Override expires after 24 h with no automated watchdog surfacing overdue bypass | partial | partial | C5, **S14** |
| 9 | Shift handover carries active override into next shift | Handover | Open override must remain visible across shift/phase handovers | partial | planned-in-v2 | Pivot 6, **S14** |

**Takeaway:** I&C highlights **cross-field ordering invariants (`S9`)**, **C&E truth matrices (`S3`)**, and **short-window temporary override watchdogs (`S14`)**.

---

## WF-06: Commissioning, Punch Lists & System Turnover Packages

**Plain English:** Construction finishes a subsystem, runs witnessed hydrotests, walks down 45 punch-list items categorized A (blocks Mechanical Completion), B (blocks Startup), and C (post-handover), and hands the subsystem over to Operations.

**Actors:** Construction Manager, Commissioning Lead, QA/QC Inspector, Discipline Engineers, Operations Receiver.
**Key Documents:** System Boundary Markup, Hydrotest Pack, Punch List (Cat A/B/C), Mechanical Completion (MC) Certificate, Ready-for-Startup (RFSU) Certificate.

| # | Actor & Action | Artifact | What Can Go Wrong | v1.8.1 | v2 Planned | Ref / Gap |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Commissioning divides plant into subsystems and assigns entities to Subsystem SS-04 | System List | Entity membership across phases needs clean scoping | handled | planned-in-v2 | C6, Pivot 6 |
| 2 | Construction runs 1.5× MAOP hydrotest; chart recorder PDF + calibrated gauge cert attached | Hydrotest Pack | Chart PDF not hash-pinned; gauge calibration expired; witness not co-signed | gap | gap | **S2**, **S5**, **S8** |
| 3 | Walkdown team logs 45 punch items: 5 Cat A (safety/MC blocker), 12 Cat B (pre-startup), 28 Cat C | Punch List | Categories are plain labels; nothing stops MC certificate while Cat A is open | gap | gap | **S7** |
| 4 | Contractor closes 5 Cat A items with photo evidence; QA reviewer tries to bulk-approve all 45 | Closure Batch | Reviewer rubber-stamps safety-critical Cat A closures in one blind bulk click | gap | gap | M7, **S15** |
| 5 | QA independently verifies each Cat A item individually | Verification | Separation of duties enforced for single approver | handled | handled | M5 |
| 6 | Construction & Operations sign Mechanical Completion (MC) gate certificate | MC Gate | Gate should auto-block if any Cat A item is open, while allowing Cat B/C | gap | gap | **S7** |
| 7 | Commissioning clears 12 Cat B items and requests Ready-for-Startup (RFSU) | RFSU Gate | Gate must block if any Cat B item is open | gap | gap | **S7** |
| 8 | Operations accepts handover with 28 Cat C items carrying a **30-day post-handover deadline** | Handover Reg | Cat C deadlines silently lapse after phase handover | partial | partial | Pivot 6, **S14** |
| 9 | Turnover dossier sealed as Operations baseline | Sealed Book | Phase-gate handover & sealed book planned in v2 | gap | planned-in-v2 | Pivot 6 |

**Takeaway:** Commissioning exposes **category-scoped gate blockers (`S7`)**, **anti-rubber-stamp guards on safety-critical closures (`S15`)**, and **post-handover obligation watchdogs (`S14`)**.

---

## WF-07: As-Built & Red-Line Capture

**Plain English:** Field crews reroute a pipe around an obstruction, mark up IFC drawings with red-lines and photos, check hydraulic impact, and incorporate 14 red-lines into As-Built Drawing Rev Z.

**Actors:** Field Superintendent, Surveyor, Hydraulic Engineer, CAD Drafter, Engineer of Record (EOR), Document Controller.
**Key Documents:** IFC Drawing, Red-Line Markup PDFs, Geotagged Field Photos, Survey CSV, As-Built Drawing Rev Z.

| # | Actor & Action | Artifact | What Can Go Wrong | v1.8.1 | v2 Planned | Ref / Gap |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Field crew adds two 90° elbows and shifts pipe elevation +150 mm to clear a structural beam | Field Markup | Field deviation overwrites design value instead of coexisting | gap | planned-in-v2 | V2, V6, Pivot 2 |
| 2 | Field engineer uploads scanned red-line PDF and 3 geotagged photos | Red-Line Files | Binary artifacts cannot be hash-pinned or integrity-verified outside JSONL | gap | gap | **S5** |
| 3 | Second crew red-lines a different nozzle on the same IFC sheet concurrently | Concurrent Red-Line | Two red-lines collide unless tracked as separate change items against same base rev | handled | handled | C2 |
| 4 | Hydraulic engineer recalculates pressure drop with two added elbows | Hydraulic Calc | Calc verifies new pressure drop still satisfies pump head requirement | handled | planned-in-v2 | R2, K5, Pivot 1 |
| 5 | Surveyor imports 25-point as-built coordinate CSV (with ±5 mm survey uncertainty) | Survey CSV | Multi-point coordinate table & survey uncertainty unsupported | gap | gap | **S1**, **S3** |
| 6 | Drafter produces As-Built Rev Z claiming all 14 field red-lines are incorporated | As-Built Rev Z | Red-line #9 was missed; no completeness check verifies all 14 red-lines have dispositions | gap | gap | **S15** |
| 7 | EOR reviews and signs off As-Built Rev Z | Approval | Approver must differ from drafter; provenance refreshed | handled | handled | V3, M5 |
| 8 | Document controller supersedes IFC Rev C with As-Built Rev Z | Doc Revision | Revision supersession and clause-level suspect tracking | partial | planned-in-v2 | D1, D5, Pivot 8 |
| 9 | As-built values become governing stage for Operations handover | Stage Switch | Coexisting stages with explicit `governing` pointer | gap | planned-in-v2 | V2, Pivot 2 |

**Takeaway:** As-built capture needs **content-addressed binary references (`S5`)** and **red-line incorporation completeness checks (`S15`)** before issuing As-Built Rev Z.

---

## WF-08: Laboratory / Experimental Science — Sample Chain-of-Custody, Calibration, Uncertainty & Replicates

**Plain English:** A field sample travels to a lab under Chain-of-Custody, is analyzed in 6 replicates on a NIST-calibrated instrument, has one outlier excluded with statistical justification, and later gets retroactively flagged when a day-85 calibration check reveals instrument drift.

**Actors:** Field Sampler, Lab Technician, Principal Investigator (PI), Metrology / QA Officer, Peer Reviewer.
**Key Documents:** Chain-of-Custody (CoC) Form, NIST-Traceable Calibration Certificate, Raw Replicate Dataset, Uncertainty Budget (GUM / NIST TN 1297), Lab Report.

| # | Actor & Action | Artifact | What Can Go Wrong | v1.8.1 | v2 Planned | Ref / Gap |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Field sampler collects sample `SMP-2026-041`, seals vial, records timestamp & storage temp | CoC Form | Custody transfer chain has a gap (missing receiver signature or broken seal) | gap | gap | **S8** |
| 2 | Lab receives sample, verifies seal intact and holding time (≤ 48 h) not exceeded | Receipt Log | Sample analyzed after holding time expired with no automatic block/flag | gap | gap | **S2**, **S7** |
| 3 | Metrology calibrates GC-MS against NIST SRM; cert valid 90 days with $U = pm 0.4%$ ($k=2$) | Cal Cert | No validity window linking instrument ID to measurements taken in that window | gap | gap | **S2** |
| 4 | Tech runs 6 replicate injections; raw readings stored | Replicate Set | Replicate array isn't a governed dataset; only a single scalar can be stored | gap | gap | **S3** |
| 5 | Replicate #4 is $4.1sigma$ off (syringe bubble); PI excludes it via Grubbs' test + rationale | Exclusion Event | Excluding an outlier either deletes raw data or leaves no auditable statistical justification | gap | gap | **S3** |
| 6 | Lab computes mean, Type A std uncertainty ($s/sqrt{n}$), Type B calibration uncertainty, and expanded $U$ ($k=2$) | Uncertainty Budget | GUM uncertainty propagation not modeled; confused with engineering tolerance | gap | gap | V7, **S1** |
| 7 | Result compared against regulatory limit (e.g., ≤ 50 ppm); value is $49.2 pm 1.1	ext{ ppm}$ | Compliance Check | ISO 14253-1 guard band: value is **indeterminate**, not a clean pass | gap | gap | **S1** |
| 8 | Raw chromatogram binary (18 MB) archived alongside lab record | Chromatogram | Binary file cannot be hash-pinned and verified on read | gap | gap | **S5** |
| 9 | Day-85 calibration check discovers instrument drifted $+1.2%$ since last good check (day 45) | Drift Report | **All measurements on that instrument between day 45 and day 85 must be retroactively flagged suspect** | gap | gap | **S2** |
| 10 | Downstream calculations citing `SMP-2026-041` inherit suspect status | Lineage | Once sample value is flagged suspect, v1/v2 lineage propagates it downstream | handled | handled | K5, C9 |

**Takeaway:** Experimental science is the sharpest stress test of the whole architecture—it requires **GUM uncertainty & guard-band decision rules (`S1`)**, **calibration windows & retroactive drift invalidation (`S2`)**, **immutable replicate sets with justified outlier exclusion (`S3`)**, and **sequential Chain-of-Custody attestations (`S8`)**.

---

## WF-09: Simulation / CFD / FEA Model Runs — Reproducibility, Solver Provenance & Experimental Validation

**Plain English:** A CFD analyst freezes a CAD geometry, runs a 3-level mesh-independence study in OpenFOAM, extracts peak pressure drop into the SoT, validates the model against a public benchmark dataset, and audits reproducibility when an upstream inlet condition changes.

**Actors:** CFD/FEA Analyst, Lead Analyst, Experimentalist, Independent Reviewer.
**Key Documents:** CAD Export (STEP), Mesh Binary (500 MB), Solver Input Deck, Container/Version Manifest, Convergence Log, Validation Benchmark Dataset.

| # | Actor & Action | Artifact | What Can Go Wrong | v1.8.1 | v2 Planned | Ref / Gap |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Analyst exports frozen CAD geometry (STEP) and records its SHA-256 | Geometry File | Large CAD binary has no standard external-artifact pointer in SoT | gap | gap | **S5** |
| 2 | Analyst generates coarse (2M), medium (6M), and fine (18M) meshes | Mesh Binaries | 500 MB mesh files stored on NAS; silent overwrite goes undetected without hash check | gap | gap | **S5** |
| 3 | Analyst configures OpenFOAM v2312 input deck pulling inlet pressure & temp from SoT | Input Deck | Input deck parameters drift from SoT values unless bound and hashed | partial | partial | K1, **S6** |
| 4 | HPC cluster runs solver; convergence log shows residuals $< 10^{-5}$ and mass imbalance $0.04%$ | Solver Run | Unconverged run (residuals $10^{-2}$) gets promoted as valid calc output | gap | gap | **S6** |
| 5 | Mesh-independence check (GCI < 2%) compares coarse/medium/fine outputs | Mesh Study | Multi-run grid convergence table isn't linked as verification evidence | gap | gap | **S3**, **S6** |
| 6 | Analyst extracts scalar metrics (ΔP, peak wall shear) into SoT with numerical uncertainty | Extracted Metrics | Numerical discretization uncertainty not separated from design tolerance | gap | gap | **S1** |
| 7 | Analyst validates CFD curve against experimental benchmark (e.g., NIST/NASA dataset) with error bars | Validation Report | Validation comparison (predicted vs experimental curve + error bars) unsupported | gap | gap | K4, **S1**, **S3**, **S6** |
| 8 | Upstream Process Engineer raises inlet pressure in SoT | Input Change | SoT flags simulation binding stale via existing input-set lineage | handled | handled | K5, C9 |
| 9 | Reviewer audits reproducibility bundle (geometry + mesh + deck + solver container digest + seed) | Audit | No standard reproducibility manifest schema for external HPC solvers | gap | gap | K1, **S6** |

**Takeaway:** External simulation workflows require **external content-addressed artifacts (`S5`)** and a **first-class solver reproducibility bundle (`S6`)** covering container/version, mesh, deck, convergence criteria, and validation status.

---

## WF-10: Materials & QA/QC — Mill Test Certificates (MTC), Non-Conformance Reports (NCR) & Deviations

**Plain English:** A steel mill ships 12 serialized pipe joints from Heat #H-4821 with an EN 10204 3.1 Mill Test Certificate. Receiving inspection catches a low Charpy impact value (37 J vs ≥ 40 J), quarantines all 12 joints under an NCR, and engineering grants a scoped concession releasing 8 joints for onshore use while rejecting 4 for offshore high-pressure service.

**Actors:** Materials Engineer, Steel Mill QA, Receiving Inspector, Client QA Manager, Engineering Disposition Authority.
**Key Documents:** Material Spec (API 5L X65), EN 10204 3.1/3.2 Mill Test Certificate (MTC), Receiving Report, NCR, Engineering Criticality Assessment (ECA).

| # | Actor & Action | Artifact | What Can Go Wrong | v1.8.1 | v2 Planned | Ref / Gap |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Materials Engineer sets spec: API 5L X65, Charpy ≥ 40 J at −20 °C, CE(IIW) ≤ 0.43 | Material Spec | Temperature-indexed test spec needs typed quantities | gap | planned-in-v2 | V8, Pivot 1 |
| 2 | Mill ships 12 serialized pipe joints (`J-001`..`J-012`) all from Heat `#H-4821` with one MTC | MTC (EN 10204 3.1) | Lot-level properties must inherit to all 12 joints without duplicating 12 disconnected copies | gap | gap | **S10** |
| 3 | Spec requires EN 10204 **3.2** (independent third-party witness) for offshore joints | Cert Type | System cannot distinguish 3.1 (vendor self-cert) from 3.2 (third-party co-signed) | gap | gap | **S8** |
| 4 | Receiving inspector scans MTC PDF and verifies physical heat stamp on joints | Receiving Log | Scanned MTC PDF needs content-addressed artifact link | gap | gap | **S5** |
| 5 | Check reveals Charpy average is 37 J (< 40 J) on Heat `#H-4821` | Failed Check | Requirement check catches violation once value is entered | handled | planned-in-v2 | R2, Pivot 1 |
| 6 | Inspector opens NCR and **quarantines all 12 joints** in Heat `#H-4821` | Lot Quarantine | No atomic batch quarantine; individual joint `J-007` can still be issued to field | gap | gap | **S7**, **S10** |
| 7 | Materials Engineer runs fracture mechanics ECA supporting onshore low-stress use only | ECA Calc | Calc linked to disposition | handled | handled | K2, K5 |
| 8 | Disposition authority grants **Use-As-Is concession for 8 onshore joints** and **Reject/Scrap for 4 offshore joints** | Scoped Disposition | Selective per-serial release with service restriction (`service == onshore`) not modeled | partial | partial | C8, R5, **S10** |
| 9 | QA & Client co-sign NCR closure; 8 joints released, 4 joints marked retired/scrapped | NCR Closure | Multi-party disposition sign-off + entity retirement | partial | planned-in-v2 | I4, Pivot 4, **S8** |

**Takeaway:** Materials QA/QC exposes **lot/heat inheritance and selective batch quarantine (`S10`)**, **EN 10204 3.2 third-party attestation (`S8`)**, and **quarantine gate blocking (`S7`)**.

---

## WF-11: Regulatory Submissions & Permits with Conditions

**Plain English:** A project freezes a Development Consent Order (DCO) application dossier (like White Rose EN010048), answers regulator Information Requests that create new commitments, receives a permit with 28 conditions (some pre-commencement blockers, some recurring quarterly reports), and proves compliance at audit.

**Actors:** Permitting Lead, Project Director, Discipline Leads, External Regulator (e.g., Planning Inspectorate / HSE / EPA).
**Key Documents:** Permit Application Snapshot, Regulator Information Request (RFI), Commitment Register, Issued Permit / DCO with Conditions, Quarterly Compliance Reports.

| # | Actor & Action | Artifact | What Can Go Wrong | v1.8.1 | v2 Planned | Ref / Gap |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Permitting Lead freezes exact submission dossier (baseline + calcs + drawings) | Submission Baseline | Past recorded state reconstruction already works via baselines | handled | handled | T3, C6 |
| 2 | Regulator issues formal Information Request (Q1–Q5) with 30-day statutory deadline | RFI | Statutory response deadline has no watchdog/overdue alert | gap | gap | **S14** |
| 3 | Project responds with supplemental noise calc, creating a **new binding commitment** | Q&A Letter | Commitment stays buried in PDF letter instead of becoming a governed requirement | partial | partial | D7, **S5** |
| 4 | Regulator grants permit with **Condition 14 (pre-commencement noise plan)** | Pre-Gate Condition | Construction phase book opened while Condition 14 is undischarged | gap | gap | **S7** |
| 5 | Regulator includes **Condition 22 (continuous vent CO₂ ≤ 100 ppm, reported quarterly)** | Recurring Condition | Recurring quarterly reporting schedule & continuous time-series summary unsupported | gap | gap | **S4**, **S14** |
| 6 | Project submits Noise Mitigation Plan and logs Regulator's written discharge notice | Discharge Notice | External regulator approval PDF needs hash-pinned artifact + gate release | gap | gap | **S5**, **S7** |
| 7 | Plant operates; Q1–Q4 monitoring summaries link to external historian time-series | Quarterly Reports | Time-series compliance rollup & overdue-report detection unsupported | gap | gap | **S4**, **S14** |
| 8 | Later design change alters stack height, invalidating supplemental noise calc from Step 3 | Design Change | Existing lineage flags the noise calc and linked commitment requirement | handled | handled | R4, K5 |
| 9 | Annual audit reconstructs exact submission snapshot + every condition discharge | Audit Dossier | Immutable log + hash chain + baselines handle audit replay | handled | handled | T3 |

**Takeaway:** Regulatory permitting exposes **pre-commencement gate conditions (`S7`)**, **recurring calendar obligations (`S14`)**, and **time-series compliance summaries (`S4`)**.

---

## WF-12: Operations & Maintenance Handover — Design Basis to Operating Envelope & Inspection Feedback

**Plain English:** A completed plant hands over its design basis into an Operations book. Integrity engineers set Integrity Operating Windows (IOWs), monitor continuous historian data for excursions, perform Year-3 ultrasonic thickness (UT) inspections showing 3× expected corrosion, and feed that finding back to challenge the original design basis.

**Actors:** Handover Lead, Operations Superintendent, Integrity / Inspection Engineer, Process Safety Engineer.
**Key Documents:** Design Basis (sealed FEED/EPC book), Integrity Operating Window (API RP 584), Historian Time-Series, UT Inspection Log, Fitness-for-Service (API 579) Calc.

| # | Actor & Action | Artifact | What Can Go Wrong | v1.8.1 | v2 Planned | Ref / Gap |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Project seals EPC book and opens Operations book with formal handover register | Handover Register | Planned in v2 Pivot 6 | gap | planned-in-v2 | Pivot 6 |
| 2 | Integrity Engineer derives IOWs (Critical / Standard limits + max excursion duration) | IOW Table | Duration-bounded rules ("exceeds 350 °C for > 2 hours") cannot be expressed | gap | gap | **S4** |
| 3 | Plant historian records 1 Hz temperature and pressure streams externally | Historian Stream | Raw time-series cannot live in JSONL; needs external pointer + excursion events | gap | gap | **S4**, **S5** |
| 4 | Temperature exceeds Standard IOW for 4 hours (below Critical) | Excursion Event | Excursion should append a governed event & trigger accelerated inspection | gap | gap | **S4** |
| 5 | Year-3 UT inspection measures wall thickness at 8 CMLs; entered 10 days after field date | UT Survey | Backdated observation time planned in v2; multi-point CML series is non-scalar | gap | partial | T2, Pivot 3, **S3** |
| 6 | Integrity Engineer computes corrosion rate across Year-0, Year-1, Year-3 UT points: **0.45 mm/yr** vs **0.15 mm/yr** design basis | Trend Calc | Rate-of-change calc over ordered time-series points not modeled | gap | gap | **S4** |
| 7 | Remaining life drops below next turnaround; Fitness-for-Service (API 579) calc triggered | FFS Calc | Measurement invalidates design assumption | partial | partial | K4, **S12** |
| 8 | Integrity Engineer files **Design-Basis Challenge** from Operations book back to sealed FEED/EPC corrosion assumption | Cross-Book Feedback | Pivot 6 handover is one-way; no mechanism to flag/challenge a sealed book's assumption across the boundary | gap | gap | **S12** |
| 9 | Engineering approves MOC to lower MAOP or add corrosion inhibitor | MOC / CR | Governed CR updates Operations governing values while keeping design stage intact | partial | planned-in-v2 | Pivot 2, C1 |

**Takeaway:** Operations exposes **time-series boundaries, duration-bounded IOW excursions, and trend/rate-of-change calcs (`S4`)** plus **bidirectional Operations → Design feedback across sealed phase-gate books (`S12`)**.

---

## WF-13: Multi-Site / Multi-Company Data Exchange — Owner, EPC, Licensor & Vendor

**Plain English:** An Owner coordinates a Technology Licensor (with proprietary catalyst kinetics), an EPC contractor, and two competing Vendors. They govern battery-limit connections via a bilateral Interface Control Document (ICD) while keeping trade secrets and competing bids strictly isolated.

**Actors:** Owner Engineer, Technology Licensor, EPC Lead, Vendor A, Vendor B.
**Key Documents:** Battery-Limit Interface Control Document (ICD), Licensor Confidential Book, Published Interface Snapshot, Vendor Bid Packages.

| # | Actor & Action | Artifact | What Can Go Wrong | v1.8.1 | v2 Planned | Ref / Gap |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Owner initializes project library with separate books per company (Owner, Licensor, EPC, Vendor A, Vendor B) | Project Ledger | Planned in v2 Pivot 5 | gap | planned-in-v2 | Pivot 5 |
| 2 | Owner & EPC define battery-limit ICD (nozzle coords, pressure, temp, flow, flange class) | ICD | Interface values need explicit **provider** and **receiver** ownership | gap | gap | **S11** |
| 3 | Licensor runs proprietary kinetic model in its confidential book | Licensor Book | Internal catalyst formula must never leak to EPC or Owner | partial | planned-in-v2 | M9, Pivot 5 |
| 4 | Licensor publishes **interface-only snapshot** (outlet temp = 215 °C, pressure = 148.5 barg) with cryptographic proof | Interface Projection | Pivot 5 doesn't define how to export a verified public interface view without sharing the confidential book's log | gap | gap | **S11** |
| 5 | Vendor A and Vendor B submit bids into separate vendor books | Bid Books | Cross-book isolation must guarantee Vendor A cannot read Vendor B's book via any MCP/CLI path | partial | planned-in-v2 | M9, Pivot 5 |
| 6 | Licensor revises battery-limit outlet temp from 215 °C to **230 °C** and proposes ICD Rev 2 | ICD Change | Unilateral push overwrites EPC's interface before EPC evaluates downstream impact | gap | gap | **S11** |
| 7 | EPC pulls ICD Rev 2 proposal; cross-book dependency flags downstream heat exchanger & pipe class suspect | Impact Check | Cross-book suspect propagation planned in Pivot 5 | gap | planned-in-v2 | Pivot 5 |
| 8 | Both Licensor (provider) and EPC (receiver) sign **bilateral ICD acceptance** | Bilateral Sign-off | No two-book / two-party acceptance protocol before interface change becomes governing | gap | gap | **S11** |
| 9 | Owner audits end-to-end provenance without accessing Licensor's private kinetic equations | Cross-Org Audit | Needs verifiable interface-snapshot hash anchored in project ledger | gap | gap | **S11** |

**Takeaway:** Multi-company engineering exposes **confidential interface projection** (verifiable public views from private books) and **bilateral ICD sign-off (`S11`)**.

---

## Summary Table of New Gaps (`S1`–`S16`)

Every item below is **new**—not covered by the 69 existing cases in [`docs/known-gaps.md`](known-gaps.md) or the 9 Pivots in [`docs/design/v2-proposal.md`](design/v2-proposal.md).

| ID | Plain-English Gap | Workflows | Severity | Proposed Home | Test Cases |
| --- | --- | --- | --- | --- | --- |
| **S1** | **Measurement uncertainty vs engineering tolerance (GUM Type A/B propagation & guard-band decision rules)** | WF-03, WF-07, WF-08, WF-09 | **P0** | `v2` Pivot 1 extension | `TC-01`, `TC-02` |
| **S2** | **Instrument calibration validity windows & retroactive drift invalidation** | WF-03, WF-04, WF-05, WF-06, WF-08 | **P0** | `v2` Pivot 3 + metrology plugin | `TC-03`, `TC-04` |
| **S3** | **Structured non-scalar data: curves, truth matrices, and replicate datasets with justified outlier exclusion** | WF-03, WF-04, WF-05, WF-07, WF-08, WF-09, WF-12 | **P1** | `v2` Pivot 1 extension + domain plugins | `TC-05`, `TC-06` |
| **S4** | **Time-series boundaries, duration-bounded IOW excursions & trend/rate-of-change triggers** | WF-11, WF-12 | **P1** | `v2` Pivot 9 / external boundary + ops plugin | `TC-07`, `TC-08` |
| **S5** | **External large binary artifacts by content-addressed reference (CAD, meshes, scans, photos, MTC PDFs)** | WF-02, WF-04, WF-05, WF-06, WF-07, WF-08, WF-09, WF-10, WF-11 | **P0** | **`v2` core (Pivot 8)** | `TC-09`, `TC-10` |
| **S6** | **External simulation / solver reproducibility bundle (version/container, mesh, input deck, convergence, validation)** | WF-04, WF-09 | **P1** | `v2` calc metadata + simulation plugin | `TC-11`, `TC-12` |
| **S7** | **Conditional approvals, execution hold points & gate blockers (PSSR, pour witness, Cat A punch, permit conditions)** | WF-01, WF-02, WF-03, WF-06, WF-08, WF-10, WF-11 | **P0** | **`v2` core (Pivot 6 & CR/Gate model)** | `TC-13`, `TC-14` |
| **S8** | **Multi-party witness & third-party attestations, plus sequential Chain-of-Custody transfers** | WF-01, WF-02, WF-03, WF-04, WF-05, WF-06, WF-08, WF-10 | **P1** | `v2` core governance + QA/CoC plugin | `TC-15`, `TC-16` |
| **S9** | **Dynamic set-level aggregations (load lists) & cross-field ordering invariants (alarm hierarchies)** | WF-04, WF-05 | **P1** | **`v2` core (calc bindings & predicates)** | `TC-17`, `TC-18` |
| **S10** | **Lot / batch / heat property inheritance & selective quarantine/disposition (MTCs, NCRs)** | WF-10 | **P1** | Future QA/Materials domain plugin | `TC-19`, `TC-20` |
| **S11** | **Bilateral Interface Control Documents (ICDs) & confidential cross-book interface projection** | WF-13 | **P1** | `v2` Pivot 5 (Books & Federation) extension | `TC-21`, `TC-22` |
| **S12** | **Bidirectional feedback across sealed phase-gate books (Operations findings challenging Design assumptions)** | WF-12 | **P1** | `v2` Pivot 6 (Phase-Gate Handover) extension | `TC-23`, `TC-24` |
| **S13** | **Coexisting multi-edition standards/codes per subsystem with calc-mixing guards** | WF-02 | **P2** | `v1.9` / `v2` Pivot 8 | `TC-25`, `TC-26` |
| **S14** | **Recurring calendar compliance obligations & short-window temporary override watchdogs** | WF-05, WF-06, WF-11 | **P1** | `v1.9` / `v2` Derived Observations + host scheduler | `TC-27`, `TC-28` |
| **S15** | **Review fatigue: anti-rubber-stamp guards on high-risk bulk closures & red-line/comment completeness** | WF-03, WF-06, WF-07 | **P2** | `v1.9` fix & host UI | `TC-29`, `TC-30` |
| **S16** | **Common-cause / independence checks across linked safety layers (LOPA / SIS)** | WF-01 | **P2** | `v2` Derived Observations (`independence_violation`) | `TC-31`, `TC-32` |

---

## Recommended Adjustments to the `v2` Proposal Scope & Phasing

Based on these 13 storyboards, four findings warrant explicit updates to [`docs/design/v2-proposal.md`](design/v2-proposal.md) before `v2.0-alpha` freezes:

1. **Pull `S5` (content-addressed external binary artifacts) into `v2.0-alpha` or `v2.0-beta` core.** Nine of 13 workflows depend on hash-pinned external binaries (scanned P&IDs like White Rose K31, MTC PDFs, red-line photos, CAD/mesh files, hydrotest charts). Defining one small, uniform `artifact_ref: {sha256, bytes, mime, uri, captured_at}` schema early prevents every domain plugin from inventing its own.
2. **Pull `S7` (conditional approvals & gate hold points) into `v2.0-beta` alongside Pivot 6 (Phase-Gate Handover).** Seven of 13 workflows rely on hold points (PSSR, concrete pour, Cat A punch items, permit pre-commencement conditions, lot quarantine). Modeling hold points as first-class gate blockers reuses the exact same mechanism across CRs, phase gates, and turnover certificates.
3. **Add `uncertainty` alongside `tol` in Pivot 1 (`S1`), and add dynamic set-query bindings + cross-field ordering predicates (`S9`) to `v2.0-alpha`/`beta`.** Keeping engineering tolerance (`tol`) distinct from metrological uncertainty (`u`, `k`) at schema design time avoids a painful breaking change later, and set-level bindings close a silent staleness bug whenever a new load or stream is added.
4. **Extend Pivot 5 and Pivot 6 in `v2.0-beta` for `S11` (confidential interface projection + bilateral ICD sign-off) and `S12` (Operations → Design feedback links across sealed books).** Both are small additions to the project ledger and handover register that unlock real multi-company and long-lived plant operations.
