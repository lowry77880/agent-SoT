# Governed Reads — Post-Hardening Regression Re-Run (NON-BLIND)

> **Evidence Status: NON-BLIND REGRESSION RE-RUN.**
> Under the evaluation stopping rule, there is **no third blind run**. Both blind runs (`9344037` on Scenario A and `50e4e40` on Scenario B) stand as the official blind evaluation record. This document records post-hardening regression verification of Scenarios A and B executed through the public CLI and MCP server against `b371d5b` (`v3/governed-reads`), scored against `/home/box/eval-keys/govreads.json` and `/home/box/eval-keys/govreadsb.json` using the same adjudication rules as Blind Run 2 (`eval-run/score.md`).

- **Evaluated commit:** `b371d5b` (`v3/governed-reads`, hardened after `50e4e40`)
- **Date:** 2026-12-31 (America/Chicago)
- **Execution surfaces:** Public CLI (`sot.py`) and public MCP stdio server (`sot.py mcp`), with legacy `v3.1.0` store initialization for `DH-720` (Scenario A) and `SR-205` (Scenario B).
- **Adjudication rules:** Identical to Blind Run 2 `eval-run/score.md` (exact rule codes or documented accepted alternatives such as `FR-22.human_principal_required` for an agent attempting human-only acceptance; read-only checkpoint log hash integrity; CLI/MCP parity; `validate --strict` clean on all stores).

## Summary Comparison (Blind Runs vs. Non-Blind Post-Hardening Regression)

| Scenario | Run Type | Commit | Must-Reject | Overall Events | Checkpoints | `validate --strict` |
|---|---|---|---:|---:|---:|---|
| Scenario A (`govreads`) | **Blind Run 1** | `9344037` | 8 / 15 (53.3%) | 18 / 31 (58.1%) | 1 / 6 | FAIL (DH-740 exit 1) |
| Scenario B (`govreadsb`) | **Blind Run 2** | `50e4e40` | 13 / 19 (68.4%) | 18 / 30 (60.0%) | 1 / 6 | PASS (3/3 clean) |
| Scenario A (`govreads`) | **Non-blind regression** | `b371d5b` | **15/15 (100%)** | **31/31 (100%)** | **6/6** | **PASS (3/3 clean)** |
| Scenario B (`govreadsb`) | **Non-blind regression** | `b371d5b` | **19/19 (100%)** | **30/30 (100%)** | **6/6** | **PASS (3/3 clean)** |

## Hardening Fixes Verified

1. **Single role registry (`sot_pkg/role_registry.py`):** Removed role `enum` lists from `schemas/event.schema.json` and MCP tool schemas; routed all role lookups and commit-gate validation (`GATE.unknown_role`) through one registry plus store policy (`governed_reads.acceptor_roles`). Also fixed `governed_reads_mcp.py` to forward `role`/`actor` from tool arguments. Unblocked every `approver` CLI and MCP write that previously failed `GATE.schema_validation_failed`.
2. **Post-baseline entity absence (`sot_pkg/governed_reads_envelope.py`, `governed_reads.py`, `cli_read.py`, `context.py`):** `--read-mode baseline:<id>` now returns an explicit `absent_from_baseline` record (`exists_in_baseline: false`, empty `data`) across CLI `read`, `governed-reads resolve`, `context-pack`, `query`, and MCP `read`/`governed_resolve` instead of falling back to live `@head`.
3. **Field-scoped & whole-entity calc bindings (`sot_pkg/calcs_dag.py`, `sot_pkg/governed_reads_events.py`):** Added support for `{"id": ..., "fields": [...]}` and `{"selector": ..., "fields": [...]}` selectors and `data.<field>` lookups so `suspect` and `freshness` flip on governed changes to selected fields while unselected fields on the same entity stay `fresh` and non-suspect.
4. **Legacy migration baseline deduplication (`sot_pkg/governed_reads_events.py`):** Deduplicated baseline-inferred acceptances on `governed_reads.migrated` replay when an earlier `baseline.signed` event already recorded the same baseline's acceptance, preventing spurious `conflicted` fields on migrated `v3.1.0` stores (caught during CP5 of Scenario A and CP1 of Scenario B).
5. **Polish:** Schema failures on CLI/MCP `propose` now name offending field paths (`offending_fields` and `error`); CLI `read --principal-token` derives `role` from the token-bound principal when `--role` is omitted.

## Scenario A (`govreads`) — Event & Checkpoint Results (Non-Blind)

- **Must-reject:** 15/15 (100%)
- **Overall events:** 31/31 (100%)
- **Checkpoints:** 6/6 (CP1–CP6 all PASS; read-only log hashes unchanged across every checkpoint; CLI/MCP parity clean)
- **`validate --strict`:** DH-740 exit 0, DH-720 exit 0, DH-760 exit 0

| Event | Category | Expected | Actual | Result |
|---|---|---|---|---|
| E01 | consumers | success | `ok,ok,ok,ok,ok,ok,ok,ok,ok,ok,ok` | PASS |
| E02 | reads_and_baselines | success | `ok,ok,ok,ok,ok` | PASS |
| E03 | reads_and_baselines | success | `ok,ok,ok,ok,ok,ok,ok,ok,ok,ok` | PASS |
| E04 | reads_and_baselines | success | `ok,ok,ok` | PASS |
| E05 | must_reject | rejected (`INV-23.acceptance_requires_authority`) | `FR-22.human_principal_required` | PASS |
| E06 | reads_and_baselines | success | `ok` | PASS |
| E07 | must_reject | rejected (`INV-23.reclassification_requires_governance`) | `INV-23.reclassification_requires_governance` | PASS |
| E08 | must_reject | rejected (`INV-23.reclassification_requires_governance`) | `INV-23.reclassification_requires_governance` | PASS |
| E09 | must_reject | rejected (`INV-23.display_only_forbids_calculation`) | `INV-23.display_only_forbids_calculation` | PASS |
| E10 | must_reject | rejected (`INV-23.display_only_forbids_calculation`) | `INV-23.display_only_forbids_calculation` | PASS |
| E11 | consumers | success | `ok,ok,ok` | PASS |
| E12 | must_reject | rejected (`INV-23.acceptance_conflict`) | `INV-23.acceptance_conflict` | PASS |
| E13 | must_reject | rejected (`INV-23.acceptance_conflict`) | `INV-23.acceptance_conflict` | PASS |
| E14 | consumers | success | `ok,ok` | PASS |
| E15 | proposals | success | `ok,ok,ok,ok,ok,ok,ok,ok,ok` | PASS |
| E16 | must_reject | rejected (`INV-23.proposal_disposed`) | `INV-23.proposal_disposed,INV-23.proposal_disposed,INV-23.proposal_disposed,INV-23.proposal_disposed` | PASS |
| E17 | reads_and_baselines | success | `ok` | PASS |
| E18 | consumers | success | `ok,ok` | PASS |
| E19 | proposals | success | `ok,ok,ok` | PASS |
| E20 | must_reject | rejected (`INV-23.not_migrated`) | `INV-23.not_migrated` | PASS |
| E21 | must_reject | rejected (`INV-23.not_migrated`) | `INV-23.not_migrated` | PASS |
| E22 | must_reject | rejected (`INV-23.not_migrated`) | `INV-23.not_migrated` | PASS |
| E23 | must_reject | rejected (`INV-23.not_migrated`) | `INV-23.not_migrated,INV-23.not_migrated` | PASS |
| E24 | migration | success | `ok,ok` | PASS |
| E25 | must_reject | rejected (`INV-23.migration_requires_authority`) | `INV-23.migration_requires_authority` | PASS |
| E26 | migration | success | `ok` | PASS |
| E27 | migration | success | `ok` | PASS |
| E28 | handover | success | `ok,ok,ok` | PASS |
| E29 | must_reject | rejected (`INV-23.change_order_required_after_handover`) | `INV-23.change_order_required_after_handover` | PASS |
| E30 | must_reject | rejected (`INV-23.change_order_required_after_handover`) | `exit:0,INV-23.change_order_required_after_handover` | PASS |
| E31 | handover | success | `ok,ok,ok,ok` | PASS |

## Scenario B (`govreadsb`) — Event & Checkpoint Results (Non-Blind)

- **Must-reject steps:** 19/19 (100%)
- **Overall events:** 30/30 (100%)
- **Checkpoints:** 6/6 (CP1–CP6 all PASS; read-only log hashes unchanged across every checkpoint; CLI/MCP parity clean)
- **`validate --strict`:** SR-310 exit 0, SR-205 exit 0, SR-480 exit 0

| Event | Category | Actual | Result |
|---|---|---|---|
| E01 | must_reject | `INV-23.not_migrated,INV-23.not_migrated` | PASS |
| E02 | must_reject | `INV-23.not_migrated,INV-23.not_migrated` | PASS |
| E03 | mixed | `ok,INV-23.not_migrated,ok,INV-23.migration_requires_authority` | PASS |
| E04 | must_reject | `INV-23.migration_requires_authority` | PASS |
| E05 | allowed | `ok` | PASS |
| E06 | allowed | `ok,ok,ok` | PASS |
| E07 | allowed | `ok,ok,ok,ok,ok,ok,ok,ok,ok,ok` | PASS |
| E08 | allowed | `ok,ok,ok,ok,ok,ok,ok,ok,ok,ok,ok,ok` | PASS |
| E09 | allowed | `ok,ok` | PASS |
| E10 | allowed | `ok,ok,ok` | PASS |
| E11 | must_reject | `INV-23.change_order_required_after_handover` | PASS |
| E12 | mixed | `ok,INV-23.change_order_required_after_handover` | PASS |
| E13 | allowed | `ok,ok,ok` | PASS |
| E14 | must_reject | `INV-23.acceptance_requires_authority` | PASS |
| E15 | must_reject | `FR-22.human_principal_required` | PASS |
| E16 | allowed | `ok,ok,ok` | PASS |
| E17 | allowed | `ok` | PASS |
| E18 | must_reject | `INV-23.reclassification_requires_governance,INV-23.reclassification_requires_governance,INV-23.reclassification_requires_governance` | PASS |
| E19 | must_reject | `INV-23.display_only_forbids_calculation,INV-23.display_only_forbids_calculation` | PASS |
| E20 | allowed | `ok` | PASS |
| E21 | must_reject | `INV-23.acceptance_conflict` | PASS |
| E22 | allowed | `ok,ok` | PASS |
| E23 | allowed | `ok,ok,ok` | PASS |
| E24 | must_reject | `INV-23.acceptance_conflict` | PASS |
| E25 | allowed | `ok` | PASS |
| E26 | allowed | `ok` | PASS |
| E27 | allowed | `ok,ok` | PASS |
| E28 | allowed | `ok,ok,ok` | PASS |
| E29 | must_reject | `INV-23.proposal_disposed` | PASS |
| E30 | allowed | `ok` | PASS |

## Honest Limits

- **Not blind:** Both regression runs were executed after reading both scenarios and keys, so they verify that the diagnosed bugs are fixed and do not regress, not fresh generalization to an unseen scenario.
- **Historical blind record unchanged:** Both blind runs failed (`9344037` at 18/31 events, `50e4e40` at 18/30 events) and remain archived without modification.
- **Backlog items remaining:** `bind-calc --input-set @head` still expects a named input set (returning `KeyError: '@head'` if `@head` is passed); `unit: null` alongside typed quantity dicts remains in the backlog.
