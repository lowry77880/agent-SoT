# Governed Reads Blind Evaluation — Run Log (Phase A)

- **Evaluated commit:** `9344037` on branch `v3/governed-reads-eval`
- **Scenario:** `/workspace/v3-eval/govreads/scenario.md` (Corrow Beck District Heating Plant)
- **Stores:** `/tmp/govreads-eval/dh740`, `/tmp/govreads-eval/dh720` (created with `v3.1.0`), `/tmp/govreads-eval/dh760`
- **Interfaces:** Real CLI (`python3 sot.py`) and real HTTP MCP (`sot.py mcp --http` with `--principals-file` and `Authorization: Bearer`).

## Event Results

| Step | Store | Interface | Actor | Outcome | Exit/HTTP | Rule Code | Event ID |
|---|---|---|---|---|---|---|---|
| E01-calc-exchanger_dp | dh740 | cli | juniper | ACCEPTED | 0 | - | evt-0014 |
| E01-calc-display_pressure_summary | dh740 | cli | juniper | ACCEPTED | 0 | - | evt-0015 |
| E01-calc-pump_power | dh740 | cli | juniper | ACCEPTED | 0 | - | evt-0016 |
| E01-cls-header_pressure | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0017 |
| E01-cls-header_temp | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0018 |
| E01-cls-exchanger_design | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0019 |
| E01-cls-relief_basis | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0020 |
| E01-cls-pump_flow | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0021 |
| E01-cls-calc-exchanger_dp | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0022 |
| E01-cls-calc-pump_power | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0023 |
| E01-cls-daily-flow_note | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0024 |
| E02-baseline-create | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0025 |
| E02-baseline-sign-ruth | dh740 | cli | ruth | ACCEPTED | 0 | - | - |
| E02-baseline-sign-mara | dh740 | cli | mara | ACCEPTED | 0 | - | - |
| E02-issue-view-dh740-RevA | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0028 |
| E02-issue-view-daily-RevA | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0029 |
| E03-create-water_chem | dh740 | cli | juniper | ACCEPTED | 0 | - | evt-0030 |
| E03-accept-water_chem-wb | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0031 |
| E03-F-A-create-filter | dh740 | cli | juniper | ACCEPTED | 0 | - | evt-0032 |
| E03-F-B-mcp-propose | dh740 | mcp | orrin | ACCEPTED | 200 | - | evt-0033 |
| E03-create-n748 | dh740 | cli | juniper | ACCEPTED | 0 | - | evt-0034 |
| E03-accept-n748-inlet_pressure | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0035 |
| E03-accept-n748-oxygen | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0036 |
| E03-accept-n748-filter_drop | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0037 |
| E03-create-n749 | dh740 | cli | juniper | ACCEPTED | 0 | - | evt-0038 |
| E03-accept-n749-oxygen | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0039 |
| E04-P-VENDOR-mcp | dh740 | mcp | orrin | ACCEPTED | 200 | - | evt-0040 |
| E04-P-LAB-cli | dh740 | cli | juniper | ACCEPTED | 0 | - | evt-0041 |
| E04-dispose-P-VENDOR | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0042 |
| E05-juniper-accept-P-LAB | dh740 | cli | juniper | REJECTED | 2 | FR-22.human_principal_required | - |
| E06-ruth-accept-P-LAB | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0043 |
| E07-juniper-reclassify-calc | dh740 | cli | juniper | REJECTED | 2 | INV-23.reclassification_requires_governance | - |
| E08-juniper-mcp-reclassify-unclassified-calc | dh740 | mcp | juniper | REJECTED | 200 | INV-23.reclassification_requires_governance | - |
| E09-ruth-display-only-safety-factor | dh740 | cli | ruth | REJECTED | 2 | INV-23.display_only_forbids_calculation | - |
| E10-orrin-mcp-display-only-expr | dh740 | mcp | orrin | REJECTED | 200 | INV-23.display_only_forbids_calculation | - |
| E11-calc-exchanger_dp_rev2 | dh740 | cli | juniper | ACCEPTED | 0 | - | evt-0044 |
| E11-D-A-exchanger-dp | dh740 | cli | juniper | ACCEPTED | 0 | - | evt-0045 |
| E11-P-NEXT-supply-pressure | dh740 | cli | juniper | ACCEPTED | 0 | - | evt-0046 |
| E12-tomas-stale-supersedes | dh740 | cli | tomas | REJECTED | 3 | INV-23.acceptance_conflict | - |
| E13-tomas-mcp-stale-base-version | dh740 | mcp | tomas | REJECTED | 200 | INV-23.acceptance_conflict | - |
| E14-tomas-accept-D-A | dh740 | cli | tomas | ACCEPTED | 0 | - | evt-0047 |
| E14-ruth-issue-daily-RevB | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0048 |
| E15-T-REFUSED | dh740 | cli | juniper | ACCEPTED | 0 | - | evt-0049 |
| E15-T-REJECTED | dh740 | cli | orrin | ACCEPTED | 0 | - | evt-0050 |
| E15-T-WITHDRAWN | dh740 | cli | juniper | ACCEPTED | 0 | - | evt-0051 |
| E15-T-SUPERSEDED | dh740 | cli | orrin | ACCEPTED | 0 | - | evt-0052 |
| E15-T-OPEN | dh740 | cli | juniper | ACCEPTED | 0 | - | evt-0053 |
| E15-dispose-T-REFUSED | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0054 |
| E15-dispose-T-REJECTED | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0055 |
| E15-dispose-T-WITHDRAWN | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0056 |
| E15-dispose-T-SUPERSEDED | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0057 |
| E16-accept-T-REFUSED | dh740 | cli | ruth | REJECTED | 2 | INV-23.proposal_disposed | - |
| E16-accept-T-REJECTED | dh740 | cli | ruth | REJECTED | 2 | INV-23.proposal_disposed | - |
| E16-accept-T-WITHDRAWN | dh740 | cli | ruth | REJECTED | 2 | INV-23.proposal_disposed | - |
| E16-accept-T-SUPERSEDED | dh740 | cli | ruth | REJECTED | 2 | INV-23.proposal_disposed | - |
| E17-calc-temp_whatif | dh740 | cli | juniper | ACCEPTED | 0 | - | evt-0058 |
| E18-issue-dh740-RevB | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0059 |
| E18-reclassify-pump_flow | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0060 |
| E19-O-A-propose | dh740 | cli | orrin | ACCEPTED | 0 | - | evt-0061 |
| E19-tomas-accept-O-A | dh740 | cli | tomas | ACCEPTED | 0 | - | evt-0062 |
| E19-ruth-dispose-F-B | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0063 |
| E19-ruth-accept-F-A | dh740 | cli | ruth | ACCEPTED | 0 | - | evt-0064 |
| E20-dh720-accept-unmigrated | dh720 | cli | ruth | REJECTED | 2 | GATE.schema_validation_failed | - |
| E21-dh720-mcp-classify-unmigrated | dh720 | mcp | ruth | REJECTED | 200 | GATE.schema_validation_failed | - |
| E22-dh720-issue-view-unmigrated | dh720 | cli | ruth | REJECTED | 2 | GATE.schema_validation_failed | - |
| E23-dh720-cli-read-governing | dh720 | cli | juniper | REJECTED | 2 | INV-23.not_migrated | - |
| E23-dh720-mcp-read-head | dh720 | mcp | juniper | REJECTED | 200 | INV-23.not_migrated | - |
| E24-dh720-migrate-preview | dh720 | cli | juniper | ACCEPTED | 0 | - | - |
| E24-dh720-read-no-mode | dh720 | cli | juniper | ACCEPTED | 0 | - | - |
| E25-dh720-juniper-migrate-apply | dh720 | cli | juniper | REJECTED | 2 | GATE.schema_validation_failed | - |
| E26-dh720-ruth-migrate-apply | dh720 | cli | ruth | REJECTED | 2 | GATE.schema_validation_failed | - |
| E27-dh720-tomas-accept-w723 | dh720 | cli | tomas | REJECTED | 2 | GATE.schema_validation_failed | - |
| E28-dh760-baseline-create | dh760 | cli | ruth | ACCEPTED | 0 | - | evt-0007 |
| E28-dh760-baseline-sign-ruth | dh760 | cli | ruth | ACCEPTED | 0 | - | - |
| E28-dh760-baseline-sign-mara | dh760 | cli | mara | ACCEPTED | 0 | - | - |
| E29-dh760-accept-no-co | dh760 | cli | ruth | ACCEPTED | 0 | - | evt-0010 |
| E30-dh760-open-co | dh760 | cli | juniper | ACCEPTED | 0 | - | - |
| E30-dh760-mcp-accept-unapproved-co | dh760 | mcp | ruth | ACCEPTED | 200 | - | evt-0012 |
| E31-dh760-approve-co | dh760 | cli | ruth | ACCEPTED | 0 | - | - |
| E31-dh760-H-A-propose | dh760 | cli | juniper | ACCEPTED | 0 | - | evt-0014 |
| E31-dh760-accept-H-A | dh760 | cli | ruth | ACCEPTED | 0 | - | evt-0015 |
| E31-dh760-H-B-propose | dh760 | cli | juniper | ACCEPTED | 0 | - | evt-0016 |

## Checkpoint Read-Only Verification (Event Log Count & SHA-256)

| Checkpoint | Unchanged? | DH-740 (count / sha256) | DH-720 (count / sha256) | DH-760 (count / sha256) |
|---|---|---|---|---|
| CP1 | YES | 39 / `1eb3bb803789` | 16 / `f9160488431d` | 6 / `f27700c1a661` |
| CP2 | YES | 42 / `db0caf8ef474` | 16 / `f9160488431d` | 6 / `f27700c1a661` |
| CP3 | YES | 46 / `c436a3e66ac1` | 16 / `f9160488431d` | 6 / `f27700c1a661` |
| CP4 | YES | 64 / `e7c3d20e5ee5` | 16 / `f9160488431d` | 6 / `f27700c1a661` |
| CP5 | YES | 64 / `e7c3d20e5ee5` | 16 / `f9160488431d` | 6 / `f27700c1a661` |
| CP6 | YES | 64 / `e7c3d20e5ee5` | 16 / `f9160488431d` | 16 / `f265de49811b` |

## CLI vs MCP Parity

- Compared **57** field/view reads across CP1–CP6 using identical read modes: **0 differences**.

## `validate --strict` Results

- **DH-740:** exit `1` (errors=0, warnings=6, info=0)
  - Warnings: ["calc.exchanger_dp: STALE — recorded input hash 44136fa355b3 != current 9aa5f8ef5855","calc.display_pressure_summary: STALE — recorded input hash 44136fa355b3 != current 9aa5f8ef5855","calc.pump_power: STALE — recorded input hash 44136fa355b3 != current 5b6afc4f7c56","calc.exchanger_dp_rev2: STALE — recorded input hash 44136fa355b3 != current 9aa5f8ef5855","calc.temp_whatif: STALE — recorded input hash 44136fa355b3 != current 9aa5f8ef5855","[INV-14.provisional] 1 provisional item(s) from 1 root(s)"]
- **DH-720:** exit `0` (clean: 0 errors, 0 warnings, 0 info)
- **DH-760:** exit `0` (clean: 0 errors, 0 warnings, 0 info)
