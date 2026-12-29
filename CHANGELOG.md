> *Detailed engineering changelog. For a visitor overview of the data architecture, start with [`README.md`](README.md).*

# Changelog

All notable changes to `agent-SoT` are documented in this file.

## [1.5.0] - 2026-12-28

Driven by empirical friction findings (F-10 through F-19) from Cycle 2 of the live 4-agent UK White Rose CCS FEED testbed (`testbed/white-rose-ccs`, 56 concurrent events with 0 collisions on v1.4.0). All changes are backward compatible with existing stores and fixtures.

### Added
- **Canonical `field_provenance` item schema & normalization (F-10, P1):** Standardized `sources[]` items as `{document, page?, table?, ref?}` and `competing[]` items as `{value, source}`. Legacy string forms (and `doc` key aliases) are accepted, normalized on read and write, and emit explicit warnings. Full schema exposed in `schema --op propose`, `schema --event entity.*`, and `schemas/`.
- **Incremental `require_field_provenance` modes & exemptions (F-15, P1):** `require_field_provenance` now accepts `true | "strict" | "on_write"`, plus manifest `provenance_exempt_keys` and `provenance_exempt_kinds` (with sensible default structural exemptions). In `"on_write"` mode, new/changed fields are strictly enforced on writes while `validate` reports legacy gaps as warnings rather than errors.
- **Key deletion via `propose --unset k1,k2` (F-12, P1):** Documented null-tombstone deletion (`{"key": null}`) in `entity.revised` schema and added `--unset` on `propose`, automatically removing orphaned `field_provenance` entries.
- **New CLI subcommands & ergonomics (F-16–F-19, P2):** Added `sot.py issues [--state open|resolved|all] [--affects <id>] [--severity <sev>]`, `sot.py leases` (alias for `lease --list`), `sot.py upgrade-schemas [--dry-run]`, `--role` on `validate` and `schema`, `"issue"` in `evidence[].kind`, and provenance-only `entity.revised` (omitted or empty `--data`).

### Changed
- **Compact, attributed `delta` by default (F-11, P1):** Each changed entity now reports `last_event_id`, `role`, `actor`, `rationale`, `changed_fields` (old→new scalar values), and compact `provenance_kinds` only; full `field_provenance` maps moved behind `--full-provenance` (White Rose `delta --since evt-0066` shrank 65.3%: 90,358 B → 31,349 B while adding full attribution and diffs).
- **Upgraded `view assumptions` (F-13, P1):** Defaults to `manifest.default_input_set`, accepts `-s @head`, and aggregates field-level `assumed` and `conflicted` entries across all entities in both Markdown and JSON outputs.
- **No silent key drops in `context-pack` (F-14, P1):** Removed the silent 12-key scalar cap in summary mode and enforced an exact `truncated_fields[]` invariant whenever any `subject_record.data` key is omitted.

### Verification
- Test suite expanded to **84/84 passing** (including `tests/test_v1_5.py` reproducing F-10 through F-19).
- Verified on a copy of the Cycle 2 White Rose CCS store: `upgrade-schemas` refreshed all 7 schemas, and `validate` passed cleanly (`ok: true`, 0 errors) with both `require_field_provenance: "on_write"` and `protect_sourced_fields: "require_decision_ref"` enabled while rejecting new unflagged writes.

## [1.4.0] - 2026-12-28

Driven by empirical friction findings (F-01 through F-09) from Cycle 1 of the unscripted UK White Rose CCS FEED multi-agent testbed (`testbed/white-rose-ccs`, 4 engineering roles + read-only reviewer, 66 events, 74 CLI calls). All changes are backward compatible with existing stores and fixtures.

### Added
- **First-class field-level provenance (F-02, P0):** Optional `field_provenance` map on entity envelopes and event payloads (`kind`: `sourced` | `assumed` | `conflicted` | `derived`, `sources[]`, `competing[]`, `rationale`, `decision_ref`), with CLI `--field-provenance` and MCP `propose` support. Surfaced in `read`, `query`, `delta`, and MCP tools.
- **Opt-in manifest provenance guards (F-02, P0):** `require_field_provenance: true` (rejects new/changed data fields lacking provenance, and requires `rationale` when `kind == "assumed"`) and `protect_sourced_fields: "require_decision_ref"` (rejects overwriting a `sourced` field unless a non-empty `decision_ref` is provided). Enforced across `propose`, `simulate`, and `validate`.
- **Co-signed multi-role `simulate` batches (F-01, P0):** Optional per-entity and per-revision `role`, `actor`, and `rationale` overrides in `simulate` patches, with per-actor lease enforcement under `--respect-leases`.
- **New requirement predicate operators (F-04, P1):** Cross-entity `all_equal` and `eq_ref`, wildcard/kind targeting (`target_kind` and glob patterns in `target`), and presence operators `exists` and `non_empty`.
- **Explicit `truncated_fields[]` and inline provenance tags in `context-pack` (F-03, P1):** Compact `provenance_tags` (e.g. `[assumed]`, `[conflicted]`, `[sourced]`) are preserved under every token budget (including backward-compatible fallback for legacy `data._provenance`), and `truncated_fields[]` lists any pruned subject fields.

### Changed
- **Delta-violation / monotonic-repair semantics on `propose` and `simulate` (F-01, P0):** Fixes the multi-entity floor-requirement deadlock. Writes are rejected only if they introduce a new floor violation or modify a violating field without fixing it. Unrelated writes and partial repairs succeed while `validate --strict` continues reporting all remaining violations.
- **Compact default `schema` summary (< 2 KB) (F-05, P1):** `sot.py schema` now returns a compact summary index (1,560–1,650 B vs. 61–63.5 KB in v1.3.0, a 97.4% reduction). Full dump moved behind `--full`; `discover` `next_reads` now points agents to `sot.py schema --event <type>`.
- **Uniform `--json` across all subcommands (F-06, P2):** `read`, `context-pack`, `propose`, `compare`, `resolve`, `check-stale`, `recompute`, `bind-calc`, `append`, and `export-delta` now accept `--json`.
- **`--evidence` help & JSON support (F-07, P2):** `propose --help` documents repeatable `kind:ref` syntax and `--evidence` now also accepts JSON object/array strings.
- **`issue.raised` payload aliases (F-09, P2):** Accepts `entity.created`-compatible `title`, `refs`, and `data` aliases alongside legacy `summary`/`affects`/`severity`.

### Verification
- Test suite expanded to **78/78 passing** (including `tests/test_v1_4.py` reproducing F-01 through F-09).
- Replayed the exact White Rose CCS Round 1 deadlock state (46 seed events, 3 floor violations): unrelated writes and sequential partial repairs by separate roles now pass cleanly and converge to `validate --strict` clean.

## [1.3.0] - 2026-12-28
- O(delta) `propose`/`simulate`/`materialize` scale pivot (up to 9.0x faster `simulate` p99, 1.95x HTTP burst throughput at 1,050+ events), `set_root()` cache preservation, and conservative disjoint-entity `sync --rebase`.

## [1.2.0] - 2026-12-28
- HTTP RWLock concurrency, thread-local stdio capture, SSE initial-connect auto-flush, and `query` MCP schema clarity.

## [1.1.0] - 2026-12-28
- Phase 1 pivot: lease RBAC enforcement, machine-enforced requirement-to-entity predicates (`sot_pkg/predicates.py`), `@head` defaults, strict `manifest.json` validation, read-only `simulate`, and manifest-extensible `entity_kinds`.

## [1.0.0] - 2026-12-28
- Initial open-source MIT release: append-only hash-chained event log, layered requirements, named input sets, external deterministic calc bindings, token-budgeted `context-pack`, stdio + HTTP/SSE MCP server, interactive viewer, illustrated paper, and 18-episode build series.
