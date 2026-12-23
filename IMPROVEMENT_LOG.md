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
