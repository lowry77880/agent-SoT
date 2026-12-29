# Hard-Science and Physical-Engineering Workflow Test Cases

> **Status:** 2026-12-29 catalog of **32 concrete test cases (`TC-01`–`TC-32`)** covering the 16 new workflow gaps (`S1`–`S16`) identified in [`docs/workflow-storyboards.md`](../workflow-storyboards.md) and tracked in [`docs/known-gaps.md`](../known-gaps.md).

## Plain-English Summary

Each test case below turns a real-world engineering or laboratory failure mode into a small, repeatable check that can run in a **scripted temporary copy of a store** (never mutating a live fixture). Where possible, setup data cites **real public engineering and metrology sources** (White Rose CCS public UK government releases, NIST metrology guides and statistical datasets, OSHA 29 CFR 1910.119, ASCE 7, and UK Planning Inspectorate DCO EN010048). Where a concrete numeric scenario is needed for isolation, values are explicitly labeled **`Synthetic`**.

### Test Case Counts by Priority

| Priority | Meaning | Count | Test Case IDs |
| --- | --- | ---: | --- |
| **P0** | Silent data corruption, invalid compliance pass, tampered binary, or bypassed safety/gate hold | **9** | `TC-01`, `TC-02`, `TC-03`, `TC-04`, `TC-09`, `TC-10`, `TC-13`, `TC-14`, `TC-17` |
| **P1** | High-frequency real-project failure across engineering, lab, simulation, QA, or multi-company work | **16** | `TC-05`, `TC-06`, `TC-07`, `TC-08`, `TC-11`, `TC-12`, `TC-15`, `TC-16`, `TC-18`, `TC-19`, `TC-20`, `TC-21`, `TC-22`, `TC-23`, `TC-27`, `TC-28` |
| **P2** | Subtle or specialized failure mode with partial manual workarounds today | **7** | `TC-24`, `TC-25`, `TC-26`, `TC-29`, `TC-30`, `TC-31`, `TC-32` |
| **Total** | | **32** | `TC-01`–`TC-32` |

### Execution Convention (Scripted Copied Store)

Every case assumes a fresh temporary directory (`mktemp -d`) initialized via `sot.py init` or copied from a clean fixture (`cp -r fixtures/... "$TMP/store"`). Commands are asserted on exit code, JSON output, `sot.py validate --strict`, and derived views (`view suspect`, `view requirements`, `view observations`).

---

## S1 — Measurement Uncertainty vs Engineering Tolerance

### TC-01: Guard-band decision rule rejects false "pass" near specification limit
- **Gap / Workflow:** `S1` · `WF-08` (Laboratory / Experimental Science)
- **Priority:** **P0**
- **Setup Data:** Public metrology basis: [NIST Technical Note 1297](https://www.nist.gov/pml/nist-technical-note-1297) and [BIPM JCGM GUM](https://www.bipm.org/en/committees/jc/jcgm/publications) (ISO 14253-1 guard-band rule). **Synthetic** sample `SMP-2026-041`: regulatory ceiling requirement `co2_impurity_ppm <= 50.0 ppm`; measured result `value = 49.2 ppm`, expanded uncertainty `U = 1.1 ppm` (`k = 2`, 95% confidence, interval `[48.1, 50.3] ppm`).
- **Steps:**
  1. Create requirement `req.impurity_max` (`<= 50.0 ppm`) with strict guard-band mode enabled.
  2. Record measurement on `SMP-2026-041` with `v: 49.2, unit: "ppm", uncertainty: {u_std: 0.55, k: 2, type: "combined"}`.
  3. Run requirement evaluation (`view requirements --json`).
  4. Record a second sample `SMP-2026-042` with `v: 47.0, unit: "ppm", uncertainty: {u_std: 0.55, k: 2}` (upper bound `48.1 <= 50.0`).
- **Expected Architecture Behavior:** `SMP-2026-041` is classified as **`indeterminate`** (not `pass`), because `49.2 + 1.1 = 50.3 > 50.0`. `SMP-2026-042` is classified as **`pass`**.
- **Pass Criteria:** `req.impurity_max` status for `SMP-2026-041` equals `"indeterminate"`; exit status flags non-clear compliance; `SMP-2026-042` equals `"pass"`.

### TC-02: GUM root-sum-square uncertainty propagation through a calculation
- **Gap / Workflow:** `S1` · `WF-08` (Lab) & `WF-03` (FAT Pump Efficiency)
- **Priority:** **P0**
- **Setup Data:** Public basis: [NIST TN 1297](https://www.nist.gov/pml/nist-technical-note-1297) Law of Propagation of Uncertainty. **Synthetic** hydraulic power calc `P_h = rho * g * Q * H` with `Q = 100.0 m³/h` (`u_std = 0.8 m³/h`), `H = 50.0 m` (`u_std = 0.4 m`), `rho = 1000 kg/m³` (exact), `g = 9.80665 m/s²` (exact).
- **Steps:**
  1. Register inputs `Q` and `H` with standard uncertainties `u_std`.
  2. Run `P_h` calculation binding.
  3. Inspect output quantity and uncertainty metadata.
- **Expected Architecture Behavior:** Engine computes nominal `P_h = 13.620 kW` and propagates relative standard uncertainty `sqrt((0.8/100)^2 + (0.4/50)^2) = 1.131%` → `u_std ≈ 0.154 kW` (`U(k=2) ≈ 0.308 kW`), storing it separately from any engineering tolerance `tol`.
- **Pass Criteria:** Output carries `uncertainty.u_std` within `±0.005 kW` of `0.154 kW`; `tol` remains unset unless explicitly specified.

---

## S2 — Calibration Validity Windows & Retroactive Drift Invalidation

### TC-03: Expired calibration certificate blocks or flags new measurement at write time
- **Gap / Workflow:** `S2` · `WF-03` (FAT) & `WF-08` (Lab)
- **Priority:** **P0**
- **Setup Data:** Public basis: [NIST Standard Reference Materials](https://www.nist.gov/srm). **Synthetic** pressure gauge `inst.pg_12` with calibration cert `cal.pg_12_2026` valid `2026-01-01` to `2026-04-01`. FAT measurement observed at `2026-04-15`.
- **Steps:**
  1. Record instrument `inst.pg_12` and calibration cert `cal.pg_12_2026` (`valid_from: 2026-01-01`, `valid_to: 2026-04-01`).
  2. Attempt to record a FAT pressure measurement referencing `measured_by: "inst.pg_12"` with `observed_at: "2026-04-15T10:00:00Z"`.
  3. Run `validate --strict` and check write response.
- **Expected Architecture Behavior:** In a governed store, the write is rejected (or accepted only with explicit `expired_calibration` flag and automatic suspect entry, never silently trusted as verified).
- **Pass Criteria:** Governed write fails with actionable error naming `cal.pg_12_2026` expiry date `2026-04-01`; no clean `verified` status is granted.

### TC-04: Out-of-tolerance drift discovery retroactively flags only the affected time window
- **Gap / Workflow:** `S2` · `WF-08` (Laboratory / Experimental Science)
- **Priority:** **P0**
- **Setup Data:** **Synthetic** GC-MS `inst.gcms_01`: calibrated Day 0 (`2026-01-01`), passed interim check Day 45 (`2026-02-15`), failed check Day 85 (`2026-03-27`, drift `+1.2%`). Three samples measured on `inst.gcms_01`: `SMP-A` on Day 20, `SMP-B` on Day 60, `SMP-C` on Day 80.
- **Steps:**
  1. Record calibration (Day 0), interim pass check (Day 45), and three sample measurements (`SMP-A` Day 20, `SMP-B` Day 60, `SMP-C` Day 80) plus a downstream calc reading `SMP-B`.
  2. Record calibration failure event on Day 85 declaring `out_of_tolerance_since: "2026-02-15"` (last known good check).
  3. Run `view suspect --json`.
- **Expected Architecture Behavior:** `SMP-B` (Day 60), `SMP-C` (Day 80), and the downstream calc on `SMP-B` are automatically flagged suspect with reason `calibration_drift`. `SMP-A` (Day 20, before last good check) remains clean.
- **Pass Criteria:** `view suspect` contains `SMP-B`, `SMP-C`, and downstream calc; `SMP-A` is NOT in `view suspect`.

---

## S3 — Structured Non-Scalar Data (Curves, Matrices, Replicates)

### TC-05: Multi-point pump H-Q curve validated across all operating points
- **Gap / Workflow:** `S3` · `WF-03` (Mechanical / Rotating Equipment)
- **Priority:** **P1**
- **Setup Data:** **Synthetic** API 610 centrifugal pump `equip.p_101` with 5-point vendor curve `[(Q m³/h, H m, NPSHr m)]: [(0, 62, 1.8), (40, 60, 2.1), (80, 54, 2.9), (100, 48, 3.8), (120, 38, 5.6)]`. Process requirement: `NPSHr <= 4.5 m` across entire operating envelope `Q in [40, 120] m³/h`.
- **Steps:**
  1. Store the 5-point performance curve as a structured series quantity on `equip.p_101` with column units.
  2. Attach envelope requirement `NPSHr <= 4.5 m` over `Q in [40, 120]`.
  3. Evaluate requirements.
- **Expected Architecture Behavior:** Requirement check evaluates every point in `[40, 120]`, catches the runout point `(120 m³/h, NPSHr = 5.6 m > 4.5 m)`, and reports the failing curve index/point rather than checking only the rated point `(100, 3.8)`.
- **Pass Criteria:** Evaluation status is `fail`, pinpointing point `Q = 120 m³/h` (`5.6 m > 4.5 m`).

### TC-06: Replicate lab series preserves raw outlier while excluding it from derived mean with rationale
- **Gap / Workflow:** `S3` · `WF-08` (Laboratory / Experimental Science)
- **Priority:** **P1**
- **Setup Data:** Public statistical method: [NIST Engineering Statistics Handbook — Grubbs' Test for Outliers](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35h1.htm) (using NIST's classic 8-point dataset: `199.31, 199.53, 200.19, 200.82, 201.92, 201.95, 202.18, 245.57`).
- **Steps:**
  1. Record all 8 raw replicates on `sample.nist_01` as an immutable series.
  2. Attempt to exclude index 7 (`245.57`) *without* a rationale or test reference → verify rejection.
  3. Record exclusion event for index 7 citing `method: "grubbs_two_sided_alpha_0.05"` and rationale `"G = 2.468 > critical 2.126; syringe bubble"`.
  4. Query both raw series and active derived statistics.
- **Expected Architecture Behavior:** Raw datum `245.57` remains intact in history and raw view; derived mean reflects the 7 retained points (`200.843`); exclusion is auditable and reversible.
- **Pass Criteria:** Unjustified exclusion rejected; justified exclusion yields active mean `200.843 ± 0.001` while `raw_count == 8` and `excluded_count == 1`.

---

## S4 — Time-Series Boundaries, Excursions & Trend Calculations

### TC-07: Duration-bounded IOW excursion triggers governed event without storing raw 1 Hz stream
- **Gap / Workflow:** `S4` · `WF-12` (Operations & Maintenance Handover)
- **Priority:** **P1**
- **Setup Data:** **Synthetic** API RP 584 Standard IOW on `vessel.v_201`: `temp_c <= 350 °C` with max allowed excursion duration `2.0 h`. External historian pointer `uri: "file:///tmp/hist_v201.csv"` (1 Hz CSV with a 4-hour excursion at `362 °C`, SHA-256 pinned).
- **Steps:**
  1. Register IOW rule (`limit: 350 °C`, `max_duration: 2.0 h`) and external historian series reference.
  2. Ingest a governed `excursion.detected` summary event (`start`, `end`, `peak: 362 °C`, `duration: 4.0 h`, `source_sha256`).
  3. Run `view observations --json` and check `events.jsonl` byte size.
- **Expected Architecture Behavior:** Store flags an active IOW breach requiring inspection follow-up, pins the exact external time-series slice hash, and keeps `events.jsonl` compact (no raw 14,400-row stream embedded).
- **Pass Criteria:** IOW breach appears in derived views; `events.jsonl` grows by `< 2 KB`; external slice hash verifies cleanly.

### TC-08: Corrosion-rate trend calculation across ordered UT inspections flags remaining-life breach
- **Gap / Workflow:** `S4` · `WF-12` (Operations & Maintenance Handover)
- **Priority:** **P1**
- **Setup Data:** **Synthetic** CML `cml.pipe_01_a` (nominal wall `12.0 mm`, minimum required `9.0 mm`, design corrosion rate `0.15 mm/yr`). Timed UT readings: `(2023-01-01, 12.0 mm)`, `(2024-01-01, 11.6 mm)`, `(2026-01-01, 10.65 mm)` (actual rate `0.45 mm/yr`). Next turnaround: `2030-01-01` (4 years away; remaining life `(10.65 - 9.0)/0.45 = 3.67 yr < 4.0 yr`).
- **Steps:**
  1. Append the three timed UT observations with `observed_at` timestamps.
  2. Execute remaining-life trend calc over the ordered series.
  3. Evaluate requirement `remaining_life_yr >= 4.0 yr`.
- **Expected Architecture Behavior:** Trend calc computes `0.45 mm/yr`, flags conflict against design basis `0.15 mm/yr`, and fails the remaining-life requirement.
- **Pass Criteria:** Calculated corrosion rate `0.45 ± 0.01 mm/yr`; remaining life `3.67 ± 0.05 yr`; requirement status `fail`.

---

## S5 — External Large Binary Artifacts by Content-Addressed Reference

### TC-09: Content-addressed reference to public White Rose K31 PDF detects silent file tampering
- **Gap / Workflow:** `S5` · `WF-02`, `WF-07`, `WF-10` (All binary-heavy workflows)
- **Priority:** **P0**
- **Setup Data:** Real public source: [White Rose K31 Transport & Storage P&IDs](https://assets.publishing.service.gov.uk/media/5a758a57e5274a545822c4d8/K31_Transport__Storage_-_Piping_and_Instrumentation_Diagrams.pdf) (32.2 MB; local sheet `/workspace/white-rose-pid/K31_p23_GD110-0001.pdf`, SHA-256 `c6587f5f0649bb106f578481c86773be6b7e9594eb38d9c172028f6dfee67f26`).
- **Steps:**
  1. Copy `K31_p23_GD110-0001.pdf` into temp artifact directory and register `artifact_ref` with its SHA-256, byte count, and MIME type on `doc.k31_p23`.
  2. Run `validate --strict --verify-artifacts` → confirm pass.
  3. Flip 1 byte in the copied PDF (simulating silent NAS overwrite or corruption).
  4. Re-run `validate --strict --verify-artifacts`.
- **Expected Architecture Behavior:** Step 2 passes; Step 4 fails loudly with `artifact_hash_mismatch` naming `doc.k31_p23`, expected SHA-256, and actual SHA-256.
- **Pass Criteria:** Step 2 exit code `0`; Step 4 non-zero exit code with exact mismatch report; `events.jsonl` contains only the ~200-byte reference, not the 297 KB PDF.

### TC-10: Missing external binary artifact fails strict verification while preserving offline log replay
- **Gap / Workflow:** `S5` · `WF-09` (Simulation) & `WF-07` (As-Built)
- **Priority:** **P0**
- **Setup Data:** **Synthetic** 1 MB dummy mesh file `mesh_fine.bin` referenced by `calc.cfd_run_03`.
- **Steps:**
  1. Register `artifact_ref` for `mesh_fine.bin` and link it to `calc.cfd_run_03`.
  2. Delete `mesh_fine.bin` from the external artifact directory.
  3. Run `validate --strict` (metadata-only) and `validate --strict --verify-artifacts`.
- **Expected Architecture Behavior:** Core log hash-chain replay still works offline (emitting an `artifact_unverified` warning), while `--verify-artifacts` fails with `artifact_missing`.
- **Pass Criteria:** Offline replay succeeds with warning; `--verify-artifacts` returns non-zero exit code listing `mesh_fine.bin`.

---

## S6 — Simulation / External Solver Reproducibility Bundle

### TC-11: Unconverged CFD/FEA run is refused promotion to governing calculation output
- **Gap / Workflow:** `S6` · `WF-09` (Simulation / CFD / FEA)
- **Priority:** **P1**
- **Setup Data:** Public numerical benchmark reference: [NIST Statistical Reference Datasets (StRD)](https://www.itl.nist.gov/div898/strd/). **Synthetic** OpenFOAM v2312 run manifest: required `max_residual <= 1e-5` and `mass_imbalance_pct <= 0.1%`; Run A reports `max_residual = 3.2e-3` (unconverged); Run B reports `max_residual = 4.1e-6`, `mass_imbalance_pct = 0.03%`.
- **Steps:**
  1. Attempt to record Run A as a `verified` governing calc result for `line.header_01.delta_p`.
  2. Record Run B with full reproducibility manifest (`solver_digest`, `geometry_sha256`, `mesh_sha256`, `deck_sha256`, convergence metrics).
- **Expected Architecture Behavior:** Run A is rejected (or blocked from promoting to governing/verified) because `max_residual > 1e-5`. Run B succeeds and pins all four hashes.
- **Pass Criteria:** Run A fails promotion gate with `convergence_threshold_failed`; Run B passes and `lineage` lists solver digest + mesh/deck hashes.

### TC-12: Changing solver container version or mesh hash flags simulation output stale
- **Gap / Workflow:** `S6` · `WF-09` (Simulation / CFD / FEA)
- **Priority:** **P1**
- **Setup Data:** **Synthetic** solver upgrade from `openfoam:v2312@sha256:aaa...` to `openfoam:v2406@sha256:bbb...` (or mesh update from `mesh_6M` to `mesh_18M`) on an existing approved simulation binding.
- **Steps:**
  1. Pin Run B from `TC-11` against declared project solver `openfoam:v2312`.
  2. Update project's declared current solver to `openfoam:v2406` (a known turbulence-model bugfix release).
  3. Run `view suspect --json` and `view calcs --json`.
- **Expected Architecture Behavior:** Run B is flagged `stale_solver_version` (distinct from `stale_inputs`) so reviewers know to re-run or explicitly waive re-execution.
- **Pass Criteria:** `view calcs` reports `stale_solver_version` on Run B; original Run B provenance remains immutable.

---

## S7 — Conditional Approvals, Hold Points & Gate Blockers

### TC-13: MOC with open PSSR hold point blocks plant startup gate
- **Gap / Workflow:** `S7` · `WF-01` (Process Plant MOC / HAZOP)
- **Priority:** **P0**
- **Setup Data:** Public regulatory basis: [OSHA 29 CFR 1910.119(i) Pre-Startup Safety Review](https://www.law.cornell.edu/cfr/text/29/1910.119). Real White Rose tags from [K31 p.49](https://assets.publishing.service.gov.uk/media/5a758a57e5274a545822c4d8/K31_Transport__Storage_-_Piping_and_Instrumentation_Diagrams.pdf#page=49) (`03-FL-2001A/B`, `35-HCV-012`). **Synthetic** MOC `cr.moc_014` approved conditionally with `hold_points: [{id: "hp.pssr_014", gate: "startup", status: "open"}]`.
- **Steps:**
  1. Approve `cr.moc_014` with open hold point `hp.pssr_014` blocking `gate: "startup"`.
  2. Attempt to record `gate.cleared` for `startup` while `hp.pssr_014` is open.
  3. Have an independent actor (not MOC requester) sign off `hp.pssr_014` with PSSR checklist artifact hash.
  4. Retry `gate.cleared` for `startup`.
- **Expected Architecture Behavior:** Step 2 is hard-blocked naming `hp.pssr_014`. Step 4 succeeds after independent hold-point clearance.
- **Pass Criteria:** Step 2 returns non-zero exit code with `open_hold_point: hp.pssr_014`; Step 4 succeeds; `validate --strict` passes.

### TC-14: Cat A punch item blocks Mechanical Completion while Cat B/C items allow MC and block only their own gates
- **Gap / Workflow:** `S7` · `WF-06` (Commissioning & Punch Lists) & `WF-11` (Permit Pre-Commencement)
- **Priority:** **P0**
- **Setup Data:** **Synthetic** Subsystem `SS-04` with 1 Cat A punch item (`punch.a1`, blocks `mechanical_completion`), 1 Cat B item (`punch.b1`, blocks `ready_for_startup`), and 1 Cat C item (`punch.c1`, due 30 days post-handover).
- **Steps:**
  1. Attempt to seal `mechanical_completion` gate → verify blocked by `punch.a1`.
  2. Close `punch.a1` with independent QA verification; retry `mechanical_completion` → verify succeeds even though `punch.b1` and `punch.c1` are open.
  3. Attempt to seal `ready_for_startup` while `punch.b1` is open → verify blocked by `punch.b1`.
- **Expected Architecture Behavior:** Gate evaluation filters hold points by target gate scope: Cat A blocks MC, Cat B blocks RFSU, Cat C carries forward into the handover register without blocking MC or RFSU.
- **Pass Criteria:** Step 1 blocked (`punch.a1`); Step 2 passes; Step 3 blocked (`punch.b1`).

---

## S8 — Multi-Party Witness Attestations & Chain-of-Custody

### TC-15: EN 10204 3.2 / FAT witness check requires distinct multi-party attestations
- **Gap / Workflow:** `S8` · `WF-03` (FAT) & `WF-10` (Materials EN 10204 3.2)
- **Priority:** **P1**
- **Setup Data:** **Synthetic** offshore pipe spec requiring `attestation_policy: {required_roles: ["vendor_qa", "owner_inspector", "third_party_witness"], distinct_actors: true}`.
- **Steps:**
  1. Record MTC / FAT event signed only by `vendor_qa` (equivalent to EN 10204 3.1).
  2. Attempt to mark equipment `released_for_shipment` → verify blocked.
  3. Add `owner_inspector` attestation, then attempt to reuse `owner_inspector` actor ID as `third_party_witness` → verify blocked.
  4. Add distinct `third_party_witness` actor attestation; retry release.
- **Expected Architecture Behavior:** Release stays blocked until all three required roles are attested by three distinct actor IDs.
- **Pass Criteria:** Steps 2 and 3 fail with missing/duplicate witness role errors; Step 4 succeeds.

### TC-16: Laboratory sample Chain-of-Custody rejects skipped custodian handoff
- **Gap / Workflow:** `S8` · `WF-08` (Laboratory / Experimental Science)
- **Priority:** **P1**
- **Setup Data:** **Synthetic** sample `SMP-2026-041` collected by `actor.field_sam`, transferred to `actor.courier_jo`, then to `actor.lab_pat`.
- **Steps:**
  1. Record collection by `actor.field_sam` (`custodian = actor.field_sam`, `seal_id = S-991`).
  2. Attempt to record lab receipt directly from `actor.courier_jo` without a prior transfer from `actor.field_sam` → `actor.courier_jo`.
  3. Record proper dual-signed transfer `field_sam → courier_jo` and then `courier_jo → lab_pat`.
- **Expected Architecture Behavior:** Step 2 fails with `custody_chain_break` because current custodian is `actor.field_sam`, not `actor.courier_jo`. Step 3 succeeds with continuous unbroken custody log.
- **Pass Criteria:** Step 2 rejected; Step 3 passes; custody timeline has zero gaps.

---

## S9 — Dynamic Set-Level Aggregations & Cross-Field Ordering Invariants

### TC-17: Adding a new motor entity automatically marks aggregate transformer-sizing calc stale
- **Gap / Workflow:** `S9` · `WF-04` (Electrical Load List)
- **Priority:** **P0**
- **Setup Data:** **Synthetic** electrical bus `bus.mcc_01` fed by `tx.101` (`1000 kVA`, max utilization `80%`). Initial 4 motors totaling `720 kVA`. Calc `calc.load_sum` declares a **set-query binding** `{kind: "motor", where: {bus_id: "bus.mcc_01", status: "active"}, field: "load_kva"}`.
- **Steps:**
  1. Run `calc.load_sum` → `720 kVA` (`72%` utilization, `pass`, `fresh`).
  2. Add a brand-new entity `motor.p_105` (`bus_id: "bus.mcc_01"`, `load_kva: 150`). Do **not** touch `calc.load_sum`.
  3. Query `view calcs --json` and `view requirements --json`.
- **Expected Architecture Behavior:** Adding `motor.p_105` matches the set-query predicate of `calc.load_sum`, immediately marking `calc.load_sum` **`stale_set_membership`** and preventing `req.tx_margin` from reporting a false `pass`.
- **Pass Criteria:** `calc.load_sum` freshness equals `stale_set_membership` immediately after Step 2; re-running yields `870 kVA` (`87% > 80%`, `fail`).

### TC-18: Cross-field alarm hierarchy invariant blocks setpoint inversion
- **Gap / Workflow:** `S9` · `WF-05` (Instrumentation & Control)
- **Priority:** **P1**
- **Setup Data:** Real White Rose offshore filter pressure context (235 barg design from D-19; [K31 p.49](https://assets.publishing.service.gov.uk/media/5a758a57e5274a545822c4d8/K31_Transport__Storage_-_Piping_and_Instrumentation_Diagrams.pdf#page=49)). **Synthetic** setpoints on `loop.35_pt_010`: `normal = 200 barg`, `H = 215 barg`, `HH = 225 barg`, `PSV = 232 barg`, `MAOP = 235 barg`, with cross-field invariant `normal + 5 <= H < HH <= PSV - 5 <= MAOP`.
- **Steps:**
  1. Validate baseline setpoints → `pass`.
  2. Propose CR raising `normal` to `212 barg` without moving `H` (`215 - 212 = 3 < 5 bar` deadband).
  3. Propose CR setting `HH = 233 barg` (`> PSV - 5 = 227 barg`).
- **Expected Architecture Behavior:** Both Step 2 and Step 3 fail the cross-field ordering predicate and report the exact violated inequality.
- **Pass Criteria:** Both invalid setpoint writes fail pre-commit or requirement checks with explicit pair names (`normal` vs `H`, `HH` vs `PSV`).

---

## S10 — Lot / Batch / Heat Traceability & Selective Quarantine

### TC-19: Lot quarantine on Heat #H-4821 blocks field issue of every child serialized pipe joint
- **Gap / Workflow:** `S10` · `WF-10` (Materials & QA/QC)
- **Priority:** **P1**
- **Setup Data:** **Synthetic** Heat `lot.h_4821` (API 5L X65, Charpy `37 J < 40 J`) linked via `member_of` to 12 serialized joints `joint.j_001`..`joint.j_012`.
- **Steps:**
  1. Link all 12 joints to `lot.h_4821` so they inherit MTC chemical/mechanical properties.
  2. Open `ncr.042` quarantining `lot.h_4821` (`status: "quarantined"`).
  3. Attempt to transition `joint.j_007` to `stage: "installed"`.
- **Expected Architecture Behavior:** Inherited lot quarantine blocks `joint.j_007` installation even though no individual quarantine event was written directly to `joint.j_007`.
- **Pass Criteria:** Step 3 fails with `inherited_lot_quarantine: lot.h_4821 (ncr.042)`.

### TC-20: Scoped NCR disposition releases 8 joints for onshore use while keeping 4 offshore joints blocked
- **Gap / Workflow:** `S10` · `WF-10` (Materials & QA/QC)
- **Priority:** **P1**
- **Setup Data:** Continuation of `TC-19`: `joint.j_001`..`joint.j_008` assigned `service: "onshore"`; `joint.j_009`..`joint.j_012` assigned `service: "offshore"`.
- **Steps:**
  1. Record multi-party approved disposition on `ncr.042`: `use_as_is` scoped to `joint.j_001..j_008` with condition `service == "onshore"`; `scrap` for `joint.j_009..j_012`.
  2. Attempt to install `joint.j_003` in `onshore` → verify succeeds.
  3. Attempt to install `joint.j_003` in `offshore` → verify blocked by service condition.
  4. Attempt to install `joint.j_010` anywhere → verify blocked (`retired/scrapped`).
- **Expected Architecture Behavior:** Selective disposition lifts quarantine only for authorized serials under their permitted service condition.
- **Pass Criteria:** Step 2 passes; Steps 3 and 4 fail with exact disposition/service-condition reasons.

---

## S11 — Bilateral ICDs & Confidential Cross-Book Interface Projection

### TC-21: Confidential licensor book exports verifiable interface snapshot without leaking internal entities
- **Gap / Workflow:** `S11` · `WF-13` (Multi-Company Data Exchange)
- **Priority:** **P1**
- **Setup Data:** **Synthetic** 2-book library: `book.licensor` (contains private `catalyst.kinetics_a` + public battery-limit `icd.nozzle_out: {temp: 215 °C, pressure: 148.5 barg}`) and `book.epc`.
- **Steps:**
  1. Export a signed `interface_snapshot` from `book.licensor` scoped to `export_group: "battery_limit_a"`.
  2. Inspect exported bundle bytes and import it into `book.epc`.
  3. Verify the snapshot's cryptographic proof against the project ledger anchor.
- **Expected Architecture Behavior:** Exported bundle contains zero mentions of `catalyst.kinetics_a` or private rationale text, yet `book.epc` cryptographically verifies that `icd.nozzle_out` came from an authentic signed state of `book.licensor`.
- **Pass Criteria:** `grep "kinetics_a"` on exported bundle returns 0 matches; `validate --strict` in `book.epc` verifies the ledger anchor hash.

### TC-22: Unilateral ICD revision stays "proposed" until both provider and receiver books accept
- **Gap / Workflow:** `S11` · `WF-13` (Multi-Company Data Exchange)
- **Priority:** **P1**
- **Setup Data:** Continuation of `TC-21`: `book.licensor` proposes raising `icd.nozzle_out.temp` from `215 °C` to `230 °C`.
- **Steps:**
  1. `book.licensor` publishes `icd.rev2` proposal (`230 °C`).
  2. Check governing `icd.nozzle_out.temp` in `book.epc` before EPC signs off.
  3. Verify downstream heat exchanger calc in `book.epc` is flagged with an incoming-interface notice.
  4. `book.epc` records bilateral acceptance; re-check governing value.
- **Expected Architecture Behavior:** Before Step 4, governing value remains `215 °C` while `230 °C` sits in `pending_bilateral_acceptance`. After Step 4, `230 °C` becomes governing in both books and triggers normal downstream suspect flags.
- **Pass Criteria:** Governing value is `215 °C` after Step 1 and `230 °C` after Step 4; both books record matching bilateral acceptance event IDs.

---

## S12 — Bidirectional Feedback Across Sealed Phase-Gate Books

### TC-23: Operations book challenges a sealed FEED assumption without mutating the sealed book
- **Gap / Workflow:** `S12` · `WF-12` (Operations & Maintenance Handover)
- **Priority:** **P1**
- **Setup Data:** **Synthetic** sealed `book.feed` (`head_hash = H_FEED`, containing `assumption.corrosion_rate = 0.15 mm/yr`) and active `book.ops` opened via Pivot 6 handover.
- **Steps:**
  1. Record Year-3 UT finding (`0.45 mm/yr`) in `book.ops`.
  2. Append a `feedback.challenge` event in `book.ops` referencing `book.feed#assumption.corrosion_rate` with measured evidence.
  3. Verify `book.feed`'s `events.jsonl` SHA-256 is byte-for-byte unchanged, and run `view observations --across-books`.
- **Expected Architecture Behavior:** `book.feed` remains 100% immutable; project-level `view observations` surfaces the active cross-book challenge linking Operations measurement to the FEED assumption and any sister plants/future phases inheriting `book.feed`.
- **Pass Criteria:** `book.feed` hash unchanged; cross-book observation lists `assumption.corrosion_rate` as `challenged_by: book.ops`.

### TC-24: New phase book opened from a challenged sealed book inherits the open challenge in its handover register
- **Gap / Workflow:** `S12` · `WF-12` (Operations → Brownfield Revamp)
- **Priority:** **P2**
- **Setup Data:** Continuation of `TC-23`: a brownfield expansion opens `book.revamp` referencing `book.feed`.
- **Steps:**
  1. Open `book.revamp` from `book.feed` via the project ledger.
  2. Inspect `book.revamp`'s generated handover register.
- **Expected Architecture Behavior:** Handover register automatically includes the open `feedback.challenge` from `book.ops` so the revamp team does not blindly reuse the disproven `0.15 mm/yr` assumption.
- **Pass Criteria:** `book.revamp` handover register lists the `0.45 mm/yr` challenge as an open item requiring disposition.

---

## S13 — Coexisting Multi-Edition Standards per Subsystem

### TC-25: Calculation refuses to mix ASCE 7-16 and ASCE 7-22 factors on the same structure
- **Gap / Workflow:** `S13` · `WF-02` (Structural / Civil)
- **Priority:** **P2**
- **Setup Data:** Public standard reference: [ASCE 7](https://www.asce.org/publications-and-news/asce-7). **Synthetic** project with `subsystem.main_bldg` (`adopted_edition: "ASCE 7-16"`) and `subsystem.annex` (`adopted_edition: "ASCE 7-22"`).
- **Steps:**
  1. Bind structural wind calc on `subsystem.main_bldg` referencing an `ASCE 7-22` wind-pressure table entity.
  2. Run `validate --strict` and calc evaluation.
- **Expected Architecture Behavior:** Pre-commit or calc binding check fails with `standard_edition_mismatch` (`subsystem.main_bldg` adopts `ASCE 7-16`, input cites `ASCE 7-22`).
- **Pass Criteria:** Non-zero exit code naming both editions; `subsystem.annex` binding to `ASCE 7-22` passes cleanly.

### TC-26: Publishing a new standard edition flags only subsystems configured to track latest, not pinned baselines
- **Gap / Workflow:** `S13` · `WF-02` (Structural / Civil)
- **Priority:** **P2**
- **Setup Data:** Same two-subsystem store as `TC-25`, plus `doc.asce_7` revised from `2016` → `2022`.
- **Steps:**
  1. Append new edition `2022` to `doc.asce_7` while `subsystem.main_bldg` remains pinned to `2016`.
  2. Run `view suspect --json`.
- **Expected Architecture Behavior:** `subsystem.main_bldg` entities are **not** flooded with false suspect flags (only an advisory "newer edition published" note); any unpinned subsystem tracking `latest` is flagged suspect.
- **Pass Criteria:** Zero blocking suspect items on pinned `subsystem.main_bldg`; advisory count reports `1 newer edition available`.

---

## S14 — Recurring Compliance Obligations & Short-Window Override Watchdogs

### TC-27: Overdue quarterly regulatory report surfaces automatically in derived observations
- **Gap / Workflow:** `S14` · `WF-11` (Regulatory Submissions & Permits)
- **Priority:** **P1**
- **Setup Data:** Public DCO context: [UK Planning Inspectorate White Rose CCS Project EN010048](https://national-infrastructure-consenting.planninginspectorate.gov.uk/projects/EN010048). **Synthetic** Permit Condition 22: `recurrence: "quarterly"`, `grace_days: 15`, last submitted `2026-06-30` (Q2). Query evaluated at `as_of: "2026-10-20"` (Q3 due `2026-10-15`).
- **Steps:**
  1. Register Condition 22 with recurring quarterly schedule and Q2 evidence event.
  2. Run `view observations --as-of 2026-10-10 --json` → confirm clean.
  3. Run `view observations --as-of 2026-10-20 --json` → confirm overdue finding.
- **Expected Architecture Behavior:** Deterministic observation pass flags Condition 22 as `overdue_obligation` once `as_of > 2026-10-15`, with zero manual intervention or log mutation.
- **Pass Criteria:** Clean on `2026-10-10`; flagged `overdue_obligation` (`5 days overdue`) on `2026-10-20`.

### TC-28: Expired 24-hour safety alarm override flags active high-severity watchdog alert
- **Gap / Workflow:** `S14` · `WF-05` (Instrumentation & Control)
- **Priority:** **P1**
- **Setup Data:** **Synthetic** temporary safety bypass on `35-PT-010 HH` started `2026-12-28T08:00:00Z` with `expires_at: "2026-12-29T08:00:00Z"`.
- **Steps:**
  1. Record temporary safety override event with 24-hour expiry.
  2. Evaluate `view observations --as-of 2026-12-29T09:00:00Z --json` without a matching `override.cleared` event.
- **Expected Architecture Behavior:** Observation engine raises a P0/high-severity `expired_safety_override` finding pinned to current `head_hash`.
- **Pass Criteria:** `expired_safety_override` appears for `35-PT-010 HH` at `09:00Z`; clears immediately after `override.cleared` is appended.

---

## S15 — Review Fatigue, Anti-Rubber-Stamp & Completeness Checks

### TC-29: Bulk confirmation is rejected when batch contains safety-critical or uncertain items
- **Gap / Workflow:** `S15` · `WF-06` (Commissioning Punch Lists) & P&ID Review
- **Priority:** **P2**
- **Setup Data:** Real White Rose ambiguous tag `35-HCV-012` vs `D12` ([K31 p.23](https://assets.publishing.service.gov.uk/media/5a758a57e5274a545822c4d8/K31_Transport__Storage_-_Piping_and_Instrumentation_Diagrams.pdf#page=23)). **Synthetic** batch of 15 open items: 13 routine Cat C items + 1 safety-critical Cat A item + 1 `uncertain` tag reading.
- **Steps:**
  1. Attempt a single `confirm --all` / bulk-approve command across all 15 items.
  2. Confirm the 13 routine items in batch, then individually confirm the Cat A item (with evidence ref) and the uncertain tag (with explicit chosen reading).
- **Expected Architecture Behavior:** Step 1 is rejected for the 2 high-risk items (`requires_individual_attestation`); Step 2 succeeds.
- **Pass Criteria:** Step 1 refuses to close the Cat A and uncertain items; Step 2 closes all 15 with distinct attestation records for the 2 high-risk items.

### TC-30: As-Built Rev Z / Vendor Rev 2 issuance blocked when any red-line or review comment lacks disposition
- **Gap / Workflow:** `S15` · `WF-07` (As-Built Red-Lines) & `WF-03` (Vendor AWC)
- **Priority:** **P2**
- **Setup Data:** **Synthetic** IFC drawing `doc.dwg_101` Rev C with 5 logged field red-lines (`rl.1`..`rl.5`). Drafter records dispositions for `rl.1`..`rl.4` only, omitting `rl.5`.
- **Steps:**
  1. Attempt to issue `doc.dwg_101` As-Built Rev Z citing `incorporates_all_open_redlines: true`.
  2. Record explicit disposition `incorporated` (or `rejected_with_reason`) on `rl.5`.
  3. Retry issuing As-Built Rev Z.
- **Expected Architecture Behavior:** Step 1 fails with `undispositioned_redlines: ["rl.5"]`. Step 3 succeeds.
- **Pass Criteria:** Step 1 non-zero exit naming `rl.5`; Step 3 passes and links all 5 dispositions to Rev Z.

---

## S16 — Common-Cause / Independence Checks Across Safety Layers

### TC-31: LOPA independence check catches BPCS alarm and SIL-2 SIF sharing one transmitter
- **Gap / Workflow:** `S16` · `WF-01` (Process Plant HAZOP / LOPA)
- **Priority:** **P2**
- **Setup Data:** **Synthetic** overpressure scenario `hazop.node_04` crediting two protection layers declared `independent_of` each other: `ipl.bpcs_high_alarm` (depends on `inst.pt_010`) and `ipl.sis_hh_trip` (also depends on `inst.pt_010`).
- **Steps:**
  1. Declare `ipl.bpcs_high_alarm` and `ipl.sis_hh_trip` with `independent_of: ["ipl.bpcs_high_alarm"]` and link both to `inst.pt_010`.
  2. Run `view observations --json`.
- **Expected Architecture Behavior:** Deterministic graph check finds shared upstream ancestor `inst.pt_010` and emits an `independence_violation` finding naming both layers and the common node.
- **Pass Criteria:** `view observations` includes `independence_violation` with `shared_nodes: ["inst.pt_010"]`.

### TC-32: Multi-hop common-cause check catches shared power supply two hops upstream
- **Gap / Workflow:** `S16` · `WF-01` (Process Plant) & `WF-04` (Electrical)
- **Priority:** **P2**
- **Setup Data:** Continuation of `TC-31`: `ipl.bpcs_high_alarm` now uses `inst.pt_010` and `ipl.sis_hh_trip` uses separate transmitter `inst.pt_011`, **but** both transmitters depend on `ups.panel_a`.
- **Steps:**
  1. Rewire `ipl.sis_hh_trip` to `inst.pt_011`, and link both `inst.pt_010` and `inst.pt_011` via `powered_by` → `ups.panel_a`.
  2. Run `view observations --json`.
  3. Move `inst.pt_011` to independent `ups.panel_b` and re-run `view observations --json`.
- **Expected Architecture Behavior:** Step 2 flags `independence_violation` with `shared_nodes: ["ups.panel_a"]` (2 hops up); Step 3 clears the violation.
- **Pass Criteria:** Step 2 catches `ups.panel_a`; Step 3 reports zero `independence_violation` findings for `hazop.node_04`.
