# agent-SoT Architecture (`v2.0.0-alpha.4`)

## Purpose

A central, agent-optimized, domain-neutral source of truth (SoT) data architecture for hard-science and physical engineering work. The house design and construction store (`fixtures/brenham-house/`) is only one test case and supplies most of the examples below: a high-performance single-family house of about 3,500 sq ft, single-story, in a hot-humid climate (Washington County, TX, IECC Climate Zone 2A). `python3 sot.py init` creates a clean store for any domain.

The design goal is that an agent in any role (in the house test case: architect, structural engineer, energy modeler, homeowner, general contractor, inspector) can join with no prior context and, in one or two reads, learn what exists, what is settled, what is stale, and what it is allowed to do. It should be able to do this without parsing a monolith or an opaque CAD binary.

## 1. Event sourcing: the log is the only primary record

- `events/events.jsonl` is the single primary record. It is append-only, and `history/events.jsonl` is a symlink to it.
- Every event carries:
  - identity and order: `seq`, `event_id`
  - what happened: `type`, `subject`, `payload`, and `input_set` where relevant
  - provenance: `actor`, `role`, `timestamp`, `rationale`, `evidence[]`
  - causality: `parents[]`, the event ids this event depends on
  - lifecycle: `status`
  - integrity: `prev_hash` and `hash`, which form a sha256 chain over canonical JSON
- Event types: `project.defined`, `entity.created`, `entity.revised`, `requirement.defined`, `input_set.defined`, `calc.bound`, `calc.run_recorded`, `view.defined`, `status.changed`, `decision.recorded`, `issue.raised`.
- Current state is a deterministic fold (`replay`) of the log. The folders `entities/`, `input-sets/`, `bindings/` and `views/` (including `views/index.json|md`) are **materialized** from the log and marked `"materialized": true`. `projections/` holds rendered output. All of these can be deleted and regenerated with `sot.py materialize`. Agents never edit them.
- Nothing is overwritten. A correction is a new `entity.revised` event, which creates version n+1, or a `status.changed` event. The full history stays in the log.

## 2. Representations

The store uses plain-text JSON and JSONL, which are diffable and version-controllable. YAML was left out of v0 because parsing it would need a dependency outside the Python standard library.

| Thing | Shape | Schema |
|---|---|---|
| Event | one JSON object per line | `schemas/event.schema.json` |
| Entity envelope | `id`, `kind`, `version`, `status`, `data`, `refs`, `tags`, `provenance`, `history`, `versions` | `schemas/entity.schema.json` |
| Named input set | `id`, `kind`, `extends`, `members` (pinned versions), `overrides`, `status`, `provenance` | `schemas/input-set.schema.json` |
| Layered requirement | `parameters` (with comparison direction) + `layers[]`, each with claims, override declaration and provenance | `schemas/requirement.schema.json` |
| Calculation binding | input set, engine name/version, selectors, hashes, run_state, result, runs[] | `schemas/binding.schema.json` |
| View spec | `renderer`, `input_set`, `select`, `format` | `schemas/view-spec.schema.json` |

Entity ids are namespaced by kind, for example `project.house`, `assembly.wall.ext.cz2a` and `requirement.ext_wall.thermal_vapor_air`.

## 3. Status and provenance lifecycle

The status vocabulary is **`Preliminary` → `Calculated` → `Verified`**. Provenance is always attached.

- **Preliminary**: proposed, assumed or awaiting analysis. This is the default for `propose`.
- **Calculated**: produced or confirmed by an external deterministic calculation. `bind-calc --result ...` and `--record-run` set this status.
- **Verified**: checked by a role that holds the `verify` permission (in the house test case: architect, structural engineer, inspector, code official). The CLI refuses `Verified` from other roles.

Every status is carried by the event that set it, so the status history can be reconstructed from the log. Code-derived requirement layers stay `Preliminary` until the governing code edition and the cited text have been checked against primary sources.

### Deliverable review chain and assumption review queue (FR-29)

Physical engineering deliverables (calculation bindings and design/domain entities) carry an orthogonal review lifecycle enforced through the single commit gate (`sot_pkg/review.py`, `sot_pkg/review_queue.py`, `sot_pkg/cli_review.py`):

**`Draft` → `Checked` → `Issued for Review` → `Approved` → `Issued` (`IFD` or `IFC`)**

- **Originators:** Everyone who authored content on the deliverable since its last `Approved` version.
- **`Checked` (`review.checked`):** A non-originator agent or human records `pass` or `return_with_comments` with a written basis explaining what was independently re-derived. Any subsequent content edit automatically drops the deliverable back to `Draft`.
- **`Issued for Review` (`review.issued_for_review`):** Enforces the store's automatic completeness gate: no open `missing_input` in scope, every field-level and list assumption accepted (non-stale), requirements traced where the project defines them, and no open field conflict.
- **Assumption review queue (`review.assumption_dispositioned`):** Each assumption can be `accepted` or `returned` for a source with a written basis by a token-bound non-originator human reviewer. Returned or edited (stale) assumptions continue to block `Issued for Review`.
- **`Approved` (`review.approved`):** Requires two distinct token-bound human sign-offs in order—first a human checker (`--stage checker`), then a different human approver (`--stage approver`). Neither may be an originator.
- **`Issued` (`review.issued` + `baseline.created`):** A token-bound human issues the approved deliverable as `IFD` or `IFC`, atomically creating or extending an enforcing baseline. Post-issue edits require an approved `change_request`, reset the deliverable to `Draft`, and flag downstream dependents as suspect via `compute_suspect_items`.

## 4. Named input sets

- A named input set is an **immutable selection of entity versions**. For example, `permit-basis-v0` pins `project.house@1`, `assembly.wall.ext.cz2a@1` and `requirement.ext_wall.thermal_vapor_air@1`.
- Later revisions of an entity do not change an existing set. A new basis becomes a new named set, such as `permit-basis-v1`.
- Scenarios branch without copying the model. A scenario uses `extends: <parent>` to inherit the parent's members. It can pin different versions through `members`, and it can apply sparse `overrides` of the form `{entity_id: {"path.to.field": value}}`. Examples of scenario names are `high-r-envelope` and `budget-opt`.
- Resolution produces a snapshot with an `input_set_hash`, computed as the sha256 of the resolved entity versions, data and status. Every calculation, view and decision names the input set it is bound to.
- `sot.py resolve <set>` prints the snapshot, including resolved layered requirements.

## 5. Layered requirements with explicit overrides

Requirement entities hold a chain of layers, ordered from lowest to highest precedence. A fresh store uses the generic layers `regulatory` → `policy` → `owner` → `delivery`, configurable in `manifest.json`. The house test case uses:

`national_code` (IRC/IECC) → `state_local` (Texas / Washington County / county-seat amendments) → `owner` (homeowner requirements) → `builder` (builder practices)

Each layer records its claims per parameter, with a value, a display string and an intent (`baseline`, `adopt`, `clarify`, `target`, `override`, `practice`). It also records an optional override declaration (`declared`, `accepted_by_owner`, `reason`), its status, and its own provenance.

Resolution runs per parameter and is deterministic:

1. The first claim sets the baseline.
2. A **stricter** claim wins. "Stricter" is judged by the parameter's `direction`: `min`, `max`, or allowed-set semantics for lists.
3. A code layer (`state_local`) that adopts a different value supersedes the model-code value, because it is the adopted code.
4. A **declared override** is applied only if it does not go below the mandatory code floor. A builder override also needs recorded owner acceptance (`accepted_by_owner: true`).
5. Otherwise the earlier governing layer stays in force, and the attempt is reported as a conflict or open override question.

The output for each parameter gives:
- the effective value
- the winning layer
- the mandatory code floor
- a trace that explains, for each layer, why it won or lost

See `sot.py view requirements --input-set permit-basis-v0`.

## 6. External deterministic calculations and staleness

Engines stay outside the store. Examples from the house test case are structural sizing, envelope UA, Manual J-equivalent loads, HVAC capacity, electrical loads, cost estimates and code checks. The store records a **binding**:

`input_set` + `engine{name, version}` + `inputs` (selectors such as `kind:assembly`, `id:...`, `tag:...`, `requirements`) + `input_set_hash` + `input_hash` + `result` (inline, pointer, or `null` placeholder) + `run_state` (`pending_run` | `complete` | `failed`) + `status`, plus the full run history.

- `input_hash` is the sha256 of the selected inputs as resolved from the bound input set. Requirement inputs include their resolved effective values.
- Freshness:
  - `stale`: the current input hash differs from the recorded one.
  - `unrun`: the binding has not completed a run.
  - `fresh`: the binding has completed and its inputs are unchanged.
- `expects[]` lists inputs the engine needs that are not yet in the store. `check-stale` and `validate` report them as missing.
- `bind-calc` creates a binding. `bind-calc --record-run` appends a `calc.run_recorded` event.

## 7. Live views and projections

- A view is a **view spec** (`view.defined` event) that names a renderer and an input set. Rendered output is never a primary record.
- `sot.py view <view-id | renderer> [--input-set S]` renders on demand and writes a disposable copy to `projections/<view>.<set>.md`.
- Built-in renderers:
  - `agent_brief`
  - `wall_assembly_spec`
  - `requirements`
  - `status_board`
  - `assumptions`
  - `schedule` (assembly and opening schedules)
  - `staleness`
- Every projection header records the view, the input set and the `input_set_hash`, so a reader can tell exactly which state it reflects.
- Floor plans and wall sections are planned renderers. They will consume geometry entities once those exist.

## 8. Discovery protocol

1. Run `python3 sot.py discover [--role R]`. As an alternative, read `manifest.json` and then `views/index.json`. Together these give the project, counts, schemas, entities, input sets, bindings with freshness, views, issues, status counts, the 5-op contract and permissions by role.
2. Run `read` against a named input set to get the resolved state.
3. Run `view` to get human-readable or agent-readable projections.
4. Contribute only by appending events, using `propose` or `bind-calc`.

## 9. Minimal agent contract (5 operations)

| Op | Command | Effect |
|---|---|---|
| `discover` | `sot.py discover [--role R] [--json]` | Orientation summary. Regenerates only the materialized index. |
| `read` | `sot.py read [id] --input-set S --role R --purpose WHY` | Resolved state or one object. Requires a role and a purpose, checks the permission, and returns a read receipt with `input_set_hash` and `log_head`. |
| `propose` | `sot.py propose --subject ID --role R --rationale WHY [...] [--dry-run]` | Appends a proposed event, `Preliminary` by default, with provenance and causal parents. |
| `bind-calc` | `sot.py bind-calc --id calc.X --input-set S --tool T --tool-version V --role R --rationale WHY [...] [--dry-run]` | Appends `calc.bound`, or `calc.run_recorded` with `--record-run`. Computes the hashes and sets the status to `Calculated` when a result is given. |
| `view` | `sot.py view NAME [--input-set S] [--role R]` | Renders a live projection of a named input set. |

Supporting commands: `validate`, `resolve`, `check-stale`, `project` (an alias of `view`), `materialize`, and `append` (for seeding).

Permissions are an advisory contract for cooperating agents, enforced by role name. They are not a security boundary. See `manifest.json → permissions_by_role`.

## 10. Role-play workflow (house test case)

1. The **architect** seeds the project, assemblies, requirement layers and `permit-basis-v0`, and defines the view specs.
2. The **homeowner** and **general contractor** contribute requirement layers through their own events, including declared overrides. Resolution shows which layer wins and why.
3. The **energy modeler** joins cold and runs `discover`. It then runs `read --role energy_modeler --purpose manual-j-load-prep` on `permit-basis-v0`, and `view view.agent_brief`. It fills missing inputs with `propose`, and records runs with `bind-calc --record-run`.
4. The **structural engineer** binds sizing calculations to the same or a later input set.
5. The **inspector** or **code official** moves checked facts to `Verified` with `status.changed`.
6. Scenario sets branch from a basis so options can be compared, each with its own bound calculations.

## 11. Using the architecture in any domain

None of the core machinery is specific to houses or to any other fixture:
- an append-only, hash-chained event log with provenance and causal links
- materialized state
- immutable, content-hashed named input sets
- layered normative requirements with explicit override resolution
- bindings to external deterministic engines, with staleness detection
- live projections defined by specs
- a five-operation agent contract

For another engineering domain, only these change: the entity `kind` vocabulary, the requirement layer names (for example regulation → standard → client → manufacturer), the renderers, and the external engines.

## 12. Known limits

The boundaries below were recorded for the original design. See [`docs/known-gaps.md`](docs/known-gaps.md) for the current list.

- Requirement comparison handles numbers and allowed sets. Nominal text values count as incomparable unless they are equal.
- Permissions are advisory.
- There are no geometry entities yet, so there are no plan or section renderers.
- Read receipts are returned to the caller but not logged.
- Schema files are documentation. `validate` enforces equivalent checks directly in stdlib code.

## Security Hardening (`v1.6.0`)

- **Signed checkpoints & external head anchors (`sot_pkg/signing.py`):** Because a lone store's SHA-256 hash chain can be rewritten and recomputed by anyone with write access, `sot.py checkpoint` supports HMAC-SHA256 signing using an out-of-store key (`--signing-key-file`, `SOT_SIGNING_KEY_FILE`, or `SOT_SIGNING_KEY`, recording only a 16-hex-char `key_id` fingerprint). `sot.py anchor export` writes a signed head anchor record outside the store (e.g., a separate git repo/tag, release asset, or host), and `sot.py verify --anchor <file>` replays the chain to detect history rewrites, truncation, or forks. Unsigned checkpoints warn rather than error for backward compatibility.
- **HTTP/SSE MCP auth (`sot_pkg/mcp_http.py`):** Bearer tokens are accepted strictly via `Authorization: Bearer <token>`; `?token=` is always rejected (`HTTP 401`) so tokens cannot leak into proxy or access logs. Browser `EventSource` clients exchange their Bearer token via `POST /mcp/events/ticket` for a 60 s, single-use, session-scoped ticket valid only on `GET /mcp/events?ticket=<ticket>`. See `SECURITY.md` for the full threat model.

## Governance Layer (`v1.7.0`)

- **Authority & hierarchy (`sot_pkg/governance.py`):** Declarative `authority_policy` (in `manifest.json` or `authority_policy_file`) maps `role × entity kind / subject / field pattern → allowed actions` (`assert`, `supersede`, `resolve_conflict`, `approve_change`, `waive_requirement`, `approve`, `baseline`, `read`) with `off | warn | enforce` modes, customizable `source_trust_tiers` for conflict-resolution suggestions, and per-role `read_scopes` in `context-pack --role`.
- **Change management & baselines:** Named frozen baselines (`baseline.created` event, `sot.py baseline create|list|drift`) pin `(seq, state_hash, entity_versions)` and optionally enable post-baseline `change_control`. Once active, revisions to controlled kinds/fields require an approved `change_request` (`sot.py cr create|assess|transition|list`, lifecycle `proposed → assessed → approved|rejected → implemented → verified → closed`) with computed downstream impact analysis (`sot.py impact`).
- **Requirements management & traceability:** First-class `requirement` entities support optional `statement`, `rationale`, `source` (document + revision), `req_status` (`draft|approved|superseded|waived`), `parent_id`, `allocations[]`, and `verification` (`method`, `status`, `evidence`), surfaced via `sot.py view traceability`.
- **Specified-value provenance, document register & suspect queue:** `field_provenance` compatibly adds `origin` (`specified|designed|calculated|measured|assumed`), `specifier`, `approver`, and `sources[].revision` / `clause`. Controlled `document` entities track revisions; revising a document or superseding a requirement deterministically flags downstream values, allocations, and verifications in `sot.py view suspect` until cleared by `sot.py confirm-suspect` (`suspect.confirmed` event) or revision.
- **Calc-bound requirements & calculated → specified handoff (`v1.7.1`):** Requirement constraints support `gte_ref`, `lte_ref`, `gt_ref`, `lt_ref`, and `eq_ref` referencing either another entity field or a live calc binding output (`{"binding": "<id>", "output": "<key>"}`), with optional `tolerance`. Stale or unrun bindings report `unverified (calc stale)` / `unverified (calc unrun)` rather than pass. When `recompute` changes a calc output, affected values surface in `view suspect` (`calc_requirement_violated` / `calc_basis_changed`) and `impact`. `propose --supersedes-calc <binding>:<output>` records the calc basis in `field_provenance.<field>.basis` so `view traceability` shows the full calculated → specified handoff.
- **Approvals:** Append-only `approval.recorded` sign-offs (`sot.py approve`) checked against `authority_policy`. See `docs/design/v1.7-governance.md` and `docs/governance-walkthrough.sh`.

## Governance Hardening (`v1.8.0`)

`v1.8.0` hardens the `v1.7.x` governance layer against real-world bypasses and lifecycle edge cases (25 cases closed from `docs/known-gaps.md`), with zero new dependencies:

- **Identity binding & fail-closed authority:** HTTP MCP `--principals-file` binds Bearer tokens to server-side `{actor, role}` principals and stamps `actor_assurance: token_bound` (`self_asserted` on CLI/stdio). Configured-but-missing/invalid policy files fail closed. Separation of duties blocks self-approval of CRs/waivers and self-resolution of conflicts. Optional HTTP `--audit-log` logs read/write access as JSONL.
- **Scoped change control & composable baselines:** CRs authorize only declared target fields (`cr create --fields` / `approved_fields`), overlapping open CRs are detected, rejected partial CRs flag cleanup in `view suspect`, and multiple active discipline baselines (`--discipline`, `--subjects`) compose rather than overriding each other. Optimistic concurrency via `--expected-version` / `--if-match` (opt-in `require_expected_version: enforce`).
- **Scoped operating-case waivers (`sot_pkg/waivers.py`):** First-class `waiver.granted` / `waiver.closed` events scoped to requirement version, operating/load `case` (`normal` / `max` / `upset`), target subject/field, pinned basis (calc binding + required/actual values + source revisions), linked `conditions[]` requirements, expiry, and mandatory `residual_risk`. Exposed via `sot.py waiver grant|close|list`, `view waivers`, `view traceability`, `view suspect`, and the `waiver` MCP tool (28 tools total in `v1.8.0`).
- **Fresh provenance & calc live currency:** Changed fields require refreshed `field_provenance` (warn + `stale_provenance` suspect by default; error under `require_field_provenance: strict`), and `protect_sourced_fields` validates `decision_ref` existence and blocks provenance-only downgrades. Calc bindings report `pinned_freshness` and `live_freshness` separately; live calc-bound requirements require live currency (`unverified (calc not current)`). Verifications flag on allocated-entity changes, parent requirement changes propagate to children (cycle-checked), and `impact` is transitive.

## Current v2.0-alpha Extensions (v2.0.0-alpha.1–v2.0.0-alpha.4)

The v2.0-alpha releases followed the v1.8.1 hotfix and added these experimental features:

- **Typed quantities:** values carry units, optional tolerance and uncertainty, with dimension checks and distinct absolute and delta temperatures.
- **Lifecycle stages and bi-temporal facts:** fields can hold coexisting stages, and events can record valid time separately from recorded time.
- **Write preflight:** `may-write` reports whether a role may write before the agent attempts it.
- **Foundation consolidation:** a single internal `FieldClaim` layer, governance policy stored in the event log, single-point read access control, and candidate claims that a different actor must confirm.
- **Artifacts, dynamic sets and idempotency:** content-addressed artifacts, dynamic set-query calculation bindings, cross-field ordering predicates, and `tx_id` retries.
- **MCP profiles:** `full` exposes 35 tools and is the default during alpha; `lean` exposes 10 tools.

See [`docs/paper.md`](docs/paper.md) and [`CHANGELOG.md`](CHANGELOG.md) for details.
