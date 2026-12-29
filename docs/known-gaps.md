# Known gaps and edge cases (v1.8 roadmap)

> **Status:** published 2026-12-29 and current as of v1.7.1. This is an honest, agent-run red-team of how engineering data behaves across a real project lifecycle: what the architecture handles, partially handles, or doesn't handle yet. Fixes are planned for v1.8 in the order under *Recommended v1.8 scope*. Since this review, v1.7.1 shipped calc-bound requirements (`gte_ref`/`lte_ref`/`gt_ref`/`lt_ref` against live calc outputs), which covers case V1. K5 (pinned vs live calc freshness) remains open.

Reviewed v1.7.0 (commit `09a9916`) from a clean export, reading the architecture, governance design, paper, security policy, changelog and code. Rows marked **Reproduced** were tested through the CLI on temporary copies of the fixtures. v1.7.1 was still in progress and is treated as a planned prerequisite, not as existing behavior.

**Total: 69 cases — 4 handled, 37 partial, 28 gap.**

Severity: **P0** = can silently corrupt or misrepresent engineering data, or bypass enforced governance; **P1** = likely to occur during a real project; **P2** = less frequent or manageable with an existing workaround.

The main pattern is that history is preserved well, but several governance states are only labels. A recorded waiver, approval or change request does not always control what the system then allows or reports. Configuration management standards such as EIA-649 and ISO 10007 separate configuration identification, baselines, change control and status accounting; the proposals below keep that separation with a few generic additions.

## Value lifecycle

| Case | Example | Current handling | Severity | Proposed fix (lean, domain-neutral) |
|---|---|---|---|---|
| V1. Calculated minimum replaced by a specified or purchased value | Sizing gives min ID 1.75 in; the purchase order specifies a 2 in pipe. | **partial** — Revisions preserve history and `field_provenance.origin`. v1.7.0 constraints cannot compare against calc outputs; v1.7.1 `gte_ref`/`lte_ref` is intended to add this. | P1 | Keep the calculated limit as a requirement, as v1.7.1 does. |
| V2. Purchased, received and as-built stages coexist | Design wall 10 mm; delivered 9.8 mm; field survey 9.6 mm. | **gap** — Each field has one current value. Origins do not include purchased or as-built, and a later stage replaces the current value. | P1 | Add optional coexisting observations per field with a generic stage and separate provenance, plus one declared governing stage. |
| V3. Changed value retains old provenance | The shipped demo changes design pressure from 16 to 18 bar, but still cites BOD RevA clause 3.1 and the original specifier and approver. | **gap** — **Reproduced.** `core.apply_event` retains previous provenance; `require_field_provenance` only checks that an entry exists. | P0 | Require fresh provenance when a value changes, or mark retained provenance suspect. Do not carry `approver` forward automatically. |
| V4. Sourced-value protection reused or weakened | An agent changes a sourced field using an old decision reference, or first relabels it as assumed. | **partial** — **Reproduced.** `protect_sourced_fields` blocked an overwrite with no decision. It accepted a nonexistent decision reference, which then authorized later changes; relabeling the provenance alone was allowed. | P1 | Require an existing decision for each protected change and protect provenance-only downgrades. |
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
| R3. Cascading decomposition | A system requirement changes and affects component requirements. | **partial** — **Reproduced.** `parent_id` appears in traceability. A parent–child cycle was accepted, and parent changes do not flag children. | P1 | Reject cycles and missing parents; propagate parent revisions to children. |
| R4. Verification after the design value changes | A test passed on one value; the value later changes. | **partial** — **Reproduced.** Editing a verified entity reset its status to Preliminary. Requirement verification only tracks `verified_req_version`, so it can still count as verified. | P0 | Pin verification to allocated value versions and calc runs; flag it when they change. |
| R5. Conditional or phase-specific requirements | A limit applies only during construction. | **gap** — Targets select entities, but constraints have no applicability condition. | P2 | Add an optional `when` condition using existing operators. |
| R6. Missing requirement target or field | A requirement refers to an item or field that is absent. | **partial** — Most comparisons fail on missing fields; `!=` passes. Requirements with no existing targets are skipped. | P2 | Report orphan targets and treat missing data as unknown. |

## Change management

| Case | Example | Current handling | Severity | Proposed fix (lean, domain-neutral) |
|---|---|---|---|---|
| C1. Implementation differs from approved change | A CR approved for one pressure change is used to change flow to 999. | **gap** — **Reproduced.** Checks cover CR status and subject only. A designer widened an approved CR's targets to `*`, and approved CRs could be reused. | P0 | Store approved field deltas and base versions, freeze them at approval, permit only those writes, and consume the approval after implementation. |
| C2. Concurrent CRs on the same value | Two CRs propose different values for the same pressure. | **gap** — **Reproduced.** Both were approved and applied sequentially without an overlap warning. | P0 | Detect overlapping open CRs; check base versions at approval and implementation; require reassessment if the basis changed. |
| C3. CR rejected after partial implementation | Three of five components change before the CR is rejected. | **partial** — **Reproduced.** Rejection blocks further writes and keeps earlier ones with links in `cr_links`. No cleanup is required. | P1 | Open an issue requiring a disposition: retain with new approval, or reverse. |
| C4. Rollback | A closed change must be undone. | **partial** — History and `baseline drift` support manual reconstruction. Closed CRs are terminal; no reversal command. | P1 | Generate a reversing CR and apply it atomically, checking for intervening changes. |
| C5. Emergency or temporary changes | A bypass is installed for 30 days. | **gap** — CRs have no type, expiry or restoration plan. | P1 | Add optional CR type, expiry and restoration plan; reuse waiver expiry checks. Require retrospective review for emergency changes. |
| C6. Baselines at different maturity per discipline | Piping is frozen, then electrical creates its own baseline. | **gap** — **Reproduced.** Only the latest baseline controls changes. A second baseline for another kind made previously controlled data editable without a CR. | P0 | Compose active baselines by scope; require an explicit authorized action to release control. |
| C7. CR workflow consistency | A CR is marked implemented with no changes, or verified by its requester. | **partial** — **Reproduced.** `cr transition` enforces transitions and closed CRs reject writes. Generic `propose` let a lead reopen a closed CR. Approval can skip assessment. | P1 | Enforce transitions at the common write gate and check implementation against linked events. |
| C8. Effectivity | A change applies only to wells drilled after a cutoff. | **gap** — CRs cover whole entities with no effectivity. | P2 | Add optional effectivity by date, entity set or serial range. |
| C9. Multi-hop impact analysis | A loop change affects an exchanger and a component attached to it. | **partial** — **Reproduced.** CR impact missed the second-level component. `lineage` walks multiple hops. | P1 | Base CR impact on transitive `lineage`, with a depth limit. |

## Calculations

| Case | Example | Current handling | Severity | Proposed fix (lean, domain-neutral) |
|---|---|---|---|---|
| K1. Calculation engine changes | A script is edited without changing its version, or a tool moves from v1 to v2. | **partial** — **Reproduced.** Engine versions are recorded per run. Editing the script left the calculation fresh; no registry of active engine versions. | P1 | Record an implementation hash when available and flag differences from declared current engines. |
| K2. Calculation depends on another calculation | A flow calculation feeds pipe sizing. | **handled** — `calc:` selectors form a DAG; stale upstream calculations make downstream ones stale. | P2 | Keep current behavior. |
| K3. Circular dependencies | Pressure depends on density and density on pressure. | **partial** — **Reproduced in part.** Graph walks raise on multi-node cycles. A self-referencing binding was accepted and reported fresh, with a missing-input note, and `check-stale` summarized 0 flagged. | P2 | Reject unresolved and self dependencies at binding time; record iterative solvers as one external result. |
| K4. Measurement invalidates a calculation | Measured pressure drop is 25% above the calculated value. | **gap** — Freshness depends only on recorded inputs; a separate measurement does not affect the calculation. | P1 | Link observations to calc outputs with a tolerance and raise an issue on disagreement. |
| K5. Pinned calculation looks fresh after live changes | Current flow changes after a calculation on a frozen input set. | **partial** — **Reproduced.** The result remains correctly reproducible for its pinned input set, but `check-stale` does not distinguish this from being current in the live store. Relevant to v1.7.1. | P0 | Report pinned validity and live currency separately; make live requirement checks evaluate live currency. |
| K6. Calculation uses uncertain inputs | A sizing run uses a conflicted flow and returns a Calculated result. | **partial** — Input hashes and missing-input checks exist; assumed, conflicted and suspect input states are not carried into results. | P1 | Propagate input quality flags to calculation results. |

## Multi-agent

| Case | Example | Current handling | Severity | Proposed fix (lean, domain-neutral) |
|---|---|---|---|---|
| M1. Agent acts on stale reads | Agent A sizes a pipe from a flow that agent B has since changed. | **partial** — **Reproduced.** An outdated `--expected-subject-version` failed with exit 3; an unguarded stale write succeeded. `propose` guards only its own subject; `simulate` supports several. | P0 | Require read-set guards in governed stores, including dependencies read from other entities and documents. |
| M2. Authority spoofing through claimed roles | A design agent supplies `--role safety_reviewer`. | **partial** — **Reproduced.** Deny rules block the declared role; claiming another role passed. CLI roles are documented as self-asserted. SECURITY.md suggests per-client HTTP role binding, but HTTP MCP has one shared bearer token and no such option. | P0 | Bind each HTTP credential to an actor and roles and enforce it server-side; correct SECURITY.md meanwhile. |
| M3. Governance bypass through alternate writes | A designer creates a CR already approved and uses it to edit a controlled system. | **gap** — **Reproduced.** Creating a CR checks only `assert`. Provenance for a denied field could be changed alongside another allowed field. `status.changed` and calc events have no authority-policy mapping. | P0 | Centralize authority checks at the common write gate; create CRs only as proposed; check all changed data and provenance fields; map every mutating event to an action. |
| M4. Governance policy changes or disappears | The policy file named by the manifest is missing. | **gap** — **Reproduced.** A missing policy file allowed a previously denied write. Policy is outside the event log, and an invalid mode falls back to off. | P0 | Fail closed on missing or invalid policy; record authorized policy versions in the log or signed anchors. |
| M5. Self-resolution and self-approval | An agent resolves its own conflict or approves its own CR. | **partial** — **Reproduced.** Authority restricts roles, not actors. The same actor resolved its own conflict, and a lead approved its own CR. | P1 | Add optional separation of duties by actor for approvals, verification and safety conflicts; require distinct actor ids. |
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
| W1. Multiple operating cases | Minimum ID is 1.75 in at normal flow and 1.9 in at max flow; purchased pipe is 1.8 in. | **gap** — No operating-case concept. Waiving applies to the whole requirement. | P0 | Add cases to requirements and scope each waiver to named cases. |
| W2. Waiver scope and conditions | Accepted only if max flow is limited to 120 m³/h. | **gap** — **Reproduced.** Approval stores free-text scope and conditions without enforcing them or changing requirement status. | P0 | Require explicit scope and turn conditions into linked requirement constraints. |
| W3. Waiver pinned to calculation basis | The required minimum later grows from 1.9 in to 2.1 in. | **gap** — **Reproduced.** Changing the threshold left the requirement waived; no basis is pinned. | P0 | Pin the waiver to requirement version, calc run, values and source revisions; reflag when the basis changes. |
| W4. Waiver authority | A lead without waiver permission creates an already waived requirement. | **partial** — **Reproduced.** Transitioning to waived is gated by `waive_requirement`; creating a waived requirement, marking verification waived, and relaxing constraints were not. | P0 | Require waiver authority for all equivalent paths and protect mandatory floors. |
| W5. Rationale, approval, expiry and residual risk | A waiver expires before replacement pipe arrives. | **partial** — Events require rationale and record actor and time. No approval link or expiry is required; a past expiry date had no effect. | P1 | Require independent approval, rationale and an expiry or revisit date; keep residual risk visible. |
| W6. Parent and child requirements | A system requirement is waived; its child remains approved. | **gap** — **Reproduced.** No inheritance or notification to children. | P1 | Do not inherit automatically; list children and require explicit dispositions. |
| W7. Later CR fixes the root cause | A CR replaces the pipe with a compliant 2.2 in pipe. | **gap** — **Reproduced.** The requirement stayed waived and verification stayed failed after the value became compliant. | P1 | Flag the waiver as ready to close once checks pass; close with a link to the fixing CR. |
| W8. Waiver visibility | A reviewer looks for accepted deviations and overdue waivers. | **partial** — Traceability shows the waived status. The waiver version bump creates a generic allocation suspect item; nothing is specific to waivers. | P1 | Add waiver columns, counts and dedicated suspect entries. |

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

## Recommended v1.8 scope

In priority order. Keep new fields optional for old stores, and run new strict checks first in stores with enforced governance.

1. **Close authority gaps (M2, M3, M4, M5).** Enforce checks at the common write gate, fail closed when policy is missing, bind HTTP credentials to identities, and add separation of duties. This is the foundation for trusting every other governance feature.
2. **Make change requests exact and baselines composable (C1–C4, C6, C7, M1, M6).** Approve specific field deltas against base versions, detect concurrent CRs, handle partial rejection, compose discipline baselines, and require stale-read guards.
3. **Introduce scoped waivers and operating cases (W1–W8, C5).** Build on v1.7.1 calc comparisons. Include conditions, pinned basis, expiry, residual risk and view changes; reuse the same expiry mechanism for temporary CRs.
4. **Keep provenance attached to the value it describes (V2–V4, V6).** Require fresh provenance on changed values and allow design, procured and as-built observations to coexist.
5. **Propagate staleness through the full dependency graph (R3, R4, C9, K5, K6).** Flag verification when allocated values change, propagate parent requirements to children, distinguish pinned from live calculations, and use transitive impact analysis.
6. **Complete document control (D2–D5, D7, M7, M8).** Add document status and holds, clause-level revisions, strict citation resolution, and confirmation only for current suspect items.
7. **Add units, intervals and operating cases (V7, V8, R1, R5).** Use one optional quantity representation across values, calculations, requirements and waivers. This can be built together with item 3; a minimal version is enough for v1.8.
8. **Add identity lifecycle and valid time (I1–I4, T1, T2).** Add retirement, aliases, atomic split and merge, and optional effective dates. If the release must be smaller, ship retirement now and defer split/merge and full bitemporal queries to v1.9.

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
