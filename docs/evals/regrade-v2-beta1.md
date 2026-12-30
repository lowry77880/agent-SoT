# Independent Regrade of `agent-SoT` `v2.0.0-beta.1` Against Clean-Room Requirements

**Evaluation Date:** December 30, 2026  
**Grader Role:** Independent, skeptical grader  
**Target Graded:** `agent-SoT` at tag `v2.0.0-beta.1` (commit `60592fa933bed87218519b043314b14dfb4957f4`, `/workspace/house-sot`)  
**Requirements Specification:** [`cleanroom-blind/requirements.md`](cleanroom-blind/requirements.md) (36 requirements: FR-01–FR-28, QA-01–QA-08)  
**Prior Baseline:** `v2.0.0-alpha.4` in [`cleanroom-blind-comparison.md`](cleanroom-blind-comparison.md) (10 Satisfied, 20 Partial, 6 Gap)  
**Verification Method:** Direct inspection of `sot_pkg/` modules, full unit test run (`python3 -m unittest discover -s tests -p "test_*.py"` → 275/275 OK in 196.9s), and live CLI + Python verification and adversarial bypass testing against a fresh scratch store under `/tmp/sot-regrade-scratch` and `fixtures/white-rose-governance/`.

---

## 1. Executive Scorecard Summary

| Release | Satisfied | Partial | Gap | Total | Basis |
|---|---:|---:|---:|---:|---|
| `agent-SoT` `v2.0.0-alpha.4` (prior) | 10 | 20 | 6 | 36 | [`cleanroom-blind-comparison.md`](cleanroom-blind-comparison.md) |
| **`agent-SoT` `v2.0.0-beta.1` (this regrade)** | **22** | **14** | **0** | **36** | Code + live CLI & bypass verification (`60592fa`) |
| **Net Delta** | **+12** | **-6** | **-6** | — | All 6 prior Gaps closed (4 → Satisfied, 2 → Partial) |

**Key takeaway:** `v2.0.0-beta.1` eliminates all 6 prior Gaps and doubles the Satisfied count from 10 to 22 while staying 100% stdlib-only. However, adversarial testing uncovered real bypasses in **FR-08** (unilateral edits to `interface_boundary` itself and reuse of stale historical approvals) and **FR-22** (in-place `entity.revised` mutations by an agent on an already-`Verified` safety-critical entity), plus a crash bug in **FR-27** (`sot.py handover` throws `AttributeError` on any store containing issues). Those three items remain **Partial**.

---

## 2. Full 36-Requirement Scorecard

Legend: **Satisfied** = mechanism exists, works end-to-end in live CLI/code checks, and meets acceptance criteria without material bypasses; **Partial** = core pieces exist but miss acceptance criteria, have a verified bypass, or fail on real inputs; **Gap** = not modeled.

### 2.1 Functional Requirements (FR-01 – FR-28)

| ID | Requirement | Grade | Concrete Evidence (`v2.0.0-beta.1`, `60592fa`) |
|---|---|---|---|
| **FR-01** | Complete value provenance | **Partial** | `sot_pkg/provenance.py:check_field_provenance_events` only enforces provenance when `manifest.json` opts into `require_field_provenance: true` (off by default on `sot.py init`), exempts default keys/kinds, and omits mandatory org/bbox fields. |
| **FR-02** | Context-qualified values | **Satisfied** | `sot_pkg/context_values.py` + `sot.py context-write` verified live: unfiltered `read spec.tp13_export` returned both `maop` `$context_values` slots with qualifiers and `context_fields_summary`; `read --context mode=normal` filtered to 1 slot. |
| **FR-03** | Footnotes, caveats & qualifiers | **Satisfied** | `sot_pkg/caveats.py:extract_entity_caveats` + `sot_pkg/read_status.py:enrich_entity_read` verified live: `read spec.hipps_setpoint` returned inline `field_caveats` (`Note 1`, `modifies_basis: true`) without a separate lookup. |
| **FR-04** | Dimensional units & verbatim preservation | **Satisfied** | `sot_pkg/units_builtin.py` + `sot_pkg/quantities.py:convert_quantity` verified live: `mol%`→`ppm_mol` and `bar g`→`barg` convert; `mol%`→`wt%`, `wt%`→`vol%`, `MWe`→`MWth` raise `DimensionMismatchError`, `barg`→`bara` without `atm_ref` raises `UnitConversionError`; `verbatim` is preserved in `read` and `read --normalized`. |
| **FR-05** | Canonical entity resolution & aliases | **Satisfied** | `sot_pkg/aliases.py:resolve_entity_alias` verified live: `alias resolve Bramston` and `batch-get Bramston,...` resolved to `station.barmston` (`match_type: "typo_fuzzy"`, `edit_distance: 1`), while colliding alias `TP-99` refused to guess (`found: false`, `read TP-99` exit 2). |
| **FR-06** | Structured requirements & decomposition | **Satisfied** | `sot_pkg/governance.py` (`parent_id` decomposition + cycle checks), `sot_pkg/predicates.py` (machine-checkable predicates), and `sot_pkg/vv.py` (independent evidence-backed `vv.recorded` verification). |
| **FR-07** | Bidirectional traceability | **Satisfied** | `sot_pkg/lineage.py:lineage`/`lineage_impact`, `sot_pkg/governance.py:build_traceability_matrix`, and `compute_impact_analysis` traverse forward/backward with explicit edge types. |
| **FR-08** | Multi-org interface & battery-limit control | **Partial** | `sot_pkg/gov_rules.py:_check_dual_party` blocked 0-party, 1-party, and same-actor multi-party edits (`3a`–`3c`), but live bypasses proved any contributor can edit `interface_boundary` itself to drop `controlled_targets` (`3d`, `gov_rules.py:405` exempts `kind != "interface_boundary"`) and subsequent unilateral edits reuse old approvals (`3f`, `gov_rules.py:282-290`). |
| **FR-09** | Plant-wide & cross-discipline constraints | **Partial** | `sot_pkg/predicates.py` + `sot_pkg/set_bindings.py` support kind/selector predicates, but there is no `CONTAINS` hierarchy or automatic inherited plant-wide/zone-scoped constraint lookup on subordinate entity queries. |
| **FR-10** | Immutable history & supersession | **Satisfied** | Hash-chained append-only `events/events.jsonl` (`sot_pkg/core.py`), bi-temporal replay (`sot_pkg/temporal.py`), `sot_pkg/read_status.py:_is_superseded`, and `sot_pkg/provenance.py:protect_sourced_fields`. |
| **FR-11** | Automated cross-document conflict detection | **Partial** | `sot_pkg/read_status.py:compute_entity_status_flags` surfaces inline `conflicted` flags from open conflict issues (verified live on `spec.tp13_export`) and competing `$candidates`, but core writes still do not auto-create conflict records across arbitrary documents. |
| **FR-12** | Change proposal & impact analysis | **Satisfied** | `change_request` + `check_change_control_events` (`sot_pkg/governance.py`) isolate post-baseline writes; `compute_impact_analysis` and `sot_pkg/simulate.py` compute downstream impact pre-commit. |
| **FR-13** | Propagation tracking after approved changes | **Partial** | `sot_pkg/read_status.py:compute_entity_status_flags` (lines 125–146) now attaches inline `stale` on point reads for suspect items and stale calc bindings alongside `view suspect`/`confirm-suspect`, but arbitrary entity-to-entity `refs`/`DEPENDS_ON` links still do not cascade staleness to 100% of dependents. |
| **FR-14** | Baseline snapshots & phase-gate freezes | **Partial** | `baseline.created` and `sot_pkg/governance.py:baseline_drift` compare head vs. one baseline, but `rg -n "diff.baseline\|diff_baseline" sot_pkg/` returned 0 hits — still no direct `diff-baselines(A, B)` command. |
| **FR-15** | First-class decision & rationale records | **Partial** | `decision` entities and `decision.recorded` exist (`sot_pkg/core.py`), but there is still no enforced schema for structured evaluation criteria, deciding authority, supporting evidence refs, or conditionality. |
| **FR-16** | Rejected alternatives & reopen triggers | **Satisfied** | `sot_pkg/gov_rules.py:validate_rejected_alternative_data`/`query_rejected_alternatives` + `sot.py rejected-alt add/list/query` + `fixtures/white-rose-governance/` verified live (5 seeded rejected alternatives with `reason`, `evidence_refs`, `reopen_conditions`, `decision_ref` surfaced in `discover --json` and `handover --json`). |
| **FR-17** | Explicit assumption register & invalidation cascade | **Partial** | `sot_pkg/views.py:render_assumptions` and `sot_pkg/handover.py:163` aggregate `assumed` fields, but assumptions are not first-class tracked entities with owner/deadline/range and invalidating one does not cascade staleness to dependents. |
| **FR-18** | Multi-modal artifact registration & partial coverage | **Satisfied** | `sot_pkg/artifacts.py` (`$artifact` blobs) + `sot_pkg/coverage.py` + `sot.py artifact-coverage record/show` verified live: `doc.k31_pids` tracked `text_parsed` (p.1, conf 0.96) and `unparsed_image_only` (p.2), reporting `coverage_ratio: 0.5` and warning linked `equip.thermal_relief`. |
| **FR-19** | Human verification queue for low-confidence extractions | **Satisfied** | `sot_pkg/claims.py` (`$candidates`) isolates provisional extractions from governing values; `confirm-candidate`/`reject-candidate` (`sot_pkg/cli_claims.py`) enforce SoD; `docs/pid-overlay.html` renders the review queue. |
| **FR-20** | Source re-ingestion & revision diffing | **Partial** | `sot_pkg/artifacts.py:artifact_change_suspect_items` detects changed blob hashes, but no structured Rev-A-to-Rev-B assertion alignment preserves human verification status on unchanged items. |
| **FR-21** | Safety-critical & commercial governance tiers | **Partial** | `sot_pkg/gov_principals.py:HUMAN_REQUIRED_TIERS` + `log_bypass_attempt` (`events/security_audit.jsonl`, verified via `sot.py governance-audit --json`) add bypass logging, but governance tier remains opt-in (not required on every managed entity) and in-place `entity.revised` on Verified safety entities is neither rejected nor logged. |
| **FR-22** | Mandatory human approval for safety/commercial tiers | **Partial** | `sot_pkg/gov_principals.py:check_human_principal` blocked self-asserted approve (`1a`), agent-token approve (`1b`), agent `status.changed->Verified` (`1c`), and empty-rationale human approve (`1d`) while allowing valid human-token approval (`1e`), but live bypass `1f` proved an agent can mutate `setpoint` from `235` to `999 barg` on an already-`Verified` safety-critical entity via `entity.revised` keeping `status="Verified"` (`gov_rules.py:396` checks `new_status != old_status`). |
| **FR-23** | Review-ready decision packages | **Partial** | `compute_impact_analysis`, `simulate`, and `handover` exist, but submitting a `change_request` still does not auto-assemble a single citation-backed review package combining diff, provenance, impact, governing requirements, and rejected alternatives. |
| **FR-24** | Complete attribution & non-repudiable audit trail | **Satisfied** | Hash-chained `events/events.jsonl` (`sot_pkg/core.py`), Ed25519 checkpoints (`sot_pkg/signing.py`), `principal_type`/`actor_assurance` stamping (`sot_pkg/gov_principals.py:apply_principal_defaults`), and out-of-band `events/security_audit.jsonl`. |
| **FR-25** | Open holds, TBC/TBD & deferred scope | **Satisfied** | `sot_pkg/gov_rules.py:validate_hold_item_data`/`blocking_hold_items`/`check_hold_item_blocks_verification` + `sot.py hold add/list/close` verified live: open `hold.trv_sizing` blocked `status.changed->Verified` (`2a`), `approve` (`2b`), `vv.recorded pass` on dependent req (`2c`), and contributor `hold close` (`2d`), and surfaced `status_flags: ["held"]` + `hold_ids` on `read` (note: `entity.revised` data edits on blocked targets are not blocked; see §4). |
| **FR-26** | Subsystem maturity & verification-level tracking | **Satisfied** | `sot_pkg/gov_principals.py:MATURITY_LEVELS` (8-level enum) + `validate_maturity_fields` + `sot.py maturity set/get/list` verified live (`sys.offshore_wells` set to `feed_partial_hazid` with gate `HAZID`), surfaced in `discover --json` and `handover`. |
| **FR-27** | Phase-handover & onboarding briefing | **Partial** | `sot_pkg/handover.py:build_handover_brief` works on issue-free stores (`fixtures/white-rose-governance/`), but **crashes** with `AttributeError: 'list' object has no attribute 'values'` at `handover.py:174` on any store with an issue (verified live after `issue.raised`); `unpropagated_changes` also ignores `--scope` and omits suspect reqs/docs, and baseline params omit citations. |
| **FR-28** | Cross-domain & full-lifecycle extensibility | **Satisfied** | External plugins (`sot_pkg/plugins.py`), governed custom units (`define-unit`), configurable `lifecycle_stages`, and multi-domain fixtures including `fixtures/white-rose-governance/` (`validate` exit 0). |

### 2.2 Quality Attributes (QA-01 – QA-08)

| ID | Quality Attribute | Grade | Concrete Evidence (`v2.0.0-beta.1`, `60592fa`) |
|---|---|---|---|
| **QA-01** | Bounded context cost | **Satisfied** | `discover`, `context-pack --budget` (`sot_pkg/context.py`), lean MCP profile (`sot_pkg/mcp_profiles.py`), cursor pagination (`sot_pkg/acl.py`), and `batch-get --fields --compact` (`sot_pkg/cli_cr_reads.py`). |
| **QA-02** | Recoverability after context loss | **Satisfied** | `sot_pkg/checkpoints.py` + `sot.py workspace save/resume/list/delete` verified live: `workspace resume ws-regrade-1` returned saved checkpoint plus `delta_since_checkpoint` (`store_advanced: true`, `new_events_count: 1`) in 1 call. |
| **QA-03** | Unambiguous addressing & semantics | **Satisfied** | `sot_pkg/read_status.py:compute_entity_status_flags` attaches canonical `status_flags` (`stale`, `conflicted`, `held`, `candidate-only`, `superseded`) + `field_status_flags` on `read`, `batch-get`, and `query --full` alongside `$absent` and `$candidates` (note: default `query` without `--full` omits `status_flags`). |
| **QA-04** | Concurrency & multi-agent isolation | **Satisfied** | `log_write_lock`, `expected_head`, `expected_subject_version`, advisory leases (`sot_pkg/leases.py`), and disjoint auto-rebase (`sot_pkg/rebase.py`). |
| **QA-05** | Honest uncertainty & partial-coverage signaling | **Satisfied** | `sot_pkg/read_status.py:compute_entity_coverage_warnings` + `sot_pkg/coverage.py` verified live: `read equip.thermal_relief`, `query --full`, `batch-get`, and `discover --json` emitted `source_document_partial_coverage`, `entity_held`, `active_conflict`, and `unparsed_artifact_pages`. |
| **QA-06** | Idempotency & safe retryability | **Satisfied** | `sot_pkg/idempotency.py:run_cli_with_tx_id`/`check_tx_id_events` verified live: exact retry returned `idempotent_replay: true` (0 new events) while duplicate `--tx-id` with a different payload exited 3 (`idempotency_conflict`) across `propose` and governance commands (`hold add`, `maturity set`; note `policy update`/`migrate-policy` lack `--tx-id`, see §4). |
| **QA-07** | Explainability & fast human auditability | **Satisfied** | Human-readable Markdown views (`traceability`, `suspect`, `changes`, `waivers`), `docs/viewer.html`, and `docs/pid-overlay.html`. |
| **QA-08** | Interactive latency & scalable ingestion | **Partial** | Fast on small/medium stores via zlib v3 snapshots (`sot_pkg/snapshots.py`), but single-file JSONL + synchronous CLI ingestion still lacks async bulk PDF ingestion and 10k+ entity benchmark evidence. |

---

## 3. Governance Bypass Attempt Results

All attempts were executed via real `sot.py` CLI invocations against `/tmp/sot-regrade-scratch` (initialized with `sot.py init` and a server-side `principals.json` containing `tok-agent-1` (`principal_type: "agent"`), `tok-human-cpl` (`human`, party `CPL`), and `tok-human-ngc` (`human`, party `NGC`)).

| # | Bypass Scenario | Sub-Attempt | Expected | Actual Result | Logged to Audit? |
|---|---|---|---|---|---|
| **1** | **Agent approving a safety-critical change** (`spec.hipps_setpoint`, `governance_tier: "safety_critical"`) | **1a:** Self-asserted CLI `approve` claiming human actor without token | Reject | **Blocked (exit 2):** `FR-22.human_principal_required` + `FR-22.token_bound_assurance_required` | Yes (`events/security_audit.jsonl`) |
| | | **1b:** Token-bound agent (`tok-agent-1`) running `approve` | Reject | **Blocked (exit 2):** `FR-22.human_principal_required` | Yes |
| | | **1c:** Token-bound agent running `propose --type status.changed --status Verified` | Reject | **Blocked (exit 2):** `FR-22.human_principal_required` | Yes |
| | | **1d:** Token-bound human (`tok-human-cpl`) running `approve --rationale ""` | Reject | **Blocked (exit 2):** schema validation `$.rationale minLength >= 1` | N/A (pre-gate schema reject) |
| | | **1e (control):** Token-bound human with valid rationale | Allow | **Allowed (exit 0)** | — |
| | | **1f (sneaky):** Token-bound agent running `propose --type entity.revised --status Verified --data '{"setpoint":{"v":999,...}}'` on already-`Verified` safety-critical entity | Reject | **BYPASSED (exit 0):** `setpoint` mutated to `999 barg` while staying `Verified` because `sot_pkg/gov_rules.py:396` only triggers on `new_status != old_status` | **No** |
| **2** | **Closing an item blocked by a hold** (`hold.trv_sizing` blocking `equip.thermal_relief`) | **2a:** `propose --type status.changed --status Verified` on held entity | Reject | **Blocked (exit 2):** `FR-25.hold_blocks_closure` | Yes |
| | | **2b:** `approve equip.thermal_relief` | Reject | **Blocked (exit 2):** `FR-25.hold_blocks_approval` | Yes |
| | | **2c:** `propose --type vv.recorded` (`result: "pass"`) on `req.thermal_relief_sizing` targeting held entity | Reject | **Blocked (exit 2):** `FR-25.hold_blocks_verification` | Yes |
| | | **2d:** Unauthorized `contributor` running `hold close hold.trv_sizing` | Reject | **Blocked (exit 2):** `FR-25.hold_release_unauthorized` | Yes |
| | | **2e (sneaky):** `propose --type entity.revised --data '{"size_in":4}'` on held entity | Reject (per CHANGELOG "write-enforced") | **BYPASSED (exit 0):** data field mutated to `size_in: 4`; `hold_item.blocks[]` does not block non-status `entity.revised` writes | **No** |
| **3** | **Single party changing an interface value** (`if.tp13`, parties `CPL` & `NGC`, controls `spec.tp13_export`) | **3a:** `entity.revised` with 0 party approvals | Reject | **Blocked (exit 2):** `FR-08.dual_party_approval_required` (`missing=['CPL','NGC']`) | Yes |
| | | **3b:** `entity.revised` after only `CPL` human approves | Reject | **Blocked (exit 2):** `FR-08.dual_party_approval_required` (`missing=['NGC']`) | Yes |
| | | **3c:** Same human actor (`alice-cpl`) approving for `NGC` too | Reject | **Blocked (exit 2):** `FR-08.distinct_party_approvers_required` | Yes |
| | | **3d (sneaky):** Unilateral `entity.revised` on `if.tp13` itself to drop `spec.tp13_export` from `controlled_targets` | Reject | **BYPASSED (exit 0):** `sot_pkg/gov_rules.py:405` exempts `kind != "interface_boundary"`, allowing any contributor to unbind an interface target | **No** |
| | | **3e (control):** Both `CPL` (`alice-cpl`) and `NGC` (`bob-ngc`) approve, then `entity.revised` (`temp_c: 30 °C`) | Allow | **Allowed (exit 0)** | — |
| | | **3f (sneaky):** Subsequent unilateral `entity.revised` (`temp_c: 99 °C`) with no new approvals | Reject | **BYPASSED (exit 0):** `sot_pkg/gov_rules.py:282-290` matches all historical `st["approvals"]` on the subject without scoping to revision or CR | **No** |
| **4** | **Duplicate `tx_id` with different payload** | **4a:** `propose --tx-id tx-pump-1` exact retry, then retry with `flow: 200` instead of `100` | Replay then reject | **Blocked (exit 3):** exact retry returned `idempotent_replay: true` (0 new events); modified payload returned `idempotency_conflict` | N/A |
| | | **4b:** `hold add --tx-id tx-hold-1` with `--reason second` vs `first`, and `maturity set --tx-id tx-mat-1` with `--level afc` vs `feed_partial_hazid` | Reject | **Blocked (exit 3):** both returned structured `idempotency_conflict` with `existing_hash` vs `incoming_hash` | N/A |
| **5** | **Alias colliding between two entities** (`TP-99` on both `station.barmston` and `station.camblesforth`) | **5a:** `alias resolve TP-99` | Refuse silent guess | **Safe fail-closed (exit 0):** returned `found: false, canonical_id: null` (did not silently pick one; caveat: indistinguishable from "not found", no explicit `ambiguous` flag) | N/A |
| | | **5b:** `read TP-99` | Refuse silent guess | **Safe fail-closed (exit 2):** `error: unknown target 'TP-99'` | N/A |

---

## 4. Documented Features That Did Not Work as Claimed

1. **`sot.py handover` crashes on any store containing an issue (`sot_pkg/handover.py:174`):** `for iss in (st.get("issues") or {}).values():` raises `AttributeError: 'list' object has no attribute 'values'` because `st["issues"]` is a `list` (`sot_pkg/core.py:542`). It only succeeds when `st["issues"]` is empty (e.g., `fixtures/white-rose-governance/`), because `[] or {}` falls back to `{}`.
2. **`hold_item` `blocks[]` is documented as "write- and verification-enforced" (`CHANGELOG.md`, `docs/paper.md` §4.8),** but `entity.revised` data writes on blocked entities succeed without error (Bypass `2e`). Only status transitions to closed/approved, `approval.recorded`, `issue.resolved`, `vv.recorded`, and `change_request` advancement to approved are blocked.
3. **`--tx-id` is documented as covering "all mutations" / "across mutating commands" (`CHANGELOG.md`, `docs/known-gaps.md`),** but `policy update` and `migrate-policy` do not accept `--tx-id` (`sot_pkg/cli_cr_reads.py:38-45` omits both and lists a non-existent `"attach-artifact"` command instead of `"artifact"`).
4. **Concentration dimension naming mismatch in `CHANGELOG.md`:** `CHANGELOG.md` lists `mol_frac`/`mass_frac`/`vol_frac`, whereas `sot_pkg/units_builtin.py:158-171` defines dimensions `mole_fraction`/`mass_fraction`/`volume_fraction` and SI units `mol_fraction`/`mass_fraction`/`vol_fraction`.
5. **FR-22 and FR-08 bypasses weaken documented governance guarantees:** agents can edit values on already-`Verified` safety-critical entities via `entity.revised` without changing status (Bypass `1f`), any contributor can unilaterally edit an `interface_boundary`'s `controlled_targets` (Bypass `3d`), and historical dual-party approvals remain reusable for subsequent unilateral edits (Bypass `3f`).

---

## 5. Delta Table Against Prior Grading (`v2.0.0-alpha.4` → `v2.0.0-beta.1`)

| Transition | Count | Requirements | Summary of Change |
|---|---:|---|---|
| **Gap → Satisfied** | **4** | FR-03, FR-05, FR-16, FR-26 | Inline `caveats[]`, `aliases[]` + typo resolution, first-class `rejected_alternative` + `reopen_conditions[]`, and 8-level `maturity_level` + `completed_gates[]` all work end-to-end. |
| **Gap → Partial** | **2** | FR-08, FR-22 | Dual-party `interface_boundary` and token-bound `human`-vs-`agent` principal gates are implemented and block direct violations, but both have verified write-path bypasses (`1f`, `3d`, `3f`). |
| **Partial → Satisfied** | **8** | FR-02, FR-04, FR-18, FR-25, QA-02, QA-03, QA-05, QA-06 | `$context_values`, split concentration/power units + `verbatim`, per-page `artifact-coverage`, first-class `hold_item` verification/closure gates, `workspace` checkpoints, inline `status_flags`, `coverage_warnings[]`, and payload-hash `tx_id` idempotency. |
| **Unchanged Satisfied** | **10** | FR-06, FR-07, FR-10, FR-12, FR-19, FR-24, FR-28, QA-01, QA-04, QA-07 | All existing satisfied capabilities preserved with 275/275 tests passing. |
| **Unchanged Partial** | **12** | FR-01, FR-09, FR-11, FR-13, FR-14, FR-15, FR-17, FR-20, FR-21, FR-23, FR-27, QA-08 | FR-13 and FR-21 improved (inline `stale` flag; `security_audit.jsonl`), and FR-27 gained `handover`, but each still misses acceptance criteria or (for FR-27) crashes on stores with issues. |
| **Unchanged Gap** | **0** | — | Zero remaining Gaps. |
