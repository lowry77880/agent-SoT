# UK White Rose CCS FEED — Agent-SoT v1.3.0 Real-World Testbed

> **Note:** **Agent-SoT is a general-purpose Source of Truth data architecture** (event-sourced log, versioned entities, declarative requirement predicates, RBAC, leases, transactional `simulate`, and MCP server)—not a CAD or process-simulation tool. This folder is an adversarial real-world test harness whose sole purpose is to expose friction and architectural gaps in `v1.3.0`.

## Why White Rose CCS?
The UK **White Rose Carbon Capture and Storage (CCS) Project** (Capture Power Ltd + National Grid Carbon: Drax oxy-fuel power plant → Camblesforth → Barmston pumping station → Endurance saline aquifer, southern North Sea) published 41 Front-End Engineering Design (FEED) Key Knowledge Deliverables (KKDs, K01–K45) under the **Open Government Licence v3.0**. Like any real multi-contractor FEED package, the published reports contain genuine cross-document contradictions—most notably **Decision D-19** (uprating the offshore pipeline and platform reception from 182 barg to 235 barg and eliminating offshore booster pumps in K05/K01/K02, while K29–K41 and P&IDs still show 182/200 barg and offshore boosters).

See [`LICENSE-NOTE.md`](LICENSE-NOTE.md) for full UK Government source links and Open Government Licence v3.0 attribution. Only extracted structured facts with citations are committed here—no PDFs.

## Agent Roles (Configured in `store/manifest.json`)
| Role | Permissions | Domain Focus |
|---|---|---|
| `process_capture` | discover, read, propose, bind-calc, view | Drax OPP interface, CO₂ purity/temperature, LOX/COMAH (WR-54) |
| `pipeline_transport` | discover, read, propose, bind-calc, view | Onshore/offshore pipeline sections, MAOP (WR-17), trunk length (WR-2/50), Barmston pumps (WR-28) |
| `offshore_storage` | discover, read, propose, bind-calc, view | Endurance platform, reception filters, offshore booster removal (WR-38), injector wells (WR-51) |
| `hse_controls` | discover, read, propose, view, verify | Barmston HIPPS, safety/COMAH verification, offshore venting/blowdown (WR-27) |
| `reviewer` | discover, read, view | Strictly read-only audit role (RBAC-enforced) |

## Cycle 1 Artifacts
- [`store/`](store/) — Event-sourced Agent-SoT store (`66` events, `46` entities, `5` requirements, `2` open issues, `validate --strict` passing).
- [`friction-log.md`](friction-log.md) — **9 architectural & CLI friction findings** ranked P0/P1/P2 (led by P0 multi-entity floor deadlock and P0 lack of native field-level provenance / overwrite guards).
- [`journal/cycle-01.md`](journal/cycle-01.md) — Round-by-round narrative, WR conflict resolution table (5 resolved/conditional, 2 honestly left open as tracked issues), and caveats.
- [`metrics.json`](metrics.json) — Exact CLI call counts, rejections by reason, lease stats, and context-pack / delta byte sizes.
- [`seed_store.py`](seed_store.py) & [`d19_atomic_patch.json`](d19_atomic_patch.json) — Reproducible public-CLI seed script and coordinated D-19 atomic patch.

## How to Explore the Store
From the repository root:
```bash
python3 sot.py --root experiments/white-rose-ccs/store discover
python3 sot.py --root experiments/white-rose-ccs/store validate --strict --json
python3 sot.py --root experiments/white-rose-ccs/store query --kind conflict
python3 sot.py --root experiments/white-rose-ccs/store context-pack pipeline_section.land_plat --budget 4000
python3 sot.py --root experiments/white-rose-ccs/store delta --since evt-0046 --json
```
