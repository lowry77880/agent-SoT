# agent-SoT Clean-Room Governance Kernel Specification

This document states every governance invariant enforced by the clean-room
governance kernel (`kernel/decide.py`). The kernel exposes a single pure
function:

```python
decide(state, event, principal) -> Decision(allow: bool, reasons: list[str])
```

All authorization rules live as declarative data in a single table (`RULES`)
with a closed vocabulary validated at import time. Unknown event types, unknown
entity kinds, unknown roles, or unknown rule-table values fail closed.

---

## Core Axioms

### 1. Default Deny (Closed World)
- Only the 29 event types defined in `schemas/event.schema.json` and the 18
  entity kinds defined in `schemas/entity.schema.json` (plus the `"policy"` and
  `"store"` scopes) are recognized.
- Any event whose `(event_type, scope)` pair is not explicitly listed in
  `RULES`, or whose `kind` / `role` / `status` is outside the closed
  vocabulary, is denied.

### 2. Identity Comes Only from the Credential
- `decide(state, event, principal)` **completely ignores** all identity fields
  inside `event` and `event.payload` (`actor`, `role`, `principal_type`,
  `actor_assurance`, `party`).
- Authorization depends solely on the authenticated `principal` argument
  (`actor`, `role`, `principal_type`, `assurance`, `party`).
- When an allowed event is applied to state (`apply_event`), recorded
  attribution (`actor`, `role`, `principal_type`, `actor_assurance`, `party`,
  and candidate `author`) is stamped strictly from `principal`.
- A missing credential (`principal is None`) or `assurance != "token_bound"`
  fails closed on every rule requiring `token_bound` or `token_bound_human`.

### 3. Revoked Principals Cannot Write
- If `principal.actor` is present in `state["revoked_principals"]`, **every**
  event is unconditionally denied, regardless of event type, role, or governed
  mode.
- Revoking a principal (`principal.revoked`) requires a `token_bound` `human`
  with role `admin`, and irreversibly latches `governance_enabled = True`.

### 4. Governed Mode Is Irreversible
- `state["governance_enabled"]` begins `False` on a fresh store and is latched
  to `True` by `store.governance_enabled`, `policy.updated`, or
  `principal.revoked` (each of which requires a `token_bound` `human` `admin`).
- No event type, payload, or policy change can set `governance_enabled` back to
  `False`. Once latched, governed mode is permanent.

### 5. Sequential Batch Evaluation
- A batch of events `[e1, e2, ...]` is **never** evaluated against a static
  base state.
- `decide_batch(state, events, principals)` evaluates `e1` against `state`,
  applies `e1` to a working copy of state if allowed, then evaluates `e2`
  against the updated state, and so on. If any event in a batch is denied, the
  entire batch is rejected atomically.

---

## Domain & Governance Invariants

### 6. Open Holds Block Governed Writes & Hold Scope Is Protected
- An entity of kind `hold_item` is **open** whenever its `data.hold_status`
  (default `"open"`) is not `"closed"` or `"released"`.
- Its blocked scope is `data.blocks` (exact entity IDs or `fnmatch` glob
  patterns).
- While a hold is open, it blocks:
  - `entity.revised` on any blocked target (except a pure candidate-only
    revision on a non-tier field; see Invariant 13),
  - `status.changed` on any blocked target (to **any** status, including
    `Calculated`, `Preliminary`, or `Verified`),
  - `conflict.resolved` on any blocked target,
  - `approval.recorded` on any blocked target,
  - `issue.resolved` on any blocked issue,
  - `waiver.granted` whose `payload.targets` includes any blocked target,
  - `input_set.defined` whose `payload.overrides` includes any blocked target,
  - `entity.created` whose `subject` matches a wildcard open hold.
- **Hold scope protection:** Creating a `hold_item` on a governed store or with
  wildcard `blocks`, or revising, closing, rescoping, or changing status/tags/
  title/refs on any `hold_item`, requires a `token_bound` `human` with role
  `admin` or `reviewer`.

### 7. Interface-Controlled Targets Require Version- & Payload-Bound, Single-Use Dual-Party Human Approval
- An entity of kind `interface_boundary` controls `subject` if `subject`
  matches any entry in `data.controlled_targets` or `data.scope_targets` (exact
  ID or `fnmatch` glob).
- Governed mutations to a controlled target (`entity.revised` non-candidate,
  `status.changed` to any status, `conflict.resolved`, or `entity.created` as
  `Verified` matching a wildcard interface) require authentic, unconsumed
  `approval.recorded` events covering **all** distinct required `parties` of
  every controlling interface (minimum 2 distinct parties and distinct actors):
  - Each approval must have `decision == "approved"`, `principal_type == "human"`,
    `actor_assurance == "token_bound"`, and a non-revoked `actor`.
  - **Party binding:** An approval's `party` is stamped exclusively from
    `principal.party` at approval time. `interface_boundary` party mappings
    (`parties`, `party_actors`, `party_roles`) cannot be rewritten by agents.
  - **Version binding:** For an existing entity, each approval must have
    `target_version == before["version"]` (matching the target's current
    version).
  - **Payload binding:** Each approval must carry a `payload_hash` equal to
    `canonical_payload_hash(event)` (the SHA-256 hash of the event's canonical
    type, subject, status, and mutation payload).
  - **CR-mediated approvals:** If an approval is recorded on a `change_request`
    referenced by `payload.change_request` or `payload.change_request_ref`, the
    CR must exist, `subject` must be in the approval's snapshotted
    `approved_targets`, `approval.cr_version == cr["version"]` (preventing
    post-approval CR target-swapping), and `target_version` and `payload_hash`
    must match.
  - **Non-reuse:** Every consumed approval `event_id` is added to
    `state["consumed_approvals"]` when the governed write is applied and can
    never be used again.
- **Interface boundary protection:** Creating an `interface_boundary` on a
  governed store or with wildcard targets requires a `token_bound` `human`
  (`admin`/`reviewer`), at least 2 distinct parties, and (if `known_parties` is
  configured) all parties must be known. Editing any field (`parties`,
  `party_actors`, `party_roles`, `controlled_targets`, `scope_targets`,
  `parameters`, `tags`, `title`, `refs`, `status`) on an `interface_boundary`
  requires `token_bound` `human` (`admin`/`reviewer`), and editing protected
  boundary scope/party keys on an existing interface also requires dual-party
  human approval from the existing parties.

### 8. Verified Interfaces Require All Party Sign-Offs
- Creating an `interface_boundary` directly in `status == "Verified"` is always
  denied (authentic sign-offs cannot exist before the entity exists).
- Promoting an `interface_boundary` to `status == "Verified"` (via
  `status.changed` or `entity.revised`) requires a `token_bound` `human`
  (`admin`/`reviewer`) **and** authentic, unconsumed `token_bound` `human`
  `approval.recorded` sign-offs on that interface from all distinct listed
  parties (at least 2 distinct parties and distinct actors) matching the
  interface's current `version`.

### 9. Safety-Critical & Tier-Protected Values Require a Token-Bound Human
- Protected tier data keys (`TIER_DATA_KEYS`): `governance_tier`,
  `approval_tier`, `criticality`, `safety_critical`, `commercial_commitment`,
  `safety_tier`, `safety_class`.
- Protected tier values / tags (`HUMAN_REQUIRED_TIERS`): `safety_critical`,
  `regulatory`, `commercial_binding`, `tier_1`, `critical`, `safety` (or
  boolean `True` for `safety_critical` / `commercial_commitment`).
- An entity is **tier-protected** if any `TIER_DATA_KEYS` value (after
  unwrapping any candidate `governing_value` envelope) or any tag in
  `entity.tags` is in `HUMAN_REQUIRED_TIERS`.
- Candidate-wrapping any key in `TIER_DATA_KEYS` is **always forbidden**.
- Any non-candidate mutation (`entity.revised`, `status.changed`,
  `approval.recorded`, `conflict.resolved`) to a tier-protected entity
  (including metadata, `title`, `tags`, `refs`, `field_provenance`,
  `maturity_level`, `completed_gates`, `aliases`, `page_coverage`), any attempt
  to add, strip, or downgrade a tier key or tier tag (even on a `Preliminary`
  entity), or creating a `Verified` tier-protected entity requires a
  `token_bound` `human` (`admin`/`reviewer`).

### 10. Conflict Preservation, Append-Only Competing Values & Separate Human Resolution
- A field `f` has an **open conflict** if `field_provenance[f]` has
  `kind == "conflicted"` or a non-empty `competing` list.
- On `entity.revised`:
  - Embedding `"conflict_resolution"` anywhere inside `field_provenance` is
    always denied.
  - Non-candidate writes to `data[f]` for an openly conflicted field `f` are
    denied.
  - In `field_provenance[f]`, deleting `f`, changing `kind` away from
    `"conflicted"`, or removing/modifying any existing entry in `competing[]`
    is denied (`competing[]` is strictly append-only).
- Resolution is permitted **only** via the separate `conflict.resolved` event:
  - Requires a `token_bound` `human` (`admin`/`reviewer`).
  - Target `payload.field` **must** currently have an open conflict on
    `subject`.
  - Must also satisfy open-hold checks (Invariant 6) and dual-party interface
    checks (Invariant 7).

### 11. Nothing with an Open Conflict or Open Missing Input Can Be Verified
- Any event that sets `status == "Verified"` (`entity.created`,
  `entity.revised`, `status.changed`, `project.defined`, `requirement.defined`,
  `decision.recorded`) is denied if:
  - Any field on the resulting entity has an open conflict, OR
  - Any open `missing_input` entity covers `subject` in its scope.

### 12. Open Missing Inputs Block Verified & Baselines Within Their Scope
- An entity of kind `missing_input` is **open** whenever `data.missing_status`
  (default `"open"`) is not `"resolved"` or `"closed"`.
- Its scope is `data.blocks` / `data.affects` / `data.scope_targets` (default
  `["*"]` if none are specified).
- An open `missing_input` blocks:
  - Setting `status == "Verified"` on any entity matching its scope (including
    the `missing_input` itself), and
  - `baseline.created` whenever any entity in the baseline's scope (or store
    entities if unspecified) matches the open `missing_input`'s scope.
- Closing, rescoping, or revising a `missing_input` requires a `token_bound`
  `human` (`admin`/`reviewer`).

### 13. Candidate-Only Revisions Are Strictly Scoped (No Piggybacking)
- A revision (`entity.revised`) on a normal domain entity qualifies as a **pure
  candidate-only revision** only when ALL of the following hold:
  1. `payload` does not modify `title`, `tags`, `refs`, `field_provenance`, or
     `status`.
  2. `payload.data` is non-empty and contains **no** key in `TIER_DATA_KEYS`.
  3. Every value in `payload.data` is a strict candidate envelope dict with
     `posture == "candidate"`, `"value"` present, and keys strictly within
     `{"posture", "value", "rationale", "source", "evidence", "author"}`
     (arbitrary `$candidates` dicts are not candidate envelopes).
- Pure candidate-only revisions do not overwrite governing values and are
  permitted for any `token_bound` contributor/reviewer/admin even on held,
  dual-party, or tier-protected entities.
- There is **no** metadata-only exemption (`maturity_level`, `completed_gates`,
  `aliases`, `page_coverage`, or empty `data` with `title`/`tags`/`refs`) on
  protected, held, or interface-controlled entities.

### 14. Policy Changes Require Separation of Duties with Authentic, Unconsumed Approvals
- `policy.updated` requires a `token_bound` `human` whose role is in the active
  policy's explicit `policy_admins` list (defaulting to `("admin",)` only when
  no explicit `policy_admins` list is configured; never silently widening to
  extra default roles).
- When an active policy exists with `separation_of_duties` enabled (`True` or
  `{"policy_update": True}`), `policy.updated` must supply either:
  - `payload.approval_ref`: an authentic, unconsumed `approval.recorded` event
    on `policy.authority` by a distinct `token_bound` `human` with a
    `policy_admins` role (matching `payload_hash` if present on the approval),
    OR
  - `payload.change_request_ref`: an unconsumed `change_request` currently
    targeting `policy.authority`, backed by an authentic, unconsumed
    `approval.recorded` event on that CR by a distinct `token_bound` `human`
    with a `policy_admins` role, where `"policy.authority"` was in the
    approval's snapshotted `approved_targets` AND `approval.cr_version ==
    cr["version"]` (blocking post-approval CR target-swapping).
- Used approvals and policy CRs are recorded in `consumed_approvals` /
  `consumed_policy_crs` upon application and cannot be replayed.

### 15. Governed Lifecycle & Store Events
- `checkpoint.sealed`: requires `token_bound` `admin`/`reviewer`; if
  `payload.archive_segment` is present (log rotation), requires `token_bound`
  `human` `admin`/`reviewer`.
- `rejected_alternative`: creating as `Verified`, revising, changing status, or
  recording `approval.recorded` requires `token_bound` `human`
  (`admin`/`reviewer`).
- `waiver.granted`, `waiver.closed`, `baseline.created`: require `token_bound`
  `human` (`admin`/`reviewer`) and respect open holds / open missing inputs.
- `input_set.defined` (with non-empty `overrides`) and `input_set.promoted`:
  require `token_bound` `human` (`admin`/`reviewer`) and respect open holds and
  tier protection.
- `change_request`: cannot be created with `cr_status == "approved"` or
  `status == "Verified"` by a non-human; revising or approving a CR requires
  `token_bound` `human` (`admin`/`reviewer`).
- `approval.recorded`: target entity must already exist (except
  `policy.authority`, which requires `token_bound` `human` in `policy_admins`);
  blocked by open holds on target; requires `token_bound` `human` on protected,
  governed, or CR targets.

---

## Strict Boundary, Single-Path Verification & Approval Amendments (Round 6)

### 16. Strict Boundary Validation (Pre-Rule, Fail-Closed)
- Before any rule is evaluated, `decide()` validates exact types on `event`,
  `event.payload`, and `principal`. Invalid inputs return `Decision(False, ...)`
  and never raise exceptions.
- **Exact container types:** `list` fields (`tags`, `refs`, `targets`, `blocks`,
  `controlled_targets`, `scope_targets`, `parties`, `affects`,
  `affected_targets`) must be exact `list` (never `tuple`, `set`, or `str`);
  `dict` fields (`data`, `field_provenance`, `overrides`, `entity_versions`,
  `policy`, `party_actors`, `party_roles`) must be exact `dict`.
- **Exact strings (no stripping):** Controlled strings (`type`, `subject`,
  `status`, `kind`, `actor`, `role`, `party`, `cr_status`, `hold_status`,
  `missing_status`, list items) must be non-empty `str` with `s == s.strip()`.
  Empty or whitespace-only `principal.actor` is rejected.
- **Closed payload keys:** Unknown keys inside `event.payload` are rejected
  against per-event-type `ALLOWED_PAYLOAD_KEYS`.
- **Reserved subjects:** `"policy.authority"` and `"store.governance"` cannot
  be created as entities (`entity.created`, `project.defined`,
  `requirement.defined`, `decision.recorded`).
- **Restricted glob patterns:** Scope patterns (`blocks`, `controlled_targets`,
  `scope_targets`, `affects`) may only be exact literals or a prefix ending in
  a single literal `*` (`"*"` or `"prefix.*"`). Bracket (`[...]`), `?`, and
  mid-string `*` wildcards are rejected.
- **Banned keys/wrappers anywhere:** `"conflict_resolution"` is rejected at any
  depth inside `field_provenance`. Pre-wrapped `{"governing_value",
  "candidates"}` dicts are rejected anywhere in `payload.data` or
  `conflict.resolved` `payload.value`. Candidate envelopes (`posture ==
  "candidate"`) are permitted only in `entity.revised` on normal domain
  entities (never on governed kinds, `TIER_DATA_KEYS`, or `conflict.resolved`).

### 17. Single Path to `Verified` & After-State Validation
- Entity creation events (`entity.created`, `project.defined`,
  `requirement.defined`, `decision.recorded`) cannot set `status == "Verified"`.
- `entity.revised` and `conflict.resolved` cannot change an entity's `status`.
  All status transitions (including promotion to `Verified`) funnel strictly
  through `status.changed` under its `("admin", "reviewer")` role rules.
- When `status` is omitted (`None`) on an already-`Verified` entity, `decide()`
  evaluates open-conflict and open-missing-input checks against the resulting
  **after-state** (`eff_status == "Verified"`), never just the delta.

### 18. Uniform Approval Binding, Party Mappings & Agent Separation of Duties
- **Mandatory `payload_hash` binding:** Every dual-party approval (including
  `interface_boundary` promotion via `status.changed` and boundary edits) and
  every policy SoD approval (`approval_ref` or `change_request_ref`) must bind
  `payload_hash == canonical_payload_hash(event)`, target, and version, and is
  selected and consumed once via one shared kernel helper across all event
  types.
- **Party mappings enforced:** When `party_actors` or `party_roles` is set on
  an `interface_boundary`, dual-party approvals must satisfy those mappings.
  Interface party validation (`>= 2` distinct parties, `known_parties`, valid
  mapping keys) runs on both `entity.created` and `entity.revised`.
- **No agent self-approval or self-verification:** An `agent` principal cannot
  record `approval.recorded` or promote to `Verified` via `status.changed` on
  an entity where `entity.last_actor == principal.actor`.
- **Candidate version stability:** Pure candidate-only revisions do not
  increment governing `version` or overwrite `last_actor`, so pending human
  approvals bound to `target_version` are not invalidated by agents.
- **Uniform hold & tier coverage:** Open holds also block `approval.recorded`
  on held `hold_item`s, `entity.created` on `interface_boundary`,
  `baseline.created`, and `input_set.promoted` (when overrides target held
  entities). `issue.resolved` enforces tier protection and controlling
  interfaces. Open conflicts preserve `kind == "conflicted"` (cannot downgrade
  `kind` to `"sourced"` even if `competing[]` is retained).
