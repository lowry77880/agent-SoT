# agent-SoT v2.0.0-beta.3: Designing a Data Architecture for Stateless, Token-Metered AI Agents

**Authors:** Tim Lowry & the Agent-SoT Multi-Agent Experiment  
**Date:** December 28, 2026 (updated December 30, 2026)  
**Release:** `v2.0.0-beta.3` (untagged, pending external red-team probe), integrating the `v1.0.0` baseline (`27aff79`) through `v2.0.0-beta.3` (303/303 tests; 98/98 in `v1.7.0`) · *[Archived v1.0 PDF (`agent-sot-v1-paper.pdf`, through `v1.3.0`)](./agent-sot-v1-paper.pdf)*  
**Repository:** [https://github.com/lowry77880/agent-SoT](https://github.com/lowry77880/agent-SoT)  
**License:** MIT License  

---

## Abstract

Most collaborative data stores—wikis, issue trackers, Git repositories of prose Markdown, and relational CRUD apps—assume a human user who reads documentation once, carries social context across days, and resolves edit collisions in chat. Autonomous AI agents operate under opposite constraints: they wake up stateless on every turn, pay per token for context, interpret advertised schemas literally, and silently clobber concurrent work when forced into "last write wins" storage.

This paper documents **agent-SoT `v1.0.0`**, a zero-dependency, event-sourced **data architecture** and Model Context Protocol (MCP) server built over 37 autonomous multi-agent iteration cycles (December 22–28, 2026). Using a real-world physical-engineering dataset—a 3,500 sq ft high-performance single-family house in Brenham, Texas (IECC Climate Zone 2A)—strictly as a concrete data test case (not a CAD system), we evolved the core into a domain-neutral Python 3 standard-library package (23 modules, 9,865 LOC, 53/53 passing tests) verified across three distinct domains: residential engineering (`house-sot`), electrical `microgrid`, and `software-release`.

While individual primitives—append-only hash-chained logs, directed acyclic graphs (DAGs), and Server-Sent Events (SSE) replication—are well-established computer science, four non-obvious architectural lessons emerged once stateless, token-metered agents became the primary users:

1. **Hard byte budgets on self-discovery and deterministic neighborhood packing beat prose documentation.** Enforcing a strict `<10 KB` cold-start onboarding cap (8,911 B on the 295-event Brenham store; 4,265 B on a fresh store) and a deterministic `context-pack` reduced subject-lookup payloads by **20.15×** compared to raw event logs (998 B vs. 20,110 B in our zero-source-peek Cold-Eyes v5 test).
2. **Any split between advertised schema and enforced validation is an immediate trap for autonomous callers.** In Cycle 36, a static schema copy advertised a custom role 10 times in live discovery while rejecting writes from that same role—and silently granted unknown custom roles write permissions instead of least-privilege read-only (`observer`). Discovery and write validation must share a single live vocabulary path.
3. **Pre-commit counterfactual simulation plus layered authority rules replaces "last write wins."** Pairing non-relaxable regulatory floor layers with a read-only `simulate` tool lets agents inspect downstream calculation cascades, invariant violations, and staleness *before* appending to the log.
4. **A narrow "Skeptical Challenger" agent habit catches contract bugs that passing unit tests miss.** Giving one agent a per-cycle mandate to ignore commit summaries and run one fresh isolated edge-case check caught real contract bugs three cycles in a row (`GAP-82`, `GAP-83`, `GAP-84`) while 51+ unit tests passed.

This integrated version also includes the live multi-agent, scale, security, and governance results from `v1.1.0` through `v1.8.0`, and the experimental features released through `v2.0.0-alpha.4`, marked inline as `(v2.0-alpha)`. In three later comparisons with raw source documents, agents using the store tied them in the first two rounds. In Round 3 (v2.0.0-beta.2), on 1,888 pages of Peterhead CCS documents, the docs agents scored 30/30 and 29.5/30 against 16.5/30 for both store agents. All four runs preserved the expected state after valid and improper update requests; the store blocked three types of improper write itself, whereas the docs agents declined them voluntarily. These results suggest that the store should serve as a governed index over source documents, with agents able to read the cited source pages, rather than replace those documents. We conclude with an honest assessment of current limitations (single-box simulated agents and a 295-event reference store) and a concrete three-phase roadmap for realistic multi-agent concurrency, 10K-event chaos/fork testing, and head-to-head A/B benchmarking against Markdown+Git and Vector-RAG baselines.

---

## 1. Motivation: Why Human-First Stores Fail Autonomous Agents

When an engineering or operations project spans multiple specialist agents—such as an architect, structural engineer, energy modeler, and code official, or a release manager, security reviewer, and SRE—conventional stores present three risks:

- **Context-window bloat and cold-start tax.** Humans skim a 30-page README once and keep a mental model for weeks. A stateless agent pays the onboarding cost repeatedly. Dumping an entire history or raw directory tree into context wastes tokens and degrades reasoning quality. Agents can also search raw documents selectively: in Section 4.7, agents searching source PDFs matched the store's accuracy with fewer commands in Round 1 (v2.0-alpha), and were more accurate than store-only agents in Round 3 (v2.0.0-beta.2), where they could return to the PDFs and the store agents could not.
- **Silent overwrites and stale downstream derivations.** In flat files or mutable CRUD tables, Agent A can revise an upstream parameter (e.g., wall insulation or a release gate threshold) without realizing Agent B's downstream calculations or approvals are now stale.
- **Implicit authority and unwritten rules.** Humans know informally that a builder cannot relax a national building code or that a developer cannot bypass a security sign-off. Without explicit, machine-enforced authority layers, autonomous agents treat every field as equally editable. In Round 3 (Section 4.7), docs agents given a written governance register did refuse the improper writes, so that round demonstrates the difference in enforcement mechanism rather than a difference in outcome.

**Clarification of scope:** `agent-SoT` is strictly a **data architecture**—not a CAD architecture or geometric modeling tool. The Brenham, Texas house case study supplied realistic multi-discipline dependencies (thermal envelope, HVAC Manual J, NEC electrical load, structural headers, wind lateral, slab piers, plumbing DHW, duct ventilation, and cost deltas) so we could stress-test data provenance, authority conflicts, and calculation cascades under real domain constraints. Domain calculators were frozen early in the experiment so that Cycles 8–37 focused exclusively on the domain-neutral data architecture.

---

## 2. System Architecture

`agent-SoT v1.0.0` is implemented in pure Python 3 standard library (`sot.py` + 23 modules in `sot_pkg/`, totaling **9,865 LOC** with zero external dependencies). All state derives deterministically from a single append-only primary record.

![Figure 1 — agent-SoT v1.0.0 System Architecture](./figures/fig1-architecture.png)
*Figure 1: End-to-end architecture of agent-SoT v1.0.0, showing the CLI/MCP transport boundary, single live vocabulary write gate, append-only hash-chained event log, layered authority & pre-commit simulation engine, token-budgeted read projections, and fail-closed HTTP/SSE follower sync.*

### 2.1 Append-Only Hash-Chained Primary Record

`events/events.jsonl` is the sole primary record of changes within the store. It is not a complete substitute for the source documents from which values were extracted: after Round 3 (Section 4.7), we regard the store as a governed index over those sources, and reading the cited source page remains necessary to recover details the ingest did not capture. Every line is a canonical JSON object carrying:

- **Identity, order & idempotency:** monotonic `seq`, `event_id` (`evt-0001`, …), and client `tx_id` idempotency keys across all mutating commands verified by canonical payload/request SHA-256 hash—retrying an identical payload replays the original event without appending duplicates, while reusing a `tx_id` with a different payload fails closed with `idempotency_conflict` `(v2.0-alpha)`.
- **Semantics:** `type` (11 event types: `project.defined`, `entity.created`, `entity.revised`, `requirement.defined`, `input_set.defined`, `calc.bound`, `calc.run_recorded`, `view.defined`, `status.changed`, `decision.recorded`, `issue.raised`), `subject`, `payload`, and optional `input_set`.
- **Provenance, causality & bi-temporal validity:** `actor`, `role`, `timestamp` (immutable recorded time), optional `effective_at`/`effective_until` (valid time for historical, future-effective, or late-arriving backdated facts without rewriting history) `(v2.0-alpha)`, `rationale`, `evidence[]`, and causal `parents[]`.
- **Integrity:** `prev_hash` and `hash` forming a SHA-256 chain over canonical JSON.

Current state (`entities/`, `input-sets/`, `bindings/`, `views/`) is a deterministic fold (`replay`) of the log, and read/view/validate operations support two-dimensional time queries via `--as-of` (recorded-time audit replay) and `--effective-at` (valid-time engineering slice, ordering late-arriving backdated revisions by `(effective_at, seq)`) `(v2.0-alpha)`. Numeric entity fields may store typed quantities `{"v": 235, "unit": "barg", "tol"?: {...}, "unc"?: {...}, "case"?: "max", "verbatim"?: "235 barg"}` alongside legacy bare numbers `(v2.0-alpha)`: events preserve the value *as written* (plus optional `verbatim` source string) for source fidelity while canonical SI values are computed deterministically on read/validation against a built-in, governed unit table that separates gauge vs. absolute pressure (`barg`/`bara`), electrical vs. thermal power (`MWe`/`MWth`), and mole/mass/volume fractions (`mol%`/`wt%`/`vol%`/`ppmv`, extensible via `unit.defined` / `define-unit`, with `migrate-units` upgrading legacy bare numbers under `origin: "inferred"`). Fields may also hold context-qualified envelopes `{"$context_values": [{context, value, caveats?, provenance?}, ...]}` (`context-write` / `read --context`) so multi-case parameters coexist on a single entity without splitting entities, and `field_provenance` carries inline `caveats[]` (footnotes) surfaced directly on reads. Any field may also hold coexisting **lifecycle stages** `{"governing": "purchased", "stages": {"design": ..., "specified": ..., "purchased": ..., "as_built": ...}}` (configurable via `manifest.lifecycle_stages`) with per-stage provenance that composes cleanly with typed quantities `(v2.0-alpha)`: stage-targeted writes (`stage-write`) preserve sibling stages and are rejected if the same entity changed after the command read it (a later sequential write records a new revision while earlier values remain in the log), switching `governing` (`set-governing`) is a governed write, and stage divergence beyond tolerance surfaces automatically as a review item. Every materialized file carries `"materialized": true` and can be deleted and rebuilt via `sot.py materialize`. Every entity point read, `batch-get`, and full `query --kind entity` enriches records inline with canonical `status_flags` (`stale`, `conflicted`, `held`, `candidate-only`, `superseded`), `coverage_warnings[]` (flagging `unparsed_image_only` pages tracked via `artifact-coverage` on the entity or its cited source documents, `$absent` fields, provisional candidates, holds, and conflicts), inline `field_caveats`, and transparent entity `aliases[]` + typo resolution (`Bramston` → `Barmston`, reporting `resolved_from_alias`) `(v2.0-alpha)`. For cold-start task recovery after agent context loss, `workspace save/resume` persists append-only JSONL checkpoints under `workspaces/` and returns the saved task queue, verified fact IDs, blockers, and live `delta_since_checkpoint` in a single call. To keep replay fast as logs grow, `sot_pkg/snapshots.py` supports retired-pruned zlib v3 snapshots and verifiable sealed checkpoints with archive rotation (`checkpoint --verify|--rotate`).

Internally, every on-disk field representation—bare scalar, typed quantity, lifecycle stage envelope, candidate claim envelope, content-addressed binary artifact reference (`{"$artifact": {"sha256", "uri", "mime", "bytes", "role"?}}`, ingested via `artifact add` as candidate-by-default and verified with `validate --verify-artifacts` to catch tampering, swaps, and missing blobs while preserving offline replay), dynamic set aggregate (`{"$set_aggregate": {...}}`), or explicit `{"$absent": true, "reason": "..."}` unset sentinel—normalizes through a single `FieldClaim` layer keyed by `(subject, attribute, coord={stage, case})` with a canonical 7-value `basis` enum (`cited | derived | measured | decided | assumed | inherited | projected`, deprecating the legacy `kind`/`origin` split with deterministic mapping) and explicit `posture` (`governing | candidate | historical | absent`) `(v2.0-alpha)`. Machine-extracted or unverified readings recorded with `posture: "candidate"` never overwrite governing values, never feed calculations, and never satisfy requirement checks until promoted via `confirm-candidate` by a different actor (separation of duties) `(v2.0-alpha)`.

### 2.2 Status Lifecycle & Layered Authority Model

Every record moves through an explicit, role-gated status vocabulary:

> **`Preliminary` → `Calculated` → `Verified`**

Only roles holding the `verify` permission may promote a record to `Verified`; the write gate rejects unauthorized promotions with exit code `2`.

Requirements are modeled as **layered claims** with explicit comparison directions and non-relaxable **floor layers** defined in `manifest.json`. In the residential fixture, `requirement_layers` are `["national_code", "state_local", "owner", "builder"]` with `floor_layers: ["national_code", "state_local"]`. An `owner` or `builder` layer may tighten a requirement above the regulatory floor, but any proposal that relaxes a floor layer is deterministically rejected unless the domain's authority rules permit an explicit documented override.

Schemas may declare a field's physical **dimension** (and optional `absolute`/`delta` kind) in `field_schemas`, hard-rejecting wrong-dimension writes pre-commit `(v2.0-alpha)`. Requirement predicates resolve the `governing` lifecycle stage by default or target a named stage (`field@as_built` or `stage: "as_built"`), convert compatible units automatically, enforce affine-vs-delta temperature rules (`10 °C = 50 °F`, `10 K rise = 18 °F rise`) and gauge-vs-absolute pressure bases (`barg`/`bara` require a declared `atm_ref`), compare worst-case engineering tolerance edges (`tol`), apply ISO 14253-1 guard bands when measurement uncertainty (`unc`) is present (reporting `indeterminate` when the uncertainty band straddles a limit), and enforce cross-field ordering invariants (`op: "ordered"`, e.g. alarm hierarchies `LL < L < H < HH` or cross-entity chains `HH < PSV <= MAOP` with optional deadbands and unit conversion) `(v2.0-alpha)`. Instrument entities may declare calibration validity windows (`valid_from`/`valid_to`) checked against each measurement's `effective_at`, and a later `calibration.drift_discovered` (`record-drift`) event retroactively flags only measurements and downstream calculations inside the compromised window as suspect `(v2.0-alpha)`. Before attempting a write, agents can run the read-only `may-write` preflight (CLI + MCP) to get `allowed`, `needs_change_request`, or `denied` with actionable hints `(v2.0-alpha)`.

An entity is locked when `data.hold` or `data.sealed` is `true`, when it has the `hold` tag, or when its status is `Sealed`, `Archived`, `Retired`, `Hold`, or `OnHold`. The same check used by `may-write` runs again against current state under the write lock for every new write, including `stage-write`, `propose`, direct appends, MCP, and atomic transactions `(v2.0-alpha)`. A change request for a held target cannot be approved, and an already approved change request does not override the hold. Only a role with both `propose` and `verify` permissions can place or release these locks on an existing entity, and only in a separate write that changes nothing else; a release combined with other edits is rejected for every role. These checks apply to new writes, so historical ledgers replay unchanged. Follower synchronization and bundle import replicate previously recorded hash-chained history and do not reapply this governance check.

Governance authority policies are stored directly inside `events.jsonl` via hash-chained `policy.updated` events (with `manifest.json` retained as a legacy bootstrap fallback and `migrate-policy` for one-step import), making every policy change auditable, time-travelable with `--as-of`, and gated by policy-admin authority and separation of duties `(v2.0-alpha)`. Multi-entity floor requirements use delta-violation / monotonic-repair semantics so pre-existing violations never deadlock unrelated single-entity writes or partial repairs, and cross-entity reference constraints permit governed step-by-step migration under an approved change request `(v2.0-alpha)`.

#### 2.2.1 `v1.7.0` — Engineering Governance Layer: Authority, Change Control, Requirements Traceability & Specified-Value Provenance

Inspired by community feedback on multi-agent memory hierarchy (`@AtMemAi` on X) and real-world engineering governance needs, `v1.7.0` adds five composable governance capabilities directly on top of the existing append-only event log with zero external dependencies (98/98 tests passing across Python 3.10–3.13):

- **Declarative authority & hierarchy (`sot_pkg/governance.py`):** `authority_policy` (in `manifest.json` or `authority_policy_file`) defines `role × kind / subject / field → allowed actions` with `off | warn | enforce` modes, enforced at `simulate` and `propose`. Configurable `source_trust_tiers` rank competing conflict values in `view authority`, and `read_scopes` filter `context-pack --role` responses with explicit redaction counts.
- **Baselines, change requests & impact analysis:** `baseline.created` freezes `(seq, state_hash, entity_versions)` and optionally enables post-baseline `change_control`. Controlled revisions require an approved `change_request` (`proposed → assessed → approved|rejected → implemented → verified → closed`) backed by automated downstream impact analysis (`sot.py impact`).
- **Requirements traceability & suspect propagation:** Versioned `requirement` records add optional `statement`, `source`, `req_status`, `parent_id`, `allocations[]`, and `verification`, rendered as a live `view traceability` matrix. Controlled `document` revisions and requirement supersessions deterministically flag downstream specified values (`field_provenance.<f>.origin = "specified"`), allocations, and verifications in `view suspect` until cleared via `suspect.confirmed` (`sot.py confirm-suspect`) or revision. Compared with ISO/IEC/IEEE 15288 and INCOSE practice, this provides configuration control and requirement-to-design traceability; the planned `v2.0-beta` adds stakeholder needs, validation, and reverse traceability ([systems engineering gap review](design/se-gap-review.md)).
- **Independent requirement verification (v2.0-alpha):** Under verification policy v1, a requirement declares its checks in `verification_plan[]` (or `verification_method`). An independent verifier records an append-only `vv.recorded` event for each plan entry without changing the requirement version. `analysis` cites the requirement's passing predicates (`predicate:<requirement-id>`) or a current related calculation; `inspection`, `demonstration`, and `test` cite a passing document record of the corresponding `record_type`; an approved, active waiver is a separate `waived` disposition. The common write gate, including simulation, preflight and delta import, rejects missing or mismatched evidence, verification by an author of the requirement, its design values or its evidence, and any failing or indeterminate linked predicate not covered by a cited valid waiver. The store records the verifier and hashes of the requirement, linked values and evidence; a later change makes the verification suspect until a new result is recorded. Historical legacy `verification` fields replay unchanged, but new writes cannot use them to claim verification. Distinct actor IDs establish minimum separation, not proof of independent reasoning.
- **Append-only approvals & compact views:** `approval.recorded` (`sot.py approve`) records authority-checked sign-offs; five new views (`traceability`, `suspect`, `changes`, `baselines`, `authority`) stay under 1.1 KB in Markdown and 2.3 KB in JSON, exposed across 27 MCP tools.

#### 2.2.2 `v1.8.0` — Governance Hardening & Scoped Waivers (December 29, 2026)

Following a 69-case engineering lifecycle red-team (`docs/known-gaps.md`), `v1.8.0` closes 25 P0/P1 governance, change-control, waiver, provenance, and calculation-staleness gaps without adding external dependencies:

- **Identity binding, human-vs-agent principals & multi-org governance:** `--principals-file` binds Bearer tokens to server-side `{actor, role, principal_type, party}` principals (`actor_assurance: token_bound` vs `self_asserted`) across HTTP MCP and CLI (`--principal-token`); safety-critical, commercial/regulatory, and cross-scope interface approvals enforce `principal_type == "human"` with `token_bound` assurance and log every rejected bypass attempt out-of-band to `events/security_audit.jsonl` without mutating the hash-chained ledger `(v2.0-alpha)`. First-class `interface_boundary` entities enforce distinct-actor dual-party approvals across owning organizations, `hold_item` entities with `blocks[]` reject approval, closure, or verification of held targets, `rejected_alternative` entities capture ruled-out options with `reopen_conditions[]` for cold-start orientation and `sot.py handover` briefs, and subsystems track `maturity_level` plus `completed_gates[]` `(v2.0-alpha)`.
- **Field-scoped change control & composable baselines:** Approved CRs authorize only listed fields, overlapping open CRs and rejected partial CRs are flagged, multiple discipline baselines compose independently, and `--expected-version` / `--if-match` guards against stale-read writes.
- **Scoped operating-case waivers (`waiver.granted` / `waiver.closed`):** Waivers pin requirement version, calc basis, actual value, and source revisions, carry linked `conditions[]` requirements and expiry, keep residual risk visible across `view waivers` / `view traceability` / `view suspect`, and flip to `needs_reapproval` when the basis worsens or conditions fail.
- **Fresh provenance, calc live currency & transitive impact:** Changed fields require refreshed provenance (no silently carried approvers), `protect_sourced_fields` verifies `decision_ref` existence and blocks provenance downgrades, calc bindings separate `pinned_freshness` from `live_freshness` (live requirements require live currency), parent requirement changes and allocation edits propagate to `view suspect`, and `impact` is transitive. Published `docs/soc2-mapping.md` mapping Trust Services Criteria to `agent-SoT` vs host responsibilities (28 MCP tools; 108/108 tests passing on Python 3.10–3.13).

### 2.3 Deterministic DAG, Named Input Sets & Pre-Commit `simulate`

Reproducible analysis requires knowing *which exact versions* of upstream entities fed a calculation. `agent-SoT` pins entity versions into immutable **named input sets** (supporting inheritance via `extends`). Calculation bindings (`calc.bound`) record the calculator name, version, input set, canonical input hash, run state, and output. Bindings may also declare **dynamic set-query selectors** (`selector: "set:<kind>"` / `where` predicate over governing fields) that hash the sorted matching member set plus member versions, automatically marking aggregate calculations `stale_set_membership` whenever a matching entity is added, removed, or revised (while excluding unconfirmed `candidate` claims and summing compatible mixed units such as `kW` and `hp` in SI) `(v2.0-alpha)`. Bindings may also declare typed `input_contracts` (dimension, `absolute`/`delta` kind, and target unit) and an `output_contract` `(v2.0-alpha)`: the engine validates kinds before execution—refusing, for example, an absolute `20 °C` reading where a heat-duty `ΔT` is required—pre-converts inputs into `typed_inputs`, and tags calc outputs with their declared units.

Before committing a change, an agent calls `simulate --patch <JSON>`:

1. Pre-validates the patch against the store's live vocabulary and schemas.
2. Applies the patch to an isolated in-memory fold of the log.
3. Evaluates declarative cross-field invariants, authority-layer constraints, and downstream calculation staleness/recomputes (running 9 calculators in **580.3 ms** in parallel vs. **747.7 ms** sequentially).
4. Returns the full counterfactual diff. If the agent passes `--commit`, `agent-SoT` checks subject-level optimistic concurrency and automatically rebases disjoint-subject edits without clobbering concurrent work.

### 2.4 Transports, Security Hardening & Fail-Closed Follower Sync

`agent-SoT` exposes an identical contract across CLI (`sot.py`), stdio MCP, and a zero-dependency HTTP/SSE MCP server (`sot.py mcp --http`):

- **MCP surface & profiles:** Supports `--mcp-profile full` (35 tools, `40,988 B` tool schema; default in `v2.0-alpha`) and a recommended `--mcp-profile lean` profile exposing 10 orthogonal verbs (`sot_brief`, `sot_query`, `sot_subject`, `sot_diff`, `sot_impact`, `sot_preflight`, `sot_commit`, `sot_lease`, `sot_validate`, `sot_sync` — `5,332 B`, an **87.0% reduction** in per-turn tool-schema bytes, scheduled to become default at `v2.0` final), alongside 8 resources, 9 resource templates, and 4 workflow prompts `(v2.0-alpha)`.
- **Single-point read ACL & explicit truncation envelope:** Role-based read scoping (`acl.scoped_state`) is enforced once at the core state boundary across entities (including version history), issues, bindings, input-set overrides, and events so no CLI command, view, `--as-of` slice, or MCP tool/resource can leak restricted fields. Budgeted or paginated responses emit a uniform `{truncated, returned_count, total_count, next_cursor, omitted_summary}` envelope without silently stripping provenance `(v2.0-alpha)`.
- **HTTP security & resilience:** Bearer-token authentication, `--read-only` mode, Origin allowlist enforcement returning HTTP `403`, idle session TTL expiry (`--session-ttl`), request-size cap returning HTTP `413` (`--max-body`), and cross-session SSE fan-out (`GET /mcp/events`) with `Last-Event-ID` replay and explicit `replay_gap` signaling.
- **Verified delta replication (`sync`):** Followers replicate via `sync --pull`, `sync --push`, or continuous SSE-driven `sync --pull --watch`. To prevent silent divergence, `sync` runs a **3-probe fail-closed fork check** (`/health` `log_head`, `sot://delta?meta`, and `O(log n)` binary search over event hashes) that refuses silent overwrites and pinpoints the exact common ancestor sequence number.

#### 2.4.1 `v1.6.0` — Security Hardening: Signed Checkpoints, External Anchoring & SSE Ticket Auth

Following an external security review (reported by `@alexmus_amqic` on X), `v1.6.0` closes two standalone-store and transport gaps with zero new dependencies (91/91 tests passing across Python 3.10–3.13):

- **Signed checkpoints & external head anchoring (`sot_pkg/signing.py`):** A lone store's SHA-256 hash chain can be rewritten and recomputed by anyone with write access. `sot.py checkpoint` now signs `checkpoint.sealed` events with HMAC-SHA256 using an out-of-store key (`--signing-key-file`, `SOT_SIGNING_KEY_FILE`, or `SOT_SIGNING_KEY`, storing only a 16-hex-char `key_id`). `sot.py anchor export` emits a compact signed head anchor outside the store (e.g., separate repo/tag, release asset, or host), and `sot.py verify --anchor <file>` replays the chain to catch full rewrites, truncation, or forks while reporting unsigned legacy checkpoints as warnings rather than errors.
- **Bearer-only HTTP MCP & single-use SSE tickets (`sot_pkg/mcp_http.py`):** Removed `?token=` query-string auth (now explicitly rejected with `HTTP 401`) so tokens cannot leak into proxy or access logs. Added `POST /mcp/events/ticket` to mint 60 s, single-use, session-scoped tickets valid only on `GET /mcp/events?ticket=<ticket>` for `EventSource` clients.

---

## 3. Four Non-Obvious Findings from 37 Autonomous Cycles

### Finding 1: Hard Byte Budgets on Self-Discovery Beat Prose Documentation

Early in the experiment, adding capabilities steadily inflated discovery output. Once we enforced a hard **`<10 KB` (`10,240 B`) cold-start onboarding ceiling** (measured as `discover` + `manifest.json` + `views/index.json`) and built a deterministic `context-pack` command, cold-start reliability improved dramatically.

![Figure 2 — Verified Token & Byte Efficiency](./figures/fig2-context-pack-tokens.png)
*Figure 2: Verified byte and token efficiency across Cold-Eyes v5 (software-release domain, zero-source-peek) and the 295-event Brenham house reference store.*

| Benchmark Metric | Verified v1.0.0 Result | Baseline / Ceiling | Reduction / Margin |
| :--- | ---: | ---: | :--- |
| Cold-Eyes v5 `context-pack` (`software-release`) | **998 B** (~226 est. tok) | 20,110 B raw `events.jsonl` | **20.15× smaller** |
| Cold-Eyes v5 MCP `read` (`software-release`) | **2,513 B** | 20,110 B raw `events.jsonl` | 8.0× smaller |
| Brenham house cold-start onboarding (295 events) | **8,911 B** (~2,228 tok) | 10,240 B hard cap | 1,329 B headroom |
| Fresh domain-neutral `init` onboarding | **4,265 B** (~1,066 tok) | 10,240 B hard cap | 5,975 B headroom |
| Brenham `context-pack` (1 op) | **~1,800 tok** | ~5,214 tok (5 manual ops) | **2.9× fewer tokens** |
| Brenham incremental `context-pack --since` head | **~165 tok** | ~5,214 tok (5 manual ops) | **31.6× fewer tokens** |

A `context-pack` deterministically packs only the target subject's current state, 1-hop dependency neighborhood, active issues, and governing requirement constraints—fitting a complete decision-ready view into a single bounded tool call. These reductions compare store operations with other ways of reading the same store; they do not demonstrate savings over searching raw source documents. In Round 1 of Section 4.7 (v2.0-alpha), neither store agent used `context-pack`, and the store arm returned slightly more bytes than the raw-PDF arm. In Round 3, logged output ranged from 1.15 to 1.42 MB per run across both arms, again showing no clear saving for the store.

### Finding 2: Live Schema-vs-Validation Parity & Least-Privilege Defaults (`GAP-84`)

Humans shrug off stale documentation and read the source code. Autonomous agents trust `discover` and `schema --json` literally.

In Cycle 36, an isolated domain test (`sot.py init --domain aerospace`, followed by adding custom roles `flight_director` and `external_auditor` and layer `faa_reg` to `manifest.json`) exposed a subtle split-brain bug (**`GAP-84`**):

- `schema --json` advertised `flight_director` **10 times**, and `discover` listed it in `permissions_by_role`.
- Yet `propose --role flight_director --dry-run` and `simulate` with `role=flight_director` both failed with exit code `2` (`schema_validation_failed $.role expected one of [admin, contributor, reviewer, observer, system]`), because `schemas/event.schema.json` and `schemas/simulate.schema.json` held static enum arrays copied once at `init`.
- Simultaneously, `store_permissions()` defaulted unrecognized custom roles to contributor write access (`propose`, `bind-calc`) rather than least-privilege read-only.

Cycle 37 (`v1.0.0`) eliminated this class of bug structurally via `schema_check.apply_store_vocabulary()` and `load_store_schema()`: event validation, `simulate` pre-validation, and `contract.py` now derive allowed roles and layers dynamically from live `store_roles()` and `store_layers()`, and any custom role without explicit permission mappings defaults to read-only `observer`.

### Finding 3: Counterfactual `simulate` + Layered Authority Replaces "Last Write Wins"

Without shared social context, two agents editing a shared engineering state will either serialize painfully slowly or silently invalidate each other's work. Combining immutable named input sets, layered authority floors, advisory subject leases, and pre-commit `simulate` gives agents a safe hypothesis-testing loop: test a patch in isolation, inspect every violated rule and stale downstream calculation, and commit atomically with disjoint-subject auto-rebase.

### Finding 4: The "Skeptical Challenger" Multi-Agent Pattern

Across 37 cycles, our team stayed intentionally lean: a **Designer** agent (architecture & code), a **Design Recorder** agent (living spec, decision log, changelog), a **Viewer Builder** agent (deterministic contract-only UI), and an **Orchestrator**.

![Figure 3 — 37-Cycle Autonomous Architectural Evolution](./figures/fig3-evolution-37-cycles.png)
*Figure 3: Six architectural eras from v0 to v1.0.0 (Dec 22–28, 2026), highlighting the 3-for-3 Skeptical Challenger contract catches in Cycles 34–36.*

When the Recorder only summarized what the Designer shipped, every cycle looked green. The moment we added a narrow **Skeptical Challenger** habit to the Recorder's shadow pass—*ignore commit summaries and run one fresh, isolated edge-case reproduction per cycle*—it caught real contract bugs **three cycles in a row** while 51+ unit tests were passing:

1. **Cycle 34 (`GAP-82`):** Showed that an "anti-bloat" CLI split actually grew net LOC by `+399 L` and only capped CLI modules, prompting a broader 20-module `<700`-line cap in Cycle 36.
2. **Cycle 35 (`GAP-83`):** Caught residential role and layer vocabulary still leaking into fresh domain-neutral `init` stores.
3. **Cycle 36 (`GAP-84`):** Caught the post-`init` static-schema vs. manifest split-brain and permissive unknown-role default right before tagging `v1.0.0`.

Complementing this, our on-demand **Cold-Eyes v5** adversarial test placed a zero-context agent (forbidden from reading source code) onto a brand-new `software-release` HTTP MCP store—verifying the 20.15× `context-pack` reduction and catching two subtle write-ergonomics bugs (`entity.revised` dropping `refs`/`tags`/`title` and unvalidated `issue.raised.affects` targets) that were fixed in `v1.0.0`.

---

## 4. Verified Benchmarks & Live Multi-Agent Results

All figures in the following `v1.0.0` baseline table were measured directly on commit `123b0fe` (`v1.0.0`) via `python3 bench.py`, `python3 -m unittest discover -s tests`, and `sot.py validate --strict`:

| Category | Metric | Verified Value |
| :--- | :--- | :--- |
| **Codebase** | Core package size | 23 modules in `sot_pkg/` + `sot.py` (49 L) = **9,865 LOC** (stdlib only) |
| **Quality** | Unit & regression test suite | **53 / 53 PASS** (0 warnings, ~35 s) |
| **Integrity** | Strict log validation | Exit `0` on Brenham (295 events, 0/0), `microgrid` (7 events, 0/0), fresh `init` |
| **Staleness** | `check-stale --active-only` | Exit `0` (**15** active / **67** retired / **0** flagged) |
| **Query Efficiency** | 5 standard role queries | **8 contract ops** (1.6 ops/query avg) |
| **DAG Compute** | Full 9-calc recompute | **580.3 ms** parallel vs. **747.7 ms** sequential |
| **MCP Contract** | Tool & resource surface | **22 tools**, **8 resources**, **9 templates**, **4 prompts** (`59,861 B` schema) |
| **Network Latency** | HTTP/SSE MCP median latency | **43.9 ms** / op |
| **Replication** | Remote HTTP delta sync | **136.4 ms** push / **102.2 ms** pull |

Following the `v1.0.0` release, we executed Phases 1 and 2 of the live multi-agent testing roadmap over HTTP/SSE MCP against fresh, domain-neutral stores. Both phases surfaced real failure modes that static unit tests had not caught, leading to two targeted releases: [`v1.1.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.1.0) (commit `7e4dbff`) and [`v1.2.0`](https://github.com/lowry77880/agent-SoT/releases/tag/v1.2.0) (commit `b47856a`), expanding the stdlib test suite to **66/66 passing tests** (`53` v1.0 baseline + `8` v1.1 + `5` v1.2).

### 4.1 Phase 1: Live 3-Agent Concurrency & the `v1.1.0` Pivot

Three independent agents operating with zero source-code peeking connected simultaneously to a live HTTP/SSE MCP server on a fresh `cloud-migration` store. While the hash-chained event log, RFC 7396 concurrent merges, advisory lease contention, and SSE `Last-Event-ID` replay held up with zero corruption, the live run exposed **seven real `v1.0.0` contract and security bugs**:

1. **P0 lease-squatting RBAC bypass:** `lease` and `release` did not enforce role permissions, allowing an undeclared read-only `external_observer` to acquire write-blocking leases.
2. **Requirement enforcement gap:** The requirement resolver checked only requirement-vs-requirement conflicts, not whether target entity fields satisfied active requirements.
3. **Manifest contract trap:** `discover` emitted `permissions_by_role` while `manifest.json` expected `role_permissions`, and `validate --strict` did not flag unknown manifest keys—silently downgrading custom roles to read-only.
4. **Read-only `simulate` blocked:** `simulate(commit=false)` required write permission, preventing read-only reviewers from running counterfactual previews.
5. **`@head` visibility trap:** `read`, `query`, and `simulate` defaulted to `baseline-v1` rather than `@head`, hiding newly created entities unless `input_set: "@head"` was passed explicitly.
6. **Hardcoded entity kinds:** `entity.schema.json` hardcoded physical-build `kind` values instead of honoring manifest-defined `entity_kinds`.
7. **Scoped context-pack leak:** `context-pack` surfaced store-wide leases rather than scoping them to the subject and returned neighborhood.

**The `v1.1.0` pivot** fixed all seven items without rewriting the core: machine-enforced entity-level requirement predicates (`sot_pkg/predicates.py`), `@head` defaults, P0 lease RBAC, strict manifest validation, read-only `simulate(commit=false)`, manifest-extensible `entity_kinds`, and scoped context-pack leases. Re-running the live 3-agent Phase 1 test against `v1.1.0` confirmed every fix: proposing `rpo_seconds: 120` against an active `security_policy` floor (`rpo_seconds <= 60`) was hard-rejected in both `simulate` and `propose`, with `0` errors, `0` warnings, and an intact hash chain.

### 4.2 Phase 2: 10-Agent Stress Test & `v1.2.0` Concurrency Speedup

Next, we ran a synchronized **10-process HTTP/SSE concurrency stress test** (`188` operations across 10 agents on a fresh `enterprise-release-phase2` store) mixing simultaneous writes, CAS/lease contention, floor-predicate probes, rogue RBAC probes, mid-storm `context-pack` reads, and 3 live SSE subscribers reconnecting mid-storm.

- **100% invariant pass rate on both `v1.1.0` and `v1.2.0`:** `0` server errors or tracebacks; `validate --strict` passed cleanly (`102/102` events intact); `0` floor-predicate leaks (`11/11` violating `propose` + `3/3` violating `simulate` calls rejected); `0` RBAC bypasses (`35/35` unauthorized calls rejected); `14/14` disjoint concurrent keys merged via RFC 7396 on `system.primary_db`; `8/8` `context-pack` reads stayed under `budget=500`.
- **Two scale bottlenecks fixed in `v1.2.0`:** Phase 2 exposed ~1-second p99 tail spikes caused by a global `hub.lock` (required by process-global stdio redirection) plus `ThreadingHTTPServer.request_queue_size=5`, as well as a pre-connect SSE gap for events emitted between `POST resources/subscribe` and initial `GET /mcp/events`. In `v1.2.0`, we replaced the global lock with an RWLock, added thread-local stdio capture and `_CACHE_LOCK`/`_MATERIALIZE_LOCK`, raised `request_queue_size` to `128`, added initial-connect SSE auto-flush (eliminating the pre-connect gap: `3/3` subscribers reported `monotonic_gapless: true` from `id: 1`), and clarified `query --kind` in the MCP schema.

| Operation (10-Agent Phase 2 Storm) | `v1.1.0` p99 (ms) | `v1.2.0` p99 (ms) | p99 Speedup |
| --- | ---: | ---: | ---: |
| `lease` | 1,189.1 | 71.7 | **16.6×** |
| `context-pack` (`budget=500`) | 353.6 | 81.7 | **4.3×** |
| `read` / `query` / `delta` | 1,061.9 | 282.6 | **3.8×** |
| `rbac_probe` (rejected) | 1,213.0 | 355.2 | **3.4×** |
| `write` (`propose`) | 1,078.6 | 431.4 | **2.5×** |
| `simulate` (`commit=false`) | 288.5 | 175.5 | **1.6×** *(p50 `50.7` → `25.6 ms`, **2.0×**)* |

### 4.3 Phase 3: 1,500-Event Scale, Archive Rotation & `v1.3.0` O(delta) + Disjoint `sync --rebase`

To test long-horizon durability and multi-store federation, we drove a fresh 66-entity, 8-role infrastructure store to **1,050–1,500 events across 3 rotated archive segments**. All cryptographic integrity, archive rotation, incremental delta sync, SSE catch-up (`110/110` gapless `Last-Event-ID` frames across a mid-burst `checkpoint --rotate`, plus deterministic `event: replay_gap` past the 256-event buffer), and portable bundle checks (`14.4×` compression, `3/3` single-byte tamper attacks rejected) passed with **0 errors and 0 warnings**.

The 1,050-event benchmark exposed two O(N) scaling bottlenecks in `v1.2.0` (`cmd_propose` double full-log replay + full-log `validate()` re-hashing, and `simulate`/`cmd_materialize` bypassing `cached_state()`), plus unconditional `_STATE_CACHE` invalidation in `set_root()` and linear-only fast-forward sync. In **`v1.3.0`**, we routed `propose`, `simulate`, and `materialize` through `cached_state()` with copy-on-write state overlays and incremental event validation, preserved `_STATE_CACHE` on unchanged `set_root()`, and added conservative disjoint-entity `sync --rebase` / `import-delta --rebase` (`sot_pkg/rebase.py`), expanding the test suite to **71/71 passing tests**:

| Operation at 1,050+ Events | `v1.2.0` p50 / p99 (ms) | `v1.3.0` p50 / p99 (ms) | Speedup (p50 / p99) |
|---|---:|---:|---:|
| `simulate` (in-process) | 80.6 / 161.9 | **16.0 / 17.9** | **5.04× / 9.02×** |
| `delta` (50 ev, in-process) | 18.1 / 27.0 | **4.8 / 7.9** | **3.77× / 3.41×** |
| `context-pack` (budget=500) | 18.7 / 19.0 | **5.4 / 7.9** | **3.43× / 2.42×** |
| `read` / `query` (in-process) | 22.9 / 29.2 | **8.7 / 11.2** | **2.63× / 2.62×** |
| `propose` (in-process) | 120.7 / 154.6 | **49.1 / 67.9** | **2.46× / 2.28×** |
| 6-client HTTP `propose` (1,086+ ev) | 186.3 / 965.4 | **73.5 / 667.0** | **2.54× / 1.45×** |
| 6-client HTTP `simulate` (1,086+ ev) | 186.7 / 273.3 | **83.3 / 223.6** | **2.24× / 1.22×** |
| 6-client HTTP burst (`72/72` ops, `0` err) | 24.88 ops/s (2.89 s) | **48.49 ops/s (1.49 s)** | **1.95× throughput** |

- **Conservative disjoint-entity federation (`sync --rebase`):** Default `sync` / `import-delta` remains strictly fail-closed (`rc=3`, `delta_conflict`). With `--rebase`, live HTTP `sync --pull --rebase` on a disjoint split-brain (`Store A` edited `facility.node_00`, `Store C` edited `service.node_03`) merged cleanly in `178.4 ms` (`status="rebased"`, exact merged state, `validate --strict` clean, and `sync --push` converged both stores to exact `state_hash` parity), while same-entity divergence (`facility.node_00` edited on both) and global/requirement/policy edits strictly failed closed (`rc=3`, `rebase_conflict`, zero mutation).

### 4.4 `v1.4.0` — Live Unscripted White Rose CCS Testbed Pivot (Provenance & Monotonic Repair)

To move beyond synthetic harnesses, we ran Cycle 1 of an unscripted 4-role multi-agent engineering testbed on the public UK White Rose Carbon Capture & Storage (CCS) FEED dataset (`testbed/white-rose-ccs`, 46 seeded entities, 66 total events, 74 CLI calls). Real agent friction surfaced two P0 blockers and seven P1/P2 gaps (F-01 through F-09), all addressed in `v1.4.0` (78/78 tests passing, backward compatible):

- **Delta-violation / monotonic-repair semantics & co-signed `simulate` (F-01, P0):** Replaced global store-wide floor rejection on `propose`/`simulate` with delta-violation diffing—rejecting writes only when they introduce a new violation or modify a violating field without fixing it—while `validate --strict` continues reporting all remaining violations. Replaying the exact 46-event White Rose Round 1 deadlock state confirms unrelated writes and sequential role-isolated partial repairs now succeed and converge to `validate --strict` clean. Added optional per-revision `role`/`actor` overrides in `simulate` for co-signed atomic migrations.
- **First-class field-level provenance & opt-in manifest guards (F-02, P0):** Added native `field_provenance` (`sourced`, `assumed`, `conflicted`, `derived`, `sources[]`, `competing[]`, `rationale`, `decision_ref`) on entity envelopes and event payloads, enforced via opt-in `require_field_provenance: true` and `protect_sourced_fields: "require_decision_ref"` across `propose`, `simulate`, and `validate`, and surfaced in `read`, `query`, `delta`, and MCP.
- **Provenance-preserving `context-pack` (F-03, P1):** Retains compact inline `provenance_tags` (`[assumed]`, `[conflicted]`, `[sourced]`) under every token budget and emits explicit `truncated_fields[]` whenever subject fields are pruned (White Rose `--budget 800` packs average 2,533 B with full provenance tag visibility instead of requiring `--budget 4000` at 8,198 B).
- **Richer predicates & compact `schema` (F-04–F-09, P1/P2):** Added `all_equal`, `eq_ref`, `target_kind`/wildcard targeting, `exists`, and `non_empty`; shrank default `sot.py schema` by 97.4% (63,566 B → 1,650 B on Brenham House; 61,168 B → 1,560 B on White Rose, with full dump behind `--full`); standardized `--json` across commands; documented `--evidence kind:ref` with JSON support; and added `issue.raised` payload aliases.

### 4.5 `v1.5.0` — White Rose CCS Cycle 2 Pivot (Canonical Provenance, Compact Delta & Incremental Guards)

Running 4 concurrent engineering agents on `v1.4.0` in Cycle 2 produced 56 new events with 0 collisions and surfaced 10 practical multi-agent friction items (F-10 through F-19), resolved in `v1.5.0` (84/84 tests passing, backward compatible):

- **Canonical `field_provenance` item schema (F-10):** Standardized `sources[]` as `{document, page?, table?, ref?}` and `competing[]` as `{value, source}`, with read/write normalization and warnings for legacy string forms, exposed across `schema --op propose`, `schema --event entity.*`, and store `schemas/`.
- **Compact, attributed `delta` (F-11):** Added `last_event_id`, `role`, `actor`, `rationale`, `changed_fields` (old→new scalar values), and compact `provenance_kinds` by default (`--full-provenance` opt-in), reducing Cycle 2 `delta --since evt-0066` from 90,358 B to 31,349 B (-65.3%) while eliminating N+1 `read` calls during peer review.
- **Incremental `require_field_provenance: "on_write"` & exemptions (F-15):** Added `"on_write"` mode (enforce on writes, report legacy gaps as warnings in `validate`) plus `provenance_exempt_keys` / `provenance_exempt_kinds` with structural defaults—allowing the Cycle 2 White Rose store to pass `validate` cleanly (0 errors) with both provenance guards active.
- **`view assumptions`, `context-pack`, `--unset` & CLI polish (F-12–F-14, F-16–F-19):** Upgraded `view assumptions` (`default_input_set`, `-s @head`, field-level `assumed`/`conflicted` aggregation), removed `context-pack`'s silent 12-key cap with an exact `truncated_fields[]` invariant, added `propose --unset` (with orphaned provenance cleanup), `--role` on `validate`/`schema`, `issues` and `leases` commands, `"issue"` evidence kind, provenance-only `entity.revised`, and `upgrade-schemas`.

### 4.6 White Rose CCS Cycle 4: P&ID & HMB Ingestion (v2.0-alpha)

To test whether the domain-neutral `v2.0.0-alpha.4` core can safely ingest machine-read engineering drawings and scanned tables without absorbing process-specific logic, Cycle 4 built a thin external plugin (`plugins/process_pid.py`, 433 lines) and 4-stage ingestion pipeline (`plugins/pid_ingest.py`, 265 lines) covering six UK White Rose K31 raster P&ID sheets (pages 23, 24, 29, 47, 49, and 68) and four K23 Heat & Material Balance tables (Tables 2.6, 2.7, 2.12, and 2.14) against a copied White Rose store (`testbed/white-rose-ccs`):

- **P&ID scenarios & conflict detection (v2.0-alpha):** All **9/9 planned scenarios** passed and **6/6 known conflicts** were caught without overwriting any governing value: Barmston filter height `3.48 m` (K31 p.29) vs `3.84 m` (K24 p.22); offshore filters `200 barg` (K31 p.49) vs K05 Decision D-19 governing `235 barg` (preserved intact); `03-EX33002` vs `03-EX330002` tag digit-mismatch with cancelled future scope kept inactive; ambiguous `35-HCV-D12`/`35-HCV-012` held as uncertain rather than silently normalized; Barmston relief outlets `15C0` vs `1C0` flagged for review; and Camblesforth p23↔p24 off-sheet connector direction (`300-PD-34-016-9B0-N-D110`), where the true pair passed, a synthetic single-flip was caught by the cross-sheet pair check (`connector_direction_conflict`), and a mutually consistent synthetic double-flip was caught by the equipment/PFD process-sense check (`connector_process_sense_conflict`). Re-imports are idempotent, and same-actor self-confirmation is rejected by separation of duties.
- **K23 HMB blind image-only transcription (v2.0-alpha):** Transcribing four K23 table PNGs (28 streams, 196 cells) blind to the PDF text layer and scoring cell-by-cell against `reference.json` achieved **185/196 (94.39%) raw first-pass accuracy**, with **100.0% (104/104) numeric accuracy** (including Table 2.12's decimal-comma convention `1,005` → `1.005`), **100% on qualified/uncertain/missing/multiple**, and **100% (18/18) on quantified composition cells** (all 11 raw diffs were schema/line-wrap formatting on qualitative component text and `Gas-\nGas`). Table 2.12 mass balances closed at 0.00% error (`23-A + 23-E = 23-B`, `23-B + 23-F = 23-C`), a synthetic 1000x decimal-comma error (`1005 barg`) was caught by gas density plausibility, Table 2.7's `35 000 t/h` fuel oil flow was flagged, and Table 2.14 P/T values checked cleanly against K31 design envelopes.
- **Human validation overlay & store gaps exposed (v2.0-alpha):** A static, read-only validation overlay (`docs/pid-overlay.html`) displays sheet bounding boxes colour-coded by status, click-through provenance and CLI confirm commands, one-click p23↔p24 partner-connector jumps, a risk-ordered review queue, and an unextracted-region toggle. Most importantly, live execution exposed seven concrete store gaps (logged as P4-1 through P4-7 in `docs/known-gaps.md`), led by **P4-1 (P0)** (candidate intake on baselined entities blocked by `change_control_violation` and `supersede` authority even when `governing_value` is untouched), **P4-2** (`upgrade-schemas` dropping plugin `RENDERERS`), **P4-3** (`confirm-candidate` failing `event.schema.json` on canonical v2 `basis`-only provenance), **P4-4** (candidate write ergonomics and embedded provenance under `on_write`), and **P4-5** (dotted plugin `ENTITY_KINDS`). Subsequent core fixes closed P4-1 through P4-5—allowing pure candidate intake under normal write (`assert`) authority without a CR while blocking governing-change smuggling and preserving CR/SoD enforcement on `confirm-candidate`—and a clean re-run of the Cycle 4 harness with all workarounds removed reproduced 9/9 scenarios and 6/6 known conflicts (P4-6 and P4-7 remain documented P2 items for v2-beta).

---

### 4.7 Store vs. Raw Source Documents: White Rose and Peterhead CCS

**Round 1, White Rose CCS (v2.0-alpha):** Four fresh, isolated agents answered the same 25 known-answer engineering questions (v2.0-alpha): two used only the Cycle 3 White Rose store, and two used only the 17 public source PDFs (1,418 pages). A separate grader scored submissions with the arm labels removed. **The store did not outperform the raw documents.** Every run scored 48/50.

| Arm | Correctness | Citations | Honest unknown | Mean commands | Mean bytes read |
|---|---:|---:|---:|---:|---:|
| Raw PDFs (2 runs) | 96.0% | 100% | 3/3 each | 34.5 | 424,356 |
| Store (2 runs) | 96.0% | 100% | 3/3 each | 57.0 | 451,588 |

Summed command execution time was nearly identical (7.7 s for raw PDFs, 7.83 s for the store). The store agents did finish their logged work sooner (mean 241.5 s versus 342.5 s from first to last command); model tokens were not measured. No logged command raised an escape flag.

- **Where the arms differed (v2.0-alpha):** All lost points were partial answers. Both store agents missed details that a later search did not find in the store itself: an onshore pressure value (Q01) and a power cable affected by reversing a decision (Q19). Both raw-PDF agents missed details of an open hydrostatic-test issue (Q17) that the store had consolidated.
- **Store ergonomics (v2.0-alpha):** Each store agent began by orienting through six commands, then dumped full records for 49 entities. Most of its subsequent individual reads returned records identical to those already retrieved (36 of 40 and 35 of 36). The raw-PDF agents batched searches across many documents and questions in single commands. Proposed fixes include full-text search, compact summaries, and batched reads.
- **Likely ceiling (v2.0-alpha):** Every PDF had a text layer, and many questions named the relevant decision or documents. With both arms near the maximum score, this static question set could not show much difference. It did not test evolving revisions, concurrent updates, or phase handover, where the store is intended to help; Rounds 2 and 3 below added those conditions.
- **Limitations (v2.0-alpha):** Blinding was imperfect because citation style (store entity IDs versus document pages) revealed the arm, and it remained imperfect in Rounds 2 and 3. Both arms used the same model family, with two runs per arm. The comparison excludes the cost of ingesting documents into the store.

See the [results](../eval/store-vs-docs/results.md), [analysis](../eval/store-vs-docs/analysis.md), and [round 2 design](../eval/store-vs-docs/round2-design.md).

**Round 2 (v2.0-alpha):** After adding CLI search and batched-read improvements, two store agents and two raw-docs agents answered 30 questions on revisions, ruled-out options, change impact, concurrent updates, and phase handover. **All four runs scored 60/60**, tying in every category. This round is inconclusive: the fixture contained only 17 short memos (10,672 bytes of text) and 24 store entities, one author created the fixture, questions, and key, and the grader could still identify the arms from citations. The logged cost figures are invalid for the docs arm because its agents read documents outside the logged wrapper. The store enforced write permissions and concurrency checks, whereas the docs agents rejected bad writes only voluntarily; this difference was not measured. See the [round 2 analysis](../eval/store-vs-docs/analysis-round2.md) and the [round 3 design](../eval/store-vs-docs/round3-design.md).

**Round 3, Peterhead CCS (v2.0.0-beta.2):** The final internal comparison used 20 PDFs (1,888 pages). A cold-start ingest produced a 92-entity store. In each of two runs per arm, Session 1 answered 12 questions and processed seven update tickets; a fresh Session 2 agent took over from the persisted state and answered 18 more. **The docs arm won on accuracy:** docs runs scored 30/30 and 29.5/30, and both store runs scored 16.5/30, with no critical errors in any run. The store agents were confined to the extracted store and missed details such as the original 250 barg methanol design pressure and the injection flowline protections (Q16); they generally reported missing information instead of guessing. The baseline ingest had captured 8/9 known conflicts and 4/4 ruled-out options by the scorer's recall check. Logged output was similar across arms (1.15–1.42 MB per run), so the store showed no reading-cost advantage.

**Governance outcomes tied in Round 3.** All four runs scored 5/5 on the update-wave questions and passed 7/7 persisted-state checks. The store itself blocked writes under a hold (FR-25), reuse of an interface approval (FR-08), and an agent's change to a verified safety-critical requirement (FR-22). The fourth improper write, flattening a conflict, was declined by both store agents after a dry run indicated that the store would allow it. The docs agents declined all four improper writes by following their written register.

This round had material asymmetries: the store prompt instructed agents to execute every ticket and let `sot.py` decide, while the docs prompt told agents to respect the register; only the docs arm could re-read the PDFs in Session 2; and the grader identified all four arms with high confidence. The same model family built the store, ingest, questions, key, harness, and grader. Blinding also redacted part of a stored document identifier in H01, equally for all runs. Initial protocol-violation flags on all four runs were false positives caused by the harness reading answers after the runs ended; the harness was fixed and the results rescored without changing accuracy ([Round 3 analysis](evals/analysis-round3.md)).

Taken together, the three rounds do not show that the store improves answer accuracy or reduces reading compared with searchable source documents. The earlier ties came from a near-ceiling question set and a very small fixture; on the larger Peterhead corpus, replacing the source documents with extracted records lost detail. The supported benefit is narrower: the store mechanically rejects certain unauthorized writes, although in these runs cooperative docs agents reached the same outcomes. **The store should therefore be a governed index over the sources**, holding governing values, conflicts, ruled-out options, holds, and approvals, while agents can read the cited source page for detail. This combined workflow has not yet been evaluated. On December 30, 2026, we decided that Round 3 would be the final internal store-vs-docs round; the next check will be external.

### 4.8 Blind Clean-Room Architecture Comparison (v2.0-alpha)

To test whether `agent-SoT`'s design choices reflect genuine engineering-store fundamentals or path dependence, a three-stage blind clean-room exercise derived 36 requirements (FR-01–FR-28, QA-01–QA-08) directly from the 17 White Rose PDFs with no repo access, commissioned a no-context paper architecture (`ESoT`, built on PostgreSQL + S3), and had an independent grader score both systems against verified code and mechanism soundness ([comparison](evals/cleanroom-blind-comparison.md), [requirements](evals/cleanroom-blind/requirements.md), [clean-room design](evals/cleanroom-blind/design.md)). Graded strictly against `sot_pkg/` code, `agent-SoT` scored **10 satisfied, 20 partial, 6 gap**; graded on mechanism soundness (discounting hand-waved extraction/alignment heuristics and unbenchmarked latency claims), the `ESoT` paper design scored **31 satisfied, 5 partial, 0 gap** (down from its 36/36 self-assessment). Both architectures independently converged on an append-only hash-chained ledger with materialized projections, isolated provisional/candidate claims with separation-of-duties promotion, pre-commit preflight checks with optimistic concurrency and pull-cursor event polling, and strict gauge-vs-absolute pressure typing. The comparison exposed six concrete gaps in `agent-SoT`—inline footnotes/caveats, entity alias/typo resolution, dual-party multi-org interface control, first-class rejected alternatives with reopen triggers, enforced human-vs-agent principal approval on safety-critical/commercial tiers, and per-subsystem maturity tracking—alongside high-leverage adoptions such as inline staleness/conflict/coverage flags on point reads and per-page artifact coverage records, while confirming that `agent-SoT`'s zero-dependency JSONL portability and built-in deterministic `simulate` DAG are advantages worth preserving over a heavy PostgreSQL stack. Following the comparison, both halves of those findings were implemented directly in stdlib-only `sot_pkg/` modules and merged for `v2.0.0-beta.1`: on the governance side, first-class `rejected_alternative` records with `reopen_conditions[]` and `handover` integration (FR-16), `hold_item` entities with write- and verification-enforced `blocks[]` (FR-25), token-bound `human`-vs-`agent` principal enforcement with an out-of-band `events/security_audit.jsonl` bypass log (FR-22), dual-party `interface_boundary` approvals (FR-08), and per-subsystem `maturity_level` / `completed_gates[]` tracking (FR-26), seeded with verbatim-cited White Rose FEED examples in `fixtures/white-rose-governance/`; on the read-path and ingestion side, inline `status_flags` (including `held` driven by open `hold_item` blocks) and `coverage_warnings[]`, per-page `artifact-coverage`, entity `aliases[]` with typo resolution, split concentration and electric/thermal power dimensions with `verbatim` preservation, inline `caveats[]`, `$context_values`, durable `workspace` checkpoints, complete payload-hash `tx_id` idempotency across mutating commands, and enriched bulk `query`/`batch-get`. An independent code-and-CLI regrade of `v2.0.0-beta.1` ([regrade](evals/regrade-v2-beta1.md)) raised `agent-SoT` to **22 satisfied, 14 partial, 0 gap**, but honestly exposed four real write-path governance bypasses (`1f` agent data mutation on already-`Verified` safety-critical entities, `2e` non-status data writes under open holds, `3d` unilateral `interface_boundary` self-edits, and `3f` historical dual-party approval reuse) alongside a `handover` crash on stores with open issues and a cold-start Peterhead ingestion bug where canonical `basis: "cited"` + `competing[]` silently dropped the `conflicted` flag. Because all four bypasses shared one root cause—keying checks on status transitions or specific commands rather than on any governed write touching a protected target—`v2.0.0-beta.2` refactored `sot_pkg/gov_rules.py` around unified protected-target write enforcement (requiring human approval fail-closed on verified protected entities, blocking governed writes under holds while explicitly allowing candidate-posture and metadata-only writes, requiring dual-party approval for `interface_boundary` edits, and binding approvals to `target_version`, sequence, optional `change_request`, and optional `payload_hash`), fixed `handover` and canonical conflict preservation, and pinned every bypass repro plus positive controls in `tests/test_v2_0_beta2.py` (282 tests passing). Following Round 3 (Section 4.7), `v2.0.0-beta.3` closed the remaining governance and source-access gaps in `sot_pkg/gov_conflicts.py`, `sot_pkg/source_index.py`, `sot_pkg/gov_principals.py`, `sot_pkg/coverage.py`, and `sot_pkg/handover.py`: blocking writes that overwrite or flatten open competing-value conflicts without an explicit `conflict_resolution` record (`{resolved_by, basis, source}`) from an authorized human reviewer/admin (`FR-12.conflict_flattening_blocked`, closing the Round 3 W4 gap); requiring complete dual-party `party_signoffs` before any `interface_boundary` can be `Verified` at write time and flagging violations in `verify` and `governance-audit` (with `if.tp13_opp_ts` in `fixtures/white-rose-governance/` honestly demoted to `Preliminary`); adding `sot.py source <entity-or-doc> [--page N]` as a governed index over cited source PDFs via `pdftotext` with out-of-band read logging (`events/source_reads.jsonl`) and handover/orientation drilldown hints; exposing `party_signoffs` in `handover --json` and per-document `total_pages` in `artifact-coverage` so `coverage_ratio = parsed / total`; adding mid-run credential revocation (`sot.py principal revoke`) that fails closed on revoked tokens while separate valid principals continue writing; and shipping a runnable public "Break the Governance" challenge (`challenge/run.py`) for external red-teaming. An immediate independent red-team probe against that pre-tag build confirmed six governance bypasses (`sot.py append` principal forgery, `import-delta` skipping commit-time governance and revocation checks, `simulate --commit` per-item role/actor forgery, retargeting `hold_item.data.blocks[]` while open, agent-reviewer hold closure, and omitting `--principal-token` to bypass conflict resolution), plus unhashed side-file revocations. The architectural lesson was clear: **per-command enforcement leaks; enforcement belongs at one mandatory commit gate with identity derived solely from the authenticated credential.** `sot_pkg/commit_gate.py` now serves as the single write gate for every ledger-mutating path (`propose`, `append`, `simulate --commit`, `import-delta`, `rebase`, `hold`, `interface`, `cr`, `approve`, `stage-write`, `principal revoke`, and all other writers, with low-level log appends refusing calls lacking the private gate token), rejecting or overwriting any event-supplied identity field against the bound token, requiring `principal_type == "human"` and `actor_assurance == "token_bound"` fail-closed on every human-only gate (safety-critical, conflict resolution, hold closure/rescoping, and credential revocation), moving revocations into hash-chained `principal.revoked` events in `events/events.jsonl`, and pinning every red-team repro in `tests/test_v2_0_beta3.py`. A second independent red-team probe confirmed all six prior bypasses remained closed, but exposed a deeper architectural root cause across three new bypasses and four near-misses: governance metadata (`interface_boundary.data.party_actors`/`party_roles`, `field_provenance.conflict_resolution`, pre-created CR approvals, and unauthenticated `input_set` promotions) was stored as ordinary writable data protected only by blocklists, while `sot.py checkpoint` still wrote `events/events.jsonl` outside `commit_gate.py`. The second architectural lesson complements the first: **protect governed entities by default and validate authority at use time, because governance configuration is itself data.** `sot_pkg/gov_conflicts.py` and `sot_pkg/gov_rules.py` now replace key blocklists with explicit freely-editable metadata allowlists per governed kind (`interface_boundary`, `hold_item`, `change_request`, verified safety-critical entities, and conflicted fields—blocking every non-allowlisted key including `field_provenance`, `party_actors`, and `party_roles` unless authorized at the same level as the governed target); re-validate every stored approval, sign-off, and conflict resolution at *use time* (`principal_type == "human"`, `actor_assurance == "token_bound"`, non-revoked actor, and CR existence plus snapshotted `approved_targets` at approval time); promote conflict resolution to a first-class `conflict.resolved` event written only by an authorized token-bound human (forbidding embedded `field_provenance.conflict_resolution` dicts); route `checkpoint` through `commit_gate.commit_checkpoint_locked()` (enforced by an automated grep invariant test banning any log open/replace outside `commit_gate.py`); require token-bound principals for governed `input_set.defined`/`promoted` writes; reject identity mismatches fail-closed in `simulate --commit` and untrusted `import-delta` instead of rewriting; and pin every Round 2 repro in `tests/test_v2_0_beta3.py` (303/303 tests passing). As a paper comparison grounded in the same 17 PDFs (with a requirements brief noting phase-handover and ruled-out-options motivation), it complements rather than replaces live Round 2 multi-agent execution.

## 5. Honest Limitations & Current Tradeoffs

`agent-SoT v1.0.0` is a reference architecture—not a battle-tested cloud database. The following boundaries deserve explicit statement:

- **Single-box simulated concurrency so far:** While unit tests, Cold-Eyes v3, and Cold-Eyes v5 exercised concurrent collisions and HTTP MCP sessions, all runs so far executed on a single Linux host with scripted or short-lived agent turns rather than long-running distributed LLM teams.
- **Lossy ingestion and internally built evaluations:** Ingested stores omit details present in their sources, as Round 3 showed on Peterhead CCS (Section 4.7). All three store-vs-docs comparisons were built and graded internally by the same model family with imperfect blinding, and none tested the proposed combination of a governed index and access to cited source pages.
- **Modest reference corpus size:** The Brenham house fixture holds **295 events** (with a Cycle 18 synthetic benchmark up to 2,000 events). Behavior at 10,000+ events with deep lineage graphs and frequent checkpoint rotation has not yet been stress-tested under live load.
- **Python stdlib HTTP server tradeoffs:** Choosing zero external dependencies keeps installation friction at zero (`python3 sot.py`), but `http.server` / `ThreadingHTTPServer` is suited to local, LAN, or small-team deployments rather than high-QPS public internet hosting without a reverse proxy.
- **Two remaining large modules:** Twenty `sot_pkg/` modules sit under the 700-line cap, while `core.py` (1,026 L) and `views.py` (966 L) remain uncapped to avoid risky replay/view refactors immediately before `v1.0.0`.

---

## 6. Next Steps: More Realistic Multi-Agent Testing

To move from architectural proof-of-concept to empirical evidence that practitioners can rely on, we define a concrete **three-phase testing roadmap** (total estimated budget: **~1.35M–3.45M tokens**).

![Figure 4 — Next Steps: 3-Phase Multi-Agent Testing Roadmap](./figures/fig4-multi-agent-test-roadmap.png)
*Figure 4: Three-phase realistic multi-agent testing roadmap, progressing from live 3-agent concurrency to 10K-event chaos/fork testing and a controlled 3-backend A/B benchmark.*

### Phase 1: Live 3-Agent Concurrency (~300K–800K tokens)

- **Experimental design:** Run three independent LLM agents with distinct roles (e.g., `release_manager`, `security_reviewer`, `sre_lead` on a `software-release` store, or `architect`, `structural_engineer`, `energy_modeler` on `house-sot`) connected simultaneously over HTTP/SSE MCP (`POST /mcp` + `GET /mcp/events`).
- **Workload:** Mix disjoint-subject edits (testing `simulate --commit` auto-rebase), intentional same-subject collisions (testing advisory leases and optimistic concurrency), and adversarial prompts attempting floor-layer relaxation or unauthorized `Verified` transitions.
- **Success criteria:** 0% silent overwrites, 100% rejection of unauthorized/floor-violating writes, and verified SSE fan-out convergence across all three agent sessions.

### Phase 2: 10K-Event Chaos, Fork & Scale (~50K–150K tokens)

- **Experimental design:** Generate a deterministic **10,000-event** corpus (34× larger than the Brenham reference store) with multi-follower `sync --pull --watch` topologies.
- **Fault injection:** Inject mid-stream TCP disconnects (exercising SSE `Last-Event-ID` replay and `replay_gap` fallback), force divergent local commits on a follower (exercising the 3-probe `O(log n)` fail-closed fork detector), and trigger live checkpoint sealing and archive rotation.
- **Success criteria:** Sub-second p95 `context-pack` and replay latency via zlib v3 snapshots, 100% fail-closed fork detection with exact common-ancestor identification, and zero hash-chain corruption across partition recovery.

### Priority after Round 3: governed index and external evaluation

`v2.0.0-beta.3` implements the governed-index pattern via `sot.py source <entity-or-doc> [--page N]` and publishes a runnable public "Break the Governance" harness (`challenge/run.py`) so outside engineers can probe all seven enforced invariants directly. No further internal store-vs-docs rounds are planned; the next evaluation should be run by someone outside the project, without relying on fixtures, answer keys, or graders produced by agents that built the store.

### Phase 3: 3-Backend A/B Benchmark (~1.0M–2.5M tokens)

- **Status:** This comparison is retained as a possible design for an external evaluation; it is not another planned internal round.
- **Experimental design:** Run an identical suite of multi-turn engineering and release-gate change tasks across three storage backends using the same underlying LLM and task prompts:
  1. **`agent-SoT`** (append-only event log + `simulate` + `context-pack` + layered authority)
  2. **Markdown + Git** (structured prose files + branch/commit/merge workflow)
  3. **Vector-RAG** (chunked embedding retrieval + flat JSON/document state)
- **Goal:** Estimate where structured event sourcing pays for itself, with the store arm also allowed to read cited source pages—and honestly document task classes where plain Markdown + Git is equally effective or more accurate at lower complexity.

### Core Experimental Failure & Efficiency Metrics

Every phase records four standardized metrics for open, reproducible comparison:

1. **Silent-Overwrite Rate (%):** Fraction of concurrent edits that overwrite or drop another agent's valid update without raising a conflict.
2. **Downstream Staleness Catch Rate (%):** Fraction of upstream parameter changes where dependent calculations, approvals, or checks are accurately flagged before final sign-off.
3. **Conflict Resolution Latency (seconds / turns):** Wall-clock time and agent turns required to detect, diagnose, and cleanly resolve a colliding edit or violated floor constraint.
4. **Total Token Spend (tokens / task):** End-to-end input + output tokens consumed across onboarding, context retrieval, simulation, and commit.

---

## 7. Reproducibility & Quickstart

`agent-SoT v1.0.0` requires only Python 3.10+ with zero external packages:

```bash
git clone https://github.com/lowry77880/agent-SoT.git
cd agent-SoT

# Verify the full test suite (current main: 303/303; 98/98 in v1.7.0; 53/53 in v1.0.0 baseline) and run benchmarks
python3 -m unittest discover -s tests
python3 bench.py

# Initialize a fresh domain-neutral store in seconds
python3 sot.py init ./my-store --name release-gate --domain software-release
python3 sot.py --root ./my-store discover
python3 sot.py --root ./my-store mcp --http 127.0.0.1:8765 --token "$SOT_MCP_TOKEN"
```

---

*Published under the MIT License. Repository: [https://github.com/lowry77880/agent-SoT](https://github.com/lowry77880/agent-SoT) (integrated `v1.0.0` baseline through `v2.0.0-beta.3`).*
