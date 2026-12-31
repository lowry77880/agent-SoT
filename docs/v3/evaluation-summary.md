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

## v3 Phase 4 — External-System Adapters, Bound Models, 3D Geometry & Brownfield Round-Trip

Two independent blind runs evaluated Phase 4 on physical engineering scenarios covering external-system role enforcement (Role `(a)/(b)/(c)`), bound external models, client-mandated CAD policy, store-owned 3D/plot-plan geometry, brownfield `import_debt`, and `roundtrip diff`.

### Blind Run 1 (`5e64e95`)

- **Verdict:** FAIL (17 / 30 events passed, 56.7%)
- **Category scores:** `must_reject` 5/7 (71.4%), `role` 4/7 (57.1%), `binding` 6/10 (60.0%), `cad_policy` 2/4 (50.0%), `geometry` 3/3 (100.0%), `brownfield` 3/7 (42.9%), `checkpoints` 0/6 (0.0%), `strict validation` FAIL (4 warnings).
- **Defects found:**
  - External-system identity was read from event payloads rather than bound to an authenticated principal, allowing role checks to be bypassed on generic write commands.
  - Open `import_debt` and suspect bound external-model results did not propagate provisional status downstream, and model-hash re-registration did not cascade suspicion.
  - `roundtrip diff` lacked PDF text extraction, dropped unstructured prose clauses, and did not separate explicitly excluded non-engineering items from lost content.
  - `external_systems` was missing from `KNOWN_MANIFEST_KEYS`, causing `validate --strict` warnings.
  - Multiple CLI friction points (`policy_admins` on `approve policy.authority`, custom sections dropped by `policy show`, empty `output_map` rejected on verification-only bindings).

### Architectural Fix Between Runs

- **External systems are token-bound principals:** Registered external systems authenticate via token-bound identities carrying `external_system` in the principals registry. Every write made under that identity passes through Role `(a)/(b)/(c)` gate checks across CLI and MCP commands; `external_system` is derived from the authenticated principal and payload spoofing is rejected.
- Added multi-root provisional propagation (open `import_debt`, suspect/provisional bound models, and model-hash changes), stamped-value drift comparison, PDF text extraction with non-dropping prose clause scoring and separate `modeled`/`debt_held`/`excluded`/`lost` counts, and `external_systems` in `KNOWN_MANIFEST_KEYS`.

### Blind Run 2 (`abb8dc6`)

- **Verdict:** FAIL (24 / 30 events passed, 80.0%)
- **Category scores:** `must_reject` 7/7 (100.0%), `role` 8/8 (100.0%), `binding` 6/6 (100.0%), `cad_policy` 5/6 (83.3%), `geometry` 1/3 (33.3%), `brownfield` 5/8 (62.5%), `checkpoints` 3/6 (50.0%), `strict validation` PASS (0 errors, 0 warnings).
- **Remaining defects found:**
  - `import_debt` provisional propagation was entity-level rather than field-scoped (`entity.field`), over-attributing roots across unrelated fields on the same physical engineering asset and blocking selective clearing.
  - `roundtrip diff` split wrapped PDF prose lines into multiple clauses and counted repeated per-page title-block/header/footer lines in body recovery totals.
  - `ext-model push --input-set <baseline>` silently pushed `null` for mapped inputs absent from an earlier baseline, `bind-calc --input-set @head` was unsupported, and `check-stale` hashed `{}` for baselines predating bound entities.
  - Role `(c)` `stage-write --stage as_operated` lacked `--source-pointer` and rejected updates alongside preserved design stages; `simulate --commit` did not inherit `actor` from `--principal-token`.
  - No generic stamped `view render-v3` class existed for store-owned 3D/plot-plan geometry, and `view.defined` `select` rejected calc binding IDs.
  - `status alerts` did not honor global `--as-of`, and `baseline.signed`'s `baseline` policy-action requirement was undocumented.

### Final Hardening Pass (Unverified by a Blind Run)

Per the two-run stopping rule, no third blind run was executed; the following fixes were implemented and covered by unit and structural tests only:

- **Field-scoped provisional roots:** `import_debt` roots, bound-model outputs, and dependency edges now scope at `entity.field` (with entity-level fallback when no field is given), so calcs and deliverables inherit only roots on fields they actually read and clear selectively as those roots reconcile.
- **PDF round-trip scoring:** `roundtrip diff` joins wrapped PDF prose lines into whole sentences/clauses, deduplicates repeated per-page title-block/header/footer lines out of body counts, and reports `title_block` items separately.
- **No silent nulls on push / live-head bindings:** `ext-model push --input-set <baseline>` rejects missing or null mapped inputs explicitly; `bind-calc --input-set @head` resolves live head state; `check-stale` avoids hashing `{}` for baselines that predate bound entities.
- **Role `(c)` `stage-write` & `simulate` principal actor:** Added `--source-pointer` to `stage-write`, allowed Role `(c)` `as_operated` writes alongside unchanged design stages, and wired `simulate --commit` to inherit `actor` from `--principal-token`.
- **Store-owned geometry rendering & view selectors:** Added the stamped `geometry_layout` class to `view render-v3`, documented all supported classes in `--help`, and accepted calc binding IDs in `view.defined` `select`.
- **Operational ergonomics:** Wired `status alerts` to honor global `--as-of` and documented the `baseline` policy action required for `baseline.signed` co-signers in runbook §9.

Remaining limits:

- This final hardening pass has not been verified by a third independent blind run.
- `roundtrip diff` PDF prose joining and title-block deduplication rely on `pdftotext` text extraction and heuristic line-wrap/repeat detection; scanned/image-only PDFs (requiring OCR) and multi-column or complex drawing callout layouts are out of scope.
- `geometry_layout` renders a plain stamped tabular summary of store-owned `geometry_3d` coordinates and attributes; full 3D/CAD graphical drawing rendering is out of scope.
- External model adapters are verified against a deterministic fake simulator rather than live proprietary physical engineering simulators.

Scenario-level test material and detailed evaluation reports are kept in a separate development repository.
