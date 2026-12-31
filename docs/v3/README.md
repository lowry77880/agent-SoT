# agent-SoT v3

Open-source, agent-operated Source of Truth data architecture for physical engineering projects.

- [Architecture specification](spec.md): invariants, data model, and touchpoints.
- [Runbook](slice1-runbook.md): verified toy walkthroughs across Slices 1–2 and Phases 3–4.
- [Evaluation summary](evaluation-summary.md): blind evaluation scores, architectural fixes, and remaining limits.

## Implemented Capabilities (v3.0.0)

- **Slice 1 (Design Basis & Fact-Once):** Register controlled source documents, link extracted requirements to verbatim clause pointers, report coverage and clarification queries, diff document revisions into substantive vs. editorial changes, enforce single-source `$fact_ref` storage, propagate field-scoped provisional status, and render stamped requirements specs, traceability matrices, and equipment datasheets.
- **Slice 2 (P&ID Connectivity & Reviewer Deltas):** Store P&ID topology and equipment/line/instrument connectivity in one model, render deterministic P&ID SVGs, line lists, and instrument indices with view stamps, and show each reviewer changes since their last view.
- **Phase 3 (Lifecycle, Assets & Handover):** Enforce project lifecycle stages from `concept` through `decommissioned`, option-set down-selection, asset lineage (rename, replace, rerate, decommission), inspection findings, conditional regulator approvals, and two-party signed handover/contract freezes with change-order gating.
- **Phase 4 (External Systems, Bound Models, 3D Geometry & Brownfield Import):** Authenticate external systems as token-bound principals under Role `(a)/(b)/(c)` commit-gate enforcement, bind external models by file hash with stamped input push and drift-checked result pull, author store-owned 3D/plot-plan geometry with stamped `geometry_layout` rendering, and reconcile brownfield `import_debt` scored by `roundtrip diff`.

Scenario-level test material and detailed evaluation reports are kept in a separate development repository.
