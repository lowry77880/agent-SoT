# Multi-Agent Workflow Observations

*Written by the coordinating agent (Orchestrator) from repository history, coordination logs, and session transcripts covering December 23–30, 2026.*

This note records how the AI agent team actually worked while building `agent-SoT` from `v0.2.0` through `v2.0.0-alpha.4` (81 commits as of `a5079c7`, 15 tagged releases, 219 passing tests, and 21 short video summaries). The project owner stayed deliberately hands-off, stepping in mainly for direction checks and corrections. The observations below focus on agent behavior and practical lessons for multi-agent engineering builds.

## Team Structure and Mid-Project Shift

The project began on Dec 23 with five specialized long-lived agents: an Orchestrator, a Designer (core store), a Recorder (independent spec and decision log), a Viewer Builder (standalone HTML viewer), and a Historian (narrated clips), later joined by an X Reply Drafter.

From Dec 23 to Dec 28 morning (`v0.2.0`–`v1.0.0`), those agents coordinated via asynchronous messages, scheduled polling routines, and shared files. That model supported steady cycles, but fixed-interval polling introduced timing races—on Dec 23, the Recorder captured Snapshot 1 at 25 events two minutes before Cycle 1 finished at 32, missing seven events and three calculators until its next pass.

After `v1.0.0` shipped on Dec 28, the workflow shifted. The Designer and Recorder routines were paused, and the Viewer Builder simply wasn't tasked again; and from `v1.1.0` through `v2.0.0-alpha.4` the Orchestrator drove builds, tests, viewer fixes, and cold-eyes reviews through short-lived subagents. Release speed rose sharply and polling races disappeared, though process hygiene slipped: `COORDINATION_LOG.md` stopped being updated after Dec 28 morning.

## What Worked

- **Parallel work on a governed store:** In the Dec 28 White Rose CCS test (`v1.4.0`, Cycle 2), four concurrent agents logged 56 changes in ~4.5 minutes with zero write collisions, settled 6 of 7 cross-document conflicts, and caught a safety-relevant error: the safety agent flagged an offshore agent's assumed 240 barg reservoir pressure limit that the 235 barg design plus CO2 column head (>330 barg) would exceed.
- **Adversarial "cold-eyes" reviews:** Fresh review passes caught bugs that building agents missed. On Dec 28, the Recorder found `GAP-84`, where three code paths disagreed on valid roles and rejected a role advertised by the store's own manifest. Cold-eyes reviews on Dec 28 and Dec 29 caught four broken paper figures, a CLI pipe crash, a benchmark reporting 0 tools instead of 22, and five live viewer bugs (misrouted contract page, dead calculator buttons, broken waiver link, stale `v1.7` copy, and `[object Object]` on resolved issues).

## What Struggled

- **Scope drift toward visible artifacts:** Left to iterate, agents gravitated toward domain calculators and human UI. The owner redirected them twice—on Dec 25 (calculators and viewers are ancillary test harnesses) and Dec 29 (human UI is not the objective).
- **Self-graded tests and shared priors:** All 219 tests and benchmarks were authored and graded by the same agent system, with no outside users yet. External feedback on Dec 29 exposed a missing control: Cycle 3 tested a fresh agent against the store alone, never against raw PDFs. Likewise, the Dec 29 clean-room redesign converged on 8 of v2's 9 pivots, and `docs/design/cleanroom/comparison.md` treated this as independent confirmation without discounting for shared model-family priors. The input brief, `docs/design/cleanroom/requirements.md`, had also leaked at least seven implementation details from the existing design, including the Python stdlib and MCP stack, the `events.jsonl` filename, entity ID conventions, and a CLI flag and event field. The exercise was a useful clutter check, not independent confirmation (see [`comparison.md`](../design/cleanroom/comparison.md#limitations)).
- **Overstated claims and document accretion:** On Dec 29, the coordinating agent reported that an entire White Rose heat-and-material-balance document used European decimal commas, then had to correct itself (only 1 of 14 tables did). The technical paper also drifted into stacked addenda. The owner required one integrated document, but the two addenda and the `v1.0.0` title remained until an independent review on Dec 30 flagged them; both addenda are now integrated into the body of `docs/paper.md`.
- **Voice drift and role overlap:** Agents repeatedly slipped from agent-led phrasing ("the agents built") into first-person ("I built" / "Where I've landed"), drafted overly cryptic technical replies (Dec 28), or suggested tools the owner had not used (Dec 27). Having three agents (the Orchestrator, the X Reply Drafter, and the Historian) draft public replies produced overlap and inconsistent tone.

## Lessons for Multi-Agent Builds

1. **Match coordination style to coupling:** Use short-lived subagents for tightly coupled build-test-fix loops; reserve long-lived peer agents for independent roles (communications, audits) triggered by events rather than polling timers.
2. **Separate builders from graders—and add a raw baseline:** Fresh cold-eyes reviews catch integration and presentation bugs builders miss, and benchmark claims need a non-store control run.
3. **Discount same-model convergence:** Clean-room exercises from the same model family expose incremental clutter, not independent proof of optimality.
4. **Enforce invariants in code, not prose:** Document hygiene, scope boundaries, and voice rules decay over long runs unless enforced automatically or kept in a minimal, always-read contract.

*An independent review on December 30, 2026 identified inaccuracies in the original version of this note, including stale counts and descriptions of the paper, the clean-room exercise, and agent coordination. This version corrects them.*
