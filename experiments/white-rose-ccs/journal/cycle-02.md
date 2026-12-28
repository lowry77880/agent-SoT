# Cycle 2 Journal — UK White Rose CCS FEED Live Multi-Agent Testbed (Agent-SoT v1.4.0)

- **Date:** 2026-12-28 (America/Chicago)
- **Agent-SoT Version:** `v1.4.0` (branch `testbed/white-rose-ccs`, `sot_pkg/` untouched)
- **Store:** `experiments/white-rose-ccs/store/`
- **Execution Mode:** Four **truly concurrent** role agents (`process_capture`, `pipeline_transport`, `offshore_storage`, `hse_controls`) running simultaneously as separate agent processes, coordinating **solely through the store** (`discover`, `read`, `delta`, `context-pack`, `propose`, `simulate`, `lease`/`release`).
- **Role Reports:** `cycle-02/{process_capture,pipeline_transport,offshore_storage,hse_controls}.md`

---

## 1. Concurrency Results

- **Window:** `2026-12-28 16:28:20` → `16:32:49 CST` (**4 min 29 sec** wall-clock)
- **Events written:** **56 interleaved events** (`evt-0067` → `evt-0122`), growing the store from 66 to **122 events**.
  - `pipeline_transport`: **23 events**
  - `hse_controls`: **15 events**
  - `offshore_storage`: **10 events**
  - `process_capture`: **8 events**
- **By event type:** `entity.revised`: 44, `issue.raised`: 6, `status.changed`: 4, `decision.recorded`: 1, `issue.resolved`: 1.
- **Interleaving & Collisions:** **16 role-switch transitions** across the 56 events, **0 CAS retries / 0 write conflicts / 0 lost updates**.
- **Mechanism:** Every role acquired advisory leases (`sot.py lease`, `--respect-leases`) before editing, used subject-level optimistic concurrency (`--expected-subject-version`), and polled `delta --since <last_seen>` between rounds (3+ rounds per role).
  - Live lease coordination verified: `pipeline_transport` observed `offshore_storage`'s active lease on `equipment.endurance_filters_fil32003` and skipped it; `pipeline_transport` observed `hse_controls`'s v3/v4 edits on `equipment.barm_hipps_aa34001` and avoided overwriting or duplicating the HIPPS issue; `offshore_storage` co-edited `conflict.wr27_offshore_venting` (v2 → v3) cleanly on top of `hse_controls`'s v2.

---

## 2. Conflict Status: Start vs. End of Cycle 2

| Conflict | WR ID | Start of Cycle 2 | End of Cycle 2 | Cycle 2 Action |
|---|---|---|---|---|
| `conflict.wr38_d19_propagation` | WR-38 | `resolved` | `resolved` | Unchanged (D-19 235 barg propagated in Cycle 1; `decision.d19_235barg_uprating` migrated to `field_provenance`). |
| `conflict.wr17_maop` | WR-17 | `resolved` | `resolved` | Unchanged (`decision.wr17_maop_resolution` migrated to `field_provenance`; `requirement.onshore_maop` promoted to `Verified`). |
| `conflict.wr02_wr50_trunk_length` | WR-2/WR-50 | `resolved` | `resolved` | Unchanged (`decision.wr02_wr50_trunk_length` migrated to `field_provenance`). |
| `conflict.wr51_well_count` | WR-51 | `resolved` | `resolved` | Migrated to v1.4 `field_provenance` (`evt-0117`, `decision.d23_three_wells` migrated in `evt-0116`). |
| `conflict.wr54_comah_tier` | WR-54 | `resolved_conditional` | `resolved_conditional` | Migrated to v1.4 `field_provenance` (`evt-0070`); D-01 blanked-tie-in reversion trigger and K11 COMAH 2015 vs 1999 citation note (WR-66) added. |
| `conflict.wr28_barmston_pump_split` | WR-28 | **`open`** | **`resolved`** | **Resolved by `pipeline_transport`** (`evt-0097`–`evt-0100`): `K02 p.45` explicitly reconciles `K29 p.21` (8 × 2.43 MTPA) and `K31 p.31/32/38` (3×50%, 3×20%, 2×14.3%) as Year 1/5/10 phased increments of identical 2.43 MTPA pumps with N+1 sparing. Recorded `decision.wr28_barmston_pump_phasing` and closed `issue.wr28_pump_split_hold`. Minor K24 Table 2.15 qty typo (WR-74: 3 vs 5 future pumps) noted separately. |
| `conflict.wr27_offshore_venting` | WR-27 | **`open`** | **`open`** | **Jointly sharpened** by `hse_controls` (`evt-0074`) and `offshore_storage` (`evt-0115`): K37 p.40 (~15 d), K03 p.32 (separate systems), and K34 p.95 (23.6 d) remain irreconcilable without a K05 decision; added D-19 inventory impact, `-78.5 °C` CO2 sublimation vs `-46 °C` LTCS hazard floor, K12 onshore-venting prohibition & 6 m / 45° vent-boom CFD envelopes, and 4 concrete settling criteria. |

**Conflict totals:** 7 tracked → **5 resolved, 1 resolved_conditional, 1 open** (down from 2 open at start of Cycle 2).

---

## 3. New Issues & Cross-Role Catches

Six new `warning` issues were raised during Cycle 2 and one Cycle 1 issue (`issue.wr28_pump_split_hold`) was resolved, leaving **7 open / 1 resolved** issues:

1. **`issue.hse_endurance_bhp_caprock_protection` (`evt-0114`, raised by `hse_controls`) — High-value cross-role safety catch:**
   - Polling `delta`, `hse_controls` reviewed `offshore_storage`'s newly added assumption `station.plat.reservoir_max_allowable_bhp_barg = 240 barg` (1,300 m TVDSS, no downhole choking) against D-19's 235 barg surface design pressure + ~100–115 bar dense-phase CO2 hydrostatic column (>330 barg static BHP at 1,300 m TVDSS), noting that platform HIPPS `10-AA34002-A/B-D200` is marked *future* in K24 p.23. Flagged for caprock integrity / wellhead overpressure protection review.
2. **`issue.wr80_offshore_hydrotest_d19_gap` (`evt-0101`, raised by `pipeline_transport`) → `issue.wr80_endurance_riser_hydrotest_boundary` (`evt-0118`, raised by `offshore_storage`) — Live cross-role chain reaction:**
   - `pipeline_transport` flagged that K33's legacy 239.7 barg offshore hydrotest falls below PD 8010-2's `1.25 × 235 = 293.75 barg` post-D-19 (exceeding Barmston's 2500# 281.5 barg flange rating).
   - Polling `delta`, `offshore_storage` immediately caught the offshore-end mirror problem on Endurance platform (293.75 barg also exceeds platform 2500# 281.5 barg reception flanges / `FIL32003` 235 barg design pressure) and opened `issue.wr80_endurance_riser_hydrotest_boundary`.
3. **`issue.wr79_wr81_hipps_d19_discrepancy` (`evt-0075`, raised by `hse_controls`):** Barmston HIPPS P&ID 5.19 (K31 p.34) still specifies a 200 barg trip setpoint post-D-19 (235 barg MAOP) with no valve-closure surge margin (WR-79), and K12 p.176 (mechanical pressure device) conflicts with K29 p.36 / K02 p.45 (instrumented SIS) (WR-81).
4. **`issue.wr33_wr99_drax_export_basis_and_permit_purity` (`evt-0087`, raised by `process_capture`):** EP-Info p.51 permit answers state 95 mol% typical CO2 export purity (below the `>= 96 mol%` regulatory floor in `requirement.co2_entry_purity`) vs 99.9 mol% confirmed GPU export (K23 p.19) and 99.7 mol% T&S H&MB (K23 p.22), alongside five export flow figures (269.4–306 t/h, WR-33).
5. **`issue.wr25_offshore_filter_spec_conflict` (`evt-0105`, raised by `offshore_storage`):** Offshore fine filter `03-FIL32003` particle rating (<=5 micron K30 p.19 vs 10 micron K37 p.36) and capacity (5.7 MTPA K24/K30 vs 2.65/5 MTPA K37) conflict.

---

## 4. v1.4 Manifest Guard Test (Synthesis Pass)

Both v1.4 opt-in guards (`"require_field_provenance": true`, `"protect_sourced_fields": "require_decision_ref"`) were enabled in `store/manifest.json` and tested:

1. **Dry-run `simulate` enforcement (both guards ON) — Confirmed working:**
   - Adding an unsourced field (`station.barm.test_unsourced_param = 999`): **REJECTED (`exit=2`, `ok: false`)** — `field provenance violation: station.barm.test_unsourced_param: missing field_provenance entry for new/changed field (require_field_provenance=true)`.
   - Overwriting a sourced field (`station.barm.kp_km = 75.0`) without `decision_ref`: **REJECTED (`exit=2`, `ok: false`)** — `field provenance violation: station.barm.kp_km: cannot overwrite sourced field without a non-empty decision_ref (protect_sourced_fields=require_decision_ref)`.
2. **`validate --strict` with both guards ON — Failed (`exit=1`):**
   - Returned **113 errors across 34 entities**, **all 113** from `require_field_provenance=true` (**0** from `protect_sourced_fields`): `conflict: 42`, `decision: 21`, `station: 15`, `requirement: 9`, `kpi: 8`, `pipeline_section: 8`, `stream: 6`, `equipment: 4`.
   - **Why:** `validate_store_field_provenance` enforces `require_field_provenance` retroactively on *every* `data` key of *every* entity in the store — including structural/administrative keys (`from_station`, `to_station`, `description`, `streams`, `wr_id`, `severity`, `summary`, `affected_entities`, legacy `_provenance`) and 6 untouched v1.3-seeded entities (`project.white_rose_ccs`, `kpi.white_rose_feed`, `decision.d18_colder_flanges`, `conflict.wr02_wr50_trunk_length`, `conflict.wr17_maop`, `conflict.wr38_d19_propagation`).
   - Testing `protect_sourced_fields: "require_decision_ref"` alone **passed `validate --strict` (`exit=0`, 0 errors, 0 warnings)**.
3. **Final manifest state:** Both guards left **off** in `manifest.json` so `validate --strict` passes cleanly (`exit=0`, 0 errors, 0 warnings).

---

## 5. Final Store Stats

- **Events:** 122 (46 seed + 20 Cycle 1 + 56 Cycle 2); hash chain intact.
- **Entities:** 47 (`decision: 9`, `station: 8`, `equipment: 7`, `conflict: 7`, `requirement: 5`, `stream: 5`, `pipeline_section: 4`, `kpi: 1`, `project: 1`).
- **Status:** 43 `Preliminary`, 4 `Verified` (`requirement.{co2_entry_purity,onshore_maop,ts_design_flow,offshore_pressure_regime}` promoted by `hse_controls`).
- **First-class `field_provenance`:** **41 / 47 entities**, **294 tagged fields** (`sourced: 245`, `derived: 22`, `assumed: 17`, `conflicted: 10`).
- **Issues:** 7 open, 1 resolved.
- **Active leases:** 0 (all released cleanly).
- **X-class demo data committed:** 0 (`station.drax` KP=0 and `station.toll` KP=26 remain excluded).
