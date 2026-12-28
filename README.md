# Agent-First Source of Truth (`agent-SoT` v1.5.0)

An event-sourced, agent-optimized **Source of Truth data architecture** and native MCP server for multi-agent engineering and operations projects (not a CAD tool). It ships with bundled example fixtures (a Brenham, TX residential build and an off-grid solar microgrid), and `sot.py init` creates a clean, domain-neutral store for any field.

## Goal & Architecture Roadmap

**The Source of Truth data architecture itself is the product.** The Brenham House, Solar Microgrid, Cloud Migration, and Campus Grid stores are test fixtures and adversarial harnesses used to stress-test the core design—not end products. The architecture evolves strictly through empirical multi-agent testing (Phases 1–3 drove `v1.1.0`–`v1.3.0`; Cycle 1 of the live UK White Rose CCS FEED testbed drove `v1.4.0`).

### What's New in `v1.5.0` (White Rose CCS Cycle 2 Pivot)
- **Canonical `field_provenance` schema & normalization (F-10):** Standardized `sources[]` (`{document, page?, table?, ref?}`) and `competing[]` (`{value, source}`) across CLI, MCP, and `schemas/`, normalizing legacy strings with warnings.
- **Compact, attributed `delta` (F-11):** Adds `last_event_id`, `role`, `actor`, `rationale`, `changed_fields` (old→new), and `provenance_kinds` only by default (`--full-provenance` opt-in) — cutting Cycle 2 `delta --since evt-0066` by 65.3% (90,358 B → 31,349 B).
- **Incremental `require_field_provenance: "on_write"` + exemptions (F-15):** Enforces provenance on new/changed writes while reporting legacy gaps as warnings in `validate`, with `provenance_exempt_keys` / `provenance_exempt_kinds` and sensible structural defaults.
- **Upgraded `view assumptions` & `context-pack` (F-13–F-14):** `view assumptions` defaults to `default_input_set`, supports `-s @head`, and aggregates field-level `assumed`/`conflicted` entries; `context-pack` removes the silent 12-key cap and guarantees `truncated_fields[]`.
- **`propose --unset` & CLI polish (F-12, F-16–F-19):** Key deletion with orphaned provenance cleanup, `--role` on `validate`/`schema`, `issues` and `leases` commands, `issue` evidence kind, provenance-only `entity.revised`, and `upgrade-schemas`. See [`CHANGELOG.md`](CHANGELOG.md).

### Earlier: `v1.4.0` (White Rose CCS Cycle 1 Pivot)
- **Delta-violation / monotonic-repair semantics (F-01):** Fixes the multi-entity floor-requirement deadlock so unrelated writes and partial repairs succeed while `validate --strict` still reports remaining violations, plus co-signed per-revision `role`/`actor` batches in `simulate`.
- **First-class `field_provenance` & opt-in manifest guards (F-02):** Native per-field `sourced`/`assumed`/`conflicted`/`derived` metadata with `require_field_provenance: true` and `protect_sourced_fields: "require_decision_ref"` enforced in `propose`, `simulate`, and `validate`, surfaced in `read`, `query`, `delta`, and MCP.
- **Provenance-preserving `context-pack` (F-03):** Retains compact inline `provenance_tags` (`[assumed]`, `[conflicted]`, `[sourced]`) under every token budget and emits explicit `truncated_fields[]` whenever subject fields are cut.
- **Richer requirement predicates (F-04):** Cross-entity `all_equal` and `eq_ref`, wildcard `target_kind` targeting, and `exists` / `non_empty` operators.
- **97.4% smaller default `schema` output & CLI polish (F-05–F-09):** Default `sot.py schema` is now a compact summary under 2 KB (1,650 B vs. 63.5 KB; full dump behind `--full`), uniform `--json` across commands, `--evidence kind:ref` help + JSON support, and `issue.raised` payload aliases. See [`CHANGELOG.md`](CHANGELOG.md).

Next up on the architecture roadmap:
1. **Live, unscripted multi-agent engineering testbed (Cycles 1–2 complete → `v1.4.0` & `v1.5.0`):** Cycle 2 ran 4 concurrent agents on `v1.4.0` (56 events, 0 collisions) and drove `v1.5.0`; Cycle 3 / new domains next.
2. **Cross-store composition:** Support linked stores (e.g., site constraints → design → schedule/budget) with verifiable cross-store references and pinned read-only dependencies.
3. **Effortless cold-start adoption:** Keep `sot.py init` and MCP onboarding frictionless so outside builders can run `agent-SoT` on their own projects and surface new architectural gaps.

### Explore v1.5.0

- **Latest Releases:** [`v1.5.0` (canonical provenance, compact delta & `on_write` guards)](https://github.com/lowry77880/agent-SoT/releases/tag/v1.5.0) · [`v1.4.0` (field provenance & monotonic repair)](https://github.com/lowry77880/agent-SoT/releases/tag/v1.4.0) · [`v1.3.0` (O(delta) scale & disjoint `sync --rebase`)](https://github.com/lowry77880/agent-SoT/releases/tag/v1.3.0) · [`v1.2.0` (RWLock concurrency & SSE auto-flush)](https://github.com/lowry77880/agent-SoT/releases/tag/v1.2.0) · [`v1.1.0` (entity predicates & RBAC)](https://github.com/lowry77880/agent-SoT/releases/tag/v1.1.0) · [`v1.0.0` (baseline + 18 video assets)](https://github.com/lowry77880/agent-SoT/releases/tag/v1.0.0)
- **Live Interactive Viewer:** [lowry77880.github.io/agent-SoT/viewer.html](https://lowry77880.github.io/agent-SoT/viewer.html) *(Brenham House ↔ Solar Microgrid fixture switcher, event log, DAG, and contract-driven SVG drawings)*
- **Illustrated Technical Paper (with `v1.3.0` Addendum):** [Markdown (`docs/paper.md`)](docs/paper.md) · [PDF (`docs/agent-sot-v1-paper.pdf`)](docs/agent-sot-v1-paper.pdf)
- **21-Episode Build Series:** [Episode Index (`docs/episodes/README.md`)](docs/episodes/README.md) *(all 21 narrated HD videos hosted as [`v1.0.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.0.0), [`v1.3.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.3.0) & [`v1.5.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.5.0) GitHub Release assets)*
- **Contributing & License:** [CONTRIBUTING.md](CONTRIBUTING.md) · [MIT License](LICENSE)

---

- **Zero dependencies.** Python 3 standard library only. Nothing to install with pip.
- **One primary record.** `events/events.jsonl` is an append-only, hash-chained log. Everything in `entities/`, `input-sets/`, `bindings/`, `views/` and `projections/` is derived from it and can be regenerated.
- **Built for agents.** Agents get cold-start discovery, a self-describing contract (`schema --json`), role-based access, advisory leases, machine-enforced entity requirement predicates, pre-commit counterfactual simulation, and token-budgeted context packs. All of it is available through a CLI or a native MCP server (stdio or HTTP + SSE).
- **Calculations stay outside.** Deterministic calculators live in `calcs/`. The store records each binding: the named input set it ran on, the engine version, the input hash, its status, and whether it is stale.

## Quickstart

### 1. Initialize a clean, domain-neutral store

```bash
git clone https://github.com/lowry77880/agent-SoT.git && cd agent-SoT   # any Python 3, stdlib only
python3 sot.py init ./flight-sot --domain aerospace --title "Flight Systems SoT"
S="python3 sot.py --root ./flight-sot"
$S discover --json                                      # orient: head, input sets, entities, bindings, roles
$S schema                                               # compact summary (<2 KB; pass --event <t> or --full)
$S propose --type entity.created --subject system.avionics --role admin --kind system \
   --title "Avionics bus" --rationale "Initial ICD" --evidence note:icd-1 --data '{"voltage_v": 28}'
$S simulate --patch '{"role":"contributor","rationale":"mass update","evidence":[{"kind":"document","ref":"mass-budget"}],
                      "revisions":[{"subject":"system.avionics","data":{"mass_kg":4.5}}]}' --commit
$S validate --strict
```

A fresh store starts with generic roles (`admin`, `contributor`, `reviewer`, `observer`) and generic requirement layers (`regulatory`, `policy`, `owner`, `delivery`). To add your own, edit `roles`, `requirement_layers`, `entity_kinds`, and `role_permissions` in `manifest.json` at any time. Validation, `schema --json` and `simulate` read these values live. A custom role with no permissions granted to it gets read-only `observer` access.

### 2. Minimal MCP setup

```bash
python3 sot.py --root ./flight-sot mcp                                              # stdio JSON-RPC 2.0
python3 sot.py --root ./flight-sot mcp --http 127.0.0.1:8765 --token "$SOT_MCP_TOKEN" --read-only   # POST /mcp + GET /mcp/events (SSE)
python3 sot.py --root ./flight-sot sync --pull http://127.0.0.1:8765/mcp --token "$SOT_MCP_TOKEN"   # verified delta replication
```

The server exposes 22 tools, 8 resources, 9 resource templates and 4 prompts. The HTTP mode uses an RWLock for parallel readers with thread-local stdio capture, supports bearer tokens, an Origin allowlist, session TTLs, request-size caps, and race-free SSE `Last-Event-ID` replay with initial-connect auto-flush.

### 3. Explore the bundled example fixture (Brenham House)

```bash
python3 sot.py discover --json                          # orient on the bundled fixture at repo root
python3 sot.py read --input-set permit-basis-v9 --role energy_modeler --purpose "load prep"
python3 sot.py view view.agent_brief --role energy_modeler
python3 sot.py validate --strict --since evt-0226       # hash chain + referential + schema checks
python3 sot.py check-stale --active-only                # calc bindings whose inputs changed
python3 -m unittest discover -s tests -q                # test suite (84/84)
```

> **Note on `--since evt-0226`:** On the bundled Brenham house fixture, 12 early bootstrap events (`evt-0051`–`evt-0061`, `evt-0073`) predate mandatory evidence recording. `--since evt-0226` validates the full hash chain while scoping strict evidence warnings to events after that cutoff. Both `fixtures/microgrid` and fresh `sot.py init` stores pass `validate --strict` from `evt-0001`.

## Architecture at a glance

| Concept | What it is |
| --- | --- |
| Event log | Append-only, hash-chained JSONL. It is the only source of truth, and every event carries actor, role, rationale and evidence. |
| Entities and requirements | Versioned records. Requirements are layered (regulatory → owner), and floor layers are machine-enforced against target entity fields in `simulate`, `propose`, and `validate`. |
| Named input sets | Immutable bundles of entity versions with `extends`, which make calculations reproducible (reads, queries, and `simulate` default to `@head`). |
| Calc bindings | Calculator, input set, input hash, run state and status (`Preliminary` / `Calculated` / `Verified`). |
| Views and projections | Live markdown or JSON renderings such as plans, schedules and specs, generated on demand. |
| Domain plugins | `domain_plugins/` adds kinds, renderers and role permissions without changing the core. |

See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the full design, [`docs/paper.md`](docs/paper.md) for the illustrated technical paper (including the `v1.1.0`–`v1.3.0` empirical addendum), and [`IMPROVEMENT_LOG.md`](IMPROVEMENT_LOG.md) for the history of all 37 cycles.

## Live Multi-Agent Verification (Phases 1–3)

After `v1.0.0`, we ran three empirical multi-agent verification phases over HTTP/SSE MCP and shipped targeted improvements in [`v1.1.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.1.0), [`v1.2.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.2.0), and [`v1.3.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.3.0):

- **Phase 1 (Live 3-Agent Concurrency, `cloud-migration` domain, zero source-code peeking):** Exposed 7 real `v1.0.0` bugs/gaps (P0 lease-squatting RBAC bypass, requirement resolver checking only requirement-vs-requirement conflicts rather than entity fields, `manifest.json` `role_permissions` vs `discover` `permissions_by_role` silent downgrade, `simulate(commit=false)` requiring write permission, `baseline-v1` hiding `@head` entities, hardcoded `entity.schema.json` kinds, and `context-pack` store-wide lease leak). All 7 were fixed in [`v1.1.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.1.0) (`sot_pkg/predicates.py`, `@head` defaults, lease RBAC, strict manifest validation, read-only `simulate`, extensible `entity_kinds`, scoped leases) and re-verified live (`rpo_seconds: 120` hard-rejected against `security_policy` floor `rpo_seconds <= 60`, `0` errors, `0` warnings, intact hash chain).
- **Phase 2 (Synchronized 10-Process HTTP/SSE Concurrency Stress Test, `188` ops across 10 agents, `enterprise-release-phase2` store):** `100%` of correctness and security invariants passed on both `v1.1.0` and `v1.2.0` (`0` server errors/tracebacks, `validate --strict` clean with `102/102` events intact, `0` floor-predicate leaks across `11/11` violating `propose` and `3/3` violating `simulate` calls, `0` RBAC bypasses across `35/35` unauthorized calls, `14/14` disjoint concurrent keys merged via RFC 7396 on `system.primary_db`, `8/8` `context-pack` reads under `budget=500`).
- **`v1.2.0` Concurrency & SSE Speedup:** Phase 2 surfaced 1-second p99 spikes from the global `hub.lock` + `request_queue_size=5` and a pre-connect SSE gap between `resources/subscribe` and initial `GET /mcp/events`. Replacing the global lock with an RWLock, thread-local stdio capture, `_CACHE_LOCK`/`_MATERIALIZE_LOCK`, `request_queue_size=128`, and initial-connect SSE auto-flush eliminated the pre-connect gap (`3/3` subscribers `monotonic_gapless: true` from `id: 1`) and cut tail latency across every operation:

| Operation | `v1.1.0` p99 (ms) | `v1.2.0` p99 (ms) | p99 Speedup |
| --- | ---: | ---: | ---: |
| `lease` | 1,189.1 | 71.7 | **16.6×** |
| `context-pack` (`budget=500`) | 353.6 | 81.7 | **4.3×** |
| `read` / `query` / `delta` | 1,061.9 | 282.6 | **3.8×** |
| `rbac_probe` (rejected) | 1,213.0 | 355.2 | **3.4×** |
| `write` (`propose`) | 1,078.6 | 431.4 | **2.5×** |
| `simulate` (`commit=false`) | 288.5 | 175.5 | **1.6×** *(p50 50.7 → 25.6 ms, **2.0×**)* |

- **Phase 3 (1,050–1,500 Event Long-Horizon Scale, Archive Rotation & Federation):** Verified cryptographic tamper resistance (`3/3` bundle/archive tamper vectors rejected), `14.4×` portable bundle compression, `110/110` gapless HTTP/SSE `Last-Event-ID` catch-up across a mid-burst `checkpoint --rotate` (and clean `event: replay_gap` past the 256-event buffer), and `0` errors at 1,500 events across 3 rotated archive segments. In [`v1.3.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.3.0), eliminating O(N) full-log replays in `propose`/`simulate`/`materialize` (via copy-on-write state overlays + incremental validation), preserving `_STATE_CACHE` on same-root `set_root()`, and adding conservative disjoint-entity `sync --rebase` / `import-delta --rebase` (`sot_pkg/rebase.py`) delivered major speedups at 1,050+ events while keeping shared-entity and global/policy divergence strictly fail-closed (`rc=3`, `rebase_conflict`, zero mutation):

| Operation at 1,050+ Events | `v1.2.0` p50 / p99 (ms) | `v1.3.0` p50 / p99 (ms) | Speedup (p50 / p99) |
|---|---:|---:|---:|
| `simulate` (in-process) | 80.6 / 161.9 | **16.0 / 17.9** | **5.04× / 9.02×** |
| `delta` (50 ev, in-process) | 18.1 / 27.0 | **4.8 / 7.9** | **3.77× / 3.41×** |
| `context-pack` (budget=500, in-process) | 18.7 / 19.0 | **5.4 / 7.9** | **3.43× / 2.42×** |
| `read` / `query` (in-process) | 22.9 / 29.2 | **8.7 / 11.2** | **2.63× / 2.62×** |
| `propose` (in-process) | 120.7 / 154.6 | **49.1 / 67.9** | **2.46× / 2.28×** |
| 6-client HTTP `propose` (1,086+ ev) | 186.3 / 965.4 | **73.5 / 667.0** | **2.54× / 1.45×** |
| 6-client HTTP `simulate` (1,086+ ev) | 186.7 / 273.3 | **83.3 / 223.6** | **2.24× / 1.22×** |
| 6-client HTTP throughput (`72/72` ops, `0` err) | 24.88 ops/s | **48.49 ops/s** | **1.95×** |

## Baseline benchmark highlights (`python3 bench.py`)

- Cold-start onboarding: **8,911 B** (~2,228 tokens) for discover + manifest + live index
- 5 standard role queries in **8 contract ops** (1.6 per query on average)
- Full 9-calc recompute: **580 ms** in parallel vs 748 ms sequential
- Context pack: ~1,800 tokens in 1 op vs ~5,214 tokens across 5 ops. An incremental pack since head is ~165 tokens.
- HTTP MCP: **43.9 ms** median per op. Remote delta sync push 136 ms / pull 102 ms.
- **71/71** unit tests pass (`53` v1.0 baseline + `8` v1.1 + `5` v1.2 + `5` v1.3). `validate --strict` passes on the house fixture (`--since evt-0226`), the microgrid fixture, and a fresh `init` store.
