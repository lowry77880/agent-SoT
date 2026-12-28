# Agent-First Source of Truth (`agent-SoT` v1.5.0)

An event-sourced, zero-dependency **Source of Truth data architecture** and native MCP server for multi-agent engineering and operations projects (not a CAD tool).

Search and RAG are great for recall, but they break down when sources disagree or multiple agents edit shared state at once. `agent-SoT` gives agents one authoritative, append-only record where newer decisions supersede older ones, every value can carry its source, rules are machine-enforced before commit, and full history stays intact for audit.

**The data architecture itself is the product.** The bundled Brenham, TX residential build (at repo root for backward compatibility), off-grid solar microgrid (`fixtures/microgrid/`), and live UK White Rose CCS FEED testbed (on branch [`testbed/white-rose-ccs`](https://github.com/lowry77880/agent-SoT/tree/testbed/white-rose-ccs/experiments/white-rose-ccs)) are test cases used to stress-test the core design—`sot.py init` creates a clean, domain-neutral store for any field.

## Start Here

| If you want to… | Go here |
| --- | --- |
| **Try it in 60 seconds** (Python 3 stdlib only) | [Quickstart](#quickstart) — spin up a blank store or run the bundled fixtures |
| **Connect an AI agent via MCP** (stdio or HTTP/SSE) | [Minimal MCP Setup](#2-connect-an-agent-via-mcp) — 22 tools, 8 resources, 9 templates, 4 prompts |
| **See a live, unscripted 4-agent testbed** | [`testbed/white-rose-ccs` branch](https://github.com/lowry77880/agent-SoT/tree/testbed/white-rose-ccs/experiments/white-rose-ccs) — real UK CCS FEED engineering docs, 122 events, 0 collisions |
| **Explore interactively in your browser** | [Live Interactive Viewer](https://lowry77880.github.io/agent-SoT/viewer.html) — fixture switcher, event log, DAG, and contract-driven SVGs |
| **Read the technical architecture paper** | [**Current (`v1.5.0`): `docs/paper.md`**](docs/paper.md) · [`v1.0` Paper PDF (`docs/agent-sot-v1-paper.pdf`, archived through `v1.3.0`)](docs/agent-sot-v1-paper.pdf) |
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
python3 sot.py --root ./flight-sot mcp --http 127.0.0.1:8765 --token "$SOT_MCP_TOKEN" --read-only   # POST /mcp + GET /mcp/events (SSE)
python3 sot.py --root ./flight-sot sync --pull http://127.0.0.1:8765/mcp --token "$SOT_MCP_TOKEN"   # verified delta replication
```

The MCP server exposes **22 tools**, **8 resources**, **9 resource templates** (including `sot://context-pack/{subject}`), and **4 prompts**. HTTP mode uses an RWLock for parallel readers, bearer-token auth, an Origin allowlist, session TTLs, request-size caps, and race-free SSE `Last-Event-ID` replay with initial-connect auto-flush.

### 3. Explore the bundled example fixtures & run tests

Repo root holds the bundled Brenham House fixture so `sot.py` commands work immediately without `--root`; a second fixture lives in `fixtures/microgrid/`.

```bash
python3 sot.py discover --json                          # orient on the bundled fixture at repo root
python3 sot.py context-pack assembly.wall.ext.cz2a --role energy_modeler --budget 500 --json
python3 sot.py read --input-set permit-basis-v9 --role energy_modeler --purpose "load prep"
python3 sot.py view view.agent_brief --role energy_modeler
python3 sot.py validate --strict --since evt-0226       # hash chain + referential + schema checks
python3 sot.py check-stale --active-only                # calc bindings whose inputs changed
python3 sot.py --root fixtures/microgrid validate --strict
python3 -m unittest discover -s tests -q                # full stdlib test suite (85/85)
```

> **Note on `--since evt-0226`:** On the bundled Brenham House fixture, 12 early bootstrap events (`evt-0051`–`evt-0061`, `evt-0073`) predate mandatory evidence recording. `--since evt-0226` validates the full hash chain while scoping strict evidence warnings to events after that cutoff. Both `fixtures/microgrid` and fresh `sot.py init` stores pass `validate --strict` from `evt-0001`.

## Key Concepts (Architecture at a Glance)

| Concept | Plain-English Meaning |
| --- | --- |
| **Event log** | Append-only, hash-chained JSONL (`events/events.jsonl`). Every change records actor, role, rationale, and evidence. Nothing is overwritten. |
| **Entities & field provenance** | Versioned records whose fields can carry per-value provenance (`sourced`, `assumed`, `conflicted`, `derived`) with canonical citations (`{document, page?, table?, ref?}`) and opt-in overwrite guards. |
| **Layered requirements & floors** | Constraints organized by authority tier (e.g. `regulatory` → `policy` → `owner` → `delivery`). Floor layers are machine-enforced against target entity fields during `propose`, `simulate`, and `validate`, with monotonic-repair semantics so partial fixes aren't deadlocked. |
| **Named input sets** | Immutable snapshots of pinned entity versions (supporting `extends`) that make external calculations reproducible. Reads, queries, and `simulate` default to `@head`. |
| **Calc bindings** | Metadata linking an external calculator, input set, input hash, run state, and status (`Preliminary` → `Calculated` → `Verified`), with automatic staleness detection. |
| **Context packs & delta** | Token-budgeted neighborhood briefs (`context-pack`) that preserve provenance tags and report `truncated_fields[]`, plus compact attributed `delta` feeds showing who changed what and why. |
| **Views & domain plugins** | On-demand Markdown/JSON renderings (`views/`, `projections/`) and optional `domain_plugins/` that add domain kinds, renderers, and role presets without touching core code. |

See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the full design, [`docs/paper.md`](docs/paper.md) for the illustrated technical paper (current through `v1.5.0`), [`CONTRIBUTING.md`](CONTRIBUTING.md) for contributor guidelines, and [`IMPROVEMENT_LOG.md`](IMPROVEMENT_LOG.md) for the 37-cycle build log.

## Evolution & Empirical Verification (`v1.0.0` → `v1.5.0`)

The architecture evolves strictly through empirical multi-agent testing rather than speculation:

- **Latest Releases:** [`v1.5.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.5.0) · [`v1.4.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.4.0) · [`v1.3.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.3.0) · [`v1.2.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.2.0) · [`v1.1.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.1.0) · [`v1.0.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.0.0) (see [`CHANGELOG.md`](CHANGELOG.md) for full details)

### Live UK White Rose CCS FEED Testbed (`v1.4.0` & `v1.5.0`)

On branch [`testbed/white-rose-ccs`](https://github.com/lowry77880/agent-SoT/tree/testbed/white-rose-ccs/experiments/white-rose-ccs), four engineering roles (`process_capture`, `pipeline_transport`, `offshore_storage`, `hse_controls`) work against real, contradictory public FEED documents (e.g., 60 km vs. 68 km trunk pipeline, 235 barg offshore pressure cascade):

- **Cycle 1 → `v1.4.0`:** Exposed multi-entity floor-requirement write deadlock, missing per-field provenance, silent provenance stripping in `context-pack`, and a 63.5 KB default `schema` dump. Fixed with delta-violation / monotonic-repair semantics, first-class `field_provenance` + opt-in overwrite guards, provenance-preserving `context-pack`, richer cross-entity predicates (`all_equal`, `eq_ref`, `exists`, `non_empty`), and a 97.4% smaller default `schema` (1,650 B).
- **Cycle 2 → `v1.5.0`:** Four concurrent agents wrote 56 events in ~4.5 minutes with 0 collisions and logged 10 real friction items. Fixed with canonical `field_provenance` schemas (`sources[]` / `competing[]`), compact attributed `delta` (-65.3% bytes on Cycle 2: 90,358 B → 31,349 B), incremental `require_field_provenance: "on_write"` + structural exemptions (0 legacy errors on Cycle 2), `propose --unset`, upgraded `view assumptions` / `context-pack`, `issues` / `leases` commands, and `upgrade-schemas`.

### Synthetic Multi-Agent Stress Tests: Phases 1–3 (`v1.1.0`–`v1.3.0`)

- **Phase 1 → `v1.1.0` (Live 3-Agent Concurrency, `cloud-migration`, zero source-code peeking):** Exposed 7 `v1.0.0` contract/security bugs (lease-squatting RBAC bypass, requirement predicates not checking target entity fields, manifest key mismatch, read-only `simulate` blocked, `@head` hidden by `baseline-v1`, hardcoded kinds, store-wide lease leaks). All 7 fixed and re-verified live.
- **Phase 2 → `v1.2.0` (10-Process HTTP/SSE Concurrency Storm, 188 ops):** 100% invariant pass rate (0 server errors, 0 RBAC bypasses, 0 floor-predicate leaks). Replacing the global lock with an RWLock + thread-local stdio capture + SSE initial-connect auto-flush eliminated pre-connect SSE gaps and cut p99 latency across every op:

| Operation (10-Agent Phase 2 Storm) | `v1.1.0` p99 (ms) | `v1.2.0` p99 (ms) | p99 Speedup |
| --- | ---: | ---: | ---: |
| `lease` | 1,189.1 | 71.7 | **16.6×** |
| `context-pack` (`budget=500`) | 353.6 | 81.7 | **4.3×** |
| `read` / `query` / `delta` | 1,061.9 | 282.6 | **3.8×** |
| `rbac_probe` (rejected) | 1,213.0 | 355.2 | **3.4×** |
| `write` (`propose`) | 1,078.6 | 431.4 | **2.5×** |
| `simulate` (`commit=false`) | 288.5 | 175.5 | **1.6×** *(p50 50.7 → 25.6 ms, **2.0×**)* |

- **Phase 3 → `v1.3.0` (1,050–1,500 Event Scale, Archive Rotation & Federation):** Verified tamper-proof bundles (3/3 tamper vectors rejected, 14.4× compression), 110/110 gapless SSE catch-up across `checkpoint --rotate`, O(delta) copy-on-write state overlays, and conservative disjoint-entity `sync --rebase`:

| Operation at 1,050+ Events | `v1.2.0` p50 / p99 (ms) | `v1.3.0` p50 / p99 (ms) | Speedup (p50 / p99) |
| --- | ---: | ---: | ---: |
| `simulate` (in-process) | 80.6 / 161.9 | **16.0 / 17.9** | **5.04× / 9.02×** |
| `delta` (50 ev, in-process) | 18.1 / 27.0 | **4.8 / 7.9** | **3.77× / 3.41×** |
| `context-pack` (budget=500, in-process) | 18.7 / 19.0 | **5.4 / 7.9** | **3.43× / 2.42×** |
| `read` / `query` (in-process) | 22.9 / 29.2 | **8.7 / 11.2** | **2.63× / 2.62×** |
| `propose` (in-process) | 120.7 / 154.6 | **49.1 / 67.9** | **2.46× / 2.28×** |
| 6-client HTTP `propose` (1,086+ ev) | 186.3 / 965.4 | **73.5 / 667.0** | **2.54× / 1.45×** |
| 6-client HTTP `simulate` (1,086+ ev) | 186.7 / 273.3 | **83.3 / 223.6** | **2.24× / 1.22×** |
| 6-client HTTP throughput (`72/72` ops, `0` err) | 24.88 ops/s | **48.49 ops/s** | **1.95×** |

## Roadmap

1. **Live multi-agent testbeds (Cycles 1–2 done → `v1.4.0` & `v1.5.0`):** Cycle 3 will turn on `on_write` provenance guards and drop a brand-new cold-start agent into the White Rose store to test handoff purely from stored state.
2. **Cross-store composition:** Linked stores (e.g., site constraints → design → schedule/budget) with verifiable cross-store references and pinned read-only dependencies.
3. **Effortless cold-start adoption:** Keep `sot.py init` and MCP onboarding frictionless so outside builders can run `agent-SoT` on their own projects and surface new architectural gaps.

## Reproducible Benchmarks (`python3 bench.py`)

Run `python3 bench.py` from repo root to reproduce baseline numbers locally:

- Cold-start onboarding: **8,919 B** (~2,230 tokens) for `discover` + `manifest.json` + `views/index.json`; default `schema` is **1,650 B** (22 tools)
- 5 standard role queries in **8 contract ops** (1.6 per query on average)
- Full 9-calc recompute: **~550–580 ms** in parallel vs ~655–748 ms sequential
- Context pack: ~1,798 tokens in 1 op vs ~5,214 tokens across 5 ops (incremental pack since head: ~165 tokens)
- HTTP MCP: **~44 ms** median per op; remote delta sync push ~104 ms / pull ~99 ms
- **85/85** unit tests pass (`53` v1.0 baseline + `8` v1.1 + `5` v1.2 + `5` v1.3 + `7` v1.4 + `7` v1.5). `validate --strict` passes on the house fixture (`--since evt-0226`), `fixtures/microgrid`, and fresh `sot.py init` stores.

## License

[MIT License](LICENSE) · Copyright © 2026 Tim Lowry
