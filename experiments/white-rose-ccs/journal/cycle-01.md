# Cycle 1 Journal — UK White Rose CCS FEED Multi-Agent Testbed

- **Date:** 2026-12-28 (America/Chicago)
- **Agent-SoT Version:** `v1.3.0` (branch `testbed/white-rose-ccs`, `sot_pkg/` untouched)
- **Store:** `experiments/white-rose-ccs/store/`
- **Roles:** `process_capture`, `pipeline_transport`, `offshore_storage`, `hse_controls`, plus read-only `reviewer`
- **Mission:** Propagate published FEED Decision D-19 (235 barg offshore uprating, removing offshore booster pumps; K05 p.30) across Drax → Barmston → Endurance, resolve coupled KKD document conflicts (WR-38, WR-17, WR-2/WR-50, WR-28, WR-27, WR-51, WR-54), and fill missing hydraulic parameters strictly as flagged `assumed` values with rationale.

---

## Seeding Summary (Events `evt-0001` → `evt-0046`)
- Initialized a clean zero-domain store with `sot.py init` and configured `manifest.json` with 10 custom `entity_kinds` and 6 custom `roles` + `role_permissions` (strictly read-only `reviewer`).
- Seeded **44 entities** (1 project, 1 KPI, 8 stations, 4 pipeline sections, 5 streams, 7 equipment packages, 6 published K05 decisions, 7 WR conflict records, 5 requirements) strictly from verified citations in the UK White Rose KKD extraction (`/workspace/white-rose/`), excluding all `X`-class demo placeholders (e.g., omitted demo KPs on `station.drax` and `station.toll`).
- **Immediate finding during seeding:** Adding `requirement.offshore_pressure_regime` (`design_pressure_barg == 235`, `policy` floor layer) against the 3 legacy pre-D-19 entities (`pipeline_section.barm_land` = 182, `pipeline_section.land_plat` = 182, `equipment.endurance_filters_fil32003` = 200) immediately surfaced 3 live requirement violations in `validate --strict`—and write-locked subsequent single-entity `propose` calls.

---

## Round 1 — Orientation, Context Packs, Leases & Live Deadlock
- All 4 roles pulled `context-pack` on their domain entities (after hitting `rc=2` on `--json`; valid `--budget 800` packs ranged from `1,595 B` to `2,518 B`, ~399–630 tokens).
- **Provenance visibility surprise:** At `--budget 800`, `context-pack` silently pruned nested `_provenance` from `subject_record.data` (it reappeared at `--budget 4000`, `8,198 B`).
- All 4 engineering roles acquired advisory leases on their target entities (`6/6` succeeded). Read-only `reviewer` was cleanly blocked from acquiring a lease (`rc=2`).
- **Lease guard verified:** `pipeline_transport` attempting to revise `equipment.endurance_filters_fil32003` while `offshore_storage` held an active lease was hard-rejected with `rc=3` (`lease_conflict`).
- **Multi-entity floor deadlock hit live:**
  - `process_capture` tried to resolve WR-54 on `equipment.opp_lox_storage` → **rejected** (`requirement_violation` on unrelated offshore entities).
  - `pipeline_transport` tried to uprate `pipeline_section.barm_land` to 235 barg → **rejected** (because `land_plat` and `fil32003` were still 182/200).
  - `offshore_storage` tried to uprate `equipment.endurance_filters_fil32003` to 235 barg → **rejected** (because `barm_land` and `land_plat` were still 182).

---

## Round 2 — Breaking the Deadlock & Cross-Discipline Conflict Resolution
- **Coordinated atomic D-19 migration:** `pipeline_transport` prepared an atomic `simulate` patch updating `barm_land`, `land_plat`, and `fil32003` to `235 barg` with `expected_version: 1` guards and full superseded-source provenance.
  - First `simulate --commit --respect-leases` was cleanly blocked (`rc=3`, `lease_conflict`) while `offshore_storage` still held its lease on `fil32003`.
  - `offshore_storage` released its lease; `pipeline_transport` ran a dry-run `simulate` (`ok: true`) and committed atomically (`committed: true`). RFC 7396 merge preserved all sibling `_provenance` keys on `barm_land`. `validate --strict` immediately flipped to `ok: true`.
- **`pipeline_transport`:**
  - Probed `requirement.onshore_maop` floor with K43's competing `150 barg` → **hard-rejected** (`rc=2`, `regulatory` floor `<= 135`).
  - Recorded `decision.wr17_maop_resolution` (confirming 135 barg onshore per K02/K29/DCO; offshore governed by D-19 235 barg) and `decision.wr02_wr50_trunk_length` (adopting 68.0 km DCO basis, sensitivity 66.3–69.0 km, rejecting K43/K44 60 km).
  - Revised `pipeline_section.camb_barm` with `length_km: 68.0`, confirmed `maop_barg: 135`, and added missing `roughness_mm: 0.045` flagged `status: "assumed"` with rationale (from `wrc.json`).
  - Revised `equipment.barm_pumps_pu33001` adding `pump_efficiency_pct: 74.4` flagged `status: "assumed"` with rationale (back-calculated from K24 rated head 1,182 m, 277,234 kg/h, 1,200 kW per `wrc.json`). Kept **WR-28** open pending primary K31 P&ID phase-basis reconciliation.
- **`offshore_storage`:**
  - Updated `station.plat` (`offshore_boosters_in_scope: false`) and `equipment.endurance_future_boosters_ex33002` (`scope_status: "eliminated_by_d19"`) per D-19.
  - Resolved **WR-51** on `equipment.endurance_wellheads`: updated `active_injector_wells` from `2` (K37 aim) to `3` (K05 D-23, K39 p.12, K44 p.6; 99.2% availability).
- **`process_capture`:**
  - Resolved **WR-54** on `equipment.opp_lox_storage`: set `comah_tier: "lower_tier_conditional_on_d01"` citing K05 D-01 & K12 p.22, explicitly documenting the condition (1×300 m³ back-up LOX tank; reverts to upper tier if blanked tie-ins are expanded).
- **`hse_controls`:**
  - Updated `equipment.barm_hipps_aa34001` (`protected_pipeline_design_pressure_barg: 235`), noting discharge piping is already 2500# (281.5 barg) while HIPPS trip setpoint & SIL study require update for 235 barg.
  - Attempted to raise `issue.wr27_venting_qra_hold` for unresolved **WR-27** → hit `schema_validation_failed` (missing `payload.affects`/`summary`/`severity`), fixed in Round 3.

---

## Round 3 — Sync, Closure, Guard Verification & Honest Gap Probes
- **Incremental sync:** `delta --since evt-0046` returned all Round 2 changes in `1,571 B` (~393 tokens).
- **Open holds logged cleanly as tracked issues:**
  - `hse_controls` inspected `schema --event issue.raised` and raised `issue.wr27_venting_qra_hold` (**WR-27** left open—no K05 decision overrides K37 vs K03 vs K34, and D-19 235 barg increases offshore CO₂ inventory/blowdown energy).
  - `pipeline_transport` raised `issue.wr28_pump_split_hold` (**WR-28** left open pending K31 P&ID phase-basis check).
- **Conflict records closed:** `conflict.wr38_d19_propagation` (resolved), `conflict.wr17_maop` (resolved), `conflict.wr02_wr50_trunk_length` (resolved), `conflict.wr51_well_count` (resolved), `conflict.wr54_comah_tier` (resolved_conditional). Updated `kpi.white_rose_feed` (`pipeline_length_km_approx: 165.5`, `offshore_design_pressure_barg: 235`).
- **Negative requirement & RBAC probes verified:**
  - `stream.s14_endurance_rx` with `co2_mol_pct: 95.0` → **hard-rejected** (`requirement.co2_entry_purity`, regulatory floor `>= 96`).
  - `stream.s14_endurance_rx` with `mass_flow_kgh: 269380` → **hard-rejected** (`requirement.ts_design_flow`, policy floor `== 305374`).
  - `reviewer` attempting `propose` → **hard-rejected** (`role 'reviewer' is not permitted to 'propose'`).
  - **Provenance gap proven:** `process_capture` dry-run `simulate` adding `unflagged_ambient_temp_c: 10.0` to `station.drax` *without* `_provenance` returned `ok: true`—confirming v1.3.0 cannot enforce universal assumption tagging.
- All 10 leases released cleanly. Final `validate --strict`: **PASS** (`66` events, `46` entities, `2` open issues, `0` errors, `0` warnings, intact hash chain).

---

## Resolution Table (All 7 WR Conflicts)

| Conflict | Status | Final Value / Disposition | Provenance & Authority |
|---|---|---|---|
| **WR-38** (D-19 235 barg) | **Resolved** | `235 barg` design across `barm_land`, `land_plat`, `fil32003`, `barm_hipps`; offshore boosters eliminated on `station.plat` & `ex33002` | `sourced` — K05 p.30 (D-19), K01 p.28, K02 p.55 (exact revised offshore `wt_mm` noted unpublished) |
| **WR-17** (MAOP) | **Resolved** | `135 barg` onshore (rejecting K43 150 barg); `235 barg` offshore (per D-19) | `sourced` — K02 p.53, K29 p.24, PL-ExA p.75, `decision.wr17_maop_resolution` |
| **WR-2 / WR-50** (Trunk length) | **Resolved** | `68.0 km` Camblesforth–Barmston (sensitivity `66.3–69.0 km`; total `165.5 km`); K43/K44 `60 km` rejected | `sourced` — PL-ExA p.75, PL-DL p.2, K35 p.9, K29 p.24, `decision.wr02_wr50_trunk_length` |
| **WR-51** (Well count) | **Resolved** | `3` active 5.5 in OD injector wells on 6-slot platform (`99.2%` RAM availability) | `sourced` — K05 p.33 (D-23), K39 p.12, K44 p.6 |
| **WR-54** (COMAH tier) | **Resolved (Conditional)** | `lower_tier_conditional_on_d01` (holds only with 1×300 m³ back-up LOX tank; reverts to upper tier if expanded) | `sourced` — K05 p.9–10 (D-01), K12 p.22 |
| **WR-28** (Barmston pump split) | **Open** (`issue.wr28_pump_split_hold`) | `conflicted` — K29 p.21 `8×2.43 MTPA` vs K31 P&ID `3×50%, 3×20%, 2×14.3%` | `conflicted` — requires primary K31 P&ID phase-basis check |
| **WR-27** (Offshore venting) | **Open** (`issue.wr27_venting_qra_hold`) | `conflicted` — K37 single vent (~15 d) vs K03 separate vs K34 no single-point (23.6 d) | `conflicted` — no K05 decision; coupled to D-19 235 barg CO₂ inventory (QRA/HAZOP hold) |

### Assumed Parameters Added (Flagged `assumed`)
- `pipeline_section.camb_barm.roughness_mm = 0.045` (`assumed`, new commercial carbon steel, per `calc/wrc.json`).
- `equipment.barm_pumps_pu33001.pump_efficiency_pct = 74.4` (`assumed`, back-calculated from K24 rated head 1,182 m, 277,234 kg/h, 1,200 kW per `calc/wrc.json`).

---

## Honest Caveats on Unscripted Execution
- **Single-executor role switching:** All 4 roles were played sequentially by one executor switching roles between turns, rather than 4 truly independent concurrent LLM processes with separate memory windows. While each role operated strictly through the public `sot.py` CLI without reading `sot_pkg/`, a single executor naturally retains cross-role awareness (which makes coordination smoother than 4 blind agents).
- **No live PDF re-download required:** All KKD citations were verified against the pre-extracted structured JSON in `/workspace/white-rose/` (built directly from the published UK gov.uk KKD PDFs). Conflicts that could not be resolved from those excerpts (WR-27, WR-28) were honestly left open as tracked issues rather than guessed.
- **CLI-only transport:** Cycle 1 used the `sot.py` CLI rather than live concurrent HTTP MCP + SSE clients; testing 4 truly separate blind MCP agents concurrently is a natural follow-up for Cycle 2 once F-01 and F-02 are addressed.
