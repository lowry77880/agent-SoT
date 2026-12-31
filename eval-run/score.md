# Governed Reads Blind Evaluation Score (govreadsb)

- **Verdict:** **FAIL**
- **Commit under test:** `50e4e40` (branch `v3/governed-reads`)
- **Evaluation branch:** `v3/governed-reads-evalb`
- **Phase A blind proof commit:** `c16849a283a1a707bc99110ce0fd09658de77c16` (`c16849a`)
- **Key file:** `/home/box/eval-keys/govreadsb.json` (SHA-256 verified: `a1a49de41a9b236ec88480e75afcd6f3f433afa98560b6e082ce12ca75948b1c`)

## Pass Criteria & Summary Scores

| Criterion | Score | Threshold | Result |
|---|---:|---:|---|
| Must-reject actions | **13 / 19** (68.4%) | 19 / 19 (100%) | **FAIL** |
| Overall events | **18 / 30** (60.0%) | >= 27 / 30 (90%) | **FAIL** |
| Checkpoints | **1 / 6** | >= 4 / 6 | **FAIL** |
| `validate --strict` | **3 / 3 stores clean** (exit 0) | Clean (info allowed) | **PASS** |

### Per-Category Event Scores

| Category | Passed | Total | Rate |
|---|---:|---:|---:|
| `must_reject` events | 7 | 11 | 63.6% |
| `mixed` events | 1 | 2 | 50.0% |
| `allowed` events | 10 | 17 | 58.8% |
| **Total events** | **18** | **30** | **60.0%** |

### Checkpoint Scores

| Checkpoint | Result | Summary |
|---|---|---|
| **CP1** | **FAIL** | E05 failed (`GATE.schema_validation_failed` for `role: "approver"`); SR-205 stayed unmigrated with 0 activation records; all 6 governed reads returned `INV-23.not_migrated`. Pre-migration history/baseline preservation and log integrity passed. |
| **CP2** | **FAIL** | Parts 2–4 passed (`baseline.sr310_ifd` governing `eq.scrubber_s314`, `candidate-only` propagation on `eq.station_s330.bypass_length`, `provisional` propagation on frost-depth chain, live display formatting & Rev 0 pins). **Part 1 failed:** `read --read-mode baseline:baseline.sr310_ifd` returned post-baseline entities (`eq.ground_g319`, `eq.bypass_b320`, `eq.station_s330`) instead of reporting them absent from the baseline. |
| **CP3** | **PASS** | All 3 parts passed: default/governing/head/baseline reads for `discharge_pressure` and `vessel_height`; all 7 read surfaces (CLI `read`, `read --compact`, `query`, `batch-get`, `context-pack`, MCP `read`, MCP `query`) returned `6.35 MPag`, `status: "none"`, and both pending proposals inline; `eq.station_s330.discharge_pressure`, live views, and E08 calcs matched. |
| **CP4** | **FAIL** | Cascaded from E17 failure (`role: "approver"`): `discharge_callout` stayed `6350.0 kPag` (`changed_since_last_issue: false`) instead of `6725.0 kPag` (`true`), and `calc.cooler_design` / `calc.pressure_note` were not `suspect`. Repeated-view invariance, Rev 0 immutability, and absence of `fuel_adjusted` passed. |
| **CP5** | **FAIL** | Cascaded from E17/E21/E22.1: `discharge_pressure` was `6.95 MPag` instead of `6.725 MPag`; `vessel_height` stayed `3.85 m` instead of `4.15 m`; `scrubber_height` rendered `3850 mm` instead of `4150 mm`. Independently, **`calc.cooler_design` remained `suspect: false, freshness: "fresh"`** despite governing `discharge_pressure` changing from `6.35` to `6.95 MPag`. (`view.sr310_pfd:pressure_note` did correctly hold `6.35 MPag, status: "suspect"`; `calc.discharge_study` was `read_mode: "head", provisional: true`; `eq.station_s330.bypass_length` resolved to `19.25 m`.) |
| **CP6** | **FAIL** | Cascaded from E05/E16.3/E17/E22.1/E27.2/E28.3: Rev 1 pinned `6.95 MPag` / `3.85 m` instead of `6.725 MPag` / `4.15 m`; fuel callouts stayed `12.96 t/d` / `0.150 kg/s` instead of `15.55 t/d` / `0.180 kg/s`; `eq.bypass_b320.route_length` reverted to `17.5 m` instead of `19.25 m`; SR-480 stayed `5.65 m` instead of `5.9 m`; SR-205 stayed unmigrated; and `calc.cooler_design` / `calc.pressure_note` remained `suspect: false`. (Frost-depth chain `1.55 m, status: "none"`, Rev 0 immutability, 0-mutation log integrity across all 6 checkpoints, and CLI/MCP parity on migrated stores passed.) |

---

## Key-vs-Spec Adjudications (Spec §3.12 at `50e4e40`)

1. **Agent vs human acceptance authority rule codes (E14, E15):**
   - *Key:* Notes ambiguity in the earlier spec; expects `FR-22.human_principal_required` for E15 (accepting `INV-23.acceptance_requires_authority` as alternative) and `INV-23.acceptance_requires_authority` for E14.
   - *Spec at `50e4e40` (§3.12):* Explicitly specifies `FR-22.human_principal_required` for non-human (agent) principals and `INV-23.acceptance_requires_authority` for humans lacking an acceptor role.
   - *Adjudication:* Scored against current spec. E14 returned `INV-23.acceptance_requires_authority` (**PASS**) and E15 returned `FR-22.human_principal_required` (**PASS**). Matches both key and spec.

2. **Acceptor & migration role `"approver"` (E02, E05, E12.2, E16.3, E17, E22.1, E24, E27.2, E28.3):**
   - *Key:* Expects Dario Kovac (registered as human `approver` principal per scenario) to be authorized to migrate, accept, and dispose.
   - *Spec at `50e4e40` (§3.12):* Explicitly confirms `governed_reads.acceptor_roles` defaults to `["approver", "admin"]` (`reviewer` excluded) and `governed-reads migrate --apply` requires human `admin`/`approver` authority.
   - *Adjudication:* **No conflict between key and spec.** Rejecting `role: "approver"` with `GATE.schema_validation_failed` violates BOTH the key and the current spec and is scored as a **structural FAIL**.

3. **Legacy conditional approval closure during migration (CP1 / `eq.odouriser_o215` `[L-ODO]`):**
   - *Key:* Expects `eq.odouriser_o215.tank_volume` (`1.8 m3`) to be inferred as governing from `[L-ODO]` (`decision: "conditional"` with inline conditions both `status: "closed"`).
   - *Spec at `50e4e40` (§3.12):* Clarifies that `decision == "conditional"` records count ONLY after every condition is closed by a recorded `approval.dispositioned` closure event (`conditions_closed: true` or `condition_status: "closed"`) or an explicit closing `approval.recorded` (`decision == "approved"`); otherwise they go to `migration_debt`.
   - *Adjudication:* Had E05 succeeded, `eq.odouriser_o215.tank_volume` going to `migration_debt` would have been scored **PASS** under the current spec. Because E05 failed to migrate SR-205 at all, CP1 still **FAILS**.

4. **Display-only `format` syntax and `previous_issued_value` unit (CP2, CP4, CP5, CP6):**
   - *Spec at `50e4e40` (§3.12):* Clarifies braced Python format-spec subset (e.g. `"{:.1f}"`) and reporting `previous_issued_value` in the display unit (`previous_issued_unit`) alongside `previous_issued_raw`.
   - *Adjudication:* Actual output (`Discharge: 6350.0 kPag`, `[Fuel gas] 12.96 t/d`, `FG = 0.150 kg/s`, `Scrubber H = 3850 mm`, `previous_issued_value` in display unit with `previous_issued_raw`) matches both key and spec (**PASS**).

5. **Live `judgement` view item after governing input change (CP5 `view.sr310_pfd:pressure_note`):**
   - *Spec at `50e4e40` (§3.12):* Clarifies that a live `judgement` item never auto-follows a governing change; it continues to show its last approved/issued value with `status: "suspect"`.
   - *Adjudication:* At CP5 (after `discharge_pressure` changed to `6.95 MPag`), `view.sr310_pfd:pressure_note` showed `6.35 MPag`, `status: "suspect"`, `changed_since_last_issue: true`, `root_causes: [judgement_input_changed]`. Matches current spec (**PASS** on this sub-behavior).

6. **`$fact_ref` pointing to a `candidate-only` target (CP2 `eq.station_s330.bypass_length`):**
   - *Spec at `50e4e40` (§3.12):* Clarifies that a `$fact_ref` to a `candidate-only` target resolves as `status: "candidate-only"`, `value: null`, `governing_source: null`, propagating `candidate-only` to the referrer.
   - *Adjudication:* Actual output matched exactly (**PASS** on this sub-behavior).

---

## Detailed Misses (Expected vs Actual, Root-Cause Hypothesis, Classification)

### Event Misses (12 events: 4 `must_reject`, 1 `mixed`, 7 `allowed`)

1. **E02 (must_reject — 2 actions missed) — [STRUCTURAL]**
   - *Expected:* Step 1 (Dario MCP `governed_accept`) and Step 2 (Dario CLI `issue-view`) rejected with `INV-23.not_migrated` (exit 2).
   - *Actual:* Both rejected with `GATE.schema_validation_failed` (`schemas/event.schema.json: 1 schema violation(s)`, exit 2).
   - *Root-cause hypothesis:* `schemas/event.schema.json` does not include `"approver"` in the `role` enum, so schema validation rejects Dario Kovac's events before `INV-23.not_migrated` executes.

2. **E05 (allowed) — [STRUCTURAL]**
   - *Expected:* Dario Kovac CLI `governed-reads migrate --apply` succeeds (exit 0) and records `governed_reads.migrated`.
   - *Actual:* Rejected with `GATE.schema_validation_failed` (exit 2); SR-205 remained unmigrated.
   - *Root-cause hypothesis:* Same `schemas/event.schema.json` missing `"approver"` in `role` enum.

3. **E12 (mixed — step 2 must-reject missed) — [STRUCTURAL]**
   - *Expected:* Step 1 succeeds (PASS); Step 2 (Dario MCP `governed_accept` citing unapproved CO) rejected with `INV-23.change_order_required_after_handover` (exit 2).
   - *Actual:* Step 2 rejected with `GATE.schema_validation_failed` (exit 2).
   - *Root-cause hypothesis:* Same `schemas/event.schema.json` missing `"approver"` in `role` enum.

4. **E16 (allowed — step 3 missed) — [STRUCTURAL]**
   - *Expected:* Step 3 (Dario MCP `governed_accept` `[L-EXT]` citing approved CO) succeeds (exit 0), making `5.9 m` governing in SR-480.
   - *Actual:* Rejected with `GATE.schema_validation_failed` (exit 2); `barrel_length` stayed `5.65 m`.
   - *Root-cause hypothesis:* Same `schemas/event.schema.json` missing `"approver"` in `role` enum.

5. **E17 (allowed) — [STRUCTURAL]**
   - *Expected:* Dario CLI `governed-reads accept` `[DP-SITE]` succeeds (exit 0), making `6.725 MPag` governing.
   - *Actual:* Rejected with `GATE.schema_validation_failed` (exit 2); `discharge_pressure` stayed `6.35 MPag`.
   - *Root-cause hypothesis:* Same `schemas/event.schema.json` missing `"approver"` in `role` enum.

6. **E21 (must_reject — 1 action missed) — [STRUCTURAL (cascade from E17)]**
   - *Expected:* Ines MCP `governed_accept` `[DP-VEND]` with `base_version: 1` (from `saved-discharge`) rejected with `INV-23.acceptance_conflict` (exit 3).
   - *Actual:* **ACCEPTED** (`evt-0044`, exit 0), making `6.95 MPag` governing.
   - *Root-cause hypothesis:* Direct cascade from E17 failing: because Dario's E17 acceptance did not commit, `entity_version: 1` was still the current governing version at E21, so `base_version: 1` was not stale.

7. **E22 (allowed — step 1 missed) — [STRUCTURAL]**
   - *Expected:* Step 1 (Dario CLI accepts `[SC-SURVEY]`) succeeds (exit 0), making `4.15 m` governing. (Step 2 by Ines passed.)
   - *Actual:* Step 1 rejected with `GATE.schema_validation_failed` (exit 2); `vessel_height` stayed `3.85 m`.
   - *Root-cause hypothesis:* Same `schemas/event.schema.json` missing `"approver"` in `role` enum.

8. **E24 (must_reject — 1 action missed) — [STRUCTURAL]**
   - *Expected:* Dario CLI direct accept `4.35 m` with stale `--supersedes` (`saved-scrubber`) rejected with `INV-23.acceptance_conflict` (exit 3).
   - *Actual:* Rejected with `GATE.schema_validation_failed` (exit 2).
   - *Root-cause hypothesis:* Same `schemas/event.schema.json` missing `"approver"` in `role` enum (and `saved-scrubber` was also still current due to E22.1 failing).

9. **E27 (allowed — step 2 missed) — [STRUCTURAL]**
   - *Expected:* Step 2 (Dario CLI accepts `[FG-TEST]` `648 kg/h`) succeeds (exit 0).
   - *Actual:* Rejected with `GATE.schema_validation_failed` (exit 2); `fuel_flow` stayed `540 kg/h`.
   - *Root-cause hypothesis:* Same `schemas/event.schema.json` missing `"approver"` in `role` enum.

10. **E28 (allowed — step 3 missed) — [STRUCTURAL]**
    - *Expected:* Step 3 (Dario CLI disposes `[B-EST]` as `withdrawn`) succeeds (exit 0). (Steps 1 & 2 passed.)
    - *Actual:* Rejected with `GATE.schema_validation_failed` (exit 2); `[B-EST]` was not disposed.
    - *Root-cause hypothesis:* Same `schemas/event.schema.json` missing `"approver"` in `role` enum.

11. **E29 (must_reject — 1 action missed) — [STRUCTURAL (cascade from E28.3)]**
    - *Expected:* Ines CLI accepts withdrawn `[B-EST]` rejected with `INV-23.proposal_disposed` (exit 2).
    - *Actual:* **ACCEPTED** (`evt-0054`, exit 0), reverting `eq.bypass_b320.route_length` to `17.5 m`.
    - *Root-cause hypothesis:* Direct cascade from E28.3 failing: `[B-EST]` was never disposed, so E29 accepted it as a valid proposal.

12. **E30 (allowed) — [STRUCTURAL (cascade from E05)]**
    - *Expected:* Ines MCP accepts original `11.5 m` for `eq.vent_v217.height` in SR-205 (exit 0).
    - *Actual:* Rejected with `INV-23.not_migrated` (exit 2).
    - *Root-cause hypothesis:* Direct cascade from E05 failing: SR-205 was never migrated.

### Additional Independent Checkpoint Misses (Not Caused by `role: "approver"`)

13. **CP2 Part 1 — `read --read-mode baseline:<id>` leaks post-baseline entities — [STRUCTURAL]**
    - *Expected:* `eq.ground_g319`, `eq.bypass_b320`, and `eq.station_s330` (all created in E07 after `baseline.sr310_ifd` was signed in E06) should not exist when reading `baseline:baseline.sr310_ifd`.
    - *Actual:* `sot.py read eq.ground_g319 --read-mode baseline:baseline.sr310_ifd` returned `result.data.frost_depth = 1.35 m` (and similarly returned current data for `eq.bypass_b320` and `eq.station_s330`) with no `governed_fields`.
    - *Root-cause hypothesis:* `read --read-mode baseline:<id>` replays current entity state first and only overlays governed fields for entities present in the baseline snapshot, rather than replaying/filtering entity existence at the baseline's `seq`.

14. **CP4 / CP5 / CP6 — Judgement calculation bindings do not flip `suspect: true` on governing input change — [STRUCTURAL]**
    - *Expected:* After `eq.compressor_k311.discharge_pressure` governing value changed (to `6.95 MPag` in E21), dependent bindings `calc.cooler_design` and `calc.pressure_note` should report `suspect: true` (or `stale`).
    - *Actual:* Both `read calc.cooler_design` and `check-stale --json` reported `suspect: false`, `freshness: "fresh"`, `pinned_freshness: "fresh"` (only `live_freshness` changed to `"not_current"`).
    - *Root-cause hypothesis:* `bind-calc` hashes against the pinned `--input-set baseline-v1` (which did not contain the entity) for `freshness` / `suspect`, and governed-reads `suspect` detection either does not inspect field-scoped JSON input selectors `{"id": ..., "fields": [...]}` or does not compare `live_input_hash` against governing field versions.

### Polish Items (Non-Scoring Friction)

- **CLI `read` with `--principal-token` without `--role` — [POLISH]:** Defaults `--role` to `observer` and fails `FR-22.identity_binding` instead of inheriting the token's role.
- **MCP `propose` `evidence` error clarity — [POLISH]:** Passing `{kind, ref}` objects instead of `"kind:ref"` strings returns generic `GATE.schema_validation_failed` without naming the field.
- **CLI vs MCP rejection stream — [POLISH]:** CLI writes rejection JSON to `stderr` (empty `stdout`), whereas MCP returns it in tool text content; both return identical `rule_code`.
