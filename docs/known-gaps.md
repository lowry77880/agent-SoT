# Known gaps and edge cases (v1.8 status & v1.9 roadmap)

> **Status:** updated 2026-12-29 for **v1.8.0**. This is an honest, agent-run red-team of 69 real-world engineering edge cases across a project lifecycle. **v1.7.1** closed V1 (calc-bound requirements), and **v1.8.0** closed 25 additional P0/P1 governance, change-control, waiver, provenance, and calc-staleness cases. Remaining model-level items are addressed in the [**v2 design proposal (RFC)**](design/v2-proposal.md) (open for comment), alongside the v1.8.1 White Rose Cycle 3 hotfix.

Reviewed v1.7.0 (commit `09a9916`) from a clean export, reading the architecture, governance design, paper, security policy, changelog and code. Rows marked **Reproduced** were tested through the CLI on temporary copies of the fixtures. v1.7.1 was still in progress and is treated as a planned prerequisite, not as existing behavior.

**Total: 69 cases — 30 handled, 23 partial, 16 gap.** (Up from 4 handled, 37 partial, 28 gap in v1.7.0.)

Severity: **P0** = can silently corrupt or misrepresent engineering data, or bypass enforced governance; **P1** = likely to occur during a real project; **P2** = less frequent or manageable with an existing workaround.

The main pattern is that history is preserved well, but several governance states are only labels. A recorded waiver, approval or change request does not always control what the system then allows or reports. Configuration management standards such as EIA-649 and ISO 10007 separate configuration identification, baselines, change control and status accounting; the proposals below keep that separation with a few generic additions.

## Value lifecycle

| Case | Example | Current handling | Severity | Proposed fix (lean, domain-neutral) |
|---|---|---|---|---|
| V1. Calculated minimum replaced by a specified or purchased value | Sizing gives min ID 1.75 in; the purchase order specifies a 2 in pipe. | **handled** — v1.7.1 calc-bound requirements (`gte_ref`/`lte_ref`/`gt_ref`/`lt_ref`) + `--supersedes-calc` handoff provenance. | P1 | Keep the calculated limit as a requirement, as v1.7.1 does. |
| V2. Purchased, received and as-built stages coexist | Design wall 10 mm; delivered 9.8 mm; field survey 9.6 mm. | **gap** — Each field has one current value. Origins do not include purchased or as-built, and a later stage replaces the current value. | P1 | Add optional coexisting observations per field with a generic stage and separate provenance, plus one declared governing stage. |
| V3. Changed value retains old provenance | The shipped demo changes design pressure from 16 to 18 bar, but still cites BOD RevA clause 3.1 and the original specifier and approver. | **handled** — v1.8.0 checks changed fields for refreshed `field_provenance` (no auto-carried `approver`/`specifier`): warns + `stale_provenance` suspect by default; errors under `require_field_provenance: strict`. | P0 | Require fresh provenance when a value changes, or mark retained provenance suspect. Do not carry `approver` forward automatically. |
| V4. Sourced-value protection reused or weakened | An agent changes a sourced field using an old decision reference, or first relabels it as assumed. | **handled** — v1.8.0 verifies `decision_ref` exists in store entities/events and blocks provenance-only downgrades (`sourced` → non-`sourced`) under `protect_sourced_fields`. | P1 | Require an existing decision for each protected change and protect provenance-only downgrades. |
| V5. Assumption confirmed or contradicted by measurement | A commissioning test differs from an assumed flow. | **partial** — Assumptions are listed in `view assumptions`; a revision can replace them with measured values. No automatic comparison unless a requirement or conflict exists. | P2 | Record measurements alongside current values and raise a conflict beyond a declared tolerance. |
| V6. Field deviation from design | Contractor installs a segment 0.5 m off the drawing. | **partial** — Can use `issue.raised` or a new revision. No disposition such as accept-as-is or rework; revising the design value loses the direct design-versus-installed comparison. | P1 | Store field observations separately and link an issue or waiver with a disposition. |
| V7. Tolerances and ranges versus point values | Vendor gives flow as 120–180, or diameter as 2 in ± 0.1 in. | **partial** — **Reproduced.** Paired `>=` and `<=` constraints check a scalar range. A stored interval cannot be compared; no tolerance operator. | P1 | Add optional intervals: pass if the whole interval complies, fail if none does, otherwise report marginal. |
| V8. Units and pressure bases | 2 in and 50.8 mm are equal; 150 barg and 150 bara are not. | **gap** — Units are metadata on layered requirement parameters only. Predicates compare bare values. | P0 | Support optional `{value, unit}` quantities with a small stdlib conversion table; distinguish pressure bases and reject incompatible comparisons. |
| V9. Vendor substitution or "or equal" | Vendor proposes an equivalent valve with a different rating. | **partial** — Vendor documents, trust tiers and CRs can record the change. No equivalence approval or link between original and substitute. | P1 | Record substitution as a CR with `replaces`, and approve it only after rechecking the allocated requirements. |
| V10. Purchased items affected by later design changes | Design changes after long-lead pipe is ordered. | **partial** — `impact` and `baseline drift` find technical dependents but do not know which items are ordered or installed. | P2 | Use lifecycle stages to mark impact on procured or installed items. |

## Documents

| Case | Example | Current handling | Severity | Proposed fix (lean, domain-neutral) |
|---|---|---|---|---|
| D1. Normal document revision | BOD RevA is replaced by RevB. | **handled** — `compute_suspect_items` flags fields and requirements citing earlier revisions; `confirm-suspect` records review. | P2 | Keep current behavior. |
| D2. Hold on part of an issued document | An issued drawing marks one nozzle location HOLD. | **gap** — **Reproduced.** Adding a hold created no suspect item. A manual issue can record it. | P1 | Add `holds[]` scoped to clauses or fields; prevent verification or baselining of held items until release. |
| D3. Withdrawn document | Client withdraws a specification without issuing a new revision. | **gap** — **Reproduced.** Marking a document withdrawn flagged nothing new; detection only compares revision strings. | P0 | Add `doc_status` (`draft`, `issued`, `superseded`, `withdrawn`) and flag dependents of withdrawn documents. |
| D4. Conflicting or out-of-order revisions | An older revision is entered after a newer one; two documents share a number. | **gap** — **Reproduced.** Returning RevB to RevA was accepted and cleared all existing suspect items. Duplicate `doc_number` values were accepted. | P1 | Enforce unique document numbers, require `supersedes_revision` to match the current revision, and optionally pin revisions to content hashes. |
| D5. Partial revision of some clauses | RevC changes clause 8 only; 200 values cite other clauses. | **gap** — Citations store `clause`, but suspect detection ignores it and flags every older citation. | P1 | Record optional `changed_clauses`; flag matching or unspecified clauses, and flag all if the list is absent. |
| D6. Multiple documents specify the same value | Client spec and vendor datasheet give different pressures. | **partial** — `sources[]` holds several citations; `conflicted` holds `competing[]`. The writer must declare the conflict. | P1 | Compare overlapping assertions after unit conversion and raise conflicts automatically; declare precedence between documents. |
| D7. Citations that cannot be tracked | A citation omits the revision or uses `BOD-100` instead of `doc.client_bod`. | **gap** — **Reproduced.** Neither citation appeared in the suspect queue. Only exact document entity ids with a revision are checked. | P0 | Resolve document numbers to ids; in governed stores, reject or warn on unrevisioned citations to controlled documents. |
| D8. Incorrect source trust ranking | `vendor_isolation_brochure` is ranked as a standard. | **partial** — **Reproduced.** Explicit tiers work; the keyword fallback matches substrings such as `iso` in `isolation`. Ranking is advisory. | P2 | Use explicit tiers only in governed stores; otherwise classify as unknown. |
| D9. Vendor document approved with comments | Vendor datasheet is "approved as noted". | **partial** — Conditional approvals store `scope` and `conditions`; nothing checks whether conditions are met. | P2 | Reuse the condition mechanism proposed for waivers. |

## Requirements

| Case | Example | Current handling | Severity | Proposed fix (lean, domain-neutral) |
|---|---|---|---|---|
| R1. Conflicting requirements | One requirement sets duty ≤ 5 MW; another sets duty ≥ 8 MW. | **partial** — **Reproduced.** Layered parameters resolve same-parameter conflicts. Separate constraints are not compared; both contradictory requirements were created, and a draft one was evaluated too. | P1 | Detect disjoint constraints when a requirement is written; separate draft checks from approved ones. |
| R2. Requirements derived from calculations | A hydraulic calculation defines minimum pipe ID. | **partial** — v1.7.0 has `eq_ref` and `all_equal`; v1.7.1 adds calc-output comparisons. | P1 | Carry v1.7.1 forward and show the referenced calculation's freshness with each result. |
| R3. Cascading decomposition | A system requirement changes and affects component requirements. | **handled** — v1.8.0 propagates parent requirement changes to children (`parent_requirement_changed` in `view suspect`) and rejects `parent_id` cycles in `validate`. | P1 | Reject cycles and missing parents; propagate parent revisions to children. |
| R4. Verification after the design value changes | A test passed on one value; the value later changes. | **handled** — v1.8.0 flags `requirement_verification` in `view suspect` whenever an allocated entity is revised after `verification.status == "passed"`. | P0 | Pin verification to allocated value versions and calc runs; flag it when they change. |
| R5. Conditional or phase-specific requirements | A limit applies only during construction. | **gap** — Targets select entities, but constraints have no applicability condition. | P2 | Add an optional `when` condition using existing operators. |
| R6. Missing requirement target or field | A requirement refers to an item or field that is absent. | **partial** — Most comparisons fail on missing fields; `!=` passes. Requirements with no existing targets are skipped. | P2 | Report orphan targets and treat missing data as unknown. |

## Change management

| Case | Example | Current handling | Severity | Proposed fix (lean, domain-neutral) |
|---|---|---|---|---|
| C1. Implementation differs from approved change | A CR approved for one pressure change is used to change flow to 999. | **handled** — v1.8.0 enforces field-level CR scoping (`affected_targets` dicts with `fields` or `approved_fields`, CLI `cr create --fields`). | P0 | Store approved field deltas and base versions, freeze them at approval, permit only those writes, and consume the approval after implementation. |
| C2. Concurrent CRs on the same value | Two CRs propose different values for the same pressure. | **handled** — v1.8.0 detects overlapping open CRs on the same target/field in `view changes`, `view suspect` (`overlapping_change_request`), and `check_change_control_events`. | P0 | Detect overlapping open CRs; check base versions at approval and implementation; require reassessment if the basis changed. |
| C3. CR rejected after partial implementation | Three of five components change before the CR is rejected. | **handled** — v1.8.0 flags rejected CRs with linked events via `cr_partial_implementation_rejected` in `view suspect` and `needs_cleanup: true` in `view changes`. | P1 | Open an issue requiring a disposition: retain with new approval, or reverse. |
| C4. Rollback | A closed change must be undone. | **partial** — History and `baseline drift` support manual reconstruction. Closed CRs are terminal; no reversal command. | P1 | Generate a reversing CR and apply it atomically, checking for intervening changes. |
| C5. Emergency or temporary changes | A bypass is installed for 30 days. | **handled** — v1.8.0 adds `--expires-at` / `expires_at` on CRs and scoped waivers, flagging expired records in `view waivers`, `view suspect`, and enforcement checks. | P1 | Add optional CR type, expiry and restoration plan; reuse waiver expiry checks. Require retrospective review for emergency changes. |
| C6. Baselines at different maturity per discipline | Piping is frozen, then electrical creates its own baseline. | **handled** — v1.8.0 composes all active baselines (`kinds`, `fields`, `subjects`, `discipline`); freezing discipline B no longer releases discipline A's change control. | P0 | Compose active baselines by scope; require an explicit authorized action to release control. |
| C7. CR workflow consistency | A CR is marked implemented with no changes, or verified by its requester. | **handled** — v1.8.0 enforces `CR_TRANSITIONS` on `entity.revised` (blocking reopening closed CRs via generic `propose`), checks `approve_change` on status/scope changes, and enforces separation of duties. | P1 | Enforce transitions at the common write gate and check implementation against linked events. |
| C8. Effectivity | A change applies only to wells drilled after a cutoff. | **gap** — CRs cover whole entities with no effectivity. | P2 | Add optional effectivity by date, entity set or serial range. |
| C9. Multi-hop impact analysis | A loop change affects an exchanger and a component attached to it. | **handled** — v1.8.0 makes `compute_impact_analysis` transitive (BFS across bindings, requirements, child requirements, refs, and document citations, reporting `transitive_targets` and `max_depth`). | P1 | Base CR impact on transitive `lineage`, with a depth limit. |

## Calculations

| Case | Example | Current handling | Severity | Proposed fix (lean, domain-neutral) |
|---|---|---|---|---|
| K1. Calculation engine changes | A script is edited without changing its version, or a tool moves from v1 to v2. | **partial** — **Reproduced.** Engine versions are recorded per run. Editing the script left the calculation fresh; no registry of active engine versions. | P1 | Record an implementation hash when available and flag differences from declared current engines. |
| K2. Calculation depends on another calculation | A flow calculation feeds pipe sizing. | **handled** — `calc:` selectors form a DAG; stale upstream calculations make downstream ones stale. | P2 | Keep current behavior. |
| K3. Circular dependencies | Pressure depends on density and density on pressure. | **partial** — **Reproduced in part.** Graph walks raise on multi-node cycles. A self-referencing binding was accepted and reported fresh, with a missing-input note, and `check-stale` summarized 0 flagged. | P2 | Reject unresolved and self dependencies at binding time; record iterative solvers as one external result. |
| K4. Measurement invalidates a calculation | Measured pressure drop is 25% above the calculated value. | **gap** — Freshness depends only on recorded inputs; a separate measurement does not affect the calculation. | P1 | Link observations to calc outputs with a tolerance and raise an issue on disagreement. |
| K5. Pinned calculation looks fresh after live changes | Current flow changes after a calculation on a frozen input set. | **handled** — v1.8.0 reports `pinned_freshness` and `live_freshness` separately in `binding_state` / `check-stale`, and live calc-bound requirement checks require live currency (`unverified (calc not current)`). | P0 | Report pinned validity and live currency separately; make live requirement checks evaluate live currency. |
| K6. Calculation uses uncertain inputs | A sizing run uses a conflicted flow and returns a Calculated result. | **partial** — Input hashes and missing-input checks exist; assumed, conflicted and suspect input states are not carried into results. | P1 | Propagate input quality flags to calculation results. |

## Multi-agent

| Case | Example | Current handling | Severity | Proposed fix (lean, domain-neutral) |
|---|---|---|---|---|
| M1. Agent acts on stale reads | Agent A sizes a pipe from a flow that agent B has since changed. | **handled** — v1.8.0 adds `--expected-version` / `--if-match` (and MCP `expected_version`/`if_match`) on `propose` and `simulate`, plus opt-in `require_expected_version: enforce` in `manifest.json`. | P0 | Require read-set guards in governed stores, including dependencies read from other entities and documents. |
| M2. Authority spoofing through claimed roles | A design agent supplies `--role safety_reviewer`. | **handled** — v1.8.0 binds HTTP MCP Bearer tokens to `{actor, role}` principals via `--principals-file` (`SOT_MCP_PRINCIPALS_FILE`), rejects role/actor spoofing (`-32003`), and records `actor_assurance: token_bound | self_asserted` on events. | P0 | Bind each HTTP credential to an actor and roles and enforce it server-side; correct SECURITY.md meanwhile. |
| M3. Governance bypass through alternate writes | A designer creates a CR already approved and uses it to edit a controlled system. | **handled** — v1.8.0 enforces `separation_of_duties` (boolean or per-action `{conflict_resolution, change_approval, waiver_approval}`) blocking self-approval and self-resolution. | P0 | Centralize authority checks at the common write gate; create CRs only as proposed; check all changed data and provenance fields; map every mutating event to an action. |
| M4. Governance policy changes or disappears | The policy file named by the manifest is missing. | **handled** — v1.8.0 fails closed (`AuthorityError`) when `authority_policy` or `authority_policy_file` is configured in `manifest.json` but missing, unreadable, malformed, or declares an invalid `mode`. | P0 | Fail closed on missing or invalid policy; record authorized policy versions in the log or signed anchors. |
| M5. Self-resolution and self-approval | An agent resolves its own conflict or approves its own CR. | **handled** — v1.8.0 closes all reproduced authority bypasses (pre-approved CR creation, reopening closed CRs, widening CR scope, `field_provenance`-only revisions, and waiver backdoors). | P1 | Add optional separation of duties by actor for approvals, verification and safety conflicts; require distinct actor ids. |
| M6. Lease expires mid-change | Agent A loses its lease after part of a change and later writes again. | **partial** — **Reproduced.** Enforced leases block other actors, but enforcement is opt-in and the previous holder could write after expiry. Lease tokens are not checked on writes. | P1 | Enforce leases in governed stores, check lease generations on commit, and use atomic changes for related edits. |
| M7. Suspect queue flooding | Repeated revisions of a widely cited document create many reviews. | **partial** — The computed queue deduplicates by current citation, but has no grouping or priority; partial revisions flag everything. | P2 | Group by triggering change, sort by severity, filter by clause, and control revisions to baselined documents. |
| M8. Confirmation before a revision exists | An agent confirms an item against a future document revision. | **gap** — **Reproduced.** The future confirmation succeeded and suppressed the flag when that revision arrived. Omitting `--field` confirms every field. | P1 | Confirm only existing suspect items at the current revision, tied to the current value version. |
| M9. Restricted data through another read interface | A designer is denied the commercial budget in `context-pack`. | **partial** — **Reproduced.** Role-specific `context-pack` redacted it; direct `read` and `context-pack` without a role returned it. | P1 | Apply one filter to all read paths using bound identity; otherwise label redaction as advisory. |
| M10. Instructions embedded in imported documents | A vendor document tells an agent to approve a substitution. | **partial** — Documents are citations, and authority limits declared roles. Imported content is not specially labeled. | P2 | Keep governance changes limited to explicit authorized events and label imported material as reference content. |
| M11. Duplicate or retried writes | An agent resends a revision after a timeout. | **partial** — Version and head guards stop guarded retries; federation rejects conflicting edits. No general idempotency key. | P2 | Add an optional client request id. |
| M12. Sensitive data in an immutable log | An agent records a password or personal data. | **gap** — The append-only signed log has no redaction mechanism. | P2 | Keep sensitive attachments outside the log by hash and define a redaction event that preserves verification. |

## Identity

| Case | Example | Current handling | Severity | Proposed fix (lean, domain-neutral) |
|---|---|---|---|---|
| I1. Entity split | One pipeline section becomes two at a new tie-in. | **gap** — Manual entities and refs, committed together with `simulate`, are possible. No split relation transfers requirements, calculations or allocations. | P1 | Add an atomic split with explicit mapping of fields and dependencies to successors. |
| I2. Entity merge | Two agents create records for the same pump. | **gap** — No merge or redirect; references must be rewritten manually. | P1 | Add a merge that retires duplicates and redirects references to the survivor. |
| I3. Renumbered or duplicate tags | L-101 becomes L-201; another item also uses L-201. | **partial** — **Reproduced.** Stable ids preserve identity across tag changes. Duplicate equipment tags were accepted; former tags are not indexed. | P1 | Add unique scoped aliases and retain former aliases for lookup. |
| I4. Deleted or cancelled items | The third injection well is dropped. | **partial** — **Reproduced.** Fields can be unset and calculations retired. Entity status only permits Preliminary, Calculated and Verified; Cancelled was rejected. New dangling refs are rejected. | P1 | Add a separate lifecycle state: active, cancelled or retired; require impact review when retiring. |
| I5. Identifier reuse | An agent creates a new item with an existing id. | **handled** — Existing ids cannot be recreated, and history retains old ids. | P2 | Preserve this rule when adding retirement. |

## Time

| Case | Example | Current handling | Severity | Proposed fix (lean, domain-neutral) |
|---|---|---|---|---|
| T1. Effective date differs from recorded date | A limit recorded in March takes effect in June. | **gap** — Events carry one recorded `timestamp`; state follows log order. | P1 | Add optional `valid_from` and `valid_to`, preserve recorded time, and support valid-time queries. |
| T2. Backdated fact arrives late | A January inspection is entered after a February inspection. | **gap** — The latest recorded write becomes current regardless of observation time. | P1 | Store observation time; keep older late facts in history without replacing newer facts, and flag affected calculations. |
| T3. Reconstruct a past recorded state | Show the design approved at the end of FEED. | **handled** — Immutable input sets, baselines and entity versions reproduce earlier recorded states. | P2 | Keep recorded-time history unchanged when adding valid time. |
| T4. New edition of a governing standard | A new code edition is published during a project contracted to the old one. | **partial** — A document revision flags all citations; it cannot treat an older edition as the adopted one. | P2 | Separate the latest published revision from the revision adopted by each baseline. |

## Waivers

Detailed analysis follows this section.

| Case | Example | Current handling | Severity | Proposed fix (lean, domain-neutral) |
|---|---|---|---|---|
| W1. Multiple operating cases | Minimum ID is 1.75 in at normal flow and 1.9 in at max flow; purchased pipe is 1.8 in. | **handled** — v1.8.0 adds scoped `waiver.granted` / `waiver.closed` records with optional `cases[]`, `subject`, `field`, and `requirement_version` alongside operating/load-case constraints (`case` / `cases[]`). | P0 | Add cases to requirements and scope each waiver to named cases. |
| W2. Waiver scope and conditions | Accepted only if max flow is limited to 120 m³/h. | **handled** — v1.8.0 tracks linked waiver `conditions[]` requirements and flips the waiver to `needs_reapproval` (`waiver_condition_violated`) whenever any condition fails. | P0 | Require explicit scope and turn conditions into linked requirement constraints. |
| W3. Waiver pinned to calculation basis | The required minimum later grows from 1.9 in to 2.1 in. | **handled** — v1.8.0 pins `basis` (`requirement_version`, `calc_binding`/`output`/`required`, `actual`, `sources`) on every waiver and flips to `needs_reapproval` (`waiver_basis_changed`) when the basis worsens or actual value changes. | P0 | Pin the waiver to requirement version, calc run, values and source revisions; reflag when the basis changes. |
| W4. Waiver authority | A lead without waiver permission creates an already waived requirement. | **handled** — v1.8.0 routes all waiver paths (creating waived requirements, `verification.status: waived`, relaxing approved constraints, `waiver.granted`) through `waive_requirement` + separation of duties + `allow_floor_waivers` (default `false`). | P0 | Require waiver authority for all equivalent paths and protect mandatory floors. |
| W5. Rationale, approval, expiry and residual risk | A waiver expires before replacement pipe arrives. | **handled** — v1.8.0 supports `expires_at` / `review_by` with deterministic `eval_time` evaluation, flipping expired waivers to `expired` (`waiver_expired`) so the original violation reappears. | P1 | Require independent approval, rationale and an expiry or revisit date; keep residual risk visible. |
| W6. Parent and child requirements | A system requirement is waived; its child remains approved. | **handled** — v1.8.0 records mandatory `residual_risk`, surfaces all waivers in `view waivers`, `view traceability`, and `view suspect`, and never counts waived requirements as `verified_clean`. | P1 | Do not inherit automatically; list children and require explicit dispositions. |
| W7. Later CR fixes the root cause | A CR replaces the pipe with a compliant 2.2 in pipe. | **handled** — v1.8.0 detects when a remediating change satisfies the underlying requirement (`ready_to_close` / `waiver_ready_to_close`) and supports closing waivers via `sot.py waiver close --change-request`. | P1 | Flag the waiver as ready to close once checks pass; close with a link to the fixing CR. |
| W8. Waiver visibility | A reviewer looks for accepted deviations and overdue waivers. | **handled** — v1.8.0 checks waiver authority/source hierarchy consistency (`waiver_hierarchy_mismatch`) and protects floor-layer requirements from waivers unless explicitly allowed. | P1 | Add waiver columns, counts and dedicated suspect entries. |

## Dedicated analysis: waived requirements

**Owner's example.** A pipe is sized for normal flow, giving a minimum ID of 1.75 in. At maximum flow the minimum is 1.9 in. The purchased pipe has a 1.8 in ID, so the maximum-flow requirement is waived rather than reordering the pipe. The values here are illustrative.

### What v1.7.0 does now

- `req_status: waived` is one of four requirement statuses. `verification.status: waived` and `approve --decision waived` are two separate ways to record a waiver. These three records are not linked: recording a waived approval left the requirement `approved`.
- `waive_requirement` is checked in `check_authority_events` when an existing requirement transitions to `waived`, and when an approval with decision `waived` is recorded for a requirement. The writer also needs the ordinary `supersede` or `approve` permission. In the demo, the safety reviewer could waive; the lead and designer could not.
- The same authority check is absent when a requirement is created with `req_status: waived`, when its verification is set to `waived`, and when its constraints are relaxed. Each of these succeeded for the lead engineer, who lacks `waive_requirement`.
- `evaluate_requirement_predicates` ignores `req_status`. A waived requirement still produces violations, and a waived floor constraint still blocked a violating write. This preserves safety, but it also means a waiver has no defined effect.
- A conditional waiver approval stores free text in `scope` and `conditions`, plus the approving actor, role, rationale and `target_version`. No later check reads these fields.
- `view traceability` displays `waived`, so the item does not disappear. It does not show conditions, approver, expiry or residual risk. `view suspect` only emits the generic allocation flag caused by incrementing the requirement version. Confirming that generic item clears it without reviewing a waiver as such.

### Required behavior

| Question | Recommended behavior |
|---|---|
| Which operating case governs? | Store optional `cases[]` on the requirement, each with its own inputs or calc reference: normal, max, upset, future. Evaluate every case. All cases must comply unless explicitly waived. Report the **governing case** as the case with the least remaining margin, and separately list the most demanding unwaived case. In the example, normal flow passes and max flow fails. A waiver covers only max flow; upset and future cases are never covered implicitly. If a case is missing or its calculation is stale, report unknown rather than pass. |
| What is the scope, and what do conditions do? | Scope a waiver to specific requirement constraints, subjects, fields and cases. Require structured conditions, for example `max_flow_m3_h <= 120`. Create each condition as a linked operating-constraint requirement in the same atomic write, so existing predicate checks evaluate it. Text-only conditions are allowed for procedural measures but appear as needing manual verification. Breaking a condition makes the waiver invalid for that state and raises a suspect item. |
| What happens if the calculation changes? | Pin the approved waiver to the requirement version, constraint, calc binding and run, required value, actual value, units, and source document revisions. If the minimum grows from 1.9 in to 2.1 in, or the actual pipe changes to a smaller one, mark the waiver **needs reapproval**. Treat any change to the pinned basis conservatively; at minimum, any worsening invalidates coverage. An improvement in the calculated requirement can also flag a review. Keep the original violation visible while awaiting reapproval. |
| Who can waive, and for how long? | Require `waive_requirement`, a rationale, evidence, residual-risk statement, and an approval by an actor other than the requester. Require either `expires_at` or `review_by`, and a cost or schedule reason is optional. Default to refusing waivers of floor-layer requirements unless policy explicitly allows that class of waiver. On expiry, stop coverage automatically in derived views and flag the item; do not mutate old events. |
| How do parents and children interact? | A parent waiver does not waive children, and a child waiver does not waive its parent. Show inconsistencies in both directions and ask the approver to name any included children or record why each child is unaffected. |
| What if a later CR fixes the root cause? | When the original requirement and all cases pass again, mark the waiver **ready to close**. A designated reviewer closes it with a link to the fixing CR and verification evidence. Optionally auto-close after verified completion of that CR. Retire the waiver's conditional operating constraints at the same time, unless another record still needs them. |

### Lean data model

Add one waiver record, created by a single authorized `waiver.granted` event, or store equivalent records as entities of kind `waiver`. Leave the original requirement **approved**; waiver coverage is a separate overlay. This follows the configuration-management distinction in DAU's MIL-HDBK-61B definition: a deviation permits a limited departure for specific units or a period of time, whereas an engineering change revises the approved configuration.

```json
{
  "requirement": "requirement.pipe_id",
  "targets": [{"subject": "assembly.pipe", "field": "id_in", "cases": ["max"]}],
  "basis": {
    "requirement_version": 1,
    "calc_run": "evt-0042",
    "required": {"value": 1.9, "unit": "in"},
    "actual": {"value": 1.8, "unit": "in"},
    "sources": [{"document": "doc.purchase_order", "revision": "0"}]
  },
  "conditions": ["requirement.limit_max_flow"],
  "residual_risk": "Reduced capacity if the flow limiter fails",
  "approval_ref": "evt-0043",
  "expires_at": "2027-03-31"
}
```

Derive five coverage states: **active**, **needs reapproval**, **expired**, **ready to close**, and **closed**. Compute them from the log and an explicit evaluation time, and use the same evaluation time throughout one read so results are consistent. For backward compatibility, continue reading legacy `req_status: waived`, `verification.status: waived` and unlinked waiver approvals as **legacy waiver — review required**, without silently upgrading them to approved scoped waivers.

### Views

- **`view traceability`:** show each case as pass, fail, unknown, or waived. Add waiver id, approver, conditions and their status, expiry/revisit date, and residual risk. Add summary counts for open, expired and needs-reapproval waivers. Never count a waived requirement as verified compliance. Keep waived items in the default matrix and in agent context packs.
- **`view suspect`:** add `waiver_basis_changed`, `waiver_condition_violated`, `waiver_expired`, `waiver_review_due`, `waiver_hierarchy_mismatch`, and `waiver_ready_to_close`. A generic confirmation must not restore coverage after the basis changes; that requires a new approval. Creating a valid waiver should not by itself create an unrelated allocation flag if nothing else about the requirement changed.

## Shipped in v1.8.0

1. **Authority hardening (M2, M3, M4, M5, W4, C7):** closed all reproduced CR/waiver/revision bypasses, fail-closed policy loading, configurable `separation_of_duties`, `allow_floor_waivers` (default `false`), HTTP Bearer token-to-principal binding (`--principals-file`, `actor_assurance: token_bound | self_asserted`), and optional HTTP `--audit-log`.
2. **Change control scoping & composable baselines (C1, C2, C3, C5, C6, M1):** field-level CR scoping (`cr create --fields`), overlapping open CR detection, rejected partial-CR cleanup flags, composable multi-discipline baselines (`baseline create --subjects --discipline`), CR expiry, and optimistic concurrency (`--expected-version` / `--if-match`).
3. **Scoped waivers & operating cases (W1–W8):** `waiver.granted` / `waiver.closed` events, `sot.py waiver grant|close|list`, MCP `waiver` tool, `view waivers`, operating-case constraints (`case` / `cases[]`), pinned calc/value basis, linked `conditions[]` requirements, expiry, residual-risk visibility, and `ready_to_close` remediation tracking.
4. **Fresh provenance on change & sourced-field protection (V3, V4):** requires refreshed `field_provenance` on changed values (suspect warning by default; error under `require_field_provenance: strict`), validates `decision_ref` existence, and blocks provenance-only downgrades.
5. **Calc live currency & transitive propagation (K5, R3, R4, C9):** separates `pinned_freshness` from `live_freshness`, enforces live currency in calc-bound requirements (`unverified (calc not current)`), flags verifications on allocated-entity changes, propagates parent requirement changes to children (rejecting cycles), and makes `impact` transitive.
6. **SOC 2 controls mapping:** published [`docs/soc2-mapping.md`](soc2-mapping.md) mapping Trust Services Criteria to agent-SoT capabilities, host responsibilities, and remaining roadmap gaps.

## Next (v1.9)

Explicitly deferred from v1.8 to keep the core lean and stdlib-only:

1. **Full document control (D2, D3, D4, D5, D7, M8):** withdrawn/superseded document states, partial/per-clause revisions, explicit `HOLD` / `TBD` markers blocking baseline freeze or verification, and vendor-data review stages.
2. **Units and tolerances (V7, V8):** unit-aware comparisons and declared tolerance bands on constraints and measurements.
3. **Entity lifecycle & identity (I1, I2, I3, I4):** tag split, merge, renumber/alias resolution, and retirement with explicit requirement/allocation handoff.
4. **Effective dates & late/backdated data (T1, T2):** bi-temporal effective-at vs recorded-at semantics so late-arriving inspections do not silently overwrite newer state.
5. **Multi-stage coexisting values & lease/queue ergonomics (V2, M6, M7):** coexisting purchased/received/as-built observations, multi-entity lease-expiry recovery, and grouped suspect review queues.
## White Rose Cycle 3 scenarios

Run on a branch with authority, provenance and change control enforced, using separate agents for design, procurement, HSE and document control, plus one brand-new cold-start agent. Mark injected later-lifecycle data as synthetic, since White Rose is based on public FEED documents.

1. **Cold start and identity (M1, M2, M5).** The cold-start agent reads `pipeline_section.drax_camb`. Another agent changes an upstream value before it writes. Repeat with a missing version guard. Have the design agent attempt an HSE-only action, then try creating a CR already approved. Pass: all unsafe writes fail, and the agent recovers by rereading.
2. **Pipe lifecycle and waiver (V1–V3, V8, W1–W8).** Calculate normal, max and future minimum IDs for a White Rose pipeline section; record a purchased pipe that meets only normal flow. Grant a max-flow waiver conditional on a flow limit. Then change the calculation, exceed the flow limit, expire the waiver, and finally fix the root cause with a CR. Pass: every state is correctly shown in traceability and suspect views, and a cold-start agent can explain the residual risk.
3. **Concurrent and partial changes (C1–C6, C9).** Freeze onshore and offshore baselines separately. Have two agents approve overlapping CRs on `requirement.onshore_maop` and connected pipeline sections. Implement one CR partially and reject it. Pass: both baselines stay enforced, the overlap is detected, and unresolved partial changes remain open.
4. **Document revision, hold and withdrawal (D2–D7, M7, M8).** Reissue a document behind the 68 km trunk-length decision, changing only one clause; place a hold on another clause; then withdraw a vendor document. Include a citation by document number without a revision. Pass: only affected items are flagged, untracked citations are rejected, and held data cannot be verified.
5. **Calculations and measurements (K1–K6, R4).** Chain a flow calculation into a pressure calculation for `pipeline_section.land_plat`. Change live inputs, add a conflicting measurement, and edit the calculation script. Pass: live and pinned freshness differ correctly, downstream results and verifications are flagged, and HSE can see the cause.
6. **As-built identity and late data (I1–I4, T1, T2, V6, V9).** Split an onshore pipeline section, renumber its tag, cancel a future booster, and record a vendor substitution. Enter a backdated inspection. Pass: requirements follow the explicit split mapping, old tags still resolve, cancelled items leave active checks, and the late inspection does not overwrite newer data.
7. **Lease expiry and review load (M6, M7).** Let one agent's lease expire during a multi-entity change and generate a large document revision. Pass: no partial change is silently committed or left unnoticed, and reviewers receive a grouped queue.

Measure blocked unsafe writes, silent incorrect states, time for the cold-start agent to recover, and the number of suspect items per injected change.

## References

- [EIA-649, National Consensus Standard for Configuration Management](https://ncsx.pppl.gov/Project_Control/EIA649.pdf)
- [SEBoK: Configuration Baselines](https://www.sebokwiki.org/wiki/Configuration_Baselines)
- [ISO 10007 configuration management overview](https://blog.ansi.org/ansi/configuration-management-iso-10007-2017/)
- [OSHA 29 CFR 1910.119(l), Management of Change](https://www.law.cornell.edu/cfr/text/29/1910.119)
- [DAU glossary: Deviation, from MIL-HDBK-61B](https://www.dau.edu/glossary/deviation)
- [NASA Systems Engineering Handbook: Requirements Management](https://www.nasa.gov/reference/6-2-requirements-management/)
- [Jama: Suspect tracking in requirements management](https://www.jamasoftware.com/blog/the-importance-of-suspect-tracking-in-requirements-management/)
- [Piping CAD holds](https://pipestd.com/piping-cad-holds-controlling-unverified-dimensions-vendor-data-and-field-information/)
- [Vendor data review](https://c-psystems.com/glossary-vendor-data-review/)
- [CFIHOS engineering handover](https://equinor.github.io/neqsim/integration/cfihos-20-engineering-handover.html)
- [W3C PROV-DM](https://www.w3.org/TR/prov-dm/)
