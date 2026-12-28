# White Rose CCS — Cycle 2 Role Report: `hse_controls`

- **Role:** `hse_controls` (`actor: hse_controls.agent`, permissions: `discover, read, propose, view, verify`)
- **Agent-SoT version:** v1.4.0
- **Store:** `experiments/white-rose-ccs/store` (worktree `/workspace/white-rose-c2`, branch `testbed/white-rose-ccs`)
- **Rounds completed:** 3 work rounds with 5 `delta` polls (`evt-0066` -> `evt-0068` -> `evt-0073` -> `evt-0082` -> `evt-0101` -> `evt-0113` -> `evt-0114`)
- **Final store check:** `python3 sot.py --root experiments/white-rose-ccs/store validate` -> `114 events, 47 entities, 1 input sets, 0 bindings, 1 views, 6 open / 1 resolved issues — 0 errors, 0 warnings; hash chain: intact`

---

## 1. Events Committed (15 events)

| Event ID | Type | Subject | Summary |
|---|---|---|---|
| `evt-0069` | `entity.revised` | `equipment.barm_hipps_aa34001` (v3) | Migrated to v1.4 `field_provenance` (14 fields); added derived MIP (`258.5 barg`), assumed post-D-19 trip setpoint (`242 barg`), `SIL 3`, `2.0 s` closure time, sourced pre-D-19 P&ID 5.19 setpoint (`200 barg`), and conflicted WR-81 architecture basis. |
| `evt-0070` | `entity.revised` | `conflict.wr54_comah_tier` (v3) | Migrated to v1.4 `field_provenance` (4 fields); documented D-01 COMAH reversion trigger (blanked LOX tie-ins) and K11 p.11–12 COMAH 2015 vs 1999 citation discrepancy (WR-66). |
| `evt-0074` | `entity.revised` | `conflict.wr27_offshore_venting` (v2) | Sharpened open WR-27 conflict with v1.4 `field_provenance` (`conflicted` + `competing[]`), exact competing options/sources (K37 p.40 ~15 d, K03 p.32 separate systems, K34 p.95 23.6 d), D-19 inventory impact (K33 p.68 88.35 km / ~22,220 m3), assumed `-78.5 C` sublimation hazard floor vs LTCS `-46 C`, and explicit settling evidence criteria. |
| `evt-0075` | `issue.raised` | `issue.wr79_wr81_hipps_d19_discrepancy` | Raised `warning` issue for WR-79 (P&ID 5.19 HIPPS setpoint still 200 barg post-D-19 with no closure-time margin) and WR-81 (K12 p.176 mechanical vs K29 p.36 / K02 p.45 instrumented SIS). |
| `evt-0088` | `entity.revised` | `requirement.assumed_provenance_policy` (v2) | Updated owner-layer provenance policy from v1.3 `_provenance` workaround to v1.4 first-class `field_provenance`. |
| `evt-0089` | `entity.revised` | `requirement.co2_entry_purity` (v2) | Migrated regulatory floor (`>= 96 mol%`, K23 Table 2.14 Note 2) to v1.4 `field_provenance`; recorded WR-99 permit-answer context (EP-Info p.51 95% typical). |
| `evt-0090` | `status.changed` | `requirement.co2_entry_purity` | Promoted to `Verified` using `verify` permission. |
| `evt-0091` | `entity.revised` | `requirement.onshore_maop` (v2) | Migrated regulatory floor (`<= 135 barg`, PD 8010-1 / K29 Table 4.12 / PL-ExA p.75, `decision_ref: decision.wr17_maop_resolution`) to v1.4 `field_provenance`. |
| `evt-0092` | `status.changed` | `requirement.onshore_maop` | Promoted to `Verified`. |
| `evt-0093` | `entity.revised` | `requirement.ts_design_flow` (v2) | Migrated policy floor (`== 305,374 kg/h`, K02 p.22 / K23 Table 2.14 Note 1) to v1.4 `field_provenance`. |
| `evt-0094` | `status.changed` | `requirement.ts_design_flow` | Promoted to `Verified`. |
| `evt-0095` | `entity.revised` | `requirement.offshore_pressure_regime` (v2) | Migrated policy floor (`== 235 barg`, D-19 K05 p.30, `decision_ref: decision.d19_235barg_uprating`) to v1.4 `field_provenance`; linked WR-80/WR-93 integrity follow-up. |
| `evt-0096` | `status.changed` | `requirement.offshore_pressure_regime` | Promoted to `Verified`. |
| `evt-0107` | `entity.revised` | `equipment.barm_hipps_aa34001` (v4) | Stripped legacy v1.3 `_provenance` key via `{"_provenance": null}` after migrating to v1.4 `field_provenance`. |
| `evt-0114` | `issue.raised` | `issue.hse_endurance_bhp_caprock_protection` | Raised cross-role `warning` issue after reviewing `offshore_storage`'s assumed `reservoir_max_allowable_bhp_barg = 240 barg` on `station.plat@v3` against D-19 235 barg surface design pressure + ~1,300 m dense-phase CO2 hydrostatic head (>330 barg static BHP). |

---

## 2. Assumptions & Derivations Added

### Assumed (`kind: "assumed"`)
1. `equipment.barm_hipps_aa34001.assumed_hipps_trip_setpoint_barg = 242` (`evt-0069`): ~3% above 235 barg D-19 MAOP to avoid nuisance trips while retaining 16.5 barg margin below 258.5 barg MIP for valve closure dynamics (KKD omits post-D-19 setpoint per WR-79).
2. `equipment.barm_hipps_aa34001.assumed_target_sil = "SIL 3"` (`evt-0069`): Standard IEC 61511 integrity target for high-pressure dense-phase CO2 pipeline HIPPS substituting for full-flow relief (not published in K01–K45).
3. `equipment.barm_hipps_aa34001.assumed_max_valve_closure_time_s = 2.0` (`evt-0069`): Typical fast-acting 2oo3 HIPPS closure time to arrest surge before 258.5 barg MIP (K31 p.34 omits valve-closing-time margin per WR-79).
4. `conflict.wr27_offshore_venting.assumed_blowdown_min_temp_risk_c = -78.5` (`evt-0074`): Atmospheric CO2 sublimation point used as lower-bound adiabatic blowdown hazard screening temperature against LTCS `-46 C` rating (K24 p.23).

### Derived (`kind: "derived"`)
1. `equipment.barm_hipps_aa34001.derived_mip_barg = 258.5` (`evt-0069`): `1.10 * 235 barg` (PD 8010-2 10% incidental overpressure allowance), verified below 2500# flange rating (`281.5 barg`, K24 p.23).
2. `conflict.wr54_comah_tier.reversion_trigger` (`evt-0070`): Derived from D-01 (K05 p.9–10) and K12 p.27/43.
3. `conflict.wr27_offshore_venting.d19_safety_impact` & `settling_evidence_required` (`evt-0074`): Derived from K05 p.30 (D-19), K33 p.68 (88.35 km / ~22,220 m3), K24 p.23 (-46 C LTCS), and K37/K03/K34.

---

## 3. Cross-Role Safety Review & Issues Touched

### WR-27 (Co-lead with `offshore_storage`)
- **Status:** Remains **open** (sources K37 p.40, K03 p.32, K34 p.95 genuinely conflict with no K05 decision).
- **Action:** Sharpened `conflict.wr27_offshore_venting` (`evt-0074`) with exact competing options, D-19 inventory/thermal risk, and three concrete settling deliverables (post-D-19 QRA/dispersion, transient blowdown thermal/dry-ice model vs -46 C LTCS, formal K05-equivalent decision). Coordinated cleanly with `offshore_storage`'s `station.plat@v3` (`evt-0102`), which preserved `offshore_venting_philosophy: "conflicted"` and `blowdown_days` as conflicted.

### Issues Raised
- `issue.wr79_wr81_hipps_d19_discrepancy` (`evt-0075`): Barmston HIPPS P&ID 5.19 200 barg setpoint vs D-19 235 barg MAOP (WR-79) and mechanical vs instrumented SIS conflict (WR-81).
- `issue.hse_endurance_bhp_caprock_protection` (`evt-0114`): Flagged safety conflict between `offshore_storage`'s assumed `reservoir_max_allowable_bhp_barg = 240 barg` (1,300 m TVDSS, no downhole choking) and D-19's 235 barg surface design pressure + ~100–115 bar dense-phase CO2 hydrostatic head (>330 barg static BHP), noting platform HIPPS `10-AA34002-A/B-D200` is marked future in K24 p.23.

### Safety Review of Other Roles' Assumptions (via `delta`)
- **`process_capture`** (`station.drax@v3`, `stream.s01_drax_out@v3`, `equipment.opp_lox_storage@v3`):
  - `delivery_temp_control_band_c = +/-2.0 C` around 20 C -> 18–22 C, safely within onshore pipeline design range (0–25 C, K29 Table 4.12). No conflict.
  - `backup_lox_usable_fill_pct = 90%` of 300 m3 (~270 m3 / ~308 t LOX) -> consistent with D-01 lower-tier COMAH (<2,000 t upper-tier oxygen threshold). No conflict.
  - Noted `process_capture` opened `issue.wr33_wr99_drax_export_basis_and_permit_purity` touching our verified `requirement.co2_entry_purity` floor (`>= 96 mol%`).
- **`pipeline_transport`** (`pipeline_section.*@v2/v3`, `equipment.barm_pumps_pu33001@v3`, `station.*@v2`):
  - `roughness_mm = 0.045` (commercial steel) -> standard hydraulic assumption, no safety conflict.
  - Noted `pipeline_transport` opened `issue.wr80_offshore_hydrotest_d19_gap` (293.75 barg D-19 hydrotest exceeding 2500# 281.5 barg flange rating at Barmston boundary valves) — aligns with our HIPPS/flange rating findings.
- **`offshore_storage`** (`station.plat@v3`, `equipment.endurance_wellheads@v3`, `equipment.endurance_filters_fil32003@v3`):
  - `reservoir_max_allowable_bhp_barg = 240 barg` -> **flagged via `issue.hse_endurance_bhp_caprock_protection` (`evt-0114`)**.
  - `nui_visit_interval_days = 90` -> acceptable for NUI provided IEC 61511 HIPPS/ESD proof-test intervals and remote diagnostics align.
  - `tubing_metallurgy = "13Cr / Super 13Cr CRA"` -> reasonable baseline; chloride SCC during annual aerated seawater/MEG wash should be verified in detailed design.

---

## 4. Friction Findings (Agent-SoT v1.4.0)

### P1 — High-impact workflow friction

1. **`delta` omits `role`/`actor` and field values on `changed_entities`, forcing N+1 `read` calls to review other agents' assumptions.**
   - *Command:* `python3 sot.py --root experiments/white-rose-ccs/store delta --since evt-0068 --role hse_controls`
   - *Observed:* `changed_entities[]` returned `{id, version, status, field_provenance}` — great that `field_provenance` is included, but neither the acting `role`/`actor`, the event `rationale`, nor the actual field `data` values (e.g., `reservoir_max_allowable_bhp_barg = 240`) are included. To perform a safety review of other roles' assumptions, `hse_controls` had to issue separate `sot.py read <id>` calls for every changed entity.
   - *Recommendation:* Add `last_role`, `last_actor`, `version_event`, and (optionally under `--include-assumed-values` or by default for `assumed`/`conflicted` fields) the field values to `delta`'s `changed_entities`.

2. **`view assumptions` does not surface v1.4 `field_provenance` (`kind: "assumed"`) across `@head`, and requires `-s <input_set>` even when `manifest.default_input_set` is set.**
   - *Commands & Outputs:*
     - `python3 sot.py --root experiments/white-rose-ccs/store view assumptions --format markdown` -> exit 2: `error: a named input set is required (--input-set)`
     - `python3 sot.py --root experiments/white-rose-ccs/store view assumptions -s @head --format markdown` -> exit 2: `error: unknown input set '@head'. Known: feed-baseline`
     - `python3 sot.py --root experiments/white-rose-ccs/store view assumptions -s feed-baseline --format markdown` -> exit 0, but listed **only 1 item** (`project.white_rose_ccs`) because `feed-baseline` only contains 1 member and the renderer ignores `field_provenance` `assumed` entries!
   - *Recommendation:* Make `view` default to `manifest.default_input_set` or accept `-s @head`, and upgrade the `assumptions` renderer to aggregate all `field_provenance` fields with `kind == "assumed"` (and `"conflicted"`) across active entities.

3. **`schema --op propose` omits the exact JSON schema for `field_provenance` entries, and v1.3-seeded stores keep stale `schemas/` files.**
   - *Command:* `python3 sot.py --root experiments/white-rose-ccs/store schema --op propose`
   - *Observed:* `field_provenance` is described only as a one-line string (`{field: {kind, sources, competing, rationale, decision_ref}}`) without specifying enum values for `kind` or item schemas for `sources` and `competing`. Meanwhile, `store/schemas/event.schema.json` and `entity.schema.json` had no `field_provenance` definition at all. Had to probe with `--dry-run` to verify the exact shape.
   - *Recommendation:* Embed full `field_provenance` JSON Schema in `schema --op propose` (and `schema --event entity.revised`), and provide a `migrate-schemas` or auto-upgrade check when opening an older store on v1.4.

### P2 — Minor CLI / ergonomic friction

4. **Inconsistent `--role` flag support across read-only commands.**
   - *Commands & Outputs:*
     - `python3 sot.py --root experiments/white-rose-ccs/store schema --role hse_controls` -> exit 2 (`unrecognized arguments: --role hse_controls`)
     - `python3 sot.py --root experiments/white-rose-ccs/store validate --role hse_controls` -> exit 2 (`unrecognized arguments: --role hse_controls`)
   - *Recommendation:* Accept `--role` uniformly on all subcommands (even as a no-op/audit tag on `schema` and `validate`) so role-scoped agents don't hit exit-2 surprises.

5. **CLI command discovery mismatch for `issues` vs `discover` and singular `lease`.**
   - *Commands:* `sot.py issues --role hse_controls` and `sot.py leases --role hse_controls` both exited 2. Issues are only inspectable via `discover`, `delta`, or `read issue.<id>` (no dedicated `issues` list/filter subcommand).
   - *Recommendation:* Add an `issues [--state open|resolved] [--affects <id>]` subcommand (or alias) so agents can query open issues by affected entity without parsing `discover`.

6. **Legacy key removal on `entity.revised` is undocumented.**
   - *Observed:* Revising `equipment.barm_hipps_aa34001` (`evt-0069`) left the legacy v1.3 `_provenance` key inside `data` because `entity.revised` performs an RFC 7396 shallow merge. Passing `{"_provenance": null}` (`evt-0107`) cleanly deleted the key, which works well once known, but is not mentioned in `schema --event entity.revised`.

### What Worked Well in v1.4
- **Compact `schema` summary:** 1,560 bytes (~390 tokens) vs ~61 KB in v1.3 — huge improvement for cold-start orientation.
- **`context-pack`:** `context-pack conflict.wr27_offshore_venting --role hse_controls` returned 3,549 bytes (~887 tokens) containing provenance tags, active leases on related `station.plat`, and open issues in one call.
- **Concurrency primitives:** `--expected-subject-version`, `--respect-leases`, `lease`, and `release` worked smoothly with zero collisions across 4 simultaneous agents writing 48 new events (`evt-0067` to `evt-0114`).
- **First-class `field_provenance`:** Clean separation of `sourced`, `derived`, `assumed`, and `conflicted` with `competing[]` and `decision_ref`.
