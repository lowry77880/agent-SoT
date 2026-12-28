# Agent-First Source of Truth (v1.0.0)

An event-sourced, agent-optimized **source of truth** for engineering projects. It ships with a worked residential example (a Brenham, TX house) and a microgrid fixture, and `sot.py init` creates a domain-neutral store for any other field.

- **Zero dependencies.** Python 3 standard library only. Nothing to install with pip.
- **One primary record.** `events/events.jsonl` is an append-only, hash-chained log. Everything in `entities/`, `input-sets/`, `bindings/`, `views/` and `projections/` is derived from it and can be regenerated.
- **Built for agents.** Agents get cold-start discovery, a self-describing contract (`schema --json`), role-based access, leases, and token-budgeted context packs. All of it is available through a CLI or a native MCP server (stdio or HTTP + SSE).
- **Calculations stay outside.** Deterministic calculators live in `calcs/`. The store records each binding: the named input set it ran on, the engine version, the input hash, its status, and whether it is stale.

## Quickstart (CLI)

```bash
git clone <repo> && cd house-sot          # any Python 3, stdlib only
python3 sot.py discover --json             # orient: head, input sets, entities, bindings, roles
python3 sot.py schema --json               # full machine-readable contract (22 tools)
python3 sot.py read --input-set permit-basis-v9 --role energy_modeler --purpose "load prep"
python3 sot.py view view.agent_brief --role energy_modeler
python3 sot.py validate --strict           # hash chain + referential + schema checks
python3 sot.py check-stale --active-only   # calc bindings whose inputs changed
python3 -m unittest discover -s tests      # test suite
```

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

See `ARCHITECTURE.md` for the full design and `IMPROVEMENT_LOG.md` for the history of all 37 cycles.

## v1.0.0 benchmark highlights (`python3 bench.py`)

- Cold-start onboarding: **8,911 B** (~2,228 tokens) for discover + manifest + live index
- 5 standard role queries in **8 contract ops** (1.6 per query on average)
- Full 9-calc recompute: **580 ms** in parallel vs 748 ms sequential
- Context pack: ~1,800 tokens in 1 op vs ~5,214 tokens across 5 ops. An incremental pack since head is ~165 tokens.
- HTTP MCP: **43.9 ms** median per op. Remote delta sync push 136 ms / pull 102 ms.
- 53/53 tests pass. `validate --strict` passes on the house store, the microgrid fixture and a fresh `init` store.
