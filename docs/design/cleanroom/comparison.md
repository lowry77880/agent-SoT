# Clean-Room vs. Existing `agent-SoT` (v1.8 / v2 Proposal) — Architecture Comparison

*Phase 2 deliverable — candid comparison written after locking `cleanroom-design.md` and inspecting `README.md`, `docs/paper.md`, `docs/design/v2-proposal.md`, and `sot_pkg/`.*

---

## Executive Verdict

**Targeted adoptions — NOT a structural rewrite.**

Working only from the archived clean-room requirements pack, which retained implementation details from the existing design (see [Limitations](#limitations)), the clean-room design matched **8 of v2's 9 proposed pivots**: append-only hash-chained JSONL as the canonical log, zero-dependency Python stdlib + disposable SQLite read index, dimensional quantities with affine/delta temperature and gauge/absolute pressure frames, ISO 14253-1 uncertainty guard bands, coexisting lifecycle stages, bitemporal valid-vs-recorded time with retroactive calibration drift invalidation, opaque permanent identity across split/merge/rename/retire, and federated Books split by ownership/phase rather than discipline.

The exercise was a **useful clutter check, not independent confirmation**.

At the same time, the clean-room exercise exposes **two creeping complexity traps** in v2 that are cheap to fix *now* (during `v2.0-alpha`) and expensive to fix after `v2.0` ships:
1. **Data-model layering creep:** Evolving from mutable entity dicts has stacked bare values, quantity dicts, stage envelopes, entity-level `field_provenance`, and stage-level `provenance` (with overlapping `kind` vs `origin` enums) on top of one another.
2. **MCP tool-surface sprawl:** 28 MCP tools + 8 resources + 9 templates consume agent context tokens on every turn, whereas 9 orthogonal verbs cover the entire contract.

Adopting the top 5 recommendations below captures ~90% of the clean-room design's simplicity without breaking v1 store compatibility.

---

## Limitations

This comparison was corrected on December 30, 2026 after an independent review. The redesign was not a true clean room:

- **The input brief leaked details of the existing design.** Although the archived clean-room requirements pack was described as containing only problem statements, it retained at least these details, which are preserved there as the original record:
  1. **Stack:** "Zero dependencies preferred (Python stdlib), local-first, MCP-accessible." — the exact stack this comparison originally presented as independent convergence.
  2. **V3:** The shipped demo's change of design pressure from 16 to 18 bar while still citing "BOD RevA clause 3.1".
  3. **D7:** "uses `BOD-100` instead of `doc.client_bod`" — the existing entity ID convention.
  4. **D8:** `vendor_isolation_brochure` "is ranked as a standard" — an existing fixture entity name.
  5. **M2:** "A design agent supplies `--role safety_reviewer`." and "`self_asserted` on events." — an existing CLI flag and event field, in a broken Markdown table row.
  6. **WF-01 step 6:** "unrevisioned citations missed in v1" — a reference to the existing system's previous version.
  7. **WF-02 step 5:** "Large geotagged photo cannot be stored cleanly in `events.jsonl`" — the existing event-log filename.
- **Same model family:** The redesign and the existing design were produced by agents from the same model family, which may share design preferences.

The exercise remains a **useful clutter check, not independent confirmation**: its suggestions helped identify layered data representations and MCP tool sprawl, but agreement between the two designs does not independently validate the architecture.

## 1. Where the Two Designs Overlap

| Architectural Pillar | Clean-Room Design | Existing `agent-SoT` v2 | Significance |
|---|---|---|---|
| **Primary storage** | Segmented, append-only, hash-chained JSONL commit log + signed checkpoints | Append-only, hash-chained `events.jsonl` + archive rotation + signed checkpoints | Consistent with the view that log-first event sourcing is the natural fit for local-first auditability. |
| **Scale index** | Disposable Python stdlib `sqlite3` index verified against `head_hash` | Pivot 9: Optional disposable `sqlite3` index keyed by `head_hash` | Consistent with the view that stdlib `sqlite3` is the right zero-dependency scale path. |
| **Physical quantities** | Dimensional validation, affine vs delta temp, mandatory gauge/abs pressure + `atm_ref`, per-document number locale, ISO 14253-1 `INDETERMINATE` | Pivot 1 (`quantities.py`): Identical dimensional, affine/delta, `atm_ref`, locale, and guard-band `indeterminate` rules | Consistent with the view that metrology cannot be left to bare floats or conventions. |
| **Lifecycle & Time** | Coexisting `coord.stage` slots + bitemporal `(valid_from/to, recorded_at)` + retroactive calibration drift (S2) | Pivot 2 (`stages.py`) + Pivot 3 (`temporal.py`): Staged envelopes + `(effective_at, timestamp)` + `calibration.drift_discovered` | Consistent with the view that stages and bitemporal time must be core primitives, not ad-hoc fields. |
| **Identity** | Opaque permanent `sub_...` IDs; tags as Claims; `split`, `merge`, `cancel` events | Pivot 4: Immutable `uid` + `entity.split`, `entity.merged`, `entity.renamed` (aliases), `entity.retired` | Consistent with not using human tags as the sole primary key. |
| **Federation & Phases** | Self-contained Books split by org/phase (not discipline), bilateral ICD Projections, sealed-book `Challenge` links | Pivots 5 & 6: Library of Books (disciplines stay together), `ledger.jsonl`, sealed phase-gate handovers + disposition register, bilateral ICDs, `feedback.challenge` | Overlap on *how* to split multi-company / multi-phase projects without losing cross-discipline catches. |
| **Agent ergonomics** | Cold-start `brief(role)` surfacing governance boundaries + read-only `preflight` + actionable errors | `discover` governance summary + `may-write` (`preflight.py`) + structured error hints | Consistent with "what I may touch vs. what is locked" being the #1 cold-start agent need. |
| **Domain-neutral core** | Core has 7 primitives; P&ID / DEXPI / HMB are external plugins emitting `candidate` Claims | Domain-neutral core; P&ID, DEXPI, and K23 HMB are post-core plugins emitting unconfirmed readings | Consistent with keeping process-plant semantics out of the core engine. |

---

## 2. Where the Clean-Room Design Is Simpler or Better

Ranked by impact-to-effort ratio, with concrete adopt recommendations and migration costs:

### Rank 1: In-Log Governance Policy (Fixing M4 Structurally)
- **Gap in existing v1/v2:** `sot_pkg/governance.py` (`load_authority_policy`) still loads `authority_policy` from `manifest.json` or an external `authority_policy_file` outside `events.jsonl`. If that file is edited or goes missing (M4), policy history is not part of the hash-chained audit trail.
- **Clean-room advantage:** Policy is a versioned Commit inside the append-only log itself. Every authority change, SoD rule, and visibility ACL is tamper-evident and time-travelable (`as_of_seq`).
- **Adopt recommendation:** Add a `policy.updated` event type in `events.jsonl` and materialize active policy from the log (falling back to `manifest.json` only when no `policy.updated` event exists yet in legacy v1 stores).
- **Migration cost:** **Low** (1-2 days, 100% backward-compatible).

### Rank 2: Unified Internal Claim/Slot Model & Single `basis` Enum (Stopping Envelope Creep)
- **Gap in existing v1/v2:** Because v2 evolved from mutable entity JSON dicts, a single field can now be a bare primitive, a quantity dict, OR a staged envelope (`stages.py`), while provenance lives in *two* places (`entity.field_provenance` sidecar AND per-stage `provenance`) using an overlapping `kind` (`sourced/assumed/conflicted/derived`) vs `origin` (`calculated/designed/specified/purchased`) taxonomy that already caused live agent rejections (F-27). Every consumer (`predicates`, `calcs`, `views`, `temporal`, `context-pack`) has to unwrap multiple optional shapes.
- **Clean-room advantage:** One atomic **Claim** primitive with a single 7-value `basis.kind` enum (`cited | derived | measured | decided | assumed | inherited | projected`) and an explicit `(stage, case, effectivity)` coordinate. Changing a value cannot accidentally retain old provenance (V3 is structurally impossible).
- **Adopt recommendation:** Do **not** rewrite `events.jsonl` into pure Claims (too disruptive), but introduce a single internal `FieldClaim` normalization layer used by all readers/validators, require provenance to be attached directly to staged/quantity writes, and deprecate the dual `kind`/`origin` split into one canonical `basis` enum.
- **Migration cost:** **Medium** (3-5 days; v1 reader adapter preserves full backward compatibility).

### Rank 3: Lean Core MCP Profile (~9 Orthogonal Verbs vs. 28+ Tools)
- **Gap in existing v1/v2:** `README.md` documents **28 MCP tools, 8 resources, 9 templates, and 4 prompts** — and v2 is adding more (`may-write`, `cr rollback`, `view observations`, etc.). Every MCP tool definition sits in the agent's system prompt on every single turn, burning context budget before the agent even calls `discover`.
- **Clean-room advantage:** **9 orthogonal verbs** (`brief`, `query`, `subject`, `diff`, `impact`, `preflight`, `commit`, `lease`, `validate`) with one uniform JSON contract across CLI and MCP.
- **Adopt recommendation:** Ship a **lean default MCP profile** exposing ~8-10 consolidated tools (e.g., folding `discover`+`schema` summary into `brief`, `read`+`view`+`issues`+`list` into `query`, and governance/write mutations into `propose`/`commit`) while keeping the full 28-tool profile available via `--mcp-profile full` for backward compatibility.
- **Migration cost:** **Low-Medium** (2-3 days, purely additive).

### Rank 4: Single-Point Read ACL Enforcement & Explicit Truncation Envelope
- **Gap in existing v1/v2:** `filter_read_scope` is invoked inside `context.py` and read commands individually, creating the exact risk captured in M9 (restricted data leaking through another read interface). Similarly, `context-pack` historically stripped nested keys/provenance silently under tight token budgets (F-03, F-14).
- **Clean-room advantage:** Visibility ACLs are enforced once at the core query/materialization boundary so no view, diff, or MCP resource can bypass them. Every budgeted response carries `{ truncated, returned_count, total_count, next_cursor, omitted_summary }` and truncates only at whole-Claim boundaries, never stripping provenance.
- **Adopt recommendation:** Wrap `cached_state` / core projection readers with mandatory role-scoped filtering and standardize the truncation metadata envelope across `context-pack`, `delta`, and MCP read tools.
- **Migration cost:** **Low** (1-2 days).

### Rank 5: First-Class `posture: candidate` + Explicit `absent` Tombstone + Non-Deadlocking Rules
- **Gap in existing v1/v2:** The upcoming White Rose P&ID and K23 HMB cycles need extracted readings to live in the store, be cross-checked and reviewed, and *never* overwrite governing values or feed calculations until confirmed by a second actor. Meanwhile, unset/deletion via RFC 7396 merge remains awkward (F-12), and floor-layer multi-entity requirements previously caused store-wide write deadlocks (F-01).
- **Clean-room advantage:** `posture: candidate` is a core state on every Claim; `value: { type: "absent" }` gives unambiguous unset semantics; and engineering Requirements evaluate into `pass | fail | indeterminate | waived` without globally write-locking unrelated entities (blocking only at Baseline Freeze / Phase Gates).
- **Adopt recommendation:** Add `posture: "candidate"` support to staged/quantity values (blocking candidate values from governing or satisfying calcs/rules), add explicit `{"$absent": true, "reason": "..."}` field unset support, and ensure multi-entity requirements never block writes to unrelated entities.
- **Migration cost:** **Low-Medium** (2-3 days).

### Bonus Low-Cost Adoptions (Nice-to-Have)
- **Client `tx_id` idempotency (M11):** Accepting an optional `tx_id` on `propose`/`commit` so timed-out agent retries return the original event receipt instead of creating duplicate events. (**Cost: < 1 day.**)
- **Crypto-shredding side-blobs (M12):** Supporting `redacted_ref` encrypted side-blobs for sensitive fields so accidental PII/secrets can be erased without breaking `events.jsonl`'s hash chain. (**Cost: 1-2 days.**)

---

## 3. Where the Existing / v2 Design Is Better (and Why)

The clean-room design was strictly weaker or missed real capabilities in six areas where `agent-SoT` v1/v2 shines:

1. **Deterministic Proactive `view observations`:** v2's read-only structural observation pass — deterministically identifying root blockers (*"confirm X and 14 items clear"*), high-fan-out chokepoints, and co-stale clusters without any LLM — is a genuinely superior agent-experience idea that the clean-room design did not invent.
2. **Counterfactual Pre-Commit `simulate` & Disjoint `sync --rebase`:** v1/v2 already has a full counterfactual `simulate` engine (running DAG calcs and predicates on hypothetical edits without committing) plus offline multi-branch `sync --rebase`, fail-closed follower sync, and SSE ticket auth. The clean-room design only specified single-writer OCC + `preflight`, overlooking branched/offline multi-agent sync.
3. **Empirically Grounded SQLite Deferral (Pivot 9):** Clean-room mandated an ephemeral SQLite index from commit #1. v2's empirical benchmark (194 events / 75 entities replaying in < 0.5 s in pure Python) wisely defers SQLite activation until ~10,000 events, keeping small stores ultra-simple while retaining the exact same scale path.
4. **Governed In-Store Unit Table (`unit.defined`):** Clean-room assumed a static stdlib unit table. v2's governed `unit.defined` event lets projects add domain units (`MMSCFD`, `Nm3/h`) inside the audit trail with authority checks.
5. **Zero-Rewrite Backward Compatibility:** Every v1 store opens directly as a 1-book v2 library with plain fields continuing to work. A pure Claim-native rewrite would orphan existing fixtures, testbeds, and tooling.
6. **Empirical & Compliance Grounding:** v1/v2's live 4-agent and 10-agent benchmarks, cold-start token measurements, White Rose CCS Cycle 1-3 testbeds, and SOC 2 controls mapping provide real evidence that a blank-page design cannot match.

---

## 4. Blind Spots: What BOTH Designs Miss

1. **Governed Schema Evolution & Attribute Renames:** Neither design specifies how to safely rename an attribute across 500 entities (e.g., `id_mm` -> `inner_diameter`) or upgrade a plugin's structured value schema while preserving time-travel replay and historical rule evaluation.
2. **Operational Human-Attestation Key Lifecycle in MCP:** Both designs rightly insist that high-risk approvals carry `human_attested` assurance even when triggered via an agent in an MCP session — yet neither specifies the concrete local-first protocol for out-of-band human confirmation, key rotation, or employee key revocation.
3. **Blob & Candidate Garbage Collection at Multi-Year Scale:** Both designs use content-addressed external blobs for 500 MB CFD meshes and 32 MB scanned P&IDs, but neither defines retention/pruning policies for superseded or rejected `candidate` blobs (e.g., 50 unpromoted solver runs) or compacted fast-start checkpoints.
4. **Correlated Uncertainty Propagation (Covariance / Monte Carlo):** Both designs implement ISO 14253-1 guard bands with quadrature `U = hypot(Ua, Ub)`, which assumes independent inputs. When two readings share a common calibration standard or ambient reference, quadrature underestimates true uncertainty.
5. **Pre-Work Semantic Intent Board (Avoiding Duplicate Agent Effort):** OCC and leases prevent *write corruption*, and `brief`/`discover` show *committed state*, but neither design provides a lightweight work-intent board so two stateless agents don't each spend 40,000 tokens sizing the same heat exchanger before colliding at commit time.

---

## 5. Recommended Action Plan for `v2.0`

| Priority | Adoption | Target Release | Effort |
|---|---|---|---|
| **1** | Move `authority_policy` into `events.jsonl` (`policy.updated`) with `manifest.json` fallback | `v2.0-alpha.3` | 1-2 days |
| **2** | Unify internal `FieldClaim` reader/writer layer & consolidate `kind`/`origin` -> single `basis` enum | `v2.0-alpha.3` | 3-5 days |
| **3** | Add lean default MCP profile (~9 core verbs) alongside `--mcp-profile full` | `v2.0-beta` | 2-3 days |
| **4** | Enforce `filter_read_scope` once at core state/query layer + standard truncation envelope | `v2.0-alpha.3` | 1-2 days |
| **5** | Add `posture: candidate`, explicit `$absent` unset, and non-deadlocking multi-entity rules | `v2.0-alpha.3` | 2-3 days |
| **6** | Add optional `tx_id` idempotency on `propose` + document `redacted_ref` for M12 | `v2.0-beta` | 1-2 days |
