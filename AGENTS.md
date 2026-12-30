# AGENTS.md — Coding Agent Guide for agent-SoT

**agent-SoT** is a zero-dependency, event-sourced engineering Source of Truth for multi-agent and human workflows.

## Repo Layout

- `sot.py`, `sot_pkg/` — CLI entrypoint (`python3 sot.py <cmd> ...`) and stdlib-only core package.
- `schemas/` — canonical JSON Schemas; `fixtures/` — example stores; `tests/` — `unittest` suite.
- `docs/` — architecture paper (`paper.md`), design docs, walkthroughs, and static viewer; `bench.py` — benchmarks.

## Running Tests

```bash
python3 -m unittest discover -s tests -q
$(uv python find 3.10) -m unittest discover -s tests -q
python3 -m unittest tests/test_v2_0_alpha4.py -q   # single module
```

## Invariants

Invariants are enforced by tests and CI; follow the failure message when one is violated.

- Fixture ledgers and proofs stay intact — `tests/test_repo_invariants.py::TestRepoInvariants.test_fixture_stores_integrity`
- Stdlib-only core — `tests/test_repo_invariants.py::TestRepoInvariants.test_stdlib_only_imports`
- Python 3.10–3.13 compatibility — CI matrix in `.github/workflows/tests.yml`
- Module size (<700 lines) — `tests/test_sot.py::TestHouseSoT.test_cycle34_cli_split_reexports`
- v1 `discover`/`context-pack` output unchanged unless v2 is opted into — `tests/test_repo_invariants.py::TestRepoInvariants.test_v1_golden_outputs`

## Manual Rules

- Keep `docs/paper.md` as one integrated document: integrate new features inline into existing sections (with brief `(v2.0-alpha)` markers while experimental), never as an addendum.
- Fixtures are example data only, not production engineering truth; keep domain-specific assumptions out of core `sot_pkg/`.

## Pointers

- Preflight before writing to a store: `python3 sot.py may-write <subject[.field]> --role <role>`
- v2 RFC: `docs/design/v2-proposal.md` · Known gaps: `docs/known-gaps.md` · Changelog: `CHANGELOG.md`
