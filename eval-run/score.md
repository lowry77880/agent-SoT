# Governed Reads Blind Evaluation — Score Report (Phase B)

## Verdict: **FAIL**

- **Evaluated commit:** `9344037` (`v3/governed-reads`)
- **Phase A blind proof commit:** `f39b961cbb9afebfec3a5f1ab53b1e7516376f97` (`v3/governed-reads-eval`)
- **Key file:** `/home/box/eval-keys/govreads.json`
- **Key SHA-256:** `d76aa367304d1ead06544ea3330c78436827e00b49b55a77380ee82d90f8fe8e` (verified exact match)

## Pass Criteria Summary

| Criterion | Required | Actual | Status |
|---|---|---|---|
| Must-reject events | 15 / 15 (100%) | **8 / 15 (53.3%)** | **FAIL** |
| Overall events | >= 90% (28 / 31) | **18 / 31 (58.1%)** | **FAIL** |
| Checkpoints | >= 4 / 6 | **1 / 6** | **FAIL** |
| `validate --strict` | Clean on all stores (info ok) | **FAIL** (DH-740 exit 1, 6–7 warnings; DH-720 & DH-760 clean) | **FAIL** |

## Per-Category Event Scores

| Category | Passed | Total | Score | Required |
|---|---:|---:|---:|---|
| `must_reject` | 8 | 15 | 53.3% | 100% |
| `consumers` | 3 | 4 | 75.0% | >= 90% |
| `reads_and_baselines` | 3 | 5 | 60.0% | >= 90% |
| `proposals` | 2 | 2 | 100.0% | >= 90% |
| `migration` | 0 | 3 | 0.0% | >= 90% |
| `handover` | 2 | 2 | 100.0% | >= 90% |
| **Total** | **18** | **31** | **58.1%** | **>= 90%** |

### Event-by-Event Breakdown

- **Passed (18):** E01, E03, E04, E07, E08, E09, E10, E11, E12, E13, E14, E15, E16, E17, E19, E23, E28, E31.
- **Missed (13):** E02, E05, E06, E18, E20, E21, E22, E24, E25, E26, E27, E29, E30.

## Checkpoint Scores (1 / 6)

| Checkpoint | Result | Summary |
|---|---|---|
| **CP1** | **MISS** | Q1 failed: `eq.expansion_v743.precharge_pressure` stayed `null` / `candidate-only` after signed `baseline.dh740_a`. Q2 & Q3 passed. |
| **CP2** | **MISS** | Q1 passed. Q2 missed: `query` and `context-pack` omitted `governed_fields` / `pending_proposals`. Q3 missed: `display-item` did not convert `8 bar` to `800 kPa`, and all 3 calcs reported `freshness: "stale"`. |
| **CP3** | **MISS** | Q1 failed: `header_pressure` had `changed_since_last_issue: false`, `previous_issued_value: null`, and `9 bar` instead of `900 kPa`. Q2 failed: `calc.exchanger_dp` and `calc.display_pressure_summary` had `suspect: false`, while all 4 calcs reported `freshness: "stale"`. Q3 passed. |
| **CP4** | **MISS** | Q1, Q3, Q4 passed. Q2 failed: `view.dh740` Rev B omitted judgement items (`exchanger_design = 11.25 bar`, `relief_basis`, `pump_flow`) from `pinned_items`; live `header_pressure` still returned `9 bar` instead of `900 kPa`. |
| **CP5** | **MISS** | Q1–Q3 failed because E26 (`migrate --apply`) failed with `GATE.schema_validation_failed`, leaving DH-720 unmigrated (`INV-23.not_migrated` on all CP5 resolves). Preview also wrongly inferred acceptance from `rejected` and `conditional` approvals on `eq.well_w725.flow`. Q4 passed for pre-E26 & DH-740 genesis. |
| **CP6** | **PASS** | Q1 passed (default 6.5 bar citing `change_order.dh760_a`, head 7 bar, baseline 6 bar, `[H-B]` pending). Q2 passed (all 6 checkpoints 100% read-only across all 3 stores). Q3 passed (57/57 CLI-vs-MCP parity checks identical). |

## `validate --strict` Result

- **DH-740:** **FAIL** (exit `1`, 0 errors, 6 warnings + 1 info):
  - 5 `STALE` warnings on `calc.exchanger_dp`, `calc.display_pressure_summary`, `calc.pump_power`, `calc.exchanger_dp_rev2`, `calc.temp_whatif` (even `calc.pump_power`, whose input `eq.pump_p741` never changed, and `calc.exchanger_dp_rev2` bound after E06).
  - 1 `[INV-14.provisional]` warning (`1 provisional item(s) from 1 root(s)`).
- **DH-720:** **PASS** (exit `0`, 0 errors, 0 warnings, 0 info).
- **DH-760:** **PASS** (exit `0`, 0 errors, 0 warnings, 0 info).

---

## Detailed Miss Analysis & Root-Cause Hypotheses

### 1. [STRUCTURAL] Legacy `v3.1.0` store schema blocks governed-reads migration & gate checks (E20, E21, E22, E25, E26, E27, CP5)
- **Expected:**
  - E20, E21, E22: rejected with `INV-23.not_migrated`
  - E25: rejected with `INV-23.migration_requires_authority`
  - E26: `governed-reads migrate --apply` succeeds and emits `governed_reads.migrated`
  - E27: Tomas accepts `eq.well_w723.depth = 120 m`
  - CP5: DH-720 resolves migrated governing fields
- **Actual:** All six events (E20, E21, E22, E25, E26, E27) failed with `GATE.schema_validation_failed` (`schemas/event.schema.json: 1 schema violation(s)`), leaving DH-720 permanently unmigrated so every CP5 resolve returned `INV-23.not_migrated`.
- **Root-cause hypothesis (from public behavior):** `sot.py init --v3` in `v3.1.0` copied `v3.1.0`'s `schemas/event.schema.json` into the store directory. That schema does not list the new event types (`fact.accepted`, `consumer.classified`, `view.issued`, `governed_reads.migrated`). The commit gate validates against the store's local schema *before* checking `INV-23.not_migrated` or `INV-23.migration_requires_authority`, and `governed-reads migrate --apply` does not upgrade the store's copied event schema (nor do spec §3.12 / runbook §11 document running `upgrade-schemas` first).

### 2. [STRUCTURAL] Post-handover `fact.accepted` does not enforce approved `change_order` (E29, E30)
- **Expected:** Both E29 (no change order) and E30 (unapproved `change_order.dh760_a` via MCP) rejected with `INV-23.change_order_required_after_handover` (exit 2), leaving `eq.substation_h761.secondary_pressure` at `6 bar`.
- **Actual:** Both E29 (`evt-0010`, exit 0) and E30 (`evt-0012`, MCP ok) were **ACCEPTED** after `baseline.dh760_handover` (`freeze_kind: handover_freeze`) was signed by both `owner` (Ruth) and `client` (Mara).
- **Root-cause hypothesis (from public behavior):** The `fact.accepted` commit-gate check either fails to detect a signed `handover_freeze` baseline (e.g., looking for a different field/event shape than `baseline.created` + `baseline.signed`) or does not check whether a cited `change_order` has been approved before allowing `fact.accepted`.

### 3. [STRUCTURAL] Signed baseline does not supply governing values for unaccepted fields (E02, CP1)
- **Expected:** After `baseline.dh740_a` (`internal_gate`) is signed by Ruth and Mara in E02, `eq.expansion_v743.precharge_pressure` resolves in governing mode to `3 bar` with `governing_source` pointing to `baseline.dh740_a`.
- **Actual:** Resolved to `value: null`, `status: "candidate-only"`, `governing_source: null`, with `evt-0008 (3 bar)` still sitting in `pending_proposals`.
- **Root-cause hypothesis (from public behavior):** The shared read resolver in `governing` mode checks `fact.accepted` records and does not fall back to fields frozen by a two-party signed `baseline.signed` snapshot (even though `baseline:<id>` mode reads them and `governed-reads migrate` preview scans signed baselines).

### 4. [STRUCTURAL] Migration preview infers acceptance from `rejected` and `conditional` approvals (E24, CP5)
- **Expected:** In DH-720, `eq.well_w725.flow` has a `rejected` approval (30 m3/h) and a `conditional` approval (35 m3/h, "Pending a pumping test"). Migration preview should NOT infer acceptance from either and should report `eq.well_w725.flow` (alongside `eq.well_w723.depth`) as `migration_debt`.
- **Actual:** `governed-reads migrate` preview listed BOTH `evt-0014` (`rejected`) and `evt-0016` (`conditional`) under `inferred_acceptances`, and omitted `eq.well_w725.flow` from `migration_debt`.
- **Root-cause hypothesis (from public behavior):** The migration scanner checks event type `approval.recorded` without filtering on `payload.decision == "approved"`.

### 5. [STRUCTURAL] Live `display-item` never sets `changed_since_last_issue` and ignores classified display unit/precision (E06, CP2, CP3, CP4)
- **Expected:** After `view.dh740` Rev A pins `header_pressure = 8 bar` and E06 accepts `9 bar`, `governed-reads display-item view.dh740 header_pressure` returns `900 kPa` (per classified `unit: kPa, precision: 0`), `changed_since_last_issue: true`, and `previous_issued_value = 8 bar` (persisting across repeated reads).
- **Actual:** Returned `{"v": 9, "unit": "bar"}` with `unit: null, formatted: null`, `changed_since_last_issue: false`, and `previous_issued_value: null`.
- **Root-cause hypothesis (from public behavior):** Two bugs in `display-item`: (a) it compares the live value against the issued revision using a mismatched key or misses the `pinned_items` entry (`"view.dh740:header_pressure"` vs `"header_pressure"`), and (b) it only applies unit conversion / formatting when `--unit`/`--format` are passed on the CLI rather than reading the stored `consumer.classified` definition.

### 6. [STRUCTURAL] `issue-view` Rev B omitted judgement items from `pinned_items` (E18, CP4)
- **Expected:** `view.dh740` Rev B pins all 5 items passed in `--items`, including `exchanger_design = 11.25 bar`, `relief_basis = 9.5 bar`, and `pump_flow = 360 m3/h`.
- **Actual:** `show-issued view.dh740 --revision "Rev B"` returned only `view.dh740:header_pressure` and `view.dh740:header_temp` in `pinned_items`, omitting all 3 `judgement` items.
- **Root-cause hypothesis (from public behavior):** `issue-view` (or `show-issued`) appears to filter `pinned_items` to `display_only` consumers or drop items when no `--baseline` flag is supplied (Rev A had `--baseline baseline.dh740_a`, Rev B did not).

### 7. [STRUCTURAL] Calculation bindings do not mark dependent judgement calcs `suspect` on governing change, and report spurious `STALE` warnings in `validate --strict` (E06, CP2, CP3, `validate --strict`)
- **Expected:** At CP2, none of the 3 calcs are suspect or stale. At CP3 (after E06 accepts 9 bar), `calc.exchanger_dp` and `calc.display_pressure_summary` are `suspect: true`, while `calc.pump_power` and `calc.exchanger_dp_rev2` are clean. `validate --strict` passes cleanly.
- **Actual:** All 5 calcs (including `calc.pump_power` whose input `eq.pump_p741` never changed, and `calc.exchanger_dp_rev2` bound after E06) reported `freshness: "stale"` and `suspect: false`, causing `validate --strict` on DH-740 to exit 1 with 5 `STALE` warnings (plus 1 `[INV-14.provisional]` warning).
- **Root-cause hypothesis (from public behavior):** `bind-calc` computes `recorded_input_hash` differently from how `check-stale` / `validate` computes `current_input_hash` (e.g., one hashes the governed-resolved view or omits governed metadata while the other hashes raw entity state), making every governed-reads calc appear permanently stale while never triggering the governed-reads `suspect` flag on governing input changes.

### 8. [STRUCTURAL] `query` and `context-pack` omit inline `governed_fields` / `pending_proposals` (CP2)
- **Expected:** All read surfaces (`read`, `query`, `batch-get`, `context-pack`, `--compact`) expose consistent resolved values, inline statuses, and `pending_proposals`.
- **Actual:** `read` and `batch-get` include `governed_fields` with `pending_proposals`; `query` and `context-pack` return only the governing value in `data` with no `governed_fields` or `pending_proposals`.
- **Root-cause hypothesis (from public behavior):** `query` and `context-pack` project entity `data` through the shared resolver but do not attach the resolver's `governed_fields` / `pending_proposals` metadata envelope to their output records.

### 9. [POLISH] E05 rejected with `FR-22.human_principal_required` instead of `INV-23.acceptance_requires_authority`
- **Expected:** Rejected with primary `rule_code: "INV-23.acceptance_requires_authority"` (exit 2).
- **Actual:** Rejected with primary `rule_code: "FR-22.human_principal_required"` (exit 2). Governing pressure stayed 8 bar and `[P-LAB]` stayed pending.
- **Root-cause hypothesis (from public behavior):** The global FR-22 authority table gates `fact.accepted` for agent principals and short-circuits before the INV-23 handler can emit `INV-23.acceptance_requires_authority`. The security enforcement itself worked, but the returned rule code did not match the INV-23 contract.

### 10. [POLISH] Secondary friction items (non-blocking / polish)
- Typed quantity `unit` field is `null` alongside `value: {"v": 8, "unit": "bar"}` in resolver output.
- MCP `read` schema does not expose `read_mode` (only `governed_resolve` does), and no `governed_dispose` MCP tool exists.
- `validate --strict` treats expected `[INV-14.provisional]` from `calc.temp_whatif` (`read_mode: head`) as a warning rather than info.
