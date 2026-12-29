# White Rose CCS — Cycle 3 Journal (v1.8.0 Governance Testbed)

- **Date:** 2026-12-29 (America/Chicago)
- **Agent-SoT Version:** `v1.8.0` (merged `main` `32ecee4` into `testbed/white-rose-ccs`; full test suite 108/108 OK)
- **Store:** `experiments/white-rose-ccs/store/`
- **Execution Mode:** Lean sequential role passes (`process_capture` cold-start, `pipeline_transport`, `offshore_storage`, `hse_controls`, `lead_eng`) with distinct `--role` / `--actor` identities, focused on surfacing v1.8 governance friction and empirical evidence for the **v2 design**.
- **Role Briefs:** `cycle-03/{cold_start_process_capture,pipeline_transport,offshore_storage,hse_controls,lead_eng}.md`

---

## 1. Store Upgrade & Governance Activation Friction

Upgrading the Cycle 2 (`v1.5.0`, 122 events, 47 entities) store to `v1.8.0` governance exposed five immediate operational frictions:

1. **Schema enum drift blocks `validate --strict` (8 errors):** Before upgrading, `validate --strict` failed with 8 errors across all 7 `schemas/*.schema.json` files (missing `approval`, `baseline`, `change_request`, `issue`, `waiver` evidence kinds and 6 governance view renderers). `sot.py upgrade-schemas` fixed all 8 in one command, but `validate`'s error message did not hint to run `upgrade-schemas`.
2. **`require_field_provenance: "strict"` vs `"on_write"` on legacy stores:** Enabling `"strict"` produced **24 errors** on untouched Cycle 1/2 fields. Switching to `"on_write"` downgraded them to **24 warnings**, yet `validate --strict` **still exited 1** because `--strict` treats any warning as failure. Adding 5 domain structural keys (`site_code`, `streams`, `stream_no`, `site`, `qty`) to `provenance_exempt_keys` reduced this to **9 legacy warnings** (8 on `kpi.white_rose_feed`, 1 `wr28_engineering_note` on `equipment.barm_pumps_pu33001`).
3. **`manifest.entity_kinds` is advisory, not enforced:** Dry-run `propose --kind document` succeeded even before `"document"` was added to `manifest.entity_kinds`.
4. **Composable discipline baselines worked cleanly:** Registered 13 cited White Rose KKDs (`doc.k02`, `doc.k03`, `doc.k05`, `doc.k12`, `doc.k24`, `doc.k29`, `doc.k30`, `doc.k33`, `doc.k34`, `doc.k37`, `doc.k39`, `doc.k41`, `doc.pl_exa` at `FEED-Rev0`, `evt-0123..0135`) and froze `baseline.feed_onshore` (`evt-0136`) and `baseline.feed_offshore` (`evt-0137`) with `--change-control enforce`. Both remained simultaneously active in `active_change_control.active_baselines`.
5. **`document` kind is exempt from `require_field_provenance: "on_write"` by default:** Registering KKD documents worked without redundant `--field-provenance` on metadata keys.

---

## 2. Scenario Results (a–g)

| Scenario | Outcome | Key Events & Evidence |
|---|---|---|
| **(a) Cold-start orientation & governed write** | **PASS (with friction)** | Oriented in 3 commands / **28,104 bytes** (`discover` 18,964 B + `schema` 1,857 B + `context-pack station.drax` 7,283 B). **Neither `discover`, `schema`, nor `context-pack` surfaced `authority_policy`, `change_control`, or active baselines**, so first direct write to `station.drax` failed with `change_control_violation` (exit 2). Followed error hint to create `cr.drax_delivery_flow` (`evt-0138`), approved by `lead_eng` (`evt-0139..0140`), committed `station.drax@v4` (`evt-0141`, K02 p.22 `305,374 kg/h`), and closed (`evt-0142..0143`). |
| **(b) Stale-read write check** | **PASS** | `pipeline_section.camb_barm` advanced v3 → v4 under `cr.camb_barm_docref` (`evt-0144..0146`). A concurrent stale write passing `--expected-subject-version 3` was cleanly rejected with `subject_conflict` (exit 3, `expected_version: 3, actual_version: 4`). |
| **(c) Authority & Separation of Duties** | **PASS** | 4/4 unauthorized actions blocked (exit 2): (1) `offshore_storage` blocked from superseding HSE-protected `station.plat.reservoir_max_allowable_bhp_barg` (`authority_policy`); (2) `pipeline_transport` blocked from self-approving `cr.self_approve_test` (`authority_policy` + `separation_of_duties`); (3) `lead_eng` blocked from self-approving its own `cr.lead_sod_test` (pure `separation_of_duties`); (4) `pipeline_transport` blocked from granting a waiver (`authority_policy` + `floor_waiver_policy`). |
| **(d) Pipeline sizing waiver lifecycle** | **PASS** | Grounded in real White Rose geometry: `pipeline_section.drax_camb` crossing ID `289.8 mm` (K29 p.23 Table 4.11: `323.9 - 2*17.05`, base flow `305,374 kg/h` K02 p.22) and `pipeline_section.land_plat` post-D-19 wall thickening (K29 p.28 pre-D-19 `562.0 mm`, K05 p.30 D-19; illustrative testbed thresholds & post-D-19 `552.0 mm` clearly labeled). Exercised full state machine: `waiver.drax_camb_crossing_max` (`active -> closed`) and `waiver.land_plat_max_flow` (`active -> needs_reapproval` when max min-ID worsened `558.0 -> 564.0 mm` `-> ready_to_close` after corrective `cr.land_plat_x70_upsize` set `566.0 mm` `-> closed`). Also confirmed `floor_waiver_policy` blocks waiving `policy`-layer requirements unless `allow_floor_waivers: true`, and hit `field_provenance.kind` vs `origin` taxonomy confusion (`"calculated"` rejected as `kind`). |
| **(e) Overlapping CRs & partial-impl rejection** | **PASS (with friction)** | Created and approved two overlapping CRs on `pipeline_section.camb_barm.roughness_mm` (`cr.overlap_roughness_a`, `cr.overlap_roughness_b`, `evt-0170..0171, 0176..0177`): **no warning at create or approve time** (since `block_overlapping_crs: false` by default), surfaced only in `view changes` and `view suspect`. Approved `cr.barm_partial_reject` (`evt-0172..0173`), implemented 1 of 2 fields (`station.barm.ambient_design_min_c = -10`, `evt-0174`), then transitioned CR to `rejected` (`evt-0175`): **no warning on reject, no rollback**, orphaned value remained in `station.barm@v3`; caught in `view suspect` (`cr_partial_implementation_rejected`), **but emitted 0 warnings in `validate --strict`**. |
| **(f) Document revision → suspect → confirm** | **PASS (with friction)** | Revised `doc.k29` `FEED-Rev0 -> FEED-Rev1` (`evt-0178`). `view suspect` flagged **10 items** (3 `document_revision`, 2 `requirement_source_revision`, 1 `requirement_allocation`, 3 `overlapping_change_request`, 1 `cr_partial_implementation_rejected`) with copy-pasteable `confirm_cmd`. Cleared all 6 doc/req items via `confirm-suspect` (`evt-0179..0184`). **Upgrade gap:** 0 legacy Cycle 1/2 K29 fields (`od_mm`, `wt_min_mm`, `maop_barg`) were flagged because they cited free-text `"K29 p.24"` rather than `{"document":"doc.k29","revision":"FEED-Rev0"}`. |
| **(g) WR-27 venting & 240 vs >330 barg BHP** | **PASS** | Under v1.8 governance: `hse_controls` codified regulatory-floor `requirement.endurance_bhp_caprock_limit` (`<= 240 barg` pending K39/K41 fracture verification and platform HIPPS `10-AA34002-A/B-D200`, `evt-0192`), recorded a formal `conditional` approval hold on `conflict.wr27_offshore_venting` (`evt-0193`, requiring D-19 235 barg >24,000 te blowdown thermal/LTCS -46 °C and HS-21/HZ-10 CFD dispersion studies), and `offshore_storage` linked `conflict.wr27_offshore_venting@v4` to the registered KKD documents (`evt-0194`). |

---

## 3. v1.9 / v2 Territory Probes

- **Units (`barg` vs `bara`, `mm` vs `in`):** White Rose KKDs mix `140 bar` (K39/K41/K43) with `barg` in entity keys (`reservoir_initial_pressure_barg`), and sizing requirements compare bare floats (`>= 280.0`) with units encoded only in field names (`selected_crossing_id_mm`). There is zero dimensional safety or unit conversion.
- **Coexisting lifecycle stages (`designed` / `specified` / `purchased` / `as-built`):** Tracking pre-D-19 designed ID (`562.0 mm`), illustrative post-D-19 specified ID (`552.0 mm`), and corrective X70 ID (`566.0 mm`) on `pipeline_section.land_plat` forced either ad-hoc parallel keys (`id_mm_pre_d19` vs `selected_id_d19_mm`) or overwriting the prior stage.
- **Bi-temporal facts (`effective_at` vs `timestamp`):** Every Cycle 3 event carries only ingestion `timestamp` (`2026-12-29`). Historical 2015 FEED decisions (D-19, K29 Rev0) and future effective dates cannot be queried as-of real-world valid time.
- **Entity identity lifecycle (split / merge / renumber / cancel):** Splitting `pipeline_section.land_plat` (90 km K29 vs 88.35 km subsea-only K33) into subsea + riser, or tracking cancelled equipment (`03-EX33002`) / misprinted tags (`35-HCV-012` vs `D12`), has no first-class `entity.split` / `entity.renamed` / `entity.superseded` primitive.
- **Scale:** At 194 events / 75 entities (`309 KB` log), `validate --strict` and all `view` renderers run in <0.5 s; no empirical scale bottleneck appeared in Cycle 3.

---

## 4. Final Validation

`python3 sot.py --root experiments/white-rose-ccs/store validate --strict`:
- **194 events, 75 entities, 1 input sets, 0 bindings, 1 views, 7 open / 1 resolved issues — 0 errors, 9 warnings**
- **Hash chain:** intact; materialized state regenerated
- **Exit code:** `1` under `--strict` solely due to 9 untouched Cycle 1/2 legacy fields missing `field_provenance` under `require_field_provenance=on_write`.
