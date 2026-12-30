# Clean-Room Requirements Pack — Multi-Agent Engineering Source of Truth

> **Correction (December 30, 2026):** This brief did leak implementation details from the existing design, contrary to the original statement below. It is preserved unchanged as the record of what the redesign agent received. See the [limitations in the comparison](comparison.md#limitations) for the list.

*Extracted strictly as problem statements (no solution text, no existing implementation details).*

## 1. Owner-Level Goals (Verbatim)

- Optimal design for **agents, not humans**. Agents are the primary readers and writers. A human UI is not an objective.
- One authoritative record that multiple agents share safely, even when sources conflict.
- Full history for audit; provenance of specified values; change management; requirements management.
- Domain-neutral core (the house, microgrid and CCS cases are just test data).
- Zero dependencies preferred (Python stdlib), local-first, MCP-accessible.
- Must scale from a single house to a large plant with multiple companies and project phases.
- Concrete agent-experience metrics: orient a fresh agent in few tokens; safe concurrent writes; actionable errors; a new agent should quickly learn what it's working on AND what it must not touch.

## 2. Edge Cases & Domain Problem Statements (85 cases)

### Value lifecycle

| Case | Example / Scenario | Severity |
|---|---|---|
| V1. Calculated minimum replaced by a specified or purchased value | Sizing gives min ID 1.75 in; the purchase order specifies a 2 in pipe. | P1 |
| V2. Purchased, received and as-built stages coexist | Design wall 10 mm; delivered 9.8 mm; field survey 9.6 mm. | P1 |
| V3. Changed value retains old provenance | The shipped demo changes design pressure from 16 to 18 bar, but still cites BOD RevA clause 3.1 and the original specifier and approver. | P0 |
| V4. Sourced-value protection reused or weakened | An agent changes a sourced field using an old decision reference, or first relabels it as assumed. | P1 |
| V5. Assumption confirmed or contradicted by measurement | A commissioning test differs from an assumed flow. | P2 |
| V6. Field deviation from design | Contractor installs a segment 0.5 m off the drawing. | P1 |
| V7. Tolerances and ranges versus point values | Vendor gives flow as 120–180, or diameter as 2 in ± 0.1 in. | P1 |
| V8. Units and pressure bases | 2 in and 50.8 mm are equal; 150 barg and 150 bara are not. | P0 |
| V9. Vendor substitution or "or equal" | Vendor proposes an equivalent valve with a different rating. | P1 |
| V10. Purchased items affected by later design changes | Design changes after long-lead pipe is ordered. | P2 |

### Documents

| Case | Example / Scenario | Severity |
|---|---|---|
| D1. Normal document revision | BOD RevA is replaced by RevB. | P2 |
| D2. Hold on part of an issued document | An issued drawing marks one nozzle location HOLD. | P1 |
| D3. Withdrawn document | Client withdraws a specification without issuing a new revision. | P0 |
| D4. Conflicting or out-of-order revisions | An older revision is entered after a newer one; two documents share a number. | P1 |
| D5. Partial revision of some clauses | RevC changes clause 8 only; 200 values cite other clauses. | P1 |
| D6. Multiple documents specify the same value | Client spec and vendor datasheet give different pressures. | P1 |
| D7. Citations that cannot be tracked | A citation omits the revision or uses `BOD-100` instead of `doc.client_bod`. | P0 |
| D8. Incorrect source trust ranking | `vendor_isolation_brochure` is ranked as a standard. | P2 |
| D9. Vendor document approved with comments | Vendor datasheet is "approved as noted". | P2 |

### Requirements

| Case | Example / Scenario | Severity |
|---|---|---|
| R1. Conflicting requirements | One requirement sets duty ≤ 5 MW; another sets duty ≥ 8 MW. | P1 |
| R2. Requirements derived from calculations | A hydraulic calculation defines minimum pipe ID. | P1 |
| R3. Cascading decomposition | A system requirement changes and affects component requirements. | P1 |
| R4. Verification after the design value changes | A test passed on one value; the value later changes. | P0 |
| R5. Conditional or phase-specific requirements | A limit applies only during construction. | P2 |
| R6. Missing requirement target or field | A requirement refers to an item or field that is absent. | P2 |

### Change management

| Case | Example / Scenario | Severity |
|---|---|---|
| C1. Implementation differs from approved change | A CR approved for one pressure change is used to change flow to 999. | P0 |
| C2. Concurrent CRs on the same value | Two CRs propose different values for the same pressure. | P0 |
| C3. CR rejected after partial implementation | Three of five components change before the CR is rejected. | P1 |
| C4. Rollback | A closed change must be undone. | P1 |
| C5. Emergency or temporary changes | A bypass is installed for 30 days. | P1 |
| C6. Baselines at different maturity per discipline | Piping is frozen, then electrical creates its own baseline. | P0 |
| C7. CR workflow consistency | A CR is marked implemented with no changes, or verified by its requester. | P1 |
| C8. Effectivity | A change applies only to wells drilled after a cutoff. | P2 |
| C9. Multi-hop impact analysis | A loop change affects an exchanger and a component attached to it. | P1 |

### Calculations

| Case | Example / Scenario | Severity |
|---|---|---|
| K1. Calculation engine changes | A script is edited without changing its version, or a tool moves from v1 to v2. | P1 |
| K2. Calculation depends on another calculation | A flow calculation feeds pipe sizing. | P2 |
| K3. Circular dependencies | Pressure depends on density and density on pressure. | P2 |
| K4. Measurement invalidates a calculation | Measured pressure drop is 25% above the calculated value. | P1 |
| K5. Pinned calculation looks fresh after live changes | Current flow changes after a calculation on a frozen input set. | P0 |
| K6. Calculation uses uncertain inputs | A sizing run uses a conflicted flow and returns a Calculated result. | P1 |

### Multi-agent

| Case | Example / Scenario | Severity |
|---|---|---|
| M1. Agent acts on stale reads | Agent A sizes a pipe from a flow that agent B has since changed. | P0 |
| M2. Authority spoofing through claimed roles | A design agent supplies `--role safety_reviewer`. | self_asserted` on events. |
| M3. Governance bypass through alternate writes | A designer creates a CR already approved and uses it to edit a controlled system. | P0 |
| M4. Governance policy changes or disappears | The policy file named by the manifest is missing. | P0 |
| M5. Self-resolution and self-approval | An agent resolves its own conflict or approves its own CR. | P1 |
| M6. Lease expires mid-change | Agent A loses its lease after part of a change and later writes again. | P1 |
| M7. Suspect queue flooding | Repeated revisions of a widely cited document create many reviews. | P2 |
| M8. Confirmation before a revision exists | An agent confirms an item against a future document revision. | P1 |
| M9. Restricted data through another read interface | A designer is denied the commercial budget in one read interface. | P1 |
| M10. Instructions embedded in imported documents | A vendor document tells an agent to approve a substitution. | P2 |
| M11. Duplicate or retried writes | An agent resends a revision after a timeout. | P2 |
| M12. Sensitive data in an immutable log | An agent records a password or personal data. | P2 |

### Identity

| Case | Example / Scenario | Severity |
|---|---|---|
| I1. Entity split | One pipeline section becomes two at a new tie-in. | P1 |
| I2. Entity merge | Two agents create records for the same pump. | P1 |
| I3. Renumbered or duplicate tags | L-101 becomes L-201; another item also uses L-201. | P1 |
| I4. Deleted or cancelled items | The third injection well is dropped. | P1 |
| I5. Identifier reuse | An agent creates a new item with an existing id. | P2 |

### Time

| Case | Example / Scenario | Severity |
|---|---|---|
| T1. Effective date differs from recorded date | A limit recorded in March takes effect in June. | P1 |
| T2. Backdated fact arrives late | A January inspection is entered after a February inspection. | P1 |
| T3. Reconstruct a past recorded state | Show the design approved at the end of FEED. | P2 |
| T4. New edition of a governing standard | A new code edition is published during a project contracted to the old one. | P2 |

### Waivers

| Case | Example / Scenario | Severity |
|---|---|---|
| W1. Multiple operating cases | Minimum ID is 1.75 in at normal flow and 1.9 in at max flow; purchased pipe is 1.8 in. | P0 |
| W2. Waiver scope and conditions | Accepted only if max flow is limited to 120 m³/h. | P0 |
| W3. Waiver pinned to calculation basis | The required minimum later grows from 1.9 in to 2.1 in. | P0 |
| W4. Waiver authority | A lead without waiver permission creates an already waived requirement. | P0 |
| W5. Rationale, approval, expiry and residual risk | A waiver expires before replacement pipe arrives. | P1 |
| W6. Parent and child requirements | A system requirement is waived; its child remains approved. | P1 |
| W7. Later CR fixes the root cause | A CR replaces the pipe with a compliant 2.2 in pipe. | P1 |
| W8. Waiver visibility | A reviewer looks for accepted deviations and overdue waivers. | P1 |

### Science and field workflows

| Case | Example / Scenario | Severity |
|---|---|---|
| S1. Measurement uncertainty vs engineering tolerance | Lab result is `49.2 ± 1.1 ppm` ($k=2$) against a `<= 50 ppm` limit; ISO 14253-1 guard band says *indeterminate*, not pass. | abs |
| S2. Calibration validity windows & retroactive drift invalidation | GC-MS fails a Day-85 calibration check (+1.2% drift since Day 45); measurements from Day 45–85 must be flagged suspect while Day 20 stays clean. | P0 |
| S3. Structured non-scalar data (curves, matrices, replicate series) | 7-point pump H-Q/NPSH curve, relay TCC curves, 40×25 Cause & Effect matrix, or 8 lab replicates with one Grubbs-excluded outlier. | P1 |
| S4. Time-series boundaries, excursions & trend calculations | API RP 584 IOW ("temp > 350 °C for > 2 h") on a 1 Hz historian, or corrosion-rate trend (`0.45 mm/yr`) across timed UT inspections. | P1 |
| S5. External large binary artifacts by content-addressed reference | 32 MB scanned P&IDs (White Rose K31), 500 MB CFD meshes, CAD STEP exports, red-line photos, and scanned MTC PDFs. | P0 |
| S6. Simulation / external solver reproducibility bundle | OpenFOAM or ETAP run needs solver container digest, geometry/mesh/deck hashes, convergence residuals, and validation benchmark linkage. | P1 |
| S7. Conditional approvals, execution hold points & gate blockers | MOC approved subject to PSSR hold point; Cat A punch item blocking Mechanical Completion; Special Inspector rebar hold before concrete pour; pre-commencement permit condition. | P0 |
| S8. Multi-party witness attestations & sequential Chain-of-Custody | FAT or EN 10204 3.2 MTC requiring Vendor QA + Owner Inspector + Third-Party Witness; lab sample CoC requiring unbroken custodian handoffs. | P1 |
| S9. Dynamic set-level aggregations & cross-field ordering invariants | Adding a 19th motor to an electrical bus must mark the transformer load-sum calc stale; alarm hierarchy `LL < L < Normal < H < HH < PSV <= MAOP` must enforce deadbands. | P1 |
| S10. Lot / batch / heat traceability & selective quarantine | One Heat #H-4821 MTC applies to 12 serialized pipe joints; NCR quarantines all 12, then releases 8 for onshore use and scraps 4 offshore joints. | P1 |
| S11. Bilateral ICDs & confidential cross-book interface projection | Technology licensor publishes verified battery-limit temp/pressure to EPC without exposing proprietary kinetics; ICD Rev 2 requires both sides to accept. | P1 |
| S12. Bidirectional feedback across sealed phase-gate books | Operations Year-3 UT inspection (`0.45 mm/yr`) disproves a sealed FEED corrosion assumption (`0.15 mm/yr`) and must warn future revamps. | P1 |
| S13. Coexisting multi-edition standards per subsystem | Original building governed by ASCE 7-16 while a new annex in the same project adopts ASCE 7-22; calcs must not mix factors. | P2 |
| S14. Recurring compliance obligations & short-window override watchdogs | Quarterly permit emissions reports (Condition 22) and 24-hour safety alarm bypasses silently go overdue. | P1 |
| S15. Review fatigue: anti-rubber-stamp guards & completeness checks | Bulk-approving 45 punch closures rubber-stamps a Cat A safety item; As-Built Rev Z issued while 1 of 14 field red-lines has no disposition. | P2 |
| S16. Common-cause / independence checks across safety layers | LOPA credits a BPCS alarm and a SIL-2 SIF as independent, but both trace upstream to the same transmitter or UPS panel. | P2 |

## 3. Hard-Science & Physical-Engineering Workflows (121 steps across 13 workflows + 16 cross-workflow gaps)

### WF-01: Process Plant — HAZOP / LOPA Action Closeout & Management of Change (MOC)

| # | Actor & Action | Artifact | What Can Go Wrong |
|---|---|---|---|
| 1 | Process Safety Lead opens HAZOP node on offshore filter train and logs overpressure scenario | HAZOP Worksheet | Scenario logged in free text without linking to governed P&ID revision |
| 2 | Safety Engineer runs LOPA calc to determine required SIL-2 SIF, crediting BPCS alarm + relief valve | LOPA Calc | Credited BPCS alarm shares the same pressure transmitter as the SIF (common-cause failure) |
| 3 | Safety Lead assigns HAZOP action with due date and PSSR hold point blocking startup | Action Item | Action closed later without linking verification evidence |
| 4 | Process & SIS Engineers propose MOC (CR) to add transmitter `35-PT-010` and trip valve `35-HCV-012` | MOC / CR | Concurrent CR alters same filter MAOP while MOC is open |
| 5 | Plant Manager approves MOC **conditionally**: "Approved subject to witnessed FAT and PSSR walkdown" | Conditional Approval | System treats MOC as fully cleared for startup before hold points are met |
| 6 | Drafter updates P&ID and SIS Engineer updates trip logic | P&ID Rev + Logic | P&ID revision flags dependent calcs; unrevisioned citations missed in v1 |
| 7 | Vendor runs FAT on SIS logic solver; Owner + Third-Party Witness both sign test sheet | FAT Cert | Only one internal approver recorded; multi-party witness attestation unsupported |
| 8 | Field crew installs valve and transmitter; commissioning runs loop check | Loop Check | Installed valve serial differs from spec or tag misprinted (`012` vs `D12`) |
| 9 | PSSR team walks down installation and signs off the PSSR hold point | PSSR Sign-off | Startup authorized while PSSR hold point is still open |
| 10 | Plant Manager closes MOC; PSSR evidence linked; temporary bypasses removed | MOC Closure | Self-approval by requester attempted |

### WF-02: Structural / Civil — Load Cases, Code Edition Change & RFI to Field Change

| # | Actor & Action | Artifact | What Can Go Wrong |
|---|---|---|---|
| 1 | Geotech Engineer issues allowable soil bearing capacity and seismic site class | Geotech Report | Bare numbers lack units (`psf` vs `kPa`) |
| 2 | Structural EOR evaluates multi-load-case combinations (Dead, Live, Wind, Seismic) | Calc Book | Governing case shifts when wind load increases |
| 3 | Project adds a new annex governed by **ASCE 7-22** while original building stays on **ASCE 7-16** | Project Basis | Calc mixes ASCE 7-22 wind factors with ASCE 7-16 seismic factors on same building |
| 4 | EOR baselines IFC structural drawings for construction | IFC Baseline | Unauthorized post-baseline edit attempted |
| 5 | Contractor hits buried pipe during excavation, attaches site photo and files RFI | RFI + Photo | Large geotagged photo cannot be stored cleanly in `events.jsonl` |
| 6 | EOR reviews RFI and issues Field Change Directive revising footing depth and stirrup spacing | FCD / CR | Informal email answer updates field without updating structural calc |
| 7 | EOR places **Mandatory Hold Point**: "No concrete pour until Special Inspector verifies rebar" | Hold Point | Crew records pour event while hold point is still open |
| 8 | Special Inspector inspects rebar in field and co-signs inspection report with Contractor | Inspection Cert | Single-actor approval doesn't distinguish independent licensed witness |
| 9 | Concrete poured; cylinder break test results arrive 28 days later (backdated to pour date) | Break Test | Late 28-day test overwrites newer state or loses pour-date effective time |
| 10 | As-built footing dimensions recorded alongside design dimensions | As-Built | As-built overwrites design value in v1 |

### WF-03: Mechanical / Rotating Equipment — Vendor Datasheet Iterations & FAT/SAT vs Spec

| # | Actor & Action | Artifact | What Can Go Wrong |
|---|---|---|---|
| 1 | Engineer issues Inquiry Datasheet with rated flow, head, NPSHa, and efficiency floor | Datasheet Rev 0 | Units mixed (`gpm` vs `m³/h`, `ft` vs `m`) |
| 2 | Vendor submits Rev 1 Datasheet with a **7-point H-Q / NPSHr / efficiency curve** | Curve Table | Only single rated point fits scalar fields; runout & MCSF points uncheckable |
| 3 | Engineer returns Rev 1 **"Approved with Comments" (AWC)** with 6 numbered comments | Review Sheet | Vendor treats AWC as unconditional release without dispositioning all 6 comments |
| 4 | Vendor submits Rev 2 Certified Datasheet closing all 6 comments | Datasheet Rev 2 | Comment #4 quietly dropped; no completeness check verifies all 6 addressed |
| 5 | Shop prepares FAT test stand with flowmeter `FM-04` and pressure gauge `PG-12` | Cal Certs | `PG-12` calibration expired 14 days before FAT; test accepted anyway |
| 6 | Vendor runs 5-point FAT; measured head is 1.8% below rated (within API 610 ±3%) with ±1.5% gauge uncertainty | FAT Data | Near-limit measurement classified "pass" without uncertainty guard band |
| 7 | Owner Witness & Vendor QA co-sign FAT report with conditional punch item (seal flush piping) | FAT Cert | Multi-party witness attestation & conditional shipment hold not enforced |
| 8 | Pump ships and is installed; vendor substitutes mechanical seal model ("or equal") | Substitution CR | Substitution recorded without re-checking pressure/temperature requirements |
| 9 | Commissioning runs SAT; measured vibration and head compared to FAT baseline & design | SAT Report | No side-by-side comparison across `designed`, `fat_tested`, and `sat_measured` curves |
| 10 | SAT vibration exceeds alarm threshold; NCR opened | NCR / Issue | Existing issue & conflict tracking handles the flag once values are entered |

### WF-04: Electrical — Load List Growth to Transformer Resize & Protection Settings

| # | Actor & Action | Artifact | What Can Go Wrong |
|---|---|---|---|
| 1 | Electrical Engineer establishes load list summing 18 motors with continuous/intermittent diversity factors | Load List | Aggregate calc binds to 18 named IDs; adding motor #19 does **not** mark calc stale |
| 2 | Mechanical Lead adds a 150 kW booster pump entity and 40 kW heat-tracing entity | New Entities | Transformer sizing calc still reports `fresh` because new entities aren't in `depends_on` |
| 3 | Electrical re-runs load sum; demand reaches 860 kVA on a 1000 kVA transformer (>80% design margin) | Sizing Calc | Requirement violation flagged once calc runs |
| 4 | Electrical raises CR to resize transformer `TX-101` from 1000 kVA (Z=5.75%) to 1500 kVA (Z=6.0%) | CR | Multi-hop impact analysis finds downstream MCC bus |
| 5 | Protection Engineer re-runs short-circuit study in external solver (ETAP/SKM); fault current rises 42% | Study Output | External solver version, model file hash, and binary output aren't pinned |
| 6 | Protection Engineer updates relay pickup & time-dial settings (TCC curves) for 12 feeders | TCC Curves | Time-current curve is a multi-point function, not a scalar; coordination margin unchecked |
| 7 | Upstream breaker trip curve must stay strictly above downstream feeder curve across fault range | Coordination | Cross-entity curve/ordering invariant cannot be expressed |
| 8 | Field tech injects test current to verify relay settings; Witness signs test sheet | Injection Test | Calibration window of secondary-injection test set unchecked |
| 9 | Arc-flash incident energy labels updated and verified against PPE limits | Label Schedule | Old labels remain active unless tied to new study version |

### WF-05: Instrumentation & Control — Cause & Effect Matrix & Alarm Setpoints vs Process Data

| # | Actor & Action | Artifact | What Can Go Wrong |
|---|---|---|---|
| 1 | Process defines normal operating pressure, L/H alarms, LL/HH trips, PSV set pressure, and MAOP | Alarm Sheet | Units/pressure base confusion (`barg` vs `bara`) |
| 2 | I&C enforces monotonic hierarchy: `LL < L < Normal < H < HH < PSV <= MAOP` with min deadband | Hierarchy Rule | No cross-field ordering predicate; `HH` can be set above `PSV` silently |
| 3 | I&C builds Cause & Effect matrix mapping 40 initiators to 25 final elements (valves, trips) | C&E Matrix | Many-to-many truth table cannot be governed cleanly as structured data |
| 4 | Process raises normal operating pressure via CR; `H` alarm is now within 1 bar of normal | CR | Downstream `H`/`HH` margin check doesn't fire without cross-field predicate |
| 5 | A transmitter tag is renumbered (`35-PT-010` → `35-PT-010A`) | Tag Rename | C&E matrix rows referencing old tag break silently in v1 |
| 6 | DCS programmer exports PLC logic file and links it to approved C&E revision | PLC Binary | Binary export hash not pinned as external artifact |
| 7 | Commissioning runs end-to-end functional trip test (witnessed) | Trip Test | Witness signature + calibration of pressure calibrator unchecked |
| 8 | Operations puts `35-PT-010 HH` on a **24-hour temporary safety override/bypass** during maintenance | Override Log | Override expires after 24 h with no automated watchdog surfacing overdue bypass |
| 9 | Shift handover carries active override into next shift | Handover | Open override must remain visible across shift/phase handovers |

### WF-06: Commissioning, Punch Lists & System Turnover Packages

| # | Actor & Action | Artifact | What Can Go Wrong |
|---|---|---|---|
| 1 | Commissioning divides plant into subsystems and assigns entities to Subsystem SS-04 | System List | Entity membership across phases needs clean scoping |
| 2 | Construction runs 1.5× MAOP hydrotest; chart recorder PDF + calibrated gauge cert attached | Hydrotest Pack | Chart PDF not hash-pinned; gauge calibration expired; witness not co-signed |
| 3 | Walkdown team logs 45 punch items: 5 Cat A (safety/MC blocker), 12 Cat B (pre-startup), 28 Cat C | Punch List | Categories are plain labels; nothing stops MC certificate while Cat A is open |
| 4 | Contractor closes 5 Cat A items with photo evidence; QA reviewer tries to bulk-approve all 45 | Closure Batch | Reviewer rubber-stamps safety-critical Cat A closures in one blind bulk click |
| 5 | QA independently verifies each Cat A item individually | Verification | Separation of duties enforced for single approver |
| 6 | Construction & Operations sign Mechanical Completion (MC) gate certificate | MC Gate | Gate should auto-block if any Cat A item is open, while allowing Cat B/C |
| 7 | Commissioning clears 12 Cat B items and requests Ready-for-Startup (RFSU) | RFSU Gate | Gate must block if any Cat B item is open |
| 8 | Operations accepts handover with 28 Cat C items carrying a **30-day post-handover deadline** | Handover Reg | Cat C deadlines silently lapse after phase handover |
| 9 | Turnover dossier sealed as Operations baseline | Sealed Book | Phase-gate handover & sealed book planned in v2 |

### WF-07: As-Built & Red-Line Capture

| # | Actor & Action | Artifact | What Can Go Wrong |
|---|---|---|---|
| 1 | Field crew adds two 90° elbows and shifts pipe elevation +150 mm to clear a structural beam | Field Markup | Field deviation overwrites design value instead of coexisting |
| 2 | Field engineer uploads scanned red-line PDF and 3 geotagged photos | Red-Line Files | Binary artifacts cannot be hash-pinned or integrity-verified outside JSONL |
| 3 | Second crew red-lines a different nozzle on the same IFC sheet concurrently | Concurrent Red-Line | Two red-lines collide unless tracked as separate change items against same base rev |
| 4 | Hydraulic engineer recalculates pressure drop with two added elbows | Hydraulic Calc | Calc verifies new pressure drop still satisfies pump head requirement |
| 5 | Surveyor imports 25-point as-built coordinate CSV (with ±5 mm survey uncertainty) | Survey CSV | Multi-point coordinate table & survey uncertainty unsupported |
| 6 | Drafter produces As-Built Rev Z claiming all 14 field red-lines are incorporated | As-Built Rev Z | Red-line #9 was missed; no completeness check verifies all 14 red-lines have dispositions |
| 7 | EOR reviews and signs off As-Built Rev Z | Approval | Approver must differ from drafter; provenance refreshed |
| 8 | Document controller supersedes IFC Rev C with As-Built Rev Z | Doc Revision | Revision supersession and clause-level suspect tracking |
| 9 | As-built values become governing stage for Operations handover | Stage Switch | Coexisting stages with explicit `governing` pointer |

### WF-08: Laboratory / Experimental Science — Sample Chain-of-Custody, Calibration, Uncertainty & Replicates

| # | Actor & Action | Artifact | What Can Go Wrong |
|---|---|---|---|
| 1 | Field sampler collects sample `SMP-2026-041`, seals vial, records timestamp & storage temp | CoC Form | Custody transfer chain has a gap (missing receiver signature or broken seal) |
| 2 | Lab receives sample, verifies seal intact and holding time (≤ 48 h) not exceeded | Receipt Log | Sample analyzed after holding time expired with no automatic block/flag |
| 3 | Metrology calibrates GC-MS against NIST SRM; cert valid 90 days with $U = pm 0.4%$ ($k=2$) | Cal Cert | No validity window linking instrument ID to measurements taken in that window |
| 4 | Tech runs 6 replicate injections; raw readings stored | Replicate Set | Replicate array isn't a governed dataset; only a single scalar can be stored |
| 5 | Replicate #4 is $4.1sigma$ off (syringe bubble); PI excludes it via Grubbs' test + rationale | Exclusion Event | Excluding an outlier either deletes raw data or leaves no auditable statistical justification |
| 6 | Lab computes mean, Type A std uncertainty ($s/sqrt{n}$), Type B calibration uncertainty, and expanded $U$ ($k=2$) | Uncertainty Budget | GUM uncertainty propagation not modeled; confused with engineering tolerance |
| 7 | Result compared against regulatory limit (e.g., ≤ 50 ppm); value is $49.2 pm 1.1	ext{ ppm}$ | Compliance Check | ISO 14253-1 guard band: value is **indeterminate**, not a clean pass |
| 8 | Raw chromatogram binary (18 MB) archived alongside lab record | Chromatogram | Binary file cannot be hash-pinned and verified on read |
| 9 | Day-85 calibration check discovers instrument drifted $+1.2%$ since last good check (day 45) | Drift Report | **All measurements on that instrument between day 45 and day 85 must be retroactively flagged suspect** |
| 10 | Downstream calculations citing `SMP-2026-041` inherit suspect status | Lineage | Once sample value is flagged suspect, v1/v2 lineage propagates it downstream |

### WF-09: Simulation / CFD / FEA Model Runs — Reproducibility, Solver Provenance & Experimental Validation

| # | Actor & Action | Artifact | What Can Go Wrong |
|---|---|---|---|
| 1 | Analyst exports frozen CAD geometry (STEP) and records its SHA-256 | Geometry File | Large CAD binary has no standard external-artifact pointer in SoT |
| 2 | Analyst generates coarse (2M), medium (6M), and fine (18M) meshes | Mesh Binaries | 500 MB mesh files stored on NAS; silent overwrite goes undetected without hash check |
| 3 | Analyst configures OpenFOAM v2312 input deck pulling inlet pressure & temp from SoT | Input Deck | Input deck parameters drift from SoT values unless bound and hashed |
| 4 | HPC cluster runs solver; convergence log shows residuals $< 10^{-5}$ and mass imbalance $0.04%$ | Solver Run | Unconverged run (residuals $10^{-2}$) gets promoted as valid calc output |
| 5 | Mesh-independence check (GCI < 2%) compares coarse/medium/fine outputs | Mesh Study | Multi-run grid convergence table isn't linked as verification evidence |
| 6 | Analyst extracts scalar metrics (ΔP, peak wall shear) into SoT with numerical uncertainty | Extracted Metrics | Numerical discretization uncertainty not separated from design tolerance |
| 7 | Analyst validates CFD curve against experimental benchmark (e.g., NIST/NASA dataset) with error bars | Validation Report | Validation comparison (predicted vs experimental curve + error bars) unsupported |
| 8 | Upstream Process Engineer raises inlet pressure in SoT | Input Change | SoT flags simulation binding stale via existing input-set lineage |
| 9 | Reviewer audits reproducibility bundle (geometry + mesh + deck + solver container digest + seed) | Audit | No standard reproducibility manifest schema for external HPC solvers |

### WF-10: Materials & QA/QC — Mill Test Certificates (MTC), Non-Conformance Reports (NCR) & Deviations

| # | Actor & Action | Artifact | What Can Go Wrong |
|---|---|---|---|
| 1 | Materials Engineer sets spec: API 5L X65, Charpy ≥ 40 J at −20 °C, CE(IIW) ≤ 0.43 | Material Spec | Temperature-indexed test spec needs typed quantities |
| 2 | Mill ships 12 serialized pipe joints (`J-001`..`J-012`) all from Heat `#H-4821` with one MTC | MTC (EN 10204 3.1) | Lot-level properties must inherit to all 12 joints without duplicating 12 disconnected copies |
| 3 | Spec requires EN 10204 **3.2** (independent third-party witness) for offshore joints | Cert Type | System cannot distinguish 3.1 (vendor self-cert) from 3.2 (third-party co-signed) |
| 4 | Receiving inspector scans MTC PDF and verifies physical heat stamp on joints | Receiving Log | Scanned MTC PDF needs content-addressed artifact link |
| 5 | Check reveals Charpy average is 37 J (< 40 J) on Heat `#H-4821` | Failed Check | Requirement check catches violation once value is entered |
| 6 | Inspector opens NCR and **quarantines all 12 joints** in Heat `#H-4821` | Lot Quarantine | No atomic batch quarantine; individual joint `J-007` can still be issued to field |
| 7 | Materials Engineer runs fracture mechanics ECA supporting onshore low-stress use only | ECA Calc | Calc linked to disposition |
| 8 | Disposition authority grants **Use-As-Is concession for 8 onshore joints** and **Reject/Scrap for 4 offshore joints** | Scoped Disposition | Selective per-serial release with service restriction (`service == onshore`) not modeled |
| 9 | QA & Client co-sign NCR closure; 8 joints released, 4 joints marked retired/scrapped | NCR Closure | Multi-party disposition sign-off + entity retirement |

### WF-11: Regulatory Submissions & Permits with Conditions

| # | Actor & Action | Artifact | What Can Go Wrong |
|---|---|---|---|
| 1 | Permitting Lead freezes exact submission dossier (baseline + calcs + drawings) | Submission Baseline | Past recorded state reconstruction already works via baselines |
| 2 | Regulator issues formal Information Request (Q1–Q5) with 30-day statutory deadline | RFI | Statutory response deadline has no watchdog/overdue alert |
| 3 | Project responds with supplemental noise calc, creating a **new binding commitment** | Q&A Letter | Commitment stays buried in PDF letter instead of becoming a governed requirement |
| 4 | Regulator grants permit with **Condition 14 (pre-commencement noise plan)** | Pre-Gate Condition | Construction phase book opened while Condition 14 is undischarged |
| 5 | Regulator includes **Condition 22 (continuous vent CO₂ ≤ 100 ppm, reported quarterly)** | Recurring Condition | Recurring quarterly reporting schedule & continuous time-series summary unsupported |
| 6 | Project submits Noise Mitigation Plan and logs Regulator's written discharge notice | Discharge Notice | External regulator approval PDF needs hash-pinned artifact + gate release |
| 7 | Plant operates; Q1–Q4 monitoring summaries link to external historian time-series | Quarterly Reports | Time-series compliance rollup & overdue-report detection unsupported |
| 8 | Later design change alters stack height, invalidating supplemental noise calc from Step 3 | Design Change | Existing lineage flags the noise calc and linked commitment requirement |
| 9 | Annual audit reconstructs exact submission snapshot + every condition discharge | Audit Dossier | Immutable log + hash chain + baselines handle audit replay |

### WF-12: Operations & Maintenance Handover — Design Basis to Operating Envelope & Inspection Feedback

| # | Actor & Action | Artifact | What Can Go Wrong |
|---|---|---|---|
| 1 | Project seals EPC book and opens Operations book with formal handover register | Handover Register | Planned in v2 Pivot 6 |
| 2 | Integrity Engineer derives IOWs (Critical / Standard limits + max excursion duration) | IOW Table | Duration-bounded rules ("exceeds 350 °C for > 2 hours") cannot be expressed |
| 3 | Plant historian records 1 Hz temperature and pressure streams externally | Historian Stream | Raw time-series cannot live in JSONL; needs external pointer + excursion events |
| 4 | Temperature exceeds Standard IOW for 4 hours (below Critical) | Excursion Event | Excursion should append a governed event & trigger accelerated inspection |
| 5 | Year-3 UT inspection measures wall thickness at 8 CMLs; entered 10 days after field date | UT Survey | Backdated observation time planned in v2; multi-point CML series is non-scalar |
| 6 | Integrity Engineer computes corrosion rate across Year-0, Year-1, Year-3 UT points: **0.45 mm/yr** vs **0.15 mm/yr** design basis | Trend Calc | Rate-of-change calc over ordered time-series points not modeled |
| 7 | Remaining life drops below next turnaround; Fitness-for-Service (API 579) calc triggered | FFS Calc | Measurement invalidates design assumption |
| 8 | Integrity Engineer files **Design-Basis Challenge** from Operations book back to sealed FEED/EPC corrosion assumption | Cross-Book Feedback | Pivot 6 handover is one-way; no mechanism to flag/challenge a sealed book's assumption across the boundary |
| 9 | Engineering approves MOC to lower MAOP or add corrosion inhibitor | MOC / CR | Governed CR updates Operations governing values while keeping design stage intact |

### WF-13: Multi-Site / Multi-Company Data Exchange — Owner, EPC, Licensor & Vendor

| # | Actor & Action | Artifact | What Can Go Wrong |
|---|---|---|---|
| 1 | Owner initializes project library with separate books per company (Owner, Licensor, EPC, Vendor A, Vendor B) | Project Ledger | Planned in v2 Pivot 5 |
| 2 | Owner & EPC define battery-limit ICD (nozzle coords, pressure, temp, flow, flange class) | ICD | Interface values need explicit **provider** and **receiver** ownership |
| 3 | Licensor runs proprietary kinetic model in its confidential book | Licensor Book | Internal catalyst formula must never leak to EPC or Owner |
| 4 | Licensor publishes **interface-only snapshot** (outlet temp = 215 °C, pressure = 148.5 barg) with cryptographic proof | Interface Projection | Pivot 5 doesn't define how to export a verified public interface view without sharing the confidential book's log |
| 5 | Vendor A and Vendor B submit bids into separate vendor books | Bid Books | Cross-book isolation must guarantee Vendor A cannot read Vendor B's book via any MCP/CLI path |
| 6 | Licensor revises battery-limit outlet temp from 215 °C to **230 °C** and proposes ICD Rev 2 | ICD Change | Unilateral push overwrites EPC's interface before EPC evaluates downstream impact |
| 7 | EPC pulls ICD Rev 2 proposal; cross-book dependency flags downstream heat exchanger & pipe class suspect | Impact Check | Cross-book suspect propagation planned in Pivot 5 |
| 8 | Both Licensor (provider) and EPC (receiver) sign **bilateral ICD acceptance** | Bilateral Sign-off | No two-book / two-party acceptance protocol before interface change becomes governing |
| 9 | Owner audits end-to-end provenance without accessing Licensor's private kinetic equations | Cross-Org Audit | Needs verifiable interface-snapshot hash anchored in project ledger |

### Cross-Workflow Capability Gaps (S1–S16)

| ID | Plain-English Gap | Workflows | Severity |
|---|---|---|---|
| **S1** | **Measurement uncertainty vs engineering tolerance (GUM Type A/B propagation & guard-band decision rules)** | WF-03, WF-07, WF-08, WF-09 | **P0** |
| **S2** | **Instrument calibration validity windows & retroactive drift invalidation** | WF-03, WF-04, WF-05, WF-06, WF-08 | **P0** |
| **S3** | **Structured non-scalar data: curves, truth matrices, and replicate datasets with justified outlier exclusion** | WF-03, WF-04, WF-05, WF-07, WF-08, WF-09, WF-12 | **P1** |
| **S4** | **Time-series boundaries, duration-bounded IOW excursions & trend/rate-of-change triggers** | WF-11, WF-12 | **P1** |
| **S5** | **External large binary artifacts by content-addressed reference (CAD, meshes, scans, photos, MTC PDFs)** | WF-02, WF-04, WF-05, WF-06, WF-07, WF-08, WF-09, WF-10, WF-11 | **P0** |
| **S6** | **External simulation / solver reproducibility bundle (version/container, mesh, input deck, convergence, validation)** | WF-04, WF-09 | **P1** |
| **S7** | **Conditional approvals, execution hold points & gate blockers (PSSR, pour witness, Cat A punch, permit conditions)** | WF-01, WF-02, WF-03, WF-06, WF-08, WF-10, WF-11 | **P0** |
| **S8** | **Multi-party witness & third-party attestations, plus sequential Chain-of-Custody transfers** | WF-01, WF-02, WF-03, WF-04, WF-05, WF-06, WF-08, WF-10 | **P1** |
| **S9** | **Dynamic set-level aggregations (load lists) & cross-field ordering invariants (alarm hierarchies)** | WF-04, WF-05 | **P1** |
| **S10** | **Lot / batch / heat property inheritance & selective quarantine/disposition (MTCs, NCRs)** | WF-10 | **P1** |
| **S11** | **Bilateral Interface Control Documents (ICDs) & confidential cross-book interface projection** | WF-13 | **P1** |
| **S12** | **Bidirectional feedback across sealed phase-gate books (Operations findings challenging Design assumptions)** | WF-12 | **P1** |
| **S13** | **Coexisting multi-edition standards/codes per subsystem with calc-mixing guards** | WF-02 | **P2** |
| **S14** | **Recurring calendar compliance obligations & short-window temporary override watchdogs** | WF-05, WF-06, WF-11 | **P1** |
| **S15** | **Review fatigue: anti-rubber-stamp guards on high-risk bulk closures & red-line/comment completeness** | WF-03, WF-06, WF-07 | **P2** |
| **S16** | **Common-cause / independence checks across linked safety layers (LOPA / SIS)** | WF-01 | **P2** |

## 4. Real-World Multi-Agent Testbed Friction Observations (28 observed problems)

*Observed failures and friction points from multi-agent engineering test runs (implementation names stripped).*

- **F-01 (P0) — Multi-Entity Floor Requirement Deadlock Globally Write-Locks Single-Entity (system feature)**: When (internal field/event) (`layer: "policy"`, floor layer, targeting (internal field/event), (internal field/event), and (internal field/event) with `design_pressure_barg == 235`) existed while those 3 entities still held their legacy K29/K24 values (`182` / `200` barg), **every single-entity (system feature) failed across the entire store**:
- **F-02 (P0) — No Native Field-Level Provenance (`sourced` / `assumed` / `conflicted`) or Overwrite Guard**: Agent-SoT prior version attaches `provenance` only at the **event envelope** level (`role`, `actor`, `timestamp`, `rationale`, `evidence[]`). To represent real-world FEED documents where one entity mixes sourced KKD parameters, conflicting citations, and agent-assumed values (e.g. (internal field/event) has sourced `od_mm`, conflicted `length_km`, and assumed `roughness_mm: 0.045`), we had to invent a convention (`data._provenance.<field>`). A dry-run `simulate` adding `unflagged_ambient_temp_c: 10.0` to (internal field/event) *without* any `_provenance` entry returned `ok: true`. Likewise, prior version cannot prevent an agent from silently overwriting a `sourced` value without citing a `decision.*` record.
- **F-03 (P1) — a budgeted read view Silently Strips Nested `_provenance` Under Small Token Budgets**: At (CLI option), `context-pack pipeline_section.land_plat` returned `2,488 B` (~622 tokens) and **silently omitted `_provenance` from (internal field/event)** with no truncation flag on `subject_record`. At (CLI option), `_provenance` reappeared (`8,198 B`). An agent working strictly from a budget-constrained a budgeted read view sees `"design_pressure_barg": 182` as a plain unflagged fact and cannot tell it is `conflicted` or `assumed` without spending an extra `read` call.
- **F-04 (P1) — Requirement Predicates Cannot Express Cross-Entity Relational Invariants or Wildcard/Quantifier Rules**: Two of the five testbed requirements could not be expressed natively:
- **F-05 (P1) — Cold-Start the CLI Payload Is 61 KB (~15,000 Tokens)**: Running the CLI dumped **61,168 bytes** (2,102 lines) in one response, overflowing tool output caps and wasting context budget. Targeted the CLI was compact (~927 B), but (system feature)'s `next_reads` hint literally tells agents to run `python3 sot.py command options`!
- **F-06 (P2) — Inconsistent (CLI option) Flag Across Subcommands**: `command options`, `command options`, `command options`, `lease --json`, and `simulate --json` all accept (CLI option), whereas a budgeted read view and `read` reject (CLI option) with `rc=2` (`usage: sot.py ...`), causing 8 wasted CLI calls across Round 1 and Round 2.
- **F-07 (P2) — write-command help Omits (CLI option) Format ((system feature) Repeatable Flag)**: the CLI prints `[--evidence EVIDENCE]` with no help string, while `schemas/event.schema.json` shows `evidence` as an array of `{"kind": ..., "ref": ...}` objects. Passing a JSON array to (CLI option) failed all 43 initial seed attempts because the CLI splits on `:` ((system feature)).
- **F-08 (P2) — Single-Event (system feature) Rejects Bidirectional / Cyclic `refs`**: Strict write-time referential integrity on `refs` prevented creating mutually referencing entities (e.g., (internal field/event) <-> (internal field/event), or (internal field/event) <-> (internal field/event)) via sequential (system feature) calls. Seeding had to be refactored into a strict unidirectional DAG.
- **F-09 (P2) — (internal field/event) Uses a Different Payload Shape (`summary`/`affects`/`severity`) Than (internal field/event) (`title`/`data`/`refs`)**: `hse_controls` hit a `schema_validation_failed` error on its first (internal field/event) call because it used `data`/`refs` (the pattern for (internal field/event), (internal field/event), (internal field/event)) instead of `summary`/`affects`/`severity`.
- **F-10 (P1) — (system feature) Item Schema Is Undocumented and Unenforced, Causing Live Cross-Agent Format Drift**: `command options entity.revised` omits (system feature) entirely, and `command options propose` describes it only as a one-line comment. `command options-provenance` accepted both `sources: ["K05 p.9-10 (D-01)"]` (used by `process_capture`, `hse_controls`) and `sources: [{"document": "K23", "page": 22, "ref": "..."}]` (used by `pipeline_transport`), and mixed `competing[]` shapes (`string[]` vs `{value, source}[]`), all passing `command options` with 0 warnings. Multi-agent stores accumulate incompatible provenance shapes that break downstream parsers and renderers.
- **F-11 (P1) — (system feature) Lacks Event Attribution & Key Diffs, and Payloads Explode (~40 KB)**: `command options evt-0066` returned **40,595 bytes (1,446 lines)** for 18 events (and **38,402 bytes** for 26 events in Round 2) because it inlines the entire (system feature) map of every changed entity. At the same time, `changed_entities[]` omits `event_id`, `role`, `actor`, `rationale`, and which `data` keys/values actually changed — forcing N+1 the CLI calls to review teammates' changes (e.g., `hse_controls` reviewing `offshore_storage`'s BHP assumption).
- **F-12 (P1) — Legacy Key Deletion / Unset Semantics on (internal field/event) Are Undocumented**: (internal field/event) performs an RFC 7396 merge, leaving legacy prior version `_provenance` blobs inside `data` alongside prior version (system feature) (bloating a budgeted read view and (system feature)). Passing `{"_provenance": null}` deletes the key (`evt-0107`), but neither `command options entity.revised` nor write-command help documents null-tombstone deletion or an (CLI option) flag.
- **F-14 (P1) — a budgeted read view Still Silently Truncates (internal field/event) Keys Without a Truncation Flag**: `context-pack stream.s01_drax_out --role process_capture --json` returned 3,937 B (~985 tokens, well under the 2,000-token budget) and listed all 15 keys in `provenance_tags`, yet silently dropped the last 3 alphabetical keys from (internal field/event) (`temp_c`, `turndown_min_mass_flow_kgh`, `volumetric_flow_m3h`) with no `truncated: true` or `truncated_fields` indicator. (At (CLI option) on `barm_pumps_pu33001`, `truncated_fields` *was* emitted — so the bug is specific to the 12-key cap in summary/default mode.)
- **F-15 (P1) — (system feature) Breaks Validation Retroactively on Structural Keys & Untouched Legacy Entities**: Enabling (system feature) in (internal field/event) caused `command options` to fail with **113 errors across 34 entities** (mostly structural/metadata keys like `from_station`, `wr_id`, `severity`, `summary`, `description`, and 6 untouched prior version-seeded entities), even though `protect_sourced_fields: "require_decision_ref"` alone passed `command options` cleanly and both guards worked as intended in dry-run `simulate`.
- **F-16 (P2) — Inconsistent (CLI option) Support Across Read-Only Commands**: `command options --role <r>` and `command options <r>` exit `rc=2` (`unrecognized arguments: --role`), breaking role-scoped agents instructed to always pass (CLI option).
- **F-17 (P2) — No Dedicated (system feature) List/Filter Subcommand & Singular (system feature) Discovery Friction**: the CLI and the CLI both exit `rc=2`. Agents must parse (system feature) or (system feature) to list open issues, and `lease --list` is singular.
- **F-18 (P2) — `evidence[].kind` Enum Lacks `issue`**: Citing (CLI option) failed with `rc=2` (`schema_validation_failed`), forcing fallback to `entity:issue.<id>`.
- **F-19 (P2) — Stale (system feature) in Upgraded Stores & Redundant (CLI option) on Provenance-Only Revisions**: prior version-initialized stores keep stale `store/schemas/{entity,event}.schema.json` without (system feature), and `command options entity.revised` requires non-empty (CLI option) even when only attaching (CLI option).
- **F-20 (P1) — (system feature), (system feature), and a budgeted read view Do Not Surface Active Governance ((system feature), Baselines, Change Control)**: A cold-start agent spent 3 commands / 28,104 bytes on (system feature), (system feature), and `context-pack station.drax`. None of the three outputs mentioned (system feature), active discipline baselines ((internal field/event), (internal field/event)), `change_control: enforce`, or (system feature). The agent's first write predictably failed with `change_control_violation`.
- **F-21 (P1) — `command options` Emits Zero Warnings for Open (system feature) Integrity Items (Orphaned Partial CR Edits & Overlapping Approved CRs)**: Rejecting (internal field/event) after `evt-0174` left an orphaned value (`station.barm.ambient_design_min_c = -10`) in materialized state, and two conflicting approved CRs overlapped on (internal field/event). Both appeared in (system feature), yet `command options` reported **0 warnings** for either.
- **F-22 (P1) — `cr transition --to rejected` Gives No Warning When Rejecting a CR With Linked Implemented Events**: `cr transition cr.barm_partial_reject --to rejected` succeeded silently with no stderr/stdout warning about `evt-0174` already modifying (internal field/event).
- **F-23 (P1) — (system feature) Still Breaks `command options` on Untouched Legacy Entities**: Turning on `"on_write"` in an upgraded prior version store emitted 24 warnings (9 after exempting structural keys), causing `command options` to exit 1 even though every new write had valid provenance.
- **F-24 (P1) — Provenance Upgrade Chasm — Legacy Free-Text Document Citations Silently Miss (system feature)**: Revising (internal field/event) from `FEED-Rev0` to `FEED-Rev1` flagged 5 newly governed fields/requirements citing `{"document":"doc.k29","revision":"FEED-Rev0"}`, but flagged **0** of the ~20 legacy Cycle 1/2 K29 fields (`od_mm`, `wt_min_mm`, `maop_barg`) that cited free-text `"K29 p.24"`.
- **F-25 (P1) — Bare Numeric Fields Lack Units, Tolerances, and Operating Cases**: White Rose mixes `140 bar` (K39/K41/K43) vs `barg` ((internal field/event)), and pipe sizing encodes units only in field names (`selected_crossing_id_mm`). Requirement constraints compare bare floats with no unit conversion or dimensional validation.
- **F-26 (P1) — Single Field Cannot Hold Coexisting Lifecycle Stages (`designed` / `specified` / `purchased` / `as-built`)**: Tracking pre-D-19 designed ID (`562.0 mm`), illustrative post-D-19 specified ID (`552.0 mm`), and corrective X70 ID (`566.0 mm`) on (internal field/event) required ad-hoc parallel field names (`id_mm_pre_d19` vs `selected_id_d19_mm`) or overwriting the prior stage.
- **F-27 (P2) — (system feature) `kind` vs `origin` Overlapping Taxonomy Causes Write Rejections**: Passing `{"kind":"calculated"}` failed schema validation (`expected one of ['sourced','assumed','conflicted','derived']`), because `"calculated"` belongs in `origin`, not `kind`.
- **F-28 (P2) — Implemented CRs Stay `approved` Until Manually Closed, Causing False-Positive Overlap Warnings**: After (internal field/event) and (internal field/event) were implemented via `command options-request`, they stayed `approved` until manually transitioned to `closed`, causing (system feature) and (system feature) to flag false-positive overlaps with subsequent corrective CRs on the same fields.
- **F-29 (P2) — (system feature) Schema-Drift Error Omits (system feature) Hint & (internal field/event) Is Unenforced**: Pre-upgrade `command options` printed 8 enum-drift errors without mentioning the CLI; separately, `command options document` succeeded even when `"document"` was absent from (internal field/event).
