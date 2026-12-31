# Blind Tester Friction & Doc/Behavior Discrepancies (govreadsb)

1. **Critical structural mismatch — `role: "approver"` rejected by `schemas/event.schema.json`:**
   - **Docs (spec §3.12 & runbook §11):** Explicitly state that `governed_reads.acceptor_roles` defaults to `["approver", "admin"]` and `governed-reads migrate --apply` requires human `admin`/`approver` authority.
   - **Behavior:** Every write event submitted by a principal registered with `role: "approver"` (Dario Kovac) is rejected at the commit gate with `GATE.schema_validation_failed` (`schemas/event.schema.json: 1 schema violation(s)`) before governed-reads rules even run. This broke 10 events in the scenario (E02.1, E02.2, E05, E12.2, E16.3, E17, E22.1, E24, E27.2, E28.3) and caused downstream cascades in E21, E29, and E30.
   - **Also:** MCP `propose`, `read`, and `query` tool schemas list `role` enum as `["admin", "contributor", "reviewer", "observer", "system"]`, omitting `"approver"`.

2. **`read --read-mode baseline:<id>` returns entities created AFTER the baseline:**
   - At CP2, `sot.py read eq.ground_g319 --read-mode baseline:baseline.sr310_ifd` returned `result.data.frost_depth = 1.35 m` even though `eq.ground_g319` (as well as `eq.bypass_b320` and `eq.station_s330`) was created in E07 *after* `baseline.sr310_ifd` was created and signed in E06.

3. **Calculation bindings did not flip `suspect: true` / `freshness: "stale"` when governing input changed:**
   - When `calc.cooler_design` and `calc.pressure_note` were bound with field-scoped selector `{"id": "eq.compressor_k311", "fields": ["discharge_pressure"]}` against `--input-set baseline-v1`, accepting a new governing `discharge_pressure` (6.95 MPag in E21) changed `live_input_hash` (`live_freshness: "not_current"`), yet `read calc.cooler_design` and `check-stale` still reported `suspect: false` and `freshness: "fresh"`.
   - Furthermore, `bind-calc --help` documents `--expect entity_id:field`, which triggers `missing expected inputs` warnings in `validate --strict` when entities live at `@head` rather than pinned inside `baseline-v1`.

4. **CLI `read` fails with `FR-22.identity_binding` if `--principal-token` is passed without matching `--role`:**
   - `sot.py read` defaults `--role` to `observer`. If a caller passes `--principal-token` for a `contributor` principal without also repeating `--role contributor`, `read` rejects with `FR-22.identity_binding` instead of defaulting to the token-bound principal's role.

5. **CLI vs MCP error envelope output stream difference:**
   - On rejection (e.g., `INV-23.not_migrated`), CLI writes the JSON error object to `stderr` with empty `stdout`, while MCP returns the JSON error object in the tool's text content. Both carry the same `rule_code`.

6. **MCP `propose` `evidence` format vs CLI:**
   - MCP `propose` accepts `evidence` as `string[]` (`["note:REF"]`), not `{kind, ref}[]` objects; passing objects triggers a generic `GATE.schema_validation_failed` without naming the offending field.

7. **`sot.py approve --conditions` in v3.1.0 stores JSON as a raw string:**
   - In v3.1.0, passing a JSON array to `sot.py approve --conditions` stores it as a serialized string rather than a JSON list in `approval.recorded.payload.conditions`; recording a structured list requires `propose --type approval.recorded --payload ...`.
