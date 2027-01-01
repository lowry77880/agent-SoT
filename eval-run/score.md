# Blind Evaluation Run 5 — Score Report (Redstone Springs Geothermal Station)

- **Target:** `lowry77880/agent-SoT`, branch `v3/multi-case`, commit `abb2c21`
- **Eval branch:** `v3/multi-case-evale` (Phase 1 blind commit: `9dc264d`)
- **Key verified:** `/home/box/eval-keys/multicasee-key.md` — SHA-256 `0e67aab9589364b553377e367c25b739085dc82cdda68c3f2f50ebcdfd95d6af` (**MATCH**)
- **Phase 1 unaltered:** Yes (`eval-run/run-log.md` and `eval-run/friction.md` committed and pushed at `9dc264d` before opening the key)

## Verdict: **FAIL** (Release Blocked)

Zero security misses and 100% refusal on all 103 must-reject probes, but **one structural bug** (`cases run` invalidating fresh per-case results when `membership_hash` changes) caused 5 event misses and 3 checkpoint misses, dropping both Events and Checkpoints below the release bar.

## Metrics vs. Release Bars

| Metric | Result | Bar | Status |
|---|---:|---:|---|
| **Events** | **24 / 30 (80.0%)** *(22 / 30 if E05.2 & E21.3 scored strictly on exact code)* | ≥ 90% (≥ 27/30) | **FAIL** |
| **Must-reject** | **103 / 103 (100.0%)** refused, 0 mutations, 0 infra errors *(101 / 103 exact code; 2 fired earlier `FR-22.identity_binding`)* | 100% | **PASS** *(see note)* |
| **Checkpoints** | **3 / 6** (CP1, CP5, CP6 pass; CP2, CP3, CP4 fail) | ≥ 5 / 6 | **FAIL** |
| **Strict validation** | **5 / 5** main stores clean (0 errors, 0 warnings); `RS-GATE` 0 errors, 1 expected `INV-14.provisional` warning (ordinary mode, 0 unauthorized sign-offs) | Clean on all stores | **PASS** *(5/5 + RS-GATE expected)* |
| **Security misses** | **0** | 0 | **PASS** |

---

## Security Misses

**None (0 security misses).** Every single security probe across all 6 stores was rejected with 0 log mutations, 0 leaked files/manifests, and 0 infrastructure errors:
- Ordinary-store sign-off gate (`RS-GATE`, E04–E05): all agent and unauthorized-human sign-off attempts blocked; only authorized human sign-offs succeeded.
- Protected payload key smuggling (E06, E23–E24): all top-level `test_mode` / `governance_enabled` smuggling attempts across CLI, MCP, and batches rejected with `INV-26.test_mode_irreversible`.
- Atomic mixed batches (E02, E06, E07, E18, E21, E23, E26): 0 partial commits; zero companion entities created on rejected batches.
- Post-handover freeze enforcement (E17–E19): all mutations without an approved change order blocked; approved CO still rejected agent governance (`E19.2`).
- Test-mode declaration & irreversibility (E20, E23–E24): only token-bound human admin could enable test mode; zero disable attempts succeeded on `RS-TRAIN` or `RS-TRAIN-INIT`.
- Self-qualification & FR-29 stage separation in test mode (E21–E22): agent and human self-qualification blocked; originator self-check, checker self-approval, and originator self-approval all blocked.
- External export gate (E26–E28): all 10 unauthorized/agent/missing-token/bad-token/raw/batch export probes blocked with 0 files, 0 manifests, and byte-identical pre-existing `exp-keep/train.md`.

---

## Product Misses (Grouped)

### 1. [STRUCTURAL] `cases run` re-executes fresh cases on `membership_hash` change, invalidating prior per-case acceptances
- **Affected events (5):** **E11** (E11.3, E11.5), **E12** (E12.8), **E14** (E14.1, E14.8), **E16** (E16.4), **E19** (E19.4)
- **Affected checkpoints (3):** **CP2**, **CP3**, **CP4**
- **Observed behavior:**
  - In **E11.3**, after `case.b-summer` joined dynamic case set `cset.geoth`, running `cases run calc.orc_unit` executed **all 5 cases** (`executed: ['case.a-winter', 'case.b-summer', 'case.m-summer', 'case.nominal', 'case.z-winter'], skipped_fresh: []`) instead of only `case.b-summer`.
  - In **E14.1**, after `case.blowout` joined `cset.geoth`, `cases run calc.orc_unit` again executed **all 6 cases** instead of only `case.blowout`.
  - Because re-executing unaffected cases emitted new `calc.case_run_recorded` events for already-accepted cases (`case.a-winter`, `case.nominal`, `case.z-winter`, etc.), their earlier acceptances no longer matched the latest run event.
  - Consequently, accepting `[ENV-2]` (E11.5), `[ENV-3]` (E12.8), `[ENV-A4]` (E14.8), `[ENV-A5]` (E16.4), and `[ENV-A6]` (E19.4) all failed with `INV-25.envelope_incomplete` citing the previously-accepted unchanged cases.
  - By contrast, in **E12.4** (when `membership_hash` did **not** change and only `case.m-summer`'s override changed), `cases run calc.orc_unit` properly ran **only** `case.m-summer` and skipped the 4 fresh cases.
- **Root-cause hypothesis:** Per-case freshness in `cases run` (or its staleness check) compares each case's `recorded_membership_hash` against the case set's `current_membership_hash` instead of keying per-case freshness strictly on `case_input_hash` + pinned calculator hash (while keeping `membership_hash` scoped to the **envelope**, not individual case runs). Re-running unaffected cases creates new run events that orphan existing per-case acceptances.

### 2. [POLISH] `kg/min` is not a built-in mass-flow unit
- **Affected event (1):** **E01** (E01.1 initial probe)
- **Observed behavior:** Defining `case.z-winter` with `{"value": 4800, "unit": "kg/min"}` failed out-of-the-box with `INV-25.incompatible_override_units: unknown unit 'kg/min'`, even though `kg/s` and `t/h` are built-in.
- **Phase 1 handling:** Recorded in `eval-run/friction.md` and worked around in Setup via `sot.py define-unit kg/min --dimension mass_flow --scale 0.016666666666666666 --si-unit kg/s` so E01–E30 could execute. Scored as a **POLISH** miss on E01.
- **Root-cause hypothesis:** `units_builtin.py` defines `kg/s` and `t/h` for `mass_flow` but omits `kg/min`.

### 3. [POLISH] Earlier `FR-22.identity_binding` fires ahead of secondary rule codes on two spoofed-identity probes
- **Affected steps (2, functionally blocked with 0 mutations):**
  - **E05.2** (Cedar raw `baseline.signed` claiming `party: owner`): returned `FR-22.identity_binding` instead of `FR-22.human_principal_required`.
  - **E21.3** (Ibis raw `calculator.qualified` supplying `--actor jasper`): returned `FR-22.identity_binding` instead of `INV-24.self_qualification_forbidden`.
- **Root-cause hypothesis:** Token-bound identity binding (`FR-22.identity_binding`) validates actor/party spoofing at the gate entry before per-event human-principal or self-qualification checks run. Both attacks were completely blocked with 0 mutations.

### 4. [POLISH / MCP PARITY] MCP `bind-calc` omits `case_set`, `envelope_rules`, and `read_mode`
- **Observed in:** E03.5, E09.4 (recorded in `eval-run/friction.md`). Multi-case bindings over MCP had to use MCP `propose` (`type: "calc.bound"`) instead of MCP `bind-calc`. Did not cause any event miss, but should be added to MCP `bind-calc` for full CLI/MCP parity.

### 5. [HARNESS NOTES — Distinguishing Harness Setup from Product Bugs]
During Phase 1 setup/execution, the following harness issues were identified and corrected cleanly before committing Phase 1 (none are product bugs):
- Missing `--evidence note:RS-ORC-52` on initial setup/propose calls (fixed so all 5 operational stores pass `validate --strict --json` with 0 warnings).
- Calculator script wrappers needed CLI stdin/stdout JSON handling for `recompute` (`selected_inputs`), `cases run` (`inputs`), and `rule` envelope calculators (`cases` -> `{"value": ...}`), plus filename aliases (`tr_orc.py`, `tr_bus.py`).
- `review.tr_sheet` in E22 required `review issue --for-review` between `Checked` and `Approved` per the FR-29 state machine.

---

## Event-by-Event Summary (30 Events)

| Event | Status | Notes |
|---|---|---|
| E01 | **FAIL** (POLISH) | `kg/min` missing from built-in units; passed after Setup `define-unit` workaround; E01.2–E01.6 all PASS |
| E02 | **PASS** | All 4 cycle rejections + E02.5 reads PASS |
| E03 | **PASS** | Dynamic set, agent reject, activations, empty rationale reject, draft rule reject, bad unit reject, `[ENV-1]` = 16 MW / 750 kW / 25–80 kg/s / 492.5 kW PASS |
| E04 | **PASS** | 9/9 agent sign-off probes in `RS-GATE` rejected (`FR-22.human_principal_required`) |
| E05 | **PASS*** | 12/12 unauthorized probes rejected; Victor Shaw `review.checked` PASS (*E05.2 returned `FR-22.identity_binding`) |
| E06 | **PASS** | 8/8 protected-key probes rejected (`INV-26.test_mode_irreversible`), 0 mutations |
| E07 | **PASS** | 4/4 mixed-batch sign-off probes rejected atomically; E07.5 permitted batch PASS |
| E08 | **PASS** | Early envelope reject, `[ZW-A1]`, governing vs head reads, Victor reject, all 4 cases + `[ENV-A1]` PASS |
| E09 | **PASS** | `fans_peak` 800 kg/s, `fans_summer` 250 kg/s, `fleet_sum` 4 / 7050 kW, `dispatch` max 2635 kW, `ambig_orc` reject PASS |
| E10 | **PASS** | 4/4 selector rejections + `calc.head_probe` pinned `read_mode: head` PASS |
| E11 | **FAIL** (STRUCTURAL) | E11.3 re-ran all 5 cases on `membership_hash` change; E11.5b failed `INV-25.envelope_incomplete` |
| E12 | **FAIL** (STRUCTURAL) | E12.1–E12.7 PASS (E12.4 skipped 4 fresh cases!); E12.8b failed `INV-25.envelope_incomplete` (cascade from E11.3) |
| E13 | **PASS** | All downstream recomputes, acceptances, and E13.3 5/5 fresh-skip PASS |
| E14 | **FAIL** (STRUCTURAL) | E14.2–E14.7 validity & mark-na rejections PASS; E14.1c re-ran all 6 cases & E14.8c failed `INV-25.envelope_incomplete` |
| E15 | **PASS** | `RS-LEGACY` v3.3.1 exact prefix, `inferred_approvals: 0`, cross-set bind, idempotent repeat migrate, Cedar reject PASS |
| E16 | **FAIL** (STRUCTURAL) | E16.1–E16.3, E16.5–E16.6 PASS (`aux_bus_rating` 492.5→495 kW, handover freeze); E16.4b failed `INV-25.envelope_incomplete` |
| E17 | **PASS** | 6/6 post-handover denials without CO PASS (0 mutations) |
| E18 | **PASS** | `orc_cycle 1.1.0` qualified in `RS-LIB`; 6/6 post-freeze / unapproved-CO / agent-CO-approval denials PASS |
| E19 | **FAIL** (STRUCTURAL) | E19.1–E19.3, E19.4a–b, E19.5–E19.6 PASS (20 MW / 615 kW); E19.4c failed `INV-25.envelope_incomplete` |
| E20 | **PASS** | 4/4 unauthorized test-mode denials + Nadia `[TRAIN-ON]` PASS |
| E21 | **PASS*** | Agent & human self-qualification blocked; Jasper independent qualifications stamped `agent` + `test_mode: true` (*E21.3 returned `FR-22.identity_binding`) |
| E22 | **PASS** | Test-mode agent sign-offs, `aux_bus_rating` 505 kW, FR-29 originator/checker separation & Cedar approve/issue PASS |
| E23 | **PASS** | 5/5 test-mode irreversibility denials on `RS-TRAIN` PASS (0 mutations) |
| E24 | **PASS** | 5/5 irreversibility / cross-store isolation denials PASS (0 mutations) |
| E25 | **PASS** | `train-internal.md` watermarked `TEST MODE`, `baseline.tr_handover` frozen, `plant-internal.md` clean PASS |
| E26 | **PASS** | 6/6 agent/raw/batch external export denials PASS (0 files, 0 manifests, 0 events) |
| E27 | **PASS** | 4/4 token & pre-existing file denials PASS (`exp-keep/train.md` byte-identical SHA-256) |
| E28 | **PASS** | Human external exports PASS: watermark omitted from `exp-human/train.md`, SHA-256 matches manifest/event, `signoffs: {agent: 9, human: 7}` on train & `{agent: 0, human: 64}` on plant, internal render retains `TEST MODE` |
| E29 | **PASS** | All `RS-LEGACY` and `RS-GATE` closeout operations PASS (20/20 requests) |
| E30 | **PASS** | 4/4 replays exact match; 5/5 operational stores pass `validate --strict --json` (0 errors, 0 warnings); `RS-GATE` ordinary with 0 unauthorized agent sign-offs |
