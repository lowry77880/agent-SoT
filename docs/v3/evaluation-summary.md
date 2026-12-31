# v3 Evaluation Summary

agent-SoT v3 Slice 1 (controlled-source registration, requirement extraction, and source-revision diff) was evaluated in three independent blind revision tests using a real public physical engineering design basis with seeded changes. Each test used a fresh revision written by a separate agent with a hidden answer key; detections were recorded before the key was opened.

| Test | Code | Surfaced by tool alone | Silent (never surfaced) | Found by tool plus agent review |
| --- | --- | --- | --- | --- |
| Rev B | first build | 13/16 | 3 | 16/16 |
| Rev C | after first fix round | 11/18 | 7 | 18/18 |
| Rev D | after whole-document diff rework | 20/20 | 0 | 20/20 |

The first two tests showed a design flaw: the diff only watched text that a stored requirement already quoted, so edits elsewhere, including deleted obligations, went silent. The rework registers every clause of a controlled source and compares all of them, so any text change surfaces; changes that touch no requirement must be dispositioned by an agent before a requirements baseline can be set.

Rev D still failed three strict metrics (changed-flag recall 91.7% vs 95% target, precision 84.6% vs 90%, one false proof-suspect flag). The tool classified 17 of 20 changes exactly. Known limits from Rev D:

- Multi-line PDF table rows can be split during parsing, so an equivalent unit conversion in such a row appears as a deletion plus a new clause instead of a unit change on the same requirement.
- Footnotes under tables are parsed as table rows, which disables reword detection for them.
- Removing hedge wording (for example "it is likely that") is surfaced on the right clarification query but classified as a reword rather than a substantive change.

All governance checks passed in Rev D: only a human can agree, delete, or close a clarification query; tombstoned requirements are immutable; generated documents cannot be registered as sources; and the requirements baseline is blocked while uncovered changes remain open.

## Slice 2: P&ID connectivity, layout stability, stamped views, since-last-viewed

Slice 2 was evaluated with two independent blind scenarios, each a different small process unit with 19–22 plain-language change requests and a hidden answer key written by a separate agent. Drawing appearance was not a pass criterion; the tests scored the Source of Truth behavior.

| Run | Code | Result | What failed |
| --- | --- | --- | --- |
| Scenario 1 | first build | Fail | No way to remove an object; milestone labels missing from rendered stamps; strict-validation noise |
| Scenario 2 | after fix round | Fail | A contributor agent removed an object despite a project rule requiring human sign-off (the new removal action was not mapped into project policy); batch removals depended on operation order; residual validation warnings |

In both runs every invalid request was rejected, attribute edits never moved anything on the drawing, render-fit tasks were raised correctly, version stamps went stale exactly when they should, and "changes since this person last viewed" matched the store exactly.

The scenario 2 failures were fixed afterward: every event type is now mapped to a project-policy action, with a structural test that fails if a new event type is added without a mapping; batches validate only their final state, all or nothing, regardless of order; generated and administrative events follow a documented evidence rule. The exact scenario 2 attack (contributor agent removal under a human-sign-off rule) was rerun and is rejected, both directly and inside a batch, and also for a self-asserted admin without a human token. No third blind scenario was run.

## Phase 3: Lifecycle, asset continuity, findings, regulator approvals, and handover

Phase 3 (lifecycle stages and option-set down-selection, asset continuity across tag rename/replacement/rerate/decommissioning, inspection findings with reviewer separation of duties, regulator approval conditions and expiry, two-party handover freeze, post-freeze change orders, and controlled-source revision impact) was evaluated in two independent blind physical engineering lifecycle scenarios written by a separate agent with hidden answer keys.

| Run | Code | Result | Key scores & what failed |
| --- | --- | --- | --- |
| Run 1 | first build | Fail | 13/26 checks passed. Phase 3 CLI subcommands were missing from top-level help; asset rename mutated historical v1 tags and fuzzy alias lookup returned wrong assets; rerate had no event type; handover freeze blocked post-freeze operational records and source revisions; strict validation had warnings |
| Run 2 | after first fix round | Fail | Must-rejects 3/6, certs 4/4, findings 4/4, other 14/18, checkpoints 3/6, strict validation failed (0 errors, 3 warnings). Superseded/revoked approvals stayed unsettled and blocked freeze; rerate calc suspicion was hidden in `query --kind binding` and `check-stale`; unresolved `bind-calc --input` selectors hashed empty dicts; inline approval conditions and option-set items silently ignored unknown keys; `as_operated` readings outside design tolerance triggered `validate --strict` warnings; generic `pid edit` / `entity.revised` could bypass `stage.transitioned` human-only control on `lifecycle_stage` |

In Run 2, replacement certificate gating (4/4) and inspection finding lifecycle with independent human reviewer acceptance (4/4) passed cleanly.

A final hardening pass after Run 2 addressed the Run 2 defects with structural tests (unverified by a third blind run, per the two-run stopping rule):

- **Approval supersession & settlement:** `unsettled_approvals()` treats `superseded` and `revoked` approvals as settled, and registering a replacement approval with `supersedes` settles the prior approval (including `amend_required`) so handover freeze is unblocked.
- **Calc suspicion visibility & selector validation:** `query --kind binding (--full)` and `check-stale` surface `suspect`, `suspect_reason`, and `freshness: "suspect"` after a rerate; `bind-calc --input` documents selector syntax and rejects explicit selectors that resolve to zero items.
- **Strict approval/option-set creation:** Added `approval create` and `option-set create` CLI commands and rejected unknown keys in `approval_conditions[]` and `option_set.options[]` (requiring `id`).
- **Operational divergence handling:** `as_operated` readings outside design tolerance are reported under `status alerts` (`operational_divergences`) rather than failing `validate --strict`.
- **Structural governance-bypass prevention:** Generic `entity.revised` (including `pid edit`) is blocked from writing `lifecycle_stage` or any field controlled by a dedicated human-only v3 event, backed by a structural test over every registered controlled field.
- **Operability improvements:** Added `init --v3`, entity-kind filtering on `query --kind`, CSV support on `asset replace --required-certs`, multi-party `change-order approve`, inline JSON artifact support on `asset decommission --signoff-evidence`, `policy_sod`/`policy_admins` help text on `policy update`, and global `--as-of`.

Remaining limits:

- This hardening pass has not been tested against a third independent blind scenario.
- Approval condition evaluation checks single-field scalar/quantity comparisons on target entities; compound multi-entity or temporal regulatory conditions require an explicit human disposition.
- Historical `--as-of` event dating is optional and caller-supplied; it does not enforce monotonic wall-clock ordering against prior events.

Scenario-level test material and detailed evaluation reports are kept in a separate development repository.
