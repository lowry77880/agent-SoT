# Cycle 2 Role Report — `pipeline_transport` (Agent-SoT v1.4.0)

- **Role:** `pipeline_transport` (`actor: agent_pipeline_transport`)
- **Worktree / Store:** `/workspace/white-rose-c2` / `experiments/white-rose-ccs/store`
- **Start head:** `evt-0066` (66 events, 46 entities, 2 open issues)
- **End head:** `evt-0122` (122 events, 47 entities, 7 open / 1 resolved issues, `validate --strict` exit 0, 0 errors, 0 warnings)
- **Rounds completed:** 3 full work rounds with advisory leases (`--respect-leases`), subject-level CAS (`--expected-subject-version`), and `delta` polling between every round.

---

## 1. Events Committed (23 events)

### Round 1 — Pipeline Sections & Transport Streams (`evt-0076`–`evt-0082`)
| Event ID | Subject | New Ver | Summary |
|---|---|---:|---|
| `evt-0076` | `pipeline_section.drax_camb` | v2 | Migrated all 9 sourced fields (K29 p.23 Table 4.11) to v1.4 `field_provenance`; added derived `id_mm = 300.1` and assumed `roughness_mm = 0.045`. |
| `evt-0077` | `pipeline_section.camb_barm` | v3 | Migrated all fields to `field_provenance` (preserving WR-2/WR-50 68 km and WR-17 135 barg competing/decision refs); added derived `id_mm = 571.8`, `base_velocity_ms = 0.389`, and DCO-scaled `base_dp_bar_total = 0.932`. |
| `evt-0078` | `pipeline_section.barm_land` | v3 | Migrated all fields to `field_provenance` (D-19 235 barg with superseded 182 barg competing entry); added derived `id_mm = 571.8`. |
| `evt-0079` | `pipeline_section.land_plat` | v3 | Migrated all fields to `field_provenance` (D-19 235 barg with superseded 182/200 barg competing entries); added derived `id_mm_pre_d19 = 562.0` and `hydrotest_pressure_d19_min_barg = 293.75` (flagging WR-80 gap vs legacy K33 239.7 barg). |
| `evt-0080` | `stream.s03_camb_combined` | v2 | Migrated all 5 process fields to v1.4 `field_provenance` (K23 p.22 Table 2.14, Stream 3). |
| `evt-0081` | `stream.s11_barm_suction` | v2 | Migrated all 5 process fields to v1.4 `field_provenance` (K23 p.22 Table 2.14, Stream 11). |
| `evt-0082` | `stream.s12_barm_discharge` | v2 | Migrated all 5 process fields + `operating_note` to v1.4 `field_provenance` (K23 p.22 Table 2.14, Stream 12 & Note 3; K34). |

### Round 2 — WR-28 Resolution, WR-80 Issue, Metering & Transport Stations (`evt-0097`–`evt-0101`, `evt-0106`, `evt-0108`–`evt-0113`)
| Event ID | Subject | New Ver | Summary |
|---|---|---:|---|
| `evt-0097` | `decision.wr28_barmston_pump_phasing` | v1 | Recorded WR-28 resolution: `K02 p.45` explicitly reconciles `K29 p.21` (8 × 2.43 MTPA) and `K31 p.31/32/38` (3×50%, 3×20%, 2×14.3%) as 3 phased increments of identical 2.43 MTPA pumps with N+1 sparing. |
| `evt-0098` | `equipment.barm_pumps_pu33001` | v3 | Resolved `duty_split_basis` to `phased_8x2.43_MTPA_n_plus_1`; added `qty_year1=3`, `qty_year5_total=6`, `qty_year10_total=8`, `rated_volumetric_flow_m3h=356` (K31 p.38), `turndown_flow_kgh=92466` (K02/K03); reclassified `pump_efficiency_pct=74.4` as `derived` with explicit formula; migrated all 16 fields to `field_provenance`. |
| `evt-0099` | `conflict.wr28_barmston_pump_split` | v2 | Updated `resolution_status = "resolved"`, linked `decision.wr28_barmston_pump_phasing`, noted residual minor K24 Table 2.15 qty typo (`WR-74`: 3 vs 5 future pumps). |
| `evt-0100` | `issue.wr28_pump_split_hold` | resolved | Closed `issue.wr28_pump_split_hold` (`resolved_by: decision.wr28_barmston_pump_phasing`). |
| `evt-0101` | `issue.wr80_offshore_hydrotest_d19_gap` | open (warning) | Raised cross-role issue on `pipeline_section.land_plat`, `pipeline_section.barm_land`, `decision.d19_235barg_uprating`: legacy K33 hydrotest (239.7 barg) is below PD 8010-2 `1.25 × 235 = 293.75 barg` (which also exceeds 2500# flange rating 281.5 barg if tested against Barmston boundary valves). |
| `evt-0106` | `equipment.barm_metering_aa31001` | v2 | Migrated to `field_provenance`; added sourced `flow_kgh = 1940639` and `op_pressure_range_barg = "100.5 to 178.1"` (K24 p.22 Table 2.15, K31 p.34). |
| `evt-0108` | `station.camb` | v2 | Migrated `site_code`, `kp_km` to `field_provenance` (K29 p.23). |
| `evt-0109` | `station.barm` | v2 | Migrated `kp_km`, `retaining_wall_height_m`, `eu_ets_metering_location` to `field_provenance` (PL-DCO p.47, K05 p.32–34). |
| `evt-0110` | `station.land` | v2 | Migrated `kp_km`, `lat`, `lon` to `field_provenance` (PL-DCO p.48, K33 p.53 Table 6.3). |
| `evt-0111` | `station.dalt` | v2 | Migrated `kp_km` to `field_provenance` (PL-DCO p.43). |
| `evt-0112` | `station.sker` | v2 | Migrated `kp_km` to `field_provenance` (PL-DCO p.45). |
| `evt-0113` | `station.toll` | v2 | Migrated `site_code` (K29 p.24) and kept `kp_km: null` with `assumed` rationale explicitly excluding X-class demo KP=26. |

### Round 3 — Transport Decisions Migration (`evt-0119`–`evt-0122`)
| Event ID | Subject | New Ver | Summary |
|---|---|---:|---|
| `evt-0119` | `decision.d19_235barg_uprating` | v2 | Migrated all 5 D-19 fields to v1.4 `field_provenance` (K05 p.30, K01 p.28, K02 p.55). |
| `evt-0120` | `decision.d22_eu_ets_metering` | v2 | Migrated `metering_station` and `regulation` to v1.4 `field_provenance` (K05 p.32–33). |
| `evt-0121` | `decision.wr02_wr50_trunk_length` | v2 | Migrated adopted 68 km basis, sensitivity band, and competing values to v1.4 `field_provenance` (PL-ExA p.75, PL-DL p.2, K29 p.24). |
| `evt-0122` | `decision.wr17_maop_resolution` | v2 | Migrated adopted 135 barg onshore MAOP, rejected 150 barg outlier, and 235 barg offshore basis to v1.4 `field_provenance`. |

---

## 2. Assumptions & Derived Values Added

### Assumed values (`kind: "assumed"`)
1. **`pipeline_section.drax_camb.roughness_mm = 0.045`** — New commercial carbon steel CO2 feeder pipe; not published in White Rose KKDs; consistent with `camb_barm` and `wrc.json`.
2. **`pipeline_section.camb_barm.roughness_mm = 0.045`** — Migrated from Cycle 1 `_provenance` to first-class `field_provenance`.
3. **`station.toll.kp_km = null`** — Explicitly recorded as omitted/null because no published KKD chainage exists in extracted sources and dashboard KP=26 is X-class demo content.

### Derived values (`kind: "derived"`)
1. **`pipeline_section.drax_camb.id_mm = 300.1`** — `323.9 - 2 * 11.9` (K29 p.23 Table 4.11).
2. **`pipeline_section.camb_barm.id_mm = 571.8`** — `610 - 2 * 19.1` (K29 p.24 Table 4.12).
3. **`pipeline_section.camb_barm.base_velocity_ms = 0.389`** — Darcy-Weisbach base velocity at 305,374 kg/h, 103.0 barg, 18.8 °C, ID 571.8 mm, ρ=848.5 kg/m³ (`wrc.json` base scenario).
4. **`pipeline_section.camb_barm.base_dp_bar_total = 0.932`** — `0.013704 bar/km * 68.0 km` (scaled from `wrc.json` base gradient to DCO 68.0 km length; depends on assumed `roughness_mm = 0.045`).
5. **`pipeline_section.barm_land.id_mm = 571.8`** — `610 - 2 * 19.1` (K29 p.28 Table 4.14; pre-D-19 wall).
6. **`pipeline_section.land_plat.id_mm_pre_d19 = 562.0`** — `610 - 2 * 24.0` (K29 p.28 Section 4.3.9; pre-D-19 wall).
7. **`pipeline_section.land_plat.hydrotest_pressure_d19_min_barg = 293.75`** — `1.25 * 235 barg` minimum PD 8010-2 strength test under D-19 (supersedes legacy K33 239.7 barg per WR-80).
8. **`equipment.barm_pumps_pu33001.pump_efficiency_pct = 74.4`** — Reclassified from `assumed` to `derived`: `(277234 * 9.80665 * 1182) / (3.6e6 * 1200) = 74.39%` from K24 Table 2.15 p.22.

---

## 3. Issues & Cross-Role Coordination

- **Resolved `issue.wr28_pump_split_hold` (`evt-0100`):** `K02 p.45` explicitly documents Barmston booster pump phasing: Year 1 = `3 x 50% (2.43 MTPA each)`, Year 5 = `6 x 20% (3 added, 2.43 MTPA)`, Year 10 = `8 x 14.3% (2 added, 2.43 MTPA)`. Thus `K29 p.21` (8 × 2.43 MTPA) and `K31 p.31/32/38` (3×50%, 3×20%, 2×14.3%) describe the exact same 8 identical pumps at different installation phases.
- **Raised `issue.wr80_offshore_hydrotest_d19_gap` (`evt-0101`):** Flagged K33's 239.7 barg hydrotest vs D-19's 293.75 barg PD 8010-2 requirement (and the 281.5 barg 2500# boundary-valve limit). In Round 3 `delta`, `offshore_storage` reacted by opening `issue.wr80_endurance_riser_hydrotest_boundary`.
- **Respected concurrent edits & leases:**
  - `offshore_storage` held an active lease on `equipment.endurance_filters_fil32003` and migrated it to v3 + opened `issue.wr25_offshore_filter_spec_conflict`; `pipeline_transport` left it untouched.
  - `hse_controls` migrated `equipment.barm_hipps_aa34001` to v3/v4 and opened `issue.wr79_wr81_hipps_d19_discrepancy`; `pipeline_transport` inspected v3/v4 and avoided duplicate edits or duplicate HIPPS issues.
  - `process_capture` opened `issue.wr33_wr99_drax_export_basis_and_permit_purity` affecting `pipeline_section.drax_camb`; verified `stream.s01_drax_out@v3` retains the 305,374 kg/h / 99.7 mol% T&S H&MB basis.

---

## 4. Friction Findings (Agent-SoT v1.4.0)

### P1-1: `delta` output explodes in size with `field_provenance` AND omits event attribution
- **Command:** `python3 sot.py --root experiments/white-rose-ccs/store delta --since evt-0066 --role pipeline_transport`
- **Observed output:** **40,595 bytes (1,446 lines)** for just 18 events (and **38,402 bytes** for 26 events in Round 2 `delta --since evt-0087`), overflowing tool output buffers.
- **Root cause:** `delta` dumps the entire `field_provenance` object of every changed entity in `changed_entities[]`, yet omits `event_id`, `role`, `actor`, `rationale`, and which fields actually changed. To learn *who* edited `equipment.barm_hipps_aa34001@v3` and *why*, an agent must make an extra `sot.py read` call.
- **What v1.4 needs:** A compact default (or `--summary`) `delta` mode returning `{event_id, type, subject, version, role, actor, rationale, changed_fields}` without inlining full `field_provenance` maps.

### P1-2: Undocumented & unenforced `field_provenance.sources[]` schema caused live cross-agent format drift
- **Commands:**
  - `python3 sot.py --root experiments/white-rose-ccs/store schema --event entity.revised` → returns `payload_schema` with properties `data, title, tags, refs` — **`field_provenance` is completely absent**.
  - `propose --field-provenance` dry-run tests accepted BOTH `"sources": ["K29 p.23"]` (exit 0) and `"sources": [{"document":"K29","page":23,"ref":"..."}]` (exit 0).
- **Observed impact:** In the live run, `process_capture` wrote string arrays (`"sources": ["K05 p.9-10 (D-01)"]`) while `pipeline_transport` wrote structured objects (`"sources": [{"document": "K23", "page": 22, "ref": "Table 2.14, Stream 12"}]`) into the exact same store.
- **What v1.4 needs:** Publish `field_provenance` in `schema --event entity.revised` (and `entity.created` / `decision.recorded`) and enforce one canonical `sources[]` item schema (preferring structured `{document, page, ref}`).

### P1-3: No documented key-deletion / legacy `_provenance` cleanup path on `entity.revised`
- **Observed:** `entity.revised` merges `payload.data`, so legacy v1.3 `_provenance` blobs remain inside `data` alongside new v1.4 `field_provenance`, bloating `context-pack` (listed in `truncated_fields: ["_provenance", ...]`). `hse_controls` spent an extra event (`evt-0107`) specifically to strip `_provenance` from `equipment.barm_hipps_aa34001`, while `schema --event entity.revised` does not document any `unset`/`delete_keys` mechanism.
- **What v1.4 needs:** An explicit `--unset-keys` (or documented null-tombstone semantics) on `entity.revised`.

### P2-1: CLI flag & subcommand inconsistencies
- **Command:** `python3 sot.py --root experiments/white-rose-ccs/store validate --strict --role pipeline_transport`
- **Output:** `exit=2`, `sot.py: error: unrecognized arguments: --role pipeline_transport` (whereas `discover`, `read`, `delta`, `context-pack`, `lease`, `propose` all accept `--role`).
- **Commands:** `sot.py ... leases --role pipeline_transport` and `sot.py ... issues --role pipeline_transport` both exit `rc=2` (`invalid choice`). Listing issues requires parsing `discover` or `delta`; `lease` is singular with `--list`.

### P2-2: `entity.revised` requires non-empty `--data` even for provenance-only migrations
- **Observed:** When migrating `station.*`, `stream.*`, and `decision.*` where no values changed, `schema --event entity.revised` requires `data`, forcing a redundant no-op key (e.g. `--data '{"stream_no":"3"}'`) just to attach `--field-provenance`.
- **What v1.4 needs:** Allow `--data '{}'` (or omit `--data`) when `--field-provenance` is supplied.

### Positive v1.4 Verifications
- **Concurrency:** Subject-level CAS (`--expected-subject-version`) + advisory leases (`--respect-leases`) handled 4 concurrent agents writing 56 interleaved events (`evt-0067`–`evt-0122`) with **zero write conflicts** and **zero lost updates**.
- **`context-pack` provenance preservation:** `context-pack equipment.barm_pumps_pu33001 --budget 800` (660 tokens) replaced silent pruning with compact `provenance_tags` (`[sourced]` / `[derived]`) plus explicit `truncated_fields`; `--budget 4000` (2,418 tokens) returned all 16 full `field_provenance` records.
