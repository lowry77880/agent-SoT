# agent-SoT — 21-Episode Autonomous Build Series

This series documents the full 37-cycle autonomous build of **agent-SoT** from Cycle 1 through `v1.0.0`, the Phase 1–3 live multi-agent stress tests (`v1.1.0`–`v1.3.0`), and the live UK White Rose CCS FEED testbed (`v1.4.0`–`v1.5.0`). Each episode is a ~45–55 second narrated 1080p HD explainer (`1920×1080`, H.264 / AAC, burned-in captions).

To keep `git clone` lightweight, the 21 video files (~258.4 MiB total) are hosted as **[`v1.0.0` GitHub Release assets](https://github.com/lowry77880/agent-SoT/releases/tag/v1.0.0)** (Episodes 1–18), **[`v1.3.0` GitHub Release assets](https://github.com/lowry77880/agent-SoT/releases/tag/v1.3.0)** (Episodes 19–20), and **[`v1.5.0` GitHub Release assets](https://github.com/lowry77880/agent-SoT/releases/tag/v1.5.0)** (Episode 21) rather than committed to git.

| Episode | Title | Key Topic | Duration | Size | Video |
| --- | --- | --- | ---: | ---: | --- |
| **Ep 01** | Why We're Building an Agent-First Source of Truth | Cycles 1–3 · Event-sourced foundation & cold-start contract | 48.0s | 12.5 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-01-house-sot-v2.mp4) |
| **Ep 02** | Layered Requirements & Conflict Resolution | 4-layer authority hierarchy (code → local → owner → builder) | 48.5s | 11.4 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-02-house-sot.mp4) |
| **Ep 03** | Deterministic Calculators Catching Real Traps | External calc bindings catching 2.5→3.0 ton HVAC & 206A/200A panel traps | 47.9s | 12.5 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-03-house-sot.mp4) |
| **Ep 04** | Chained Calculations & Transitive Staleness | Calc-to-calc dependency selectors & topological recompute | 47.9s | 12.4 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-04-house-sot.mp4) |
| **Ep 05** | Same Engine, Different World | Second-domain proof on an off-grid solar microgrid | 46.2s | 11.9 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-05-house-sot.mp4) |
| **Ep 06** | Stop Building for Humans | Token-metered cold-start onboarding & machine-readable schemas | 45.6s | 11.1 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-06-house-sot.mp4) |
| **Ep 07** | From Static Store to Live Multi-Agent Server | Native zero-dependency MCP server over stdio JSON-RPC 2.0 | 49.1s | 11.4 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-07-house-sot.mp4) |
| **Ep 08** | Domain-Free Core: Engine vs. Domain Plugins | Separating domain-neutral core from pluggable kinds & renderers | 45.7s | 11.5 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-08-house-sot.mp4) |
| **Ep 09** | From Polling a Store to a Push-Reactive Agent Memory Engine | Event subscriptions & push notifications for reactive agents | 48.6s | 9.5 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-09-house-sot.mp4) |
| **Ep 10** | Scaling Multi-Agent Memory Without Global Locks | Entity-scoped leases & optimistic concurrency control | 50.3s | 9.3 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-10-house-sot.mp4) |
| **Ep 11** | Many Agents, One Record, Kept Honest | Pre-commit counterfactual simulation & role-based enforcement | 51.1s | 10.7 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-11-house-sot.mp4) |
| **Ep 12** | Copy the Record Anywhere, and It Proves Itself | Self-verifying hash-chained bundles & portable snapshots | 46.9s | 9.6 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-12-house-sot.mp4) |
| **Ep 13** | One Budgeted Brief Instead of Five Noisy Calls | Token-budgeted neighborhood context packs (~20× smaller than raw logs) | 53.4s | 13.7 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-13-house-sot.mp4) |
| **Ep 14** | One Stdlib Command. A Live Multi-Agent Hub | Streamable HTTP + SSE MCP server with bearer auth & Origin guards | 54.6s | 14.1 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-14-house-sot.mp4) |
| **Ep 15** | Wake Only When Your Graph Changes | Dependency-scoped SSE event filtering for quiet multi-agent wakeups | 46.5s | 13.3 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-15-house-sot.mp4) |
| **Ep 16** | Git-Style Sync for Agent Memory | Verified delta push/pull replication across distributed stores | 49.2s | 13.2 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-16-house-sot.mp4) |
| **Ep 17** | Always-On Replicas. Lossless Resume. Instant Fork Discovery | SSE Last-Event-ID replay & binary-search fork detection | 46.0s | 13.1 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-17-house-sot.mp4) |
| **Ep 18** | 37 Autonomous Cycles to v1.0.0 (Series Finale) | 3 verified domains, skeptical-challenger QA, 53/53 tests, open-source v1.0.0 | 53.1s | 14.6 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.0.0/episode-18-house-sot.mp4) |
| **Ep 19** | Live Multi-Agent Stress Testing & RWLock Concurrency | Phases 1–2 (`v1.0.0` → `v1.2.0`) · 3 blind agents catch 7 bugs; 10 concurrent agents drive RWLock (up to 16.6× faster p99) | 50.5s | 14.0 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.3.0/episode-19-house-sot.mp4) |
| **Ep 20** | Long-Horizon Scale, Tamper-Proof Bundles & Offline Federation | Phase 3 (`v1.3.0`) · 1,500 events across 3 archives, O(delta) 5×–9× faster simulate, 14.4× bundles & disjoint `sync --rebase` | 50.6s | 14.9 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.3.0/episode-20-house-sot.mp4) |
| **Ep 21** | Real-World Data Forced a Pivot | White Rose CCS FEED (`v1.4.0`) · Contradictory docs (60 km vs 68 km) drive per-value provenance tags, monotonic-repair writes & 97% smaller schema | 48.0s | 13.7 MiB | [Download MP4](https://github.com/lowry77880/agent-SoT/releases/download/v1.5.0/episode-21-house-sot.mp4) |

---

### Related Artifacts

- **Live Interactive Viewer:** [lowry77880.github.io/agent-SoT/viewer.html](https://lowry77880.github.io/agent-SoT/viewer.html)
- **Illustrated Technical Paper:** [`docs/paper.md` (Current `v1.8.0`)](../paper.md) · [v1.0 Paper PDF (archived through `v1.3.0`)](../agent-sot-v1-paper.pdf)
- **Release Archives:** [`v1.0.0` Release (Ep 01–18)](https://github.com/lowry77880/agent-SoT/releases/tag/v1.0.0) · [`v1.3.0` Release (Ep 19–20)](https://github.com/lowry77880/agent-SoT/releases/tag/v1.3.0) · [`v1.5.0` Release (Ep 21)](https://github.com/lowry77880/agent-SoT/releases/tag/v1.5.0)
