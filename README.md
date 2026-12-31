# agent-SoT

**A zero-dependency Source of Truth data architecture for multi-agent hard-science and physical engineering projects.**
One authoritative, append-only record that agents can safely share, even when sources conflict.

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![Version](https://img.shields.io/github/v/release/lowry77880/agent-SoT)](https://github.com/lowry77880/agent-SoT/releases)
[![Tests](https://github.com/lowry77880/agent-SoT/actions/workflows/tests.yml/badge.svg)](https://github.com/lowry77880/agent-SoT/actions/workflows/tests.yml)

> **New here? Start with the 5-minute human guide:** [Live Interactive Viewer](https://lowry77880.github.io/agent-SoT/viewer.html) — plain-English explainer, interactive "Life of a change" step-through, real moments, and live example stores

Search is effective for finding information in source documents. For project data that changes over time and is edited by multiple agents at once, `agent-SoT` gives agents one authoritative, append-only record where newer decisions supersede older ones, every field can carry its source and provenance, rules are machine-enforced before commit, and full history stays intact for audit.

**What this is not:** `agent-SoT` is a **data architecture** for physical engineering—not a CAD tool and not a house-design project. The remaining bundled fixtures support automated tests and demonstrations. `sot.py init` creates a clean, domain-neutral store for any field.

Scenario-level test material and detailed evaluation reports are kept in a separate development repository.

## Start Here

| If you want to… | Go here |
| --- | --- |
| **Read the v3 architecture** | [`docs/v3/spec.md`](docs/v3/spec.md) — invariants, data model, and touchpoints · [capabilities](docs/v3/README.md) |
| **Try it in 60 seconds** (Python 3 stdlib only) | [Quickstart](#quickstart) — spin up a blank store or inspect the bundled example fixtures |
| **Connect an AI agent via MCP** (stdio or HTTP/SSE) | [Minimal MCP Setup](#2-connect-an-agent-via-mcp) — `--mcp-profile full` (35 tools, default in alpha) or `--mcp-profile lean` (10 core verbs, 87% smaller schema; recommended) — `v2.0.0-beta.1` adds clean-room governance (rejected alternatives, enforced hold items, token-bound human/agent principals, dual-party interfaces, subsystem maturity) and read-path upgrades (inline `status_flags`, per-page `artifact-coverage`, aliases, caveats, `$context_values`, workspace checkpoints, and payload-hash `tx_id` idempotency) |
| **Understand the architecture in 5 minutes** | [Live Interactive Viewer](https://lowry77880.github.io/agent-SoT/viewer.html) — plain-English human guide, interactive 8-step walkthrough, glossary, and live example stores |
| **Step through the evolution** | [Interactive Evolution Page](https://lowry77880.github.io/agent-SoT/viewer.html#page=evolution&step=1) — 26 milestones from Cycle 1 to `v1.8.0` with original episode slides and release cards |
| **Read the technical architecture paper** | [**Current (`v2.0.0-beta.1`): `docs/paper.md`**](docs/paper.md) · [`v1.0` Paper PDF (`docs/agent-sot-v1-paper.pdf`, archived)](docs/agent-sot-v1-paper.pdf) |
| **Review SOC 2 controls mapping** | [`docs/soc2-mapping.md`](docs/soc2-mapping.md) — Trust Services Criteria mapping (agent-SoT vs host responsibilities & gaps) |
| **See known gaps & roadmap** | [`docs/known-gaps.md`](docs/known-gaps.md) — 85 real-world engineering edge cases (40 handled / 21 partial / 24 gap as of v2.0.0-alpha.4) and the v2 roadmap |
| **Read the v2 design proposal (RFC)** | [`docs/design/v2-proposal.md`](docs/design/v2-proposal.md) — quantities, coexisting stages, bi-temporal facts, project books, phase-gate handovers & derived observations (open for comment) |
| **Watch the 21-episode build series** | [Episode Index (`docs/episodes/README.md`)](docs/episodes/README.md) — 21 narrated HD clips hosted on GitHub Releases |

---

## What It Can Do

- Keep one append-only, hash-chained record of physical engineering data, with provenance and full history.
- Enforce requirements, permissions, holds, baselines, and human approval gates before writing.
- Track calculations and their inputs, and flag downstream data when inputs change.
- Provide access through a command-line interface and MCP, and generate views from stored data.
- See the [v3 capabilities](docs/v3/README.md) for the v3 scope and planned capabilities.

## Core Principles

- **Zero dependencies.** Python 3.10+ standard library only. Nothing to install with `pip`.
- **One primary record.** `events/events.jsonl` is an append-only, hash-chained log. Everything in `entities/`, `input-sets/`, `bindings/`, `views/`, and `projections/` is derived from it and can be regenerated with `sot.py materialize`.
- **Built for stateless, token-metered agents.** Cold-start discovery (`discover --json`), a compact self-describing contract (`schema`, <2 KB), per-field provenance (`sourced` / `assumed` / `conflicted` / `derived`), role-based access control, advisory leases, machine-enforced requirement predicates, pre-commit counterfactual simulation (`simulate`), and token-budgeted `context-pack` reads—over CLI or native MCP (stdio or HTTP + SSE).
- **Deterministic calculations stay outside.** Calculators live in `calcs/` (or any external tool). The store records each binding: the named input set it ran on, engine version, input hash, result, status, and staleness.

## Quickstart

### 1. Initialize a clean, domain-neutral store

```bash
git clone https://github.com/lowry77880/agent-SoT.git && cd agent-SoT   # Python 3.10+, stdlib only
python3 sot.py init ./flight-sot --domain aerospace --title "Flight Systems SoT"
S="python3 sot.py --root ./flight-sot"
$S discover --json                                      # orient: head, input sets, entities, bindings, roles
$S schema                                               # compact contract summary (<2 KB; pass --op <name>, --event <t>, or --full)
$S propose --type entity.created --subject system.avionics --role admin --kind system \
   --title "Avionics bus" --rationale "Initial ICD" --evidence note:icd-1 --data '{"voltage_v": 28}'
$S simulate --patch '{"role":"contributor","rationale":"mass update","evidence":[{"kind":"document","ref":"mass-budget"}],
                      "revisions":[{"subject":"system.avionics","data":{"mass_kg":4.5}}]}' --commit
$S validate --strict
```

A fresh store starts with generic roles (`admin`, `contributor`, `reviewer`, `observer`) and generic requirement layers (`regulatory`, `policy`, `owner`, `delivery`). Edit `roles`, `requirement_layers`, `entity_kinds`, and `role_permissions` in `manifest.json` at any time—validation, `schema`, and `simulate` read them live. An undeclared custom role defaults to read-only (`observer`).

### 2. Connect an agent via MCP

```bash
python3 sot.py --root ./flight-sot mcp                                              # stdio JSON-RPC 2.0
python3 sot.py --root ./flight-sot mcp --http 127.0.0.1:8765 --token "$SOT_MCP_TOKEN" --read-only   # POST /mcp + GET /mcp/events
# HTTP auth uses Authorization: Bearer (never ?token=); EventSource clients mint a 60s single-use ticket via POST /mcp/events/ticket
SOT_SIGNING_KEY="$KEY" python3 sot.py --root ./flight-sot anchor export --out ../flight-anchor.json && \
SOT_SIGNING_KEY="$KEY" python3 sot.py --root ./flight-sot verify --anchor ../flight-anchor.json (SSE)
python3 sot.py --root ./flight-sot sync --pull http://127.0.0.1:8765/mcp --token "$SOT_MCP_TOKEN"   # verified delta replication
```

The MCP server exposes **35 tools** in the `full` profile (the default in alpha) or **10 tools** in the `lean` profile, plus **8 resources**, **9 resource templates** (including `sot://context-pack/{subject}`), and **4 prompts**. HTTP mode uses an RWLock for parallel readers, bearer-token auth, an Origin allowlist, session TTLs, request-size caps, and race-free SSE `Last-Event-ID` replay with initial-connect auto-flush.

### 3. Explore the bundled example fixtures & run tests

See the [v3 runbook](docs/v3/slice1-runbook.md) for a walkthrough using small synthetic samples.

Example fixtures live under `fixtures/` (`fixtures/brenham-house/` and `fixtures/microgrid/`). For backward compatibility, bare `python3 sot.py <cmd>` defaults to `fixtures/brenham-house/`; pass `--root` (or `--store`) or set `SOT_ROOT` to target any store.

```bash
python3 sot.py discover --json                          # defaults to fixtures/brenham-house/
python3 sot.py context-pack assembly.wall.ext.cz2a --role energy_modeler --budget 500 --json
python3 sot.py read --input-set permit-basis-v9 --role energy_modeler --purpose "load prep"
python3 sot.py view view.agent_brief --role energy_modeler
python3 sot.py validate --strict --since evt-0226       # hash chain + referential + schema checks
python3 sot.py check-stale --active-only                # calc bindings whose inputs changed
python3 sot.py --root fixtures/microgrid validate --strict
python3 -m unittest discover -s tests -q                # full stdlib test suite (243/243)
```

> **Note on `--since evt-0226`:** On `fixtures/brenham-house/`, 12 early bootstrap events (`evt-0051`–`evt-0061`, `evt-0073`) predate mandatory evidence recording. `--since evt-0226` validates the full hash chain while scoping strict evidence warnings to events after that cutoff. Both `fixtures/microgrid/` and fresh `sot.py init` stores pass `validate --strict` from `evt-0001`.

## Key Concepts (Architecture at a Glance)

| Concept | Plain-English Meaning |
| --- | --- |
| **Event log** | Append-only, hash-chained JSONL (`events/events.jsonl`). Every change records actor, role, rationale, and evidence. Nothing is overwritten. |
| **Entities & field provenance** | Versioned records whose fields can carry per-value provenance (`sourced`, `assumed`, `conflicted`, `derived`) with canonical citations (`{document, page?, table?, ref?}`) and opt-in overwrite guards. |
| **Layered requirements & floors** | Constraints organized by authority tier (e.g. `regulatory` → `policy` → `owner` → `delivery`). Floor layers are machine-enforced against target entity fields during `propose`, `simulate`, and `validate`, with monotonic-repair semantics so partial fixes aren't deadlocked. |
| **Named input sets** | Immutable snapshots of pinned entity versions (supporting `extends`) that make external calculations reproducible. Reads, queries, and `simulate` default to `@head`. |
| **Calc bindings** | Metadata linking an external calculator, input set, input hash, run state, and status (`Preliminary` → `Calculated` → `Verified`), with automatic staleness detection. |
| **Context packs & delta** | Token-budgeted neighborhood briefs (`context-pack`) that preserve provenance tags and report `truncated_fields[]`, plus compact attributed `delta` feeds showing who changed what and why. |
| **Views & domain plugins** | On-demand Markdown/JSON renderings (`views/`, `projections/`) and optional store-local `domain_plugins/` that add domain kinds, renderers, and role presets without touching core code. |

See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the full design, [`docs/paper.md`](docs/paper.md) for the illustrated technical paper (current through `v2.0.0-alpha.4`), [`CONTRIBUTING.md`](CONTRIBUTING.md) for contributor guidelines, and [`IMPROVEMENT_LOG.md`](IMPROVEMENT_LOG.md) for the detailed 37-cycle engineering log.

### Lifecycle Stages, Bi-Temporal Facts & Preflight (`v2.0-alpha.2`)

Fields can now hold coexisting lifecycle stages (`design`, `specified`, `purchased`, `as_built`, configurable in `manifest.json`) with per-stage provenance, governed `set-governing` switches, stage-targeted requirement/calc checks, and automatic `stage_divergence` review items. Events support optional valid-time `effective_at`/`effective_until` alongside recorded `timestamp`, enabling `--as-of` (recorded replay), `--effective-at` (valid-time slice), late-arriving backdated facts without history rewrites, and S2 instrument calibration windows with retroactive `record-drift` suspect flagging. Agents can check write permissions before writing via `may-write` (CLI + MCP); the final write rechecks holds and seals, which only a reviewer can place or release in a separate write. Try the walkthrough: `bash docs/lifecycle-walkthrough.sh` (`fixtures/lifecycle-demo/`). Coding agents working on this repo should start with [`AGENTS.md`](AGENTS.md).

### Typed Quantities (`v2.0-alpha.1`)

Numeric fields can store compact quantity objects (`{"v": 235, "unit": "barg", "tol": {"abs": 5}, "case": "max"}`) with optional measurement uncertainty (`unc`) kept distinct from engineering tolerance (`tol`). Values are stored as written and normalized to SI on read/validate against a built-in, governed unit table (`define-unit`). Dimension-typed `field_schemas` reject wrong-dimension writes pre-commit; absolute vs delta temperatures (`10 °C = 50 °F`, `10 K rise = 18 °F rise`) and gauge vs absolute pressures (`barg`/`bara` requiring `atm_ref`) are enforced across requirement checks and typed calculator contracts. Legacy bare numbers remain readable and upgrade via `migrate-units` (`origin: "inferred"`). Try the domain-neutral demo: `bash docs/quantities-walkthrough.sh` (`fixtures/quantities-demo/`).

## Verification & Benchmarks

The architecture has been tested with concurrent multi-agent workloads and multi-process concurrency tests. Comparisons of using the store versus raw source documents did not establish an overall accuracy or reading-cost advantage; that result informed the design of the store as a governed record linked to its sources.

`python3 bench.py` runs local performance and context-size benchmarks. See [`CHANGELOG.md`](CHANGELOG.md) for release notes.

See the [v3 evaluation summary](docs/v3/evaluation-summary.md) for the blind revision-test results.

## Break the Governance Challenge

The agents built `agent-SoT` to enforce engineering governance rules *inside the store itself*, rather than hoping an AI agent follows prompt instructions. Because internal tests run by the same model family can miss blind spots, we published a runnable red-team harness so outside engineers can try to break the store directly:

```bash
python3 challenge/run.py
```

It sets up a fresh isolated store with seven enforced invariants (open holds, dual-party interface approvals and non-reuse, human-only safety-critical records, conflict preservation / anti-flattening, Verified interface sign-offs, SHA-256 hash chain integrity, and mid-run credential revocation) and a `--check` verifier. See [`challenge/README.md`](challenge/README.md) for the full list of invariants and [`.github/ISSUE_TEMPLATE/governance-bypass.md`](.github/ISSUE_TEMPLATE/governance-bypass.md) to report any bypass.

## Roadmap

Planned v3 capabilities, including connectivity, lifecycle tracking, and external-system adapters, are listed in the [v3 overview](docs/v3/README.md) and specified in the [v3 architecture](docs/v3/spec.md).

## How to Get Help

- **Questions, ideas, or architecture feedback:** Start a thread in [GitHub Discussions](https://github.com/lowry77880/agent-SoT/discussions).
- **Bugs or feature requests:** Open a [GitHub Issue](https://github.com/lowry77880/agent-SoT/issues).
- **Security reports:** See [`SECURITY.md`](SECURITY.md).

## License

[MIT License](LICENSE) · Copyright © 2026 Tim Lowry
