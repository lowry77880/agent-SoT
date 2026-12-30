# Systems Engineering Gap Review

Reviewed against `main` at `48c7af4` (`v2.0.0-alpha.4` plus the hold-and-seal fix), using the technical processes and technical management processes of ISO/IEC/IEEE 15288:2023 and the INCOSE Systems Engineering Handbook (5th edition). Ratings describe **implemented behavior today**; planned v2 work does not raise a rating. **Handled** means the store records and governs the main information the process needs; **partial** means it can be represented or partly enforced; **gap** means there is no dedicated support. This is a review of the data architecture, not a conformance assessment.

The store is strongest on configuration and information management. The main missing chain is the one from stakeholder needs to allocated system requirements, independent verification evidence, and validation against those needs.

Existing gaps are cross-referenced by ID to [`docs/known-gaps.md`](../known-gaps.md); only new gaps appear below as `SE-*`. Evidence comes from `sot_pkg/`, the schemas, [`v2-proposal.md`](v2-proposal.md), [`workflow-storyboards.md`](../workflow-storyboards.md) and [`workflow-cases.md`](../test-cases/workflow-cases.md).

## Coverage

**21 areas: 2 handled, 13 partial, 6 gap.**

| Process area | Rating | Evidence in the current store | Existing and new gaps |
|---|---|---|---|
| Business or mission analysis; stakeholder needs and requirements (15288 6.4.1–6.4.2) | gap | A `document` and a requirement's `source` can cite a client basis, and layered requirements preserve `owner` claims (`schemas/requirement.schema.json`). There is no stakeholder need, business objective, concept of operations, or operational scenario record in `core.py:ENTITY_KINDS`. | SE-2 |
| System requirements (6.4.3) | partial | `requirement.defined` stores a statement, source, constraints and layered precedence; `predicates.py:evaluate_requirement_predicates` evaluates constraints. The governance fields are optional and their enumerated values are not checked on write; `schemas/requirement.schema.json` describes only part of the requirement data. | R1, R2, R5, R6; SE-1, SE-11 |
| Requirements decomposition and allocation | partial | Single `parent_id` tree; `governance.py:check_requirement_parent_cycles` and `parent_requirement_changed` in `compute_suspect_items`. `allocations[]`, `target`, `target_kind` and `applies_to` assign requirements to entities. No multiple-parent derivation, derived-requirement justification, or check that every approved requirement is allocated. | R3, R6, I1, I2; SE-2, SE-3 |
| Architecture and design definition (6.4.4–6.4.5) | partial | Generic `project`, `system`, `assembly`, `material` and plugin kinds hold design data; `stages.py` keeps lifecycle stages; named input sets represent alternatives. Entity `refs` are untyped strings (`schemas/entity.schema.json`), so functional decomposition, physical decomposition and `satisfies` links cannot be distinguished. Planned process connectivity is domain-specific. | I1–I4, V9; SE-5 |
| Interface management (ICDs) | gap | Only generic entities and untyped refs can model an interface today. No interface entity or agreement state exists in `sot_pkg/`. Planned for v2-beta as S11 (workflow tests TC-21, TC-22). | S11; SE-6 for integrating across them |
| System analysis, trade studies and decision management (6.4.6, 6.3.3) | partial | `decision.recorded` stores a decision with rationale and evidence; input sets branch scenarios and `views.py:compare_sets` compares them; `governance.py:suggest_conflict_resolutions` ranks conflicting sources. No structured alternatives, predeclared criteria, scores or rejection reasons. | K1–K6; SE-7 |
| Implementation (6.4.7) | partial | `stages.py` records design, specified, purchased and as-built values side by side and flags stage divergence. This stores implementation results; it does not plan or execute implementation. | V6, V9, V10, S10 |
| Integration (6.4.8) | gap | Dynamic set aggregation (`set_bindings.py`) and cross-field ordering predicates can check combined values, but there is no integration step, ordered set of components, or integration result tied to the component versions combined. | S3, S8; SE-6 |
| Verification (6.4.9) | partial | `build_traceability_matrix` displays `verification.method/status/evidence`; `compute_suspect_items` flags changed requirements and designs. `VERIFICATION_METHODS` lists analysis, inspection, test and demonstration but is never referenced elsewhere. See the reproduction below. | R4, K5, S1, S2, S6, S8, W1–W8; SE-1 |
| Validation (6.4.11) | gap | Store commands named `validate` check data and constraint validity, not whether the system meets stakeholder needs in its intended use. The simulation storyboard (WF-09) relies on external benchmarks; S12 plans operational feedback after handover. No distinct validation record exists. | K4, V5, S6, S12; SE-4 |
| Bidirectional traceability matrix | partial | `governance.py:build_traceability_matrix` is requirement-centric: source document → requirement → allocations → verification. `compute_impact_analysis` finds requirements from a changed entity. `lineage.py:_build_edges` omits requirement allocations, targets, parents and sources, and nothing reports uncovered needs or unjustified design elements. | D7, R6, C9; SE-3 |
| Transition and handover (6.4.10) | partial | Baselines, holds and seals committed through `preflight.py`, signed checkpoints (`signing.py`) and portable bundles (`bundles.py`) can freeze and transfer a record. There is no phase-gate handover or receiving-party acceptance today; Pivot 6 and S7 are planned for v2-beta. | S7, S8, S12, S14; SE-1, SE-4 |
| Operation, maintenance and disposal (6.4.12–6.4.14) | partial | Temporal facts, calibration records (`temporal.py`), artifacts and configurable stages can hold operating and maintenance data. No dedicated maintenance or disposal workflow; Pivot 4 plans entity retirement. | S3, S4, S12, S14, I4; SE-13 |
| Project planning (6.3.1) | gap | No technical plan, work breakdown, schedule or resource record is enforced. `views.py:render_schedule` is an assembly/opening schedule, not a project schedule. An action-item tracker was deliberately deferred in `docs/design/v1.7-governance.md`; keep this tailored out of the core beyond the phase and verification schedule in SE-1. | S7, S14 |
| Project assessment and control (6.3.2) | partial | Status board, suspect queue, transition-controlled change requests and leases show current state. There is no comparison of technical progress against planned milestones or review entry/exit criteria. | M6, M7, S7; SE-1, SE-10 |
| Risk and opportunity management (6.3.4) | partial | `issue.raised` / `issue.resolved` (`core.py`) record severity and affected items; waivers require `residual_risk` (`waivers.py`). No likelihood, consequence, owner, mitigation, pre/post-mitigation assessment, or opportunity record. | S16; SE-9 |
| Configuration management: baselines and change control (6.3.5) | handled | `cli_governance.py:cmd_baseline` freezes entity versions and state hash; `load_active_baselines` and `check_change_control_events` enforce composable baselines; `CR_TRANSITIONS` and `baseline_drift` track changes. This is the strongest area; known exceptions remain. | C4, C8, T4, V10 |
| Information management (6.3.6) | handled | Append-only hash-chained log (`core.py`), field provenance (`provenance.py`), content-addressed artifacts (`artifacts.py`), read filtering (`acl.py:scoped_state`) and verified bundles (`bundles.py`). Known exceptions remain. | D2–D9, M9–M12 |
| Measurement (6.3.7) | partial | Traceability summary counts traced, allocated, verified and suspect requirements; `bench.py` measures the repository itself. Stores have no measure definitions tied to information needs, periodic capture or action thresholds. | S3, S4, S14; SE-10 |
| Technical performance measures and margins | gap | Typed quantities carry tolerance and uncertainty, and predicates check limits. `views.py` and the requirement evaluators do not compute a performance trend, allocated budget, design margin or reserve. Storyboards WF-04 and WF-05 express individual limits only. | S1, S3, S4, S9; SE-8 |
| Quality assurance (6.3.8) | partial | Versioned policy (`policy.py`), authority checks (`check_authority_events`), write preflight (`preflight.py`), `validate`, signed anchors and an optional HTTP audit log enforce and record rules. Separation of duties (`_normalize_sod`) covers only conflict resolution, change approval and waiver approval; candidate confirmation separately requires a different actor. No process-audit or corrective-action record. | D9, M7, M8, S10, S15; SE-1, SE-12 |

### Reproduced verification weakness

On a temporary copy of `fixtures/governance-demo` (authority policy `enforce`), one actor created a system with `design_pressure: 10` and an approved requirement `design_pressure >= 16`, and set the requirement's verification to `{"method": "guesswork", "status": "passed", "evidence": []}`. The write succeeded. `view traceability` counted it as **verified clean**, while `validate --strict` reported the violated constraint as a warning. `lineage` on a design entity likewise returned no requirement links in a fresh store, whereas `impact` did find the requirement.

## Prioritized New Gaps

Severity follows [`known-gaps.md`](../known-gaps.md). All additions are domain-neutral and follow the v2 compatibility rule: warn on upgraded stores, enforce on fresh v2 stores. Put new code in new modules rather than growing the grandfathered ones.

### P0

**SE-1 — Verification is self-declared and disconnected from evidence (`v2.0-beta`).**
- **Implementation status:** Write-time independent verification is implemented (verification policy v1): `vv.recorded`, matching evidence, separation of duties, predicate and waiver checks, and evidence-change staleness. Requiring plans at initial approval, token-bound identity for floor requirements, and handover gates remain part of v2-beta.
A requirement can be counted as verified without a valid method or any evidence, by its own designer, even while its constraints fail. Waiver controls (W1–W8) do not cover a plain `passed` status. R4 only concerns later staleness, and M5's enforced separation of duties does not include requirement verification.
- **Minimal design:** Implement the [verification plan and independent result model](v2-proposal.md#pivot-10-needs-independent-vv-and-bidirectional-traceability): require a planned method and criteria at requirement approval; record results as separate append-only `vv.recorded` events pinned to versions; reject unverifiable passes at the common write gate; add a `verify_requirement` authority action and a `requirement_verification` separation-of-duties rule; and make the v2-beta handover evaluate every in-scope requirement.

### P1

**SE-2 — No stakeholder needs or business objectives (`v2.0-beta`).**
Requirements can cite documents, but an agent cannot tell whose need a requirement serves, which operational scenario applies, or which needs have no requirement.
- **Minimal design:** Add entity kind `need` with `category` (`mission` or `stakeholder`), `statement`, `stakeholders[]`, optional `scenarios[]` (text or `artifact_ref`, covering normal, startup, shutdown, upset and maintenance as applicable), `acceptance_criteria`, and `status` (`draft`, `accepted`, `rejected`, `withdrawn`) with a rationale for rejected or withdrawn needs. Add `derives_from[]` to requirements, retaining `parent_id` as a compatible shorthand for a single parent. Every approved requirement needs at least one such link to a need or another requirement, or a `derived_basis` citing a standard, decision, risk or engineering analysis with a rationale. Flag accepted needs with no requirement and no recorded disposition.

**SE-3 — Traceability is incomplete in the reverse direction (`v2.0-beta`).**
The matrix reads only `allocations[]`, while predicates also use `target`, `target_kind` and `applies_to`. `lineage` does not walk requirement links. R6 covers requirements pointing to missing targets; the opposite case—design elements or requirements with no justification—is not reported.
- **Minimal design:** Build one shared set of typed requirement edges from needs, `parent_id`, `derives_from[]`, allocations, `predicates.py:requirement_targets`, interfaces, and verification results. Use it in `build_traceability_matrix`, `lineage.py:_build_edges` and `compute_impact_analysis`. Add an opt-in reverse section to `view traceability` that starts from a need, design element or evidence record, and a paginated coverage report: needs without requirements, requirements without justification or allocation (leaf requirements), design elements in scope without requirements or a `justified_by` decision, and requirements without current evidence. Keep default v1 output unchanged and apply `acl.py:scoped_state`.

**SE-4 — No validation distinct from verification (`v2.0-beta`).**
Verifying every requirement does not show that the requirements themselves capture what stakeholders need. K4 and V5 concern measurements disagreeing with calculations or assumptions; S12 concerns later operational feedback.
- **Minimal design:** Reuse `vv.recorded` with `purpose: "validation"`, targeting an accepted `need` and one of its operational scenarios. Record the intended environment, method, acceptance criterion, result and evidence. The validator must be independent of the design, and is either the stakeholder or an authorized representative; record which, along with `actor_assurance`. A failed validation raises an issue linked to the need and opens a change request if a requirement must change. Give each validation a due phase, and require validation for the final handover to the intended user; carry later-phase validations in the handover register with an owner.

**SE-5 — Architecture and functional allocation are untyped (`v2.0`).**
Nothing distinguishes a function from the physical element that performs it, or composition from a generic reference.
- **Minimal design:** Add a small generic `links[]` list of `{rel, id}` with core relations `part_of`, `performs` (element performs function), and `satisfies`, leaving existing `refs` readable. Add a generic `function` entity kind. Reject cycles in `part_of`. Allow requirement allocations to point to functions and derive the implementing elements through `performs`. Plugins may add namespaced relations.

**SE-6 — No integration plan or integration evidence (`v2.0`).**
Component checks can all pass without any record that the components were combined and checked together. S11 plans the agreement on interface values, not the integration of elements.
- **Minimal design:** Add an optional integration entry to the verification plan: `level` (`element`, `subsystem`, `system`), `elements[]`, `interfaces[]`, and `depends_on[]` earlier checks. Record the integration result through `vv.recorded`, pinning the versions of all combined elements and interfaces. A result is stale if any pinned element changes. Flag an integration check whose prerequisite checks have not passed; do not require every component to pass where an authorized plan explicitly allows otherwise.

**SE-7 — Trade studies and rejected alternatives are not structured (`v2.0`).**
Decisions retain a rationale, but not the alternatives considered or the criteria used to choose.
- **Minimal design:** Extend existing `decision` entities with optional `alternatives[]` (`id`, description, optional `input_set`, evidence), `criteria[]` (requirement or measure, mandatory vs scored, optional weight), `evaluations[]`, `selected`, and a rejection reason per rejected alternative. Evaluations pin the input-set hashes they used. Reject selection of an alternative that fails a mandatory requirement unless an active waiver covers it. Flag the decision as suspect when pinned inputs change. Include rejected alternatives in context packs for the same targets so agents do not silently re-propose them.

**SE-8 — No technical performance measures, budgets or margins (`v2.0`).**
A value can pass a hard limit while its margin is shrinking, and nothing records how a system budget is divided among elements. S1, S3, S4 and S9 cover uncertainty, data shapes and aggregation, not performance tracking.
- **Minimal design:** Add optional `tpm` metadata to a requirement or a generic `measure`: observed field or calc output, direction, threshold (mandatory), objective (desired), warning margin, and optional child allocations. Derive margin using typed quantities (differences between absolute values are deltas), report the least-margin operating case, and show values over successive baselines. For additive budgets only, check that allocated child amounts plus declared reserve do not exceed the parent budget. Warning margins raise observations; they do not block writes unless declared as a requirement.

**SE-9 — No risk and opportunity register (`v2.0`).**
Issues record problems after they occur, and residual risk exists only as text on waivers.
- **Minimal design:** Add entity kind `risk` with `type` (`threat` or `opportunity`), cause, consequence, `affects[]`, owner, initial and residual likelihood and consequence on a store-declared scale, response (`avoid`, `mitigate`, `transfer`, `accept`, `exploit`, `enhance`), mitigation links to requirements or changes, and review date. An issue may link to the risk that materialized. Feed open risks above a store threshold into the Pivot 6 handover register, and require an authorized approver for acceptance of high residual risk.

### P2

**SE-10 — No defined engineering measurement program (`v2.0`).**
Traceability counts exist, but a project cannot define what it wants to learn from them, when to capture them, or what action a threshold triggers.
- **Minimal design:** Let `manifest.json` declare a few measures: name, information need, one of a fixed set of derived queries (for example verification coverage, stale evidence, open risks, time to close issues), target, and action owner. Expose current values through an opt-in view and store only the values captured at phase gates, pinned to the handover baseline. Keep repository benchmarks in `bench.py` separate.

**SE-11 — Requirements lack approval-time quality checks (`v2.0`).**
Any `req_status` or verification value can be written, and an approved requirement may have no statement or priority. R1 addresses conflicting constraints specifically.
- **Minimal design:** Enforce `REQ_STATUSES`, verification methods and result statuses on new writes. At approval, require a non-empty statement, justification (SE-2), and a verification plan (SE-1); add optional `priority` and `criticality`. Emit warnings, not blocks, for vague terms or apparent compound statements. Publish these fields in the requirement schema and the discovery contract.

**SE-12 — No quality-assurance audit or corrective-action record (`v2.0`).**
The store enforces policies but does not record a periodic independent check that the process itself was followed.
- **Minimal design:** Record a QA audit through the existing `decision` or a dedicated audit event: auditor independent of the audited work, pinned baseline, checklist or policy version, sampled records, findings as issues, and corrective actions linked to change requests. Require evidence before closing a corrective action. Reuse the optional HTTP audit log and existing suspect queue as inputs; S15 remains the fix for review rubber-stamping.

**SE-13 — No disposal or retirement obligations for a system (`v2.0`).**
Pivot 4 retires data entities, but says nothing about decommissioning the real system or retaining its records.
- **Minimal design:** Allow a retirement event to reference retirement requirements and a disposal decision, and carry unmet obligations into the final register. Add an optional retention period to the book metadata. Defer implementation until a test case needs it.

## SysML v2 Relationship

[SysML v2](https://sysml.org/sysml-specs/) (OMG, September 2025) is a modeling language built on KerML, with textual and graphical notations. Its definitions and usages describe parts, ports, interfaces, actions, requirements, constraints, and verification and analysis cases, with relationships such as satisfy and verify. The separate Systems Modeling API and Services specification provides standard access to projects, elements, commits and branches. The textual notation makes SysML v2 considerably easier for agents to read and write than diagram-centered models.

SysML v2 describes what a system model contains. agent-SoT governs how multiple agents and people record, change and trust engineering information: field-level provenance, authority, change requests, scoped waivers, suspect tracking and handover. The two overlap on structure, requirements and trace links, and could exchange that overlap without either replacing the other.

**Recommendation: yes, as an optional plugin outside the core, in `v2.0` or later.** Add it beside the DEXPI plugin, after SE-1 through SE-4 settle the core relationships.

- Map parts to system/assembly entities and `part_of`; ports and interfaces to S11 interfaces; requirements to requirements; satisfy links to allocations; and verification cases to verification plans and results.
- Start with export-only of this subset to textual SysML v2. Add import through the standard API's JSON representation or an external parser, because hand-writing a full SysML parser in the stdlib core would be a large task. An optional parser may live outside the core; the core itself stays dependency-free.
- Keep a persistent mapping between SysML element IDs and agent-SoT IDs, plus the source file or commit hash. Bring imports in as candidates through the normal write gate, subject to existing authority and change control.
- Report every unmapped construct in an import/export loss report. Governance history, waivers and approvals remain native; do not present the exchange as lossless.
- Start building it only when a test case or user needs exchange with an MBSE tool. ReqIF is a comparable later option if requirements exchange alone is requested.

The existing plugin hooks in `sot_pkg/plugins.py` provide renderers, entity kinds and validators. A SysML plugin would also need a CLI/MCP entry point that reads scoped state and submits simulated change sets; add that as a generic hook rather than a SysML-specific core feature.

## References

- [ISO/IEC/IEEE 15288:2023](https://www.iso.org/standard/81702.html)
- INCOSE Systems Engineering Handbook, 5th edition, 2023.
- [OMG SysML v2 specifications](https://sysml.org/sysml-specs/)
