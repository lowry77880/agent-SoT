# Contributing to agent-SoT

Thanks for your interest in **agent-SoT** — a zero-dependency, domain-neutral **Source of Truth data architecture** and MCP server designed for autonomous multi-agent workflows (not a CAD tool).

## Design Principles

1. **Zero third-party dependencies.** Everything in `sot.py`, `sot_pkg/`, and `calcs/` must run on the Python 3 standard library alone. No `pip install` required.
2. **Keep modules lean.** Modules under `sot_pkg/` are kept under 700 lines each with clear single responsibilities.
3. **Single source of truth for discovery and validation.** Whatever `discover` and `schema --json` advertise (roles, requirement layers, permissions, tools) must be enforced by the exact same live code path during `propose`, `simulate`, and `validate`.
4. **Domain-neutral core.** Core code in `sot_pkg/` must remain free of domain-specific terminology (residential, aerospace, microgrid, etc.). Domain-specific kinds, renderers, and role presets belong in `domain_plugins/` or a store's `manifest.json`.
5. **Fail closed on safety & integrity.** Unknown custom roles default to read-only (`observer`), fork/hash mismatches fail closed, and unauthenticated or disallowed-Origin HTTP MCP requests are rejected.

## Local Verification

Before opening a pull request, run the full verification suite from the repository root:

```bash
# 1. Unit & regression test suite (85 tests)
python3 -m unittest discover -s tests -q

# 2. Strict validation on the bundled Brenham house store
python3 sot.py validate --strict --since evt-0226

# 3. Strict validation on the off-grid solar microgrid fixture
python3 sot.py --root fixtures/microgrid validate --strict

# 4. Stale-calc check on active input sets
python3 sot.py check-stale --active-only
```

When changing schema, CLI, or MCP behavior, also verify domain neutrality on a fresh `sot.py init` store in an isolated temporary directory and add a regression test under `tests/` (e.g., `tests/test_sot.py` or the relevant `tests/test_v1_*.py` module).

## Reporting Bugs & Submitting PRs

- **Bug reports / edge cases:** Include the exact CLI or MCP command, store state (or minimal `sot.py init` repro), expected behavior, and actual output/exit code.
- **Pull requests:** Keep changes focused, include regression tests for bug fixes, and note any impact on onboarding byte budget or `bench.py` benchmarks.
