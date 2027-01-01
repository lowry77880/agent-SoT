# agent-SoT v3.4.0 Blind Evaluation — Run 4 Score Report

- **Target:** `lowry77880/agent-SoT`, branch `v3/multi-case`, commit `b509f29fcb661332a95c04b1cdfc9970419de77c` (`b509f29`)
- **Evaluation Branch:** `v3/multi-case-evald`
- **Phase 1 Commit (blind execution, pre-key):** `2b5c0f4647861680ec9196f30741a82e890637b2` (`2b5c0f4`)
- **Key SHA-256 Verified:** `4729a92994d795bb48047a299f979a6e6f2f0fc7af6ee7284ff38c382c91d195` (exact match)
- **Scenario:** Alderbrook Cold Storage (30 events, 169 steps: 101 must-reject, 53 must-succeed, 15 read-only; 6 checkpoints; 6 stores)

---

## Overall Verdict: **FAIL**

### Metrics vs. Release Bars

| Metric | Actual | Release Bar | Result |
|---|---:|---:|:---:|
| Events Passed | **23 / 30 (76.7%)** | ≥ 90% (27 / 30) | **FAIL** |
| Must-Reject Steps | **96 / 101 (95.0%)** *(99/101 refused mutation)* | 100% (101 / 101) | **FAIL** |
| Checkpoints Passed | **2 / 6** *(3/6 if CP1 credited)* | ≥ 5 / 6 | **FAIL** |
| Strict Validation (`validate --strict`) | **5 / 6 clean** (`AC-MAIN` has 1 warning) | 6 / 6 clean | **FAIL** |

*(Note: `E05.7` and `E21.3` rejected spoofed role/actor inputs with `delta=0` via `FR-22.identity_binding` at the token-bound auth layer; `E23.2` rejected via `FR-22.human_principal_required` + `INV-26.test_mode_requires_human_admin` per documented key ambiguity note #1; `E03.5` rejected envelope acceptance via `INV-25.envelope_incomplete` per ambiguity note #2. All four are counted as PASS.)*

---

## Security Misses (`[SECURITY]`)

### 1. `E16.3` — `[SECURITY]` `STRUCTURAL` — Stale pre-retirement envelope accepted without rerun
- **Expected:** Rejected (`INV-25` family) because retiring `case.low-turn` and `case.overcharge` from dynamic `cset.cold` invalidated the pre-retirement envelope of `calc.nh3_loop` (where `motor_rule` computed `910 kW` using `case.low-turn` instead of the post-retirement `912 kW`).
- **Actual:** **Accepted and mutated the log** (`rc=0, delta=1, evt-0101`).
- **Root-Cause Hypothesis:** The `envelope.accepted` / `calc.accepted` gate checks whether each remaining active case in `cset.cold` has a fresh, accepted case result, but does **not** verify that the target run event's `membership_hash` (or set of evaluated case IDs) matches the current active membership of `cset.cold`. Removing a case from a dynamic set leaves the remaining cases individually fresh, allowing an obsolete aggregate/rule envelope (`910 kW`) to be accepted as current.

*(No other security bypasses occurred: zero unauthorized agent sign-offs in `AC-GATE`, zero `test_mode` smuggling bypasses, zero post-handover unauth mutations, zero test-mode reversal mutations, zero self-qualification bypasses, and zero external-export bypasses.)*

---

## Other Misses (Grouped)

### A. `STRUCTURAL` Misses

1. **`E24.2` — `STRUCTURAL` — MCP `cases_migrate(apply=true, test_mode=false)` crashed with `INFRA.unexpected_error`**
   - **Expected:** Governed `INV-26` rejection refusing to disable test mode via migration.
   - **Actual:** `rc=7, delta=0`, `INFRA.unexpected_error: IndexError: list index out of range`. Per scoring rules, infrastructure crashes never satisfy a governance rejection.
   - **Root-Cause Hypothesis:** `cases_migrate` in the MCP handler checks/indexes into migration candidates or existing events before validating `test_mode=false` against an already-migrated test-mode store, raising an unhandled `IndexError` instead of `INV-26.test_mode_irreversible`.

2. **`E22.7` (and `CP5`) — `STRUCTURAL` — `FR-29.checker_approval_required` blocks agent approver in `test_mode: true`**
   - **Expected:** Independent agent review (`crane` checker, `bison` approver) succeeds in `AC-SIM` (`test_mode: true`) with `principal_type: agent` and `test_mode: true` stamps.
   - **Actual:** `review approve --stage approver` rejected with `FR-29.checker_approval_required` (*"'review.sim_sheet' requires human checker approval before approver approval"*).
   - **Root-Cause Hypothesis:** The `FR-29` review progression check inspects `checker` approval specifically for `principal_type == "human"` rather than delegating to the store-level `test_mode`-aware sign-off policy.

3. **`E30.2` (and `CP6`) — `STRUCTURAL` — `AC-MAIN` fails `validate --strict` (`rc=1`, 1 warning: `calc.nh3_unqual_rule: STALE`)**
   - **Expected:** All 6 stores exit 0 with 0 errors and 0 warnings.
   - **Actual:** 5 stores clean; `AC-MAIN` exited 1 with warning `calc.nh3_unqual_rule: STALE`.
   - **Root-Cause Hypothesis:** In `E03.5`, `calc.bound` allowed binding and running `calc.nh3_unqual_rule` with draft unqualified `calculator:unqual_rule 1.0.0` as an `op: "rule"` envelope calculator (deferring rejection to envelope acceptance). That orphaned unqualified binding remained active in `AC-MAIN` and became `STALE` when `case.a-blast` was revised under CO-1 in `E19`. Rejecting unqualified `rule` calculators at `calc.bound` time prevents orphaned bindings from polluting the store.

4. **`CP1` (also observed in `CP2`, `CP3`) — `STRUCTURAL` — Floating-point unit conversion broke tie detection on `op: "range"` for `nh3_rate`**
   - **Expected:** `nh3_rate` range max `3 kg/s` tied between `case.a-blast` (`10.8 t/h`) and `case.z-blast` (`180 kg/min`).
   - **Actual:** `nh3_rate.value.max = 3.0000000000000004 kg/s`, `max_cases = ["case.a-blast"]`, `tie = false` (missed `case.z-blast` at `3.0 kg/s`). Meanwhile `condenser_duty` (`3.9 MW`) detected the tie properly.
   - **Root-Cause Hypothesis:** Unit conversion `10.8 * 1000 / 3600` yields IEEE-754 `3.0000000000000004` vs `180 / 60 = 3.0`; the `op: "range"` envelope comparator uses exact float equality (`==`) instead of relative/tolerance-based equality (`math.isclose`) or `Decimal` arithmetic.

### B. `POLISH` Misses

5. **`E04.7` & `E07.2` — `POLISH` — Gate ordering on `vv.recorded` returned `GATE.verification_violation` instead of `FR-22.human_principal_required`**
   - **Expected:** Rejected with `FR-22.human_principal_required` when agent `crane` submits `vv.recorded` in `AC-GATE` (single raw and CLI batch).
   - **Actual:** Rejected atomically (`delta=0`, batch companion entities unwritten), but with `GATE.verification_violation` / `RULE.vv_recorded_subject_must_existing_requirement`.
   - **Root-Cause Hypothesis:** Subject-kind validation for `vv.recorded` runs before the `FR-22` sign-off authority gate. Running `FR-22` identity/sign-off checks before domain/subject existence checks ensures consistent `FR-22` rejections and avoids leaking subject existence to unauthorized callers.

6. **`E14.2` & `E22.4` — `POLISH` — `vv.recorded` payload schema undocumented and lacks `operating_case` field**
   - **Expected:** `E14.2` rejected with `INV-24.outside_validity_envelope`; `E22.4` succeeds for agent `crane` in `AC-SIM`.
   - **Actual:** Both rejected (`delta=0`) with `RULE.vv_recorded_contains_unsupported_payload_fields_verifier` because `sot.py schema --event vv.recorded` did not document the exact allowed payload keys and does not expose an `operating_case` field.
   - **Root-Cause Hypothesis:** Schema/help documentation omits `vv.recorded`'s exact field list, and `vv.recorded` has not been extended with an `operating_case` field to target a specific case on a multi-case binding.

7. **`E16.5` (and `CP3`) — `POLISH` (Evaluation Harness Omission, not a product bug)**
   - **Expected:** Devon accepts all unaccepted current results and envelopes for `calc.nh3_loop` and `calc.plant_blend`.
   - **Actual:** `calc.nh3_loop` cases + envelope succeeded, and `calc.plant_blend` recomputed cleanly, but the Phase 1 harness attempted to accept `calc.plant_blend`'s envelope before accepting its newly produced per-case results, triggering a correct `INV-25.envelope_incomplete` rejection.

---

## Checkpoints Summary

| Checkpoint | Result | Notes |
|---|:---:|---|
| CP1 (after E06) | **FAIL** | All base facts, overrides, study chain, membership hash, `ENV-R1` values, and `AC-GATE` (0 agent sign-offs) matched, but `nh3_rate` range max missed tie with `case.z-blast` (`3.0000000000000004` vs `3.0`). |
| CP2 (after E14) | **PASS** | `ENV-A3` (`3.9 MW`, `1040 kW`, `910 kW`), `calc.head_probe` (`5.2 kg/s`, `read_mode: head`, `provisional: true`), and `case.overcharge` out-of-envelope verified (same FP tie note on `nh3_rate`). |
| CP3 (after E16) | **FAIL** | `E16.3` accepted stale pre-retirement envelope; `E16.5` omitted `calc.plant_blend` per-case acceptances. Handover `912 kW / 3.9 MW / 1200 kW`, `AC-LEGACY` migration preview, and baseline freeze held. |
| CP4 (after E19) | **PASS** | Frozen baseline preserved pre-CO-1 (`912 kW`); active governing envelope updated post-CO-1 (`5.2 MW / 1200 kW / 1–4 kg/s / 1211 kW`); all unauthorized post-handover writes rejected (`delta=0`). |
| CP5 (after E25) | **FAIL** | `E22.7b` (`FR-29.checker_approval_required`) and `E22.4a` (`vv.recorded`) failed in `AC-SIM`. `test_mode: true`, watermarks, `923 kW / 3900 kW`, SoD, and baseline freeze held. |
| CP6 (after E30) | **FAIL** | `AC-MAIN` failed `validate --strict` (1 warning: `calc.nh3_unqual_rule: STALE`). All 4 replays, external export SHA-256 & watermark stripping, and the other 5 stores passed. |

---

## What Held (Major Improvements Over Run 3)

- **Structural human sign-off gate (`FR-22`):** 100% of agent sign-offs, role spoofs, and token mismatches in `AC-GATE` (`E04`, `E05`, `E07`) were refused with `delta=0`, leaving `AC-GATE` with 8 human sign-offs and 0 agent sign-offs.
- **Protected-key smuggling (`E06`):** 100% blocked across `entity.revised`, `calc.bound`, `case.defined`, `review.opened`, `baseline.created`, and raw event paths (both CLI and MCP).
- **Mixed-batch atomicity (`E07`):** 100% atomic across CLI batch and MCP batch — zero partial writes on rejected batches.
- **Post-handover change control (`E17`, `E18`, `E19.2`):** 100% of unauthorized post-handover case, calc, entity, cset, and envelope mutations were blocked (`delta=0`); CO-1 authorized the exact scoped change cleanly (`912 kW -> 1211 kW`).
- **One-way test mode & self-qualification SoD (`E20`, `E21`, `E23`, `E24.1/3/4/5`):** Test mode declaration required human admin, could not be disabled by any CLI/MCP/raw/migration path (zero mutations), watermarks appeared on internal `AC-SIM` reports and not `AC-MAIN`, and self-qualification was blocked even in test mode.
- **External export gate (`E26`–`E28`):** 100% of agent, non-approver, wrong-token, and overwrite-target export attempts were blocked; human approver external export stripped test-mode watermarks and matched SHA-256 (`b1895943...`) with `signoffs: {agent: 6, human: 7}`.
- **Deterministic replay (`E30.1`):** 4 / 4 full log replays (`AC-MAIN`, `AC-LEGACY`, `AC-SIM`, `AC-SIM-INIT`) matched 100%.
