# agent-SoT Clean-Room Governance Kernel Specification

This specification states every governance invariant **once**, in terms of the authenticated `principal`, the `before` state, the candidate `event`, and the resulting `after = apply_event(copy(before), event, principal)` state.

## Architecture

`decide(before, event, principal) -> Decision(allow: bool, reasons: list[str])` is a pure, fail-closed, invariant-gated function:

1. **Canonical Input Boundary:** Iteratively validate `event` and `principal` before any governance logic runs. Only strict JSON values with exact Python types (`dict` with `str` keys, `list`, `str`, `int`, finite `float`, `bool`, `None`; no subclasses, no cycles, max depth 32, max 4,096 nodes) are accepted. `canonical_payload_hash(event)` hashes this canonical JSON (`sort_keys=True`, `allow_nan=False`, no type coercion). Any internal exception inside `decide` is caught and returned as `Decision(False, ["internal_error"])`.
2. **Per-Event Permission & Precondition Table (`RULES`):** A closed-vocabulary data table validated at import time specifies which `(event_type, scope)` pairs exist and which authenticated principals/roles may emit them. Unknown event types, entity kinds, payload keys, or rule values fail closed.
3. **After-State Invariant Gate (`check_invariants(before, after, event, principal)`):** Speculatively compute `after = apply_event(copy(before), event, principal)` and check every governance invariant below on the diff between `before` and `after` across every entity and store collection that changed — regardless of which event or payload field caused the change.
4. **Independent Oracle (`kernel/oracle.py`):** A second, independently written implementation of these invariants with zero imports from `decide.py`, `invariants.py`, or `apply.py`.

---

## Core Axioms (Before -> After)

1. **Default Deny & Closed Vocabulary:** Only `(event.type, scope)` pairs in `RULES` with payload keys in `ALLOWED_PAYLOAD_KEYS[event.type]` may transition `before -> after`. Reserved subjects (`policy.authority`, `store.governance`) cannot be created as entities.
2. **Identity Exclusively from Credential:** All identity checks and attribution stamped into `after` come solely from `principal` (non-empty exact `str` `actor`, `role` in `VALID_ROLES`, `principal_type` in `{"human", "agent"}`, `assurance` in `{"token_bound", "self_asserted"}`, optional exact `str` `party`). Any identity fields inside `event` are ignored.
3. **Revoked Principals:** If `principal.actor in before.revoked_principals`, no transition is allowed. Every actor added to `after.revoked_principals` by `principal.revoked` must be an exact non-empty `str` (no surrounding whitespace).
4. **Irreversible Governed Mode:** If `before.governance_enabled` is `True`, then `after.governance_enabled` must remain `True`.
5. **Sequential Atomic Batches:** A batch `[e_0, ..., e_n]` is evaluated sequentially against the evolving state `s_0 -> s_1 -> ... -> s_{n+1}`; if any step is denied, the entire batch is denied and `s_0` is unchanged.

---

## Domain & Governance Invariants (Before -> After)

6. **Single Path to Status Changes & `Verified`:**
   - Every entity `e` in `after.entities` has `e.status in {"Preliminary", "Calculated", "Verified"}`.
   - No entity may be created with `after.status == "Verified"`.
   - For any existing entity, `after.status != before.status` is allowed only when `event.type == "status.changed"` and `principal.role in {"admin", "reviewer"}`. Conflicting `event.status` and `payload.status` channels are rejected.
7. **Open Holds Block Writes & Scope Is Protected:**
   - For any `hold_item` `h` whose `before.data.hold_status` is open:
     - Mutating `h` itself requires a `token_bound` `human` (`admin`/`reviewer`).
     - No other entity `t` matched by `h.data.blocks` (exact literal or trailing `*` prefix; `?` and `[...]` forbidden) may change its governing snapshot (`status`, `title`, `tags`, `refs`, governing `data`, `field_provenance`) or receive an idempotent non-candidate write, `approval.recorded`, `issue.resolved`, or `waiver.granted`.
     - No `input_set.defined` or `input_set.promoted` whose effective overrides (resolving the full `extends` chain, cycle-safe) include a held target `t` is allowed.
     - No `baseline.created` whose targets (validated `entity_versions` keys existing in `before.entities` with `int >= 1`, or all entities) match any open hold (including `t == h`) is allowed.
   - Creating a `hold_item` on a governed store or with wildcard patterns requires a `token_bound` `human` (`admin`/`reviewer`).
8. **Dual-Party Interface Control & Verified Interfaces:**
   - Every `interface_boundary` `i` in `after.entities` must list at least two distinct known `parties`; any `party_actors` or `party_roles` keys must belong to `i.data.parties`. Creating `i` on a governed store or with wildcards, or mutating `i`, requires a `token_bound` `human` (`admin`/`reviewer`).
   - Mutating boundary-protected keys (`parties`, `party_actors`, `party_roles`, `controlled_targets`, `scope_targets`, `parameters`) of `i`, promoting `i` to `after.status == "Verified"`, mutating/touching any entity `t` matched by `i`'s `controlled_targets + scope_targets` (via `entity.revised`, `status.changed`, `conflict.resolved`, `issue.resolved`), or defining/promoting an `input_set` whose effective (`extends`-resolved) overrides touch `t` requires fresh, unconsumed `token_bound` `human` approvals in `before.approvals` from distinct non-revoked actors covering every party in `i.data.parties`, obeying `party_actors`/`party_roles`, bound to `canonical_payload_hash(event)` and `before.entities[t].version` (or via a non-rejected/non-closed `change_request` whose `cr_version` and `approved_targets` match), and **consumed** in `after.consumed_approvals`.
9. **Tier & Safety-Critical Protection:**
   - No key in `TIER_DATA_KEYS` may be candidate-wrapped in `after`.
   - Any entity that is tier-protected in `before` or `after` (via `TIER_DATA_KEYS` or `HUMAN_REQUIRED_TIERS` tags) cannot change its governing snapshot, be targeted by `issue.resolved`, or be overridden by an `input_set` (direct or via `extends`) unless `principal` is a `token_bound` `human` (`admin`/`reviewer`).
10. **Conflict Preservation & Separate Human Resolution:**
    - For every field `f` conflicted in `before.entities[e].field_provenance`, `after` must preserve `kind == "conflicted"`, preserve `competing[]` as strictly append-only (every entry must be a list when present), and leave governing `data[f]` unchanged — unless `event.type == "conflict.resolved"` on `(e, f)` by a `token_bound` `human` (`admin`/`reviewer`).
    - Embedded `conflict_resolution` keys anywhere in `field_provenance` are forbidden.
11. **No `Verified` Entity with Open Conflict or Open Missing Input:**
    - No created or modified entity `e` with `after.status == "Verified"` may have any open conflict in `after.entities[e].field_provenance` or be matched by any open `missing_input` in `after.entities` (scope = union of `blocks + affects + scope_targets`, defaulting to `["*"]` when all three are empty).
    - Open `missing_input` entities also block `baseline.created` within their unioned scope. Creating a wildcard or unscoped `missing_input` requires a `token_bound` `human` (`admin`/`reviewer`).
12. **No Agent Self-Approval or Self-Verification (Full Author History):**
    - Each entity tracks `unreviewed_actors`: every actor who created or substantively modified the entity since its last `token_bound` `human` verification or approval. Empty no-op revisions do not bump `version` or clear `unreviewed_actors`.
    - An `agent` principal in `before.entities[e].unreviewed_actors` (or `last_actor`) cannot record `approval.recorded` on `e` or promote `e` to `after.status == "Verified"`, even if another agent revised `e` in between.
13. **Candidate-Only Revisions:**
    - Pure candidate revisions (`entity.revised` on a non-governed domain entity where every `payload.data` value is a candidate envelope and no metadata/status/provenance changes) leave the entity's governing snapshot and `version` unchanged in `after`. Pre-wrapped `{governing_value, candidates}` dicts are rejected at the boundary.
14. **Policy Changes & Separation of Duties (SoD):**
    - `policy.updated` requires a `token_bound` `human` in `before.policy.policy_admins` and a valid policy schema (`mode in {"off","warn","enforce"}`, non-empty `policy_admins` list of `VALID_ROLES`, `separation_of_duties` as `bool` or `dict[str, bool]`). Supplying both `approval_ref` and `change_request_ref` is rejected.
    - When SoD is enabled in `before.policy`, `after` must consume a fresh, unconsumed `token_bound` `human` approval from a distinct `policy_admins` actor bound to `canonical_payload_hash(event)` (and if via `change_request_ref`, on a non-rejected/non-closed CR targeting `policy.authority`).
15. **Immutability of Baselines & Input Sets:**
    - Existing keys in `before.baselines` and `before.input_sets` cannot be overwritten.
    - `after.default_input_set != before.default_input_set` is allowed only via `input_set.promoted` by a `token_bound` `human` (`admin`/`reviewer`).
