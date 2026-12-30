# AGENTS.md — Coding Agent Guide for agent-SoT

**agent-SoT** is a zero-dependency, event-sourced engineering Source of Truth designed for multi-agent and human workflows (governed audit log, typed quantities, lifecycle stages, bi-temporal queries, and MCP server).

## Repo Layout

- `sot.py` — thin CLI entrypoint (`python3 sot.py <cmd> ...`).
- `sot_pkg/` — stdlib-only core package (`core.py`, `claims.py`, `policy.py`, `acl.py`, `quantities.py`, `stages.py`, `temporal.py`, `preflight.py`, `governance.py`, `predicates.py`, `calcs_dag.py`, `views.py`, `context.py`, `mcp_server.py`, `mcp_profiles.py`, `cli*.py`).
- `schemas/` — canonical JSON Schemas (`event.schema.json`, `entity.schema.json`, `binding.schema.json`, etc.).
- `fixtures/` — example stores (`brenham-house/`, `microgrid/`, `quantities-demo/`, `lifecycle-demo/`). **Example data only.**
- `tests/` — `unittest` suite (`tests/test_*.py`).
- `docs/` — architecture paper (`docs/paper.md`), RFC (`docs/design/v2-proposal.md`), gap tracker (`docs/known-gaps.md`), walkthrough scripts, and static viewer.
- `bench.py` — empirical benchmark harness (`docs/empirical.md`).

## Running Tests

Run the full suite on both default Python 3 and Python 3.10 before pushing:

```bash
python3 -m unittest discover -s tests -q
$(uv python find 3.10) -m unittest discover -s tests -q
```

Run a single test module quickly during iteration:

```bash
python3 -m unittest tests/test_v2_0_alpha2.py -q
```

## Hard Rules — Do Not Violate

1. **Never hand-edit store ledgers or cryptographic proofs.** Do not manually edit `events/events.jsonl`, hash chains (`prev_hash`/`hash`), signed checkpoints, or anchors in any fixture or live store. Always mutate stores through `sot.py` commands.
2. **Zero external dependencies.** Core `sot_pkg/` and `sot.py` must remain Python standard library only.
3. **Python 3.10+ syntax compatibility.** CI tests Python 3.10–3.13. Do not use 3.11+ or 3.12+ syntax (e.g., `type` statements, `datetime.fromisoformat("...Z")` without replacing `Z` with `+00:00`).
4. **700-line module cap.** Keep every new or edited module under 700 lines; split new features into focused submodules instead of bloating existing files.
5. **Backward compatibility.** v1 stores and fixtures must behave identically (0 B delta on `discover` and `context-pack`) unless they opt into v2 features.
6. **Keep `docs/paper.md` as one integrated document.** Integrate new features inline into existing sections (with brief `(v2.0-alpha)` markers while experimental). Never append an addendum section at the end.
7. **Fixtures are example data only.** Never treat fixture contents as production engineering truth or hardcode domain-specific assumptions into core `sot_pkg/`.

## Key Architecture Pointers

- **v2 Design Proposal (RFC):** `docs/design/v2-proposal.md`
- **Known Gaps & Scorecard:** `docs/known-gaps.md`
- **Workflow Storyboards & Test Cases:** `docs/workflow-storyboards.md`, `docs/test-cases/workflow-cases.md`
- **Engineering Changelog:** `CHANGELOG.md`
- **Preflight before writing to a store:** `python3 sot.py may-write <subject[.field]> --role <role>`
