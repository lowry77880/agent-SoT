> *Detailed 37-cycle engineering log. For a visitor overview of the data architecture, start with [`README.md`](README.md).*

# House Source of Truth — Recursive Improvement Log

Case study: ~3,500 sq ft single-story high-performance residence, City of Brenham, Washington County, TX (IECC Climate Zone 2A, hot-humid).

---

## Cycle 1 (v0.1.0 -> v0.2.0) — 2026-12-23 (America/Chicago)

### 1. Core Upgrades (`sot.py`, `manifest.json`, `schemas/event.schema.json`)
- **`issue.resolved` event type**: Added full replay, validation, CLI (`propose --type issue.resolved`), and materialized separation between open and resolved issues in `discover`, `views/index.json`, `agent_brief`, and `status_board`.
- **Atomic pre-write validation & auto-timestamp in `append`**: `seal()` now auto-fills America/Chicago ISO timestamps if omitted; `append_event()` and `append_events_batch()` simulate `replay()` + `validate()` in memory before touching `events/events.jsonl`, preventing broken log lines.
- **Calculation rebinding (`--rebind`)**: `cmd_bind_calc --rebind` cleanly rebinds an existing calculation ID to a new input set or updated engine/selectors while preserving prior run history and parent lineage.
- **Side-by-side scenario comparison (`sot.py compare <setA> <setB>`)**: Computes leaf-level entity data diffs, effective layered requirement winners/conflicts, and aligned external calculation metrics with `delta (B-A)` in both Markdown and JSON.

### 2. Populated Test Case (`evt-0015`..`evt-0032`)
- Resolved `issue.jurisdiction_code_edition` via `decision.jurisdiction_brenham` (`evt-0009`).
- Added canonical Brenham CZ 2A entities: `site.location`, `envelope.geometry` (3,500 sq ft, 10 ft ceiling, 525 sq ft oriented glazing), `assembly.wall.ext.cz2a` v2 (structured `thermal_params`), `assembly.roof.cz2a` (unvented conditioned attic, hybrid R-38), `assembly.slab.cz2a` (post-tensioned slab on expansive clay, 15-mil vapor retarder), `system.hvac` (variable-capacity inverter heat pump + dedicated dehumidifier + ERV), and `system.electrical` (all-electric NEC 220 inventory).
- Pinned `permit-basis-v2` (10 entities) and branched two scenarios: `high-r-envelope` and `builder-value-opt`.

### 3. External Deterministic Calculators & Scenario Comparison

Three stdlib-only external calculators added under `calcs/` and bound via `bind-calc` (`Calculated` / `fresh`):

| Metric | `high-r-envelope` | `permit-basis-v2` (Baseline) | `builder-value-opt` |
|---|---:|---:|---:|
| **Wall Effective R / U** | R-27.04 / U-0.0370 | R-24.87 / U-0.0402 | R-17.03 / U-0.0587 |
| **Roof Effective R / U** | R-32.89 / U-0.0304 | R-32.89 / U-0.0304 | R-32.89 / U-0.0304 |
| **Avg Window U / SHGC** | 0.24 / 0.20 | 0.28 / 0.23 | 0.32 / 0.27 |
| **Airtightness Target** | 1.0 ACH50 | 2.0 ACH50 | 3.0 ACH50 |
| **Total Envelope UA (Btu/hr·°F)** | **536.2** (-28.4) | **564.6** | **627.5** (+62.9) |
| **Passes Code / Owner Req.** | Yes / **Yes** | Yes / **Yes** | Yes / **No** |
| **Winter Sheathing Temp (°F)** | 39.4 | 37.3 | 29.1 |
| **Cooling Sensible (Btu/h)** | 20,285 | 22,482 | 25,928 |
| **Cooling Latent (Btu/h)** | 2,813 | 3,607 | 4,400 |
| **Cooling Total (Btu/h)** | **23,098** (-2,991) | **26,089** | **30,328** (+4,239) |
| **Sensible Heat Ratio (SHR)** | 0.878 | 0.862 | 0.855 |
| **Exact / Nominal HVAC Tons** | 1.92 / **2.0 tons** | 2.17 / **2.5 tons** | 2.53 / **3.0 tons** |
| **Design Supply Airflow (CFM)** | 939 | 1,041 | 1,200 |
| **Heating Load (Btu/h)** | 25,782 | 28,505 | 32,717 |
| **NEC 220 Total Load (VA / Amps)** | *(not yet bound)* | **49,445 VA / 206.0 A** | *(not yet bound)* |
| **Recommended Service Panel** | *(not yet bound)* | **320A/400A** (6 A over 200A) | *(not yet bound)* |

**Key engineering takeaways:**
- Dropping continuous insulation in `builder-value-opt` fails owner requirements (U-0.0587 > 0.050, R-19 < R-20, 3.0 > 2.0 ACH50), increases cooling load by +4,239 Btu/h (+0.5 nominal ton), and drops winter sheathing temperature by 8.2°F.
- Upgrading to `high-r-envelope` cuts cooling load to 1.92 tons (down to a 2.0-ton heat pump, -0.5 ton from baseline and -1.0 ton from builder-opt).
- All-electric `permit-basis-v2` hits **206.0 A** under NEC 220 (driven by the 10 kW aux heat strip + 48A EV charger), flagging an immediate design decision: upgrade to 320A/400A service or evaluate load management / smaller backup heat strip.

---

### 4. Cold-Start Audit #1 Findings & Cycle 2 Backlog

Audited cold CLI flows for `energy_modeler`, `general_contractor`, and `inspector` (`discover`, `read`, `view`, `compare`, `check-stale`, `validate`). Concrete friction points found:

1. **P1 — Stored `view.*` specs stay pinned to `permit-basis-v0`**: Running `sot.py view view.agent_brief` without `-s permit-basis-v2` renders v0 because `view.defined` pinned `permit-basis-v0` and there is no `view.updated` event or "follow default input set" mode.
   - *Cycle 2 fix*: Add `view.updated` (or allow `input_set: "default"` to track `manifest.default_input_set`) and update `view.agent_brief` / `view.wall_assembly_spec` to `permit-basis-v2`.
2. **P1 — No `calc.retired` / `calc.superseded` event**: Rebinding the v0 placeholder `calc.envelope_ua_and_manual_j` left an asymmetric binding ID alongside `calc.envelope_ua.high_r_envelope`.
   - *Cycle 2 fix*: Add `calc.retired` (or `calc.superseded`) so obsolete placeholder bindings can be cleanly archived while preserving lineage.
3. **P2 — Manual per-scenario calc orchestration**: `nec-220-load` showed `not_bound` on `high-r-envelope` and `builder-value-opt` during `compare`, and re-running all calcs after a scenario change requires multiple manual CLI calls.
   - *Cycle 2 fix*: Add a lightweight calc-runner / `recompute` helper (still executing external scripts under `calcs/`) and an automated staleness-propagation test verifying `check-stale` flags bindings when a bound entity changes.
4. **P2 — CZ 2A dew-point model calibration in `envelope_ua.py`**: Checking 40% winter indoor RH (44.5°F dew point) against a brief 27°F design freeze flagged even R-6/R-8 CI as `elevated_winter_sheathing` (-7.3°F / -5.2°F), ignoring IRC R702.7.1 CZ 2A seasonal drying potential.
   - *Cycle 2 fix*: Calibrate `envelope_ua.py` to include IRC R702.7.1 CZ 2A exterior-to-total R ratio and seasonal drying-potential check alongside instantaneous design-day sheathing temperature.
5. **P3 — Deeper engineering coverage**: Add a deterministic structural header/beam tributary sizing calc (`calcs/structural_header.py`), a parametric envelope/HVAC cost delta estimator (`calcs/cost_delta.py`), and room-level spatial entities for Cycle 2.

### Cross-Agent Cycle 2 Items (from House SoT Orchestrator / Recorder / Viewer)
5. **Initial git commit**: Make an initial git commit on `master` in `/workspace/house-sot` so subsequent cycles have clean git history.
6. **Input-set immutability & status-hash consistency (Recorder gap log)**: Reject duplicate `input_set.defined` IDs during validation, and reconcile `status.changed` mutating pinned `input_set_hash` while calc binding `input_hash` ignores status.
7. **Refresh `projections/*.md`**: Regenerate `projections/*.md` once `view.*` specs support `view.updated` / `"default"` input-set tracking.
8. **`Verified` transition & builder-override disposition (Viewer v1)**: Advance at least one checked entity/calc through a `Verified` transition and explicitly document whether the builder wall-assembly override (`accepted_by_owner: null`) stays open on `permit-basis` or resolves in a scenario.
---

## Cycle 2 (v0.2.0 -> v0.3.0) — 2026-12-23 (America/Chicago)

### 1. Core Upgrades (`sot.py`, `schemas/`, `manifest.json`)
- **`view.updated` event type + `"default"` input-set tracking**: Added `view.updated` to `schemas/event.schema.json`, `schemas/view-spec.schema.json`, `manifest.json`, and `sot.py` (`replay`, `validate`, `propose`). View specs with `input_set: "default"` now dynamically resolve `manifest.default_input_set` at render and projection-write time (`projections/<view>.<resolved-set>.md`), eliminating stale v0 view pinning.
- **`calc.retired` event type**: Added `calc.retired` with optional `superseded_by` lineage to `schemas/event.schema.json`, `schemas/binding.schema.json`, and `sot.py`. Retired bindings remain materialized with `freshness: "retired"` for auditability while being excluded from active `check-stale` flags, `compare` collisions, and `agent_brief` / `status_board` noise.
- **Input-set immutability & status-hash consistency (plus replay-error severity fix)**:
  - `replay()` now rejects duplicate `input_set.defined` IDs so named input sets are strictly immutable.
  - `resolve()` now computes `input_set_hash` over `{version, data}` (matching `select_inputs()` / `input_hash`) and tracks governance state separately in `status_hash`, so `status.changed` promotions (e.g., `Preliminary` -> `Verified`) no longer mutate pinned `input_set_hash`.
  - Fixed a latent bug in `validate(st)` where `st["errors"]` from `replay()` were routed to `warnings` instead of `errors`, ensuring pre-write validation blocks all replay violations.

### 2. Brenham Case Study Expansion (`evt-0033`..`evt-0044`, `permit-basis-v3`)
- Added canonical `structure.framing` entity (2021 IRC R602.7 / NDS 2018 ASD; 15 psf roof dead, 20 psf roof live, $C_D = 1.25$, 115 mph $V_{ult}$, SYP #2 bearing plates $F_{c\perp} = 565$ psi).
- Added external deterministic structural calculator `calcs/structural_header.py` (`structural-header@0.1.0`, stdlib-only) evaluating ASD bending, reduced shear at $d$ from support face, live/total deflection, and jack-stud bearing across 4 primary headers/carry beams.
- Recorded `decision.builder_wall_override_disposition` (owner declines builder R-19/no-CI wall override on `permit-basis`; isolates override to `builder-value-opt`).
- Exercised first `Verified` status transitions: `decision.jurisdiction_brenham` (`architect`, Ord. O-24-019) and `calc.structural_header.permit_basis_v3` (`structural_engineer`).
- Pinned immutable `permit-basis-v3` (12 entities), bound all 4 external calcs (`structural-header`, `envelope-ua`, `manual-j-lite`, `nec-220-load`), retired legacy `calc.envelope_ua_and_manual_j` (`superseded_by: calc.envelope_ua.permit_basis_v3`), updated `view.agent_brief` & `view.wall_assembly_spec` to `"default"`, and regenerated `projections/*.permit-basis-v3.md`.

### 3. Structural Header & Beam Sizing Results (`permit-basis-v3`)

| Member | Clear Span | Roof Trib. | Total Load (plf) | Recommended Section (2.0E LVL) | Max DCR (Governing) | End Reaction | Min Bearing / Jack Studs |
|---|---:|---:|---:|---|---:|---:|---|
| `garage_door_16ft` | 16 ft | 14 ft | 526.5 | 2-ply 1.75×11.875 | **0.993** (total defl.) | 4,212 lb | 2.13 in / 2 jacks |
| `great_room_rear_slider_12ft` | 12 ft | 16 ft | 594.5 | 2-ply 1.75×11.875 | **0.710** (L/360 tot.) | 3,567 lb | 1.80 in / 2 jacks |
| `front_entry_porch_beam_14ft` | 14 ft | 10 ft | 365.0 | 2-ply 1.75×11.875 | **0.461** (total defl.) | 2,555 lb | 1.50 in / 1 jack |
| `great_room_interior_ridge_18ft` | 18 ft | 15 ft | 550.0 | **2-ply 1.75×14** | **0.902** (total defl.) | **4,950 lb** | 2.50 in / 2 jacks |

**Key engineering takeaways:**
- All 4 primary openings require 2.0E LVL (sawn SYP #2 fails bending/deflection); `garage_door_16ft` sits at 0.993 total-deflection DCR (tight—consider upgrading to 14" LVL for field margin).
- `great_room_interior_ridge_18ft` delivers a **4,950 lb** point load per end onto the post-tensioned slab (`assembly.slab.cz2a`), requiring explicit thickened-slab / pier load-path coordination.

### 4. Cold-Start Audit #2 Findings & Cycle 3 Backlog

Audited cold CLI flows for `structural_engineer`, `general_contractor`, and `inspector` (`discover`, `read`, `view`, `compare`, `check-stale`, `validate`), plus 4 automated invariant tests (duplicate input-set rejection, status-hash stability, default view tracking, staleness propagation): `validate` exits 0 (44 events, 0 errors, 0 warnings) and `check-stale` reports 10 active bindings (1 retired), 0 flagged.

Concrete friction items queued for Cycle 3:
1. **P1 — `compare` cross-version baseline noise + scenario re-branching**: Comparing `permit-basis-v3` against `builder-value-opt` (branched from `permit-basis-v2`) flags `structure.framing` and `decision.builder_wall_override_disposition` as `removed_in_b`, and `assembly.wall.ext.cz2a.nominal_r_value` still carries stale prose mentioning `calc.envelope_ua_and_manual_j`.
   - *Cycle 3 fix*: Add a `sot.py recompute --input-set <set>` external calc-runner helper (still calling scripts under `calcs/`) and re-branch scenarios or support `--only-shared` in `compare`; clean up stale prose in `assembly.wall.ext.cz2a`.
2. **P2 — CZ 2A dew-point model calibration in `calcs/envelope_ua.py`**: Still flags R-6/R-8 CI as `elevated_winter_sheathing` against a brief 27°F freeze without IRC R702.7.1 CZ 2A exterior-to-total R ratio and seasonal drying-potential check.
3. **P2 — Structural-to-foundation load-path binding & parametric cost delta**: Link `calc.structural_header` end reactions (4,950 lb max) into a post-tensioned slab pier/punching-shear check or `assembly.slab.cz2a` expectations, and add a deterministic `calcs/cost_delta.py` estimator for scenario trade-offs.
4. **P3 — `requirement.ext_wall.thermal_vapor_air` conflict clearance**: Although `decision.builder_wall_override_disposition` recorded the owner's rejection of the builder override on `permit-basis`, `requirement.ext_wall.thermal_vapor_air` still reports 2 open layer conflicts because `accepted_by_owner` remains `null` on v2. Revise the requirement layer (`accepted_by_owner: false`) in `permit-basis-v4` (or support a formal `requirement.override_decided` event).

---

## Cycle 3 — v0.4.0 (2026-12-23 16:53 CST)

### Core Schema / CLI / Contract Upgrades
1. **Owner-rejected requirement override clearance (`sot.py` `resolve_requirement`)**:
   - Distinguished `accepted_by_owner: false` (explicitly declined by owner) from `accepted_by_owner: null` (undecided).
   - Declined builder overrides now record `REJECTED BY OWNER: builder override declined; <gov> governs` in the trace and `resolved_overrides` without emitting phantom open conflicts.
2. **External calc-runner helper (`sot.py recompute`)**:
   - Added `python3 sot.py recompute --input-set <set> --role <role> --rationale <why> [--binding <id>] [--force] [--dry-run]`.
   - Preserves strict external calculation separation by invoking scripts inside `calcs/` via subprocess on the resolved input-set snapshot and appending `calc.run_recorded` events with full provenance, input hashes, and engine versions.
3. **Cross-version comparison noise filter (`sot.py compare --only-shared`)**:
   - Added `--only-shared` to `compare` to omit entities present in only one input set while listing excluded entity IDs in a concise summary note.
4. **Calibrated CZ 2A dew-point & drying-potential model (`calcs/envelope_ua.py` v0.3.0)**:
   - Added IRC R702.7.1 exterior-to-total insulation ratio check (`ci_to_total_insulation_ratio`, `irc_r702_7_1_cz2a_ratio_ok`) and CZ 2A seasonal drying-potential calibration.
   - R-6 CI + R-21 cavity (`ci_ratio = 0.222 >= 0.20`) and R-8 CI + R-21 cavity (`0.276`) now classify as `condensation_risk: "low"`, while R-0 CI (`builder-value-opt-v4`, `0.0`, `-15.5°F` margin) remains `"elevated_winter_sheathing"`.
5. **Manifest & Default Input Set (`manifest.json` v0.4.0)**:
   - Advanced `version` to `0.4.0` and `default_input_set` to `permit-basis-v4`; documented `recompute` and `compare --only-shared`.

### Case Study Expansion (Brenham 3,500 sq ft Single-Story — `permit-basis-v4`)
- **Append-only events (`evt-0045`–`evt-0073`)**:
  - `assembly.wall.ext.cz2a` v3 (`evt-0045`): removed stale prose referencing retired `calc.envelope_ua_and_manual_j`.
  - `assembly.slab.cz2a` v2 (`evt-0046`): linked `calc.structural_header` concentrated point loads (up to `4,950 lb` at `great_room_interior_ridge_18ft`, `4,650 lb` at `garage_door_16ft`) into post-tensioned slab interior pier/grade-beam bearing and punching-shear expectations (`24 in × 24 in × 18 in` min interior thickened pad at `2,500 psf` presumptive clay bearing pending geotech & PTI DC10.5 SE check).
  - `requirement.ext_wall.thermal_vapor_air` v3 (`evt-0047`): recorded `accepted_by_owner: false` referencing `decision.builder_wall_override_disposition` — clearing open requirement conflicts on `permit-basis-v4` from `2 -> 0`.
  - Defined `permit-basis-v4` (`evt-0048`) and re-branched `builder-value-opt-v4` (`evt-0049`) and `high-r-envelope-v4` (`evt-0050`) onto `permit-basis-v4` for apples-to-apples comparisons.
- **New external deterministic calculator (`calcs/cost_delta.py` v0.1.0)**:
  - Computes incremental CapEx vs code-minimum builder baseline, annual HVAC kWh & cost (`$0.145/kWh` TX avg, CZ 2A Brenham HDD65 1,750 / CDD65 2,750, SEER2 17 / HSPF2 9), annual savings, and simple payback.
- **Key Engineering Numbers across v4 Input Sets (all 11 v4 bindings computed via `sot.py recompute`)**:
  - `permit-basis-v4` (R-21 + R-6 CI, U-0.28/SHGC-0.23, 2.0 ACH50): Wall `R-24.87` (`U-0.0402`), Total UA `564.6 BTU/hr·°F`, `ci_ratio = 0.222`, condensation risk `low`; Manual J `26,089 BTU/hr` cooling (`2.5 ton`), `28,505 BTU/hr` heating; NEC 220 `49,445 VA / 206 A` (`320A/400A` panel); Structural max reaction `4,950 lb` (Verified); Cost delta `+$21,248` (`+$6.07/sf`), `$995/yr` HVAC (`$146/yr` saved vs builder, `145.9 yr` energy-only payback — value driven by CZ 2A moisture durability & comfort).
  - `builder-value-opt-v4` (R-19 cavity only, U-0.32/SHGC-0.27, 3.0 ACH50): Wall `R-17.03` (`U-0.0587`, fails owner U-0.050), Total UA `627.5`, condensation risk `elevated_winter_sheathing` (`-15.5°F` margin); Manual J `30,328 BTU/hr` (`3.0 ton`); `+$0` CapEx baseline, `$1,140/yr` HVAC.
  - `high-r-envelope-v4` (R-21 + R-8 CI, U-0.24/SHGC-0.20, 1.0 ACH50): Wall `R-27.04` (`U-0.0370`), Total UA `536.2`, `ci_ratio = 0.276`, condensation risk `low`; Manual J `23,098 BTU/hr` (`2.0 ton`); `+$33,066` CapEx (`+$9.45/sf`, `+$11,818` over permit-basis-v4), `$901/yr` HVAC (`$239/yr` saved vs builder, `138.1 yr` simple payback).

### Cold-Start Audit & Verification
- **Roles audited**: `structural_engineer` (cold `discover --role structural_engineer` + `read assembly.slab.cz2a --input-set permit-basis-v4`) and `general_contractor` (`read requirement.ext_wall.thermal_vapor_air --input-set permit-basis-v4` + `compare permit-basis-v4 builder-value-opt-v4`).
- **Validation**: `python3 sot.py validate` exits `0` (`73 events, 12 entities, 9 input sets, 22 bindings, 2 views, 0 open / 1 resolved issues — 0 errors, 12 warnings`; hash chain intact).
- **Staleness**: `python3 sot.py check-stale` exits `0` — all 21 active bindings `fresh` (1 retired).
- **Live views**: Regenerated `projections/agent_brief.permit-basis-v4.md`, `projections/wall_assembly_spec.permit-basis-v4.md`, and `projections/status_board.permit-basis-v4.md`.

### Queued Friction Items for Cycle 4
1. **P1 — Calc-to-calc dependency selectors & staleness propagation**: `calcs/cost_delta.py` currently re-estimates HVAC nominal tonnage internally (`4.0/4.5/3.5 ton`) rather than consuming `calc.manual_j_lite`'s `recommended_nominal_tons` (`2.5/3.0/2.0 ton`), because `select_inputs` only selects entities/requirements, not sibling binding results. Add `calc:<engine-or-binding>` input selectors to `sot.py` so downstream calcs (e.g., `cost_delta`, future `slab_punching_shear`) bind directly to upstream calc outputs with hash-tracked staleness propagation.
2. **P1 — Default evidence on `bind-calc` / `propose status.changed`**: Calling `sot.py bind-calc` without `--evidence` emitted 12 `no evidence recorded` warnings on `validate` (whereas `recompute` auto-populated `calc_run:<path>@<ver>`). Auto-populate default `calc_spec:<tool>@<ver>` evidence in `bind-calc` when omitted, and add `--strict` option to `validate` or warn clearly at append time.
3. **P2 — Retire superseded v2/v3 scenario bindings & `check-stale --input-set` filter**: `check-stale` now prints 22 rows across historical v2/v3/v4 sets. Add `--input-set <set>` and `--active-only` filters to `check-stale` (and optionally retire obsolete v2/v3 bindings) so agents orienting on the active baseline see a concise, high-signal table.
4. **P2 — Deterministic PT slab pier / punching-shear calculator (`calcs/slab_pier.py`)**: Implement a deterministic ACI 318 / PTI DC10.5 two-way punching-shear and bearing-area calculator consuming `assembly.slab.cz2a` and `calc.structural_header` reactions to verify the `24 in × 24 in × 18 in` interior pier pad under the `4,950 lb` great-room carry-beam reaction.

---

## Cycle 4 — v0.5.0 (2026-12-24)

### Core Schema / CLI / Contract Upgrades
1. **Calc-to-calc dependency selectors (`calc:<engine-or-binding>`), transitive staleness propagation & topological `recompute`** (`sot.py`, `schemas/binding.schema.json`, `manifest.json`):
   - `select_inputs()` now resolves `calc:<engine-or-binding>` selectors against active sibling bindings on the same input set, hashing upstream `binding_id`, `engine`, `input_hash`, `run_state`, and `result` directly into the downstream `input_hash`.
   - `binding_state()` detects dependency cycles, tracks `depends_on` and `stale_upstream`, and propagates staleness transitively whenever an upstream calc is stale or unrun.
   - `cmd_recompute()` topologically sorts target bindings by `calc:` dependencies and injects a live `calcs` map into the resolved snapshot passed on stdin so downstream calculators consume freshly computed upstream outputs in a single `recompute` pass.
2. **Default provenance evidence on `bind-calc` & `validate --strict`** (`sot.py`):
   - `cmd_bind_calc()` auto-populates default evidence (`calc_spec:<path-or-tool>@<ver>` on `calc.bound`, `calc_run:<path-or-tool>@<ver>` on `calc.run_recorded`) when `--evidence` is omitted — all 8 Cycle 4 events (`evt-0074`–`evt-0081`) produced **0 new validation warnings**.
   - Added `python3 sot.py validate --strict` (exits non-zero if any warnings are present).
3. **Scoped `check-stale` filters** (`sot.py`):
   - Added `--input-set <set|default>` (`-s`) and `--active-only` flags to `check-stale`, plus inline `deps=` and `stale_upstream=` annotations so agents orienting on `permit-basis-v4` see a concise 6-row table instead of 23 historical rows.

### Brenham 3,500 sq ft Case Study Increment (append-only, `evt-0074`–`evt-0081`)
- **New deterministic calculator `calcs/slab_pier.py` (`slab-pier@0.1.0`)** bound as `calc.slab_pier.permit_basis_v4` consuming `id:assembly.slab.cz2a` + `calc:structural-header`:
  - **All 4 supports pass** (`max_governing_dcr = 0.585`):
    - Interior 24×24×18 in thickened pier pad (`great_room_interior_ridge_18ft`, `R_svc = 4,950 lb`, `P_u = 7,020 lb`): ASD soil bearing `1,462.5 psf` vs `2,500 psf` (`DCR = 0.585`); ACI 318-19 §22.6.5.2 two-way punching shear (`d = 14.5 in`, `b_o = 78.0 in`, `λ_s = 0.9035`) `φV_c = 167,910 lb` (`DCR_gross = 0.0418`, `DCR_net = 0.0142`); concrete bearing `φB_n = 41,023 lb` (`DCR = 0.171`).
    - Unthickened slab control check: a 4.0 in slab reaches `DCR_gross = 0.9042` (`φV_c = 7,764 lb`), quantitatively confirming why the thickened pier pad is required.
    - Perimeter 12×24 in PT grade beams (`garage_door_16ft` 4,212 lb, `great_room_rear_slider_12ft` 3,567 lb, `front_entry_porch_beam_14ft` 2,555 lb): concrete bearing `DCR = 0.114–0.145`; required linear distribution length `1.16–1.91 ft` at `2,200 plf` net soil capacity.
- **Upgraded `calcs/cost_delta.py` to `cost-delta@0.2.0`** and rebound across all three v4 scenarios (`permit-basis-v4`, `builder-value-opt-v4`, `high-r-envelope-v4`) with `calc:manual-j-lite` dependency selector:
  - Eliminated the Cycle 3 HVAC tonnage contradiction: `est_nominal_hvac_tons` now matches `manual_j_lite` exactly (`2.5 / 3.0 / 2.0 ton`, `hvac_sizing_source = "calc:manual-j-lite"`).
  - Scenario economics vs `builder-value-opt-v4` (3.0 ton, 7,866 kWh/yr, $1,140/yr):
    - `permit-basis-v4`: +$21,248 (+$6.07/sf, -$900 HVAC credit), 2.5 ton, 6,861 kWh/yr ($995/yr), $146/yr savings, 145.9 yr simple payback.
    - `high-r-envelope-v4`: +$33,066 (+$9.45/sf, -$1,800 HVAC credit), 2.0 ton, 6,214 kWh/yr ($901/yr), $239/yr savings, 138.1 yr simple payback.

### Cold-Start Audit & Verification
- Audited cold as **`structural_engineer`** (`discover`, `read assembly.slab.cz2a`, `check-stale --input-set permit-basis-v4 --active-only`) and **`general_contractor`** (`discover`, `compare --only-shared`, `view status_board`).
- `python3 sot.py validate`: **exit 0 — 81 events, 12 entities, 9 input sets, 23 bindings, 2 views, 0 errors, 12 warnings** (all 12 warnings are pre-Cycle-4 immutable historical events; 0 new warnings).
- `python3 sot.py check-stale --input-set default --active-only`: **6 active bindings on `permit-basis-v4`, 0 flagged (all fresh)**.

### Queued Friction Items for Cycle 5
1. **P1 — Scoped `discover` output & dependency visibility**: `python3 sot.py discover --role <role>` still prints all 22 active bindings across historical v2/v3/v4 sets and omits `deps=` links. Group or filter `discover` around `default_input_set` (with a compact count of historical sets) and show calc dependency edges in `discover` and `agent_brief`.
2. **P1 — GC-ready `structural_schedule` live projection**: Add a `structural_schedule` renderer to `sot.py` (and register `view.structural_schedule`) that projects a combined framing-header + foundation-pier/grade-beam schedule directly from `calc:structural-header` and `calc:slab-pier`.
3. **P2 — Retire superseded v2/v3 bindings & clean stale static calc copies in `assembly.slab.cz2a`**: Formally retire obsolete v2/v3 calc bindings via `calc.retired` events so unfiltered `check-stale` stays focused on v4 scenarios, and revise `assembly.slab.cz2a` so it references `calc:structural-header` / `calc:slab-pier` symbolically instead of duplicating outdated v3 point-load numbers (`4,650 / 3,315 lb`).
4. **P2 — Deterministic HVAC duct & ventilation sizing or water-heater / plumbing load calculator (`calcs/duct_vent.py` or `calcs/plumbing_dhw.py`)**: Extend the Brenham case study with a new deterministic calculator consuming `calc:manual-j-lite` (`design_supply_cfm = 1,041 cfm`) and `system.hvac` to verify trunk/branch duct sizing, static pressure, and ASHRAE 62.2 ERV balance.

### Strategic & Cross-Agent Guidance for Cycle 5+ (from House SoT Orchestrator)
- **Architectural pivots explicitly welcome**: Do not stay locked into earlier v0/v1 design choices if cold-start audits or friction reveal a cleaner, more generalizable core model.
- **P1/P2 — Objective agent-readability benchmark (Cycle 5)**: Add a lightweight, repeatable benchmark script tracked per cycle measuring: (1) cold-start onboarding byte/token footprint (`discover` + `manifest.json` + `views/index.json`), (2) number of contract ops needed to answer 5 standard engineering queries, (3) `validate` error/warning counts, and (4) full calc-chain `recompute` wall-clock time.
- **P2/P3 — Domain-generality fixture (Cycles 5–6+)**: Build a tiny second non-house test fixture (e.g., a small solar/battery microgrid or hardware build) running on the exact same `sot.py` engine to expose and eliminate any residential-specific coupling.
---

## Cycle 5 — v0.6.0 (2026-12-24)

### Core Schema / CLI / Contract Upgrades
1. **Scoped `discover` output & calc dependency visibility** (`sot.py`, `manifest.json`):
   - `python3 sot.py discover` now scopes `input_sets` to active sets and `bindings` to `default_input_set` (`permit-basis-v4`) with inline `deps=` links and a compact 1-line summary of other active scenario sets and retired counts (pass `--all` for full historical output).
   - `build_index()` (`views/index.json`) separates active `bindings` (with `deps=`) from `retired_bindings`, and `render_agent_brief()` now displays `deps=` and `stale_upstream=` edges for every active calc binding.
   - Reduced `discover` stdout by **23.0%** (`6,157 B -> 4,743 B`) even after adding a 7th calc, a 3rd view, an open issue, and inline dependency edges.
2. **GC-ready `structural_schedule` live projection** (`sot.py`, `schemas/view-spec.schema.json`, `manifest.json`):
   - Added `render_structural_schedule` to `RENDERERS` and registered `view.structural_schedule` (`evt-0085`), projecting a combined framing-header + foundation-pier/PT grade-beam schedule directly from `calc:structural-header` and `calc:slab-pier` into `projections/structural_schedule.permit-basis-v4.md`.
3. **Objective agent-readability & performance benchmark (`bench.py`)**:
   - Added lightweight, non-mutating `python3 bench.py [--json]` measuring cold-start onboarding bytes/tokens, contract ops for 5 standard engineering queries, `validate` health, and full calc-chain `recompute --force --dry-run` wall-clock time.

| Metric | Cycle 4 (v0.5.0) | Cycle 5 (v0.6.0) | Delta |
|---|---:|---:|---|
| Cold-start onboarding (`discover` + `manifest` + `views/index`) | 17,689 B (~4,422 tok) | **16,205 B (~4,051 tok)** | **-1,484 B (-8.4%)** |
| `discover` stdout alone | 6,157 B | **4,743 B** | **-1,414 B (-23.0%)** |
| 5 standard engineering queries | 8 ops (1.6/query) | **8 ops (1.6/query)** | unchanged (all verified) |
| `validate` errors / warnings | 0 / 12 (81 events) | **0 / 12 (100 events)** | **+0 new warnings** |
| Active / retired calc bindings | 22 active / 1 retired | **13 active / 11 retired** | -9 historical active rows |
| Full calc-chain `recompute` (`permit-basis-v4`) | 6 calcs in 742.9 ms | **7 calcs in 811.8 ms** | +1 calc (`duct_vent`) |

### Brenham 3,500 sq ft Case Study Increment (append-only, `evt-0082`–`evt-0100`)
- **New deterministic calculator `calcs/duct_vent.py` (`duct-vent@0.1.0`)** bound as `calc.duct_vent.permit_basis_v4` consuming `id:system.hvac`, `id:envelope.geometry`, `id:project.house`, and `calc:manual-j-lite` (`design_supply_cfm = 1,041 cfm`, `2.5 ton`, `416.4 cfm/ton`):
  - **ACCA Manual D duct sizing PASSES** (`actual_tesp = 0.467 in wg` vs `0.50 in wg` rated, `DCR = 0.934`):
    - Supply trunks (galvanized sheet metal in conditioned attic): West 55% (`572.6 cfm`) **12×10 in** (`687.1 fpm`, `0.0691 in wg/100ft`); East 45% (`468.4 cfm`) **10×10 in** (`674.5 fpm`, `0.0745 in wg/100ft`).
    - Central return trunk (100%, `1,041 cfm`): **22×12 in** (`567.8 fpm`, `0.0314 in wg/100ft`).
    - Supply branches: 4 main-zone **7 in** round (`104.1 cfm`, `389.5 fpm`) + 8 room-zone **6 in** round (`78.1 cfm`, `397.8 fpm`).
    - Static pressure budget: components `0.360 in wg` (MERV-13 `0.14` + wet coil `0.15` + grilles `0.05` + dampers `0.02`) + duct `0.107 in wg` = `0.467 in wg`.
  - **ASHRAE 62.2-2019 ERV ventilation SHORTFALL caught deterministically**:
    - `Q_tot = 142.5 cfm` (3,500 sq ft, 4 BR); infiltration credit at `2.0 ACH50` (`1,166.7 cfm50`, `wsf = 0.48` CZ 2A) = **31.5 cfm** -> required mechanical fan flow **`Q_fan = 111.0 cfm`**.
    - Specified ERV in `system.hvac` (`75.0 cfm`) is **-36.0 cfm short** (`erv_meets_62_2 = false`); requires upsizing to `>= 115 cfm` (7 in round ERV ducts, `415.3 fpm`).
    - Logged formally as open issue `issue.erv_ashrae_62_2_shortfall` (`evt-0086`).
- **Symbolic load-path cleanup & v2/v3 binding retirement**:
  - Revised `assembly.slab.cz2a` to v3 (`evt-0084`) removing stale duplicated v3 point-load numbers (`4,650 / 3,315 lb`) in favor of symbolic `calc:structural-header` / `calc:slab-pier` references and explicit `pier_pad_params` (ready to pin in `permit-basis-v5`).
  - Retired all 10 superseded pre-v4 bindings (`evt-0087`–`evt-0096`) with explicit `superseded_by` links to their v4 successors.

### Cold-Start Audit & Verification
- Audited cold as **`energy_modeler`** (`discover --role energy_modeler`, `read calc.duct_vent.permit_basis_v4`, `check-stale --active-only`) and **`general_contractor`** (`discover --role general_contractor`, `view view.structural_schedule`, `view status_board`).
- `python3 sot.py validate`: **exit 0 — 100 events, 12 entities, 9 input sets, 24 bindings (13 active, 11 retired), 3 views, 1 open / 1 resolved issues — 0 errors, 12 warnings** (0 new warnings; hash chain intact).
- `python3 sot.py check-stale --active-only`: **13 active bindings (11 retired), 0 flagged (all fresh)**, 0 missing expected inputs.
- Regenerated `projections/agent_brief.permit-basis-v4.md`, `projections/wall_assembly_spec.permit-basis-v4.md`, `projections/status_board.permit-basis-v4.md`, and `projections/structural_schedule.permit-basis-v4.md`.

### Queued Friction Items for Cycle 6
1. **P1 — Resolve `issue.erv_ashrae_62_2_shortfall` via `permit-basis-v5` & cascade recompute**: Revise `system.hvac` (`continuous_cfm: 75 -> 115`), define `permit-basis-v5` pinning `system.hvac@v2` + `assembly.slab.cz2a@v3`, rebind/recompute `manual_j_lite` -> `duct_vent` + `cost_delta` and `slab_pier`, verify `erv_meets_62_2 = true`, and close `issue.erv_ashrae_62_2_shortfall` via `issue.resolved`.
2. **P1 — Domain-generality fixture (`fixtures/microgrid/` or `sot.py --root <dir>`)**: Parameterize `sot.py` (`--root` / `SOT_ROOT`) so the exact same engine runs on a tiny non-house fixture (e.g., a small solar/battery microgrid) to expose and eliminate any residential-specific coupling in `sot.py` (`discover`, `agent_brief`, `validate`).
3. **P2 — Trim `manifest.json` & `views/index.json` onboarding footprint + `mep_schedule` view**: `manifest.json` (`6,933 B`) is now the single largest piece of cold-start onboarding; separate verbose narrative/examples out of `manifest.json` to push total cold-start onboarding under `12,000 B (~3,000 tokens)`, and add a `mep_schedule` renderer combining `calc:manual-j-lite`, `calc:duct-vent`, and `calc:nec-220-load`.
4. **P2 — Deterministic `calcs/plumbing_dhw.py` calculator**: Add a deterministic heat-pump water heater (HPWH) / fixture-unit (IPC WSFU) & recirculation-loss calculator to complete the residential MEP suite.

### Cross-Agent P0 Fix for Cycle 6 (GAP-30 from Recorder / Orchestrator)
- **P0 — Repair truncated `schemas/binding.schema.json` & add schema JSON-validity check in `sot.py validate`**: `schemas/binding.schema.json` is truncated at line 200 (`"retired_at_event": {`), making it invalid JSON. Complete the schema cleanly and add a `schemas/*.json` JSON parse check inside `sot.py validate` so schema syntax regressions can never slip past validation.

---

## Cycle 6 — 2026-12-24 (v0.7.0)

### Core Schema / CLI / Contract Upgrades
1. **P0 (GAP-30) — Repaired `schemas/binding.schema.json` & added schema JSON-validity gate in `sot.py validate`**:
   - Completed the truncated `retired_at_event` property and trailing fields (`superseded_by`, `freshness`, `missing_expected_inputs`, `materialized`) in `schemas/binding.schema.json` so all 6 schemas under `schemas/*.json` are valid JSON Schema objects.
   - Added a `schemas/*.json` parse + object-root check directly inside `sot.py validate` so schema syntax regressions immediately fail validation with exit code 2.
2. **P1 — `--root` / `SOT_ROOT` domain parameterization & non-house microgrid fixture (`fixtures/microgrid/`)**:
   - Parameterized `sot.py` via `--root <dir>` / `SOT_ROOT` (`set_root()`) and removed residential-specific project formatting assumptions from `cmd_discover` and `render_agent_brief` via a domain-agnostic `_project_summary_parts()` helper.
   - Built `fixtures/microgrid/` (off-grid 6.4 kW PV + 45 kWh LFP battery microgrid with deterministic `calcs/battery_autonomy.py`: usable storage **35.95 kWh**, **3 days** autonomy vs 3.0-day target, winter PV **22.96 kWh/day** = **1.91x** load) and verified `sot.py --root fixtures/microgrid validate --strict` exits 0 with **0 errors, 0 warnings**.
3. **P2 — Onboarding footprint cut by 33% + `view.mep_schedule` renderer**:
   - Trimmed verbose/duplicated prose out of `manifest.json` (6,933 B -> **1,801 B**), pushing total cold-start onboarding from **16,205 B (~4,051 tokens)** down to **10,869 B (~2,717 tokens)** — comfortably under the 12,000 B target.
   - Added `render_mep_schedule` (`view.mep_schedule`, `input_set=default`) combining `calc:manual-j-lite`, `calc:duct-vent`, and `calc:nec-220-load` plus `system.hvac` / `system.electrical` specs into a single 1-op live projection.
   - Updated `bench.py` to resolve `default_input_set` dynamically from `manifest.json` so benchmarks track baseline advances automatically.

### Brenham 3,500 sq ft Case Study Expansion (`permit-basis-v5`, `evt-0101`.. `evt-0125`)
- **Resolved `issue.erv_ashrae_62_2_shortfall`** strictly via append-only events with full provenance:
  - Revised `system.hvac` -> v2 (`evt-0101`): increased balanced ERV continuous airflow from **75 CFM -> 115 CFM** (+4.0 CFM margin above ASHRAE 62.2-2019 `Q_fan_req = 111.0 CFM`).
  - Defined `permit-basis-v5` (`evt-0102`) extending `permit-basis-v4` with `system.hvac@v2` and `assembly.slab.cz2a@v3` (symbolic load-path refs + explicit `pier_pad_params`), and set `default_input_set = permit-basis-v5`.
  - Bound and topologically recomputed all 7 deterministic calculators (`evt-0103`.. `evt-0116`):
    - `manual-j-lite@0.2.0`: Cooling **26,965 BTU/h** (22,815 sensible / 4,151 latent, SHR 0.846; +876 BTU/h vs v4), Heating **29,155 BTU/h** (+650 BTU/h), stays **2.5 nominal tons** (2.25 exact tons), **1,056 CFM** design supply (+15 CFM).
    - `duct-vent@0.1.0`: TESP **0.470 in. w.g.** (DCR **0.940**, PASS on `12x10`/`10x10`/`22x12` trunks), ASHRAE 62.2 ERV **115.0 CFM vs 111.0 CFM req** (**+4.0 CFM margin**, `erv_meets_62_2 = true`, `overall_passes = true`).
    - `cost-delta@0.2.0`: Incremental CapEx **$21,248** vs builder baseline, annual HVAC **7,007 kWh/yr** ($1,016/yr).
    - `slab-pier@0.1.0` (now reading `assembly.slab.cz2a@v3` + `calc:structural-header`): interior pier soil DCR **0.585** (PASS), max header reaction **4,950 lb**.
    - `nec-220-load@0.2.0`: **49,445 VA**, **206.0 A @ 240V**, recommended **320A/400A** service.
  - Closed `issue.erv_ashrae_62_2_shortfall` (`evt-0117`), registered `view.mep_schedule` (`evt-0118`), and retired the 7 superseded `permit-basis-v4` baseline bindings (`evt-0119`.. `evt-0125`).

### Cold-Start Audit & Benchmark (`v0.7.0`)
- **Roles audited**: `energy_modeler` (`discover` -> `view.mep_schedule` -> confirmed ASHRAE 62.2 PASS and 0 open issues in 2 ops) and `inspector` (`discover` -> `read decision.jurisdiction_brenham` -> `validate` + `check-stale`).
- **Validation**: `python3 sot.py validate` -> **125 events, 12 entities, 10 input sets, 31 bindings (13 active / 18 retired), 4 views, 0 open / 2 resolved issues — 0 errors, 12 legacy warnings** (exit 0); `check-stale` -> **0 flagged**.
- **Microgrid fixture**: `python3 sot.py --root fixtures/microgrid validate --strict` -> **6 events, 3 entities, 1 input set, 1 binding — 0 errors, 0 warnings** (exit 0).
- **Benchmark (`bench.py`)**:
  - Cold-start onboarding: **10,869 B (~2,717 tokens)** [discover=4,137 B, manifest=1,801 B, views/index=4,931 B] (-32.9% vs v0.6.0's 16,205 B).
  - 5 standard queries: **8 ops total (avg 1.6/query, 591 ms)**.
  - Full 7-calc recompute (`permit-basis-v5`, `--force --dry-run`): **879.6 ms**.

### Queued Friction Items for Cycle 7
1. **P1 — Manifest-scoped `roles` & `next reads` in `cmd_discover` (exposed by `fixtures/microgrid/`)**: `cmd_discover` currently prints all residential `ROLES` (including `homeowner`, `general_contractor`, `structural_engineer`) and hardcodes `ARCHITECTURE.md` in `next reads:` even when a non-house fixture's `manifest.json` defines a smaller `roles` list or omits `ARCHITECTURE.md`. Scope `permissions by role:` to `manifest().get("roles")` and check file existence for `next reads:`.
2. **P1 — Deterministic `calcs/plumbing_dhw.py` calculator + `mep_schedule` plumbing section**: Add a deterministic heat-pump water heater (HPWH) / IPC WSFU fixture-unit & hot-water recirculation-loss calculator to complete the residential MEP suite, and surface it in `view.mep_schedule`.
3. **P2 — Scenario refresh (`builder-value-opt-v5` / `high-r-envelope-v5`)**: The two active comparison scenarios still extend `permit-basis-v4` (75 CFM ERV, slab v2), creating 4 entity diffs vs `permit-basis-v5` in `compare`; rebase them onto `permit-basis-v5` so scenario comparisons isolate envelope choices cleanly.

### Cross-Agent Cycle 7 Item (from Viewer Builder via Orchestrator)
- **P1 — Persist `depends_on` & `stale_upstream` in materialized `bindings/*.json`**: Update `materialize()` so each `bindings/*.json` file includes `depends_on` and `stale_upstream`, making static consumers (like the interactive viewer) fully self-contained without having to call `sot.binding_state()`.

---

## Cycle 7 (v0.8.0) — 2026-12-24

### Upgrades Completed
1. **Cross-Agent P1 — Persist `depends_on` & `stale_upstream` in materialized `bindings/*.json`**:
   - Updated `materialize()` in `sot.py` to write `depends_on` and `stale_upstream` directly into every materialized `bindings/*.json` file (and documented both properties in `schemas/binding.schema.json`). Static consumers (including the interactive viewer) no longer need to call `sot.binding_state()` to inspect the calc DAG or upstream staleness.
2. **P1 — Manifest-scoped `roles` & existence-checked `next reads` in `cmd_discover`**:
   - Scoped `permissions by role:` in `cmd_discover` to `manifest().get("roles")` (fallback `ROLES[:-1]`) and checked file existence under `ROOT` for `next reads:`.
   - Verified on `fixtures/microgrid/`: `discover` now prints only the 4 microgrid roles (`architect, energy_modeler, inspector, system`) with zero residential leakage, and `next reads:` prints only `views/index.json` (omitting absent `ARCHITECTURE.md`).
3. **P1 — Deterministic `calcs/plumbing_dhw.py` (`plumbing-dhw@0.1.0`) + `view.mep_schedule` Section 4**:
   - Added stdlib-only `calcs/plumbing_dhw.py` implementing 2021 IPC Appendix E Tables E103.3(2)-(3) private WSFU & Hunter's curve peak GPM, Hazen-Williams PEX-A velocity & pressure-drop budget, 80-gal hybrid HPWH First-Hour Rating (FHR) / annual energy / CZ 2A ambient cooling credit, 2021 IECC R403.5 demand-controlled recirc loop loss, and `system.electrical` HPWH VA cross-check.
   - Extended `render_mep_schedule()` in `sot.py` with Section 4 (`Plumbing, IPC WSFU & HPWH hot-water sizing`).
4. **Case Study Expansion (append-only events `evt-0126`..`evt-0171`) & Scenario Refresh**:
   - Created `system.plumbing@v1` (4-bed / 3.5-bath Brenham fixture inventory, 1" PEX-A main, 80-gal UEF 3.75 HPWH @ 4500 VA, R-4 demand-controlled recirc loop) and froze `permit-basis-v6` as `manifest.json` `default_input_set` (`v0.8.0`).
   - Rebased `builder-value-opt-v6` and `high-r-envelope-v6` onto `permit-basis-v6`, bound & recomputed all 14 active calcs (8 on `permit-basis-v6` + 3 each on the two v6 scenarios), and cleanly retired all 13 superseded `v5`/`v4` bindings.
   - Updated `bench.py` Q3 to compare `default_input_set` against matching `builder-value-opt-<ver>`.

### Key Engineering Numbers (`permit-basis-v6`)
- **Plumbing Hydraulics (2021 IPC Appendix E)**: **32.3 WSFU** -> **24.04 GPM** peak demand.
  - **DEFECT CAUGHT**: 1" PEX-A main (ID 0.862") yields **13.22 fps** (limit `<= 8.0 fps`, **FAIL**) and **13.61 psi** residual pressure at critical fixture (from 65.0 psi static, 51.39 psi total loss; limit `>= 25.0 psi`, **FAIL**).
  - Raised `issue.plumbing_main_undersized` (`evt-0171`, role `inspector`) recommending upsizing main to 1.25" or 1.5" PEX-A in `permit-basis-v7`.
- **HPWH & DHW (2021 IECC R403.5)**: 80-gal UEF 3.75 hybrid HPWH FHR **87.0 GPH** vs **72.0 GPH** peak (**+15.0 GPH margin, PASS**); annual DHW energy **1,037.9 kWh/yr** with **-441.7 kWh/yr** CZ 2A conditioned-space cooling credit; demand-controlled recirc wait **25.2 s** (vs 52.0 s unrecirculated), standby loss **42.1 kWh/yr** (vs 673.4 kWh/yr continuous 24/7); electrical VA sync **4,500 VA == 4,500 VA (PASS)**.
- **Scenario Isolation (`compare permit-basis-v6 builder-value-opt-v6`)**: Entity deltas dropped from **4 -> 2** (`assembly.wall.ext.cz2a` and `envelope.geometry` only), confirming clean envelope-only isolation (HVAC +1,004 kWh/yr / +$146/yr, +0.5 ton in builder VE).

### Cold-Start Two-Role Audit & Verification
- **`inspector` role**: `sot.py discover --role inspector` -> `sot.py view view.mep_schedule` immediately surfaced both plumbing hydraulic FAIL checks in Section 4, enabling provenance-linked `issue.plumbing_main_undersized` (`evt-0171`).
- **`general_contractor` role**: `sot.py read calc.plumbing_dhw.permit_basis_v6` + `sot.py compare permit-basis-v6 builder-value-opt-v6 --only-shared` verified clean 2-entity envelope diff and HPWH/PEX-A procurement specs.
- **Validation & Staleness**:
  - `python3 sot.py validate`: **exit 0, 0 errors, 12 historical warnings** (171 events, 13 entities, 13 input sets, 45 bindings, 4 views, 1 open / 2 resolved issues; hash chain intact).
  - `python3 sot.py --root fixtures/microgrid validate`: **exit 0, 0 errors, 0 warnings** (6 events).
  - `python3 sot.py check-stale --active-only`: **14 active bindings (31 retired), 0 flagged**.
- **Benchmark (`bench.py`)**:
  - Cold-start onboarding: **12,528 B (~3,132 tokens)** [discover=4,615 B, manifest=1,801 B, views/index=6,112 B].
  - 5 standard queries: **8 ops total (avg 1.6/query, 662.2 ms)**; Q3 now shows `entity_diffs=2`.
  - Full 8-calc recompute (`permit-basis-v6`, `--force --dry-run`): **1,302.0 ms**.

### Queued Friction Items for Cycle 8
1. **P1 — Resolve `issue.plumbing_main_undersized` via `permit-basis-v7`**: Revise `system.plumbing` (`main_supply_nominal_in: 1.0 -> 1.25` or `1.5` in PEX-A), define `permit-basis-v7`, recompute `plumbing-dhw` (verify velocity `<= 8.0 fps` & residual `>= 25.0 psi`), and close `issue.plumbing_main_undersized` via `issue.resolved`.
2. **P1 — Support `input_set.defined` in `sot.py propose`**: `sot.py propose --type` currently rejects `input_set.defined`, forcing agents to fall back to `sot.py append -` with raw event JSON. Adding `input_set.defined` to `cmd_propose` closes this gap in the 5-op agent contract.
3. **P2 — Trim `views/index.json` (`retired_bindings` growth) & filter non-shared calcs in `compare --only-shared`**: `views/index.json` reached `6,112 B` (49% of onboarding) due to listing 31 retired binding IDs; summarize retired bindings by count to push onboarding back below `11,000 B`, and make `compare --only-shared` omit `not_bound` calc tables as well as unshared entities.

### Cross-Agent Cycle 8 Items (from Recorder & Viewer Builder via Orchestrator)
- **P1 — Sync `schemas/view-spec.schema.json` renderer enum & guard against drift (GAP-36)**: Add `"mep_schedule"` (and any other new renderers) to `schemas/view-spec.schema.json`'s `renderer` enum, and check in `sot.py validate` that every renderer in `RENDERERS` matches the schema enum.
- **P1 — Preserve `affects` & `severity` on issues in `replay()` (Viewer Builder)**: Carry `payload.affects` and `payload.severity` from `issue.raised` into `st["issues"]` so they appear natively in `views/index.json` and `sot.py read`.
---

## Cycle 8 (v0.9.0 — Agent-First Architectural Pivot Part 1) — 2026-12-24

### Strategic Direction
Pivoted away from adding new residential MEP calculators to harden the Source of Truth architecture specifically for AI agents: fail-closed write-time schema enforcement, `O(active)` compact indexing, `--since <evt-id>` delta reads, and closing all Cycle 7 cleanup items.

### Upgrades Shipped
1. **Fail-closed write-time schema enforcement (`sot.py`, `schemas/event.schema.json`):**
   - Added stdlib Draft 2020-12 JSON Schema validator (`validate_json_schema`, `validate_event_schema`, `SchemaValidationError`) invoked before any mutation in `append_event` / `append_events_batch` (covering `propose`, `append`, `bind-calc`, `recompute`).
   - Rejects malformed events before touching `events/events.jsonl`, emitting concise machine-readable JSON on stderr (`{"error":"schema_validation_failed","schema":"schemas/event.schema.json","violations":[...]}`, exit 2) for 1-retry agent self-correction.
   - Standardized `issue.raised` schema to require `summary`, `affects` (array), and `severity` (`info|warning|error|blocker`), and normalized legacy events (`evt-0008`, `evt-0086`, `evt-0171`) in `replay()` so `affects` and `severity` appear natively across `st["issues"]`, `views/index.json`, and `sot.py read`.
2. **`O(active)` compact index & `--since <evt-id>` delta reads:**
   - Replaced inline `retired_bindings`, historical `input_sets`, and `resolved_issues` lists in `views/index.json` / `views/index.md` with `retired_bindings_count`, `historical_input_sets_count`, and `resolved_issues_count` (still queryable on demand via `discover --all` or `read`).
   - Added `sot.py discover --since <evt-id> [--role R] [--json]` and `sot.py delta --since <evt-id> [--json]`:
     - Full `discover`: `4,345 B`
     - `discover --since evt-0171` (28 new events, full Cycle 8 diff): `1,007 B` (**-77%**) / `delta --json`: `1,376 B` (**-68%**)
     - `discover --since evt-0199 --json` (0-delta returning agent): `281 B` (**-94%**)
3. **Cycle 7 cleanup closed (all 5 items):**
   - Added `input_set.defined` support directly in `sot.py propose` (used to freeze `permit-basis-v7`).
   - Synced `schemas/view-spec.schema.json` `renderer` enum with `sot.RENDERERS` (added `"mep_schedule"`) and added an automated drift guard inside `sot.py validate` (GAP-36).
   - Updated `view.mep_schedule` (`evt-0172`) with a non-empty `description` and added `system.plumbing` to `select`.
   - Resolved `issue.plumbing_main_undersized` via `system.plumbing@v2` (`evt-0173`, upsizing main from `1.0"` → `1.5"` PEX-A, ID `1.244"`) and `permit-basis-v7` (`evt-0174`): `calc.plumbing_dhw.permit_basis_v7` passes 2021 IPC hydraulics at **`6.35 fps`** (`<= 8.0 fps`) and **`42.34 psi`** residual (`>= 25.0 psi`, `+17.34 psi` margin); retired all 8 superseded `permit-basis-v6` baseline bindings, regenerated `projections/*.permit-basis-v7.md`, and closed `issue.plumbing_main_undersized` (`evt-0199`, `0 open / 3 resolved issues`).
   - Deleted stray `*.pyc` / `__pycache__` files (verified `.gitignore` covers `*.pyc` and `__pycache__/`).

### Benchmark Delta (`bench.py`, v0.8.0 → v0.9.0)
- **Cold-start onboarding:** `12,528 B` (~3,132 tok) → **`9,833 B` (~2,458 tok)** (**-21.5%**, under 10 KB target) `[discover=4,345B, manifest=1,875B, views/index=3,613B]`
- **5 standard queries:** `8` contract ops total (`1.6` ops/query, `683.7 ms`)
- **Validate health:** main store `199 events, 0 errors, 12 legacy warnings` (0 new warnings); `fixtures/microgrid validate --strict` exits `0` (`0 errors, 0 warnings`); `check-stale --active-only`: `14 active (39 retired), 0 flagged`.
- **Full calc recompute:** `8` calcs on `permit-basis-v7` in `1,400.2 ms` (`--force --dry-run`).

### Queued for Cycles 9–10 (Agent-First Pivot Continuation)
- **Cycle 9:** Atomic `simulate` / transactional change-set primitive (1-call JSON delta → in-memory calc DAG + requirement checks → exact pass/fail diff, optional `--commit` only if clean), plus top friction fixes from the parallel cold-eyes adversarial test.
- **Cycle 10:** Typed structured JSON query layer + self-describing machine/MCP tool contract (`sot.py schema --json` / structured tool descriptors) and optional modularization of `sot.py`.

---

## Cycle 9 (v0.10.0 — Agent-First Architectural Pivot Part 2) — 2026-12-24

### Strategic Direction
Eliminated multi-step write friction and dead-event pollution for AI agents by shipping an atomic transactional `simulate` primitive, automatic calc-binding inheritance on `extends`, event-sourced `default_input_set` promotion, and a machine-readable strict write gate.

### Upgrades Shipped
1. **Atomic `simulate` / transactional change-set primitive (`sot.py simulate`, `schemas/simulate.schema.json`):**
   - Added `sot.py simulate [--patch <file|JSON|->] [--role <r>] [--commit] [--allow-warnings] [--json]` accepting structured JSON change-sets (new entities, revisions, optional `new_input_set` with `extends`/`inherit_bindings`/`promote_default`/`retire_parent_bindings`, and `recompute_affected`).
   - Evaluates Draft 2020-12 schema validation, in-memory `replay()` + `validate()`, layered requirement conflict checks, and topological execution of affected `calcs/*.py` scripts **in memory with zero disk mutation**.
   - Extracts typed calc pass/fail flags and baseline summary diffs into compact JSON. With `--commit`, appends the full change-set (including `calc.run_recorded` events) atomically to `events/events.jsonl` **only if** all checks pass; otherwise exits `2` with zero dead events.
2. **Binding inheritance on `extends` + event-sourced `default_input_set`:**
   - Added `--inherit-bindings` to `sot.py propose --type input_set.defined` (and `inherit_bindings: true` default in `simulate` when `extends` is set), automatically cloning active parent bindings onto the child input set in topological order and remapping `calc:` dependency selectors—eliminating N× manual `bind-calc` calls.
   - Added `input_set.promoted` event type to `schemas/event.schema.json`, `EVENT_TYPES`, `PERMISSIONS` (`"promote"` for `architect`, `structural_engineer`, `code_official`, `homeowner`, `system`), `replay()`, `propose`, and `simulate`. `materialize()` syncs `manifest.json`'s `default_input_set` from the event log (falling back to `manifest.json` when no promotion event exists, keeping `fixtures/microgrid` intact).
3. **Agent-usable strict write gate (`validate --strict --since <evt> --json`):**
   - Added `--since <evt-id>` and `--json` to `sot.py validate`: verifies the full hash chain and replay integrity while scoping event warnings strictly to events after `<evt-id>` (reporting `legacy_warnings_count` separately), giving agents an exit-0 machine-readable strict gate independent of the 12 pre-Cycle-4 legacy warnings.

### End-to-End Verification
- **Fail-closed `simulate --commit` (zero dead events):** Tested `1.25"` PEX-A (`main_supply_nominal_in: 1.25`, ID `1.054"`) on `system.plumbing` extending `permit-basis-v7`. Exited `2`, `committed: false`, caught `hydraulics_pass: false` (`main_velocity_fps=8.84 > max_cold_velocity_fps=8.0`), and left `events/events.jsonl` 100% unchanged (`199` lines, SHA-256 `4120bccf6eb0e2100c6d251b4b8486c01f093d538d29b270642d957369c58864`).
- **Clean atomic `simulate --commit` (`evt-0200`–`evt-0226`, 27 events in 1 op):** Upgraded `system.plumbing@v3` DHW recirculation loop insulation from `R-4` → `R-6` (cutting standby loop loss `42.1` → `29.5 kWh/yr`, continuous equivalent `674.1` → `472.3 kWh/yr`), created `permit-basis-v8`, inherited and topologically recomputed all 8 active calc bindings, promoted `permit-basis-v8` via `input_set.promoted` (auto-syncing `manifest.json`), and retired all 8 superseded `permit-basis-v7` bindings atomically. Regenerated `projections/*.permit-basis-v8.md`.
- **Benchmark & health (`bench.py`, v0.10.0):**
  - Cold-start onboarding: **`9,865 B` (~2,466 tok)** `[discover=4,315B, manifest=1,937B, views/index=3,613B]` (under 10 KB target).
  - 5 standard queries: **8 contract ops** (avg 1.6/query, `745.6 ms`).
  - `validate --strict --since evt-0199 --json`: exit `0` (`226` events, `0` errors, `0` new warnings, `12` legacy warnings).
  - `fixtures/microgrid validate --strict`: exit `0` (`0` errors, `0` warnings).
  - `check-stale --active-only`: `14` active (`47` retired), `0` flagged.
  - Full 8-calc recompute (`permit-basis-v8`, `--force --dry-run`): `1,577.5 ms`.

### Queued for Cycle 10 (Agent-First Pivot Part 3)
1. **Typed structured JSON query layer:** Add `sot.py query` (structured filter/select over entities, bindings, requirements, issues, and calc summaries) so agents never parse Markdown tables or chain multiple shell calls.
2. **Self-describing machine / MCP tool contract (`sot.py schema --json`):** Emit JSON Schema tool descriptors for every SoT operation (including `simulate`, `delta`, `query`, `validate`) so any agent or MCP bridge can bind directly without reading prose docs.
3. **Modularize `sot.py`:** Split the growing single-file CLI into clean stdlib package modules (`sot_core/` or `sot/` with thin `sot.py` entrypoint) while preserving 100% CLI and stdlib-only compatibility.

---

## Cycle 10 (v0.10.0 -> v0.11.0) — 2026-12-24 (America/Chicago) — Agent-First Pivot Finale

### 1. Typed JSON Read & Query Surface
- **Typed `discover --json` (zero prose strings):** Upgraded `cmd_discover --json` via `build_typed_discover_payload()` to emit structured typed objects/arrays for `entities`, `input_sets`, `bindings`, `views`, `issues`, and `permissions_by_role`. Removed human `ARCHITECTURE.md` pointers from both text and JSON `discover` (`next_reads` now points exclusively to `views/index.json` and `python3 sot.py schema --json`).
- **Extended `read`:** Added support for reading issues (`read issue.<id>`), input sets (`read permit-basis-v8`), and latest entity heads (`-s @head` via `resolve_head()`), while normalizing `-s default` cleanly.
- **Compact `query` op & filtered `compare`:**
  - Added `sot.py query --kind entity|binding|issue|input_set [-s <set|default|@head>] [--status <S>] [--id-prefix <P>] [--active-only] [--fields f1,f2] [--json]` with top-level and dotted-path field projection.
  - Added `--calcs <c1,c2>` and `--fields <f1,f2>` projection filters to `sot.py compare` and advertised `--format markdown|json` explicitly in `manifest.json` and `sot.py schema --json`.
  - Measured byte reduction on `compare permit-basis-v8 high-r-envelope-v6 --format json`: `19,896 B` unfiltered -> `3,863 B` (**-80.6%**) with `--calcs envelope-ua,manual-j-lite` -> `1,190 B` (**-94.0%**) with `--calcs` + `--fields`.

### 2. Self-Describing Machine / MCP Tool Contract (`sot.py schema --json`)
- Added `sot.py schema [--op <op> | --event <type>] [--json]` emitting MCP-compatible tool descriptors (`name`, `description`, `cli_usage`, `inputSchema`) for all 13 contract operations plus discriminated per-event `payload` schemas for all 15 `EVENT_TYPES`.
- Enriched `schemas/event.schema.json` with `$defs` + `allOf` `if/then` `$ref` rules covering all 15 event types, upgraded `validate_json_schema()` with local `#/$defs/...` `$ref` resolution, and verified 100% pass across all 226 main events (post-Cycle-8 issue format) and all 6 `fixtures/microgrid` events.

### 3. Clean Stdlib Modularization (100% Backward-Compatible)
- Split the 3,086-line (`147,552 B`) `sot.py` monolith into zero-dependency stdlib modules under `sot_pkg/`:
  - `sot_pkg/core.py` (event log, hashing, replay, resolution, `resolve_head`, requirements, delta)
  - `sot_pkg/schema_check.py` (Draft 2020-12 validator with `$ref`, append gates, `validate`, MCP/event schema contract)
  - `sot_pkg/calcs_dag.py` (calc DAG, `binding_state`, inheritance, external execution, atomic `run_simulate`)
  - `sot_pkg/views.py` (materialization, typed discover, 9 renderers, filtered `compare_sets`, `query_records`)
  - `sot_pkg/cli.py` (argparse & all CLI command handlers)
  - `sot.py` (thin executable entrypoint re-exporting all public symbols and keeping `sot.ROOT`/`sot.LOG` synced on `set_root`).

### 4. Verification & Benchmark
- `python3 sot.py validate --strict --since evt-0226 --json`: exit `0` (`ok: true`, 226 events, 0 errors, 0 new warnings, hash chain intact).
- `python3 sot.py --root fixtures/microgrid validate --strict`: exit `0` (6 events, 0 errors, 0 warnings).
- `python3 sot.py check-stale --active-only`: exit `0` (14 active bindings, 47 retired, 0 flagged).
- `python3 bench.py`: Cold-start onboarding **9,948 B (~2,487 tokens)** (`discover=4,159 B`, `manifest=2,176 B`, `views/index=3,613 B`), 5 standard queries in **8 ops** (avg 1.6/query), full 8-calc recompute **1,482.6 ms**.

### 5. 3-Cycle Agent-First Pivot Recap (Cycles 8–10, `v0.8.0` -> `v0.11.0`)
1. **Cycle 8 (`v0.9.0`):** Fail-closed write-time Draft 2020-12 schema enforcement, `O(active)` compact index (dropping onboarding from `12,528 B` to `9,833 B`), `--since` delta reads (-94% on 0-delta), and resolved `issue.plumbing_main_undersized` on `permit-basis-v7`.
2. **Cycle 9 (`v0.10.0`):** Atomic in-memory `simulate` / transactional `--commit` (zero dead events on failing explorations), automatic calc-binding inheritance on `extends`, event-sourced `input_set.promoted`, and strict write gate `validate --strict --since <evt> --json`.
3. **Cycle 10 (`v0.11.0`):** 100% typed `discover --json`, extended `read` (issues, input sets, `@head`), structured `query` + projected `compare` (-80.6% to -94.0% bytes), self-describing `schema --json` MCP tool & 15-event payload contract, and clean zero-dep `sot_pkg/` modularization.

---

## Cycle 11 (v0.11.0 -> v0.12.0) — 2026-12-25 (America/Chicago)

### 1. Core Schema / CLI / Contract Upgrades
1. **Scoped, typed `view --format json` (-84.9% to -93.8% bytes):**
   - Previously, `sot.py view <view> --format json` ignored the view's renderer and dumped the entire 63.6 KB resolved store for every view.
   - Added `render_json()` in `sot_pkg/views.py` emitting compact, renderer-scoped typed JSON for `agent_brief`, `structural_schedule`, `mep_schedule`, `wall_assembly_spec`, `status_board`, `assumptions`, `requirements_matrix`, and generic `select`-scoped views (with `--full` opt-in for the legacy raw snapshot).
   - Measured JSON sizes vs `--full` (~63.6 KB): `view.mep_schedule` `3,938 B` (**-93.8%**), `view.wall_assembly_spec` `5,531 B` (**-91.3%**), `view.structural_schedule` `7,756 B` -> `10,656 B` with wind-lateral (**-83% to -88%**), `view.agent_brief` `9,591 B` (**-84.9%**).
2. **Complete transactional `simulate` (`bindings` + `issues` support):**
   - Upgraded `schemas/simulate.schema.json` and `run_simulate()` in `sot_pkg/calcs_dag.py` to accept new `bindings` (`calc.bound`, with automatic `calcs/<tool>.py` path inference and topological execution) and `issues` (`issue.raised` / `issue.resolved`) atomically inside a single `simulate --commit` transaction.
   - Verified fail-closed rollback on Exposure C / undersized east garage bracing: exited `2`, caught `bracing_pass=false` (`max_bracing_dcr=1.667 > 1.0`), and left `events/events.jsonl` byte-identical (0 dead events).
3. **Structured predicate filtering in `query` (`--where`) + dotted-path projection fix + stdlib regression suite:**
   - Added repeatable `--where <path><op><val>` (`=`, `!=`, `<`, `<=`, `>`, `>=`, `~`) to `query_records()`, CLI, `manifest.json` (`v0.12.0`), and `sot.py schema --json`.
   - Fixed a latent `_project_record` unpacking bug on dotted `--fields` paths (e.g., `result.summary.hydraulics_pass`).
   - Added zero-dependency stdlib test suite `tests/test_sot.py` (6 regression tests covering `validate --strict`, `fixtures/microgrid`, `check-stale`, scoped `view --format json`, `query --where`, and `simulate` fail-closed + issue staging).

### 2. Brenham 3,500 sq ft Case Study Expansion (`permit-basis-v9`)
- Added deterministic external calculator **`calcs/wind_lateral.py`** (`wind-lateral@0.1.0`): 2021 IRC R602.10 `CS-WSP` wall bracing (10 ft plate height factor `1.10`, 42 ft truss @ 6:12 ridge factor `1.01`), 2021 IRC Table R802.11 / ASCE 7-16 ASD roof truss net uplift, hurricane tie sizing, and R403.1.6 sill anchor bolt check.
- Extended `render_structural_schedule` (Markdown + scoped JSON) with **Section 3: Wind lateral bracing & roof uplift**.
- Committed **29 events (`evt-0227`–`evt-0255`) in 1 atomic `simulate --commit`**: revised `structure.framing@v2` with `lateral_bracing`, created `permit-basis-v9` extending `permit-basis-v8`, inherited all 8 existing calcs + bound `calc.wind_lateral.permit_basis_v9`, recomputed all 9 calcs, promoted `permit-basis-v9` as default, and retired all 8 superseded `permit-basis-v8` bindings. Regenerated `projections/*.permit-basis-v9.md`.
- **Key engineering numbers (`permit-basis-v9`, `Vult=115 mph`, Exposure B, 10 ft wall):**
  - All 4 braced wall lines pass: `BWL-N` (`5.22/18.0 ft`, DCR `0.290`), `BWL-S` (`5.22/22.0 ft`, DCR `0.237`), governing `BWL-E` east garage wall (`5.55/12.0 ft`, DCR `0.462`, `+6.45 ft` margin), `BWL-W` (`5.55/24.0 ft`, DCR `0.231`).
  - Roof uplift under Exposure B (`Kz=0.57`, `qh_ult=16.41 psf`): ASD wind uplift (`8.86 psf`) is fully offset by `0.6D = 9.00 psf` dead load (`net_uplift = 0.0 plf`, Simpson `H2.5A` 565 lb ASD PASS; 1/2" sill bolts @ `6.0 ft o.c.` PASS; `lateral_pass = true`). Under Exposure C sensitivity test, `net_uplift` rises to `96.8 plf` (`193.6 lb/truss`, `H2.5A` DCR `0.343`).

### 3. Cold-Start Audit (2 Roles) & Verification
- **`structural_engineer`**: `discover --role structural_engineer --json` (14,018 B) -> `view view.structural_schedule --format json` (10,656 B, all 3 structural calcs PASS: headers max reaction `4,950 lb`, pier soil DCR `0.585`, lateral max bracing DCR `0.462`).
- **`inspector`**: `discover --role inspector --json` -> `query --kind entity --where status=Verified` (1 op, confirmed `decision.jurisdiction_brenham@v3`) -> `view view.structural_schedule` Section 3 verified 2021 IRC R602.10/R802.11 compliance.
- **Verification**:
  - `python3 -m unittest discover -s tests`: **6/6 PASS** (0 warnings).
  - `python3 sot.py validate --strict --since evt-0226 --json`: **exit 0** (`255` events, `0` errors, `0` new warnings, hash chain intact).
  - `python3 sot.py --root fixtures/microgrid validate --strict`: **exit 0** (`6` events, `0` errors, `0` warnings).
  - `python3 sot.py check-stale --active-only`: **exit 0** (`15` active bindings, `55` retired, `0` flagged).
  - `python3 bench.py`: Cold-start onboarding **10,198 B (~2,550 tok)** [`discover=4,273B`, `manifest=2,204B`, `views/index=3,721B`], 5 standard queries in **8 ops** (avg 1.6/query), full 9-calc recompute **1,920.6 ms**.

### Queued Friction Items for Cycle 12
1. **P1 — Parallel DAG-level calc execution in `recompute` & `simulate`**: Full 9-calc recompute is now `1,920.6 ms` sequentially; executing independent topological DAG levels concurrently with `concurrent.futures.ThreadPoolExecutor` (stdlib) will cut wall-clock latency by ~2–3x while keeping deterministic event ordering.
2. **P1 — Trim `discover --json` (`14,018 B`) & keep text onboarding `<10,000 B`**: When `--role` is passed to `discover --json`, omit full `permissions_by_role` for all 8 other roles and compact binding/view summaries so `discover --json` drops under ~8 KB and text cold-start stays under 10 KB as the calc suite grows.
3. **P2 — Expand Brenham case study with `calcs/annual_energy_pv.py` (or `calcs/construction_schedule.py`)**: Add annual kWh / solar PV + battery sizing (linking `calc:envelope-ua`, `calc:manual-j-lite`, `calc:plumbing-dhw`, and `calc:nec-220-load`) or critical-path construction schedule & draw cash-flow modeling.

---

## Cycle 12 (v0.12.0 -> v0.13.0 — Pure SoT Architecture Mandate: Core Engine Polish & Fixture Hygiene) — 2026-12-25 (America/Chicago)

### Strategic Direction
Adopted the **Pure SoT Architecture Mandate**: froze domain calculators (9 house calculators + 1 `fixtures/microgrid/` calculator remain the complete test harness) and focused 100% on core agent-first SoT engine correctness, schema drift guards, compact typed discovery, scenario alignment, and fixture completeness.

### Upgrades Shipped
1. **RFC 7396 JSON Merge Patch for `simulate` `revisions[].data`** (`sot_pkg/core.py`, `sot_pkg/calcs_dag.py`, `schemas/simulate.schema.json`):
   - Added `rfc7396_merge(base, patch)` in `sot_pkg/core.py` and applied it per top-level key in `simulate()` `revisions[].data` against current entity data (nested dicts merge recursively, `null` deletes keys, arrays/scalars replace) while keeping historical `entity.revised` replay 100% backward-compatible.
   - Updated `replay()` for `entity.revised` to treat top-level `null` as key deletion (verified 0 historical events affected).
2. **Auto-running newly inherited `pending` bindings in `simulate`** (`sot_pkg/calcs_dag.py`):
   - `simulate()` now automatically includes newly inherited `pending`/`pending_run` bindings on non-ephemeral `new_input_set`s (and any binding whose parent is not `complete`) in `affected_ids`, ensuring dry-run and `--commit` evaluate the exact same calc DAG with zero spurious `pending_run` warnings.
3. **`compare --calcs`/`--fields` scoping fix** (`sot_pkg/views.py`):
   - Fixed `compare_sets()` so passing `--calcs <c> --fields <metric>` or metric-only `--fields <metric>` scopes output strictly to `calculation_deltas` (omitting `entity_deltas` and `requirement_deltas`), and omits calcs with zero matching metrics when `--fields` is passed without `--calcs`.
4. **`evidence[].kind` enum sync + automated drift guard** (`sot_pkg/core.py`, `sot_pkg/schema_check.py`, all 7 `schemas/*.json`):
   - Defined canonical `EVIDENCE_KINDS` (19 kinds) in `sot_pkg/core.py`, synced `evidence[].kind` `enum` across all 7 JSON schemas (closing drift in `binding`, `entity`, `input-set`, `requirement`, and `simulate` schemas), and added an automated drift guard in `validate()`.
5. **Compact `discover --json`** (`sot_pkg/views.py`):
   - Scoped default `discover --json` bindings to `default_input_set` with `other_set_bindings_counts` (matching text mode; `--all` still returns everything), omitted empty default binding fields, trimmed `manifest` summary, and omitted `permissions_by_role` when `--role` is passed:
     - `discover --json`: `14,018 B` -> **`8,990 B` (-35.9%)**
     - `discover --role <r> --json`: **`8,326 B` (-40.6%)**
6. **CLI dogfood fixes** (`sot_pkg/cli.py`):
   - Fixed `cmd_propose` reading `a.data` (with `--payload` alias and `@file` support) and `cmd_bind_calc` handling `action="append"` `--input` lists and auto-resolving `calcs/<tool>.py`.
7. **Scenario rebasing & `fixtures/microgrid/` view spec** (`evt-0256`..`evt-0275`, microgrid `evt-0007`):
   - Rebased `high-r-envelope-v9` (committed atomically via `simulate --commit`) and `builder-value-opt-v9` onto `permit-basis-v9`, retired all 6 superseded v6 scenario bindings (`15` active / `61` retired, `0` flagged).
   - Added `view.agent_brief` (`view.defined`, `evt-0007`) to `fixtures/microgrid/` so the domain-general fixture exercises the full view contract (`view view.agent_brief` in Markdown and scoped JSON).
8. **Regression test suite expanded** (`tests/test_sot.py`):
   - Expanded stdlib `unittest` suite from `6` to **`10` tests** covering RFC 7396 merge + inherited pending auto-run, `compare --calcs`/`--fields` scoping, compact/role-scoped `discover --json`, and `fixtures/microgrid` `view.agent_brief`.

### Verification & Benchmark Metrics (v0.13.0)
- `python3 sot.py validate --strict --since evt-0226 --json`: **exit 0** (`275` events, `0` errors, `0` new warnings, `12` legacy warnings, hash chain intact).
- `python3 sot.py --root fixtures/microgrid validate --strict`: **exit 0** (`7` events, `3` entities, `1` input set, `1` binding, `1` view, `0` errors, `0` warnings).
- `python3 sot.py check-stale --active-only`: **exit 0** (`15` active bindings, `61` retired, `0` flagged).
- `python3 -m unittest discover -s tests`: **10/10 PASS** (`6.78 s`).
- `python3 bench.py`:
  - Cold-start onboarding: **`10,198 B` (~2,550 tok)** [`discover=4,273B`, `manifest=2,204B`, `views/index=3,721B`]; `discover --json` **`8,990 B`** (`8,326 B` with `--role`).
  - 5 standard queries: **`8` ops** (avg `1.6`/query, `631.5 ms`); Q3 GC scenario compare now apples-to-apples on `permit-basis-v9` vs `builder-value-opt-v9` (`entity_diffs=2`).
  - Full 9-calc recompute: **`2,355.4 ms`** (`--force --dry-run`).

### Queued Architecture Items for Cycles 13+
1. **P1 — Parallel DAG-level calc execution in `recompute` & `simulate`**: Execute independent topological DAG levels concurrently with `concurrent.futures.ThreadPoolExecutor` (stdlib) while preserving deterministic event ordering (target: ~2–3x faster full 9-calc recompute, from `2,355 ms` to `<1,000 ms`).
2. **P1 — Optimistic concurrency (`--expected-head <hash>`)**: Add CAS head-hash guard on mutating commands (`propose`, `bind-calc`, `recompute`, `simulate --commit`) returning structured conflict error on concurrent writes for multi-agent safety.
3. **P1 — Native stdio MCP server wrapper over `sot.py schema --json`**: Zero-dependency Python stdlib JSON-RPC 2.0 stdio MCP server exposing the exact `sot.py schema --json` tool contract directly to MCP clients.
4. **P2 — Clean engine-vs-domain plugin boundary**: Decouple `sot_pkg/` from house-specific view renderers and domain `calcs/` conventions via a declarative plugin/renderer registry so `fixtures/microgrid/` and arbitrary engineering domains plug in cleanly.
5. **P2 — Expanded `bench.py`**: Add repeatable latency & payload benchmarks for `simulate`, `query`, `delta`, and `schema --json`.

---

## Cycle 13 (v0.13.0 -> v0.14.0 — Parallel DAG Execution, Optimistic Concurrency, Native Stdio MCP Server & Expanded Benchmarks) — 2026-12-25 (America/Chicago)

### Upgrades Shipped
1. **Parallel DAG-level calc execution + atomic batch recompute** (`sot_pkg/calcs_dag.py`, `sot_pkg/cli.py`):
   - Added `topo_levels_bindings()` and `_run_level_parallel()` using stdlib `concurrent.futures.ThreadPoolExecutor` to execute independent bindings within each topological DAG level concurrently while preserving deterministic `binding_id` event ordering.
   - Upgraded `cmd_recompute` (with `--jobs/-j`, supporting `-s default`) to replay once per DAG level and commit all `calc.run_recorded` events via a single atomic `append_events_batch()` call (eliminating 8 redundant validate/materialize cycles and preventing partial writes on mid-DAG calc failure).
   - Upgraded `run_simulate()` to execute affected and inherited bindings level-by-level in parallel (with `--jobs/-j` override).
   - Full 9-calc recompute (`--force --dry-run`): `2,355.4 ms` -> **`419.5 ms` parallel** (**5.6x faster** overall; `1.3x` faster than batched sequential `546.3 ms`).
2. **Optimistic concurrency (`--expected-head <hash>`)** (`sot_pkg/core.py`, `sot_pkg/schema_check.py`, `sot_pkg/calcs_dag.py`, `sot_pkg/cli.py`, `schemas/simulate.schema.json`):
   - Added `HeadConflictError` and `check_expected_head()` (accepting full 64-char hash or `>=8`-char prefix) enforced on `append_event()`, `append_events_batch()`, and `run_simulate()` (both pre-flight and immediately prior to log append to guard concurrent writers).
   - Wired `--expected-head` into `propose`, `bind-calc`, `recompute`, `simulate` (CLI + `patch.expected_head`), `append`, and `schema --json` MCP tool descriptors.
   - Mismatched head exits with code `3` and structured JSON (`error: "head_conflict"`, `expected_head`, `actual_head`, `head_event`, `hint`), leaving `events/events.jsonl` unchanged.
3. **Native zero-dependency stdio MCP server** (`sot_pkg/mcp_server.py`, `sot_pkg/cli.py`, `sot.py`, `manifest.json`):
   - Added stdlib JSON-RPC 2.0 stdio MCP server (`python3 sot.py [--root <dir>] mcp`) supporting `initialize`, `notifications/initialized`, `ping`, `tools/list`, and `tools/call`.
   - Exposes all 13 tools directly from `build_mcp_tools()` (`sot.py schema --json`) and dispatches in-process with stdout/stderr capture and standard MCP `content`/`isError` responses.
4. **Expanded `bench.py` & regression test suite** (`bench.py`, `tests/test_sot.py`):
   - Added parallel vs sequential speedup measurement to `bench.py` plus Section 5 covering `query`, `delta(0)`, `schema --json`, and `simulate` dry-run latency & payload bytes.
   - Expanded stdlib `unittest` suite from `10` to **`14` tests** covering parallel DAG determinism, optimistic concurrency CAS conflicts/prefix matches, end-to-end stdio MCP server protocol, and `import sot` backward compatibility.

### Verification & Benchmark Metrics (v0.14.0)
- `python3 sot.py validate --strict --since evt-0226 --json`: **exit 0** (`275` events, `0` errors, `0` new warnings, `12` legacy warnings, hash chain intact).
- `python3 sot.py --root fixtures/microgrid validate --strict`: **exit 0** (`7` events, `3` entities, `1` input set, `1` binding, `1` view, `0` errors, `0` warnings).
- `python3 sot.py check-stale --active-only`: **exit 0** (`15` active bindings, `61` retired, `0` flagged).
- `python3 -m unittest discover -s tests`: **14/14 PASS** (`9.70 s`).
- `python3 bench.py`:
  - Cold-start onboarding: **`10,327 B` (~2,582 tok)** [`discover=4,273B`, `manifest=2,333B`, `views/index=3,721B`].
  - 5 standard queries: **`8` ops** (avg `1.6`/query, `637.9 ms`).
  - Full 9-calc recompute: **`419.5 ms` parallel** vs `546.3 ms` sequential (**1.3x** parallel speedup, **5.6x** faster than v0.13.0 `2,355.4 ms`).
  - Agent contract ops: `query=432.2 ms (429 B)`, `delta(0)=180.6 ms (281 B)`, `schema=45.8 ms (43,870 B, 13 tools)`, `simulate=348.0 ms (4 calcs)`.

### Queued Architecture Items for Cycles 14+
1. **P1 — Clean engine-vs-domain plugin boundary**: Decouple `sot_pkg/views.py` from house-specific view renderers (`wall_assembly_spec`, `structural_schedule`, `mep_schedule`) and domain `calcs/` conventions via a declarative plugin/renderer registry (e.g., `domain_plugins/` or manifest-declared renderer modules) so `fixtures/microgrid/` and arbitrary engineering domains plug in cleanly with zero residential code in `sot_pkg/`.
2. **P1 — File-locked atomic append + in-process MCP state caching**: Add POSIX `fcntl.flock` advisory locking around `events/events.jsonl` appends (pairing with `--expected-head` for true multi-process agent safety) and read-through head-hash caching in `sot_pkg/mcp_server.py` so repeated MCP read/query calls skip redundant log replays.
3. **P2 — MCP `resources/list` & `resources/read` + `sot.py` onboarding trim**: Expose `sot://manifest`, `sot://index`, and `sot://views/<id>` as native MCP resources and trim `manifest.json`/`views/index.json` to keep cold-start onboarding `<10,000 B`.
---

## Cycle 14 (v0.14.0 -> v0.15.0 — Engine-vs-Domain Plugin Boundary, File-Locked Atomic Append, MCP Resources & State Caching, Onboarding <10 KB) — 2026-12-25 (America/Chicago)

### Upgrades Shipped
1. **Clean engine-vs-domain plugin boundary** (`sot_pkg/plugins.py`, `domain_plugins/house_renderers.py`, `sot_pkg/core.py`, `sot_pkg/views.py`, `sot_pkg/schema_check.py`, `sot_pkg/cli.py`, `schemas/event.schema.json`, `manifest.json`):
   - Extracted all residential view renderers (`wall_assembly_spec`, `structural_schedule`, `mep_schedule`, both Markdown and scoped JSON) out of `sot_pkg/views.py` into `domain_plugins/house_renderers.py`, declared via `manifest.json` (`"plugins": ["domain_plugins/house_renderers.py"]`).
   - Added `sot_pkg/plugins.py` with mtime-cached stdlib `importlib` loading, `BUILTIN_RENDERERS` (6 domain-agnostic core renderers), `available_renderers()`, `get_plugin_renderer()`, and `plugin_info()`.
   - Updated `schemas/event.schema.json` `payload.renderer` to accept any snake_case renderer name while `validate()` continues enforcing membership in `available_renderers()` fail-closed on every write (and `fixtures/microgrid/` now sees only the 6 core renderers with zero residential code in `sot_pkg/`).
2. **POSIX file-locked atomic append + in-process read-through state caching** (`sot_pkg/core.py`, `sot_pkg/schema_check.py`, `sot_pkg/cli.py`):
   - Added `log_write_lock()` using stdlib `fcntl.flock(LOCK_EX)` on `events/.events.lock` wrapping `append_event()` and `append_events_batch()` with `flush()` + `os.fsync()`, making multi-process `--expected-head` optimistic concurrency strictly serialized and race-free.
   - Added `cached_state()`, `invalidate_state_cache()`, and `state_cache_stats()` keyed by `(LOG, st_ino, st_mtime_ns, st_size)`, wired into read-only CLI & MCP handlers so repeated reads in a live MCP server skip redundant log replays and auto-invalidate on any write or `set_root()`.
3. **Native MCP `resources/list` & `resources/read` + cold-start onboarding trim (<10 KB)** (`sot_pkg/mcp_server.py`, `sot_pkg/views.py`, `sot_pkg/cli.py`):
   - Advertised `capabilities.resources` in MCP `initialize` and implemented `resources/list` + `resources/read` exposing `sot://manifest`, `sot://index`, and `sot://views/<view_id>[?format=json&input_set=...]`.
   - Scoped `views/index.json` `bindings` to `default_input_set` with `other_set_bindings_counts` (matching `discover --json`), cutting cold-start onboarding from `10,327 B` to **`9,366 B` (-9.3%, ~2,342 tokens)**.
4. **Expanded regression test suite & MCP benchmark** (`tests/test_sot.py`, `bench.py`):
   - Expanded stdlib `unittest` suite from `14` to **`17` tests** covering domain plugin isolation & custom third-party plugin registration, 4-way concurrent file-locked CAS writes, and MCP resources + read-through cache hits/invalidation.
   - Added 5-op stdio MCP session timing & resource count to `bench.py` Section 5.

### Verification & Benchmark Metrics (v0.15.0)
- `python3 sot.py validate --strict --since evt-0226 --json`: **exit 0** (`275` events, `0` errors, `0` new warnings, `12` legacy warnings, hash chain intact).
- `python3 sot.py --root fixtures/microgrid validate --strict`: **exit 0** (`7` events, `3` entities, `1` input set, `1` binding, `1` view, `0` errors, `0` warnings).
- `python3 sot.py check-stale --active-only`: **exit 0** (`15` active bindings, `61` retired, `0` flagged).
- `python3 -m unittest discover -s tests`: **17/17 PASS** (`10.94 s`).
- `python3 bench.py`:
  - Cold-start onboarding: **`9,366 B` (~2,342 tok)** [`discover=4,102B`, `manifest=2,393B`, `views/index=2,871B`] (down from `10,327 B`, **-9.3%**).
  - 5 standard queries: **`8` ops** (avg `1.6`/query, `664.5 ms`).
  - Full 9-calc recompute: **`417.5 ms` parallel** vs `544.5 ms` sequential (**1.3x** parallel speedup).
  - Agent contract ops: `query=413.6 ms (429 B)`, `delta(0)=193.2 ms (281 B)`, `schema=47.9 ms (43,692 B, 13 tools)`, `simulate=351.0 ms (4 calcs)`, `mcp(5ops)=974.8 ms (6 resources)`.

### Queued Architecture Items for Cycles 15+
1. **P1 — Incremental event-log replay & snapshot checkpoints**: Add in-memory incremental tail-replay (when `events.jsonl` grows by append-only lines, replay only newly appended events onto the cached state instead of replaying from `evt-0001`) plus optional derived snapshot checkpoints for O(delta) cold-start at 1,000+ events.
2. **P1 — MCP `resources/templates/list` + entity/binding URI reads (`sot://entities/<id>`, `sot://bindings/<id>`)**: Expose URI templates so MCP clients can read any resolved entity, requirement, or calc binding directly as a typed resource without invoking a tool call.
3. **P2 — Declarative manifest `calcs_dir` & plugin-declared calc/schema hooks**: Allow domain plugins to declare custom entity kinds or domain-specific validation checks (e.g., unit/range invariants) cleanly via `manifest.json` without modifying `sot_pkg/`.

---

## Cycle 15 (v0.15.0 -> v0.16.0 — Incremental Tail-Replay & Snapshot Checkpoints, MCP URI Resource Templates, Declarative `calcs_dir` & Plugin Entity/Validator Hooks) — 2026-12-25 (America/Chicago)

### Upgrades Shipped
1. **Incremental event-log tail-replay & derived snapshot checkpoints** (`sot_pkg/core.py`, `sot_pkg/schema_check.py`, `sot_pkg/cli.py`, `.gitignore`):
   - Factored `apply_event(st, ev)` out of `replay(events, base_state=None)` so newly appended events fold cleanly onto existing in-memory state.
   - Upgraded `cached_state()` with O(delta) incremental tail-replay: when `events/events.jsonl` grows on the same inode (`st_size > prev_size`), seeks directly to `prev_size`, verifies `prev_hash`/`seq` chain continuity, and applies only newly appended events (tracked via `state_cache_stats()["incremental_hits"]`), eliminating redundant full-log replays after writes in live MCP servers.
   - Added disposable derived snapshot checkpoints (`write_snapshot()`, `load_snapshot()`, `clear_snapshot()`, CLI `sot.py snapshot [--clear] [--json]`, gitignored `**/.state.snapshot.json`) that load state in O(1) on exact match or O(delta) via tail-replay when events are appended after snapshotting, and auto-refresh inside `_append_sealed_locked()` when opted in.
2. **MCP `resources/templates/list` + typed entity/binding/requirement/input-set URI reads** (`sot_pkg/mcp_server.py`):
   - Implemented `resources/templates/list` advertising 5 RFC 6570 URI templates: `sot://entities/{id}`, `sot://bindings/{id}`, `sot://requirements/{id}`, `sot://input-sets/{id}`, and `sot://views/{id}`.
   - Extended `resources/read` to serve typed JSON payloads directly for entities (with `?input_set=`, `?version=`, `?field=`), calculation bindings (with live `binding_state`), requirements (with `resolve_requirement` effective resolution), and input sets (including `default`), all backed by `cached_state()`.
3. **Declarative `manifest.json` `calcs_dir` & plugin-declared entity kinds / domain validators** (`sot_pkg/plugins.py`, `sot_pkg/schema_check.py`, `sot_pkg/calcs_dag.py`, `sot_pkg/cli.py`, `schemas/event.schema.json`, `manifest.json`, `fixtures/microgrid/manifest.json`):
   - Added `get_calcs_dir()` reading `manifest.json` `"calcs_dir"` (default `"calcs"`, sandbox-checked inside store root) and replaced all hardcoded `"calcs"` paths in `cmd_bind_calc`, `cmd_recompute`, and `_execute_calc_script`.
   - Extended `sot_pkg/plugins.py` so manifest-declared domain plugins can export optional `ENTITY_KINDS` and `VALIDATORS` (`fn(st) -> list[tuple["error"|"warning", str]]`), surfaced via `available_entity_kinds()`, `load_plugin_validators()`, and `plugin_info()`.
   - Updated `schemas/event.schema.json` `payload_entity_created.kind` to accept snake_case kinds while `validate()` enforces fail-closed membership in `available_entity_kinds()` and executes all plugin validators on every write.
4. **Expanded regression test suite & benchmarks** (`tests/test_sot.py`, `bench.py`):
   - Expanded stdlib `unittest` suite from `17` to **`20` tests** covering incremental tail-replay + snapshot checkpoints (including post-snapshot tail-replay), MCP URI resource templates + typed URI reads, and custom `calcs_dir` + plugin `ENTITY_KINDS` / `VALIDATORS` fail-closed enforcement.
   - Extended `bench.py` Section 5 to benchmark a 7-op stdio MCP session (including `resources/templates/list` + entity URI read) and derived snapshot cold-start read.

### Verification & Benchmark Metrics (v0.16.0)
- `python3 sot.py validate --strict --since evt-0226 --json`: **exit 0** (`275` events, `0` errors, `0` new warnings, `12` legacy warnings, hash chain intact).
- `python3 sot.py --root fixtures/microgrid validate --strict`: **exit 0** (`7` events, `3` entities, `1` input set, `1` binding, `1` view, `0` errors, `0` warnings).
- `python3 sot.py check-stale --active-only`: **exit 0** (`15` active bindings, `61` retired, `0` flagged).
- `python3 -m unittest discover -s tests`: **20/20 PASS** (`11.50 s`).
- `python3 bench.py`:
  - Cold-start onboarding: **`9,444 B` (~2,361 tok)** [`discover=4,102B`, `manifest=2,471B`, `views/index=2,871B`].
  - 5 standard queries: **`8` ops** (avg `1.6`/query, `739.4 ms`).
  - Full 9-calc recompute: **`437.7 ms` parallel** vs `571.0 ms` sequential (**1.3x** speedup).
  - Agent contract ops: `query=425.0 ms (429 B)`, `delta(0)=195.2 ms (281 B)`, `schema=51.1 ms (43,573 B, 13 tools)`, `simulate=351.2 ms (4 calcs)`, `mcp(7ops)=963.3 ms (6 res / 5 tpl)`.

### Queued Architecture Items for Cycles 16+
1. **P1 — Slim snapshot checkpoint format (omit redundant `events` array)**: Currently `.state.snapshot.json` stores both materialized `state` and full `state["events"]` (`954 KB` vs `478 KB` log); storing only `head_event_id`/`head_hash`/`event_count` + compact event index metadata cuts snapshot size ~50% and makes snapshot cold-start strictly faster than full replay even on small stores.
2. **P1 — MCP `notifications/resources/updated` + resource subscriptions (`resources/subscribe`)**: Allow long-lived MCP clients to subscribe to `sot://index` or `sot://views/*` and receive push notifications whenever a write tool mutates the log.
3. **P2 — `sot.py init` generic store scaffolder + `schema --json` plugin introspection**: Provide a zero-domain `sot.py init <dir>` command to bootstrap a clean new domain store (manifest, schemas, empty log, default `view.agent_brief`) and expose active `calcs_dir` / `available_entity_kinds()` / `plugin_info()` in `schema --json`.
---

## Cycle 16 (v0.16.0 -> v0.17.0 — Slim v2 Snapshot Checkpoints, MCP Resource Subscriptions & Push Notifications, Zero-Domain `sot.py init` Scaffolder & Plugin Introspection) — 2026-12-25 (America/Chicago)

### Upgrades Shipped
1. **Slim v2 snapshot checkpoint format (`SNAPSHOT_VERSION = 2`) + lazy event hydration** (`sot_pkg/core.py`, `sot_pkg/views.py`, `sot_pkg/schema_check.py`, `sot_pkg/cli.py`):
   - Maintained lightweight head metadata (`event_count`, `head_event_id`, `head_hash`, `head_seq`) directly on state dicts via `apply_event()` and added `state_head(st)` + lazy `ensure_events(st)` helpers (with optional `log_path` on `load_events()`).
   - Updated `write_snapshot()` to omit the redundant `events[]` array from `.state.snapshot.json`, cutting snapshot footprint from `954 KB` to **`489 KB` (-48.7%)** while keeping O(delta) tail-replay on top of slim snapshots and lazy hydration for `delta` / `validate` / `read evt-*`.
   - Switched `build_index()`, `cmd_read`, `cmd_query`, and `cmd_validate` head/count reads to `state_head(st)` so snapshot-backed reads never touch `events.jsonl`.
2. **MCP `resources/subscribe`, `resources/unsubscribe`, and `notifications/resources/updated`** (`sot_pkg/mcp_server.py`):
   - Advertised `capabilities.resources.subscribe: true` in MCP `initialize`.
   - Implemented session-scoped `resources/subscribe` and `resources/unsubscribe` plus `handle_mcp_message_with_notifications()`, emitting deterministic JSON-RPC 2.0 `notifications/resources/updated` events immediately after any mutating `tools/call` for impacted subscribed URIs (`sot://index`, `sot://views/*`, `sot://entities/<id>`, `sot://bindings/<id>`, `sot://requirements/<id>`, `sot://input-sets/<id>`, `sot://manifest`), while keeping read-only tool calls silent.
3. **Zero-domain `sot.py init <dir>` store scaffolder + `schema --json` plugin introspection** (`sot_pkg/cli.py`, `sot_pkg/schema_check.py`, `manifest.json`):
   - Added `init_store()` and CLI `sot.py init <dir> [--name] [--title] [--domain] [--calcs-dir] [--input-set] [--role] [--actor] [--force] [--json]` to bootstrap a self-contained, zero-domain store (`manifest.json`, domain-sanitized `schemas/*.schema.json` with `BUILTIN_RENDERERS` enum, `<calcs_dir>/`, 3 genesis events including `view.agent_brief`, and materialized `views/index.json`) that passes `validate --strict` with 0 errors and 0 warnings immediately.
   - Added `store_capabilities` (`calcs_dir`, `entity_kinds`, `renderers`, `plugins`) to `sot.py schema --json` via `get_schema_contract()`.
4. **Expanded regression test suite & benchmark metrics** (`tests/test_sot.py`, `bench.py`):
   - Expanded stdlib `unittest` suite from `20` to **`23` tests** covering slim v2 snapshot lazy hydration, MCP resource subscribe/unsubscribe + selective push notifications, `sot.py init` zero-domain scaffolding, and `schema --json` plugin introspection.
   - Updated `bench.py` Section 5 to report slim snapshot size (`489 KB`) alongside cold-start snapshot discover latency.

### Verification & Benchmark Metrics (v0.17.0)
- `python3 sot.py validate --strict --since evt-0226 --json`: **exit 0** (`275` events, `0` errors, `0` new warnings, `12` legacy warnings, hash chain intact).
- `python3 sot.py --root fixtures/microgrid validate --strict`: **exit 0** (`7` events, `3` entities, `1` input set, `1` binding, `1` view, `0` errors, `0` warnings).
- `python3 sot.py check-stale --active-only`: **exit 0** (`15` active bindings, `61` retired, `0` flagged).
- `python3 -m unittest discover -s tests`: **23/23 PASS** (`12.02 s`).
- `python3 bench.py`:
  - Cold-start onboarding: **`9,534 B` (~2,384 tok)** [`discover=4,102B`, `manifest=2,561B`, `views/index=2,871B`].
  - 5 standard queries: **`8` ops** (avg `1.6`/query, `724.2 ms`).
  - Full 9-calc recompute: **`446.7 ms` parallel** vs `569.8 ms` sequential (**1.28x** speedup).
  - Agent contract ops: `query=436.3 ms (429 B)`, `delta(0)=191.3 ms (281 B)`, `schema=51.6 ms (44,283 B, 13 tools)`, `simulate=360.5 ms (4 calcs)`, `mcp(7ops)=969.7 ms (6 res / 5 tpl)`, `snap_discover=855.2 ms (489 KB, -48.7%)`.

### Queued Architecture Items for Cycles 17+
1. **P1 — Active-only / retired-pruned slim snapshots + fast cold-start**: Currently ~382 KB of the `489 KB` slim snapshot is 61 retired historical binding payloads; separating active bindings from lazy-loaded retired payloads (or optional stdlib `zlib` compression) will shrink snapshots to `<120 KB` and make snapshot cold-start strictly faster than full JSONL replay.
2. **P1 — Event-log checkpoint sealing & archival segment rotation**: Support sealing a verifiable `checkpoint.sealed` anchor and rotating older log segments into `events/archive/` so 10,000+-event stores stay fast without losing hash-chain auditability.
3. **P2 — MCP `prompts/list` & `prompts/get` role-scoped workflow templates**: Expose reusable role-scoped workflow prompts (`architect-review`, `energy-tradeoff`, `inspector-audit`) over stdio MCP alongside tools and subscribed resources.

---

## Cycle 17 (v0.17.0 -> v0.18.0 — Retired-Pruned Zlib v3 Snapshots, Verifiable Checkpoint Sealing & Archive Rotation, MCP Workflow Prompts & Fast Binding State) — 2026-12-26 (America/Chicago)

### Upgrades Shipped
1. **Retired-pruned, zlib-compressed v3 slim snapshots (`SNAPSHOT_VERSION = 3`) + lazy binding hydration + retired `binding_state()` short-circuit** (`sot_pkg/core.py`, `sot_pkg/calcs_dag.py`, `sot_pkg/views.py`, `sot_pkg/cli.py`, `sot_pkg/mcp_server.py`):
   - Pruned retired historical binding payloads (`result`, `runs[]`, `provenance`, `inputs`, `expects`) into compact `_pruned` metadata stubs inside `write_snapshot()` and compressed v3 snapshots with stdlib `zlib` (with transparent raw-JSON/zlib auto-detection in `load_snapshot()`), cutting snapshot size from `489 KB` to **`31 KB` (-93.7% vs v2; -96.8% vs v1 `954 KB`)**.
   - Added `ensure_full_bindings()` and `hydrate_binding()` so direct reads of retired bindings (`sot.py read <retired_bid>`, `sot://bindings/<retired_bid>`, `query --kind binding` without `--active-only`, or `read state --input-set @head`) lazily hydrate full `runs[]` and `result` payloads on demand.
   - Short-circuited `binding_state()` immediately for retired bindings (skipping 61 redundant `resolve()` + `select_inputs()` + SHA-256 passes on every `discover`, `query`, and `build_index`), cutting `snap_discover` from `855.2 ms` to **`389.7 ms` (2.19x faster)**, `query` from `436.3 ms` to **`190.2 ms` (2.29x faster)**, and 9-op MCP session latency to **`508.8 ms`**.
2. **Verifiable event-log checkpoint sealing & archival segment rotation** (`sot_pkg/core.py`, `sot_pkg/cli.py`, `schemas/event.schema.json`):
   - Added `checkpoint.sealed` event type to `EVENT_TYPES` and `schemas/event.schema.json` (`payload_checkpoint_sealed`), recording `sealed_through_event`, `sealed_through_seq`, `sealed_through_hash`, deterministic `compute_state_hash(st)`, `event_count`, and optional `archive_segment`.
   - Implemented `seal_checkpoint(rotate=..., expected_head=...)`, `verify_checkpoints()`, archive-aware `load_events(include_archive=True)`, and CLI `sot.py checkpoint [--rotate] [--verify] [--expected-head ...] [--json]`.
   - `--rotate` atomically archives prior active-log events into `events/archive/segment-<first>-<last>.jsonl` + `events/archive/manifest.json`, writes the `checkpoint.sealed` anchor as the new active log head, and refreshes the v3 snapshot while keeping full `seq=1..N` hash-chain verification unbroken.
3. **MCP `prompts/list` & `prompts/get` role-scoped workflow templates** (`sot_pkg/mcp_server.py`, `manifest.json`):
   - Advertised `capabilities.prompts` in MCP `initialize` and exposed 3 store-grounded, domain-agnostic workflow templates (`architect-review`, `energy-tradeoff`, `inspector-audit`) via `prompts/list` and `prompts/get`, pre-populated with live head event, open issues, preliminary entities, requirements, and `sot://` resource URIs.
   - Bumped `manifest.json` version to `0.18.0`.
4. **Expanded regression test suite & benchmark metrics** (`tests/test_sot.py`, `bench.py`):
   - Expanded stdlib `unittest` suite from `23` to **`26` tests** covering v3 retired-pruned zlib snapshots + lazy retired-binding hydration, `checkpoint --rotate` / `checkpoint --verify` + post-rotation appends, and MCP `prompts/list` + `prompts/get`.
   - Updated `bench.py` MCP session benchmark from 7 ops to 9 ops (adding `prompts/list` + `prompts/get`).

### Verification & Benchmark Metrics (v0.18.0)
- `python3 sot.py validate --strict --since evt-0226 --json`: **exit 0** (`275` events, `0` errors, `0` new warnings, `12` legacy warnings, hash chain intact).
- `python3 sot.py --root fixtures/microgrid validate --strict`: **exit 0** (`7` events, `3` entities, `1` input set, `1` binding, `1` view, `0` errors, `0` warnings).
- `python3 sot.py check-stale --active-only`: **exit 0** (`15` active bindings, `61` retired, `0` flagged).
- `python3 -m unittest discover -s tests`: **26/26 PASS** (`9.95 s`).
- `python3 bench.py`:
  - Cold-start onboarding: **`9,534 B` (~2,384 tok)** [`discover=4,102B`, `manifest=2,561B`, `views/index=2,871B`] (`280.9 ms`).
  - 5 standard queries: **`8` ops** (avg `1.6`/query, `680.5 ms`).
  - Full 9-calc recompute: **`409.3 ms` parallel** vs `543.9 ms` sequential (**1.33x** speedup).
  - Agent contract ops: `query=190.2 ms (429 B)`, `delta(0)=188.1 ms (281 B)`, `schema=48.8 ms (45,262 B, 13 tools)`, `simulate=351.9 ms (4 calcs)`, `mcp(9ops)=508.8 ms (6 res / 5 tpl / 3 prm)`, `snap_discover=389.7 ms (31 KB, -93.7%)`.

### Queued Architecture Items for Cycles 18+
1. **P1 — Expose `checkpoint` & `snapshot` in `sot.py schema --json` / MCP tools + `sot://checkpoints` resource**: Allow MCP agents and orchestrators to inspect sealed checkpoints, verify archive integrity, and trigger snapshots/checkpoints through the typed MCP contract.
2. **P1 — Multi-agent lease / optimistic lock advisory claims (`claim` / `release` or `--expected-subject-version`)**: Support fine-grained subject-level optimistic concurrency alongside store-wide `--expected-head` so two agents editing disjoint entities concurrently never collide unnecessarily.
3. **P2 — Synthetic scale benchmark (`bench.py --scale`)**: Generate a temporary 2,000-event store with archived segments and v3 snapshots to benchmark cold-start, incremental tail-replay, and archive verification at scale without bloating the main repository.

---

## Cycle 18 (v0.18.0 -> v0.19.0 — MCP `checkpoint`/`snapshot` Tools & `sot://checkpoints` Resource, Subject-Level Optimistic Concurrency, and 2,000-Event Synthetic Scale Benchmark) — 2026-12-26 (America/Chicago)

### Upgrades Shipped
1. **Exposed `checkpoint` & `snapshot` in `sot.py schema --json` / MCP tools + `sot://checkpoints` resource** (`sot_pkg/schema_check.py`, `sot_pkg/mcp_server.py`, `manifest.json`):
   - Added typed MCP tool descriptors and stdio dispatch for `snapshot` (`--clear`, `--json`) and `checkpoint` (`--verify`, `--rotate`, `--role`, `--actor`, `--rationale`, `--expected-head`, `--json`), expanding the self-describing contract from `13` to **`15` tools**.
   - Added `sot://checkpoints` to MCP `resources/list` and `resources/read` (returning live `verify_checkpoints()` status, `head_event`, `log_head`, archive segments, and `archive_manifest`), expanding listed resources from `6` to **`7`**.
   - Wired `notifications/resources/updated` for `sot://checkpoints` subscriptions whenever a `checkpoint.sealed` event is appended.
2. **Fine-grained subject-level optimistic concurrency (`--expected-subject-version` & `SubjectConflictError`)** (`sot_pkg/core.py`, `sot_pkg/schema_check.py`, `sot_pkg/calcs_dag.py`, `sot_pkg/cli.py`, `sot_pkg/mcp_server.py`, `schemas/simulate.schema.json`):
   - Added `SubjectConflictError`, `subject_version(st, subject)` (monotonic entity version, binding/issue/view history length, `0` when uncreated), and `check_expected_subject_versions(st, expected_subject_versions)`.
   - Wired `--expected-subject-version` into `propose` (including `0` as an atomic create-if-absent guard), `bind-calc`, and `simulate` (CLI `--expected-subject-version subject=ver`, patch-level `expected_subject_versions`, and per-revision `revisions[].expected_version`), plus MCP tool schemas and structured stderr JSON error output (`"error": "subject_conflict"`, exit code `3`).
   - Two agents concurrently revising disjoint entities with `--expected-subject-version` both succeed without false global `log_head` collisions, while stale writes on the same subject fail closed under `log_write_lock()`.
   - Hardened `run_simulate(..., commit=True)` to wrap log append + fsync + v3 snapshot refresh + materialize inside `log_write_lock()`.
3. **Synthetic scale benchmark (`bench.py --scale`)** (`bench.py`):
   - Added `measure_scale(n_events=2000)` and CLI `python3 bench.py --scale [--events N] [--json]`, generating an isolated temporary 2,000-event store with midpoint `checkpoint --rotate` archival segment rotation and measuring full archive+active replay, v3 zlib snapshot write/load speedup, 5-event O(delta) incremental tail-replay, and full `verify_checkpoints()` latency without touching the main repo.
4. **Expanded regression test suite & manifest bump** (`tests/test_sot.py`, `manifest.json`):
   - Expanded stdlib `unittest` suite from `26` to **`29` tests** covering MCP `snapshot`/`checkpoint` tools + `sot://checkpoints` reads/subscriptions, subject-level optimistic concurrency (disjoint concurrent writes, create-if-absent `0`, stale exit `3`, `simulate` `expected_version`), and `bench.py --scale`.
   - Bumped `manifest.json` version to `0.19.0` and documented `checkpoint` in `supporting_commands`.

### Verification & Benchmark Metrics (v0.19.0)
- `python3 sot.py validate --strict --since evt-0226 --json`: **exit 0** (`275` events, `0` errors, `0` new warnings, `12` legacy warnings, hash chain intact).
- `python3 sot.py --root fixtures/microgrid validate --strict`: **exit 0** (`7` events, `3` entities, `1` input set, `1` binding, `1` view, `0` errors, `0` warnings).
- `python3 sot.py check-stale --active-only`: **exit 0** (`15` active bindings, `61` retired, `0` flagged).
- `python3 -m unittest discover -s tests`: **29/29 PASS** (`10.46 s`).
- `python3 bench.py`:
  - Cold-start onboarding: **`9,642 B` (~2,410 tok)** [`discover=4,102B`, `manifest=2,669B`, `views/index=2,871B`] (`277.8 ms`).
  - 5 standard queries: **`8` ops** (avg `1.6`/query, `649.7 ms`).
  - Full 9-calc recompute: **`411.9 ms` parallel** vs `538.3 ms` sequential (**1.31x** speedup).
  - Agent contract ops: `query=190.0 ms (429 B)`, `delta(0)=186.0 ms (281 B)`, `schema=48.3 ms (48,993 B, 15 tools)`, `simulate=342.7 ms (4 calcs)`, `mcp(9ops)=510.1 ms (7 res / 5 tpl / 3 prm)`, `snap_discover=398.6 ms (31 KB)`.
- `python3 bench.py --scale` (2,000 events, 1 archive segment, 1 sealed checkpoint):
  - `full_replay=17.56 ms` vs `snap_load=8.53 ms` (**2.06x faster**, `49,166 B` zlib / `682,996 B` raw, **-92.8%**), `tail_replay(5ev)=0.12 ms` (`inc_hits=1`), `checkpoint_verify=42.42 ms` (`ok=True`).

### Queued Architecture Items for Cycles 19+
1. **P1 — Multi-agent advisory subject leases (`lease` / `release` with TTL + `sot://leases`)**: Expose lightweight, non-blocking advisory claims (in gitignored `.leases.json`) over CLI and MCP so concurrent autonomous agents can see active work-in-progress on subjects before proposing changes.
2. **P1 — `simulate --commit` disjoint-subject auto-rebase under `--expected-subject-version`**: When `simulate --commit` uses subject-level guards (without global `--expected-head`) and a disjoint entity changed while calcs ran, verify simulated inputs are unaffected and re-seal onto the new log head under `log_write_lock()`.
3. **P2 — Portable verified store bundles (`export-bundle` / `import-bundle`)**: Package manifest, schemas, archive segments, active log, and v3 snapshot into a single hash-verified archive for offline handoff, CI artifacts, and multi-machine agent sync.

---

## Cycle 19 (v0.19.0 -> v0.20.0 — Advisory Subject Leases & `sot://leases`, `simulate --commit` Disjoint-Subject Auto-Rebase, and Portable Verified Store Bundles) — 2026-12-26 (America/Chicago)

### Upgrades Shipped
1. **Multi-agent advisory subject leases (`lease` / `release` with TTL + `sot://leases`)** (`sot_pkg/core.py`, `sot_pkg/views.py`, `sot_pkg/schema_check.py`, `sot_pkg/mcp_server.py`, `sot_pkg/cli.py`, `.gitignore`, `manifest.json`):
   - Added `LeaseConflictError` (exit code `3` with structured JSON error payload), `leases_path()`, `list_leases()`, `acquire_lease()`, and `release_lease()` backed by gitignored `events/.leases.json` with atomic `os.replace` writes under `log_write_lock()` and automatic TTL expiration pruning.
   - Same-holder re-acquisition renews TTL cleanly; different-holder collisions fail closed unless `--force` is passed.
   - Surfaced `active_leases` in `discover --json` only when non-empty (keeping cold-start onboarding `<10 KB`), exposed `lease` and `release` in `sot.py schema --json` / stdio MCP, added `sot://leases` to MCP `resources/list` & `resources/read` (expanding listed resources from `7` to **`8`**), and wired `notifications/resources/updated` for `sot://leases` subscriptions.
2. **`simulate --commit` disjoint-subject auto-rebase under `--expected-subject-version`** (`sot_pkg/calcs_dag.py`):
   - When `simulate --commit` runs with subject-level guards (`expected_subject_versions` / per-revision `expected_version`) and no global `--expected-head`, and a concurrent agent appends disjoint events while calculations execute, `_try_disjoint_rebase()` verifies under `log_write_lock()` that:
     - All guarded subject versions still match (`SubjectConflictError` otherwise);
     - No concurrent event touches any staged subject, `base_input_set`, `target_input_set`, `checkpoint.sealed`, or conflicting `input_set.promoted`;
     - Re-sealing staged events onto the new log head (remapping internal `parents` event IDs) preserves exact `input_hash` / `input_set_hash` for every simulated `calc.run_recorded` and passes `validate()` with zero errors and zero new blocking warnings.
   - Returns `"rebased": true`, `"rebased_from_head"`, and `"rebased_onto_head"` when auto-rebased; fails closed on any overlap or explicit `--expected-head`.
3. **Portable verified store bundles (`export-bundle` / `import-bundle`)** (`sot_pkg/core.py`, `sot_pkg/schema_check.py`, `sot_pkg/mcp_server.py`, `sot_pkg/cli.py`, `manifest.json`):
   - Added stdlib `tarfile` (`.tar.gz`) `export_bundle()` and `import_bundle()` packaging `manifest.json`, `events/events.jsonl`, `events/archive/*`, `schemas/*.json`, declared plugins, and optional v3 snapshot & `calcs/` with a canonical `bundle_manifest.json` (`bundle_hash` + per-file SHA-256 and byte lengths).
   - `import_bundle()` rejects symlinks, non-file members, extra/missing files, hash mismatches, and path traversal (`../`), supports `--verify-only`, and validates checkpoint chain + strict `validate()` + fresh `materialize()` on extraction.
   - Exposed `export-bundle` and `import-bundle` in CLI and MCP (expanding the self-describing contract from `15` to **`19` tools**).
4. **Tests & backward compatibility** (`tests/test_sot.py`):
   - Expanded stdlib `unittest` suite from `29` to **`32` tests** covering advisory leases (CLI + TTL pruning + `discover` + MCP `sot://leases` notifications), `simulate --commit` disjoint auto-rebase + overlapping conflict rejection, and verified bundle round-trip + tamper/traversal rejection.

### Verification & Benchmark Metrics (v0.20.0)
- `python3 sot.py validate --strict --since evt-0226 --json`: **exit 0** (`275` events, `0` errors, `0` new warnings, `12` legacy warnings, hash chain intact).
- `python3 sot.py --root fixtures/microgrid validate --strict`: **exit 0** (`7` events, `3` entities, `1` input set, `1` binding, `1` view, `0` errors, `0` warnings).
- `python3 sot.py check-stale --active-only`: **exit 0** (`15` active bindings, `61` retired, `0` flagged).
- `python3 -m unittest discover -s tests`: **32/32 PASS** (`11.79 s`).
- `python3 bench.py`:
  - Cold-start onboarding: **`9,933 B` (~2,483 tok)** [`discover=4,102B`, `manifest=2,960B`, `views/index=2,871B`] (`282.4 ms`).
  - 5 standard queries: **`8` ops** (avg `1.6`/query, `687.9 ms`).
  - Full 9-calc recompute: **`419.2 ms` parallel** vs `547.7 ms` sequential (**1.31x** speedup).
  - Agent contract ops: `query=193.7 ms (429 B)`, `delta(0)=195.7 ms (281 B)`, `schema=50.3 ms (53,540 B, 19 tools)`, `simulate=340.7 ms (4 calcs)`, `mcp(9ops)=520.3 ms (8 res / 5 tpl / 3 prm)`, `snap_discover=410.2 ms (31 KB)`.

### Queued Architecture Items for Cycles 20+
1. **P1 — Incremental verified delta sync (`export-delta` / `import-delta`)**: Export and apply hash-chained event slices (`--since <evt>`) across cloned or remote agent stores with strict parent-hash continuity and conflict detection.
2. **P1 — Opt-in lease enforcement (`--respect-leases`) & `sot://leases/{subject}` URI template**: Allow `propose` / `simulate` / `bind-calc` to fail closed when another actor holds an active lease on a target subject, plus direct single-subject MCP lease reads.
3. **P2 — Provenance lineage graph (`sot.py lineage <subject>`)**: One-op upstream/downstream dependency and provenance graph (events, requirements, entities, calc bindings) in JSON and Markdown for inspector and architect audits.

---

## Cycle 20 (v0.20.0 -> v0.21.0) — 2026-12-26 (America/Chicago)

### 1. Core Architecture Upgrades (`sot_pkg/`, `domain_plugins/`, `manifest.json`)
- **Declarative cross-field invariants (engine-level, domain-agnostic)**:
  - Added pure-stdlib declarative invariant engine in `sot_pkg/plugins.py` (`load_invariants()`, `evaluate_invariants()`) supporting both `manifest.json` `"invariants"` rules and plugin-exported `INVARIANTS`.
  - Supports dotted + list-indexed paths (`a.b[2].c`, upgraded in `core._set_path`/`_get_path`), combinators (`all`/`any`/`not`), `when` preconditions, input-set scoping (`active`/`all`/`head`/explicit list), and operators (`eq`, `ne`, `lt`, `lte`, `gt`, `gte`, `exists`, `not_exists`, `contains`, `not_contains`, `regex`, `in`, `not_in`, `matches_number` with mixed-fraction & zero-word parsing).
  - Enforced automatically at `validate` (`schema_check.py`) and `simulate` (`calcs_dag.py`, including ephemeral and newly-defined sets).
  - Added `wall.ci_layer_matches_thermal_params` in `domain_plugins/house_renderers.py`, which immediately caught silent scenario drift in `high-r-envelope-v9` and `builder-value-opt-v9` (`thermal_params.ci_thickness_in`/`ci_r` vs `layers_outside_to_inside[2]`).
  - Resolved drift append-only (`evt-0276`–`evt-0295`): defined `high-r-envelope-v10` and `builder-value-opt-v10` with synced CI/cavity layer overrides, inherited and recomputed all 6 scenario calc bindings, and retired the 6 superseded v9 scenario bindings.
- **Cold-start onboarding trim & hard `<10,000 B` regression gate**:
  - Compacted `discover` role/entity summary lines and `manifest.json` `supporting_commands`, reducing cold-start onboarding from `9,933 B` to **`9,149 B`** (`-784 B`, `851 B` headroom under 10 KB).
  - Added explicit `test_cold_start_onboarding_under_10kb` regression test in `tests/test_sot.py`.
- **MCP Push Flush Fix & Cross-Process Subscriptions (`sot_pkg/mcp_server.py`)**:
  - Replaced `for raw_line in inp:` with unbuffered `inp.readline()` and thread-safe immediate write+flush (`_emit()`) so `notifications/resources/updated` flushes right after mutating `tools/call` responses without waiting for a subsequent client request.
  - Added `check_external_updates()` and a lightweight background watcher thread in `serve_stdio()` monitoring `events.jsonl` and `leases.json` `(mtime_ns, size)` + head/count so external CLI or second-MCP-process writes push `notifications/resources/updated` to idle subscribed clients without duplicating in-process notifications.
- **Cold-Eyes v3 Ergonomics & Hygiene**:
  - Fixed MCP/CLI `propose` `status` mismatch (now defaults to `"Preliminary"` in both schema and runtime) and upgraded MCP `_invoke_tool` to return structured JSON errors (`{"ok": false, "tool", "exit_code", "error"}`) on failure.
  - Separated CLI `propose --data` vs `--payload` (rejecting both together), honored `--title` on entity and input-set creation, and wrapped raw `--data` into `payload.data`.
  - Expanded `members: "*"` against active entities during `input_set.defined` resolution even when `extends` is set (preserving inherited pins while adding newly created entities).
  - Eliminated residual residential RBAC role leakage and `house-sot/` `$id` in `sot.py init` (introduced generic roles `admin`/`contributor`/`reviewer`/`observer`, defaulted `init --role` to `admin`, and rewrote `$id` across all copied schemas).
  - Added `propose --strict` empty-evidence rejection and cross-referenced single-subject `expected_subject_version` vs multi-subject `expected_subject_versions` across CLI and MCP tool schemas.

### Verification & Benchmark Metrics (v0.21.0)
- `python3 sot.py validate --strict --since evt-0226 --json`: **exit 0** (`295` events, `0` errors, `0` new warnings, `12` legacy warnings, hash chain intact).
- `python3 sot.py --root fixtures/microgrid validate --strict`: **exit 0** (`7` events, `3` entities, `1` input set, `1` binding, `1` view, `0` errors, `0` warnings).
- `python3 sot.py check-stale --active-only`: **exit 0** (`15` active bindings, `67` retired, `0` flagged).
- `python3 -m unittest discover -s tests`: **37/37 PASS** (`13.91 s`, +5 new Cycle 20 regression tests).
- `python3 bench.py`:
  - Cold-start onboarding: **`9,149 B` (~2,287 tok)** [`discover=3,547B`, `manifest=2,727B`, `views/index=2,875B`] (`315.5 ms`).
  - 5 standard queries: **`8` ops** (avg `1.6`/query, `615.1 ms`).
  - Full 9-calc recompute: **`477.8 ms` parallel** vs `611.7 ms` sequential (**1.28x** speedup).
  - Agent contract ops: `query=194.2 ms (429 B)`, `delta(0)=201.4 ms (281 B)`, `schema=53.0 ms (55,375 B, 19 tools)`, `simulate=398.0 ms (4 calcs)`, `mcp(9ops)=543.7 ms (8 res / 5 tpl / 3 prm)`, `snap_discover=443.2 ms (32 KB)`.

### Queued Architecture Items for Cycles 21+
1. **P1 — Incremental verified delta sync (`export-delta` / `import-delta`)**: Export and apply hash-chained event slices (`--since <evt>`) across cloned or remote agent stores with strict parent-hash continuity and conflict detection.
2. **P1 — Opt-in lease enforcement (`--respect-leases`) & `sot://leases/{subject}` URI template**: Allow `propose` / `simulate` / `bind-calc` to fail closed when another actor holds an active lease on a target subject, plus direct single-subject MCP lease reads.
3. **P2 — Provenance lineage graph (`sot.py lineage <subject>`)**: One-op upstream/downstream dependency and provenance graph (events, requirements, entities, calc bindings) in JSON and Markdown for inspector and architect audits.

## Cycle 21 (v0.21.0 -> v0.22.0) — 2026-12-26 (America/Chicago)

### 1. Core Architecture Upgrades (`sot_pkg/`, `schemas/`, `manifest.json`)
- **Opt-in lease enforcement (`--respect-leases`)**:
  - Added `respect_leases_enabled()` and `enforce_leases(subjects, actor)` to `sot_pkg/core.py`. These read active, non-expired leases and raise `LeaseConflictError` when another actor holds a lease on a target subject. Leases stay advisory by default.
  - `propose`, `bind-calc` and `simulate` accept `--respect-leases`. You can also turn it on for the whole store with the `SOT_RESPECT_LEASES=1` environment variable. `simulate` also accepts `patch.respect_leases` and checks every subject it would write (`entities[].id`, `revisions[].subject`, `bindings[].id` and `new_input_set.id`) before evaluating.
  - When a lease blocks a write, the command fails closed with exit `3` and the existing structured `lease_conflict` JSON error (holder, role, expires_at, purpose).
  - The MCP `propose`, `bind-calc` and `simulate` tool schemas, the argv mapping and `schemas/simulate.schema.json` all expose `respect_leases`.
- **`sot://leases/{subject}` MCP resource template**:
  - A single read returns one subject's lease: `{subject, held, lease}`, where `lease` includes `remaining_seconds`.
  - Lease notifications are now handled per subject by a new `_lease_notifications()`. In-process `lease`/`release` tool calls notify `sot://leases` plus the matching `sot://leases/{subject}` subscriptions. A `.leases.json` change from another process notifies every lease subscription.
- Tests: added `test_respect_leases_enforcement_and_subject_lease_template`. It covers the advisory default, the CLI flag, the env var, the holder passing, the `simulate` patch block, the template listing, held and free reads, and per-subject notification fan-out.

### Verification & Benchmark Metrics (v0.22.0)
- `python3 sot.py validate --strict --since evt-0226 --json`: **exit 0** (`295` events, `0` errors, `0` new warnings, `12` legacy warnings, hash chain intact).
- `python3 sot.py --root fixtures/microgrid validate --strict`: **exit 0** (`7` events, `0` errors, `0` warnings).
- `python3 sot.py check-stale --active-only`: **exit 0** (`15` active, `67` retired, `0` flagged).
- `python3 -m unittest discover -s tests`: **38/38 PASS** (`14.01 s`).
- `python3 bench.py`: cold-start onboarding **`9,149 B`** (unchanged, `851 B` under 10 KB); 5 queries `8` ops (`651.1 ms`); 9-calc recompute `451.2 ms` parallel vs `615.7 ms` sequential (**1.36x**); schema `56,233 B` / 19 tools; MCP `8` resources, **`6` templates**, `3` prompts (`540.3 ms`); simulate `393.1 ms`.

### Queued Architecture Items for Cycles 22+
1. **P1 — Incremental verified delta sync (`export-delta` / `import-delta`)**: export and apply hash-chained event slices (`--since <evt>`) across cloned stores, with strict parent-hash continuity and conflict detection.
2. **P2 — Provenance lineage graph (`sot.py lineage <subject>`)**: one-op upstream/downstream provenance graph in JSON and Markdown.
3. **P3 — Lease-aware `recompute`**: extend `--respect-leases` to `recompute` binding writes, and surface the lease holder in `simulate` dry-run diagnostics.

## Cycle 22 (v0.22.0 -> v0.23.0) — 2026-12-26 (America/Chicago)

### 1. Core Architecture Upgrades (`sot_pkg/sync.py` new module, `sot_pkg/cli.py`, `sot_pkg/schema_check.py`, `sot_pkg/mcp_server.py`)
- **Incremental verified delta sync (`export-delta` / `import-delta`)**:
  - Added a new stdlib module `sot_pkg/sync.py` (exported from `sot_pkg` and `sot`; `import sot` still works unchanged). It provides `export_delta()`, `verify_delta()`, `import_delta()` and `DeltaConflictError`.
  - `export-delta [--since <evt|hash-prefix>] [--out <path>]` writes a self-verifying `sot-delta/1` document. It holds `base_event`/`base_hash`, `head_event`/`head_hash`, `count`, a digest over the event hashes, and the sealed events copied byte-for-byte.
  - `import-delta --delta <file|JSON|-> [--dry-run]` checks the format, count and digest. It then rehashes every event to catch tampering, checks that `seq` numbers are contiguous and that `prev_hash` links back to the base, and runs event-schema checks plus full store validation on the candidate log before appending under the log write lock. After appending it refreshes the snapshot and materialized views.
  - The import is safe to repeat: events already in the local log are skipped, a delta that adds nothing returns `up_to_date`, and an overlapping delta appends only the new tail. If the local log is missing the delta's base or has diverged from it, the import fails closed with exit `3` and a structured `delta_conflict` error (`reason`, local head, delta base, hint).
  - New MCP tools `export-delta` and `import-delta` (19 -> **21** tools), with schemas and argv mapping.
- Tests: added `test_incremental_verified_delta_sync`. It covers a dry run with no write, a fast-forward that ends with an identical `log_head` and a clean strict validate, an idempotent re-import, rejection of a tampered payload, and a `delta_conflict` on divergence. The MCP tool-count assertion was updated to 21.

### Verification & Benchmark Metrics (v0.23.0)
- `python3 sot.py validate --strict --since evt-0226 --json`: **exit 0** (`295` events, `0` errors, `0` new warnings, `12` legacy warnings, hash chain intact).
- `python3 sot.py --root fixtures/microgrid validate --strict`: **exit 0** (`0` errors, `0` warnings).
- `python3 sot.py check-stale --active-only`: **exit 0** (`15` active, `67` retired, `0` flagged).
- `python3 -m unittest discover -s tests`: **39/39 PASS**.
- `python3 bench.py`: cold-start onboarding **`9,149 B`** (unchanged); 5 queries `8` ops; 9-calc recompute `462.2 ms` parallel vs `586.5 ms` sequential (1.27x); schema `57,570 B` / **21 tools**; MCP `8` resources, `6` templates, `3` prompts.

### Queued Architecture Items for Cycles 23+
1. **P1 — Provenance lineage graph (`sot.py lineage <subject>`)**: one-op upstream/downstream provenance graph (events, requirements, entities, calc bindings) in JSON and Markdown.
2. **P2 — Lease-aware `recompute`**: extend `--respect-leases` to `recompute` binding writes, and surface the lease holder in `simulate` dry-run diagnostics.
3. **P3 — Delta sync across rotated archives and checkpoints**: allow `--since` to target events inside archived segments, and add a `sot://delta?since=<evt>` MCP resource for pull-based sync.


## Cycle 23 (v0.23.0 -> v0.24.0) — 2026-12-27 (America/Chicago)

### 1. Core Architecture Upgrades (`sot_pkg/lineage.py` new module, `sot_pkg/cli.py`, `sot_pkg/schema_check.py`, `sot_pkg/mcp_server.py`)
- **One-op provenance lineage graph (`sot.py lineage <subject>`)**: new stdlib module `sot_pkg/lineage.py` exporting `lineage()` and `render_lineage_md()`, re-exported from `sot_pkg` and `sot` (`import sot` stays backward-compatible).
  - It builds a deterministic, domain-agnostic edge set over derived state: entity `refs`, input-set `extends`/`members`/`overrides`, binding `input_set`, `id:`/`kind:`/`requirements` selectors, `calc:` dependencies (through `calc_dependencies`), view `input_set`/`select`, and cross-subject event `parents` links (`event_parent`, which carries the `via` event id).
  - It walks the graph breadth-first from the subject: `--direction up|down|both`, `--depth N` (default 2). Each node records its kind, status, distance and side. Output also includes the subject's own event history (`--no-events` to skip), counts, and `head_event`/`log_head` for cache keys.
  - Retired bindings are left out by default (active-only lineage). `--include-retired` hydrates pruned snapshot bindings lazily and adds them back.
  - `--format md` renders an upstream/downstream Markdown projection. An unknown subject fails with a structured `SotError`.
  - New MCP tool `lineage` with a schema and argv mapping (21 -> **22** tools). The MCP serverInfo fallback version was bumped to 0.24.0.
  - Read-only: no events are written, and the onboarding payload is unchanged.
- Tests: added `test_lineage_graph`. It covers depth bounding, up/down sides, `extends` edges, active-only filtering, `--include-retired` expanding the graph, `--no-events`, Markdown rendering, rejection of an unknown subject, and `sot.lineage` exposure. The MCP tool-count assertion was updated to 22.
- Bench: added a `lineage` timing line to contract ops.

### Verification & Benchmark Metrics (v0.24.0)
- `python3 sot.py validate --strict --since evt-0226 --json`: **exit 0** (`295` events, `0` errors, `0` new warnings, `12` legacy warnings, hash chain intact).
- `python3 sot.py --root fixtures/microgrid validate --strict`: **exit 0** (`0` errors, `0` warnings). `lineage system.microgrid` resolves its refs and binding on the fixture.
- `python3 sot.py check-stale --active-only`: **exit 0** (`15` active, `67` retired, `0` flagged).
- `python3 -m unittest discover -s tests`: **40/40 PASS**.
- `python3 bench.py`: cold-start onboarding **`9,149 B`** (unchanged); 5 queries `8` ops; 9-calc recompute `514.3 ms` parallel vs `597.7 ms` sequential (1.16x); schema `58,905 B` / **22 tools**; lineage(`assembly.wall.ext.cz2a`, depth 2) `72.5 ms` CLI with `32` nodes / `72` edges (in-process ~10 ms); MCP `8` resources, `6` templates, `3` prompts.

### Queued Architecture Items for Cycles 24+
1. **P1 — Lease-aware `recompute`**: extend `--respect-leases` to `recompute` binding writes, and surface the lease holder in `simulate` dry-run diagnostics.
2. **P2 — Delta sync across rotated archives and checkpoints**: allow `--since` to target events inside archived segments, and add a `sot://delta?since=<evt>` MCP resource for pull-based sync.
3. **P3 — Lineage as a live MCP resource template**: `sot://lineage/{subject}` with subscription notifications when any node in the graph changes, plus an impact-preview mode (`lineage --since <evt>` to list downstream subjects touched by recent events).

## Cycle 24 (v0.24.0 -> v0.25.0) — 2026-12-27 (America/Chicago)

### 1. Core Architecture Upgrades (`sot_pkg/core.py`, `sot_pkg/cli.py`, `sot_pkg/calcs_dag.py`, `sot_pkg/mcp_server.py`, `sot_pkg/schema_check.py`)
- **Lease-aware `recompute`** (P1 from Cycle 23): `recompute --respect-leases` (or `SOT_RESPECT_LEASES=1`, or MCP `respect_leases: true`) checks each DAG level's runnable bindings before any calc runs. If another actor holds an active lease, it fails closed with the structured `lease_conflict` error (exit 3), and nothing is written. Fresh or skipped bindings never trigger a conflict.
- **Lease diagnostics in write planners**: new read-only helpers `lease_conflicts(subjects, actor)` and `lease_diagnostics(subjects, actor, enforced)` in `core`, re-exported via `sot` (`import sot` stays backward-compatible). `enforce_leases` is unchanged.
  - `simulate` output (dry-run or commit) now includes `lease_diagnostics` = `{enforced, actor, conflicts:[{subject, holder, role, purpose, expires_at}]}`, so an advisory dry-run shows who holds a target subject.
  - `recompute` output includes the same block for its target bindings.
- MCP: the `recompute` tool schema gained `respect_leases`, and argv mapping forwards `--respect-leases` (still 22 tools). The serverInfo fallback version was bumped to 0.25.0.
- Tests: added `test_lease_aware_recompute_and_simulate_diagnostics`. It covers advisory diagnostics, fail-closed enforcement, the holder passing, the env opt-in, the simulate dry-run lease holder, the MCP argv mapping, and `sot.lease_*` exposure.

### Verification & Benchmark Metrics (v0.25.0)
- `python3 sot.py validate --strict --since evt-0226 --json`: **exit 0** (`295` events, `0` errors, `0` new warnings, `12` legacy warnings, hash chain intact).
- `python3 sot.py --root fixtures/microgrid validate --strict`: **exit 0**.
- `python3 sot.py check-stale --active-only`: **exit 0** (`15` active, `67` retired, `0` flagged).
- `python3 -m unittest discover -s tests`: **41/41 PASS**.
- `python3 bench.py`: cold-start onboarding **`9,149 B`** (unchanged); 5 queries `8` ops; 9-calc recompute `459.1 ms` parallel vs `591.7 ms` sequential (1.29x); schema `59,141 B` / 22 tools; lineage `60.0 ms` (32 nodes / 72 edges); simulate `403.0 ms`; MCP 8 resources / 6 templates / 3 prompts.

### Queued Architecture Items for Cycles 25+
1. **P1 — Delta sync across rotated archives and checkpoints**: allow `--since` to target events inside archived segments, and add a `sot://delta?since=<evt>` MCP resource for pull-based sync.
2. **P2 — Lineage as a live MCP resource template**: `sot://lineage/{subject}` with subscription notifications when any node in the graph changes, plus an impact-preview mode (`lineage --since <evt>`).
3. **P3 — Lease-aware `import-delta`**: surface and optionally enforce foreign leases on subjects touched by an incoming delta.

## Cycle 25 (v0.25.0 -> v0.26.0) — 2026-12-27 (America/Chicago)

### 1. Core Architecture Upgrades (anti-bloat modularization + archive-spanning delta sync)
- **`sot_pkg/core.py` split** (1,771 -> 1,336 lines): the advisory lease subsystem moved to **`sot_pkg/leases.py`** (201 lines, 13 defs), and the zlib v3 snapshot, state-cache, incremental-tail, and retired-binding hydration subsystem moved to **`sot_pkg/snapshots.py`** (308 lines, 16 defs). Moved code reaches the remaining core symbols through `_core.<name>` at call time, so `set_root` and `LOG`/`ROOT` stay live. `core` re-exports every moved name (underscored ones too), so `import sot`, `sot_pkg.core.X`, and `core._STATE_CACHE` identity are unchanged. A mechanical AST/token rewrite (`/workspace/house-sot-work/split.py`) did the move.
- **Archive-spanning delta export**: `export-delta --since` resolves bases inside rotated `events/archive/segment-*.jsonl`. It also accepts `last-checkpoint`. The new `spans` metadata reports `base_location` (`genesis` | `archive/<segment>` | `active`), ordered `sources`, and the `archive_segments` count. `verify_delta` and `import_delta` are unchanged (spans is metadata only).
- **`sot://delta{?since}` MCP resource template** for pull-based sync. It returns the same self-verifying `sot-delta/1` payload as `export-delta`, and it added no new tool (still 22 tools; 8 resources / 7 templates / 3 prompts).
- **`schema --json` exposes `mcp_surface`** = `{mcp_resources, resourceTemplates, prompts}` (URIs/names only, to keep it compact).
- Tests: added `test_modular_split_and_archive_spanning_delta` (re-export identity, core <1,500-line gate, rotate-then-export spanning archive+active, cross-clone import + strict validate, `last-checkpoint` alias, `sot://delta` resource digest match, schema surface).

### Verification & Benchmark Metrics (v0.26.0)
- `python3 sot.py validate --strict --since evt-0226 --json`: **exit 0** (295 events, 0 errors, 12 legacy warnings, hash chain intact).
- `python3 sot.py --root fixtures/microgrid validate --strict`: **exit 0**.
- `python3 sot.py check-stale --active-only`: **exit 0** (15 active, 67 retired, 0 flagged).
- `python3 -m unittest discover -s tests`: **42/42 PASS** (16.6 s).
- `python3 bench.py`: cold-start onboarding **9,149 B** (unchanged, <10 KB); 5 queries 8 ops; 9-calc recompute 484.8 ms parallel vs 610.2 ms sequential (1.26x); schema 59,796 B / 22 tools; lineage 63.0 ms (32 nodes / 72 edges); simulate 411.5 ms; MCP 8 res / 7 tpl / 3 prompts.

### Queued Architecture Items for Cycles 26+
1. **Cycle 26: token-budgeted `context-pack <subject> --budget <tokens> --format json`**. A deterministic lineage-walking packer (entities, active bindings, applicable requirements, open issues, active leases) with truncation metadata and `head_event`/`log_head`. Also bench 1-op vs multi-op tokens and latency.
2. **Cycles 27–28: stdlib Streamable HTTP + SSE MCP transport** (`mcp --http 127.0.0.1:PORT`, `POST /mcp`, `GET /mcp/events`, bearer auth, `--read-only`).
3. **Cycle 29+: `sot://lineage/{subject}` live resource + `lineage --since` impact preview, plus remote HTTP delta pull/push** (builds on `sot://delta`).
4. Continue the anti-bloat work: `cli.py` (1,567 lines) and `calcs_dag.py` (1,047) are the next split candidates. Bundles could move out of core into `bundles.py`.

## Cycle 26 (v0.26.0 -> v0.27.0) — 2026-12-27 (America/Chicago)

### 1. Core Architecture Upgrades: Token-Budgeted Agent Context Packing
- **New `sot_pkg/context.py`**, with `context_pack(subject, budget, depth, max_events)` and `estimate_tokens` re-exported through `sot`. It walks the lineage graph (depth 2, both directions) and gathers candidate items in a fixed order:
  1. the subject record;
  2. active leases on any graph node;
  3. open issues touching the graph;
  4. nearby nodes, ordered by (distance, kind: requirement < binding < entity < input_set < view, id);
  5. recent subject events, newest first.
- **Breadth-first, deterministic packing.**
  - The subject gets full / summary / stub detail. Full is used only if it fits in half the remaining budget.
  - Every candidate is first stubbed in priority order, then upgraded to summary (top-level scalars only), then to full.
  - A reserved metadata envelope plus a trailing safety net guarantee `estimated_tokens <= budget`.
  - Token estimate is `ceil(compact utf-8 JSON bytes / 4)`.
  - Output includes `head_event` and `log_head` for caching. It also includes a `truncation` block: candidates, included, subject_form, per-form counts, dropped_count, the first 10 dropped ids, and a truncated flag.
- **CLI**: `python3 sot.py context-pack <subject> --budget <tokens> [--depth N] [--max-events N] [--format json]`.
- **MCP**: added the resource template `sot://context-pack/{subject}{?budget,depth}` and **no new tool** (still 22 tools; 8 resources / 8 templates / 3 prompts, also listed in `schema --json` `mcp_surface`).
- **bench.py** section 6 compares the 1-op pack against a multi-op baseline (lineage + `read` of the subject and its distance-1 entities).
- Tests: added `test_context_pack_token_budget` (budget never exceeded at 300/1k/3k/50k, items included grow as the budget grows, included+dropped=candidates, untruncated at a large budget, byte-identical determinism, too-small/unknown subject fail, MCP template read within budget, tool count unchanged).

### Verification & Benchmark Metrics (v0.27.0)
- `validate --strict --since evt-0226 --json`: **exit 0** (295 events, 0 errors, 12 legacy warnings, chain intact).
- `--root fixtures/microgrid validate --strict`: **exit 0**. A microgrid `context-pack site.remote_outpost --budget 600` came to 427 tokens with 4/4 items.
- `check-stale --active-only`: **exit 0** (15 active, 67 retired, 0 flagged).
- `unittest discover -s tests`: **43/43 PASS** (18.8 s).
- `bench.py`:
  - Cold-start onboarding **9,149 B** (unchanged, under 10 KB).
  - **context-pack (2,000-token budget): 1 op, 182.7 ms, about 1,794 tokens, all 33 items** vs the 5-op baseline at 340.8 ms and about 12,132 tokens (**about 6.8x fewer tokens, about 1.9x faster**).
  - 9-calc recompute 489.9 ms parallel vs 603.3 ms sequential.
  - Schema 59,849 B / 22 tools.
  - Lineage 62.5 ms.

### Queued Architecture Items for Cycles 27+
1. **Cycles 27–28: stdlib Streamable HTTP + SSE MCP transport** (`mcp --http 127.0.0.1:PORT`, `POST /mcp` JSON-RPC, `GET /mcp/events` SSE `notifications/resources/updated`, optional bearer token, `--read-only`).
2. **Cycle 29+: `sot://lineage/{subject}` live resource with subscriptions, `lineage --since` impact preview, and remote HTTP delta pull/push** (on top of `sot://delta`). Context packs could also take `--since <evt>` and return only changed items.
3. Anti-bloat: split `cli.py` (about 1,580 lines) and `calcs_dag.py` (1,047). Move bundles out of core.

## Cycles 27–28 (v0.27.0 -> v0.28.0) — 2026-12-27 (America/Chicago)

### 1. Core Architecture Upgrades: Zero-Dependency Networked MCP Transport (Streamable HTTP + SSE)
- **New `sot_pkg/mcp_http.py`** (stdlib `http.server.ThreadingHTTPServer`) is exposed as `python3 sot.py mcp --http HOST:PORT [--token T | SOT_MCP_TOKEN] [--read-only]`. stdio `mcp` is unchanged; `--token` and `--read-only` are rejected without `--http`.
  - `POST /mcp`: a JSON-RPC 2.0 single message, notification (202), or batch. `initialize` mints an `Mcp-Session-Id` session that holds per-session subscriptions. Requests without a session get 400.
  - `GET /mcp/events`: an SSE stream of `notifications/resources/updated` (session via header or `?session=`) with keepalives.
    - A write by one session fans out at once to every other subscribed session, and the writer's own notifications go to its own streams.
    - A shared poll watcher (`check_external_updates`) also pushes writes made by other processes.
    - Trackers resync after each write, so nothing is announced twice.
  - `DELETE /mcp` ends a session, and `GET /health` reports version, head_event, sessions, read_only, and auth.
- **Security defaults**:
  - Binds loopback by default. A non-loopback bind is refused without a bearer token.
  - Bearer tokens are compared in constant time with `hmac.compare_digest`; SSE also accepts `?token=`.
  - Unauthenticated loopback servers reject any non-loopback `Origin` (DNS-rebinding guard).
  - `--read-only` allows only read tools. It also rejects `simulate` commit, `recompute` without `dry_run`, and any output-path argument, returning JSON-RPC `-32001`.
- Same 22 tools, 8 resources, 8 templates, and 3 prompts (transport only, no new tool surface). `make_http_server`, `serve_http`, `READ_ONLY_TOOLS`, and `parse_http_addr` are re-exported through `sot`.
- Tests: added `test_http_mcp_transport_sse_auth_read_only`. It covers:
  - non-loopback without a token refused, and 401 without or with a wrong token;
  - session mint and the 400 for a missing session;
  - a batch with a notification;
  - a cross-session SSE push after another agent's `lease` call;
  - read-only context-pack reads within budget, `propose` and `simulate` commit both rejected with -32001;
  - the Origin guard and `/health`.
- bench.py section 7: a read-only HTTP session (initialize, tools/list, entity resource, context-pack resource, discover tool, and one rejected `propose`) over a keep-alive connection.

### Verification & Benchmark Metrics (v0.28.0)
- `validate --strict --since evt-0226 --json`: **exit 0**. `--root fixtures/microgrid validate --strict`: **exit 0**. `check-stale --active-only`: **exit 0** (15 active / 67 retired / 0 flagged).
- `unittest discover -s tests`: **44/44 PASS** (22.3 s).
- `bench.py`:
  - Onboarding **9,149 B** (unchanged).
  - **HTTP MCP: 6 POST ops in 736.9 ms (median 43.9 ms/op), 1 mutating call rejected.**
  - context-pack: 1 op 181.0 ms / about 1,794 tokens vs 5 ops 442.9 ms / about 12,132 tokens.
  - Recompute 485.8 ms parallel vs 619.8 ms sequential.
  - Schema 59,849 B / 22 tools.
- CLI smoke test: `mcp --http 127.0.0.1:0 --read-only` printed its bound endpoint JSON to stderr.

### Queued Architecture Items for Cycles 29+
1. **Cycle 29: live lineage.** Add `sot://lineage/{subject}` as a resource template with subscription notifications when any node in the graph changes, plus `lineage --since <evt>` impact preview. A context pack could also take `--since <evt>` and return only the changed items.
2. **Cycle 30: remote HTTP delta pull/push.** Add `sync --pull http://host/mcp` (reads `sot://delta?since=<local head>` and verifies before `import-delta`) and a token-gated push of local deltas through `import-delta`, with fail-closed divergence.
3. HTTP hardening: per-session SSE replay (`Last-Event-ID`), session idle expiry, and a request-size cap.
4. Anti-bloat: split `cli.py` and `calcs_dag.py`, and move bundles out of core.

## Cycle 29 (v0.28.0 -> v0.29.0) — 2026-12-27 (America/Chicago)

### 1. Core Architecture Upgrades: Live Lineage + Impact Preview
- **`lineage --since <evt|hash|last-checkpoint>`** (CLI and MCP `lineage` tool `since` arg) adds an `impact` block to the graph:
  - `base_event` and `events_scanned`
  - `impacted` and `subject_changed`
  - sorted `upstream_changed` and `downstream_changed`
  - `changed_nodes` (by distance, with each node's events)

  The Markdown output gains an "Impact since" section. The base can be in rotated archives, because it reuses `sync._find_base`. An unknown base fails closed. New helper: `lineage_impact(g, events, since)`, re-exported through `sot`.
- **`sot://lineage/{subject}{?depth,direction,since}` MCP resource template**: a read-only lineage graph, with an optional impact preview.
- **Live subscriptions**: `notifications/resources/updated` now fires for `sot://lineage/...` and `sot://context-pack/...` subscriptions only when a new event touches a node of that subject's graph at the subscribed depth and direction. The check is `_lineage_touched`, computed against the post-write state. It works over stdio, and over HTTP SSE through the existing fan-out and watcher. Still 22 tools; now 8 resources / 9 templates / 3 prompts.
- Tests: added `test_live_lineage_resource_and_impact_preview`. It covers:
  - a microgrid write to `site.remote_outpost` notifies the `system.microgrid` lineage and context-pack subscriptions;
  - the same write does **not** notify the disjoint `project.microgrid?direction=up&depth=1` subscription;
  - the resource impact preview (1 event scanned, site changed);
  - the Markdown impact section, an empty impact at head, and an unknown base failing.
- bench.py section 8: lineage impact preview timing.

### Verification & Benchmark Metrics (v0.29.0)
- `validate --strict --since evt-0226 --json`: **exit 0**. Microgrid `validate --strict`: **exit 0**. `check-stale --active-only`: **exit 0** (15 active / 67 retired / 0 flagged).
- `unittest discover -s tests`: **45/45 PASS** (22.6 s).
- `bench.py`:
  - Onboarding **9,149 B** (unchanged).
  - **Lineage impact (`--since evt-0280`): 89.7 ms, 15 events scanned, 6 changed downstream calc nodes.**
  - Lineage 83.6 ms (32 nodes / 72 edges).
  - context-pack 239.8 ms / about 1,794 tokens vs 5 ops / about 12,132 tokens.
  - HTTP MCP 6 ops in 707.9 ms (median 44.2 ms).
  - Schema 60,093 B / 22 tools.

### Queued Architecture Items for Cycles 30+
1. **Cycle 30: remote HTTP delta pull/push.**
   - `sync --pull http://host:port/mcp [--token]` reads `sot://delta?since=<local head>`, verifies it, then runs `import-delta`.
   - A token-gated push sends a local delta to a non-read-only peer through the `import-delta` tool.
   - Fail-closed divergence, and `--dry-run`.
2. **Context-pack `--since <evt>`**: return only the changed items, reusing `lineage_impact`, for cheap incremental agent refresh.
3. HTTP hardening: SSE `Last-Event-ID` replay, session idle expiry, and a request-size cap.
4. Anti-bloat: split `cli.py` and `calcs_dag.py`, and move bundles out of core.

## Cycle 30 (v0.29.0 -> v0.30.0) — 2026-12-27 (America/Chicago)

### 1. Core Architecture Upgrades: Remote HTTP Delta Pull/Push
- **New `sot_pkg/remote.py`** (stdlib `urllib` only, re-exported through `sot`): `RemotePeer` JSON-RPC client (auto-initialize, Mcp-Session-Id, bearer token or `SOT_MCP_TOKEN`, DELETE on close), `remote_pull`, `remote_push`.
- **`sot.py sync --pull|--push http://host:port/mcp [--token T] [--dry-run]`** (CLI only; MCP tool count stays at 22):
  - pull reads `sot://delta?since=<local log_head>` from the peer, re-verifies locally (hash chain, digest, base == local head), then `import_delta`. A peer that lacks the local head fails closed with `delta_conflict` reason `remote_missing_base` (exit 3).
  - push reads the peer head from `GET /health` (now includes `log_head`), exports the missing local slice and sends it through the peer's `import-delta` tool. A peer head unknown locally fails closed with `remote_ahead_or_diverged` (exit 3); `--read-only` peers and missing tokens are refused (exit 2); peer-side conflicts are re-raised with their reason.
  - Output includes direction, peer head, transferred events/bytes, status (`fast_forwarded` / `verified` / `up_to_date`).
- `schema --json` `mcp_surface.remote_sync` documents the CLI flow.
- Tests: `test_remote_http_delta_pull_push` (peers run as real subprocess servers): 401 without token, dry-run push writes nothing, push fast-forwards 2 events, idempotent re-push, read-only peer refuses push, a behind clone pulls and validates strictly, divergence fails closed in both directions.
- bench.py section 9: remote sync timing on microgrid clones.

### Verification & Benchmark Metrics (v0.30.0)
- `validate --strict --since evt-0226 --json`: **exit 0**. Microgrid `validate --strict`: **exit 0**. `check-stale --active-only`: **exit 0** (15 active / 67 retired / 0 flagged).
- `unittest discover -s tests`: **46/46 PASS** (25.1 s).
- `bench.py`: onboarding **9,149 B** (unchanged); **remote sync (5 events): push 100.2 ms / 3,059 B, pull 92.3 ms / 3,059 B**; HTTP MCP 6 ops 726.1 ms (median 43.9 ms); context-pack 183.4 ms ~1,794 tok vs 5 ops ~12,132 tok; lineage impact 83.8 ms; schema 60,259 B / 22 tools.

### Queued Architecture Items for Cycles 31+
1. **Context-pack `--since <evt>`**: return only the changed items (reuse `lineage_impact`) for cheap incremental agent refresh; expose as `sot://context-pack/{subject}{?since}`.
2. **HTTP hardening**: SSE `Last-Event-ID` replay, session idle expiry, request-size cap.
3. **Sync follow-ons**: `sync --watch` (SSE-driven continuous pull) and common-ancestor discovery to report the fork point on divergence.
4. Anti-bloat: split `cli.py` and `calcs_dag.py`, and move bundles out of core.

## Cycle 31 (v0.30.0 -> v0.31.0) — 2026-12-27 (America/Chicago)

### 1. Core Architecture Upgrades: Incremental Context Packs
- **`context-pack <subject> --since <evt|hash|last-checkpoint>`** (CLI, `context_pack(..., since=)`, and `sot://context-pack/{subject}{?budget,depth,since}`): reuses `lineage_impact` so only lineage nodes, open issues and subject events changed after the base are packed (live leases always included). An unchanged subject degrades to a stub (`subject_form: unchanged_stub`). A new `since` block reports base_event, events_scanned, subject_changed, sorted changed ids and unchanged_count, so an agent can patch a cached full pack. Unknown bases fail closed (exit 2); bases in rotated archives resolve.
- No new MCP tool (still 22); template list updated in `schema --json`.
- Tests: `test_incremental_context_pack_since` (empty pack at head, a single changed upstream node after a microgrid write, subject-changed path with 1 event, unknown base, MCP resource read).
- bench.py section 6b: incremental pack vs full.

### Verification & Benchmark Metrics (v0.31.0)
- `validate --strict --since evt-0226 --json`: **exit 0**. Microgrid strict: **exit 0**. `check-stale --active-only`: **exit 0** (15 active / 67 retired / 0 flagged).
- `unittest discover -s tests`: **47/47 PASS** (25.4 s).
- bench.py: onboarding **9,149 B** (unchanged); **incremental pack --since head ~165 tok (83.5 ms) vs full ~1,794 tok (192 ms)**; --since evt-0290 ~1,785 tok (5 changed calc nodes, packed at full fidelity); remote sync push 110.5 ms / pull 95.8 ms (5 events, 3,059 B); HTTP MCP median 44.1 ms; schema 60,265 B / 22 tools.

### Queued Architecture Items for Cycles 32+
1. **HTTP hardening**: SSE `Last-Event-ID` replay, session idle expiry, request-size cap.
2. **Sync follow-ons**: `sync --watch` (SSE-driven continuous pull) and common-ancestor discovery to report the fork point on divergence.
3. Incremental pack refinement: changed items at summary fidelity by default (`--changed-form`), so a wide recompute stays cheap.
4. Anti-bloat: split `cli.py` and `calcs_dag.py`, and move bundles out of core.

## Cycle 32 (v0.31.0 -> v0.32.0) — 2026-12-27 (America/Chicago)

### 1. Core Architecture Upgrades: HTTP Transport Hardening
- **SSE Last-Event-ID replay**: every pushed notification gets a per-session monotonic id (`id: <n>` frame) and goes into a 256-entry per-session ring buffer, including events that arrive while no stream is open. Reconnecting with `Last-Event-ID: <n>` (or `?last_event_id=`) replays everything after n. If the gap is older than the buffer, an `event: replay_gap` frame ({last_event_id, oldest_available}) tells the client to re-read its resources. A non-integer id gets 400. All fan-out paths (in-process writes, cross-session, file watcher) go through `_Session.emit`.
- **Session idle expiry**: `--session-ttl` (default 1800 s). The watcher sweeps sessions that have no open SSE stream and have been idle longer than the TTL. A closed stream is reaped at its next keepalive (`hub.keepalive`, 15 s). Expired sessions get the normal "call initialize first" 400.
- **Request-size cap**: `--max-body` (default 1 MiB). An oversized or negative Content-Length gets 413 (JSON-RPC -32600) before the body is read, and the connection closes. A bad Content-Length gets 400.
- `/health` adds `expired_sessions` and `limits` {max_body, session_ttl, replay_buffer}. Still 22 tools; no new top-level surface.
- Tests: `test_http_hardening_replay_expiry_body_cap` (3 buffered writes replayed as ids 2–3 after Last-Event-ID 1, replay_gap after eviction, 400 on a bad id, 413 on a 3000-item batch over a 4 KB cap, idle expiry and the post-expiry 400, health counters).
- bench.py section 10.

### Verification & Benchmark Metrics (v0.32.0)
- `validate --strict --since evt-0226 --json`: **exit 0**. Microgrid strict: **exit 0**. `check-stale --active-only`: **exit 0** (15 active / 67 retired / 0 flagged).
- `unittest discover -s tests`: **48/48 PASS** (26.4 s).
- bench.py: onboarding **9,149 B** (unchanged); **SSE replay of 50 buffered events 1.1 ms; oversized body → 413 in 0.5 ms; idle sweep 0.02 ms**; HTTP MCP median 47.9 ms/op; remote sync push 96.5 ms / pull 97.8 ms (5 events); incremental context pack at head ~165 tok vs full ~1,794; schema 60,265 B / 22 tools.

### Queued Architecture Items for Cycles 33+
1. **`sync --watch`**: SSE-driven continuous pull (subscribe to `sot://delta`, resume with Last-Event-ID), plus common-ancestor discovery to report the fork point on divergence.
2. Incremental pack refinement: changed items at summary fidelity by default (`--changed-form`).
3. Anti-bloat: split `cli.py` (~1.6k lines) and `calcs_dag.py`, and move bundles out of core.
4. HTTP: per-token rate limiting and an optional TLS-terminating-proxy guide (stdlib only, docs plus header trust flag).

## Cycle 33 (v0.32.0 -> v0.33.0) — 2026-12-27 (America/Chicago)

### 1. Core Architecture Upgrades: Live Follower Sync + Fork-Point Discovery
- **`sync --pull <url> --watch [--max-pulls N] [--idle-timeout S]`**: a long-running follower.
  - It subscribes to `sot://delta` first, then catches up, then follows the peer's SSE stream. Every `notifications/resources/updated` for `sot://delta` triggers a verified fast-forward pull, and the follower emits one JSON line per applied pull (`watch: catch_up|push`, `sse_event_id`).
  - On a dropped stream it reconnects with `Last-Event-ID` (Cycle 32 replay). It starts from id 0, so writes made between catch-up and stream connect are replayed and none are missed. A `replay_gap` just triggers a pull.
  - Divergence fails closed with exit 3, as in plain pull.
  - The server now treats `sot://delta` subscriptions as impacted by any appended event.
- **Fork-point discovery (`find_fork`)**: on `remote_missing_base` (pull) or `remote_ahead_or_diverged` (push), the `delta_conflict` JSON now includes a `fork` report: {fork_event, fork_hash, local_ahead, remote_ahead, remote_head_event, probes}. It is found in O(log n) cheap probes (exponential back-off plus bisect over the hash-chain prefix property) through the new `sot://delta{?since,meta}` sub-flag, which returns delta metadata without events.
- HTTP server: client disconnects (reset or broken pipe after a 413 or a dropped SSE stream) no longer print server tracebacks.
- Still 22 tools; `schema --json` `mcp_surface` updated.
- Tests: the remote sync test now asserts the fork report for both directions (fork = the last shared hash, local+1/remote+1), and a `--watch` subprocess follows two pushes plus a catch-up to an identical head.
- bench.py section 9b.

### Verification & Benchmark Metrics (v0.33.0)
- `validate --strict --since evt-0226 --json`: **exit 0**. Microgrid strict: **exit 0**. `check-stale --active-only`: **exit 0** (15 active / 67 retired / 0 flagged).
- `unittest discover -s tests`: **48/48 PASS** (28.8 s, 0 stray tracebacks).
- bench.py:
  - Onboarding **9,149 B** (unchanged).
  - **sync --watch, write to follower caught up: 137.5 ms**.
  - **Divergence fork report: 101.6 ms (3 probes)**.
  - Push 97.9 ms / pull 93.0 ms (5 events).
  - SSE replay of 50 events 1.2 ms.
  - HTTP MCP median 43.9 ms.
  - Schema 60,299 B / 22 tools.

### Queued Architecture Items for Cycles 34+
1. Anti-bloat: split `cli.py` (~1.6k lines) into command modules and `calcs_dag.py`, and move bundles out of core, keeping `import sot` intact.
2. Incremental pack refinement: changed items at summary fidelity by default (`--changed-form`).
3. Reconcile assist: `sync --pull --rebase-preview` runs `simulate` over the fork's local-only events on top of the remote head, read-only.
4. HTTP: per-token rate limiting.

## Cycle 34 (v0.33.0 -> v0.34.0) — 2026-12-27 (America/Chicago)

### 1. Core Architecture Upgrades: Splitting cli.py to cut bloat
- The 1,625-line `sot_pkg/cli.py` is now split into command modules, each with an explicit `__all__`:
  - `cli_read.py` (415 lines): delta, discover, read, query, schema, compare.
  - `cli_write.py` (646 lines): propose, bind-calc, view, validate, resolve, check-stale, materialize, recompute, simulate, append, snapshot, checkpoint.
  - `cli_transport.py` (253 lines): lease, release, bundles, delta export/import, sync, context-pack, lineage, mcp.
  - `store_init.py` (282 lines): the `init_store()` library API and the init command.
- `cli.py` (428 lines) now holds only argparse and `main()`, and re-exports every handler. `import sot`, `sot_pkg.cli.*` and `mcp_server`'s `cli.main` dispatch keep the same object identities.
- An AST check found no undefined globals in any new module. The CLI, MCP and schema surfaces are unchanged (22 tools, schema 60,299 B).
- Test: `test_cycle34_cli_split_reexports` checks re-export identity through both `sot` and `sot_pkg.cli`, and fails if any CLI module goes over 700 lines.

### Verification & Benchmark Metrics (v0.34.0)
- `validate --strict --since evt-0226 --json`: **exit 0**. Microgrid strict: **exit 0**. `check-stale --active-only`: **exit 0** (15 active / 67 retired / 0 flagged).
- `unittest discover -s tests`: **49/49 PASS** (28.8 s).
- bench.py:
  - Exit 0.
  - Onboarding **9,149 B** (unchanged).
  - Schema 60,299 B / 22 tools.
  - HTTP sync push 96.1 ms / pull 95.6 ms.
  - sync --watch 149.5 ms.
  - Fork report 87.7 ms (3 probes).
  - SSE replay of 50 events 1.5 ms.
  - Incremental pack at head ~165 tok vs full ~1,794.

### Queued Architecture Items for Cycles 35+
1. Anti-bloat continued: split `calcs_dag.py` (1,047 lines), `schema_check.py` (997) and `mcp_server.py` (965), and move bundles out of `core.py` (1,336).
2. Incremental pack refinement: changed items at summary fidelity by default (`--changed-form`).
3. Reconcile assist: `sync --pull --rebase-preview`, a read-only `simulate` of the fork's local-only events replayed on the remote head.
4. HTTP: per-token rate limiting.


## Cycle 35 (v0.34.0 -> v0.35.0) — 2026-12-27 (America/Chicago) — Cold-Eyes v4 stress-test fixes

### P0
- **`simulate` structural pre-validation**: `run_simulate` now checks container shapes (`_simulate_shape_errors`) right after JSON Schema validation and before any item access. A dict passed as `entities`/`revisions`/`bindings`/`issues`, a non-object item, or a non-string role returns `{ok:false, pre_validation:true, schema_errors:[...]}` (CLI exit 2). Previously this raised an `AttributeError` traceback.
- **Dynamic simulate roles**: `simulate.schema.json` `role` is now `{type:string}`. Roles are checked at runtime against manifest roles plus the generic `admin`/`contributor`/`reviewer`/`observer` and `system` (`_allowed_roles`). `sot.py init` stores can now run `simulate` as `admin`, and a residential role such as `homeowner` is rejected with a clear message.

### P1
- **HTTP Origin guard**: `/mcp`, `/mcp/events`, `/health` and DELETE now return **403 `forbidden origin`** for any non-loopback `Origin`, whether or not `--token` is set (it was 401, and only without a token). The new `mcp --http ... --allow-origin <origin>` flag (repeatable) and the `make_http_server(allow_origins=...)` argument allowlist origins. The Origin check runs before auth.
- **Domain-neutral core and init**:
  - Core `ENTITY_KINDS` no longer includes `wall`/`opening`/`space`.
  - Core `EVIDENCE_KINDS` no longer includes `code_citation`/`statute`/`ordinance`.
  - The house plugin (`domain_plugins/house_renderers.py`) declares both lists. The plugin loader gained `EVIDENCE_KINDS` and `PROMPTS`, plus `available_evidence_kinds()` and `plugin_prompts()`. The schema evidence-enum drift guard now compares against core plus plugin kinds.
  - Requirement layer order and floor layers are now read from the manifest (`requirement_layers`, `floor_layers`; the latter falls back to `CODE_LAYERS`) by `resolve_requirement`, validate and the views.
  - `sot.py init` writes generic `requirement_layers` (`regulatory`, `policy`, `owner`, `delivery`) and `floor_layers`.
  - `_neutralize_schema` rewrites layer, evidence, entity-kind and role enums in the copied schemas. Init schemas now contain no `national_code`/`code_citation`/`wall`/`architect`.
  - MCP prompts `architect-review`/`energy-tradeoff`/`inspector-audit` moved into the house plugin `PROMPTS`. Core now ships one generic `role-review` prompt.
  - The Brenham house store is fully backward-compatible: strict validation passes and it still has all 3 residential prompts.

### P2
- CLI `context-pack` emits compact JSON, so raw stdout bytes stay within the budget (ceil(bytes/4)).
- `--read-only` HTTP allows `propose` with `dry_run=true` and rejects it otherwise.
- `context-pack`/`lineage` `--since` errors no longer carry the `export-delta:` prefix (`_find_base(op=...)`).
- `manifest.json` `supporting_commands` now lists `context-pack`, `lineage`, `export-delta`, `import-delta`, `sync` and `mcp --http`. The usages are kept compact to stay within the onboarding budget.
- **Lineage `edges=0` root causes (fixed)**:
  1. Init stores pin input-set `members` as a dict, but `_build_edges` only handled lists.
  2. Issue `affects` never became edges; there is now an `affects` relation.
  3. String binding inputs are now handled.
  4. `simulate` silently dropped `issues` when a change-set had entity edits and no `new_input_set`. Issues are now staged in that case.
  5. Bindings in that situation now fail closed on commit with a `$.bindings` error instead of being dropped silently.
- `tests/test_sot.py` now uses `with open(dpath)` (closed file handle).
- Tests: `test_cycle35_cold_eyes_v4_fixes` is new. Expectations were updated for the 403 Origin response and the `role-review` prompt.

### Verification & Benchmark Metrics (v0.35.0)
- `validate --strict --since evt-0226 --json`: **exit 0**. Microgrid strict: **exit 0**. `check-stale --active-only`: **exit 0** (15 active / 67 retired / 0 flagged).
- `unittest discover -s tests`: **50/50 PASS** (~31 s).
- bench.py:
  - Exit 0.
  - Onboarding **9,629 B** (it was 9,149 B; the growth is the six new supporting_commands, still under 10 KB).
  - Schema 60,538 B / 22 tools (no new tools).
  - MCP: 8 resources, 9 templates, 4 prompts.
  - Lineage 34 nodes / 84 edges.
  - HTTP MCP median 44.0 ms.
  - Sync push 99.6 ms / pull 91.9 ms.
  - Context pack ~1,800 tok vs ~12,681 tok for 5 ops.

### Queued Architecture Items for Cycles 36+
1. Anti-bloat: split `calcs_dag.py` (~1.1k lines), `schema_check.py` and `mcp_server.py`, and move bundle code out of `core.py`.
2. Incremental pack: `--changed-form` with summary fidelity by default.
3. Reconcile assist: read-only `sync --pull --rebase-preview`.
4. HTTP: per-token rate limiting.
5. Onboarding headroom (~370 B left): consider moving `supporting_commands` behind `schema --op` or trimming `views/index`.

---

## Cycle 36 — `v0.36.0` (2026-12-28) — GAP-83 Shared Store Vocabulary, Anti-Bloat Module Splits (GAP-82) & Onboarding Headroom

Pure SoT Architecture Mandate (Python 3 stdlib only, zero external dependencies, domain calculators untouched, `import sot` 100% backward-compatible). First of the bounded 2-cycle `v1.0.0` wrap-up.

### 1. Closed GAP-83 — Single Shared Store-Vocabulary Lookup
- Added shared store-vocabulary lookup helpers in `sot_pkg/core.py`: `store_roles()`, `store_permissions()`, `store_layers()`, and `store_code_layers()` (reading `manifest.json` + declared plugin `ROLE_PERMISSIONS` + domain-neutral generic defaults `admin/contributor/reviewer/observer` and `regulatory/policy/owner/delivery`).
- Updated core `LAYERS` / `CODE_LAYERS` defaults to domain-neutral `regulatory/policy/owner/delivery` and `{"regulatory", "policy"}` (while preserving legacy `national_code`/`state_local` floor detection for stores like `fixtures/microgrid` that omit `floor_layers`).
- Added optional `ROLE_PERMISSIONS` plugin hook in `sot_pkg/plugins.py` (`plugin_role_permissions()`) and exported residential `ROLE_PERMISSIONS` from `domain_plugins/house_renderers.py`.
- Wired `store_roles()` / `store_permissions()` / `store_layers()` consistently across `validate()`, `check_role()`, `apply_event()` (`input_set.promoted`), `simulate` (`_allowed_roles`), `build_mcp_tools()` (`schema --json`), `leases.py`, `views.py`, `cli_read.py`, `cli_write.py`, `cli_transport.py`, and `cli.py` (removed hardcoded `"architect"` default on `lease --role`).
- Updated `store_init._neutralize_schema()` to neutralize both copied layer enums and prose descriptions (eliminating the `national_code, state_local, owner, builder` leak in `schemas/event.schema.json`).
- Added `test_cycle36_gap83_shared_store_vocabulary_zero_leak_and_roundtrip` asserting zero leaked residential roles/layers in `schema --json` and copied schemas on a fresh `sot.py init --domain aerospace` store, fail-closed rejection of undeclared `architect`, and a passing round-trip `propose` + `simulate --commit` + default-role `lease` + `validate --strict`.

### 2. Completed Anti-Bloat Module Splits & Extended 700-Line Cap Guardrail (GAP-82)
- Split remaining oversized modules with identity-preserving re-exports on parent modules and `sot.py` (net `+239` lines across `sot_pkg/`, `9,554` -> `9,793`):
  - `sot_pkg/core.py`: `1,359` -> `1,027` L (extracted `sot_pkg/bundles.py` `279` L; moved checkpoint sealing/verification to `sot_pkg/snapshots.py` `309` -> `458` L).
  - `sot_pkg/calcs_dag.py`: `1,103` -> `442` L (extracted `sot_pkg/simulate.py` `690` L, preserving `calcs_dag._run_level_parallel` monkeypatch semantics).
  - `sot_pkg/schema_check.py`: `998` -> `527` L (extracted `sot_pkg/contract.py` `500` L).
  - `sot_pkg/mcp_server.py`: `924` -> `518` L (extracted `sot_pkg/mcp_resources.py` `459` L alongside `mcp_http.py` `342` L).
- Extended `test_cli_module_split_reexports_and_line_cap` in `tests/test_sot.py` to assert identity re-exports and the `< 700`-line cap across all 20 split/capped CLI and non-CLI modules.

### 3. Reclaimed Cold-Start Onboarding Headroom
- Compacted short arrays in `manifest.json` (`3,207` -> `3,013 B`, version bumped to `0.36.0`) and trimmed redundant repetition in `discover` text (`3,547` -> `3,025 B`) without dropping any advertised command or machine-readable contract.
- Total cold-start onboarding dropped from **`9,629 B`** to **`8,913 B`** (`~2,228` tokens, **`1,087 B`** headroom below the 10 KB ceiling).

### Verification & Benchmark Metrics (v0.36.0)
- `validate --strict --since evt-0226 --json`: **exit 0** (295 events, 0 errors, 0 new warnings).
- `fixtures/microgrid validate --strict`: **exit 0** (7 events, 0 errors, 0 warnings).
- `check-stale --active-only`: **exit 0** (15 active / 67 retired / 0 flagged).
- `python3 -m unittest discover -s tests`: **51/51 PASS** (34.5 s, zero warnings).
- `bench.py`:
  - Cold-start onboarding: **8,913 B** (~2,228 tok) [discover=3,025 B, manifest=3,013 B, views/index=2,875 B].
  - 5 standard queries: 8 contract ops (avg 1.6/query, 1,121.8 ms).
  - Full 9-calc recompute (`permit-basis-v9`): 598.3 ms parallel vs 720.6 ms sequential (1.2x speedup).
  - Schema: 59,498 B / 22 tools (no new tools). MCP: 8 resources / 9 templates / 4 prompts.
  - Context pack (2,000 tok budget): 1 op 268.6 ms (~1,800 tok) vs 5 ops 457.2 ms (~5,214 tok); `--since head` ~165 tok (94.3 ms).
  - HTTP MCP (read-only): 6 ops in 786.8 ms (43.9 ms/op median), 1 write blocked.
  - Remote HTTP sync (5 events): push 107.5 ms / pull 96.8 ms (3,059 B); `sync --watch` 132.3 ms; fork report 100.1 ms (3 probes).

### Queued for Cycle 37 (`v1.0.0`)
1. Address any findings from the final cold-eyes third-domain HTTP MCP test.
2. Polish README/onboarding for standalone GitHub release, re-verify all stores (house, microgrid, fresh neutral `init`), and tag/release `v1.0.0`.


---

## Cycle 37 — `v1.0.0` (2026-12-28) — Release: Cold-Eyes v5 Fixes, GAP-84 & Standalone README

Pure SoT Architecture Mandate (Python 3 stdlib only, zero external dependencies, no new calculators, `import sot` 100% backward-compatible, 22 MCP tools). Final cycle of the bounded 2-cycle `v1.0.0` wrap-up.

### 1. Closed Cold-Eyes v5 findings + GAP-84
- **[P1] GAP-84 (post-`init` custom roles/layers):** added `schema_check.apply_store_vocabulary()` / `load_store_schema()` that bind `role` / `layer` enums in loaded `event.schema.json` / `simulate.schema.json` to live `store_roles()` / `store_layers()`. These are used by `validate_event_schema`, `simulate` pre-validation, and `contract` (payload schemas + MCP simulate schema). `schema --json` `store_capabilities` now advertises `roles`, `requirement_layers` and `floor_layers`. `store_permissions()` now gives undeclared custom roles least-privilege `observer` ops (`discover/read/view`).
- **[P1] `entity.revised` payload:** `cli_write` keeps optional `title`, `refs` and `tags` alongside `data`. Flat-dict `--payload` shorthand promotes those keys, and `--data` stays a pure data wrap. `--title` is honored.
- **[P2] `issue.raised.affects`:** referential validation rejects targets that are not existing entity/binding/input-set/view/issue ids. All legacy Brenham and microgrid issues already resolve.
- **[P2] Residual residential strings:** the CLI description is now "Agent-First Source of Truth — agent contract CLI". On a fresh `init`, `input_set.kind` enums map `permit_basis` → `approval_basis` and `value_engineering` → `alternative`. The Brenham fixture is unchanged.
- Tests: `test_cycle37_gap84_post_init_custom_roles_layers` and `test_cycle37_revised_payload_keeps_refs_tags_title_and_issue_affects_validated`.

### 2. README rewritten for standalone GitHub release
- Covers zero-dependency setup, a CLI quickstart, a domain-neutral `init` example (verified end to end), the stdio/HTTP MCP and sync quickstart, an architecture table, and the verified v1.0.0 benchmark highlights.

### 3. Verification & Benchmark (v1.0.0)
- `validate --strict --since evt-0226 --json`: exit 0 (295 events, 0 errors, 0 warnings).
- `fixtures/microgrid validate --strict`: exit 0 (7 events, 0/0).
- Fresh domain-neutral `init` `validate --strict`: exit 0.
- `check-stale --active-only`: exit 0 (15 active / 67 retired / 0 flagged).
- `unittest discover -s tests`: 53/53 PASS (~35 s).
- `bench.py`:
  - Onboarding 8,911 B (~2,228 tok).
  - 5 queries / 8 ops.
  - 9-calc recompute 580.3 ms parallel vs 747.7 ms sequential.
  - Schema 59,861 B / 22 tools.
  - MCP 8 res / 9 tpl / 4 prm.
  - Context pack ~1,800 vs ~5,214 tok.
  - HTTP MCP median 43.9 ms/op.
  - Sync push 136.4 ms / pull 102.2 ms.
- Manifest version bumped to `1.0.0`. Annotated tag `v1.0.0`.
