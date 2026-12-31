# Governed Reads Blind Evaluation — Friction, Bugs & Doc Gaps (Phase A)

1. **Legacy `v3.1.0` store cannot run `governed-reads migrate --apply` (or emit governed-reads events) due to stale per-store `schemas/event.schema.json`:**
   - DH-720 was created with `v3.1.0` and opened with `9344037`.
   - `governed-reads migrate --apply` (E26), as well as E20, E21, E22, E25, and E27, ALL failed with `GATE.schema_validation_failed` (`schemas/event.schema.json: 1 schema violation(s)`) instead of `INV-23.not_migrated` (for E20–E22), `FR-22` (for E25), or succeeding (for E26–E27).
   - Neither `docs/v3/spec.md` §3.12 nor `docs/v3/slice1-runbook.md` §11 mentions needing `upgrade-schemas` before `governed-reads migrate --apply`, and `migrate --apply` does not auto-upgrade or bypass the stale copied event schema.

2. **Post-handover `fact.accepted` does NOT enforce approved `change_order` (E29 & E30):**
   - In DH-760, after `baseline.dh760_handover` (`freeze_kind: handover_freeze`) was signed by both `owner` (Ruth) and `client` (Mara), E29 accepted `secondary_pressure = 6.5 bar` with NO change order (`evt-0010`, exit 0), and E30 accepted `6.5 bar` citing an UNAPPROVED `change_order.dh760_a` (`evt-0012`, MCP ok).
   - Spec §3.12 explicitly promises `INV-23.change_order_required_after_handover`, which never fired.

3. **Signed baseline does NOT supply governing value for unaccepted field (CP1 `eq.expansion_v743.precharge_pressure`):**
   - Spec §3.12 states: "A signed baseline supplies the governing value for each field it froze until an approved change replaces that field."
   - After `baseline.dh740_a` (`internal_gate`) was signed by Ruth and Mara in E02, `eq.expansion_v743.precharge_pressure` still resolved to `value: null, status: "candidate-only", governing_source: null`.

4. **Migration dry-run preview infers acceptance from `rejected` and `conditional` `approval.recorded` events (E24/CP5):**
   - In DH-720, `eq.well_w725.flow` had a `rejected` decision (30 m3/h, `evt-0014`) and a `conditional` decision (35 m3/h, `evt-0016`, "Pending a pumping test").
   - `governed-reads migrate` (dry-run preview) listed BOTH `evt-0014` and `evt-0016` under `inferred_acceptances` instead of treating rejected/conditional approvals as non-governing / `migration_debt`.

5. **`changed_since_last_issue` stays `false` on live `display-item` after governing value changes (CP3):**
   - After `view.dh740` Rev A pinned `header_pressure = 8 bar` and E06 accepted `9 bar`, `governed-reads display-item view.dh740 header_pressure` returned `value: 9 bar` with `changed_since_last_issue: false, previous_issued_value: null` (on both first and second view).
   - Additionally, `display-item` did not apply the classified unit (`kPa`) or precision (`0`) from `consumer.classified` unless passed explicitly on the CLI.

6. **`query` and `context-pack` omit `governed_fields` / `pending_proposals` (CP2):**
   - While `read` and `batch-get` return `governed_fields` with `pending_proposals`, `query` and `context-pack` return only the governing value in `data` without inline `pending_proposals` or `governed_fields`.

7. **Calculation bindings report `STALE` immediately and `validate --strict` fails on DH-740:**
   - All 5 calculation bindings in DH-740 (including `calc.pump_power` whose input `eq.pump_p741` never changed, and `calc.exchanger_dp_rev2` bound after E06) show `freshness: "stale"` and `suspect: false`, causing `validate --strict` on DH-740 to exit 1 with 5 `STALE` warnings plus 1 `[INV-14.provisional]` warning.

8. **Typed quantity `unit` field is `null` in resolver output:**
   - Resolved fields return `value: {"v": 8, "unit": "bar"}, unit: null` instead of hoisting `unit: "bar"` (same in `pending_proposals[]` and `pinned_items`).

9. **MCP surface gaps / doc notes:**
   - MCP `read` tool schema does not expose `read_mode` (callers must use `governed_resolve` instead).
   - No `governed_dispose` MCP tool exists (dispose is CLI-only).
   - `view.dh740` Rev B (`issue-view`) only pinned the 2 `display_only` items (`header_pressure`, `header_temp`) in `pinned_items`, omitting the 3 `judgement` items that were passed in `--items` (whereas Rev A pinned all 5 — wait: in Rev B `pump_flow` wasn't reclassified yet, and all 3 judgement items were omitted).
