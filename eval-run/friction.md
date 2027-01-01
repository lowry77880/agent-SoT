# Blind Evaluation Friction Log (v3.4.0 Run 2)

1. **Single-role token binding in `principals.json`:** Each token entry supports only a single `role` string (not a `roles` list). A dual-role human principal like Nora Quill (`qualifier` + `reviewer`) cannot exercise both roles with one token (`FR-22.identity_binding`).
2. **Non-built-in engineering units:** `kJ/kg`, `kg/min`, and `t/h` are not built-in units and require `sot.py define-unit` before creating equipment or case overrides using them.
3. **`input_set.defined` requires `admin`/`reviewer`:** A `contributor` cannot create a new input set before `bind-calc`, requiring an admin to pre-define input sets.
4. **MCP `bind-calc` lacks `case_set` and `envelope_rules`:** Binding a multi-case calculation over MCP (E07.4) requires falling back to `propose` (`calc.bound`). Similarly, MCP `cases_run` lacks `change_order`.
5. **`recompute` crashes on input sets with multi-case/selector bindings:** Running `recompute -s set-economics` crashed with `exit=7 INFRA.unexpected_error: AttributeError: 'str' object has no attribute 'get'`, leaving single-case downstream calcs (`calc.cost_idle`, `calc.pm6_spread`) stale.
6. **`propose --batch` input format:** `--batch` expects inline JSON/JSONL rather than a bare file path, with a parse error that doesn't mention needing inline JSON or `@file`.
7. **Legacy `approval.recorded` vs `approval.dispositioned`:** Closing a condition on a legacy `approve --decision conditional` event via `approval.dispositioned` fails with `INV-09.unknown_approval` because `approval.dispositioned` expects a regulator approval entity rather than an `approval.recorded` event ID.
8. **Migrated cases in `cases migrate --apply` start inactive/unrunnable:** After `cases migrate --apply` in `TP-OLD`, `cases run calc.pm2` executed 0 cases (`executed: [], skipped: []`), leaving `calc.pm2` envelope incomplete.
