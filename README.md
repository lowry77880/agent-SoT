# Agent-First Source of Truth (`agent-SoT` v1.0.0)

An event-sourced, agent-optimized **Source of Truth data architecture** and native MCP server for multi-agent engineering and operations projects (not a CAD tool). It ships with a worked residential build example (Brenham, TX house) and an off-grid solar microgrid fixture, and `sot.py init` creates a clean, domain-neutral store for any other field.

### Explore v1.0.0

- **Live Interactive Viewer:** [lowry77880.github.io/agent-SoT/viewer.html](https://lowry77880.github.io/agent-SoT/viewer.html) *(Brenham House ↔ Solar Microgrid domain switcher, event log, DAG, and contract-driven SVG drawings)*
- **Illustrated Technical Paper:** [Markdown (`docs/paper.md`)](docs/paper.md) · [PDF (`docs/agent-sot-v1-paper.pdf`)](docs/agent-sot-v1-paper.pdf)
- **18-Episode Build Series:** [Episode Index (`docs/episodes/README.md`)](docs/episodes/README.md) *(all 18 narrated HD videos hosted as [`v1.0.0` GitHub Release assets](https://github.com/lowry77880/agent-SoT/releases/tag/v1.0.0))*
- **Contributing & License:** [CONTRIBUTING.md](CONTRIBUTING.md) · [MIT License](LICENSE)

---

- **Zero dependencies.** Python 3 standard library only. Nothing to install with pip.
- **One primary record.** `events/events.jsonl` is an append-only, hash-chained log. Everything in `entities/`, `input-sets/`, `bindings/`, `views/` and `projections/` is derived from it and can be regenerated.
- **Built for agents.** Agents get cold-start discovery, a self-describing contract (`schema --json`), role-based access, leases, pre-commit counterfactual simulation, and token-budgeted context packs. All of it is available through a CLI or a native MCP server (stdio or HTTP + SSE).
- **Calculations stay outside.** Deterministic calculators live in `calcs/`. The store records each binding: the named input set it ran on, the engine version, the input hash, its status, and whether it is stale.

## Quickstart (CLI)

```bash
git clone https://github.com/lowry77880/agent-SoT.git && cd agent-SoT   # any Python 3, stdlib only
python3 sot.py discover --json                          # orient: head, input sets, entities, bindings, roles
python3 sot.py schema --json                            # full machine-readable contract (22 tools)
python3 sot.py read --input-set permit-basis-v9 --role energy_modeler --purpose "load prep"
python3 sot.py view view.agent_brief --role energy_modeler
python3 sot.py validate --strict --since evt-0226       # hash chain + referential + schema checks
python3 sot.py check-stale --active-only                # calc bindings whose inputs changed
python3 -m unittest discover -s tests -q                # test suite (53/53)
```

> **Note on `--since evt-0226`:** On the bundled Brenham house store, 12 early bootstrap events (`evt-0051`–`evt-0061`, `evt-0073`) predate mandatory evidence recording. `--since evt-0226` validates the full hash chain while scoping strict evidence warnings to events after that cutoff. Both `fixtures/microgrid` and fresh `sot.py init` stores pass `validate --strict` from `evt-0001`.

## Start a new domain-neutral store

```bash
python3 sot.py init ./flight-sot --domain aerospace --title "Flight Systems SoT"
S="python3 sot.py --root ./flight-sot"
$S propose --type entity.created --subject system.avionics --role admin --kind system \
   --title "Avionics bus" --rationale "Initial ICD" --evidence note:icd-1 --data '{"voltage_v": 28}'
$S simulate --patch '{"role":"contributor","rationale":"mass update","evidence":[{"kind":"document","ref":"mass-budget"}],
                      "revisions":[{"subject":"system.avionics","data":{"mass_kg":4.5}}]}' --commit
$S validate --strict
```

A fresh store starts with generic roles (`admin`, `contributor`, `reviewer`, `observer`) and generic requirement layers (`regulatory`, `policy`, `owner`, `delivery`). To add your own, edit `roles`, `requirement_layers` and `role_permissions` in `manifest.json` at any time. Validation, `schema --json` and `simulate` read these values live. A custom role with no permissions granted to it gets read-only `observer` access.

## MCP server

```bash
python3 sot.py mcp                                              # stdio JSON-RPC 2.0
python3 sot.py mcp --http 127.0.0.1:8765 --token "$SOT_MCP_TOKEN" --read-only   # POST /mcp + GET /mcp/events (SSE)
python3 sot.py sync --pull http://127.0.0.1:8765/mcp --token "$SOT_MCP_TOKEN"   # verified delta replication
```

The server exposes 22 tools, 8 resources, 9 resource templates and 4 prompts. The HTTP mode supports bearer tokens, an Origin allowlist, session TTLs, request-size caps, and SSE `Last-Event-ID` replay.

## Architecture at a glance

| Concept | What it is |
| --- | --- |
| Event log | Append-only, hash-chained JSONL. It is the only source of truth, and every event carries actor, role, rationale and evidence. |
| Entities and requirements | Versioned records. Requirements are layered (regulatory → owner), and floor layers can't be relaxed. |
| Named input sets | Immutable bundles of entity versions with `extends`, which make calculations reproducible. |
| Calc bindings | Calculator, input set, input hash, run state and status (`Preliminary` / `Calculated` / `Verified`). |
| Views and projections | Live markdown or JSON renderings such as plans, schedules and specs, generated on demand. |
| Domain plugins | `domain_plugins/` adds kinds, renderers and role permissions without changing the core. |

See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the full design, [`docs/paper.md`](docs/paper.md) for the illustrated `v1.0.0` technical paper, and [`IMPROVEMENT_LOG.md`](IMPROVEMENT_LOG.md) for the history of all 37 cycles.

## v1.0.0 benchmark highlights (`python3 bench.py`)

- Cold-start onboarding: **8,911 B** (~2,228 tokens) for discover + manifest + live index
- 5 standard role queries in **8 contract ops** (1.6 per query on average)
- Full 9-calc recompute: **580 ms** in parallel vs 748 ms sequential
- Context pack: ~1,800 tokens in 1 op vs ~5,214 tokens across 5 ops. An incremental pack since head is ~165 tokens.
- HTTP MCP: **43.9 ms** median per op. Remote delta sync push 136 ms / pull 102 ms.
- 53/53 tests pass. `validate --strict` passes on the house store (`--since evt-0226`), the microgrid fixture, and a fresh `init` store.
