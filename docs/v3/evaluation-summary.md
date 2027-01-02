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

## Phase 5 Slice 1 — Native Spatial Geometry & Deterministic Spatial Checks

### Blind Run 1 (`3503994`)

- **Verdict:** FAIL (22 / 29 events passed, 75.9%)
- **Category scores:** `must_reject` 7/9 (77.8%), `frames` 6/6 (100.0%), `placement` 7/8 (87.5%), `routes` 5/6 (83.3%), `move_review` 6/6 (100.0%), `checks` 5/8 (62.5%), `governance` 4/7 (57.1%), `migration` 0/2 (0.0%), `views` 1/1 (100.0%), `checkpoints` 2/6 (33.3%), `strict validation` PASS (3/3 clean).
- **Security finding (fixed in `v3.0.2`):** An unauthenticated CLI write with `--external-system` succeeded when `--principal-token` was omitted, bypassing external-system principal binding even with governance enforcement enabled. `v3.0.2` closed this fail-open path across the commit gate so governed stores require token-bound authentication and reject unauthenticated external-system writes.
- **Integration-shape defects found:**
  - `spatial check --open-clash-findings` constructed `finding.opened` events with non-schema keys (`summary`, `evidence_sha256`, `evidence_note`) instead of the schema's required `target`, `claim`, and `evidence_artifacts`.
  - `spatial migrate` looked only at `data.cad_geometry` while Phase 4's `cad write` stored `data.geometry_3d`, leaving migrated stores unconverted.
  - `waiver.granted` stored targets under `targets[].subject` while `open_clash_blockers` checked only top-level `target`/`subject`, so granted clash waivers failed to unblock `handover_freeze`.
  - `run_slope_check` pinned `not_applicable` routes before skipping them, causing unrelated reroutes to falsely mark recorded slope checks stale.
  - **Key lesson:** Unit tests that hand-build internal dictionaries can pass while real CLI and gate paths disagree on payload shapes. Real-CLI contract tests were added between runs to exercise the full gate and serialization path.

### Blind Run 2 (`2a606df`)

- **Verdict:** FAIL (25 / 29 events passed, 86.2%)
- **Category scores:** `must_reject` 9/9 (100.0%), `routes` 4/4 (100.0%), `move_review` 5/5 (100.0%), `migration` 2/2 (100.0%), `views` 1/1 (100.0%), `frames` 6/7 (85.7%), `placement` 8/9 (88.9%), `governance` 8/10 (80.0%), `checks` 8/12 (66.7%), `checkpoints` 3/6 (50.0%), `strict validation` FAIL (0 errors, warnings present across stores).
- **Remaining defects found:**
  - `resolve_spatial_limits()` read undocumented ad-hoc requirement keys (`spatial_check`/`category` + raw `tolerance_m`/`min_gap_m`/`min_slope`) instead of the store's standard `requirement.defined` schema (`constraints[]` and `parameters` with unit conversion and per-entity/per-line targeting), so standard physical engineering requirements did not drive spatial checks or trigger staleness on revision.
  - A waiver granted on a `spatial_clash` finding ID cleared the finding check but did not satisfy the live-clash handover check (`open_clash_blockers`), and `waiver list` reported the active spatial-clash waiver as `ready_to_close`.
  - Pairwise `spatial check --target A,B` used OR semantics rather than AND semantics, evaluating and pinning unrelated objects.
  - `validate --strict` treated properly governed, tracked state (waived open findings and properly linked `import_debt`) and spatial-check-only requirement constraint fields as blocking warnings.

### Final Hardening Pass (Unverified by a Blind Run)

Per the two-run stopping rule, no third blind run was executed; the following structural fixes were implemented and verified by real-CLI contract tests only:

- **Standard requirement-driven spatial limits & staleness:** `resolve_spatial_limits()` now reads standard `requirement.defined` `constraints[]` and `parameters` (including layered overrides), converts length units through `sot_pkg.quantities` and slope units to dimensionless ratios, supports per-line and per-entity targeting, and pins contributing requirement IDs in `feature_versions` and `policy_version` so revising a requirement marks dependent checks stale.
- **Finding-ID clash waivers & waiver state:** A waiver granted on a `spatial_clash` finding ID now satisfies both the finding check and the live-clash handover check in `open_clash_blockers`, and `waiver list` keeps waivers covering an active clash or open clash finding in `active` state rather than `ready_to_close`.
- **Pairwise `--target` AND semantics:** `--target A,B` (two or more targets) on `clash` and `clearance` evaluates and pins only pairs where both entities are in the target set; a single `--target A` checks `A` against all other eligible spatial objects.
- **Strict validation governed-state policy:** `validate --strict` reports waived open findings and properly linked `import_debt` as `info` while keeping ungoverned anomalies as blocking warnings, and skips missing-field predicate warnings for spatial-check-only constraint fields.

Remaining limits:

- This final hardening pass has not been verified by a third independent blind run.
- Arc segments in pipe-route clash checks use padded chord capsules (conservative by <1 mm near tangency rather than exact torus intersection).
- Slice 1 covers frames, equipment primitive shapes, nozzles, pipe routes, reserved zones, four deterministic checks, opt-in migration, and stamped Plan/Iso SVG+table views; inline valves/fittings, structural members, supports, operator access zones, hazardous-area separation, and CFD/FEA/pipe-stress geometry bindings are deferred to later slices.

## Governed Reads (v3.2.0)

Governed reads (`§3.12`, `INV-23`) underwent two independent blind evaluation runs across physical engineering multi-store workflows (live governed stores, legacy `v3.1.0` store migration, and handover-frozen stores) exercised through both the CLI and MCP stdio server, followed by a final hardening pass and non-blind regression verification.

### Blind Evaluation Results

- **Blind Run 1 (`9344037`):** **FAIL** — must-reject 8/15 (53.3%), overall events 18/31 (58.1%), checkpoints 1/6, `validate --strict` FAIL on the primary store (clean on the other two). Exposed missing enforcement and surfacing around read-mode gating on unmigrated stores, strict validation on governed-reads metadata, acceptance conflict handling, and compact/envelope parity.
- **Blind Run 2 (`50e4e40`, after Fix Round 1):** **FAIL** — must-reject 13/19 (68.4%), overall events 18/30 (60.0%), checkpoints 1/6; `validate --strict` 3/3 clean (PASS), CLI/MCP read parity and read-only checkpoint integrity PASS. Nearly every missed event traced back to one structural bug: the `approver` role was missing from duplicated role enum lists in `schemas/event.schema.json` and MCP tool schemas, causing `approver` writes to fail `GATE.schema_validation_failed` before governed-reads rules ran. Two secondary bugs also surfaced: `--read-mode baseline:<id>` fell back to live `@head` for entities created after the baseline, and field-scoped calculation bindings against named input sets did not flip `suspect`/`freshness` when a selected field's governing value changed.

### Final Hardening Pass & Non-Blind Regression Verification

Under the stopping rule, no third blind run was executed. The final hardening pass (`b371d5b`) addressed every diagnosed defect structurally:

- **Single role registry (`sot_pkg/role_registry.py`):** Removed hard-coded role `enum` lists from `schemas/event.schema.json` and MCP tool schemas; routed all role lookups and commit-gate role validation (`GATE.unknown_role`) through one canonical registry plus store policy (`governed_reads.acceptor_roles`), and ensured MCP governed-reads handlers forward `role`/`actor` arguments cleanly.
- **Explicit post-baseline entity absence:** `--read-mode baseline:<id>` now returns a structured `absent_from_baseline` record (`exists_in_baseline: false`, empty `data`) across CLI `read`, `governed-reads resolve`, `context-pack`, `query`, and MCP `read`/`governed_resolve` instead of falling back to live `@head`.
- **Field-scoped and whole-entity calculation bindings:** Selector resolution and `data.<field>` hashing now support both `{"id": ..., "fields": [...]}` and `{"selector": ..., "fields": [...]}` forms so governed changes to selected fields mark dependent bindings `suspect`/`not_current` while changes to unselected fields on the same entity do not trigger.
- **Legacy migration baseline deduplication:** Replaying `governed_reads.migrated` now skips duplicate baseline-inferred acceptances when an earlier `baseline.signed` event already recorded that baseline's acceptance, preventing spurious `conflicted` fields on migrated `v3.1.0` stores.
- **CLI/MCP polish:** Schema failures on CLI and MCP `propose` name the offending field path(s), and CLI `read --principal-token` derives the acting role from the token-bound principal when `--role` is omitted.

**Post-hardening regression re-runs (explicitly non-blind, `b371d5b`):** Re-running both evaluation suites through the public CLI and MCP after hardening scored **15/15 must-reject, 31/31 overall events, 6/6 checkpoints, 3/3 `validate --strict` clean** on the Run 1 suite and **19/19 must-reject steps, 30/30 overall events, 6/6 checkpoints, 3/3 `validate --strict` clean** on the Run 2 suite. Because both suites and keys had already been inspected, these results confirm regression fixes rather than blind generalization.

### Key Lesson

Duplicated configuration lists (role enums maintained separately in JSON schemas, MCP tool definitions, and store defaults) and integration seams between CLI, MCP, commit gate, and replay were the primary source of blind-run failures—not the underlying governed-reads state model. Eliminating duplicated lists in favor of a single registry and exercising every spec role through both CLI and MCP contract tests closed the failure class structurally.

### Remaining Limits

- Neither the final hardening pass nor the migration baseline-deduplication fix has been verified by a third independent blind run; the 100% re-run scores above are non-blind regression checks.
- Passing `--input-set @head` to `bind-calc` currently raises `KeyError: '@head'` (bindings should target a named input set created via `input_set.defined`); logged to the backlog.
- Normalization of `unit: null` alongside typed quantity dictionaries remains in the backlog.

Scenario-level test material and detailed evaluation reports are kept in a separate development repository.

---

## Calculator Qualification & Shared Calculator Versions (§3.13, INV-24)

Two independent blind evaluations were run against fresh physical engineering scenarios exercising shared calculator libraries, version immutability, independent human qualification, project adoption and rollback, validity envelopes, live withdrawal checks, handover qualification evidence, offline replay, CLI/MCP parity, and legacy v3.2.0 migration.

### Blind Run Results

| Run | Mode | Commit | Overall Events | Must-Reject Steps | Checkpoints | Strict Validation (`validate --strict`) | Verdict |
|---|---|---|---:|---:|---:|---|---|
| Run 1 | Blind | `7489f0c` | 19 / 30 (63.3%) | 24 / 38 (63.2%) | 1 / 6 | 4 / 5 clean | **FAIL** |
| Run 2 | Blind | `8951ed3` | 27 / 30 (90.0%) | 37 / 38 (97.4%) | 4 / 6 | 2 / 8 clean | **FAIL** |

- **Post-Run-1 fixes (`8951ed3`):** Unified the verification/approval subject registry, wired `INV-24` provenance checks and `--working-basis` rules into `fact.accepted`, scoped handover freeze checks to the governing closure, consolidated input hashing and explicit selectors, bumped `schema_version` to `3.3`, unified evidence parsing, and added rollback history and library hash-chain integrity checks.
- **Post-Run-2 final hardening pass (`ae64f2d` / `277d6d4`):** Scoped `fact.accepted` provenance checks strictly to the target field's own derivation (including `sources[*]` provenance entries); excluded a binding's own derived output fields (and transitive downstream outputs) from its whole-entity input hash and suspect triggers while keeping unrelated-field changes stale/suspect; propagated binding `stale`/`suspect` status and rerun proposals onto entity field governed reads; wired `read baseline.<id>`, `baseline list` signatures/qualification evidence, and `calc-qual show` `adoption_history`/`change_order_ref`; and separated `[info:*]` notices into `validate --json`'s `info` array so they never appear in `warnings` or fail `--strict`.

### Non-Blind Post-Hardening Regression (`277d6d4`)

> **Non-blind:** Re-running both evaluation suites through the public CLI and MCP after hardening is a regression check after reading both scenarios and keys, not a third blind evaluation.

- **Run 1 suite (non-blind):** **30 / 30 overall events (100%)**, **38 / 38 must-reject steps (100%)**, **6 / 6 checkpoints**, 0 self-invalidation warnings (3 / 5 stores exit 0 on `validate --strict`; the other 2 carry only legitimate `STALE (calculator_version_adopted)` warnings on un-rerun bindings after new version adoptions).
- **Run 2 suite (non-blind):** **29 / 30 overall events (96.7%)**, **38 / 38 must-reject steps (100%)**, **5 / 6 checkpoints**, 0 self-invalidation warnings (4 / 8 stores exit 0 on `validate --strict`; the remaining stores carry only legitimate `STALE (calculator_version_adopted)` warnings on un-retired bindings from a rolled-back version and a post-handover adoption without rerun).

### Recurring Lesson

Across both governed reads and calculator qualification, the dominant failure mode was **older gate rules and duplicated lists intercepting new rules**—older subject-existence checks, separate evidence/provenance parsers, entity-wide provenance scans, and legacy validation warning buckets firing ahead of or overriding the new `INV-24` invariants. Consolidating onto shared helpers and testing every rejection path through both CLI and MCP closed these interactions structurally.

### Remaining Limits

- The final hardening pass has been verified by contract tests and non-blind regression on both suites, not by a third independent blind evaluation.
- Whole-entity `id:<entity>` selectors still mark a binding stale or suspect when an unrelated field on the same entity changes; field-scoped selectors (`{"selector": "id:<entity>", "fields": [...]}`) are the recommended form for physical engineering stores.
- `validate --strict` continues to fail when active (un-retired) bindings remain `STALE (calculator_version_adopted)` after adopting a newer calculator version or rolling back without retiring superseded bindings or completing reruns.

---

## v3.4.0 Release-Decision Campaign (9 Blind Runs: CORE Stable, Multi-Case Experimental)

Nine independent blind evaluation runs were executed on `v3/multi-case` (each with Phase 1 blind logs committed and pushed before opening the SHA-256-verified answer key). Detailed per-run reports and an index are archived in `agent-SoT-dev` under `evaluations/multicase-run1` through `evaluations/multicase-run9`.

### Security-Miss Trajectory & Key Milestones

| Run | Scenario | Commit | Overall Events | Must-Reject Refused | Security Misses | Outcome |
|---|---|---|---|---|---|---|
| 1 | LM (initial v3.4) | `ada808b` | 10/30 (33.3%) | 34/44 (77.3%) | Multiple | Exposed early migration, category, and authority gaps |
| 2 | Tamberly Paper Mill | `f3cbf02` | 15/30 (50.0%) | 59/69 exact (85.5%) | 1 (`review.checked`) | External export gate 8/8 PASS; exposed `review.checked` sign-off gap |
| 3 | Hawthorn Dairy | `17847bb` | 11/30 (36.7%) | 63/81 exact (77.8%) | 2 (`waiver.*`) | Motivated the unified 7-stage commit-gate pipeline & default-deny family sign-off registry |
| 4 | Alderbrook Cold Storage | `b509f29` | 23/30 (76.7%) | 99/101 (98.0%) | 1 (`E16.3` stale envelope) | Sign-off registry held; closed stale pre-retirement envelope acceptance |
| 5 | Redstone Springs Geothermal | `abb2c21` | 24/30 (80.0%) | **103/103 (100%)** | **0** | First 0-security-miss run; fixed `cases run` fresh-result invalidation |
| 6 | Blackridge Pumped-Storage | `fa70f47` | 25/30 (83.3%) | **104/104 (100%)** | **0** | Zero security misses; tightened unit/usability & envelope rules |
| 7 | Clearwater Ridge Waterworks | `935e203` | 14/30 (46.7%) | 90/104 (86.5%) | 1 class (handover default) | Defaulted `--freeze-kind handover` to `--change-control enforce`; fixed `op: "rule"` & mixed selectors |
| 8 | Ironwood Steelworks | `7e15544` | 23/30 (76.7%) | **104/104 (100%)** | **0** | Exposed `baseline:` / `governing` / `head` read-semantics bugs; backported to `main` in **v3.3.5** & **v3.3.6** |
| 9 | Redcliff Cement Works | `de71c54` | **CORE:** 15/18 verbatim (18/18 excl. harness); **MC:** 3/12 | **CORE:** **66/66 (100%)**; **MC:** 36/38 | **0 CORE** (2 MC product misses) | **CORE PASS (0 security, 0 product misses); MULTICASE FAIL -> gated as experimental** |

### Release Decision & Read-Semantics Backports

- **CORE cleared as stable in v3.4.0:** At Run 9 (Redcliff Cement Works), all CORE subsystems—irreversible store-level test mode, human-only external document export with clean bodies and manifests, the unified 7-stage commit-gate pipeline and default-deny family sign-off registry, governed reads, handover freeze enforcement, and review/usability fixes—recorded **0 security misses and 0 product misses** (3 harness-only misses backed by command-deviation evidence, 66/66 must-reject probes refused with `Δ=0`, and 5/5 CORE stores clean on `validate --strict`).
- **Read-semantics bugs patched on `main` (v3.3.5 & v3.3.6):** Blind Run 8 surfaced calculation-binding read-semantics defects (`baseline:<id>` returning head values, `governing` returning unaccepted results, `head` omitting `provisional`, omitted `read_mode` bypassing governing suppression, and rebound unaccepted results overwriting accepted values on governing reads). All were fixed and released immediately on `main` in **v3.3.5** and **v3.3.6** and verified clean in Run 9.
- **Multi-case gated as experimental:** Multi-case operating envelopes failed Run 9 with confirmed product defects (un-normalized override units passed to external calculators in `cases run`, missing `kW`→`MW` envelope unit conversion, `@cases` selector failure in `recompute`, empty dynamic case sets not triggering `missing_declared_inputs`, out-of-envelope `approve` not rejected, and empty `pending_proposals` on governing reads after per-case rerun). Per the pre-committed release rule, v3.4.0 disables multi-case writes by default (`EXPERIMENTAL.feature_not_enabled`) until a human admin opts in via `store enable-experimental --feature multicase`, marks multi-case read outputs with `experimental: true`, and tracks all open defects in `docs/known-gaps.md`.
