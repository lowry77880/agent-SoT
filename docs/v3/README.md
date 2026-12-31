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

### Planned capabilities

- Store connectivity and render P&IDs, line lists, and related views from one model, with checks on generated documents.
- Show each reviewer the changes since they last viewed the data.
- Track assets, changes, inspection findings, and conditional approvals through the full lifecycle to plant closure.
- Freeze the store at contractual handover.
- Connect external simulation and client-required tools through mapped inputs and governed write-back.

Scenario-level test material and detailed evaluation reports are kept in a separate development repository.
