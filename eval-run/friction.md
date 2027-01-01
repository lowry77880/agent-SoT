# Blind Run Friction & Findings (Phase A)

Observed purely through the public CLI, MCP server, and docs (`spec.md §3.13`, `slice1-runbook.md §13`, `schemas/event.schema.json`) before opening the evaluation key.

1. **Bug — E10.5 `fact.accepted` provenance check blames wrong calculation (`INV-24.unadopted_calculator` on `calc.est_odor` instead of `INV-24.outside_validity_envelope` on `calc.est_above`):**
   - Accepting `[T-ABOVE]` (`eq.estuary_train.peak_dry_rate`, derived from `calc.est_above`, which is out-of-envelope at `72.25 m3/h > 72 m3/h`) was rejected with `INV-24.unadopted_calculator` citing `calc.est_odor` (`calculator:odor_load@0.3.0`, referenced by a different field `odor_index` on `eq.estuary_train`).
   - This indicates `fact.accepted` checks all calculation references on the entity rather than scoping strictly to the target field/proposal event being accepted.

2. **Bug / Structural Friction — `validate --strict` fails (exit 1) on `BR-NORTHBANK`, `BR-NORTHBANK-delivered`, `BR-NORTHBANK-replay`, `BR-NORTHBANK-delivered-replay`, `BR-SOUTHMEAD`, and `BR-ESTUARY`:**
   - Every calculation binding that declared `--input id:<entity>` (required by `INV-24.missing_input_selectors`) became `STALE — recorded input hash != current` as soon as any subsequent field (including the calculation's own output value) was proposed on that same entity (`eq.northbank_train`, `eq.southmead_train`, `eq.estuary_train`).
   - In `BR-NORTHBANK`, proposing `NC-DRY` and `NC-STOCK` on `eq.northbank_train` staled `calc.north_dry_c` and cascaded `STALE via upstream calc(s)` to `calc.north_dose_c` and `calc.north_stock_c`, causing `validate --strict` to exit 1 with 6 staleness warnings even on the freshly frozen `BR-NORTHBANK-delivered` store and its offline replay.
   - Additionally, `field_provenance` using `kind: derived` (per `schemas/event.schema.json`) emitted `[info:legacy-provenance]` inside the `warnings` array.
   - `BR-METHODS` (pre-delete) and `BR-MILLRACE` exited `0` under `validate --strict`.

3. **Friction — `sot.py read baseline.northbank_delivery` returns `RULE.unknown_target`:**
   - Baselines are not readable via `sot.py read baseline.<id>`; they require `sot.py baseline list` (which omits `signatures` and `qualification_evidence`) and `sot.py calc-qual show` (which surfaces `handover_evidence`).

4. **Friction — `sot.py init` has no `--store-id` separate from `--name`:**
   - Both `manifest.store_id` and `manifest.name` are set from `--name`, while `--title` sets the display title.

5. **Friction — `v3.2.0` legacy store setup for `BR-MILLRACE`:**
   - Release `v3.2.0` rejected `sot.py approve calc.mill_backwash` (`RULE.unknown_subject_approval`) and `propose --type approval.recorded --subject calc.mill_backwash` (`FR-08.approval_target_must_exist`) because v3.2.0 predated the unified subject registry. `[OLD-APP]` had to be recorded via `approve eq.millrace_train --scope calc.mill_backwash`.

6. **Friction — `sot.py schema --event vv.recorded` is underspecified:**
   - Returns `{"type": "object"}` without listing allowed keys (`method`, `result`), so passing `status: pass` triggered a gate rejection.
