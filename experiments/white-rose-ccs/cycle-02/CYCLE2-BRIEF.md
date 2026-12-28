# White Rose CCS — Cycle 2 brief (Agent-SoT v1.4.0)
Worktree: /workspace/white-rose-c2 (branch testbed/white-rose-ccs). Store: experiments/white-rose-ccs/store
CLI: `python3 sot.py --root experiments/white-rose-ccs/store <cmd>` run from /workspace/white-rose-c2.
Four agents (process_capture, pipeline_transport, offshore_storage, hse_controls) run AT THE SAME TIME as separate agents.
You coordinate ONLY through the store (discover/read/delta/context-pack/propose/simulate/leases/issues). Do not edit other
roles' notes, do not read sot_pkg/ source, do not git commit/push (a synthesis pass does that). Never edit store files by hand.

Source facts: /workspace/white-rose/calc/wrc.json and white-rose-feed-improved.html (pre-extracted public UK gov KKD
documents K01–K45, Open Government Licence). Cycle 1 record: experiments/white-rose-ccs/{journal/cycle-01.md,friction-log.md}.
Never commit X-class demo values. Never invent a source.

Goals for each role, on its own entities:
1. Migrate entity values to v1.4 first-class `field_provenance` (sourced / assumed / conflicted / derived, with sources[] as
   document+page, competing[] for conflicts, rationale, decision_ref). Leave the manifest guards for the synthesis pass to turn on.
2. Flesh out missing design details that the published FEED documents leave out, ONLY as `assumed` with rationale, or
   `derived` from sourced values, with the derivation shown. Prefer fewer, well-justified values over many.
3. Work the open cross-role issues: WR-28 Barmston pump split (pipeline_transport lead) and WR-27 offshore venting
   (offshore_storage + hse_controls). Resolve only if the sources support it; otherwise sharpen the issue (exact competing
   values and sources, what evidence would settle it).
4. React to other roles' changes: poll `delta --since <your last seen>` several times while working; raise issues for anything
   that conflicts with your area.
Run at least 3 work rounds with delta polling between rounds.

Write experiments/white-rose-ccs/cycle-02/<role>.md: what you changed (event ids), assumptions added, issues raised or resolved,
and FRICTION (P0/P1/P2) with exact commands and outputs, especially anything about concurrency, provenance, context size,
or knowing what other agents did. Note anything an agent needs that v1.4 doesn't give.
