# Phase A Blind Tester Friction & Defect Observations

Recorded strictly from public CLI/MCP execution and documentation (without reading `sot_pkg` source).

## Major Structural Gaps Observed

1. **`vv.recorded` cannot target calculation bindings (`calc.*`):**
   - Every verification attempt (`E07.2a`, `E07.3b`, `E07.4b`, `E08.2`, `E10.1`, `E10.2`, `E14.3b`, `E17.1`, `E21.2`, `E29.2`, `E29.5b`) failed with `RULE.vv_recorded_subject_must_existing_requirement` ("vv.recorded subject '...' must be an existing requirement").
   - This blocked both valid verifications of qualified in-envelope calculations AND prevented the `INV-24` gate (`unqualified_calculator`, `outside_validity_envelope`, `version_withdrawn`) from ever firing on `vv.recorded`.

2. **`approval.recorded` (`sot.py approve` / MCP `approve`) cannot target calculation bindings (`calc.*`):**
   - Every approval attempt on a calculation (`SETUP.3.4` in v3.2.0, `E08.3`, `E10.4`, `E20.3`, `E21.3`, `E29.3`) failed with `RULE.unknown_subject_approval` ("unknown subject '...' for approval"), and `propose --type approval.recorded` failed with `FR-08.approval_target_must_exist`.
   - As a result, `INV-24` unqualified / out-of-envelope / live-withdrawal checks never fired on calculation approvals.

3. **`fact.accepted` (`governed-reads accept`) did not enforce `INV-24` on proposals referencing provisional/withdrawn calculations:**
   - `E08.4` (accepting `[L-C]` referencing unqualified `calc.lib_cullet`), `E10.3` (accepting `[H-SLOW]` referencing out-of-envelope `calc.heron_slow`), and `E20.4` (accepting `[J-PK]` referencing withdrawn `calc.juniper_peak` without syncing) were ALL **accepted** instead of rejected under `INV-24`.

4. **Handover freeze blocked by exploratory out-of-envelope provisional calculations (`E24.1`):**
   - `baseline create baseline.heron_handover --freeze-kind handover_freeze` was rejected with `INV-14.provisional_blocks_handover` ("cannot freeze handover baseline 'baseline.heron_handover' while 2 provisional item(s) remain"), referring to `calc.heron_slow` and `calc.heron_wide` from E09.
   - Because the handover freeze could not be created, `E24.2`, `E24.3`, `E25.1`, `E25.2`, `E25.3`, `E26.1`, and `E26.2` could not exercise post-handover change-order gating or handover qualification evidence capture.

5. **`validate --strict` on `ML-WREN` failed with false-positive staleness warning:**
   - `ML-WREN` exited `1` (`ok: false`) with warning: `calc.wren_hold: STALE — recorded input hash 3a89a2dd5172 != current 3a89a2dd5172` (identical hashes reported as not equal!).

## Interface / Polish Friction

6. **CLI `--principals-file` shadowed by `mcp` subcommand:**
   - Passing global `--principals-file <path>` before `mcp` fails with `FR-22.principals_file_required` because the `mcp` subcommand defines its own `--principals-file` flag. Using `SOT_PRINCIPALS_FILE` works around it.
7. **Inconsistent `evidence` argument formats across CLI and MCP:**
   - CLI `propose` / `bind-calc` accept JSON array of `{"kind","ref"}` objects; `governed-reads accept --evidence` takes a plain string (double-encoding JSON if passed); MCP `propose` / `bind-calc` require `"kind:ref"` strings (rejecting objects with `schema_validation_failed`).
8. **`init --v3` manifest vs log `schema_version` mismatch:**
   - New v3 stores have `manifest.json` `schema_version: "3.2"` even though genesis `evt-0005` emits `calculator_qualification.migrated` with `schema_version: "3.3"`.
9. **MCP error envelope includes extra `"tool"` field:**
   - All successful CLI and MCP reads were 100% identical across CP1–CP6; rejected read error envelopes differ only by MCP adding `"tool"`.
