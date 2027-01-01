# Blackridge Pumped-Storage (Run 6 / multicasef) — Blind Execution Friction Log (Phase 1)

1. **`case_set.updated` rejects agent contributor (`E12.1a`, `E12.2a`) while `case_set.defined` allows it (`E03.1`, `E09.5a`):**
   - Alder (agent contributor) was allowed to define explicit case set `cset.exp_cmp` (`E09.5a`), but updating `cset.exp_cmp` via `case-set update` / MCP `case_set_update` (`E12.1a`, `E12.2a`) was rejected with `FR-22.human_principal_required` (`INV-25.case_governance_requires_human`).
   - Because `E12.2a` was rejected, `case.a-peak` remained in `cset.exp_cmp`, and when `E19.3b` edited `case.a-peak` to 80 m3/s, `calc.exp_unit` became stale, leaving 1 strict-validation warning on `BR-PLANT` (`calc.exp_unit: STALE`).
   - Additionally, in `E12.1c`, `governed-reads accept calc.exp_unit --field result --operating-case case.m-min` succeeded even though `case.m-min` was never added to `cset.exp_cmp` and never had a run recorded on `calc.exp_unit`.

2. **`calculator.deprecated` in test-mode store `BR-TRAIN-INIT` (`E21.9`):**
   - When agent qualifier Heron attempted to self-deprecate its own authored `calculator:tr_hydro 1.0.0` in test-mode store `BR-TRAIN-INIT`, the gate rejected it with `FR-22.human_principal_required` ("requires a token-bound human principal, got agent 'heron'") rather than `INV-24.self_qualification_forbidden` (or allowing non-author agent deprecation in test mode). Self-deprecation was still blocked (0 mutations).

3. **`review.tr_sheet` transition from `Checked` to `Issued for Review` (`E22.8` → `E22.9`/`E22.10`):**
   - `review approve` requires the deliverable to be in `Issued for Review` (via `review issue --for-review`), not merely `Checked`. In `E22.8`, advancing `review.tr_sheet` to `Checked` without `--for-review` caused `review approve` to fail with `FR-29.invalid_transition` before reaching the `FR-29.same_checker_and_approver` check. Adding `review issue --for-review` after `E22.8b` allowed `E22.9a` to trigger `FR-29.same_checker_and_approver` and `E22.10a`/`b` to complete cleanly.
   - Also `review assume accept` takes positional `assumption_key` (`assumptions[0]`), not `--key`.

4. **MCP `bind-calc` mixed-case selector syntax (`E09.4.bind`):**
   - Passing a raw dict `{"selector": "...", "rationale": "..."}` inside the MCP `bind-calc` `input` array failed with `RULE.bad_selector`; it requires JSON-encoded strings inside the array (matching CLI `--input '{...}'`).

5. **MCP `propose` / `bind-calc` default actor mismatch when `actor` is omitted from tool arguments:**
   - Even when `--principals-file` and `--principal-token` are passed to `sot.py mcp`, omitting `"actor"` from MCP `propose` or `bind-calc` arguments causes the tool to default `actor` to `"<role>.agent"`, triggering `FR-22.identity_binding` instead of inheriting the token-bound actor.

6. **Calculator execution protocol (`inputs` vs `selected_inputs`):**
   - `cases run` passes resolved inputs under `inputs` on stdin, while single-case `recompute` passes them under `selected_inputs`. Also `init --calcs-dir` requires a relative path inside the store root, so thin wrappers in `<store>/calcs/` importing the external calculator files were needed to keep the canonical `.py` files outside all stores.

7. **`input_set.defined` requires `admin`/`reviewer` role:**
   - Contributors cannot create new input sets (`FR-22.authority_role_denied`); an admin (Claire Bennett, or Osprey in test-mode `BR-TRAIN`) must define input sets before contributors bind calculations in them.

8. **`view.defined` requires `--input-set` flag and a builtin renderer name (`agent_brief`, etc.):**
   - `view.defined` rejects `"renderer": "markdown"` and requires `--input-set` at the event envelope level.
