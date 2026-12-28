# White Rose CCS — Cycle 2 Report (`process_capture`)

- **Role / Actor:** `process_capture` / `process_capture.agent`
- **Store:** `experiments/white-rose-ccs/store` (Agent-SoT v1.4.0)
- **Rounds completed:** 3 work rounds with `delta` polling between every round (starting from `evt-0066`, observing concurrent writes from `hse_controls`, `pipeline_transport`, and `offshore_storage` through `evt-0087`).
- **Validation:** `sot.py validate` passed with `0 errors, 0 warnings` (87 events, 46 entities, hash chain intact).

---

## 1. Events Committed (`process_capture`)

| Event ID | Type | Subject | Version | Summary of Changes |
|---|---|---|---|---|
| `evt-0067` | `entity.revised` | `station.drax` | v1 -> v2 | Migrated to v1.4 `field_provenance`; added sourced K22/K23/K31 capture interface facts (`pid_drawing`, `net_export_power_mw: 300`, `gpu_export_max_pressure_barg: 135`) and assumed `gpu_export_cooler_approach_c: 5.0`. |
| `evt-0068` | `entity.revised` | `stream.s01_drax_out` | v1 -> v2 | Migrated all Stream 1 fields to v1.4 `field_provenance`; added sourced GPU confirmed purity (`99.9 mol%`), impurities (`h2o_max_ppmv: 50`, `o2_max_ppmv: 10`), expected Kellingley flow (`269,380 kg/h`), turndown flow (`94,752 kg/h`); added derived `volumetric_flow_m3h: 355.5` and `design_margin_over_kellingley_pct: 13.36`; added assumed `delivery_temp_control_band_c: 2.0`. |
| `evt-0071` | `entity.revised` | `equipment.opp_lox_storage` | v2 -> v3 | Migrated to v1.4 `field_provenance` and stripped legacy `_provenance`; added K24 Table 2.13/2.14 LOX vessel `7132`, evaporator `7116` (`99,000 kg/h`), pump `P7165`, and K23 Table 2.13 `asu_go2_total_kgh: 270,000`; added assumed `backup_lox_usable_fill_pct: 90` and `backup_pump_p7165_design_flow_kgh: 99000`; added derived `backup_lox_usable_mass_after_t: 308.1` and `backup_lox_hold_time_full_load_h: 1.14`. |
| `evt-0072` | `entity.revised` | `decision.d01_lox_reduction` | v1 -> v2 | Migrated all fields to v1.4 `field_provenance` (`K05 p.9-10`, `K12 p.22`, `K24 p.21`) and stripped legacy `_provenance`. |
| `evt-0073` | `entity.revised` | `decision.d11_co2_delivery_temp` | v1 -> v2 | Migrated all fields to v1.4 `field_provenance` (`K05 p.22-23`, `K23 p.22`), added concise summary, and stripped legacy `_provenance`. |
| `evt-0083` | `entity.revised` | `station.drax` | v2 -> v3 | Stripped legacy `_provenance` and added explicit `kp_km_status: "omitted_pending_kkd_citation"` (preserving omission of X-class demo KP=0). |
| `evt-0084` | `entity.revised` | `stream.s01_drax_out` | v2 -> v3 | Stripped legacy `_provenance` and normalized `competing[]` entries to `{value, source}` objects to match `hse_controls` convention. |
| `evt-0087` | `issue.raised` | `issue.wr33_wr99_drax_export_basis_and_permit_purity` | open | Raised cross-role warning on capture-to-transport/HSE interface (WR-33 & WR-99). |

---

## 2. Assumptions & Derivations Added

### Assumed (`kind: "assumed"`)
1. `station.drax.gpu_export_cooler_approach_c = 5.0` — Typical cooling-water approach for GPU CO2 export cooler `A-2109` to hold the 20 °C D-11 target (`K24 Table 2.11 p.18` marks `A-2109` as `RESERVED LIST`; linked to `decision.d11_co2_delivery_temp`).
2. `station.drax.kp_km_status = "omitted_pending_kkd_citation"` — Explicitly records omission of local dashboard `KP=0` (flagged X-class demo content).
3. `stream.s01_drax_out.delivery_temp_control_band_c = 2.0` — Assumed ±2.0 °C control deadband around 20 °C D-11 delivery target (`A-2109` is `RESERVED LIST` in `K24 p.18`).
4. `equipment.opp_lox_storage.backup_lox_usable_fill_pct = 90` — Standard 90% usable liquid fill / 10% ullage for cryogenic vacuum-insulated vessel `7132` (`K24 p.21` gives 300 m³ geometric volume only).
5. `equipment.opp_lox_storage.backup_pump_p7165_design_flow_kgh = 99000` — Matched to downstream steam-heated LOX back-up evaporator `7116` rated capacity (`99,000 kg/h`, `K24 p.21`), since `K24 Table 2.13 p.20` lists `P7165` flow as `tbc`.

### Derived (`kind: "derived"`)
1. `stream.s01_drax_out.volumetric_flow_m3h = 355.5` — `305,374 kg/h / 859 kg/m³ = 355.50 m³/h` (`K23 p.22 Table 2.14 Stream 1`).
2. `stream.s01_drax_out.design_margin_over_kellingley_pct = 13.36` — `(305,374 - 269,380) / 269,380 * 100 = 13.36%` (`K23 p.22 Note 1` & `K23 p.19 Table 2.11 Stream 21-D`).
3. `equipment.opp_lox_storage.backup_lox_usable_mass_after_t = 308.1` — `1 x 300 m³ * 0.90 * 1.141 t/m³ = 308.1 t` (explains why D-01 drops OPP well below the 2,000 t COMAH upper-tier oxygen threshold while staying above the 200 t lower-tier threshold).
4. `equipment.opp_lox_storage.backup_lox_hold_time_full_load_h = 1.14` — `308.1 t / 270 t/h = 1.14 h` at 100% boiler GO2 demand (~2.28 h at 50% ramp target; `K23 p.21 Table 2.13 Stream GO 295`).

---

## 3. Cross-Role Coordination & Issues

- **Raised `issue.wr33_wr99_drax_export_basis_and_permit_purity` (`evt-0087`, severity `warning`):** Affects `stream.s01_drax_out`, `requirement.co2_entry_purity`, `pipeline_section.drax_camb`. Flags that `EP-Info p.51` permit answers state `95 mol%` typical CO2 export purity (below the `>= 96 mol%` regulatory requirement in `requirement.co2_entry_purity` / `K02` / `K23 Table 2.14 Note 2`), whereas OPP FEED confirmed `99.9 mol%` (`K23 p.19`) and T&S H&MB uses `99.7 mol%` (`K23 p.22`), alongside five export flow figures (`269.4`–`306 t/h`, WR-33).
- **Verified alignment with `hse_controls` (`conflict.wr54_comah_tier` v3, `evt-0070`):** Confirmed our `equipment.opp_lox_storage` v3 (`1 x 300 m³`, lower-tier conditional on D-01, reversion on blanked tie-ins) matches HSE's WR-54 update with no conflict.
- **Monitored `pipeline_transport` (`evt-0076`–`evt-0082`) and `offshore_storage` (`evt-0085`–`evt-0086`):** Checked `pipeline_section.drax_camb` v2 (135 barg MAOP, 0–25 °C design temp, PD 8010-1) against `stream.s01_drax_out` (104.7 barg, 20 °C, max 135 barg GPU discharge) — interface consistent.
- **Open issues WR-27 & WR-28:** Observed `hse_controls` sharpening WR-27 (`conflict.wr27_offshore_venting` v2) and raising `issue.wr79_wr81_hipps_d19_discrepancy`. Left WR-28 to `pipeline_transport` lead.

---

## 4. Friction Findings (Agent-SoT v1.4.0)

### P1 — Unenforced schema on `field_provenance.sources[]` and `field_provenance.competing[]` causes multi-agent format drift
- **Observed in live concurrent run:**
  - `process_capture` and `hse_controls` wrote `sources: ["K23 p.22 (Table 2.14, Stream 1)"]` (strings).
  - `pipeline_transport` wrote `sources: [{"document": "K29", "page": 23, "ref": "Section 4.3.6, Table 4.11"}]` (objects).
  - Similarly, `process_capture` initially wrote `competing: ["306 t/h (K02 p.18)"]` while `hse_controls` wrote `competing: [{"value": "...", "source": "..."}]`.
- **Command:** `sot.py propose --field-provenance ...` accepted both shapes with exit 0 and `sot.py validate` reported `0 errors, 0 warnings`.
- **Impact:** Downstream tools, renderers, and agents cannot reliably parse `sources[]` or `competing[]` across multi-agent stores.
- **Fix needed:** Enforce one canonical schema for `sources[]` (e.g. `{document, page?, ref?}` or normalized string) and `competing[]` (`{value, source, note?}`) in `propose`/`validate` and expose it in `sot.py schema --op propose`.

### P1 — `delta` omits who made changes, which event IDs changed them, and what `data` fields changed
- **Command:** `python3 sot.py --root experiments/white-rose-ccs/store delta --since evt-0068 --role process_capture`
- **Output:** `changed_entities` returned `{id, version, status, field_provenance}` — omitting `role`, `actor`, `event_id`, `rationale`, and the changed `data` keys/values.
- **Impact:** An agent polling `delta` cannot tell which teammate edited an entity or what values actually changed without running a separate `sot.py read` on every single entity in `changed_entities`.
- **Fix needed:** Include `last_event_id`, `role`, `actor`, `rationale`, and `changed_fields` (or a compact data diff) in each `delta.changed_entities` entry.

### P1 — `context-pack` silently truncates `subject_record.data` to 12 keys with no truncation indicator
- **Command:** `python3 sot.py --root experiments/white-rose-ccs/store context-pack stream.s01_drax_out --role process_capture --json`
- **Output:** Total payload was 3,937 bytes (~985 tokens, well under `budget_tokens: 2000`), `provenance_tags` listed all 15 fields, yet `subject_record.data` silently omitted the last 3 alphabetical keys (`temp_c`, `turndown_min_mass_flow_kgh`, `volumetric_flow_m3h`) with no `truncated: true` or `omitted_keys` field.
- **Impact:** Agents relying on `context-pack` can miss critical engineering parameters (like temperature!) without realizing they were dropped.
- **Fix needed:** Never drop keys from `subject_record.data` when under token budget; when truncating, emit explicit `truncated_fields` metadata.

### P1 — Deleting a `data` key via `null` leaves an orphan `field_provenance` entry
- **Command:** `sot.py propose --type entity.revised --subject station.drax ... --data '{"kp_km": null, ...}' --field-provenance '{"kp_km": {"kind": "assumed", ...}}'`
- **Output:** `station.drax` v2 removed `kp_km` from `data` (merge-patch null deletion), but kept `field_provenance.kp_km` as an orphan key (still present in v3).
- **Impact:** Creates provenance/data drift and gives agents no obvious way to record "intentionally omitted / unknown" vs deleting a key.
- **Fix needed:** Auto-prune `field_provenance[k]` when `data[k]` is deleted via `null` (or allow `field_provenance[k]: null` to delete it), and validate against orphan `field_provenance` keys.

### P2 — CLI flag inconsistency across subcommands
- `sot.py schema --role process_capture` exits 2 (`unrecognized arguments: --role process_capture`), even though agents are instructed to always pass `--role`.
- `sot.py read <subject>` and `sot.py context-pack <subject>` take a positional subject, whereas `sot.py lease --subject <subject>` exits 2 on a positional subject (`unrecognized arguments: station.drax`).
- Brief mentions `issues` and `leases` commands, whereas CLI uses `lease --list` and `discover` / `propose --type issue.raised`.

### P2 — `store/schemas/entity.schema.json` and `event.schema.json` do not yet document `field_provenance`
- Inspecting the store's own `schemas/*.json` shows the v1.3 schema without `field_provenance` (and with generic role enums `admin|contributor|reviewer|observer|system`), forcing agents to infer the `field_provenance` structure from `propose --help` or trial `--dry-run`.
