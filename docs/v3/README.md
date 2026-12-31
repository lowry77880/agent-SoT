# agent-SoT v3

Open-source, agent-operated Source of Truth data architecture for physical engineering projects.

- [Architecture specification](spec.md): invariants, data model, and touchpoints.
- [Slice 1 runbook](slice1-runbook.md): commands using the small synthetic samples in [`fixtures/v3/toy`](../../fixtures/v3/toy).
- [Evaluation summary](evaluation-summary.md).

## What It Can Do

### Implemented in Slice 1

- Register controlled source documents and link extracted requirements to verbatim source quotes with integrity hashes.
- Report extraction coverage and track questions about ambiguous, missing, or contradictory source clauses.
- Require human agreement and approval to freeze requirements baselines or delete requirements.
- Compare document revisions, distinguishing substantive changes, moved clauses, rewording, additions, and deletions, and mark affected verification proofs as suspect.
- Store each fact once, detect duplicate facts, and merge duplicates through the write gate.
- Track assumptions and propagate provisional status downstream until evidence replaces them.
- Generate requirements specifications, traceability matrices, and equipment datasheets with stamps that reveal stale or tampered views.

### Implemented in Slice 2

- Store physical engineering P&ID connectivity directly in the store (`equipment`, nozzles, `line_spec`, `process_line`, `valve`, `instrument`, `control_loop`, and typed `process`/`impulse`/`signal` connections) with commit-gate graph integrity checks (no dangling ports, no duplicate tags, valid connection endpoint types).
- Persist sheet layout hints keyed by stable internal object IDs so attribute edits and tag renames leave coordinates byte-identical, while topology additions or label overflows raise targeted agent layout tasks through deterministic font-metric render-fit checks.
- Render stamped SVG P&ID sheets, Line Lists, and Instrument Indexes from one connectivity graph, verified with `view verify-stamp` and protected against re-registration as authoritative sources.
- Apply milestone-only revision labels (`milestone.labeled`) and track per-actor view access separately from physical engineering events so `view diff-since-viewed` reports field-level changes grouped by object, change kind, and cause (or between two milestone labels).

### Implemented in Phase 3

- Manage full physical engineering lifecycle stages (`concept`, `design`, `specified`, `purchased`, `as_built`, `as_operated`, `decommissioned`) with gated `stage.transitioned` checks, concept-only range values, `option_set.down_selected` retaining losing options as `rejected_alternative` records, and non-destructive `as_built` deviation tracking alongside `design` and `as_operated`.
- Maintain asset continuity with immutable `asset_id` vs. mutable tags across `asset.renamed` (preserving aliases, P&ID connections, and layout hints), `asset.replaced` (keeping certificates bound to retired serials and flagging missing replacement-serial certificates), `asset.rerated` (flagging dependent calculations, proofs, and approvals suspect), and `asset.decommissioned` (enforcing left-in-place closure records before `decommissioning_freeze`).
- Enforce the inspection finding lifecycle (`finding.opened` → `finding.fix_submitted` → `finding.accepted`) retaining both opening and fix evidence permanently and requiring an independent token-bound human reviewer (separation of duties).
- Track regulator `approval` entities bound to design versions with linked `approval_conditions[]` requirements, deterministic in-condition vs. out-of-condition checks on edits, human-only `approval.dispositioned` workflows, and pre-expiry / expired alerts via `status alerts`.
- Enforce contractual handover as a multi-party signed store freeze (`handover_freeze` / `contract_freeze`) blocked by provisional items, open findings, unsettled approvals, or missing replacement certificates, gating post-freeze edits behind human-approved `change_order` records and flagging `potential_change_order` when a client source revision affects frozen scope.

### Planned capabilities
- Connect external simulation and client-required tools through mapped inputs and governed write-back.

Scenario-level test material and detailed evaluation reports are kept in a separate development repository.
