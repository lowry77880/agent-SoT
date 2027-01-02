# Blind Design Brief: A Source of Truth for Physical Engineering Projects

This brief describes a problem, not a solution. It is meant to be handed to a designer (human or AI) who has never seen any existing implementation. Please design from this page alone before looking at anything else.

## The setting

A physical engineering project (a plant, a building, a pipeline, a piece of equipment) produces a huge amount of technical information over its life: requirements, design basis, equipment data, calculations, drawings, vendor data, reviews, approvals, and changes. Today that information lives in documents, spreadsheets, email, and people's heads.

On the projects this is meant for, most of the day-to-day reading and writing of that information will be done by AI agents working alongside human engineers. Several agents may work at once, each with a narrow job. Humans still own the judgement calls: approving designs, signing off reviews, accepting risk.

Design a data architecture that serves as the single source of truth for one such project. The primary users are agents, not humans. Human-facing documents and screens can be generated from it, but they are not the goal.

## What goes wrong today

These are the failure modes the design must prevent or make visible.

1. **Conflicting sources.** Two documents give different values for the same thing (a design pressure, a flow rate, a dimension). Nobody knows which one governs, or both get used in different places.
2. **Stale copies.** A value is copied into a calculation, a datasheet, or another document. The original changes, and the copies don't. Downstream work is quietly built on old numbers.
3. **Decisions with no recorded reason.** A choice was made (a material, a design margin, a vendor), but the reason was never written down. Later, nobody can tell whether it still applies when conditions change.
4. **Rejected options resurfacing.** An option that was studied and rejected comes back months later because the rejection and its reasons were lost.
5. **Multiple agents writing at once.** Several agents update related information at the same time. Changes collide, overwrite each other, or leave the record half-updated.
6. **Unclear authority.** Anyone (or any agent) can change anything. There is no reliable way to know who is allowed to propose, review, approve, or sign off, or to stop an agent from doing something only a human should do.
7. **Missing provenance.** A number exists, but nobody can say where it came from: which source document, which calculation, which assumption, which person or agent.
8. **Lost history at handovers.** Projects move through phases (concept, design, construction, operation), and responsibility passes between parties. At each handover it is unclear what exactly was handed over, what was agreed, and what has changed since.
9. **Slow orientation.** A new agent (or engineer) joining the project has to read everything to figure out what matters, what is settled, and what is still open.

## What the design must provide

- **One authoritative place for each fact.** Any copy, report, or document is a view that can be regenerated, not a second source.
- **Conflict handling.** When sources disagree, the disagreement is recorded and resolved explicitly, with a reason, rather than silently picking one.
- **Staleness awareness.** When an input changes, everything that depends on it is identifiably out of date until it is reworked or reconfirmed.
- **Recorded reasoning.** Every decision carries its rationale, the options considered, and why the others were rejected, in a form an agent can query.
- **Safe concurrent work.** Multiple agents can work at once without corrupting the record. A change either fully applies or doesn't apply at all.
- **Roles and permissions.** It's clear who may propose, check, approve, and sign off. Human-only judgements cannot be performed by an agent, and the system enforces this rather than relying on good behaviour.
- **Provenance for everything.** Every value can be traced to its source, who or what recorded it, when, and under what authority.
- **Units and meaning.** Quantities carry units and enough meaning that an agent can use them correctly without guessing.
- **Lifecycle and handovers.** The project can capture an agreed, unchangeable snapshot at a milestone or handover, tell that snapshot apart from ongoing live work, and control changes after it.
- **Fast orientation.** A new agent can ask "what is this project, what is settled, what is open, and what should I do next?" and get a useful answer without reading everything.
- **Auditability.** Someone can reconstruct what the project knew at any past point, and who changed what.

## Constraints and preferences

- Design for agents first. Favour structured, queryable information over prose.
- Keep it practical for real projects: an engineer reviewing the design should recognise how their projects actually work.
- Outside documents (vendor data sheets, standards, signed approvals) are evidence. The design should say how evidence is referenced and kept trustworthy.
- Say what you would deliberately leave out, and why.

## What to produce

1. A description of the data architecture: the core concepts, how information is stored and changed, and how each failure mode above is prevented or made visible.
2. How agents interact with it: reading, proposing changes, getting approval, and orienting.
3. The main trade-offs you made and the risks that remain.

---

## Prompt for the designer

1. Design a source of truth data architecture blind, using only this brief. Don't look at any existing implementation first.
2. Then compare your design with the open experiment at https://github.com/lowry77880/agent-SoT. Note where each design is stronger, weaker, or simply different.
3. Propose a merged design that keeps the best of both, and explain each choice.
