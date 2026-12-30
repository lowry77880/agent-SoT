# Clean-Room Data Architecture: Agent-First Engineering Source of Truth (ESoT)

**Status:** Clean-Room Architecture Design (Stage 2)  
**Input Specification:** `/workspace/cleanroom-blind/requirements.md`  
**Primary Users:** AI Agents (Ingestion, Consistency/Conflict, Change-Impact, Discipline Design, Institutional-Memory, Phase-Handover)  
**Authority Model:** Agents research, extract, validate, and propose; authenticated human engineers and managers own all safety-critical, interface, and commercial/regulatory approvals.

---

## Architecture Overview

ESoT is built on a single transactional **PostgreSQL** core paired with immutable **object storage (S3-compatible)** for raw source artifacts (PDFs, drawings, cropped regions) and an **asynchronous ingestion worker pool**.

Three structural principles govern the entire design:
1. **Separation of Identity, Claims, and Authoritative State:** Physical/logical things (`entity`), source-backed claims about them (`assertion`), and the currently governing baseline value for a `(entity, parameter, context)` tuple (`parameter_slot`) are distinct record types. Nothing is ever overwritten in place; competing claims coexist explicitly and trigger deterministic conflict records.
2. **Database-Enforced Governance & Provenance:** Provenance (`source_locator`), dimensional unit typing, optimistic concurrency, idempotency, and human-only approval gates for safety-critical, commercial/regulatory, and cross-organization interface tiers are enforced in PostgreSQL constraints, triggers, and transactions—not merely in agent prompts or API middleware.
3. **Progressive-Disclosure, Deterministic Agent Interface:** Agents interact through a typed tool/API surface (exposed over MCP and HTTP/JSON) designed for bounded context windows, cold-start orientation in one call, preflight write validation, durable external workflow checkpoints, and cursor-based change notifications.

---

## 1. Core Data Model

### 1.1 Identity & Addressing Scheme (QA-03)

Every managed record carries a globally unique, deterministic, human- and agent-readable **Canonical URN** (`id`) alongside an internal UUIDv7 surrogate key for compact indexing:

| Record Type | URN Pattern | Example |
|---|---|---|
| Physical/Logical Entity | `ent:<kind>:<slug>` | `ent:asset:offshore-pipeline-600mm`, `ent:tp:tp-13`, `ent:equip:34-hv-008` |
| Parameter Definition | `pdef:<domain>:<slug>` | `pdef:piping:maop`, `pdef:process:co2-export-temp` |
| Parameter Slot | `slot:<entity_slug>:<pdef_slug>:<ctx_hash8>` | `slot:offshore-pipeline-600mm:maop:a94f1c02` |
| Assertion (Value Claim) | `asrt:<uuid7_short>` | `asrt:019b7a2c-001` |
| Requirement | `req:<scope>:<seq>` | `req:ts:0042`, `req:opp:hazard-004` |
| Decision Record | `dec:<phase>:<seq>` | `dec:feed:019` |
| Rejected Alternative | `rej:<dec_seq>:<seq>` | `rej:019:01` |
| Assumption | `asmp:<discipline>:<seq>` | `asmp:flow:007` |
| Conflict | `conf:<uuid7_short>` | `conf:019b7a9e-004` |
| Change Proposal | `prop:<seq>` | `prop:0014` |
| Hold / TBC / Deferred Item | `hold:<phase>:<seq>` | `hold:feed:028` |
| Artifact & Revision | `art:<doc_code>@rev:<rev>` | `art:K02@rev:2015-12` |
| Baseline Snapshot | `base:<slug>` | `base:feed-termination-2016-01` |
| Agent Workspace | `ws:<agent_role>:<task_slug>` | `ws:change-impact:maop-uprate-235` |

### 1.2 Core Entities and Record Types

#### A. Extensible Domain Registry (FR-28)
Rather than hard-coding a chemical-engineering schema, domains, entity types, parameter definitions, units, and relationship types are data-driven registry tables:
- **`domain_registry(domain_id, name, description)`**: `process`, `piping`, `mechanical`, `electrical`, `ic`, `civil_structural`, `offshore_marine`, `subsurface`, `hse`, `commercial_regulatory`, plus any future domain.
- **`entity_type_registry(type_id, domain_id, parent_type_id, schema_json)`**: `facility`, `system`, `subsystem`, `equipment`, `pipeline`, `stream`, `terminal_point`, `well`, `reservoir_compartment`, `location`, `organization`, `safety_function`.
- **`dimension_registry(dimension_id, canonical_unit, si_exponent_vector, is_relative_scale)`**: Explicitly separates incompatible engineering dimensions that share physical units:
  - `pressure_gauge` (canonical: `barg`) vs. `pressure_absolute` (canonical: `bara`) vs. `pressure_differential` (canonical: `bar_diff`)
  - `power_electric` (`MWe`) vs. `power_thermal` (`MWth`) vs. `power_mechanical` (`MW_mech`)
  - `temperature_celsius` (`degC`) vs. `temperature_delta` (`delta_K`)
  - `fraction_mole` (`mol_frac`, accepts `mol%`, `ppmv` for ideal gas flagged with basis) vs. `fraction_mass` (`mass_frac`, accepts `wt%`, `ppmw`) vs. `fraction_volume` (`vol_frac`)
- **`unit_conversion(unit_symbol, dimension_id, scale_factor, offset, alias_tokens[])`**: Maps `barg`, `bar g`, `bar(g)`, `psig`, `MPag` to `pressure_gauge` with exact rational/decimal conversion factors. Comparing `pressure_gauge` against `pressure_absolute` without an explicit ambient-pressure datum raises `UNIT_DIMENSION_MISMATCH` (FR-04).
- **`parameter_def(pdef_id, domain_id, name, value_kind, dimension_id, default_governance_tier, tolerance_policy)`**: `value_kind` is one of `quantity`, `quantity_range`, `enum`, `boolean`, `text_spec`, `reference`.

#### B. Canonical Entities & Alias Resolution (FR-05, FR-08, FR-09, FR-26)
- **`entity`**:
  - `entity_id` (URN), `entity_type_id`, `canonical_name`, `owning_org_id`, `visibility_scope` (`project_shared` | `org_private` | `interface_shared`), `parent_entity_id` (for physical/logical hierarchy `CONTAINS`), `discipline_owner`, `maturity_level` (`concept`, `pre_feed`, `feed_partial_hazid`, `feed_complete_hazop`, `detailed_design`, `afc`, `as_built`, `commissioned`), `lifecycle_state` (`active`, `deprecated`, `decommissioned`, `merged_into`).
- **`entity_alias(alias_id, entity_id, alias_text, normalized_text, alias_kind, source_artifact_rev_id, confidence)`**:
  - `alias_kind`: `official_tag`, `legacy_tag`, `contractor_tag`, `abbreviation`, `source_typo` (e.g., `"Bramston"` → `ent:loc:barmston-pumping-station`, `"Terminal Point 13"` → `ent:tp:tp-13`).
  - Lookup APIs accept any canonical URN or alias and return the unified canonical entity plus `resolved_from_alias`.
- **`interface_boundary(interface_id, entity_id, upstream_org_id, downstream_org_id, required_approver_roles_json, custody_transfer_flag, protection_entity_ids[])`**:
  - Models commercial/physical battery limits (e.g., `TP-13` between Capture Power Limited and National Grid Carbon, FR-08).

#### C. Assertions, Parameter Slots, Provenance, Qualifiers, Caveats & Confidence (FR-01–FR-04, FR-10, FR-11, QA-03)
- **`parameter_slot`** (one row per unique `(entity_id, pdef_id, context_hash)`):
  - `slot_id` (URN), `entity_id`, `pdef_id`, `context_qualifier` (JSONB), `context_hash` (SHA-256 of canonicalized qualifier), `governance_tier`, `interface_id` (nullable FK if battery-limit parameter), `authoritative_assertion_id` (nullable FK), `slot_status`, `version` (monotonic int for OCC), `updated_at`.
  - **`slot_status`** (exhaustive, unambiguous state machine — QA-03):
    - `unextracted`: Relevant source artifacts exist for this entity/parameter, but have unparsed/image-only regions.
    - `provisional`: Only unverified/low-confidence agent extractions exist; no human-approved baseline value.
    - `authoritative`: Single verified, active baseline assertion; no open conflicts, no staleness, no blocking holds.
    - `stale_pending_propagation`: Authoritative value exists, but an upstream dependency or assumption changed; requires re-verification (FR-13, FR-17).
    - `conflicted`: Two or more active assertions make incompatible claims for this exact slot (FR-11).
    - `blocked_by_hold`: One or more open `HOLD`/`TBC`/`TBD` records block finalizing this slot (FR-25).
    - *(Note: `slot_flags[]` bitmask/array also exposes compound states—e.g., a slot can simultaneously have `authoritative_assertion_id` set AND flags `["conflicted", "stale_pending_propagation", "has_open_hold"]` so no condition is ever masked.)*

- **`assertion`** (immutable once created; status transitions append to `assertion_state_event` and update indexed projection columns):
  - **Identity & Slot:** `assertion_id`, `slot_id`, `entity_id`, `pdef_id`.
  - **Value & Units (FR-04):**
    - `canonical_value_num` (NUMERIC, nullable for non-numeric), `canonical_min_num`, `canonical_max_num`, `canonical_unit`, `dimension_id`, `canonical_value_text` (for enums/specs),
    - `verbatim_value` (TEXT NOT NULL — exact source string, e.g., `"182 (Note 1)"`, `"182 (at LAT +6.84 m)"`, `"448MWe"`),
    - `verbatim_unit` (TEXT NOT NULL — exact source string, e.g., `"barg"`, `"bar g"`, `"20oC"`).
  - **Context Qualifiers (FR-02):** `context_qualifier` (JSONB NOT NULL) with standardized keys:
    - `operating_mode` (`normal`, `upset`, `startup`, `recycle`, `air_fired`, `oxy_fired`, `depressurization`)
    - `design_case` (`operating`, `design_maop`, `incidental_mip`, `minimum`, `maximum`, `flexibility_high`, `turndown_min`)
    - `lifecycle_period` (`year_1`, `year_5`, `post_year_10`, `first_load`, `hub_10_17_mtpa`, `feed_baseline`)
    - `ambient_case` (`winter`, `summer`, `iso_ambient`, `any`)
    - `datum_ref` (e.g., `LAT +6.84 m`, `sea_level`, `wellhead`)
    - `physical_boundary` (e.g., `upstream_34_hv_008`, `downstream_barmston`, `at_tp13`)
  - **Provenance (FR-01 — NOT NULL, enforced by DB constraint):**
    - `artifact_rev_id` (FK to `artifact_revision`),
    - `source_locator` (JSONB NOT NULL: `{page, section, table_id, row_key, col_key, bbox_norm, drawing_id, excerpt_hash}`),
    - `authoring_org_id`, `authoring_discipline`,
    - `derivation_method` (`measured`, `calculated`, `simulated`, `vendor_quoted`, `regulatory_mandate`, `assumed`, `engineering_decision`),
    - `created_by_principal_id`, `created_at`.
  - **Verification, Lifecycle & Confidence (FR-10, FR-18, FR-19):**
    - `verification_state` (`provisional`, `auto_validated`, `human_verified`, `rejected`),
    - `lifecycle_state` (`active`, `superseded`, `withdrawn`, `proposed`),
    - `superseded_by_assertion_id` (nullable FK), `superseded_by_decision_id` (nullable FK),
    - `extraction_confidence` (NUMERIC 0.0–1.0), `extraction_method` (`text_parser`, `table_parser`, `vlm_visual`, `human_entry`, `agent_calculation`).

- **`assertion_caveat`** (FR-03 — always joined and returned inline with every assertion):
  - `caveat_id`, `assertion_id`, `caveat_type` (`footnote_override`, `tolerance`, `applicability_condition`, `datum_note`, `editorial_note`), `semantic_effect` (`modifies_basis`, `restricts_scope`, `adds_tolerance`, `informational`), `marker` (e.g., `"Note 1"`), `verbatim_text`, `structured_override_json` (optional machine-readable effect, e.g., `{"uprated_maop_barg": 235, "uprated_mip_barg": 250.5, "governing_limit": "1500# piping class at 50 degC"}`), `source_locator`.

#### D. Requirements, Decisions, Rejected Alternatives, Assumptions, Holds, Conflicts, and Graph Edges
- **`requirement`** (FR-06, FR-09): `req_id`, `parent_req_id`, `req_type` (`engineering`, `safety`, `regulatory`, `commercial`, `operational`, `plant_constraint`), `scope_entity_id` (for zone/plant-wide inheritance, FR-09), `is_inherited` (BOOLEAN), `priority` (`mandatory`, `should`, `target`), `governance_tier`, `owner_role`, `owning_org_id`, `statement`, `verification_method` (`analysis`, `inspection`, `test`, `review`, `regulatory_approval`), `verification_status` (`unverified`, `in_progress`, `verified`, `waived`, `blocked_by_hold`), `provenance_json`, `lifecycle_state`, `superseded_by_req_id`.
- **`decision_record`** (FR-15): `decision_id`, `title`, `decision_statement`, `decision_date`, `deciding_authority_principal_id`, `deciding_org_id`, `governance_tier`, `criteria_json` (`safety_alarp`, `capex_gbp`, `opex_gbp`, `npv`, `schedule`, `reliability`, `regulatory`), `rationale_summary`, `supporting_evidence_refs[]`, `external_correspondence_ref` (e.g., EA Article 49 EU Reg 601/2012 letter), `expiry_or_conditionality`, `provenance_json`, `lifecycle_state`.
- **`rejected_alternative`** (FR-16): `rejected_id`, `decision_id`, `topic_tags[]`, `affected_entity_ids[]`, `option_title`, `option_description`, `rejection_reasons_json` (`technical`, `safety`, `commercial`, `schedule`, `reliability`), `evidence_refs[]`, `reopen_conditions[]` (explicit testable premises that would warrant reconsideration).
- **`assumption`** (FR-17): `assumption_id`, `title`, `statement`, `owner_role`, `basis`, `value_or_range_json`, `confidence_level` (`low`, `medium`, `high`), `validation_deadline_phase`, `status` (`active`, `validated`, `invalidated`, `superseded`), `provenance_json`, `invalidated_by_ref`.
- **`hold_item`** (FR-25): `hold_id`, `hold_kind` (`HOLD`, `TBC`, `TBD`, `deferred_next_phase`, `open_safety_action`), `summary`, `blocking_severity` (`blocks_verification`, `blocks_afc`, `informational`), `owner_role`, `target_closure_phase`, `status` (`open`, `in_review`, `closed`, `waived`), `closure_evidence_ref`, `provenance_json`.
- **`conflict_record`** (FR-11): `conflict_id`, `slot_id` (nullable for narrative conflicts), `conflict_kind` (`numeric_mismatch`, `unit_mismatch`, `footnote_override_mismatch`, `requirement_violation`, `narrative_contradiction`, `stale_revision_citation`), `competing_record_ids[]`, `severity` (`critical_safety`, `major_design`, `interface`, `minor`), `status` (`open`, `under_review`, `resolved_superseded`, `resolved_context_split`, `resolved_false_positive`), `resolution_decision_id`, `assigned_owner_role`, `detected_at`, `version`.
- **`graph_edge`** (FR-07): `edge_id`, `from_id`, `from_type`, `to_id`, `to_type`, `rel_type` (`DECOMPOSES_INTO`, `SATISFIED_BY`, `VERIFIED_BY`, `GOVERNED_BY`, `DEPENDS_ON`, `SUPERSEDES`, `CONFLICTS_WITH`, `DECIDED_BY`, `REJECTED_IN_FAVOR_OF`, `BLOCKS`, `CONTAINS`, `APPLIES_TO`), `metadata_json`, `created_by`, `created_at`, `active` (BOOLEAN — deactivated edges remain in history).

---

## 2. Storage and History Model

### 2.1 Append-Only Ledger + Materialized Current Projections (FR-10, FR-24)

PostgreSQL runs two tightly coupled layers inside every transaction:
1. **Immutable Ledger Layer:**
   - Versioned domain tables (`assertion`, `requirement`, `decision_record`, `assumption`, `artifact_revision`) are **insert-only** for their core content. Updating a value creates a new `assertion` row with a `SUPERSEDES` edge to the prior row and records `superseded_by_assertion_id`—never mutating `canonical_value_num`, `verbatim_value`, or `source_locator`.
   - **`ledger_event(ledger_seq BIGSERIAL PRIMARY KEY, event_id UUID, occurred_at TIMESTAMPTZ, actor_principal_id, actor_type ['agent'|'human'|'system'], action_type, target_id, payload_json, prev_event_hash BYTEA, event_hash BYTEA)`**: Every state-changing operation writes a hash-chained row to `ledger_event` in the same transaction. `UPDATE` and `DELETE` are revoked at the DB role level on `ledger_event`, providing a non-repudiable regulatory audit trail (FR-24, Constraint 6).
2. **Materialized Current-State Projection Layer:**
   - `parameter_slot` and indexed `lifecycle_state` / `slot_status` columns allow sub-10ms point reads without replaying the event log (QA-08).
   - Because projections update in the **same ACID transaction** as the ledger insert, there is zero eventual-consistency window where an agent could read stale conflict or approval states.

### 2.2 Named Baselines & Time-Travel Queries (FR-10, FR-14)

- **`baseline_snapshot(baseline_id, name, phase, ledger_seq, created_by_human_id, rationale, created_at)`** records the exact `ledger_seq` of a freeze.
- **`baseline_entry(baseline_id, record_type, slot_or_entity_id, pinned_record_id, status_at_freeze)`** materializes the frozen bindings at freeze time for O(1) baseline lookups and fast baseline-to-baseline delta queries (`FULL OUTER JOIN` on `slot_or_entity_id` between two `baseline_id`s).
- Arbitrary point-in-time queries ("as of timestamp `T`") filter `assertion` / `requirement` / `graph_edge` by `created_at <= T` and `(superseded_at IS NULL OR superseded_at > T)`.

### 2.3 Multi-Agent Concurrency & Isolation (QA-04)

- **Optimistic Concurrency Control (OCC):** Every coordination table (`parameter_slot`, `change_proposal`, `conflict_record`, `hold_item`, `agent_workspace`) carries an integer `version` column. Every mutating request includes `expected_version` (or `base_ledger_seq` for proposals). Updates execute `WHERE id = $1 AND version = $2`; zero affected rows rolls back and returns `409 VERSION_CONFLICT` with the current version and latest event summary.
- **Snapshot-Consistent Conflict Detection:** When an Ingestion Agent commits a new assertion for `slot_id`, the transaction acquires a row-level lock (`SELECT ... FOR UPDATE`) on the single `parameter_slot` row, compares the new assertion against all active assertions in that slot, creates/updates `conflict_record` if incompatible, and commits. Two agents ingesting K05 and K12 simultaneously cannot race past conflict detection or create duplicate conflicts.
- **Proposal Isolation (FR-12):** Unapproved `change_proposal` rows and their `proposal_item` deltas live in isolated tables; baseline queries (`get_slot`, `query_entity`) never read unapproved proposals unless `include_pending_proposals=true` is explicitly passed.

### 2.4 Idempotency & Safe Retryability (QA-06)

- Every mutating endpoint requires an **`idempotency_key`** (client-supplied UUID or deterministic logical key).
- **`idempotency_ledger(idempotency_key PRIMARY KEY, principal_id, operation_name, request_hash, response_status, response_body_json, created_at)`** is written in the **same transaction** as the domain mutation.
  - Same key + same `request_hash` → returns cached `response_body_json` with `idempotent_replay: true`, creating zero duplicate assertions, conflicts, or approval requests.
  - Same key + different `request_hash` → returns `422 IDEMPOTENCY_KEY_REUSED_WITH_DIFFERENT_PAYLOAD`.
- Additionally, ingestion uses a **natural deduplication key** `(artifact_rev_id, source_locator_hash, entity_id, pdef_id, context_hash)` so even a brand-new agent instance after a crash cannot double-ingest the same table cell.

### 2.5 Externalized Agent Working State (QA-02)

- **`agent_workspace(workspace_id, agent_role, task_title, status, base_ledger_seq, verified_fact_ids[], pending_queue_json, active_proposal_ids[], active_conflict_ids[], notes_json, version, updated_at)`** stores durable task state outside any agent's context window.
- After a context reset, a fresh agent runs at most 3 calls: (1) `get_workspace(workspace_id)` → (2) `poll_events(since_seq=workspace.base_ledger_seq)` to see what changed while it was offline → (3) fetch the next item in `pending_queue_json`.

---

## 3. Agent Interface

ESoT exposes a single typed tool/API surface available both as an **MCP server** (for LLM agents) and **HTTPS JSON-RPC / REST** (for pipelines and human review UI).

### 3.1 Cold Orientation with Bounded Context (QA-01, QA-02)

An agent with zero prior context calls **`orient`** to get a compact (~1–2 KB) map of the project:

```json
// Request: orient
{
  "project_id": "proj:white-rose-ccs",
  "scope_filter": { "subsystem": "ent:sys:transport-storage" },
  "include_active_workspaces": true
}

// Response (bounded, ~1.2 KB)
{
  "ledger_seq": 48210,
  "project": { "id": "proj:white-rose-ccs", "phase": "FEED_TERMINATED_2016_01" },
  "active_baselines": ["base:feed-termination-2016-01"],
  "subsystems": [
    {
      "entity_id": "ent:sys:offshore-pipeline",
      "maturity": "feed_partial_hazid",
      "counts": { "slots": 42, "open_conflicts": 3, "stale_slots": 7, "open_holds": 4, "unparsed_drawings": 1 }
    }
  ],
  "pending_human_approvals": 2,
  "active_workspaces": [
    { "workspace_id": "ws:change-impact:maop-uprate-235", "status": "in_progress", "pending_items": 5, "base_ledger_seq": 48190 }
  ],
  "coverage_summary": { "artifacts_total": 17, "artifacts_with_unparsed_pages": 2, "provisional_assertions": 14 }
}
```

### 3.2 Querying with Progressive Disclosure & Honest Metadata (FR-02, FR-03, QA-01, QA-03, QA-05)

Every read endpoint accepts `detail_level: "summary" | "standard" | "full"`, `as_of_baseline`, `as_of_seq`, and deterministic cursor pagination (`limit`, `cursor`). Default is `"standard"`.

```json
// Request: query_parameter
{
  "entity_ref": "Bramston",           // alias/typo resolved automatically (FR-05)
  "pdef_id": "pdef:piping:design-pressure",
  "context_filter": null,             // omitted -> returns ALL qualified slots (FR-02)
  "detail_level": "standard"
}

// Response
{
  "ledger_seq": 48210,
  "resolved_entity": {
    "entity_id": "ent:loc:barmston-pumping-station",
    "canonical_name": "Barmston Pumping Station",
    "resolved_from_alias": "Bramston",
    "maturity": "feed_complete_hazop"
  },
  "slots": [
    {
      "slot_id": "slot:barmston-pumping-station:design-pressure:4c11e9a0",
      "slot_status": "authoritative",
      "slot_flags": ["has_caveat", "has_open_hold"],
      "context_qualifier": { "physical_boundary": "outlet_upstream_34_hv_008", "design_case": "design_pressure" },
      "authoritative_value": {
        "assertion_id": "asrt:019b7a11-002",
        "canonical": { "value": 281.5, "unit": "barg", "dimension": "pressure_gauge" },
        "verbatim": { "value": "281.5 (Note 1)", "unit": "barg" },
        "verification_state": "human_verified",
        "derivation_method": "engineering_decision",
        "confidence": 0.99,
        "provenance": { "artifact_rev_id": "art:K02@rev:2015-12", "page": 54, "section": "4.6", "table": "Barmston Outlet Conditions" },
        "caveats": [
          {
            "marker": "Note 1",
            "caveat_type": "footnote_override",
            "semantic_effect": "modifies_basis",
            "verbatim_text": "Following Year 10 operation there may be a requirement to up-rate the pumps at Barmston... equipment, piping and instrumentation installed for Year 1 should have its suitability assessed for the increased pressure."
          }
        ]
      }
    }
  ],
  "inherited_constraints": [
    { "req_id": "req:ts:hipps-sil3", "summary": "SIL 3 HIPPS downstream of Barmston pumps protects offshore pipeline from blocked discharge." }
  ],
  "coverage_warnings": [
    { "code": "UNPARSED_DRAWING_PAGES", "artifact_rev_id": "art:K31@rev:2016-01", "unparsed_pages": 64, "message": "T&S P&IDs are image-only; valve/instrument tags not fully verified." }
  ]
}
```

Additional core query tools:
- `trace_graph(start_id, direction="both"|"forward"|"backward", rel_types[], max_depth=4, detail_level="summary")` (FR-07)
- `query_decisions(entity_ref, topic, include_rejected_alternatives=true)` (FR-15, FR-16)
- `query_constraints(entity_ref, discipline)` — returns local + inherited plant-wide/zone constraints via `CONTAINS` (FR-09)
- `list_conflicts(scope, status="open")`, `list_holds(scope, phase, blocking_only=true)`, `list_stale_slots(scope)` (FR-11, FR-13, FR-25)
- `generate_handover_brief(scope_entity_id, baseline_id)` (FR-27)
- `diff_baselines(from_baseline_id, to_baseline_id, scope)` (FR-14)

### 3.3 Preflight Write Check (`preflight_write`)

Before writing or submitting a proposal, an agent calls **`preflight_write`** with the exact intended mutation payload. It runs inside a read-only/rolled-back transaction against the current snapshot and returns a deterministic verdict without side effects:

```json
// Request: preflight_write
{
  "operation": "commit_assertion",
  "payload": {
    "entity_ref": "ent:asset:offshore-pipeline-600mm",
    "pdef_id": "pdef:piping:maop",
    "context_qualifier": { "design_case": "design_maop", "lifecycle_period": "feed_baseline" },
    "value": 235,
    "unit": "barg",
    "verbatim_value": "235",
    "verbatim_unit": "barg",
    "expected_slot_version": 4,
    "provenance": { "artifact_rev_id": "art:K05@rev:2016-02", "page": 30, "section": "3.19" }
  }
}

// Response
{
  "verdict": "REQUIRES_PROPOSAL_AND_HUMAN_APPROVAL",
  "direct_commit_allowed": false,
  "reasons": [
    { "code": "GOVERNANCE_TIER_SAFETY_CRITICAL", "detail": "pdef:piping:maop on offshore-pipeline-600mm is classified safety_critical." },
    { "code": "WOULD_CREATE_CONFLICT", "detail": "Active authoritative assertion asrt:019b7a01-001 asserts 182 barg (art:K02@rev:2015-12 p.55)." }
  ],
  "unit_check": { "status": "ok", "canonical_value": 235, "canonical_unit": "barg", "delta_from_current": "+53 barg (+29.1%)" },
  "required_approver_roles": ["role:lead_piping_engineer", "role:process_safety_engineer"],
  "estimated_impact": { "dependent_slots": 9, "dependent_requirements": 4, "affected_safety_studies": ["art:K12@rev:2016-01"] },
  "recommended_next_call": "create_change_proposal"
}
```

### 3.4 Write Operations & Notifications

Write tools (all require `idempotency_key` and `expected_version` / `base_ledger_seq`):
- `ingest_assertion` (adds an immutable source-backed assertion; auto-detects conflicts; sets `provisional` if below confidence threshold or safety-critical)
- `create_change_proposal` / `submit_change_proposal` (stages baseline change + auto-builds human review package)
- `record_human_decision` (human-authenticated principal only: `approve`, `reject`, `request_rework` with mandatory `rationale`)
- `resolve_propagation_item` (marks a `stale_pending_propagation` slot re-verified or updated with new provenance)
- `register_assumption` / `invalidate_assumption` (cascades staleness to all `DEPENDS_ON` targets)
- `register_hold` / `close_hold`
- `upsert_workspace` (checkpoints agent working state)

**Change Notifications:**
- **Pull cursor (primary, crash-safe):** `poll_events(since_seq, event_types[], scope_entity_id, limit)` reads directly from `ledger_event`. Agents store their last processed `ledger_seq` in `agent_workspace`, guaranteeing at-least-once delivery across restarts.
- **Push (optional low-latency trigger):** PostgreSQL `LISTEN/NOTIFY` bridged to SSE/webhooks wakes idle agents (e.g., Consistency Agent on `ASSERTION_INGESTED`, Change-Impact Agent on `PROPOSAL_SUBMITTED`), which then pull the exact batch via `poll_events`.

---

## 4. Governance

### 4.1 Governance Tiers & Hard Authority Boundaries (FR-21, FR-22, Constraint 1)

| Tier | Examples | Agent Permissions | Mandatory Human Sign-Off |
|---|---|---|---|
| `informational` | Typo alias mapping, editorial notes, doc metadata | Direct commit (logged) | None (auditable) |
| `routine_technical` | Non-critical equipment metadata, high-confidence table extractions | Direct commit if deterministic validators pass | Async spot-audit |
| `interface_cross_scope` | TP-13 CO₂ temp/O₂ spec, custody-transfer metering, onshore/offshore handoff | Propose & impact-analyze only | Dual-party human approval from **both** owning orgs (FR-08) |
| `commercial_regulatory` | EA EU ETS metering ruling, COMAH LOX tank count, CAPEX/OPEX VE trade-offs | Propose & impact-analyze only | Commercial/Regulatory Manager + Project Manager |
| `safety_critical` | MAOP/MIP, min design temp (-55°C), SIL 3 HIPPS, relief setpoints, dispersion limits, ALARP | Propose & impact-analyze only | Lead Discipline Engineer + Process Safety / HSE Engineer |

**Enforcement Mechanism:** A PostgreSQL `BEFORE INSERT OR UPDATE` trigger on `parameter_slot`, `requirement`, and `change_proposal` checks `actor_principal.principal_type` and `actor_roles`. If an agent principal attempts to set `authoritative_assertion_id` or `status = 'approved'` on any tier ≥ `interface_cross_scope`, the database raises an exception, rolls back the state change, and writes a `GOVERNANCE_BYPASS_ATTEMPT` row to `ledger_event` (via an autonomous audit writer).

### 4.2 Change Management, Review Packages & Propagation (FR-12, FR-13, FR-23, QA-07)

1. **Isolated Proposal:** Agent calls `create_change_proposal` with proposed slot updates, decision link, and rationale.
2. **Automatic Review Package Assembly (FR-23):** On `submit_change_proposal`, the system runs a recursive CTE over `graph_edge` (`DEPENDS_ON`, `SATISFIED_BY`, `GOVERNED_BY`) and materializes a self-contained `review_package_json`:
   - Side-by-side diff (old canonical + verbatim vs. new canonical + verbatim, with delta and caveats),
   - Direct source citations (`artifact_rev_id`, page, section, table, verbatim excerpt) for 1-jump human verification (QA-07),
   - Transitive impact list (affected equipment, calculations, safety studies, interfaces),
   - Violated or affected requirements (including inherited plant-wide constraints like K05 §3.4),
   - Related historical `rejected_alternative` records so reviewers see past dead ends.
3. **Human Sign-Off:** Authorized human(s) authenticate (OIDC/SSO with signed approval token) and call `record_human_decision` with mandatory rationale.
4. **Atomic Commit & Staleness Cascade (FR-13):** Once all required approvers sign off, a single DB transaction:
   - Supersedes the prior assertion (`SUPERSEDES` edge),
   - Updates `parameter_slot.authoritative_assertion_id`,
   - Marks **100%** of transitively dependent assertions/slots/deliverables with `stale_pending_propagation` and inserts rows into `propagation_queue(prop_item_id, trigger_decision_id, target_id, assigned_discipline, status='open')`,
   - Emits `PROPOSAL_APPROVED` and `PROPAGATION_REQUIRED` events to `ledger_event`.

### 4.3 Requirements, Verification, Holds, Assumptions & Rejected Alternatives (FR-06, FR-07, FR-15–FR-17, FR-25)

- **Hold-Blocking Invariant (FR-25):** A DB trigger prevents setting `requirement.verification_status = 'verified'` or approving an AFC baseline if any open `hold_item` with `blocking_severity IN ('blocks_verification', 'blocks_afc')` has an active `BLOCKS` edge to that requirement or its implementing slots.
- **Assumption Invalidation Cascade (FR-17):** Calling `invalidate_assumption(assumption_id, reason, evidence_ref)` atomically transitions the assumption to `invalidated` and sets `stale_pending_propagation` on 100% of entities/slots linked via `DEPENDS_ON` (e.g., invalidating K34's 75% generic pump efficiency flags all Barmston pump sizing and flow-assurance slots).
- **Rejected Alternatives & Reopen Conditions (FR-16):** Every `decision_record` can link 0..N `rejected_alternative` records. Each carries structured `reopen_conditions[]` (e.g., `{"premise": "Offshore power cable CAPEX drops below £20M", "linked_assumption_id": "..."}`). Institutional-memory queries (`query_decisions`) surface both selected and rejected options in one response.

### 4.4 Cross-Document Conflict Detection & Multi-Org Confidentiality (FR-11, Constraint 3)

- **Deterministic Slot Conflicts:** Whenever a new active assertion enters a `parameter_slot`, the DB compares its canonical value/range (converted to the slot's canonical unit) against existing active assertions in that slot using `parameter_def.tolerance_policy`. Any mismatch creates/updates a `conflict_record` and adds `"conflicted"` to `slot_flags[]`.
- **Narrative & Structural Conflicts:** When a decision eliminates a system or changes a basis (e.g., removing offshore booster pumps), the Consistency Agent queries all assertions and requirements referencing `ent:sys:offshore-booster-pumps` and opens `narrative_contradiction` conflict records (e.g., flagging K39's reference to "future booster pump suction pressure").
- **Confidentiality Boundaries (Constraint 3):** PostgreSQL Row-Level Security (RLS) restricts `org_private` rows to principals of `owning_org_id`. A system-scoped Consistency Agent can evaluate `interface_shared` and boundary-linked assertions across orgs and emit redacted conflict alerts (`"Conflict detected on TP-13 export temperature; contact CPL/NGC interface leads"`) without exposing proprietary internal cost models.

### 4.5 Phase Handover & Maturity Tracking (FR-26, FR-27)

- Each subsystem (`entity`) maintains its own `maturity_level` and completed verification gates (`HAZID`, `HAZOP`, `SIL_ALLOCATION`, `LOPA`, `IDC`, `AFC`), accurately representing asymmetric maturity after an early termination (UC-14).
- `generate_handover_brief(scope_entity_id, baseline_id)` executes a deterministic query assembling all 7 required sections (FR-27): (1) authoritative baseline parameters with maturity levels, (2) open conflicts, (3) open propagation queue items, (4) open holds/TBCs/deferred scope, (5) active & unvalidated assumptions, (6) key decisions, and (7) rejected alternatives with reopen conditions—every item carrying a verifiable `source_locator`.

---

## 5. Ingestion of Messy Artifacts & Honest Partial-Coverage Signaling

Engineering corpora mix narrative PDFs, dense landscape tables with footnotes (K02, K23, K24), and 70-page scanned/image-only P&IDs (K31). ESoT handles this via a **4-stage asynchronous ingestion pipeline** (QA-08) with explicit coverage tracking (FR-18, FR-19, FR-20, QA-05).

### 5.1 Artifact & Per-Page Coverage Schema

- **`artifact(artifact_id, doc_code, title, discipline, owning_org_id, artifact_kind)`** (`report`, `basis_of_design`, `hmb_table`, `equipment_list`, `pid_drawing`, `pfd_drawing`, `safety_study`, `correspondence`).
- **`artifact_revision(artifact_rev_id, artifact_id, rev_label, issue_date, sha256, object_uri, page_count, ingestion_status, ingestion_progress_pct)`**.
- **`artifact_page_coverage(artifact_rev_id, page_num, region_id, page_kind, extraction_mode, text_char_count, image_area_ratio, confidence_score, unparsed_reason, linked_entity_ids[])`**:
  - `extraction_mode`: `text_parsed`, `table_parsed`, `vlm_visual_parsed`, `human_transcribed`, `unparsed_image_only`, `failed`.
  - For K31 (70-page P&IDs with text captions only), pages with `text_char_count < threshold` and `image_area_ratio > 0.6` are explicitly marked `unparsed_image_only` with `linked_entity_ids` derived from drawing title-block/caption metadata (e.g., `C001/15/28/99/GD000/0004`).

### 5.2 Handling Specific Real-World Messiness

1. **Footnoted Tables (K02 Table 4.12, K23 Stream Tables — FR-03):**
   - Table extraction preserves cell-level markers (`(Note 1)`, `Note 1`, `*`, `†`), locates the matching footnote block on the same or following page, and attaches an `assertion_caveat` row atomically with the `assertion`.
   - If a footnote contains numeric/design language (`"235 barg"`, `"uprate"`, `"except"`, `"limited to"`), the extractor classifies `semantic_effect = 'modifies_basis'` and lowers auto-validation eligibility so a Consistency Agent or human reviewer reconciles the table cell against the footnote override.
2. **Unit & Naming Drift (FR-04, FR-05):**
   - A deterministic regex + unit-grammar parser normalizes `448MWe`/`448 MWe` → `(448, MWe, power_electric)`, `20oC`/`20°C` → `(20, degC, temperature_celsius)`, `bar g`/`barg` → `barg`. Ambiguous bare `"bar"` or `"MW"` is NOT silently guessed: it is tagged `unit_ambiguous = true`, held as `provisional`, and queued for human/discipline confirmation.
   - Entity names pass through `entity_alias` exact + fuzzy matching; high-confidence typo matches (`Bramston` → `Barmston`) link to the canonical entity while logging `resolved_from_alias` for auditability; unrecognized tags create a `provisional` candidate entity rather than silently merging.
3. **Human Verification Queue (FR-19):**
   - Assertions enter `human_verification_queue` if: (a) `extraction_confidence < 0.90`, (b) `extraction_method = 'vlm_visual'`, (c) `unit_ambiguous = true`, (d) `caveat.semantic_effect = 'modifies_basis'`, or (e) `governance_tier IN ('interface_cross_scope', 'commercial_regulatory', 'safety_critical')`.
   - Provisional assertions are queryable (clearly flagged `verification_state: "provisional"`), never promoted to `authoritative_assertion_id` without passing validation/human approval.
4. **Revision Diffing on Re-Ingestion (FR-20):**
   - When `art:K02@rev:2016-02` arrives after `art:K02@rev:2015-12`, the pipeline aligns extracted assertions against the prior revision by `(entity_id, pdef_id, context_hash, source_section)`:
     - **Unchanged value & caveats:** Links the new revision as additional provenance and **preserves** the existing `human_verified` state and human annotations.
     - **Modified value:** Creates a new `assertion` linked via `SUPERSEDES` (or `conflict_record` if governance requires approval) and emits a revision diff summary.
     - **Removed assertion:** Marks the prior assertion `absent_in_latest_rev` and flags it for review rather than deleting it.

### 5.3 Honest Coverage Signaling (QA-05)

Every query computes `coverage_warnings[]` by joining the queried entity (and its parent/child subsystems) against `artifact_page_coverage` (`extraction_mode = 'unparsed_image_only'`), provisional assertions, open holds, and subsystem `maturity_level`. An agent can never mistake a partially parsed corpus or a HAZID-only subsystem for verified construction truth.

---

## 6. Requirements & Quality-Attribute Traceability Table

| Spec ID | Requirement / Quality Attribute | Satisfying Design Element(s) | Status |
|---|---|---|---|
| **FR-01** | Complete value provenance | `assertion` NOT NULL `artifact_rev_id`, `source_locator` JSONB, `authoring_org_id`, `derivation_method`; DB rejects writes without provenance | Satisfied |
| **FR-02** | Context-qualified values | `parameter_slot` keyed by `(entity_id, pdef_id, context_hash)`; unfiltered `query_parameter` returns all qualified slots | Satisfied |
| **FR-03** | Footnotes, caveats & conditional qualifiers | `assertion_caveat` table with `semantic_effect`; always joined inline in query responses; table-footnote linker in ingestion | Satisfied |
| **FR-04** | Dimensional units & verbatim preservation | `dimension_registry` + `unit_conversion` separating `barg`/`bara`, `MWe`/`MWth`, mole/mass/vol fractions; `verbatim_value`/`verbatim_unit` NOT NULL | Satisfied |
| **FR-05** | Canonical entity resolution & aliases | `entity` URN + `entity_alias` mapping tags, legacy names, and source typos (`Bramston`→`Barmston`) | Satisfied |
| **FR-06** | Structured requirements capture & decomposition | `requirement` table with stable URN, `parent_req_id`, priority, owner, verification method/status, `DECOMPOSES_INTO` edges | Satisfied |
| **FR-07** | Bidirectional traceability | Typed `graph_edge` table + `trace_graph` recursive CTE supporting forward/backward bounded-depth traversal | Satisfied |
| **FR-08** | Multi-org interface & battery-limit control | `interface_boundary` linking both orgs & required dual approver roles; DB trigger enforces dual human sign-off; PostgreSQL RLS | Satisfied |
| **FR-09** | Plant-wide & cross-discipline constraints | `requirement.scope_entity_id` + `is_inherited` traversed over `CONTAINS` hierarchy via `query_constraints` | Satisfied |
| **FR-10** | Immutable history & supersession | Insert-only `assertion`/`requirement`/`decision_record`, `SUPERSEDES` edges, `ledger_event`, point-in-time queries | Satisfied |
| **FR-11** | Automated cross-document conflict detection | Row-locked `parameter_slot` check on ingest creates `conflict_record` + `"conflicted"` flag; Consistency Agent adds `narrative_contradiction` conflicts | Satisfied *(narrative conflicts rely on agent/graph edges)* |
| **FR-12** | Change proposal & impact analysis workflow | Isolated `change_proposal` + `proposal_item` tables; recursive CTE impact computation on submit | Satisfied |
| **FR-13** | Propagation tracking after approved changes | Atomic approval transaction sets `stale_pending_propagation` on 100% of `DEPENDS_ON` targets and populates `propagation_queue` | Satisfied |
| **FR-14** | Baseline snapshots & phase-gate freezes | `baseline_snapshot` + `baseline_entry` pinned to `ledger_seq`; `diff_baselines` query | Satisfied |
| **FR-15** | First-class decision & rationale records | `decision_record` with authority, criteria JSON, evidence refs, external correspondence ref, conditionality | Satisfied |
| **FR-16** | Rejected alternatives & reconsideration triggers | `rejected_alternative` linked to `decision_record` with structured `rejection_reasons_json` and testable `reopen_conditions[]` | Satisfied |
| **FR-17** | Explicit assumption register & invalidation cascading | `assumption` table + `invalidate_assumption` transaction cascading `stale_pending_propagation` over `DEPENDS_ON` edges | Satisfied |
| **FR-18** | Multi-modal artifact registration & partial extraction fidelity | `artifact`, `artifact_revision`, `artifact_page_coverage` tracking per-page/region `extraction_mode` and confidence | Satisfied |
| **FR-19** | Human verification queue for low-confidence extractions | `verification_state = 'provisional'` gating + `human_verification_queue` for low-confidence, visual, ambiguous-unit, or safety-critical items | Satisfied |
| **FR-20** | Source re-ingestion & revision diffing | Revision alignment by `(entity_id, pdef_id, context_hash, source_section)` preserving `human_verified` state on unchanged assertions | Satisfied |
| **FR-21** | Governance tier & authority boundary classification | 5-tier `governance_tier` on slots/requirements/decisions; DB trigger rejects & logs agent bypass attempts | Satisfied |
| **FR-22** | Mandatory human approval for safety-critical & commercial commitments | DB trigger requires authenticated `human` principal + required role + rationale on `safety_critical`, `commercial_regulatory`, `interface_cross_scope` | Satisfied |
| **FR-23** | Review-ready decision packages for human sign-off | Auto-assembled `review_package_json` on proposal submission with diff, citations, impact list, requirements, rejected alternatives | Satisfied |
| **FR-24** | Complete attribution & non-repudiable audit trail | Hash-chained, append-only `ledger_event` distinguishing `agent` vs `human` principals with timestamps | Satisfied |
| **FR-25** | Open holds, TBC/TBD & deferred-scope management | `hold_item` + `BLOCKS` edges; DB trigger blocks requirement verification/AFC while blocking holds are open | Satisfied |
| **FR-26** | Subsystem maturity & verification-level tracking | Per-entity `maturity_level` and completed safety/design gate list returned in queries and `orient` | Satisfied |
| **FR-27** | Phase-handover & onboarding briefing generation | `generate_handover_brief` assembling all 7 citation-backed inventories for any scope/baseline | Satisfied |
| **FR-28** | Cross-domain & full-lifecycle extensibility | Data-driven `domain_registry`, `entity_type_registry`, `parameter_def`, `dimension_registry` | Satisfied |
| **QA-01** | Bounded context cost | `orient` (~1–2 KB), `detail_level` progressive disclosure, scoped filters, cursor pagination | Satisfied |
| **QA-02** | Recoverability after context loss | Externalized `agent_workspace` + `poll_events(since_seq)` enabling ≤3-call cold recovery | Satisfied |
| **QA-03** | Unambiguous addressing & response semantics | Stable URNs + explicit `slot_status` enum + `slot_flags[]` distinguishing missing, unextracted, provisional, stale, conflicted, authoritative | Satisfied |
| **QA-04** | Concurrency & multi-agent isolation safety | OCC `version` checks, `SELECT ... FOR UPDATE` on slot conflict checks, isolated proposals | Satisfied |
| **QA-05** | Honest uncertainty & partial-coverage signaling | `coverage_warnings[]` automatically populated from `artifact_page_coverage`, provisional counts, open holds, and maturity | Satisfied |
| **QA-06** | Idempotency & safe retryability | Transactional `idempotency_ledger` + natural ingestion dedup keys | Satisfied |
| **QA-07** | Explainability & fast human auditability | Plain-language `review_package_json` with direct `(artifact_rev_id, page, section, table, bbox)` jump pointers | Satisfied |
| **QA-08** | Interactive query latency & scalable ingestion | Indexed PostgreSQL projections + recursive CTEs (<100ms point, <2s multi-hop) + async per-page worker pool | Satisfied |

**Summary:** 36 of 36 numbered requirements and quality attributes satisfied (FR-11 noted as relying on Consistency Agent + entity graph edges for purely narrative contradictions).

---

## 7. Key Design Decisions, Rejected Alternatives & Known Weaknesses

### 7.1 Key Design Decisions & Rejected Alternatives

1. **Single Transactional PostgreSQL Core vs. Polyglot Store (Neo4j + EventStoreDB + Vector DB)**
   - *Decision:* PostgreSQL handles ledger events, projections, typed graph edges, full-text search, and RLS; object storage holds raw PDFs/drawings.
   - *Rejected Alternative:* Dedicated graph DB (Neo4j) + separate event store + vector DB.
   - *Why Rejected:* Cross-store writes break ACID atomicity between assertion insertion, conflict detection, staleness cascading, and human approval gating. Project scale (10⁴–10⁵ entities, 10⁵–10⁶ edges) fits comfortably in PostgreSQL with sub-second recursive CTEs.

2. **Explicit `ParameterSlot` + Immutable `Assertion` Split vs. Event-Sourced Single Entity Document**
   - *Decision:* Separate `entity`, `parameter_slot`, and immutable `assertion` rows.
   - *Rejected Alternative:* Storing an entity as a versioned JSON document whose fields are patched on each update.
   - *Why Rejected:* JSON patching conflates "document K05 claims 235 barg" with "K12 claims 182 barg", making simultaneous competing assertions, per-cell provenance, and inline footnotes awkward and prone to silent overwrites.

3. **Database-Enforced Governance Triggers vs. Application/Agent-Middleware Checks**
   - *Decision:* Enforce provenance NOT NULL, human-only approval gates, and hold-blocking invariants inside PostgreSQL triggers/constraints.
   - *Rejected Alternative:* Checking governance rules only in the API server or agent tool wrappers.
   - *Why Rejected:* Safety-critical and regulatory accountability (Constraint 1, FR-22) must hold even if a new agent, batch script, or buggy service connects to the store.

4. **Pull-Based Ledger Cursors (`poll_events`) as Primary Notification vs. Ephemeral Pub/Sub (Kafka/Redis Streams only)**
   - *Decision:* `ledger_event` is both the audit log and the durable event stream, with optional `LISTEN/NOTIFY` push wakeups.
   - *Rejected Alternative:* Separate message broker as primary notification bus.
   - *Why Rejected:* Eliminates dual-write/outbox complexity and guarantees a restarted agent never misses an event between its last checkpoint `base_ledger_seq` and current `ledger_seq`.

5. **Strict Dimensional Typing (`barg` ≠ `bara`, `MWe` ≠ `MWth`) vs. Generic Pint/UCUM Physical Units**
   - *Decision:* Custom `dimension_registry` separating gauge/absolute pressure, electrical/thermal power, and mole/mass/volume fractions.
   - *Rejected Alternative:* Standard physical-unit library treating all pressures as `Pa` and all powers as `W`.
   - *Why Rejected:* Standard libraries happily compare `448 MWe` with `448 MWth` or `182 barg` with `182 bara` without warning—exactly the failure modes observed in White Rose (FR-04).

### 7.2 Known Weaknesses & Mitigations

1. **Context-Qualifier Normalization Drift:** If two ingestion agents encode slightly different `context_qualifier` keys for the same operating case (e.g., `{"lifecycle_period": "post_year_10"}` vs. `{"lifecycle_period": "year_10_plus"}`), they will hash to different `parameter_slot`s and miss deterministic conflict detection.
   - *Mitigation:* Controlled vocabulary enum for qualifier keys/values + Consistency Agent periodic cross-slot similarity check on the same `(entity_id, pdef_id)`.
2. **Narrative-Only Contradictions:** Deterministic conflict detection catches structured slot mismatches automatically, but prose-only contradictions (e.g., K39 mentioning "future offshore booster pump suction pressure" without a numeric MAOP field) require linking prose statements to `entity_id`s (`ent:sys:offshore-booster-pumps`) and running the Consistency Agent.
3. **Visual Drawing Extraction Accuracy (K31 P&IDs):** The data model honestly flags `unparsed_image_only` regions and routes visual extractions to human verification, but cannot by itself make OCR/VLM reading of dense scanned P&IDs 100% accurate. Human verification remains essential for safety-critical P&ID tags.
4. **Human Approval Bottleneck (Review Fatigue):** Routing too many low-severity items to `human_verification_queue` could recreate the rubber-stamping problem FR-23 warns against.
   - *Mitigation:* Strict tiering (`routine_technical` auto-validates when deterministic unit/range/schema checks pass and confidence ≥ 0.90), reserving human queues for safety-critical, interface, commercial/regulatory, and genuinely ambiguous items, always bundled into concise `review_package_json` diffs.
