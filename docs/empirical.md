# Empirical Verification & Benchmarks (`v1.0.0` → `v1.5.0`)

> **Version note:** This page preserves historical results through `v1.5.0`. The current release is `v2.0.0-alpha.4` (35 MCP tools in the full profile, 10 in lean; 219 passing tests). See the [changelog](../CHANGELOG.md) and the [integrated technical paper](paper.md) for later results.

`agent-SoT` evolves strictly through empirical multi-agent testing rather than speculation. This page collects the live testbed findings, multi-process concurrency benchmarks, scale benchmarks, and local reproduction commands referenced from the [README](../README.md).

- **Releases:** [`v1.5.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.5.0) · [`v1.4.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.4.0) · [`v1.3.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.3.0) · [`v1.2.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.2.0) · [`v1.1.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.1.0) · [`v1.0.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.0.0) (see [`CHANGELOG.md`](../CHANGELOG.md) for full details)

---

## Live UK White Rose CCS FEED Testbed (`v1.4.0` & `v1.5.0`)

On branch [`testbed/white-rose-ccs`](https://github.com/lowry77880/agent-SoT/tree/testbed/white-rose-ccs/experiments/white-rose-ccs), four engineering roles (`process_capture`, `pipeline_transport`, `offshore_storage`, `hse_controls`) work against real, contradictory public FEED documents (e.g., 60 km vs. 68 km trunk pipeline, 235 barg offshore pressure cascade):

- **Cycle 1 → `v1.4.0`:** Exposed multi-entity floor-requirement write deadlock, missing per-field provenance, silent provenance stripping in `context-pack`, and a 63.5 KB default `schema` dump. Fixed with delta-violation / monotonic-repair semantics, first-class `field_provenance` + opt-in overwrite guards, provenance-preserving `context-pack`, richer cross-entity predicates (`all_equal`, `eq_ref`, `exists`, `non_empty`), and a 97.4% smaller default `schema` (1,650 B).
- **Cycle 2 → `v1.5.0`:** Four concurrent agents wrote 56 events in ~4.5 minutes with 0 collisions and logged 10 real friction items. Fixed with canonical `field_provenance` schemas (`sources[]` / `competing[]`), compact attributed `delta` (-65.3% bytes on Cycle 2: 90,358 B → 31,349 B), incremental `require_field_provenance: "on_write"` + structural exemptions (0 legacy errors on Cycle 2), `propose --unset`, upgraded `view assumptions` / `context-pack`, `issues` / `leases` commands, and `upgrade-schemas`.

---

## Synthetic Multi-Agent Stress Tests: Phases 1–3 (`v1.1.0`–`v1.3.0`)

### Phase 1 → `v1.1.0` (Live 3-Agent Concurrency, `cloud-migration`, zero source-code peeking)

Exposed 7 `v1.0.0` contract/security bugs (lease-squatting RBAC bypass, requirement predicates not checking target entity fields, manifest key mismatch, read-only `simulate` blocked, `@head` hidden by `baseline-v1`, hardcoded kinds, store-wide lease leaks). All 7 were fixed and re-verified live.

### Phase 2 → `v1.2.0` (10-Process HTTP/SSE Concurrency Storm, 188 ops)

100% invariant pass rate (0 server errors, 0 RBAC bypasses, 0 floor-predicate leaks). Replacing the global lock with an RWLock + thread-local stdio capture + SSE initial-connect auto-flush eliminated pre-connect SSE gaps and cut p99 latency across every operation:

| Operation (10-Agent Phase 2 Storm) | `v1.1.0` p99 (ms) | `v1.2.0` p99 (ms) | p99 Speedup |
| --- | ---: | ---: | ---: |
| `lease` | 1,189.1 | 71.7 | **16.6×** |
| `context-pack` (`budget=500`) | 353.6 | 81.7 | **4.3×** |
| `read` / `query` / `delta` | 1,061.9 | 282.6 | **3.8×** |
| `rbac_probe` (rejected) | 1,213.0 | 355.2 | **3.4×** |
| `write` (`propose`) | 1,078.6 | 431.4 | **2.5×** |
| `simulate` (`commit=false`) | 288.5 | 175.5 | **1.6×** *(p50 50.7 → 25.6 ms, **2.0×**)* |

### Phase 3 → `v1.3.0` (1,050–1,500 Event Scale, Archive Rotation & Federation)

Verified tamper-proof bundles (3/3 tamper vectors rejected, 14.4× compression), 110/110 gapless SSE catch-up across `checkpoint --rotate`, O(delta) copy-on-write state overlays, and conservative disjoint-entity `sync --rebase`:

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

---

## Reproducible Benchmarks (`python3 bench.py`)

Run `python3 bench.py` from the repository root to reproduce baseline numbers locally against the bundled example fixtures:

- **Cold-start onboarding:** ~8,882–8,919 B (~2,220 tokens) for `discover` + `manifest.json` + `views/index.json`; default `schema` is **1,650 B** (22 tools)
- **5 standard role queries:** **8 contract ops** (1.6 per query on average)
- **Full 9-calc recompute:** **~550–610 ms** in parallel vs ~655–748 ms sequential
- **Context pack:** ~1,798 tokens in 1 op vs ~5,214 tokens across 5 ops (incremental pack since head: ~165 tokens)
- **HTTP MCP:** **~44–48 ms** median per op; remote delta sync push ~104–115 ms / pull ~99–102 ms
- **Unit tests:** **85/85** pass (`53` v1.0 baseline + `8` v1.1 + `5` v1.2 + `5` v1.3 + `7` v1.4 + `7` v1.5). `validate --strict` passes on `fixtures/brenham-house` (`--since evt-0226`), `fixtures/microgrid`, and fresh `sot.py init` stores.
