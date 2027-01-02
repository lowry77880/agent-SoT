> *Detailed engineering changelog. For a visitor overview of the data architecture, start with [`README.md`](README.md).*

# Changelog

All notable changes to `agent-SoT` are documented in this file.

## [3.4.0] - 2027-01-01

CORE ships as **stable** (0 security misses and 0 product misses in Blind Run 9, Redcliff Cement Works); Multi-Case Operating Envelopes ship as **experimental** behind human-admin opt-in.

### Added (CORE — Stable)
- **Unified 7-Stage Commit-Gate Pipeline & Family Sign-Off Governance:** All CLI, MCP, and atomic batch writes execute through one fail-closed 7-stage pipeline (`sot_pkg/gate_pipeline.py`) backed by a default-deny family sign-off registry (`sot_pkg/signoff_registry.py`) and protected payload key checks.
- **Store-Level Test Mode (`INV-26`, FR-22) & External Release Path:** Irreversible `store.test_mode_declared` (`store declare-test-mode` or `init --v3 --test-mode`) permits agent sign-offs stamped with `principal_type: "agent"` and `test_mode: true` while preserving separation of duties, watermarking internal renders (`TEST MODE`), and marking handover freezes `test_only: true`. Human-only `view export --external` / MCP `view_export_external` records `view.exported_external` with clean watermark-free document bodies and SHA-256-verified manifests.
- **Unified Calculator Input Contract, Review Decisions & Usability Fixes:** Single canonical calculator input payload (`inputs` with deprecated `selected_inputs` alias) plus missing-declared-inputs guard; validated review decision values with actionable hints; default `--change-control enforce` on `--freeze-kind handover`; consistent rejection rule codes and CLI help polish.
- **Burned-Scenario Acceptance Suite:** Encoded blind evaluation scenarios in `tests/acceptance/` and wired them into CI across Python 3.10–3.13.

### Added (Experimental — Opt-In Only)
- **Multi-Case Operating Envelopes (`INV-25`, §3.14 — Experimental):** Sparse acyclic `operating_case` overrides, dynamic/explicit `case_set` membership, `cases run`/`cases envelope`, cross-input-set calculation selectors, and `cases migrate`. Disabled by default (`EXPERIMENTAL.feature_not_enabled`); a human admin must opt in via `store enable-experimental --feature multicase` (classified `human_only`/`admin` in the sign-off registry). Multi-case read outputs carry `experimental: true`. Open Run 9 defects are documented in `docs/known-gaps.md`.

### Documentation
- Updated `docs/paper.md` in place for v3.4.0, added the 9-run blind evaluation summary to `docs/v3/evaluation-summary.md`, documented experimental multi-case defects in `docs/known-gaps.md`, and archived Runs 1–9 with a summary index in `agent-SoT-dev`.

## [3.3.6] - 2027-01-01

### Fixed
- **Default reads on calculation bindings:** On governed-reads stores, omitting `read_mode` now applies governing semantics. A never-accepted calculation result returns `result: null` with `candidate-only`, and its unaccepted value is listed in `pending_proposals` (CLI and MCP).
- **Latest accepted calculation results:** Governing reads now return the latest accepted calculation result after a binding is rebound or recomputed without acceptance. Newer unaccepted values are listed in `pending_proposals` until they are accepted (CLI and MCP).

## [3.3.5] - 2027-01-01

### Fixed
- **Frozen baseline reads on calculation bindings (E19.6):** `read <binding> --read-mode baseline:<id>` now replays the immutable baseline state via `resolve_calc_binding_read` instead of returning current head values (CLI and MCP).
- **Governing reads on calculation bindings (E08.5):** `read <binding> --read-mode governing` on governed-reads stores now suppresses unaccepted calculation results (`result: null`, `inline_status: "candidate-only"`, unaccepted value moved to `pending_proposals`) until accepted.
- **Head reads on unaccepted fields & bindings (E08.2):** `read <target> --read-mode head` now marks unaccepted head values `provisional` (`status: "provisional"`, `inline_statuses` includes `"provisional"`).

## [3.3.4] - 2027-01-01

### Security
- **Commit-gate sign-off registry runs unconditionally before `governed_store_only` checks (`sot_pkg/authority.py`):** Fixed a bypass where `governed_store_only` authority rules (such as `waiver.granted` and `waiver.closed`) returned early in ordinary (non-governed) v3 stores before invoking `enforce_signoff_authorization`. All `signoff` and `human_only` event types now enforce token-bound human sign-off in every v3 store across CLI, MCP, and batch paths.
- **Raw caller payload scan for protected keys before per-event normalization (`sot_pkg/cli_write.py`):** `cmd_propose` now runs `enforce_protected_payload_keys` on the raw caller `--payload` / `--data` object before `entity.revised` or `status.changed` strips non-whitelisted top-level keys, preventing `test_mode: false` or `governance_enabled` from being silently dropped instead of rejected with `INV-26.test_mode_irreversible`.

## [3.3.3] - 2027-01-01

### Security
- Added a single default-deny commit-gate sign-off authorization registry (`sot_pkg/signoff_registry.py`) classifying every registered event type. Every human judgement sign-off event—including `review.checked`, `approval.*`, `vv.recorded`, `calculator.{qualified,deprecated,withdrawn}`, `fact.accepted`, `baseline.signed`, `change_order.approved`, `waiver.{granted,closed}`, `requirement.agreed`, and `finding.accepted`—now requires a token-bound human principal with its canonical role on governed/v3 stores.
- Added central protected-payload-key enforcement in the commit gate: `test_mode` (and `governance_enabled`) are rejected with `INV-26.test_mode_irreversible` on every event type other than their dedicated declaration event.

## [3.3.2] - 2027-01-01

### Security
- Enforced token-bound human principal (`FR-22.human_principal_required`) and canonical role authorization (`FR-22.authority_role_denied`, sourced from `role_registry.py`) on `approval.recorded`, `vv.recorded`, and `review.{approved,issued,assumption_dispositioned}` for governed and v3 stores. Previously, an agent with role `contributor` could call `approve` on non-tier-tagged entities or calculation bindings.
- Registered `qualifier` and `approver` permissions in the single role permissions table so qualified human verifiers can record `vv.recorded`.

## [3.3.1] - 2026-12-31

Patch release for packaging, CLI fixes, performance, and atomic batch writes. All 509 automated tests pass on stdlib-only Python.

### Added
- Atomic batch proposals: `propose --batch @file.jsonl` and the MCP `propose` tool's `batch` argument run every event through the full commit gate in order and write all events or none. `--tx-id` / `tx_id` is a shared prefix for idempotent retries; if omitted, a prefix is derived from the batch content.
- Minimal `pyproject.toml` packaging for the stdlib-only `sot_pkg` package, bundled schemas, and the installed `sot` console command; `python3 sot.py` remains supported.

### Changed
- Writes, governed reads, and validation are faster: governed-read diagnostics are memoized per state and head hash, gate simulations copy nested data only when accessed, bind-calc and recompute reuse replay results keyed on the head hash, and materialization writes only changed derived files. The commit gate still runs its full checks, and commit-time hash-chain, quantity, and requirement checks remain limited to new events and touched subjects.
- Added a performance regression test on a synthetic 1000-event store.

### Performance

Synthetic stores, CLI wall-clock seconds including process startup. "Before" is main at e0da5b3.

| Command | 100 events before | 100 events after | 1000 events before | 1000 events after |
|---|---:|---:|---:|---:|
| `propose` | 0.208 | 0.168 | 0.618 | 0.285 |
| `option-set create` | 0.165 | 0.133 | 0.589 | 0.225 |
| `bind-calc` | 0.449 | 0.187 | 24.449 | 0.476 |
| `recompute` | 0.502 | 0.218 | 24.801 | 0.541 |
| `validate` | 0.308 | 0.173 | 12.045 | 0.348 |

Copy of the outside user's 118-event store (92 entities, 8 input sets, 7 bindings), using `q2-htp-membrane-v1` and read mode `head`; CLI wall-clock seconds.

| Command | v3.2.0 | main e0da5b3 | v3.3.1 |
|---|---:|---:|---:|
| `bind-calc` | 18.211 | 18.512 | 0.710 |
| `recompute` | 18.274 | 18.698 | 0.794 |

### Fixed
- `bind-calc` checks input selector syntax before reading or replaying the event log. Malformed selectors and unknown prefixes are rejected with `RULE.bad_selector` and a hint listing the valid forms.
- `source --help` documents `source register`, `source diff`, and `source disposition` alongside the legacy document-reading form.
- `source register` recognizes PDF headings that are numbered and contain parentheses or symbols, as well as ALL-CAPS headings, without folding their clauses into the previous section.
- `option-set create --options` accepts `@file`, using the same JSON argument loader as `propose --data` and `bind-calc --result`.
- `recompute` uses each binding's pinned `read_mode` when no override is passed, through both the CLI and MCP.

## [3.3.0] - 2026-12-31

Calculator Qualification & Shared Calculator Versions (`§3.13`, `INV-24`) release: shared calculator libraries with immutable published versions, independent human qualification, pointer-and-hash project adoption with rollback history, validity-envelope and code-hash enforcement, live withdrawal propagation, self-contained handover qualification evidence with offline replay, opt-in migration for pre-3.3 physical engineering stores, and full CLI/MCP parity. All 499 automated tests pass on stdlib-only Python.

### Added
- **Shared calculator libraries & immutable versions (`§3.13`, `INV-24`):** Register calculators (`calculator.registered`), publish immutable versions (`calculator.version_published`) with code SHA-256, method basis, validity envelopes, and reference cases, submit for review, and require an independent human qualifier (`calculator.qualified`, default `qualifier` role only; self-qualification and agent qualification rejected).
- **Project adoption, rollback, deprecation & withdrawal:** Adopt qualified library versions by store ID and code hash (`calculator.adopted`, `INV-24.library_integrity_failed` on tampered libraries, `INV-24.library_unreachable` on missing/swapped libraries), track `adoption_history` (including `adopted_then_rolled_back`) and `change_order_ref`, record reasoned declines (`calculator.adoption_declined`), surface inline `deprecated` info status without false suspicion, and propagate withdrawals both on sync and via live library checks before verification, approval, or acceptance (`INV-24.version_withdrawn`).
- **Field-scoped provenance, status propagation & handover evidence:** Scope `fact.accepted` `INV-24` checks strictly to the target field's own derivation; exclude a binding's own derived outputs (and transitive downstream outputs) from its whole-entity input hash and suspect triggers; propagate binding `stale`/`suspect` status and `pending_rerun_proposals` onto entity governed reads; capture `calculator.qualification_evidence_captured` on handover freeze for offline replay; and support `read baseline.<id>` and `baseline list` signatures/qualification evidence.
- **Evaluation summary:** Added factual calculator-qualification blind evaluation results (Runs 1 and 2), non-blind post-hardening regression, recurring lesson, and remaining limits to `docs/v3/evaluation-summary.md`.

### Changed
- `validate --strict --json` keeps `[info:*]` notices (`[info:legacy-provenance]`, `[info:governed]`, `[info:unitless]`, `[info:artifact-unverified]`) exclusively in the `info` array, never in `warnings`.
- Bumped new and migrated store `schema_version` to `3.3` with opt-in `calc-qual migrate --apply`.

## [3.2.0] - 2026-12-31

Governed Reads (`§3.12`, `INV-23`) release: explicit human acceptance as the governing read basis, read-mode semantics (`governing`, `head`, `baseline:<id>`), consumer classification (`display_only` vs. `judgement`), issued view snapshots, opt-in legacy store migration, and a single canonical role registry for physical engineering stores. All 477 automated tests pass on stdlib-only Python.

### Added
- **Governed reads & explicit acceptance (`§3.12`, `INV-23`):** Default `governing` reads return only explicitly accepted facts (or signed-baseline facts), keeping unaccepted proposals visible as pending metadata without altering governing values; `head` reads surface newest recorded non-disposed proposals; `baseline:<id>` reads evaluate against immutable baseline replay state and return an explicit `absent_from_baseline` status for post-baseline entities across CLI and MCP read surfaces.
- **Proposal dispositions, consumer classification & issued views:** Support `fact.proposal_disposed` (`refused`, `rejected`, `withdrawn`, `superseded`) blocking later acceptance; per-item consumer classification (`display_only` restricted to unit conversion/formatting vs. `judgement` requiring review on governing changes, with governance-gated reclassification); and immutable `view.issued` revision snapshots with `changed_since_last_issue` tracking.
- **Opt-in legacy migration & handover gating:** `governed-reads migrate` previews and explicitly applies `governed_reads.migrated` on pre-3.2 stores, inferring acceptances from signed baselines and approved/closed-conditional records while preserving unverified fields as `migration_debt`; post-handover acceptances require an approved change order.
- **Single role registry (`sot_pkg/role_registry.py`):** Removed hard-coded role `enum` lists from `schemas/event.schema.json` and MCP tool schemas; routed all role lookups and commit-gate validation (`GATE.unknown_role`) through one registry plus store policy (`governed_reads.acceptor_roles`, including `approver`).
- **Field-scoped calculation binding invalidation & CLI/MCP polish:** Whole-entity and field-scoped (`{"id": ..., "fields": [...]}` / `{"selector": ..., "fields": [...]}`) calculation bindings flip `suspect` and `freshness` on governed changes to selected fields while ignoring unselected fields; schema validation errors on `propose` name offending field paths; CLI `read --principal-token` derives role from token identity when `--role` is omitted.

## [3.1.0] - 2026-12-31

Phase 5 Slice 1 release: native spatial geometry, deterministic spatial checks, opt-in migration, and stamped Plan/Isometric views for physical engineering stores. All 455 automated tests pass on stdlib-only Python.

### Added
- **Native spatial facts (`INV-19`, `INV-20`):** Rigid root/child coordinate frames (`coord_frame`), explicit project gravity vector (including zero-g), equipment primitive shapes (`box`, `cylinder`, `cone`, `sphere` with centre-offset and positive-dimension enforcement), nozzle positions/directions on declared P&ID ports, `pipe_route` (`straight`/`arc` segments) linked to connectivity with OD/insulation resolved from `line_spec`/`process_line`, `reserved_zone` volumes (`maintenance`, `lifting`, `access`, `hazardous_area`), automatic equipment-move `needs_review` flagging, and atomic `spatial batch` commits across CLI and MCP.
- **Deterministic spatial checks & handover gate (`INV-21`):** Four checks (`route_connection`, `clash`, `clearance`, `slope`) returning `pass | fail | unknown | not_applicable`, standard `requirement.defined` limit resolution (`constraints[]` and `parameters` with store unit conversion and per-line/per-entity overrides), feature-scoped invalidation with pairwise `--target A,B` AND semantics (single `--target A` vs. all), and clash handover blocking (`INV-21.clash_blocks_handover`) satisfied by policy or finding-ID waivers.
- **Opt-in migration & stamped spatial views (`INV-22`):** `spatial migrate` converts legacy `cad_geometry`/`geometry_3d` when unit, frame, and meaning are known and links ambiguous items as `import_debt` without rewriting history; `spatial view --kind plan|iso` emits stamped deterministic SVG + Markdown tables.
- **Evaluation summary:** Added factual Phase 5 Slice 1 blind evaluation summary (Runs 1 and 2, post-Run-2 hardening, and honest limits) to `docs/v3/evaluation-summary.md`.

### Changed
- `validate --strict` reports properly governed, tracked state (waived open findings and properly linked `import_debt`) as `info` while keeping ungoverned anomalies as blocking warnings, and skips missing-field predicate warnings for spatial-check-only constraint fields.
- `waiver list` keeps waivers covering active spatial clashes or open `spatial_clash` findings in `active` state rather than `ready_to_close`.

## [3.0.2] - 2026-12-31

Security release: fail-closed authentication for external-system writes and governed stores. All 430 automated tests pass.

### Security
- **Fail-closed external-system write authentication (`INV-04.external_system_auth_required`):** Any write declaring `--external-system` or a payload `external_system` without a token-bound principal bound to that external system is now rejected fail-closed at the commit gate and external-system validator instead of falling back to an unauthenticated contributor role.
- **Fail-closed unauthenticated writes under enforced governance (`FR-22.auth_required`):** When `store.governance_enabled` is active and authority policy `mode` is `enforce`, any write without a token-bound principal is rejected fail-closed unless the policy explicitly grants that action to role `anonymous` (wildcard `*` rules do not grant anonymous access).
- Added structural test suite (`tests/test_security_auth_fail_closed.py`) sweeping CLI and MCP write paths.

## [3.0.1] - 2026-12-31

Hardening release: rejection tests check specific rule codes, and CLI and MCP report infrastructure failures separately. All 427 automated tests pass.

### Changed
- CLI and MCP now distinguish governance rejections (`error_class: rejected`, existing exit codes 2 and 3) from infrastructure failures (`error_class: infrastructure`, exit codes 4–7 for I/O, lock timeout, parsing, and unexpected errors).
- Event-log write locks now time out after 30 seconds by default, configurable with `SOT_LOCK_TIMEOUT`.
- Rejection tests use shared helpers that check specific rule codes; additional paired legitimate writes cover previously unpaired cases, and a structural test prevents uncoded rejection assertions.
- The public project website now describes v3.0.0 and links to its current documentation.

### Fixed
- Python 3.10 now accepts UTC timestamps ending in `Z` for event records and advisory leases, matching Python 3.11 and later.
- CI installs `poppler-utils` so PDF tests run instead of failing or being skipped.

## [3.0.0] - 2026-12-31

Major release of **agent-SoT v3**: an open-source, agent-operated Source of Truth data architecture for physical engineering projects covering design-basis ingestion, P&ID connectivity, full-lifecycle asset governance, token-bound external-system adapters, bound external models, store-owned 3D geometry, and brownfield import reconciliation. All 417 automated tests pass on stdlib-only Python (plus optional `pdftotext` for PDF round-trip scoring).

### Added & Changed in v3.0.0
- **Slice 1 — Design Basis, Fact-Once & Stamped Views:** Controlled source registration, verbatim clause-pointer requirements, coverage and clarification-query tracking, deterministic revision diffing (substantive vs. editorial changes with proof suspicion), `$fact_ref` single-source storage and `fact audit`/`fact merge`, multi-root field-scoped provisional propagation (`entity.field` with entity-level fallback), and stamped Requirements Spec, Traceability Matrix, and Equipment Datasheet renderers with `view verify-stamp`.
- **Slice 2 — P&ID Connectivity & Reviewer Deltas:** Store-owned P&ID graph (equipment, process lines, valves, instruments, line specs, control loops), deterministic P&ID SVG, line-list, and instrument-index rendering, per-reviewer access tracking (`view delta`), and centralized `policy_actions.py` action mapping.
- **Phase 3 — Lifecycle, Asset Continuity, Findings, Approvals & Handover:** Canonical lifecycle stages (`concept` through `decommissioned`) with phase aliases, concept `option_set` down-selection, asset lineage (`rename`, `replace`, `rerate`, `decommission`), inspection findings workflow, conditional regulator approvals with supersession and expiry alerts (`status alerts --as-of`), two-party signed `handover_freeze`/`contract_freeze` with `change_order` post-freeze gating, and structural guards preventing generic edits from bypassing human-only stage fields.
- **Phase 4 — External-System Principals, Bound Models, 3D Geometry & Brownfield Round-Trip:**
  - External-system role taxonomy (Role `(a)` read-only view, Role `(b)` authoring tool / policy-governed bound model, Role `(c)` pointer-only non-engineering SoR) enforced via **token-bound external-system principals** across all CLI and MCP write paths.
  - Bound external models (`ext-model register/push/pull`) with file-hash registration, strict stamped input push (rejecting missing/null mapped inputs), drift-checked result pull, and downstream suspicion cascade on mapped-input or model-hash changes.
  - Role `(b)` store-owned 3D/plot-plan geometry (`cad write`) and stamped `view render-v3 --class geometry_layout` renderer; `view.defined` `select` accepts calc binding IDs; `bind-calc --input-set @head` resolves live head state.
  - Temporary brownfield `import_debt` lifecycle (blocking handover freeze until reconciled as `modeled` or `excluded_non_engineering`) and `roundtrip diff` scorer supporting `pdftotext` PDF extraction, wrapped prose-clause joining, and separate per-page `title_block` reporting.
- **Repository & Documentation:** Merged the public/private repository split (scenario material and detailed evaluation reports remain in the separate development repository), rewrote `README.md` for visitors, integrated v3 architecture and honest evaluation results into `docs/paper.md`, and added factual Phase 1–4 summaries to `docs/v3/evaluation-summary.md`.

---

## [2.0.0] - 2026-12-30

v2 is frozen with this release, and new feature work moves to v3. v2 shows that governance of a shared physical engineering record can be enforced at write time: there is a single commit gate, provenance and claim states, a missing-input register (FR-28), a deliverable review chain with an assumption queue (FR-29), change control (CRs, holds, interfaces, waivers, baselines, suspect propagation), and token-bound identity.

**Honest limits:** governance reliably stops mistakes by cooperative agents and has stopped every reported bypass, but it is not proven against a determined adversary (see `docs/security/KNOWN-ISSUES.md`). The clean-room kernel on branch `kernel/cleanroom` is paused after red-team rounds 6 to 8 (`kernel/STATUS.md`). v3's thesis is that the store is the record: each fact is stored once, documents are generated views, and contractual handover is a signed store freeze, proven by lifecycle round-trip tests.

### Security & Bug Fixes
- **Round 5 CRITICAL fixed (`FR-22.tier_key_candidate_forbidden`):** Candidate-posture writes to `TIER_DATA_KEYS` (`approval_tier`, `governance_tier`, `criticality`, `safety_critical`, `commercial_commitment`) are now rejected in `AUTHORITY_TABLE` and excluded from `_is_candidate_only_revision()`; `ent_human_trigger()` and `tier_protection` unwrap `governing_value` / stage envelopes as defense in depth. Added regression test replaying the exact two-event batch from `docs/security/redteam-round5.md` Finding 1 and marked item 1 fixed in `docs/security/KNOWN-ISSUES.md`.
- **Preflight crash fixed (`sot_pkg/preflight.py:128`):** Fixed `sot.py may-write` crashing with `KeyError: 'requires_cr'` on `interface_boundary`-controlled entities (`_escalate("needs_change_request")`) with regression test.

### Added — Deliverable Review Chain & Assumption Review Queue (FR-29)
- **Deliverable Lifecycle & Single Commit Gate (`sot_pkg/review.py`, `sot_pkg/review_queue.py`):** Added 5 append-only events (`review.checked`, `review.issued_for_review`, `review.approved`, `review.issued`, `review.assumption_dispositioned`) registered in `schemas/event.schema.json`, `AUTHORITY_TABLE`, and enforced in `commit_gate.py` via `run_v2_precommit_checks`.
- **Enforced Rules:**
  - Deliverable status chain `Draft -> Checked -> Issued for Review -> Approved -> Issued (IFD | IFC)` across calculation bindings and physical engineering design/domain entities.
  - Originators (every author since the last `Approved` version) are blocked from self-checking (`FR-29.self_check_denied`), approving (`FR-29.originator_approval_denied`), or dispositioning assumptions (`FR-29.originator_assumption_denied`).
  - Any content edit after `Checked` automatically resets review status to `Draft` and invalidates stale assumption acceptances.
  - Automatic completeness gate for `Issued for Review` (`FR-29.completeness_gate_blocked`): blocks on open `missing_input` in scope, undispositioned/returned/stale assumptions, untraced requirements when the project defines requirements, or open field conflicts.
  - Dual token-bound human approval (`--stage checker` then distinct `--stage approver`); agents and unauthenticated callers are denied (`FR-29.human_principal_required`, `FR-29.same_checker_and_approver`).
  - `review issue --purpose IFD|IFC` atomically creates or extends an enforcing baseline; post-issue edits require an approved `change_request` and flag downstream dependents as suspect (`issued_deliverable_downstream_suspect`).
- **Assumption Review Queue, CLI, Handover & MCP (`sot_pkg/cli_review.py`, `sot_pkg/handover.py`, `sot_pkg/contract.py`, `sot_pkg/mcp_server.py`):** Added `sot.py review queue|status|check|issue|approve|assume accept|return`, Handover Section 11 (`Deliverable Review & Assumption Queue`), and the unified `review` MCP tool (`action: queue|status|check|issue|approve|assume_accept|assume_return`; total MCP tools 36).

### Added — Missing-Input Register for Physical Engineering Projects (FR-28)
- **Schema & Authority Table:** Added first-class `missing_input` entity kind (`schemas/entity.schema.json`) and `reference.recorded` event (`schemas/event.schema.json`), registered in `AUTHORITY_TABLE` and routed through `commit_gate.py`.
- **Enforcement:** Open `missing_input` items block `Verified` transitions (`FR-28.missing_input_blocks_verified`) and `baseline.created` (`FR-28.missing_input_blocks_baseline`) for entities in `affected_scope`. Registering the referenced `document` auto-resolves matching open `missing_input` items to `received`; ruling one `ruled_out_of_scope` requires a token-bound human principal with a written `out_of_scope_basis` (`FR-28.written_basis_required`).
- **CLI & Scanner (`sot_pkg/missing_inputs.py`, `sot_pkg/cli_refs.py`):** Added `sot.py ref add|list|rule-out|scan` and `sot.py coverage`, plus configurable `pdftotext` regex cross-reference scanning.
- **Orientation, Handover & Coverage:** `handover` and `discover` list open missing inputs first with citing document and page (preserving 0-byte v1 golden compatibility when none exist); `coverage` and `artifact-coverage list` report documents referenced but not provided.
- **Peterhead CCS Testbed:** Scanned all 20 Peterhead PDFs (1,888 pp) and recorded 21 verified unprovided external deliverables (17 KKD reports + 4 standalone PCCS reports) as open `missing_input` items in `experiments/peterhead-ccs/store` on `testbed/peterhead-ccs`.

### Fixed (carried from Unreleased)
- **Independent requirement verification (SE-1):** new verification writes require a separate `vv.recorded` event from an independent verifier, with evidence matching the declared method and no unwaived failing predicates. Later evidence changes make the result suspect. Historical ledgers replay unchanged.
- **Holds and seals enforced at write time:** all governed write paths share the `may-write` hold/seal checks and recheck current state at commit. Only roles with `propose` and `verify` permissions can place or release holds, in separate control-only writes. `stage-write` and `set-governing` reject concurrent changes to the same entity instead of overwriting them. Historical ledgers remain replayable.

### Changed
- **Repository invariants enforced by tests:** added checks for stdlib-only core imports, SHA-256/byte-length goldens for v1 `discover` and `context-pack` output, and integrity of every fixture store. Extended the module-size check to all core modules (legacy oversized modules may not grow) and shortened `AGENTS.md` to point to the enforcing tests.

## [2.0.0-beta.5] - 2026-12-30 (untagged, on `main`)

### Correction on `v2.0.0-beta.4`
- The `v2.0.0-beta.4` notes overstated how much `sot_pkg/authority.py` enforced: `evaluate_authority_table()` actually executed only a subset of its declared fields, silently ignored custom principal strings such as `token_bound_reviewer_human_on_rotate`, and left much of the real enforcement in older imperative checks in `gov_rules.py`, `gov_conflicts.py`, and `policy.py` that disagreed with the table. `v2.0.0-beta.5` fixes that structurally.

### Added
- **Executable closed-vocabulary authority table (`sot_pkg/authority.py`, 250 entries):** Every entry uses a closed vocabulary across 10 fields (`principal`, `roles`, `approvals`, `holds`, `conflicts`, `status_gate`, `tier_protection`, `creation_rule`, `free_data_keys`, `governed_store_only`) validated at import time by `_validate_authority_table()` (any unknown field or condition value raises `ValueError` at import). Every field is executed by `evaluate_authority_table()`.
- **Explicit irreversible governed mode (`store.governance_enabled`):** Added hash-chained `store.governance_enabled` event (`core.EVENT_TYPES` + `schemas/event.schema.json`, plus `project.defined` genesis `governance_enabled: true` and permanent latching on token-bound `policy.updated`/`principal.revoked`). Governed mode can never be disabled and is never inferred from caller environment variables or entity scans.
- **Differential matrix & Round 4 regressions (`tests/test_v2_0_beta5.py`):** Added import-time closed-vocabulary tests, a 78-case generated differential matrix (`event_type x kind x principal_type x assurance x role x state`) verifying 100% agreement between `evaluate_authority_table()` and the commit gate, and fail-closed regressions for all 8 Round 4 findings + 3 near-misses (324/324 tests passing).

### Fixed (Round 4 Red-Team Findings #1–#8 & Near-Misses)
- **#1 (`checkpoint.sealed` via `append`):** `human_if_rotate_else_token_bound` is executed directly in `evaluate_authority_table()` and delegated to by `commit_gate.validate_checkpoint_authority()`, closing unauthenticated/contributor `checkpoint.sealed` via `append` as well as agent-reviewer rotated checkpoints.
- **#2a & #2b (Explicit governed mode & tag-based tier protection):** `is_store_governed(st)` reads only the hash-chained `st["governance_enabled"]` property; `tier_protection` protects both canonical `TIER_DATA_KEYS` (closing the key-list mismatch near-miss) and `HUMAN_REQUIRED_TIERS` tags even on `Preliminary` entities.
- **#3 (`policy.updated` CR Separation of Duties):** `policy.py:check_policy_update_authority()` now verifies `change_request_ref` targets `policy.authority` and carries an authentic (`is_approval_record_authentic`) token-bound human policy-admin `approval.recorded` event from a distinct actor.
- **#4 (`rejected_alternative` creation & approval):** `token_bound_human` is enforced across all scopes (including `approval.recorded` on `rejected_alternative`), and `status_gate="verified_requires_human"` blocks agent creation of `Verified` `rejected_alternative` entities on governed stores.
- **#5 (`_METADATA_ONLY_DATA_KEYS` bypass):** Removed the `meta_only` exemption from `FR-22`, `FR-25`, and `FR-08` on governed/protected entities so `maturity_level`, `completed_gates`, `aliases`, and `page_coverage` respect holds, dual-party approvals, and human-only protection.
- **#6 (`can_control_holds` role override):** Removed `or can_control_holds(role)` from `evaluate_authority_table()` so `roles` declared in `AUTHORITY_TABLE` are enforced strictly (blocking `reviewer` on `policy.authority`).
- **#7 (Wildcard hold & ghost-party interface creation):** `creation_rule="human_governed_object"` requires token-bound human reviewer/admin for creating `hold_item`/`interface_boundary` on governed stores or with wildcards, and validates `interface_boundary.data.parties` against loaded `principals.json` parties/actors (`FR-08.unknown_interface_party`).
- **#8 (Top-level `tags` on open holds):** `is_disallowed_governed_edit()` now checks top-level `payload.tags` against `free_data_keys`.
- **Near-misses:** Enforced `dual_party_on_controlled` on `Verified` `entity.created` matching wildcard `interface_boundary` targets, aligned `TIER_DATA_KEYS` between `gov_principals.py` and `authority.py`, and overwrote caller-supplied `author` inside candidate envelopes in `core.py` instead of using `setdefault`.

## [2.0.0-beta.4] - 2026-12-30 (untagged, on `main`)

### Added
- **Single declarative authority table (`sot_pkg/authority.py`):** Replaced scattered per-event-type governance branches with `AUTHORITY_TABLE` (249 explicit `(event_type, kind_or_scope)` entries covering all 27 event types in `schemas/event.schema.json` × all 17 entity kinds in `schemas/entity.schema.json` plus registered plugin `domain_entity` kinds and `policy.authority`). Evaluated at the commit gate for every event; any unlisted event type or unregistered entity kind is **DENIED fail-closed** (`FR-22.authority_table_denied`).
- **Automated table-completeness & state-clone invariant tests (`tests/test_v2_0_beta4.py`):** Enumerates all event types in `schemas/event.schema.json` and all entity kinds in `schemas/entity.schema.json` and fails if any combination lacks an entry; verifies `clone_state_shallow()` preserves every top-level state key; adds fail-closed regression tests for all 9 Round 3 red-team findings (314/314 tests passing).

### Fixed (Round 3 Red-Team Gaps #1–#9)
- **#1 (`policy.updated` & `policy.authority` approvals):** Governed stores now require a token-bound human policy admin for `policy.updated` and `approval.recorded` on `policy.authority`, and `check_policy_update_authority()` re-verifies `is_approval_record_authentic()` on `approval_ref`.
- **#2 (Candidate-only & empty-data metadata piggyback):** `_is_candidate_only_revision()` and `_is_metadata_only_revision()` now reject any `field_provenance`, `title`, `tags`, or `refs` changes; `$candidates` detection strictly allows only `{"$candidates", "value", "governing"}`; `has_gov_data_change` covers `title`/`tags`/`refs`/`field_provenance` even when `data` is empty.
- **#3 (`conflict.resolved` guards):** `validate_conflict_resolved_event()` now requires the target field to actually be conflicted (`FR-12.conflict_not_open`) and enforces open holds (`FR-25.hold_blocks_write`) and dual-party approvals (`FR-08.dual_party_approval_required`).
- **#4 (`clone_state_shallow` state keys):** Fixed `sot_pkg/snapshots.py:clone_state_shallow()` to copy `policy`, `policy_history`, and all remaining top-level keys from `base_st` (eliminating the typo'd `policies` key so in-log `authority_policy` enforces during commit-gate checks).
- **#5 (Append-only `competing[]`):** `check_conflict_flattening_revision()` now verifies every prior canonical entry in `competing[]` remains present verbatim (`FR-12.conflict_competing_append_only`).
- **#6 (Safety-tier stripping on `Preliminary` entities):** `authority.py` now blocks non-human stripping or modification of `governance_tier`/`safety_tier`/`safety_class` or human-required tags even on `Preliminary` entities, preventing strip-then-self-promote attacks.
- **#7 (`input_set.defined` overrides & first-class holds):** `input_set.defined` with non-empty `overrides` now requires a token-bound human reviewer/admin on governed stores and checks first-class `blocking_hold_items()` for every overridden target.
- **#8 (`rejected_alternative`, `waiver.*`, `baseline.created`):** Added `rejected_alternative` to `GOVERNED_FREE_DATA_KEYS` (human-gated outside free metadata keys) and gated `waiver.granted` (including hold checks on targets), `waiver.closed`, and `baseline.created` via `AUTHORITY_TABLE` on governed stores.
- **#9 (`checkpoint --rotate` & `challenge/run.py --check`):** `checkpoint --rotate` on governed stores now requires a token-bound human principal and validates authority before writing archive segments (preventing orphan archives on rejection); `challenge/run.py --check` reads rotated `events/archive/segment-*.jsonl` segments and checks `field_provenance`, `title`/`tags`/`refs`, and exact original `competing[]` contents; updated stale `conflict_resolution record` wording in `challenge/README.md` and `challenge/run.py` to `conflict.resolved event`.

## [2.0.0-beta.3] - 2026-12-30 (pre-tag; pending external red-team probe)

Governance hardening, governed source-page drilldown, and public red-team challenge following the Round 3 Peterhead CCS evaluation (294 tests passing).

### Security & Governance (Unified Commit Gate — Post-Red-Team Hardening)
- **Single mandatory commit gate (`sot_pkg/commit_gate.py`):** routed EVERY ledger write path (`propose`, `append`, `simulate --commit`, `import-delta`, `rebase`, `stage-write`, `set-governing`, `hold`, `interface`, `cr`, `approve`, `principal revoke`, etc.) through one gate (`prepare_and_gate_events` / `commit_events_locked` / `commit_already_locked` / `replace_log_after_gate_locked`). The low-level log writer (`write_sealed_events_to_log`) refuses calls without the private `_GATE_TOKEN`, and no other module opens `core.LOG` for writing.
- **Credential-only identity binding & fail-closed unauthenticated writes:** `enforce_principal_identity()` and `seal()` enforce `actor`, `role`, `principal_type`, `party`, and `actor_assurance` strictly from the active bound principal context (rejecting mismatches in `append`, `simulate --commit`, and `import-delta`). Omitting `--principal-token` always produces `actor_assurance='self_asserted'` and cannot forge `principal_type='human'` or `actor_assurance='token_bound'`; every human-only gate (safety-critical, conflict resolution, hold closure/rescoping, credential revocation) requires `principal_type == 'human' AND actor_assurance == 'token_bound'`.
- **Fail-closed `import-delta` & `rebase`:** imported events now pass through the full commit gate (authority, change control, provenance, holds, dual-party approvals, conflict preservation, Verified sign-offs, and revocation checks). Non-human-admin importers cannot import events claiming another actor/role/principal_type, and untrusted imported events are downgraded to `self_asserted`/`agent` for governance evaluation.
- **Hash-chained credential revocations (`principal.revoked`):** `sot.py principal revoke` now appends a hash-chained `principal.revoked` event to `events/events.jsonl` (replayed into `st['revoked_principals']`), so removing or tampering with a revocation fails `sot.py verify`. Legacy `events/revoked_principals.jsonl` side-file entries remain honored and flagged as unmigrated warnings in `verify`.
- **Open hold scope protection & human-only hold release (FR-25):** `hold_item` scope fields (`blocks[]`, `hold_status`, `hold_kind`, `owner`, `closure_phase`, etc.) are protected while open; closing, retiring, or rescoping an open hold requires a token-bound human principal with hold-control permissions.
- **Challenge harness & docs (`challenge/run.py`, `challenge/README.md`):** `--check` now unwraps `governing_value` for legitimate candidate-posture writes and flags non-human hold closure/rescoping; `challenge/README.md` documents `--principal-token` requirements, `--dir`, the `spec.export_pressure` overlap between Invariants 1 and 5, and disk-edit/tail-truncation (`sot.py anchor`) scope.
- **Conflict flattening blocked (FR-12, Round 3 W4 finding):** writes (`entity.revised`, `stage.written --set-governing`, `governing.set`) that overwrite a governing value or drop/shrink `competing[]` on a field with an open conflict are now rejected fail-closed (`[FR-12.conflict_flattening_blocked]`) and logged to `events/security_audit.jsonl` unless accompanied by an explicit `--conflict-resolution` record (`{resolved_by, basis, source}`) from an authorized human reviewer/admin principal. Unconflicted fields and candidate-posture additions remain permitted. Added `tests/test_v2_0_beta3.py` replaying the Round 3 W4 ticket.
- **Verified interfaces require both party sign-offs (FR-08):** `interface_boundary` entities can no longer be created or promoted to `Verified` without complete dual-party sign-offs from distinct actors (`[FR-08.verified_interface_requires_signoffs]`). `interface add` now defaults to `Preliminary`. `sot.py verify` and `sot.py governance-audit` detect and fail on any `Verified` interface missing party sign-offs. Honestly demoted `if.tp13_opp_ts` in `fixtures/white-rose-governance/` from `Verified` to `Preliminary` via `evt-0026`.
- **Mid-run credential revocation (FR-22):** added `sot.py principal revoke` and `sot.py principal list-revoked` backed by `events/revoked_principals.jsonl` (storing SHA-256 token digests, never raw tokens) plus `"revoked": true` support in `principals.json`. Only `admin` or token-bound `human` admin/reviewer principals can revoke credentials. Subsequent CLI or MCP HTTP writes by a revoked principal fail closed (`[FR-22.principal_revoked]`) and log to `security_audit.jsonl`, while separate valid principals continue writing in the same run.

### Governed Index, Handover & Coverage
- **Governed source index (`sot.py source`):** added `sot_pkg/source_index.py` and `sot.py source <entity-or-doc> [--page N] [--doc DOC] [--corpus-dir DIR]` to extract cited source pages from PDFs via `pdftotext` (or text files) using entity provenance citations. Configurable via `--corpus-dir`, `SOT_CORPUS_DIR`, or `manifest.json` `source_corpus_dir`. Every read is logged out-of-band to `events/source_reads.jsonl` without mutating the hash-chained ledger. Updated `handover` and v2 `discover --json` with `source_drilldown` guidance (0-byte delta on v1 goldens).
- **`handover --json` sign-offs & per-document total page counts:** `handover --json` and v2 `discover --json` now include `status` and `party_signoffs` on every `interface_boundary`. `artifact-coverage record` now accepts `--total-pages N`, and `summarize_page_coverage` computes `coverage_ratio = parsed_pages / total_pages` with `document_total_pages`, `tracked_pages`, `untracked_pages_count`, and `is_partial`.

### External Red-Teaming
- **Public "Break the Governance" challenge:** added `challenge/run.py`, `challenge/README.md`, `.github/ISSUE_TEMPLATE/governance-bypass.md`, and a `README.md` section providing a 30-second stdlib-only sandbox covering all seven enforced invariants plus a `--check` verifier.

## [2.0.0-beta.2] - 2026-12-30

Hardening release closing the four P0 write-path governance bypasses uncovered by the independent `v2.0.0-beta.1` regrade, fixing cold-start ingestion friction from the Peterhead CCS testbed (F-01–F-09), and aligning viewer CLI contracts (282 tests passing).

### Security & Governance (Unified Protected-Target Write Enforcement)
- **FR-22 (Bypass 1f):** governed data revisions and status demotions on already-`Verified`/approved safety-critical, commercial, or interface-protected entities now require a token-bound human principal (fail-closed rather than silent status demotion, preserving ledger fidelity and preventing unauthorized agents from invalidating human-verified baselines) and log to `events/security_audit.jsonl`. Error messages report the exact trigger (`triggered by ...`), and tag-only FR-22 triggers apply only when `authority_policy` is active (F-05).
- **FR-25 (Bypass 2e):** open `hold_item` `blocks[]` now block all governed data writes (`entity.revised`, `stage.written --set-governing`, `governing.set`) with `FR-25.hold_blocks_write` and audit logging, while explicitly permitting candidate-posture writes (`--posture candidate`) and metadata-only writes (`maturity set`, `alias add`, `artifact-coverage record`; F-04).
- **FR-08 (Bypass 3d & 3f):** editing an `interface_boundary`'s `parties` or `controlled_targets` (or retiring it) now requires dual-party human approval from the existing parties. Dual-party approvals are bound to `target_version`, post-last-write sequence, optional `--change-request`, and optional `--payload-hash` (`FR-08.approval_payload_mismatch`), preventing historical approval reuse.

### Fixed
- **P0 silent conflict drop (F-02):** canonical `field_provenance` with `basis: "cited"` + `competing: [...]` now preserves `kind: "conflicted"`, inline `status_flags: ["conflicted"]`, and `coverage_warnings: [active_conflict]` with zero legacy-provenance warnings; `propose --help` and `schemas/entity.schema.json` updated to document canonical `basis`.
- **`sot.py handover` (F-01):** fixed `AttributeError` when `st["issues"]` is non-empty, scoped `unpropagated_changes` to `--scope`, and attached `citations[]` to `authoritative_baseline_parameters`.
- **`--tx-id` coverage:** added `policy` and `migrate-policy` and corrected `"attach-artifact"` → `"artifact"` in `sot_pkg/cli_cr_reads.py` `_MUTATING_CMDS`.
- **Alias collision:** `alias resolve` now returns explicit `ambiguous: true` with `candidates[]`, and `read` raises an explicit ambiguous-target error.
- **`issue.raised` CLI symmetry (F-08):** `--data` now maps `affected_entities` → `affects` cleanly.
- **Bundled schemas (F-09):** replaced stale house-domain role/layer enums in `schemas/{entity,event,requirement}.schema.json` with domain-neutral defaults matching `sot.py init`.
- **Built-in units (F-06):** added `Mt` (`mass`), `um`/`micron` (`length`), and `currency` (`GBP`, `kGBP`, `MGBP`) to `sot_pkg/units_builtin.py`.

### Added
- **Round 2 red-team hardening (deny-by-default governance & use-time authority validation):**
  - Replaced key blocklists on governed entities with explicit freely-editable metadata allowlists (`GOVERNED_FREE_DATA_KEYS` in `sot_pkg/gov_conflicts.py`): every other key (including `party_actors`, `party_roles`, `field_provenance`, and status/title/ref mutations) on `interface_boundary`, open `hold_item`, `change_request`, and verified safety-critical entities now requires the same authority as the target it governs (token-bound human, plus dual-party approval on `interface_boundary`).
  - Added **use-time authority validation** (`is_approval_record_authentic`, `has_verified_conflict_resolution`): every stored approval, sign-off, and conflict resolution is re-checked when used (`principal_type == "human"`, `actor_assurance == "token_bound"`, not revoked, and for CR approvals that the CR existed before approval and targeted the entity in snapshotted `approved_targets`); `approval.recorded` now rejects non-existent subjects (`FR-08.approval_target_must_exist`).
  - Promoted conflict resolution to a first-class `conflict.resolved` event (`EVENT_TYPES` + `schemas/event.schema.json`, written only by an authorized token-bound human reviewer/admin); embedded `conflict_resolution` dicts in `field_provenance` or `entity.revised` payloads are rejected (`FR-12.conflict_flattening_blocked`), closing the two-step pre-injection bypass.
  - Routed `sot.py checkpoint` (`snapshots.py:seal_checkpoint`) through `commit_gate.commit_checkpoint_locked()` and added an automated invariant test (`test_no_event_log_writes_outside_commit_gate`) banning any event-log open/replace outside `sot_pkg/commit_gate.py`.
  - Restricted governed `input_set.defined`/`promoted` writes to token-bound human reviewer/admin principals (`FR-22.governed_input_set_requires_token_human`); fixed `simulate --commit` to reject forged per-item identity before `seal()` and `import-delta` to reject untrusted forged `human`/`token_bound` claims fail-closed.
  - Fixed `propose --change-request` to populate both `payload.change_request` and `payload.change_request_ref`, hardened `challenge/run.py --check` to verify `conflict.resolved` events rather than embedded dicts, fixed `challenge/README.md` anchor command (`sot.py anchor export --out <file>`), and fixed `snapshots.py:clone_state_shallow` to preserve `revoked_principals`, `conflict_resolutions`, `policies`, and `vv_records`.
  - Added 9 regression tests (303/303 total passing) covering every Round 2 red-team repro plus the commit-gate grep invariant.
- **Consistent `--json` & viewer contracts:** `rejected-alt`, `hold`, `interface`, `maturity`, `artifact-coverage`, and `alias` list/read subcommands all accept `--json`; added store-wide `artifact-coverage list` with `coverage_ratio: null` when `total_pages == 0`; `interface list` includes per-party `party_signoffs` (actor, role, timestamp, subject, target_version, active status); `maturity set`, `interface add`, and `hold add/close` accept `--evidence` (F-03).
- **Fixture coverage:** recorded per-page `artifact-coverage` for cited K02, K05, K12, and K33 pages in `fixtures/white-rose-governance/`.

## [2.0.0-beta.1] - 2026-12-30

First **v2.0-beta** release, merging the clean-room governance (`feat/cr-governance`) and read-path/ingestion (`feat/cr-reads`) upgrades into `main` with full v1 golden and line-cap compatibility (275 tests passing).

### Added
- **Clean-room governance layer (`sot_pkg/gov_rules.py`, `sot_pkg/gov_principals.py`, `sot_pkg/gov_cli.py`, `sot_pkg/handover.py`):**
  - First-class `rejected_alternative` entities with `reopen_conditions[]` and `sot.py handover` phase-handover brief integration (FR-16).
  - First-class `hold_item` entities with write- and verification-enforced `blocks[]` (FR-25).
  - Token-bound `human`-vs-`agent` principal enforcement with out-of-band `events/security_audit.jsonl` bypass logging (FR-22).
  - Multi-org `interface_boundary` dual-party approvals (FR-08) and per-subsystem `maturity_level` / `completed_gates[]` tracking (FR-26).
  - White Rose FEED governance fixture in `fixtures/white-rose-governance/`.
- **Clean-room read-path & ingestion upgrades (`sot_pkg/read_status.py`, `sot_pkg/coverage.py`, `sot_pkg/aliases.py`, `sot_pkg/caveats.py`, `sot_pkg/context_values.py`, `sot_pkg/checkpoints.py`, `sot_pkg/idempotency.py`, `sot_pkg/units_builtin.py`, `sot_pkg/cli_cr_reads.py`):**
  - Inline `status_flags` (`stale`, `conflicted`, `held`, `candidate-only`, `superseded`) and `coverage_warnings[]` on point reads and enriched `query --full` / `batch-get`.
  - Per-page `artifact-coverage record/show` tracking (`text_parsed`, `table_parsed`, `visual_parsed`, `unparsed_image_only`).
  - Entity `aliases[]` with typo resolution, split concentration (`mole_fraction`/`mass_fraction`/`volume_fraction`, SI `mol_fraction`/`mass_fraction`/`vol_fraction`) and power (`MWe`/`MWth`) dimensions, inline `caveats[]`, `$context_values`, durable `workspace` save/resume checkpoints, and canonical payload-hash `tx_id` idempotency across mutating commands.
- **Cross-branch integration (`tests/test_cr_integration.py`):**
  - Point-read `status_flags` now derive `held` (and `hold_ids` in `coverage_warnings`) directly from open `hold_item` `blocks[]`.
  - `discover` (`--json` and text) surfaces `rejected_alternatives` and store-wide `coverage_warnings` together while preserving 0-byte v1 goldens on legacy stores.
  - `--tx-id` idempotency and payload-hash conflict detection cover governance commands (`rejected-alt`, `maturity`, `hold`, `interface`).

## [2.0.0-alpha.4] - 2026-12-29

Final pre-release of the **v2.0-alpha** series (completing all Increment 1–4 alpha milestones; full backward compatibility with v1 stores and 0 B delta on v1 `discover`/`context-pack`).

### Added
- **Content-addressed binary artifact references (S5, `sot_pkg/artifacts.py`, `sot_pkg/cli_artifacts.py`):**
  - Canonical `{"$artifact": {"sha256", "uri", "mime", "bytes", "role"?}}` shape flowing directly through `FieldClaim` as `value_type="artifact_ref"` (inheriting lifecycle stages, candidate posture, ACL, and `basis` provenance).
  - `sot.py artifact add <file>` hashes files into `artifacts/<sha256><ext>` (or registers external URIs via `--uri` / `--no-copy`) and stages them as `posture="candidate"` by default unless `--confirm` is passed; `artifact verify` and `artifact list` subcommands.
  - `sot.py validate --verify-artifacts` detects silent tampering (`artifact_hash_mismatch`), file swaps (`artifact_swapped`), and missing local blobs (`artifact_missing`), while offline metadata-only `validate --strict` still replays cleanly with a non-blocking `artifact_unverified` notice.
  - Changing a governing artifact's `sha256` flags dependent entities as suspect (`kind="artifact_changed"`); re-adding identical content (`sha256` unchanged) appends 0 events and never invalidates dependents.
  - Exposed in both lean MCP (`sot_commit` `op="artifact_add"`, `sot_validate` `verify_artifacts`) and full MCP (`artifact_add`, `validate` `verify_artifacts`).
- **Dynamic set & collection calc bindings + cross-field ordering predicates (S9, `sot_pkg/set_bindings.py`, `sot_pkg/calcs_dag.py`, `sot_pkg/predicates.py`):**
  - Canonical `{"$set_aggregate": {...}}` shape flowing through `FieldClaim` as `value_type="set_aggregate"`.
  - Calc bindings can declare dynamic set-query selectors (`selector: "set:<kind>"` or `where`/`set_query`) that hash the sorted governing member set + member versions + resolved values. Adding, removing, or revising any matching member automatically marks aggregate calcs `stale` (`stale_set_membership`) and blocks dependent requirements from reporting false passes (e.g., adding a new motor to an electrical bus immediately marks the transformer load-sum calc stale).
  - Candidate-only claims and `$absent` fields are excluded from sets until promoted; composes with `quantities.py` (unit-checked SI sums across mixed units such as `kW` + `hp`, plus `VA`/`kVA`/`MVA` apparent power units; rejects incompatible dimensions) and lifecycle stages (governing by default).
  - Cross-field ordering requirement predicates (`op="ordered"` / `"ordering"`) enforce multi-field chains such as alarm hierarchies (`LL < L < H < HH`) and cross-entity safety chains (`HH < PSV <= MAOP`) with optional deadbands (`min_gap`/`gaps`) and unit conversion.
- **Client `tx_id` idempotency (M11, `sot_pkg/schema_check.py`, `sot_pkg/cli_write.py`, `sot_pkg/mcp_profiles.py`):**
  - Optional `tx_id` field on events (`--tx-id` on `propose` and `artifact add`, `tx_id` on lean `sot_commit` and full `propose` MCP tools). Retrying a write with the same `tx_id` returns the original sealed event (`idempotent_replay: true`) and appends nothing, even when optimistic concurrency guards like `--expected-version` were used; accidental key reuse on a different subject or event type fails loudly.
- **Demo fixture & tests:**
  - Added `fixtures/alpha4-demo/`, runnable `docs/alpha4-walkthrough.sh`, and 27 new tests in `tests/test_v2_0_alpha4.py` (215 tests total, green on Python 3.10–3.13).

## [2.0.0-alpha.3] - 2026-12-29

### Added — v2.0-alpha Increment 3: Foundation Consolidation (Clean-Room Adoptions #1–#5)
- **Unified internal `FieldClaim` layer & single `basis` enum (`sot_pkg/claims.py`, `sot_pkg/cli_claims.py`):**
  - Bare values, typed quantities, lifecycle stage envelopes, candidate envelopes, and `$absent` tombstones all normalize into `FieldClaim(subject, attribute, coord={stage, case}, value, value_type, basis, provenance, posture, author, is_governing)`.
  - Every predicate (`predicates.py`), calc (`core.py`, `quantities.py`), view/read (`cli_read.py`, `context.py`), and validate path resolves through `claims.resolve_value` — replacing scattered `unwrap_stage_value` / `is_quantity` branching while keeping on-disk v1/v2 formats unchanged.
  - Collapsed overlapping `field_provenance.kind` vs `origin` into one canonical 7-value `basis` enum: `cited | derived | measured | decided | assumed | inherited | projected`. Legacy `kind`/`origin` keys remain accepted on read & write with deterministic mapping and non-blocking `[info:legacy-provenance]` deprecation hints; legacy calc-handoff `basis: {binding, output}` dicts remain supported.
  - New `sot.py claims <subject>` inspection command.
- **In-log governance policy (`sot_pkg/policy.py`, fixes M4 structurally):**
  - Governance authority policy changes are now hash-chained `policy.updated` events in `events/events.jsonl`, auditable and time-travelable via `sot.py policy show --as-of <evt|seq|iso> --history`.
  - Legacy `manifest.json` `authority_policy` / `authority_policy_file` continues to work as a fallback; `sot.py migrate-policy` imports it into the log. Once an in-log policy exists, it governs even if `manifest.json` changes.
  - Policy updates require policy-admin authority and Separation of Duties (`--approval-ref` or approved `--change-request` from a different actor; self-approval is rejected).
- **Single-point read ACL & standardized truncation envelope (`sot_pkg/acl.py`, fixes M9 & F-03/F-14):**
  - `scoped_state(st, role)` enforces `read_scopes` and `deny` rules once at the core state boundary across entities (including version history), issues, bindings, input-set overrides, and events — inherited uniformly by `read`, `query`, `discover`, `delta`, `compare`, `view`, `issues`, `claims`, `context-pack`, `--as-of` slices, and MCP tools/resources.
  - Standardized truncation envelope `{truncated, returned_count, total_count, next_cursor, omitted_summary}` on `query --limit/--cursor`, `delta --limit/--cursor`, lean MCP tools, and truncated/v2 `context-pack` without silently stripping provenance.
- **First-class `posture: candidate`, explicit `$absent` unset & non-deadlocking multi-entity rules (F-12, F-01):**
  - Candidate claims (`{"posture": "candidate", "value": ...}` or `stage-write --posture candidate`) are stored for review/cross-check without overwriting governing values, feeding calcs, or satisfying/triggering requirement checks.
  - `sot.py confirm-candidate` promotes a candidate to governing only when confirmed by a **different** actor (Separation of Duties; self-confirmation denied); `sot.py reject-candidate` removes it cleanly.
  - Explicit `{"$absent": true, "reason": "..."}` sentinel unambiguously distinguishes unset/not-applicable fields (and individual stages) from JSON `null`.
  - Multi-entity floor requirements no longer deadlock unrelated single-entity writes or partial monotonic repairs (White Rose F-01); cross-entity `*_ref` floor rules permit governed step-by-step migration under an approved `change_request_ref`.
- **Lean MCP profile (`sot_pkg/mcp_profiles.py`, `--mcp-profile lean|full`, `SOT_MCP_PROFILE`):**
  - Added `lean` profile exposing 10 orthogonal verbs (`sot_brief`, `sot_query`, `sot_subject`, `sot_diff`, `sot_impact`, `sot_preflight`, `sot_commit`, `sot_lease`, `sot_validate`, `sot_sync`): **5,332 B** vs **40,988 B** for `full` (34 tools) — an **87.0% schema byte reduction**.
  - Default remains `full` in `v2.0.0-alpha.3` for backward compatibility; `lean` is recommended and scheduled to become default at `v2.0` final.
- **Compatibility & tests:**
  - 28 new tests in `tests/test_v2_0_alpha3.py` (**188 total**, green on Python 3.10–3.13).
  - Exact **0 B delta** verified on v1 fixtures (`fixtures/brenham-house` discover 3,059 B / context-pack 7,202 B; `fixtures/microgrid` discover 1,203 B / context-pack 2,138 B).

## [2.0.0-alpha.2] - 2026-12-29

### Added — v2.0-alpha Increment 2: Lifecycle Stages, Bi-Temporal Facts, S2 Calibration Windows & Preflight
- **Coexisting lifecycle stages (`sot_pkg/stages.py`, RFC Pivot 2 / V2):**
  - Entity fields may hold staged envelopes `{"governing": "purchased", "stages": {"design": ..., "specified": ..., "purchased": ..., "as_built": ...}}` (stage vocabulary configurable in `manifest.json` via `lifecycle_stages`).
  - Each stage carries its own provenance and composes cleanly with typed quantities and tolerances.
  - New `stage-write` and `set-governing` CLI commands + MCP tools: writes target a stage without clobbering sibling stages; changing `governing` is a governed write (requires verifying role or approved change request).
  - Requirement checks and calc input contracts resolve `governing` by default or target a named stage (`field@as_built` or `stage: "as_built"`).
  - Stage divergence beyond tolerance (e.g. design 10 ± 0.2 mm vs as-built 9.6 mm) surfaces automatically as structured `stage_divergence` review items in `validate`.
  - `read`, `context-pack`, `view`, and `_diff_data` render staged fields compactly (governing value + short stage summary) with 0 B delta on v1 stores.
- **Bi-temporal facts (`sot_pkg/temporal.py`, RFC Pivot 3 / T1, T2):**
  - Optional `effective_at` (valid time) and `effective_until` alongside immutable recorded `timestamp` on any event (`propose`, `stage-write`, `set-governing`, `record-drift`).
  - `--as-of` (recorded-time replay by seq, event_id, or ISO timestamp) and `--effective-at` (valid-time slice) on `read`, `view`, and `validate` (CLI + MCP).
  - Late-arriving backdated facts append cleanly without rewriting log history; valid-time replay orders entity revisions by `(effective_at, seq)` and flags overlapping downstream calcs suspect (`backdated_fact`).
- **S2 calibration validity windows & drift discovery (`sot_pkg/temporal.py`):**
  - Instrument entities (`kind: "instrument"`) declare `data.calibration = {valid_from, valid_to, certificate?, policy?}`.
  - Measurements referencing an instrument (`--instrument`, `field_provenance.<f>.instrument`, or stage provenance) are checked against the window using `effective_at` (`reject` pre-commit or `warn` + suspect per policy).
  - New `calibration.drift_discovered` event + `record-drift` CLI/MCP tool retroactively flags only measurements and downstream calcs inside `[out_of_tolerance_since, detected_at]` as `calibration_drift` suspect.
- **Write preflight `may-write` (`sot_pkg/preflight.py`):**
  - Read-only CLI + MCP preflight (`may-write <subject[.field[@stage]]>`) returning `allowed`, `needs_change_request`, or `denied` with reasons and actionable hints (role permissions, authority policy/SoD, active baselines, stage governing-switch rules, holds/sealed status, active leases).
- **Repo agent guide & lifecycle demo:**
  - Added concise root `AGENTS.md` (<50 lines) for coding agents working on this repo.
  - Added `fixtures/lifecycle-demo/` and `docs/lifecycle-walkthrough.sh`, plus 24 new tests in `tests/test_v2_0_alpha2.py` (160 total, green on Python 3.10–3.13) and a forbidden-write recognition check in `bench.py`.

## [2.0.0-alpha.1] - 2026-12-29

### Added — v2.0-alpha Increment 1: Typed Quantities (RFC Pivot 1 + S1)
- **Typed quantity values (`sot_pkg/quantities.py`):**
  - Entity fields may now store compact quantity objects `{"v": 235, "unit": "barg", "tol"?: {...}, "unc"?: {...}, "case"?: "max", "atm_ref"?: {...}}` alongside legacy bare numbers.
  - Events persist quantities **as written** (source fidelity); canonical SI values are computed deterministically on read/validate/materialize against the store's governed unit table.
  - Strict number-locale parsing (`parse_number`, `parse_quantity`) refuses ambiguous decimal-comma strings like `"1,005"` unless an explicit locale (`"comma"` or `"dot"`) is declared, and rejects string `v` on writes.
- **Dimension-typed schemas & governed unit table:**
  - `manifest.json` (or `schemas/fields.json`) can declare `field_schemas` by entity kind with `dimension`, optional `kind` (`absolute`|`delta`), optional `ref` (`gauge`|`absolute`), and `default_unit`. Wrong-dimension or wrong-kind writes are hard-rejected pre-commit with actionable hints.
  - Built-in stdlib unit table covers SI + common engineering units (`bar`, `barg`, `bara`, `psi`, `psig`, `psia`, `kPa`, `MPa`, `mm`, `m`, `in`, `ft`, `degC`, `degF`, `K`, `ddegC`, `ddegF`, `dK`, `kg/h`, `t/h`, `kg/m3`, `ppm`, …).
  - New governed `unit.defined` event, CLI `define-unit`, and MCP `define-unit` tool allow extending the unit table inside the audit log.
- **Affine vs delta temperature & gauge/absolute pressure rules:**
  - Absolute temperatures convert with an offset (`10 degC == 50 degF`), while delta temperatures scale only (`10 dK == 10 ddegC == 18 ddegF`).
  - Strict arithmetic guards (`q_sub`, `q_add`, `to_si_for_mul_div`): `abs - abs -> delta`, `abs + delta -> abs`, `abs + abs -> error`, and multiplication/division forces kelvin (`K`).
  - `barg` vs `bara` conversions require a declared `atm_ref` (store-level or per-value) or fail loudly; ambiguous neutral `bar` vs `barg`/`bara` is rejected.
- **Tolerance worst-case & uncertainty guard-band requirement checks:**
  - Predicates (`<=`, `<`, `>=`, `>`, `==`, `!=`, and `*_ref` ops) convert compatible units automatically and compare worst-case tolerance edges (`abs`, `rel`, `plus`/`minus`, `min`/`max`).
  - Optional measurement uncertainty (`unc`, S1) applies ISO 14253-1 guard bands: readings whose uncertainty band straddles the limit report `status: "indeterminate"` (surfaced as a warning rather than pass or fail).
- **Typed calculator I/O contracts:**
  - `bind-calc` accepts optional `--input-contracts` (`dimension`, `kind`, `unit`) and `--output-contract`. `recompute` validates and pre-converts inputs into `snap["typed_inputs"]`, refuses e.g. an absolute `20 degC` where a delta temperature is required, and automatically tags calc outputs with their declared unit.
- **Legacy migration & compact agent surfacing:**
  - Bare numbers on dimensioned fields emit non-blocking `[info:unitless]` notices (preserving `validate --strict` parity with v1.8.1 F-23). New `migrate-units` CLI/MCP command upgrades them using schema `default_unit` and records `field_provenance.<f>.origin = "inferred"`.
  - Compact formatting in `view`, `context-pack` summaries, opt-in `read --normalized`, and a 104-byte `units` block in `discover` (0 bytes on legacy v1 stores).
- **Demo fixture, walkthrough & tests:**
  - Added `fixtures/quantities-demo/`, `docs/quantities-walkthrough.sh`, and 23 regression tests in `tests/test_v2_0_alpha1.py` (136 total tests passing on Python 3.10–3.13).

## [1.8.1] - 2026-12-29

### Fixed — White Rose Cycle 3 Hotfix (F-20..F-23, F-27..F-29)
- **Cold-start governance orientation (F-20):**
  - Added compact `governance` block (`authority_policy`, `change_control`, `active_baselines`, `require_field_provenance`, optional `separation_of_duties`) to `discover --json`, text `discover`, and `schema` (`store_capabilities.governance`).
  - Added `under_change_control` (and `baselines` when active) to `context-pack`'s `subject_record` so cold-start agents know before writing that a CR is required (+29–63 B per context-pack; +149–449 B on `discover --json`).
- **Rejected partial CR warnings & strict validation (F-21, F-22):**
  - `cr transition --to rejected` now emits a stderr `WARN:` and structured `warnings` / `linked_events` fields in JSON when rejecting a CR with linked implemented events.
  - `validate` (and `validate --strict`) now surfaces open `cr_partial_implementation_rejected` and `overlapping_change_request` suspect items as warnings so CI gates catch orphaned edits and CR collisions.
- **Legacy provenance under `on_write` (F-23):**
  - `require_field_provenance: "on_write"` no longer fails `validate --strict` on untouched legacy entities: legacy missing-provenance notices are reported as advisory `INFO` (and optionally gated by `manifest.provenance_cutoff_seq`), while new unflagged writes remain rejected at write time.
- **Implemented CR overlap flow (F-28):**
  - `propose --change-request` now emits a `cr_hint` reminding agents to transition applied CRs to `implemented`; overlapping-CR suspect warnings include the same transition hint, and `implemented` CRs no longer trigger false-positive overlap warnings.
- **Actionable error hints (F-27, F-29):**
  - Invalid `field_provenance.<field>.kind` values such as `"calculated"` now suggest `kind="derived", origin="calculated"` (and clarify `kind` vs `origin` in schema docs).
  - Schema enum-drift errors in `validate` now include `hint: run 'sot.py upgrade-schemas'`.
- **Tests:** 5 new regression tests in `tests/test_v1_8_1.py` (113 tests total, verified on Python 3.10 and 3.13). Thanks to **White Rose Cycle 3** for surfacing every item in this hotfix.

## [1.8.0] - 2026-12-29

### Added & Hardened — Governance Hardening (25 `known-gaps.md` cases closed, zero new dependencies)
- **Authority hardening (M2, M3, M4, M5, W4, C7):**
  - Fail-closed policy loading: configured-but-missing, unreadable, malformed, or invalid-mode `authority_policy` / `authority_policy_file` raises `AuthorityError` instead of disabling enforcement.
  - Closed reproduced bypasses: pre-approved CR creation, reopening closed CRs via generic `propose`, widening `affected_targets`/`approved_fields` on approved CRs without `approve_change`, `field_provenance`-only revisions, and all equivalent waiver paths (`waiver.granted`, `req_status: waived`, `verification.status: waived`, relaxing approved constraints).
  - Added `separation_of_duties` (boolean or `{conflict_resolution, change_approval, waiver_approval}`) and `allow_floor_waivers` (default `false`).
  - HTTP MCP identity binding: `--principals-file` (`SOT_MCP_PRINCIPALS_FILE`) maps Bearer tokens to `{actor, role}` principals with constant-time comparison, rejects spoofing (`-32003`), and records `actor_assurance: "token_bound"` on events (`"self_asserted"` on CLI/stdio). Added optional `--audit-log` (`SOT_MCP_AUDIT_LOG`) for JSONL HTTP read/write access logging.
- **Change control scoping & composable baselines (C1, C2, C3, C5, C6, M1):**
  - Field-level CR authorization (`affected_targets` dicts with `fields`, `approved_fields`, CLI `cr create --fields`), CR `--expires-at`, overlapping open CR detection (`overlapping_crs` / `overlapping_change_request`), and rejected partial-CR cleanup flags (`cr_partial_implementation_rejected` / `needs_cleanup: true`).
  - Composable active baselines (`baseline create --subjects --discipline`): freezing discipline B no longer releases discipline A's change control.
  - Optimistic concurrency on `propose` / `simulate` via `--expected-version` / `--if-match` (MCP `expected_version` / `if_match`) and opt-in `require_expected_version: "enforce"` in `manifest.json`.
- **Scoped waivers & operating/load cases (W1–W8):**
  - Added `waiver.granted` / `waiver.closed` events, `sot_pkg/waivers.py`, `sot.py waiver grant|close|list`, `view waivers`, and MCP `waiver` tool (28 tools total).
  - Waivers pin `requirement_version`, `calc_binding`/`output`/`required`, `actual`, and `sources`, carry linked `conditions[]` requirements, `expires_at` / `review_by`, and mandatory `residual_risk`, and evaluate deterministically to `active | needs_reapproval | expired | ready_to_close | closed`. Requirements support operating/load-case constraints (`case` / `cases[]`).
  - Surfaced in `view waivers`, `view traceability` (never counted as `verified_clean`), and `view suspect` (`waiver_basis_changed`, `waiver_condition_violated`, `waiver_expired`, `waiver_review_due`, `waiver_hierarchy_mismatch`, `waiver_ready_to_close`, `legacy_waiver`).
- **Fresh provenance & sourced-field protection (V3, V4):**
  - Changed non-exempt values require refreshed `field_provenance` (no auto-carried `approver`/`specifier`): warns + `stale_provenance` suspect by default, errors under `require_field_provenance: "strict"`.
  - `protect_sourced_fields` validates `decision_ref` exists in store entities/events and catches provenance-only downgrades (`sourced` → non-`sourced`).
- **Calc live currency & transitive propagation (K5, R3, R4, C9):**
  - `binding_state` / `check-stale` (with `--json`) report `pinned_freshness` and `live_freshness` separately; live calc-bound requirement checks require live currency (`unverified (calc not current)`).
  - Flags `requirement_verification` in `view suspect` when an allocated entity is revised after verification passed; propagates parent requirement changes to children (`parent_requirement_changed`) and rejects `parent_id` cycles; makes `impact` transitive (`transitive_targets`, `max_depth`).
- **Docs, demo & tests:** Added [`docs/soc2-mapping.md`](docs/soc2-mapping.md), updated [`docs/known-gaps.md`](docs/known-gaps.md), extended `fixtures/governance-demo` and `docs/governance-walkthrough.sh` with composable baselines and scoped operating-case waivers, and added `tests/test_v1_8.py` (108/108 tests passing on Python 3.10–3.13; existing fixtures validate unchanged).
## [1.7.1] - 2026-12-28

### Added — Calc-Bound Requirements & Calculated → Specified Handoff
*(From an owner question about calculated vs. specified pipe ID.)*
- **Reference comparison operators (`sot_pkg/predicates.py`):** Added `gte_ref`, `lte_ref`, `gt_ref`, and `lt_ref` (extending `eq_ref`) with optional non-negative `tolerance`. Constraints can reference either another entity field or a live calc binding result output (`{"binding": "<binding_id>", "output": "<key>"}`, `ref_binding`/`ref_output`, or `"calc:<binding_id>:<key>"`).
- **Calc freshness checks in `validate`, `simulate`, and `propose`:** Calc-bound requirements evaluate against live binding results and report `unverified (calc stale)` / `unverified (calc unrun)` instead of passing when the referenced binding is stale, unrun, retired, or missing. `simulate` evaluates calc-bound requirements after recomputing affected bindings (including inherited ephemeral bindings).
- **Recompute propagation to `view suspect` & `impact`:** When `recompute` changes a binding output, affected allocated/specified values appear in `sot.py view suspect` as `calc_requirement_violated` or `calc_basis_changed` (cleared via `confirm-suspect`), and appear in `sot.py impact <binding|entity>`.
- **Calculated → specified promotion helper:** `sot.py propose ... --supersedes-calc <binding>:<output>` (or `<field>=<binding>:<output>`) records `field_provenance.<field>.basis = {binding, output, value_at_time, run_event_id}` so `view traceability` displays the full calculated → specified handoff (e.g., calculated min 1.75 → ordered 2.067 per PO). Also wired `--rebind` and `--record-run` on `bind-calc`.
- **Demo & tests:** Extended `fixtures/governance-demo` and `docs/governance-walkthrough.sh` with a domain-neutral supply-header sizing example; added 4 regression tests in `tests/test_v1_7_1.py` (102/102 passing on Python 3.10–3.13; existing fixtures validate unchanged).

## [1.7.0] - 2026-12-28

### Added — Governance Layer (Zero New Dependencies)
- **Authority & hierarchy (`sot_pkg/governance.py`)** *(inspired by a post from `@AtMemAi` on X)*:
  - Declarative `authority_policy` (in `manifest.json` or `authority_policy_file`) mapping `role × entity kind / subject / field pattern → allowed actions` (`assert`, `supersede`, `resolve_conflict`, `approve_change`, `waive_requirement`, `approve`, `baseline`, `read`) with `off | warn | enforce` modes, enforced in `simulate`, `propose`, and `validate`.
  - Configurable `source_trust_tiers` (default: `regulator > client_spec > approved_design > standard > vendor_data > calculated > assumption`) ranking competing values in `view authority`.
  - Role-scoped reads in `sot.py context-pack <subject> --role <role>` (and MCP `context-pack`) via `authority_policy.read_scopes`, reporting `redacted_nodes` and `redacted_fields`.
- **Change management, baselines & impact analysis:**
  - Named immutable baselines (`baseline.created` event; `sot.py baseline create|list|drift`, MCP `baseline`) pinning `seq`, `state_hash`, and `entity_versions`, with optional post-baseline `change_control` (`off | warn | enforce`).
  - First-class `change_request` entities (`sot.py cr create|assess|transition|list`, MCP `cr`) with lifecycle `proposed → assessed → approved|rejected → implemented → verified → closed`, approvals, and linked events (`--change-request` / `change_request_ref`).
  - Downstream impact analysis (`sot.py impact`, MCP `impact`) reporting dependent requirements, calc bindings, derived fields, referencing entities, open conflicts/issues, and frozen baselines.
- **Requirements management & traceability:**
  - Compatible extension of `requirement` entities with `statement`, `rationale`, `source` (document + revision), `req_status` (`draft|approved|superseded|waived`), `parent_id`, `allocations[]`, and `verification` (`method`, `status`, `evidence`).
  - End-to-end traceability matrix (`sot.py view traceability`) and automatic suspect flagging on requirement revision or supersession.
- **Specified-value provenance, document register & suspect queue:**
  - Compatible extension of `field_provenance` with `origin` (`specified|designed|calculated|measured|assumed`), `specifier`, `approver`, and `sources[].revision` / `clause`.
  - Controlled `document` entities (`kind: "document"`); revising a document deterministically flags downstream values and requirements in `sot.py view suspect` until cleared via `sot.py confirm-suspect` (`suspect.confirmed` event, MCP `confirm-suspect`) or revision.
- **Approvals & governance views:**
  - Append-only `approval.recorded` sign-offs (`sot.py approve`, MCP `approve`) checked against `authority_policy`.
  - Five new built-in views (Markdown & JSON): `view traceability`, `view suspect`, `view changes`, `view baselines`, `view authority`.
- **Demo fixture & design doc:** `docs/design/v1.7-governance.md`, `docs/governance-walkthrough.sh`, and `fixtures/governance-demo/` (`validate --strict` clean).
- **Tests:** 7 new regression tests in `tests/test_v1_7.py` (98/98 passing on Python 3.10–3.13; all existing fixtures validate unchanged).

## [1.6.0] - 2026-12-28

Security hardening release addressing two issues reported by @alexmus_amqic on X. All changes are zero-dependency (Python 3.10+ stdlib only) and backward compatible with existing stores.

### Added
- **HMAC-SHA256 signed checkpoints & external head anchoring** *(reported by @alexmus_amqic on X)*:
  - `sot.py checkpoint [--signing-key-file <path>]` (or env `SOT_SIGNING_KEY_FILE` / `SOT_SIGNING_KEY`) signs `checkpoint.sealed` payloads with HMAC-SHA256, recording `sig_alg`, a 16-hex-char `key_id` fingerprint, and `signature` without ever storing the key inside the store.
  - `sot.py anchor export [--out <file>] [--signing-key-file <path>] [--json]` emits a compact signed external anchor record (`head_event_id`, `head_seq`, `head_hash`, `event_count`, `state_hash`, `timestamp`, `key_id`, `signature`) to pin store history outside the store (e.g., a separate repo, git tag, release asset, or separate host).
  - `sot.py verify [--anchor <file>] [--signing-key-file <path>] [--json]` (and `checkpoint --verify --anchor <file>`) replays the full hash chain, verifies checkpoint and anchor signatures, and fails clearly if history was rewritten, truncated, or forked. Unsigned checkpoints are reported as warnings rather than errors so existing stores keep working.
- **Short-lived, single-use SSE ticket endpoint** *(reported by @alexmus_amqic on X)*:
  - Added `POST /mcp/events/ticket` (requires `Authorization: Bearer <token>` and a valid `Mcp-Session-Id`) to issue a 60 s, single-use, session-scoped ticket valid only on `GET /mcp/events?ticket=<ticket>` for clients such as browser `EventSource` that cannot set custom headers.

### Changed
- **Reject `?token=` query-string auth on HTTP MCP** *(reported by @alexmus_amqic on X)*:
  - `sot_pkg/mcp_http.py` now accepts bearer tokens strictly via the `Authorization: Bearer <token>` header and rejects `?token=` across all endpoints with `HTTP 401` pointing to the header or `POST /mcp/events/ticket`, preventing token leakage into proxy and access logs. Tokens and tickets are never logged or echoed in error responses.
- **Threat model documentation:** Added a concise threat model to `SECURITY.md` documenting what the hash chain alone protects against vs. signed checkpoints and external anchors.

### Verification
- Test suite expanded to **91/91 passing** (added `tests/test_v1_6.py` covering signed checkpoints, external anchor tamper/truncation/wrong-key detection, Bearer-only auth, `?token=` rejection, single-use SSE tickets, and ticket expiry across Python 3.10–3.13).

## [1.5.0] - 2026-12-28

Driven by empirical friction findings (F-10 through F-19) from Cycle 2 of the live 4-agent UK White Rose CCS FEED testbed (`testbed/white-rose-ccs`, 56 concurrent events with 0 collisions on v1.4.0). All changes are backward compatible with existing stores and fixtures.

### Added
- **Canonical `field_provenance` item schema & normalization (F-10, P1):** Standardized `sources[]` items as `{document, page?, table?, ref?}` and `competing[]` items as `{value, source}`. Legacy string forms (and `doc` key aliases) are accepted, normalized on read and write, and emit explicit warnings. Full schema exposed in `schema --op propose`, `schema --event entity.*`, and `schemas/`.
- **Incremental `require_field_provenance` modes & exemptions (F-15, P1):** `require_field_provenance` now accepts `true | "strict" | "on_write"`, plus manifest `provenance_exempt_keys` and `provenance_exempt_kinds` (with sensible default structural exemptions). In `"on_write"` mode, new/changed fields are strictly enforced on writes while `validate` reports legacy gaps as warnings rather than errors.
- **Key deletion via `propose --unset k1,k2` (F-12, P1):** Documented null-tombstone deletion (`{"key": null}`) in `entity.revised` schema and added `--unset` on `propose`, automatically removing orphaned `field_provenance` entries.
- **New CLI subcommands & ergonomics (F-16–F-19, P2):** Added `sot.py issues [--state open|resolved|all] [--affects <id>] [--severity <sev>]`, `sot.py leases` (alias for `lease --list`), `sot.py upgrade-schemas [--dry-run]`, `--role` on `validate` and `schema`, `"issue"` in `evidence[].kind`, and provenance-only `entity.revised` (omitted or empty `--data`).

### Changed
- **Compact, attributed `delta` by default (F-11, P1):** Each changed entity now reports `last_event_id`, `role`, `actor`, `rationale`, `changed_fields` (old→new scalar values), and compact `provenance_kinds` only; full `field_provenance` maps moved behind `--full-provenance` (White Rose `delta --since evt-0066` shrank 65.3%: 90,358 B → 31,349 B while adding full attribution and diffs).
- **Upgraded `view assumptions` (F-13, P1):** Defaults to `manifest.default_input_set`, accepts `-s @head`, and aggregates field-level `assumed` and `conflicted` entries across all entities in both Markdown and JSON outputs.
- **No silent key drops in `context-pack` (F-14, P1):** Removed the silent 12-key scalar cap in summary mode and enforced an exact `truncated_fields[]` invariant whenever any `subject_record.data` key is omitted.

### Verification
- Test suite expanded to **84/84 passing** (including `tests/test_v1_5.py` reproducing F-10 through F-19).
- Verified on a copy of the Cycle 2 White Rose CCS store: `upgrade-schemas` refreshed all 7 schemas, and `validate` passed cleanly (`ok: true`, 0 errors) with both `require_field_provenance: "on_write"` and `protect_sourced_fields: "require_decision_ref"` enabled while rejecting new unflagged writes.

## [1.4.0] - 2026-12-28

Driven by empirical friction findings (F-01 through F-09) from Cycle 1 of the unscripted UK White Rose CCS FEED multi-agent testbed (`testbed/white-rose-ccs`, 4 engineering roles + read-only reviewer, 66 events, 74 CLI calls). All changes are backward compatible with existing stores and fixtures.

### Added
- **First-class field-level provenance (F-02, P0):** Optional `field_provenance` map on entity envelopes and event payloads (`kind`: `sourced` | `assumed` | `conflicted` | `derived`, `sources[]`, `competing[]`, `rationale`, `decision_ref`), with CLI `--field-provenance` and MCP `propose` support. Surfaced in `read`, `query`, `delta`, and MCP tools.
- **Opt-in manifest provenance guards (F-02, P0):** `require_field_provenance: true` (rejects new/changed data fields lacking provenance, and requires `rationale` when `kind == "assumed"`) and `protect_sourced_fields: "require_decision_ref"` (rejects overwriting a `sourced` field unless a non-empty `decision_ref` is provided). Enforced across `propose`, `simulate`, and `validate`.
- **Co-signed multi-role `simulate` batches (F-01, P0):** Optional per-entity and per-revision `role`, `actor`, and `rationale` overrides in `simulate` patches, with per-actor lease enforcement under `--respect-leases`.
- **New requirement predicate operators (F-04, P1):** Cross-entity `all_equal` and `eq_ref`, wildcard/kind targeting (`target_kind` and glob patterns in `target`), and presence operators `exists` and `non_empty`.
- **Explicit `truncated_fields[]` and inline provenance tags in `context-pack` (F-03, P1):** Compact `provenance_tags` (e.g. `[assumed]`, `[conflicted]`, `[sourced]`) are preserved under every token budget (including backward-compatible fallback for legacy `data._provenance`), and `truncated_fields[]` lists any pruned subject fields.

### Changed
- **Delta-violation / monotonic-repair semantics on `propose` and `simulate` (F-01, P0):** Fixes the multi-entity floor-requirement deadlock. Writes are rejected only if they introduce a new floor violation or modify a violating field without fixing it. Unrelated writes and partial repairs succeed while `validate --strict` continues reporting all remaining violations.
- **Compact default `schema` summary (< 2 KB) (F-05, P1):** `sot.py schema` now returns a compact summary index (1,560–1,650 B vs. 61–63.5 KB in v1.3.0, a 97.4% reduction). Full dump moved behind `--full`; `discover` `next_reads` now points agents to `sot.py schema --event <type>`.
- **Uniform `--json` across all subcommands (F-06, P2):** `read`, `context-pack`, `propose`, `compare`, `resolve`, `check-stale`, `recompute`, `bind-calc`, `append`, and `export-delta` now accept `--json`.
- **`--evidence` help & JSON support (F-07, P2):** `propose --help` documents repeatable `kind:ref` syntax and `--evidence` now also accepts JSON object/array strings.
- **`issue.raised` payload aliases (F-09, P2):** Accepts `entity.created`-compatible `title`, `refs`, and `data` aliases alongside legacy `summary`/`affects`/`severity`.

### Verification
- Test suite expanded to **78/78 passing** (including `tests/test_v1_4.py` reproducing F-01 through F-09).
- Replayed the exact White Rose CCS Round 1 deadlock state (46 seed events, 3 floor violations): unrelated writes and sequential partial repairs by separate roles now pass cleanly and converge to `validate --strict` clean.

## [1.3.0] - 2026-12-28
- O(delta) `propose`/`simulate`/`materialize` scale pivot (up to 9.0x faster `simulate` p99, 1.95x HTTP burst throughput at 1,050+ events), `set_root()` cache preservation, and conservative disjoint-entity `sync --rebase`.

## [1.2.0] - 2026-12-28
- HTTP RWLock concurrency, thread-local stdio capture, SSE initial-connect auto-flush, and `query` MCP schema clarity.

## [1.1.0] - 2026-12-28
- Phase 1 pivot: lease RBAC enforcement, machine-enforced requirement-to-entity predicates (`sot_pkg/predicates.py`), `@head` defaults, strict `manifest.json` validation, read-only `simulate`, and manifest-extensible `entity_kinds`.

## [1.0.0] - 2026-12-28
- Initial open-source MIT release: append-only hash-chained event log, layered requirements, named input sets, external deterministic calc bindings, token-budgeted `context-pack`, stdio + HTTP/SSE MCP server, interactive viewer, illustrated paper, and 18-episode build series.
