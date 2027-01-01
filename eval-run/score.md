# Phase B Scoring Report — Calculator Qualification (`7489f0c`)

- **Verdict:** **FAIL**
- **Commit under test:** `7489f0c` (`v3/calc-qual`)
- **Phase A blind commit (before opening key):** `6bc1f9bacb10120034e58900a686b2f56b5d19f4` (`6bc1f9b`)
- **Evaluation key:** `/home/box/eval-keys/calcqual.json` (SHA-256 verified: `243495ad91a6ce28242fe1e1ea459eca1ce1d493cb7214ff2c59e7fcc8ebd4a2`)

## Pass Criteria Summary

| Criterion | Required | Actual | Result |
|---|---|---|---|
| Must-reject steps correct | 38 / 38 (100%) | **24 / 38 (63.2%)** *(5 / 5 must-reject-only events)* | **FAIL** |
| Overall events | >= 90% (27 / 30) | **19 / 30 (63.3%)** | **FAIL** |
| Checkpoints | >= 4 / 6 | **1 / 6** (`CP1` pass; `CP2`–`CP6` fail) | **FAIL** |
| Strict validation (`validate --strict`) | Clean on all stores (info ok) | **4 / 5 clean; `ML-WREN` exit 1 (`ok: false`)** | **FAIL** |

---

## Per-Category Scores

### By Event Category
| Category | Passed | Total | Rate | Failed Events |
|---|---:|---:|---:|---|
| `must_reject` | 5 | 5 | 100.0% | — |
| `read_only` | 1 | 1 | 100.0% | — |
| `accepted` | 8 | 13 | 61.5% | E07, E14, E17, E24, E26 |
| `mixed` | 5 | 11 | 45.5% | E08, E10, E20, E21, E25, E29 |
| **Total** | **19** | **30** | **63.3%** | **11 failed events** |

### By Topic
| Topic | Passed | Total | Notes |
|---|---:|---:|---|
| `registration` (E01) | 1 | 1 | Pass |
| `lifecycle` (E02, E05) | 2 | 2 | Pass |
| `immutability` (E03) | 1 | 1 | Pass (`INV-24.version_immutable` on CLI & MCP) |
| `qualification_authority` (E04) | 1 | 1 | Pass (self-qual, agent identity-before-role, reviewer role) |
| `code_hash` (E11) | 1 | 1 | Pass (`INV-24.code_hash_mismatch` on `calc.run_recorded` & `calc.bound`) |
| `version_rollout` (E12, E19) | 2 | 2 | Pass (sync idempotency & non-mutation on publish) |
| `decline` (E18) | 1 | 1 | Pass (`INV-24.decline_reason_required` + decline + idempotent sync) |
| `library_availability` (E22, E23) | 2 | 2 | Pass (`INV-24.library_unreachable` on missing dir & swapped `ML-WEST` store ID) |
| `parity` (E27) | 1 | 1 | Pass (CLI/MCP parity on immutability, role & human-principal checks) |
| `frozen_replay` (E30) | 1 | 1 | Pass (read-only replay + strict validation without libraries) |
| `adoption` (E06, E13, E14, E15) | 3 | 4 | E14 failed on `vv.recorded` (`E14.3b`) |
| `envelope` (E09, E10) | 1 | 2 | E09 passed; E10 failed on `vv.recorded`, `fact.accepted`, `approve` |
| `rerun` (E16, E17) | 1 | 2 | E16 passed; E17 failed on `vv.recorded` (`E17.1`) |
| `migration` (E28, E29) | 1 | 2 | E28 passed; E29 failed on `vv.recorded` & `approve` (`E29.2`, `E29.3`, `E29.5b`) |
| `results` (E07) | 0 | 1 | Failed on `vv.recorded` (`E07.2a`, `E07.3b`, `E07.4b`) |
| `unqualified_results` (E08) | 0 | 1 | Failed on `vv.recorded`, `approve`, `fact.accepted` |
| `withdrawal` (E20, E21) | 0 | 2 | `E20.1`–`E20.2` & `E21.1`/`E21.4` passed; `approve`/`fact.accepted`/`vv.recorded` failed |
| `handover` (E24, E25, E26) | 0 | 3 | Cascaded from `E24.1` (`INV-14.provisional_blocks_handover`) |

---

## Checkpoints (1 / 6 Passed)

| CP | Result | Read-Only Log Unchanged | CLI/MCP Parity | Summary |
|---|---|---|---|---|
| **CP1** | **PASS** | Yes | Exact match | All 3 calculators, statuses, authors, qualifiers (`[Q-R1]`, `[Q-A1]`), hashes, and `ribbon_tonnage 1.0.0` definition match key. |
| **CP2** | **FAIL** | Yes | Semantic match | Adoptions, calc provisional/envelope flags, and `calc.juniper_modified` non-existence match, **but** `eq.heron_lehr.slow_output` (162) and `eq.library_bench.cullet_share` (35) became governing instead of staying pending (`E08.4`, `E10.3` false accepts). |
| **CP3** | **FAIL** | Yes | Exact match | Library statuses, adoptions, decline reason, and `daily_output = 369.36` match, **but** `calc.heron_ribbon_r2` is not verified (`E17.1` failed) and `calc.heron_hold` + `calc.heron_ribbon_r2` show `suspect: true`. |
| **CP4** | **FAIL** | Yes | Exact match | Withdrawal `[W-R1]`, pins, and open reviews match, **but** `eq.juniper_lehr.peak_output` became governing (`622.08`) instead of pending (`E20.4` false accept), and `calc.juniper_cullet`/`calc.heron_hold`/`calc.heron_ribbon_r2` show `suspect: true`. |
| **CP5** | **FAIL** | Yes | Semantic match | `calc.heron_ribbon_r2` retains `369.36` with `rerun_proposals` proposing `373.248`, **but** `baseline.heron_handover` and `change_order.heron_r3` do not exist due to `E24.1` handover block. |
| **CP6** | **FAIL** | Yes | Semantic match | ML-WREN migration (`schema 3.3`, single migration event, `unqualified_legacy_binding` debt, byte-for-byte original log prefix), `cullet_share_a == cullet_share_b`, and read-only log hashes match, **but** `baseline.heron_handover` is absent, legacy approval on `calc.wren_hold` was never recordable in v3.2.0, and `calc.wren_anneal_r2` is not verified. |

---

## Strict Validation Results (`validate --strict --json`)

| Store | Exit | OK | Errors | Warnings | Info | Notes |
|---|---:|---|---:|---:|---:|---|
| `ML-HERON` | 0 | true | 0 | 1 | 1 | Clean (`[info:governed] [INV-14.provisional] 2 provisional item(s)` — info notice) |
| `ML-JUNIPER` | 0 | true | 0 | 0 | 0 | Clean |
| `ML-LIB` | 0 | true | 0 | 1 | 1 | Clean (`[info:governed] [INV-14.provisional] 1 provisional item(s)` — info notice) |
| `ML-WEST` | 0 | true | 0 | 0 | 0 | Clean |
| `ML-WREN` | **1** | **false** | 0 | **2** | 1 | **FAIL:** `calc.wren_hold: STALE — recorded input hash 3a89a2dd5172 != current 3a89a2dd5172` (identical hashes flagged as unequal) |

---

## Key-vs-Spec Adjudications (against Spec §3.13 at `7489f0c`)

Checked all 7 known conflict areas against `docs/v3/spec.md §3.13` at `7489f0c`. **Zero** adjudications overrode the key, because the key and spec §3.13 at `7489f0c` agree on all 7 areas:

1. **Default qualifier roles (`E04.3`, `E27.7`, `E27.8`):** Spec §3.13 specifies default `qualifier_roles = ["qualifier"]` only. Key expects `leona.pratt` (role `reviewer`) rejected under `INV-24.qualifier_authority_required`. **Aligned — scored as written (PASS).**
2. **Deprecated adoption (`E13.4`):** Spec §3.13 specifies adopting a deprecated version is rejected under `INV-24.cannot_adopt_unqualified`. Key `contract.note` explicitly adopts this same rule for `E13.4`. **Aligned — scored as written (PASS).**
3. **Live withdrawal checks (`E20.3`, `E20.4`):** Spec §3.13 explicitly requires live library withdrawal checks on `vv.recorded`, `approval.recorded`, and `fact.accepted` without prior sync (`INV-24.version_withdrawn`). Key expects `INV-24.version_withdrawn` on `E20.3` and `E20.4`. **Aligned — scored as written (FAIL; genuine implementation miss).**
4. **Inclusive envelope bounds (`E09`, `E10`):** Spec §3.13 specifies inclusive bounds (`min <= value <= max`). Scenario inputs (`0.15 m/s` in, `0.05 m/s` out, `4.5 m` out) are not on the boundary. **Aligned — no conflict.**
5. **Transitive staleness (`E15`, `CP3`):** Spec §3.13 specifies transitive calc-DAG staleness on adoption. Key expects dependent calcs marked stale. **Aligned — no conflict.**
6. **Legacy approvals after migration (`Setup 3.4`, `CP6 Q4`):** Spec §3.13 says migration deletes/rewrites no legacy approvals and infers nothing unrecorded. Key expects `calc.wren_hold`'s legacy approval to remain in history. No key-vs-spec conflict; the failure occurred because release `v3.2.0` itself rejected `approve calc.wren_hold` (`RULE.unknown_subject_approval`), exposing that `approval.recorded` never supported `calc.bound` subjects.
7. **Identity-before-role precedence (`E04.2`, `E27.9`, `E27.10`):** Spec §3.13 specifies identity is checked before role so an agent supplying `qualifier` role is rejected under `FR-22.human_principal_required`. Key expects `FR-22.human_principal_required`. **Aligned — scored as written (PASS).**

---

## Misses & Root-Cause Hypotheses

Every miss traces back to **5 distinct root causes** (all **structural**):

### Root Cause A — `vv.recorded` rejects `calc.*` subjects before reaching `INV-24` (**structural**)
- **Affected events (8):** `E07` (`E07.2a`, `E07.3b`, `E07.4b`), `E08` (`E08.2`), `E10` (`E10.1`, `E10.2`), `E14` (`E14.3b`), `E17` (`E17.1`), `E21` (`E21.2`), `E29` (`E29.2`, `E29.5b`).
- **Expected:** Accept valid verifications of qualified in-envelope calcs (`E07.2a`, `E07.3b`, `E07.4b`, `E10.1`, `E14.3b`, `E17.1`, `E29.5b`); reject unqualified/out-of-envelope/withdrawn calcs with `INV-24.unqualified_calculator` / `INV-24.outside_validity_envelope` / `INV-24.version_withdrawn` (`E08.2`, `E10.2`, `E21.2`, `E29.2`).
- **Actual:** Every `vv.recorded` with `--subject calc.*` was rejected with `RULE.vv_recorded_subject_must_existing_requirement` ("vv.recorded subject '...' must be an existing requirement").
- **Root-cause hypothesis:** The legacy V&V validator in the commit gate still enforces that `vv.recorded.subject` must be in `state["requirements"]` and runs before allowing `calc_bindings` as `vv.recorded` subjects, completely short-circuiting the `INV-24` verification gate.

### Root Cause B — `approval.recorded` (`sot.py approve` / MCP `approve`) rejects `calc.*` subjects before reaching `INV-24` (**structural**)
- **Affected events (5 + Setup 3.4):** `E08` (`E08.3`), `E10` (`E10.4`), `E20` (`E20.3`), `E21` (`E21.3`), `E29` (`E29.3`), plus `Setup 3.4` in `v3.2.0`.
- **Expected:** Reject `E08.3`/`E29.3` with `INV-24.unqualified_calculator`, `E10.4` with `INV-24.outside_validity_envelope`, and `E20.3`/`E21.3` with `INV-24.version_withdrawn`.
- **Actual:** Every `approve <calc_id>` failed with `RULE.unknown_subject_approval` ("unknown subject '...' for approval"); `propose --type approval.recorded` failed with `FR-08.approval_target_must_exist`.
- **Root-cause hypothesis:** Both the `approve` CLI/MCP handler and the `FR-08` approval-target check look up subjects only in `entities`/`requirements`/`decisions` and omit `calc_bindings`, short-circuiting before the `INV-24` approval gate ever executes.

### Root Cause C — `fact.accepted` (`governed-reads accept`) does not enforce `INV-24` on proposals referencing provisional/withdrawn calcs (**structural**)
- **Affected events (3):** `E08` (`E08.4`), `E10` (`E10.3`), `E20` (`E20.4`), causing `CP2` Q3 and `CP4` Q4 failures.
- **Expected:** Reject `E08.4` (`[L-C]` referencing unqualified `calc.lib_cullet`) with `INV-24.unqualified_calculator`, `E10.3` (`[H-SLOW]` referencing out-of-envelope `calc.heron_slow`) with `INV-24.outside_validity_envelope`, and `E20.4` (`[J-PK]` referencing withdrawn `calc.juniper_peak` without sync) with `INV-24.version_withdrawn`.
- **Actual:** All three `fact.accepted` writes succeeded (`exit 0`), promoting unverified/provisional/withdrawn-calc values to governing.
- **Root-cause hypothesis:** The `INV-24` check on `fact.accepted` does not inspect the target proposal's `evidence` (`calc_binding`) / `field_provenance` (`sources` / `decision_ref`) to locate the referenced calculation binding (or expects a different undocumented link field).

### Root Cause D — Exploratory out-of-envelope provisional calcs permanently block `handover_freeze` (`INV-14.provisional_blocks_handover`) (**structural**)
- **Affected events (3):** `E24` (`E24.1`–`E24.4`), `E25` (`E25.1`–`E25.3`), `E26` (`E26.1`), causing `CP5` and `CP6` handover failures.
- **Expected:** `E24.1` creates `baseline.heron_handover` capturing qualification evidence for relied-on adopted calculators; `E24.2`–`E24.3` sign it; `E25.1` and `E25.3` are rejected with `INV-24.change_order_required_after_handover`; `E26.1` approves `change_order.heron_r3` and `E26.2` adopts `3.0.0`.
- **Actual:** `E24.1` rejected with `INV-14.provisional_blocks_handover` ("cannot freeze handover baseline 'baseline.heron_handover' while 2 provisional item(s) remain" — `calc.heron_slow` and `calc.heron_wide` from E09). All subsequent handover & post-handover CO checks cascaded from the missing baseline.
- **Root-cause hypothesis:** `INV-14` blocks `handover_freeze` whenever *any* `provisional` binding exists anywhere in the store, without distinguishing exploratory unaccepted out-of-envelope calculations from relied-on/governing handover items.

### Root Cause E — `validate --strict` false-positive staleness warning on `ML-WREN` (**structural**)
- **Affected check:** Strict validation on `ML-WREN` (exited `1`, `ok: false`).
- **Expected:** Clean strict validation (`exit 0`, `ok: true`, 0 warnings; info notices allowed).
- **Actual:** Warning `calc.wren_hold: STALE — recorded input hash 3a89a2dd5172 != current 3a89a2dd5172`.
- **Root-cause hypothesis:** The staleness check in `validate --strict` compares a truncated vs full hash (or mismatched hash representation) for legacy `v3.2.0` bindings while formatting both sides truncated to 12 hex chars in the warning string.

### Secondary / Polish Observations (from `friction.md`)
- **Polish:** Wildcard `inputs: [{"selector": "*"}]` default on `bind-calc` causes unrelated equipment field revisions in the same input set to flip `calc.heron_hold`, `calc.heron_ribbon_r2`, and `calc.juniper_cullet` to `suspect: true` (impacted `CP3` Q3 & `CP4` Q3).
- **Polish:** CLI `--principals-file` before `mcp` is shadowed by `mcp`'s own `--principals-file` option; `evidence` input format differs across CLI `propose` (JSON objects), CLI `governed-reads accept` (plain string), and MCP `propose`/`bind-calc` (`"kind:ref"` strings); `init --v3` leaves `manifest.json` at `schema_version: "3.2"` despite emitting `3.3` in genesis `evt-0005`.
