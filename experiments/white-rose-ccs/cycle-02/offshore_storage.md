# White Rose CCS — Cycle 2 Report: `offshore_storage`

- **Role / Actor:** `offshore_storage` / `agent_offshore_storage`
- **Store:** `/workspace/white-rose-c2/experiments/white-rose-ccs/store` (Agent-SoT v1.4.0)
- **Rounds completed:** 3 work rounds with `delta` polling between rounds (starting head `evt-0066` -> final observed head `evt-0122`, 122 events, 47 entities, 0 errors, 0 warnings).
- **Advisory leases:** Acquired and cleanly released on all 8 subjects touched (`station.plat`, `stream.s14_endurance_rx`, `equipment.endurance_filters_fil32003`, `equipment.endurance_wellheads`, `equipment.endurance_future_boosters_ex33002`, `conflict.wr27_offshore_venting`, `decision.d23_three_wells`, `conflict.wr51_well_count`). All entity revisions used `--expected-subject-version` and `--respect-leases`.

---

## 1. Events Appended (10 events)

| Event ID | Type | Subject | Version | Summary of Changes |
|---|---|---|---|---|
| `evt-0085` | `entity.revised` | `stream.s14_endurance_rx` | v1 -> v2 | Migrated all 7 Stream 14 fields to v1.4 first-class `field_provenance` (K23 p.22 Table 2.14); added 2 `derived` fields: `annual_mass_flow_mtpa: 2.675` (`305,374 * 8760 / 1e9`) and `volumetric_flow_m3h: 320.4` (`305,374 / 953`). |
| `evt-0086` | `entity.revised` | `equipment.endurance_future_boosters_ex33002` | v2 -> v3 | Migrated to v1.4 `field_provenance`; added K24 p.23 design temp, metallurgy, and dry/operating weights; preserved D-19 elimination (`scope_status: eliminated_by_d19`); tagged `cooler_duty_kw: 3820` as `conflicted` (WR-5: K24 p.23 thermal duty vs K36 p.24 electrical load column). |
| `evt-0102` | `entity.revised` | `station.plat` | v2 -> v3 | Migrated to v1.4 `field_provenance` (29 fields); added verified K02/K03/K12/K39/K41/K43 Endurance platform & Bunter Sandstone reservoir parameters; tagged `offshore_venting_philosophy`, `blowdown_days` (WR-27) and `reservoir_initial_pressure_barg`, `reservoir_initial_temp_c` (WR-21: 140.0 bar / 55.9 °C K39/K41/K43 vs 141.2 barg / 57.2 °C K02/K40) as `conflicted`; added 2 `assumed` fields. |
| `evt-0103` | `entity.revised` | `equipment.endurance_filters_fil32003` | v2 -> v3 | Migrated to v1.4 `field_provenance`; preserved D-19 `design_pressure_barg: 235` (satisfying `requirement.offshore_pressure_regime`); added K24 p.23 / K02 p.48 specs; tagged `capacity_mtpa: 5.7` and `filtration_rating_micron: 5` as `conflicted` (WR-25: K30 p.19 / K24 p.23 vs K37 p.36); added 1 `assumed` field. |
| `evt-0104` | `entity.revised` | `equipment.endurance_wellheads` | v2 -> v3 | Migrated to v1.4 `field_provenance`; added K02 p.46–56 and K03 p.28–29 perforation depths, WHP/shut-in setpoints, annual seawater/MEG washing, N2 pre-pressurisation, and downhole monitoring; added `derived` `avg_design_flow_per_well_mtpa: 0.892` (`2.675 / 3`, D-23) and 1 `assumed` field. |
| `evt-0105` | `issue.raised` | `issue.wr25_offshore_filter_spec_conflict` | — | Opened `warning` issue tracking WR-25 offshore fine filter particle rating (<=5 micron K30 p.19 vs 10 micron K37 p.36) and capacity (5.7 MTPA K24/K30 vs 2.65/5 MTPA K37) affecting `equipment.endurance_filters_fil32003` and `station.plat`. |
| `evt-0115` | `entity.revised` | `conflict.wr27_offshore_venting` | v2 -> v3 | Co-led WR-27 on top of `hse_controls` v2 without clobbering any v2 fields: added K12 onshore-venting prohibition (HS-19, K12 p.62/71/158/159), offshore 6 m / 45° vent-boom CFD sea-surface envelopes & obsolete K12 p.77 booster vent case (HS-21/HZ-10, K12 p.71/76/77/80/188), K03 p.34 pause-and-warm / bottom-venting low-temp mitigation, competing pre-D-19 section inventories (~24,000 te K03 p.33 vs ~21,250 t K33 p.68), and a 4th joint settling-evidence criterion. |
| `evt-0116` | `entity.revised` | `decision.d23_three_wells` | v1 -> v2 | Migrated all 9 D-23 fields to v1.4 `field_provenance` (K05 p.33). |
| `evt-0117` | `entity.revised` | `conflict.wr51_well_count` | v2 -> v3 | Migrated resolved WR-51 well-count conflict to v1.4 `field_provenance` with `decision_ref: decision.d23_three_wells`. |
| `evt-0118` | `issue.raised` | `issue.wr80_endurance_riser_hydrotest_boundary` | — | Cross-role reaction to `pipeline_transport`'s `issue.wr80_offshore_hydrotest_d19_gap`: flagged that PD 8010-2 D-19 strength test pressure (293.75 barg) on `pipeline_section.land_plat` also exceeds 2500# flange rating (281.5 barg) and 235 barg filter rating at the Endurance platform riser/reception boundary (`station.plat`, `equipment.endurance_filters_fil32003`). |

---

## 2. Assumptions & Derivations Added

### `assumed` (4 fields, all with explicit rationale)
1. `station.plat.nui_visit_interval_days = 90` — KKD defines Endurance as an NUI (K02 p.46) with annual 1-week well-washing campaigns (K03 p.28) but omits routine preventive maintenance visit cadence; quarterly (90-day) inspection assumed.
2. `station.plat.reservoir_max_allowable_bhp_barg = 240` — KKD gives initial datum pressure 140–141.2 barg and Year 5 winter 171 barg at 1,300 m TVDSS (K02 p.47) but omits geomechanical fracture pressure in extracted tables; 240 barg (~0.185 bar/m, ~80% of typical North Sea Bunter leak-off gradient ~0.23 bar/m) assumed pending K39/K41 geomechanics extraction. *(Note: `hse_controls` immediately reacted to this assumption via `issue.hse_endurance_bhp_caprock_protection`.)*
3. `equipment.endurance_filters_fil32003.clean_dp_bar = 0.2` — KKD specifies cartridge-type filters (K02 p.48, K24 p.23) without clean/dirty differential pressure; 0.2 bar clean dP (1.0 bar change-out alarm) assumed.
4. `equipment.endurance_wellheads.tubing_metallurgy = "13Cr / Super 13Cr CRA"` — KKD specifies 5.5 in OD tubing with annual seawater/MEG washing (K05 p.33, K03 p.28) without alloy grade in extracted tables; 13Cr/Super 13Cr CRA assumed.

### `derived` (3 fields, with exact formulas and sourced inputs)
1. `stream.s14_endurance_rx.annual_mass_flow_mtpa = 2.675` — `305,374 kg/h * 8,760 h/yr / 1e9` (K23 p.22 Stream 14).
2. `stream.s14_endurance_rx.volumetric_flow_m3h = 320.4` — `305,374 kg/h / 953 kg/m3` (K23 p.22 Stream 14).
3. `equipment.endurance_wellheads.avg_design_flow_per_well_mtpa = 0.892` — `2.675 MTPA / 3 active injectors` (K23 p.22 Stream 14 + K05 p.33 D-23).

---

## 3. Issues Touched & Cross-Role Coordination

- **WR-27 (`conflict.wr27_offshore_venting` + `issue.wr27_venting_qra_hold`) — Co-lead with `hse_controls`:** Confirmed unresolvable from published KKDs (no K05 decision reconciling K37 p.40 / K03 p.32 / K34 p.95). Read `hse_controls`'s v2 update via `delta` polling and layered v3 (`evt-0115`) with K12 HS-19/HS-21/HZ-10 CFD dispersion evidence and K03 p.33/34 inventory & low-temp mitigation. Issue remains open with sharpened joint closure criteria.
- **Opened `issue.wr25_offshore_filter_spec_conflict` (`evt-0105`):** Tracks WR-25 filter micron (5 vs 10) and capacity (5.7 vs 2.65/5 MTPA) conflict.
- **Opened `issue.wr80_endurance_riser_hydrotest_boundary` (`evt-0118`):** Direct reaction to `pipeline_transport`'s `issue.wr80_offshore_hydrotest_d19_gap`, extending the 293.75 barg vs 281.5 barg (2500# flange) isolation concern to the Endurance platform riser/reception boundary.
- **Observed live inbound reaction:** `hse_controls` opened `issue.hse_endurance_bhp_caprock_protection` in response to our `station.plat@v3` assumed `reservoir_max_allowable_bhp_barg: 240`.

---

## 4. Friction Findings (P0 / P1 / P2)

### P1 — `entity.revised` shallow-merges `data` with no field-deletion / unset mechanism (legacy `_provenance` cannot be cleaned up)
- **Command:**
  ```bash
  python3 sot.py --root experiments/white-rose-ccs/store propose --type entity.revised --subject stream.s14_endurance_rx --role offshore_storage --data @/tmp/s14_data.json --field-provenance @/tmp/s14_prov.json ...
  python3 sot.py --root experiments/white-rose-ccs/store read stream.s14_endurance_rx --role offshore_storage --purpose "verify-v14-field-provenance-merge" --json
  ```
- **Observed output:** `data keys: [ "stream_no", ..., "_provenance", "annual_mass_flow_mtpa", "volumetric_flow_m3h" ]` — even though `s14_data.json` omitted `_provenance`, the Cycle 1 legacy `data._provenance` blob survived intact alongside first-class `entity.field_provenance`, duplicating provenance payload and risking drift.
- **What v1.4 needs:** Explicit field-unset semantics on `entity.revised` (e.g. `--unset-fields _provenance` or `--replace-data`, or RFC 7396 JSON Merge Patch `null` removal).

### P1 — `delta` omits `actor`, `role`, `event_id`, and `rationale` for `changed_entities`
- **Command:**
  ```bash
  python3 sot.py --root experiments/white-rose-ccs/store delta --since evt-0082 --role offshore_storage --json
  ```
- **Observed output:** `changed_entities` items contain only `{id, version, status, field_provenance}` — not who changed them, which event ID caused the change, or why. To know whether `hse_controls` or `pipeline_transport` updated `conflict.wr27_offshore_venting@v2` and what they added, an agent must issue a follow-up `read` per changed entity.
- **What v1.4 needs:** Include `last_event_id`, `last_role`, `last_actor`, and `last_rationale` (or an optional `--include-events` flag) in `delta` output so concurrent agents can triage teammate edits in one call.

### P2 — `schema --event entity.revised` omits `field_provenance` from `payload_schema`
- **Command:**
  ```bash
  python3 sot.py --root experiments/white-rose-ccs/store schema --event entity.revised
  ```
- **Observed output:** `payload_schema.properties` lists only `data`, `title`, `tags`, `refs` — `field_provenance` is missing from the reported schema even though `propose --field-provenance` writes `payload.field_provenance` and the validator enforces it.
- **What v1.4 needs:** Expose `field_provenance` (and its allowed `kind` enum + item schema) in `sot.py schema --event entity.created|entity.revised`.

### P2 — `evidence` kind enum omits `issue` (cannot cite another issue directly as `issue:<id>`)
- **Command:**
  ```bash
  python3 sot.py --root experiments/white-rose-ccs/store propose --type issue.raised --subject issue.wr80_endurance_riser_hydrotest_boundary --evidence "issue:issue.wr80_offshore_hydrotest_d19_gap" ...
  ```
- **Observed output:** `exit 2: schema_validation_failed ... $.evidence[2].kind expected one of ['web_source', 'document', ..., 'entity', ..., 'decision', 'note'], got 'issue'`. Had to fall back to `entity:issue.wr80_offshore_hydrotest_d19_gap`.
- **What v1.4 needs:** Add `"issue"` to the `evidence[].kind` enum (or document that issues are cited via `entity:`).

### P2 — Minor CLI discoverability / ergonomics notes
- `sot.py read <id> --role offshore_storage` fails with `exit 2: the following arguments are required: --purpose` (good auditability, though `discover`'s `next reads` hint doesn't remind agents of `--purpose`).
- No dedicated `sot.py issues` subcommand (issues are surfaced in `discover`, `delta`, and `context-pack`, which worked well once learned).
- **Positive v1.4 highlights:** `--expected-subject-version` + `lease`/`release` + `--respect-leases` made 4-way concurrent writes completely conflict-free (0 CAS retries needed across 56 concurrent events from `evt-0066` to `evt-0122`), and `context-pack station.plat` stayed cleanly within budget (`1,926 / 2,000` tokens) while preserving all 29 `provenance_tags`.
