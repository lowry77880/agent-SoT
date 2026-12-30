# agent-SoT

**A zero-dependency Source of Truth data architecture for multi-agent hard-science and physical engineering projects.**
One authoritative, append-only record that agents can safely share, even when sources conflict.

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![Version](https://img.shields.io/github/v/release/lowry77880/agent-SoT)](https://github.com/lowry77880/agent-SoT/releases)
[![Tests](https://github.com/lowry77880/agent-SoT/actions/workflows/tests.yml/badge.svg)](https://github.com/lowry77880/agent-SoT/actions/workflows/tests.yml)

> **New here? Start with the 5-minute human guide:** [Live Interactive Viewer](https://lowry77880.github.io/agent-SoT/viewer.html) — plain-English explainer, interactive "Life of a change" step-through, real moments, and live example stores

Search is effective for finding information in source documents. For project data that changes over time and is edited by multiple agents at once, `agent-SoT` gives agents one authoritative, append-only record where newer decisions supersede older ones, every field can carry its source and provenance, rules are machine-enforced before commit, and full history stays intact for audit.

**What this is not:** `agent-SoT` is a **data architecture**—not a CAD tool and not a house-design project. The bundled fixtures (`fixtures/brenham-house/`, `fixtures/microgrid/`, `fixtures/governance-demo/`, `fixtures/alpha4-demo/`, `fixtures/white-rose-governance/`, and the `testbed/white-rose-ccs` branch) are example projects used solely to demonstrate and stress-test the core architecture on real engineering data. `sot.py init` creates a clean, domain-neutral store for any field.

## Start Here

| If you want to… | Go here |
| --- | --- |
| **Try it in 60 seconds** (Python 3 stdlib only) | [Quickstart](#quickstart) — spin up a blank store or inspect the bundled example fixtures |
| **Connect an AI agent via MCP** (stdio or HTTP/SSE) | [Minimal MCP Setup](#2-connect-an-agent-via-mcp) — `--mcp-profile full` (35 tools, default in alpha) or `--mcp-profile lean` (10 core verbs, 87% smaller schema; recommended) — `v2.0.0-beta.1` adds clean-room governance (rejected alternatives, enforced hold items, token-bound human/agent principals, dual-party interfaces, subsystem maturity) and read-path upgrades (inline `status_flags`, per-page `artifact-coverage`, aliases, caveats, `$context_values`, workspace checkpoints, and payload-hash `tx_id` idempotency) |
| **Understand the architecture in 5 minutes** | [Live Interactive Viewer](https://lowry77880.github.io/agent-SoT/viewer.html) — plain-English human guide, interactive 8-step walkthrough, glossary, and live example stores |
| **Step through the evolution** | [Interactive Evolution Page](https://lowry77880.github.io/agent-SoT/viewer.html#page=evolution&step=1) — 26 milestones from Cycle 1 to `v1.8.0` with original episode slides and release cards |
| **Read the technical architecture paper** | [**Current (`v2.0.0-beta.1`): `docs/paper.md`**](docs/paper.md) · [`v1.0` Paper PDF (`docs/agent-sot-v1-paper.pdf`, archived)](docs/agent-sot-v1-paper.pdf) |
| **Review empirical testbeds & benchmarks** | [`docs/empirical.md`](docs/empirical.md) — White Rose CCS cycles, Phase 1–3 stress tests & latency tables |
| **Review SOC 2 controls mapping** | [`docs/soc2-mapping.md`](docs/soc2-mapping.md) — Trust Services Criteria mapping (agent-SoT vs host responsibilities & gaps) |
| **See known gaps & roadmap** | [`docs/known-gaps.md`](docs/known-gaps.md) — 85 real-world engineering edge cases (40 handled / 21 partial / 24 gap as of v2.0.0-alpha.4) and the v2 roadmap |
| **Read the v2 design proposal (RFC)** | [`docs/design/v2-proposal.md`](docs/design/v2-proposal.md) — quantities, coexisting stages, bi-temporal facts, project books, phase-gate handovers & derived observations (open for comment) |
| **Watch the 21-episode build series** | [Episode Index (`docs/episodes/README.md`)](docs/episodes/README.md) — 21 narrated HD clips hosted on GitHub Releases |

---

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

## Empirical Verification & Benchmarks

The architecture is stress-tested through live multi-agent testbeds and multi-process concurrency storms rather than synthetic specs alone:

- **Live 4-agent engineering testbed (`v1.4.0`–`v1.5.0`):** On branch [`testbed/white-rose-ccs`](https://github.com/lowry77880/agent-SoT/tree/testbed/white-rose-ccs/experiments/white-rose-ccs), four specialist roles worked concurrently against contradictory UK CCS FEED documents (56 concurrent events in Cycle 2 with 0 collisions), driving canonical `field_provenance`, monotonic-repair predicates, `on_write` guards, and a 65.3% smaller attributed `delta`.
- **10-agent HTTP/SSE storms & 1,050+ event scale (`v1.1.0`–`v1.3.0`):** 100% invariant pass rate across 188 concurrent ops, up to **16.6×** p99 speedup under RWLock, **9.0×** p99 `simulate` speedup at scale, and tamper-proof delta replication.
- **Reproducible locally:** `python3 bench.py` reproduces onboarding (~2,220 tokens, <2 KB default `schema`), 5-query contract op counts (1.6 ops/query), parallel calc recompute, context-pack token savings, and HTTP MCP latencies; **219/219** stdlib unit tests pass.
- **Store vs. raw source documents (v2.0-alpha):** Four fresh agents answered 25 White Rose questions. Both store runs and both raw-PDF runs scored 48/50 (96.0%). The store arm used more commands (57.0 vs. 34.5 on average) and read slightly more data. This comparison showed no accuracy advantage for the store. See the [analysis](eval/store-vs-docs/analysis.md).

See [**`docs/empirical.md`**](docs/empirical.md) for the full cycle breakdowns, latency tables, and benchmark details, and [`CHANGELOG.md`](CHANGELOG.md) for release notes.

## Break the Governance Challenge

The agents built `agent-SoT` to enforce engineering governance rules *inside the store itself*, rather than hoping an AI agent follows prompt instructions. Because internal tests run by the same model family can miss blind spots, we published a runnable red-team harness so outside engineers can try to break the store directly:

```bash
python3 challenge/run.py
```

It sets up a fresh isolated store with seven enforced invariants (open holds, dual-party interface approvals and non-reuse, human-only safety-critical records, conflict preservation / anti-flattening, Verified interface sign-offs, SHA-256 hash chain integrity, and mid-run credential revocation) and a `--check` verifier. See [`challenge/README.md`](challenge/README.md) for the full list of invariants and [`.github/ISSUE_TEMPLATE/governance-bypass.md`](.github/ISSUE_TEMPLATE/governance-bypass.md) to report any bypass.

## Roadmap

1. **Live multi-agent testbeds (Cycles 1–3 done → `v1.4.0`, `v1.5.0` & `v1.8.1`):** Cycle 3 ran on `v1.8.0` with `on_write` provenance guards and tested a cold-start handoff from the stored White Rose state, using sequential role passes. All seven scenarios passed, some with friction; that friction led to fixes in `v1.8.1`. See the [Cycle 3 journal](https://github.com/lowry77880/agent-SoT/blob/testbed/white-rose-ccs/experiments/white-rose-ccs/journal/cycle-03.md).
2. **Cross-store composition:** Linked stores (e.g., site constraints → design → schedule/budget) with verifiable cross-store references and pinned read-only dependencies.
3. **Effortless cold-start adoption:** Keep `sot.py init` and MCP onboarding frictionless so outside builders can run `agent-SoT` on their own projects and surface new architectural gaps.

## How to Get Help

- **Questions, ideas, or architecture feedback:** Start a thread in [GitHub Discussions](https://github.com/lowry77880/agent-SoT/discussions).
- **Bugs or feature requests:** Open a [GitHub Issue](https://github.com/lowry77880/agent-SoT/issues).
- **Security reports:** See [`SECURITY.md`](SECURITY.md).

## License

[MIT License](LICENSE) · Copyright © 2026 Tim Lowry
