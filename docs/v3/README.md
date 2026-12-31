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

### Planned capabilities
- Track assets, changes, inspection findings, and conditional approvals through the full lifecycle to plant closure.
- Freeze the store at contractual handover.
- Connect external simulation and client-required tools through mapped inputs and governed write-back.

Scenario-level test material and detailed evaluation reports are kept in a separate development repository.
