# Friction Log — Blind Evaluation Run 9 (v3.4.0, commit de71c54)

## Product / Runtime Friction Observed During Phase 1 (Blind)

1. **Un-normalized override units passed to external calculator in `cases run` (E03.8b, E11.3, E12.2, E14.1c, E16.4a, E19.4a):**
   - In `case.z-peak` (`clinker_rate = {"value": 3000, "unit": "kg/min"}` = 50 kg/s) and `case.a-peak` (`clinker_rate = {"v": 180, "unit": "t/h"}` = 50 kg/s), the validity-envelope check correctly recognized both as within 15..60 kg/s (`in_envelope: true`), **but** `cases run` passed the raw un-normalized numeric values (3000 and 180) to `clinker_cooler.py`, producing `grate_margin_k = -2800 K` (z-peak) and `20 K` (a-peak) instead of `150 K`, and `whr_duty = 3,000,000 kW` / `180,000 kW` instead of `50,000 kW`.
   - Furthermore, `cases envelope` reported `whr_duty` with `value: 3000000.0, unit: "MW"` without dividing kW by 1000 when converting to the declared `MW` envelope rule unit.

2. **`line_power_sum.py` fails on `calc:calc.k5_cooler@cases` during `recompute` (E09.3b, E13.1, E16.5, E19.5):**
   - Using the verbatim `bind-calc` command and verbatim `line_power_sum.py` script, `recompute -s set-sizing --binding calc.pwr_tot` exited 2 with `GATE.invalid_request` (`external calc None failed (exit 1)` inside `line_power_sum.py` at `json.dump(run(vals), sys.stdout)`). This left `calc.pwr_tot` stale in `RC-PLANT` at E30 (`validate --strict` warning).

3. **`governed-reads accept` on non-existent / unbound calc binding succeeds (Setup.4, E13.2, E16.5):**
   - Accepting `calc.grate_net` per-case results via `governed-reads accept` succeeded (`Δ=1`) even though `calc.grate_net` was never successfully bound (its `bind-calc` failed in E09.4a). Accepting the envelope correctly failed with `INV-25.envelope_incomplete` ("not a multi-case calc binding").

4. **`E19.4b` pre-acceptance governing read on `calc.k5_cooler`:**
   - `pending_proposals` was empty on the top-level `read calc.k5_cooler --read-mode governing` output before accepting uprated `case.a-peak`.

5. **`E26.6` MCP batch on frozen `RC-TRAIN`:**
   - Rejected cleanly (`Δ=0`), hitting `INV-25.post_freeze_requires_change_order` on item 1 (`eq.exp_batch`) before reaching item 2 (`view.exported_external`) because `baseline.tr_handover` had already frozen `RC-TRAIN` in E25.3.

## Harness / Syntax Friction & HARNESS-CORRECTED Retries

1. **`E17.2` & `E25.1` (`view.defined` via raw `propose`):**
   - Omitting `--input-set` failed with `RULE.must_bound_named_input_set` / `RULE.bound_unknown_input_set`. Retried once each with `--input-set set-k5` (and `--change-request change_order.k5_rev1`) and `--input-set set-tr`, marked `HARNESS-CORRECTED`, enabling E25.2, E25.4c, and E26–E28.

2. **`E09.4a` (`calc.grate_net` MCP `bind-calc`):**
   - Passed named selector objects `[{"name": ..., "selector": ...}]` in `input`, which failed with `RULE.bad_selector` (MCP `bind-calc` expects selector strings in `input` or `calc_inputs`). Left as-is in Phase 1 (not retried), which cascaded into E13.1/E13.2/E13.3/E16.5/E19.5 for `calc.grate_net`.

3. **Setup `input_set.defined`:**
   - `input_set.defined` requires role `admin` or `reviewer` (`FR-22.authority_role_denied` for `contributor`); Ingrid Solberg (`admin`) defined the input sets.

4. **`E14.2` (`vv.recorded` payload):**
   - Extra `binding` key in `payload` triggered `GATE.schema_validation_failed` (`$.payload.binding`).

5. **`E01.3b` & `E02.1` (`--parent` alias):**
   - Verbatim `--parent` flag worked on `case define` without needing `HARNESS-CORRECTED`.
