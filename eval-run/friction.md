# Blind Evaluation Run 5 — Friction & Observed Anomalies (Phase 1, Pre-Key)

Recorded strictly during Phase 1 blind execution before opening the evaluation key.

## 1. [SUSPECTED STRUCTURAL BUG] `cases run` re-executes fresh cases on `membership_hash` change, invalidating prior acceptances
- **Observed in:** E11.3 → E11.5b, E12.8b, E14.1c → E14.8c, E16.4a → E16.4b, E19.4a → E19.4c.
- **What happened:** When `case.b-summer` was activated into dynamic case set `cset.geoth` (E11.1b), `cset.geoth`'s `membership_hash` changed. Running `cases run calc.orc_unit` (E11.3) re-executed **all 5** cases (`executed: ['case.a-winter', 'case.b-summer', 'case.m-summer', 'case.nominal', 'case.z-winter'], skipped_fresh: []`) instead of only executing `case.b-summer` and skipping the 4 unchanged cases.
- **Cascading impact:** Because E11.3 emitted fresh per-case run records (`evt-0074`) for the 4 previously-accepted cases, their E08 acceptances no longer matched the latest run event. Accepting `[ENV-2]` in E11.5b (and subsequently `[ENV-3]` in E12.8b, `[ENV-A4]` in E14.8c, `[ENV-A5]` in E16.4b, and `[ENV-A6]` in E19.4c) was rejected with `INV-25.envelope_incomplete` citing `['case.a-winter', 'case.nominal', 'case.z-winter']` (or remaining previously-accepted cases) as having no accepted per-case result.
- **Contrast:** In E12.4, when `membership_hash` did **not** change (only `case.m-summer`'s override changed), `cases run calc.orc_unit` correctly ran only `['case.m-summer']` and skipped the other 4 cases.

## 2. [FRICTION / BUILT-IN UNITS] `kg/min` is not a built-in mass-flow unit
- **Observed in:** Initial E01.1 probe (`case.z-winter`, `{"value": 4800, "unit": "kg/min"}`).
- **What happened:** `kg/s` and `t/h` are built-in, but `kg/min` was rejected with `INV-25.incompatible_override_units: unknown unit 'kg/min'`.
- **Workaround used in Setup:** Registered `kg/min` via `sot.py define-unit kg/min --dimension mass_flow --scale 0.016666666666666666 --si-unit kg/s` in `RS-LIB`, `RS-PLANT`, `RS-TRAIN`, and `RS-TRAIN-INIT`.

## 3. [FRICTION / MCP PARITY] MCP `bind-calc` schema omits `case_set`, `envelope_rules`, and `read_mode`
- **Observed in:** E03.5, E09.4.
- **What happened:** The MCP `bind-calc` tool's inputSchema does not declare `case_set`, `envelope_rules`, or `read_mode` parameters, whereas CLI `bind-calc` supports `--case-set`, `--envelope-rules`, and `--read-mode`. Multi-case MCP bindings in E03.5 and E09.4 had to be submitted via MCP `propose` with `type: "calc.bound"`.

## 4. [FRICTION / VALIDATE STRICT] `RS-GATE` retains 1 `INV-14.provisional` warning
- **Observed in:** E30.3 (`validate --strict --json` on `RS-GATE`).
- **What happened:** `RS-GATE` has 0 errors and 0 evidence warnings, but `validate --strict` exits 1 due to `[INV-14.provisional] 1 provisional item(s) from 1 root(s)` from `review.gate_pfd`'s recorded assumption (`ambient_air_temp = 25 C`), which Setup 5 required and no scenario event dispositioned.

## 5. [FRICTION / ERGONOMICS] External calculator stdin/stdout contracts differ across `recompute`, `cases run`, and `rule` envelope calculators
- `recompute` passes `selected_inputs` and runs `<project_store>/calcs/<tool>.py`.
- `cases run` passes `inputs` + `case_id` and runs `<library_store>/calcs/<calc_id_suffix>.py`.
- `rule` envelope calculators receive `cases` + `field` and expect `{"value": {"v": ..., "unit": ...}}` on stdout.
- None of these three stdin/stdout schemas are explicitly documented together in `docs/v3/slice1-runbook.md`.
