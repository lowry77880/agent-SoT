# agent-SoT v2 Design Proposal (RFC)

> **Status:** Active RFC — `v2.0-alpha` (`alpha.1`–`alpha.4`) complete; `v2.0-beta` is next.
> **Baseline:** `v1.8.1` (113 passing tests, Python 3.10–3.13 stdlib only, zero external dependencies).
> **Driven by:** [`docs/known-gaps.md`](../known-gaps.md) (85 real-world edge cases including storyboard gaps `S1`–`S16` from [`docs/workflow-storyboards.md`](../workflow-storyboards.md)), empirical findings from **White Rose CCS Cycle 3** (`F-20`–`F-29`), and the [systems engineering gap review](se-gap-review.md) (`SE-1`–`SE-13`).

---

## Plain-English Summary

`agent-SoT v1` proved that multiple AI agents can safely share one append-only, hash-chained engineering record with provenance, authority rules, change control, and scoped waivers. What remains on our [known-gaps list](../known-gaps.md) is mostly not patch work—it requires a cleaner core data model. A major version (`v2`) is the honest place for those changes.

In plain English, `v2` makes six big upgrades (plus three targeted completions):

1. **Numbers know their units, tolerances, and operating cases.** `2 in` and `50.8 mm` compare cleanly, `barg` vs `bara` cannot be silently confused, and a temperature *reading* (`10 °C = 50 °F`) is kept distinct from a temperature *change* (`10 °C rise = 18 °F rise`).
2. **One field can hold design, specified, purchased, and as-built values side by side.** Entering a purchase-order pipe size or field survey no longer overwrites the design value; one declared stage governs while the others remain visible with their own sources.
3. **Facts carry two timelines.** Every record distinguishes *when it became true in the real world* from *when it was recorded*, so backdated inspections and effective dates work properly.
4. **Things have real identity across splits, merges, renames, and cancellations.** Splitting one pipeline into subsea and riser sections, or retiring cancelled equipment, preserves full history and references.
5. **A project becomes a library of "books"—including clean phase-gate handovers.** Instead of cramming every vendor, standard, and project phase into one endless file (or breaking traceability by starting over), a project splits into separate hash-chained books *where ownership, access, or phase changes*, linked by a thin project ledger and formal handover registers. Disciplines stay together inside each book so cross-discipline catches remain automatic.
6. **Proactive structural findings without guesswork.** A read-only `view observations` pass deterministically finds root blockers ("confirm X and 14 items clear"), high-fan-out chokepoints, and co-stale clusters directly from typed links—no LLM required.

In `v2.0-beta`, every system requirement will also trace to a stakeholder need or another stated justification, declare how it will be verified, and carry independent verification evidence before the phase gate at which that evidence is due. Validation separately checks the delivered system against stakeholder needs.

**Compatibility:** Every v1 store will open directly as a single-book v2 library, and existing v1 CLI commands and MCP tools will keep working.

---

## Guiding Principles That Stay Invariant

Every v2 change must preserve six non-negotiable invariants from v1:

- **Append-only, hash-chained primary record.** Nothing is silently overwritten or deleted; every derived view, projection, or index can be regenerated from the log.
- **Zero external dependencies.** Python 3.10+ standard library only (`json`, `hashlib`, `sqlite3`, etc.).
- **Agent-first ergonomics.** Cold-start orientation (`discover`), self-describing `schema`, machine-enforced pre-commit guards, and actionable error hints.
- **Compact, token-budgeted reads.** Context packs and summaries stay small; new metadata must justify its byte budget.
- **Domain-neutral core.** Engineering examples (White Rose CCS, Brenham House, microgrid) stress-test the engine, but the core schema stays general-purpose.
- **MCP-native.** Every core read, write, and governance operation works identically over CLI and MCP (stdio and HTTP/SSE).

---

## Proposed v2 Pivots

### Pivot 1: Typed Quantities (Units, Tolerances, Operating Cases, and Affine vs Delta)

- **Problem:** Bare floats encode units only in field names (`maop_barg`, `selected_crossing_id_mm`). Requirements cannot compare `2 in` against `50.8 mm`, gauge vs absolute pressure mismatches pass silently, tolerance bands are ignored, and absolute temperature readings cannot be distinguished from temperature differences.
- **Evidence:** `known-gaps.md` **V7** (tolerances/ranges), **V8** (units and pressure bases, P0), **S1** (measurement uncertainty vs engineering tolerance, P0); White Rose Cycle 3 **F-25** (`140 bar` in K39/K41/K43 vs `barg` on `station.plat`; bare-float pipe ID checks); HSE 240 vs >330 barg pressure-envelope catch.
- **Proposed Design:**
  1. **Value shape:** A numeric value becomes `{"v": 150, "unit": "barg", "tol"?: {"abs"?: 2, "rel"?: 0.01, "plus"?: 2, "minus"?: 1, "min"?: 148, "max"?: 152}, "unc"?: {"u_std"?: 0.55, "abs"?: 1.1, "k"?: 2, "type"?: "B"}, "case"?: "max", "atm_ref"?: {"v": 1.01325, "unit": "bara"}}`. Scalar non-dimensional fields (counts, strings, booleans) stay plain JSON primitives. Measurement uncertainty (`unc`, S1) is kept strictly distinct from engineering tolerance (`tol`).
  2. **Dimension-typed schemas:** Schema fields declare a **dimension** (e.g., `pressure`, `length`, `temperature`, `mass_flow`), not a single fixed unit. A write in any compatible unit is accepted; a wrong dimension (e.g., writing `mm` into a `pressure` field) is hard-rejected before commit.
  3. **Source fidelity + on-read SI normalization:** Events in `events.jsonl` store only the quantity *as written* (preserving exact document provenance and keeping the append-only log compact). Normalized canonical SI values are computed deterministically on read/validate/materialize against the store's governed unit table (so custom `unit.defined` entries and `atm_ref` apply cleanly without rewriting history).
  4. **Governed unit table:** A small stdlib built-in unit table covers standard SI + common engineering units (`mm`, `in`, `bar`, `barg`, `bara`, `psi`, `psig`, `psia`, `K`, `degC`, `degF`, `dK`, `ddegC`, `ddegF`, etc.). Projects can extend it via a governed `unit.defined` event (subject to authority rules), keeping the unit table inside the store as auditable data.
  5. **Affine vs delta quantities (temperature & gauge pressure):**
     - **Offset vs scale:** Absolute `°C`, `°F`, and `K` readings convert with an offset; a temperature difference (`ΔT`, e.g. `ddegC`, `ddegF`, `dK`) scales only (`1 K = 1 Δ°C`). Example: **`10 °C = 50 °F`, but a `10 °C` rise = an `18 °F` rise.**
     - **Gauge vs absolute pressure (`barg`/`bara`, `psig`/`psia`):** Treated by the exact same offset mechanism. `barg` and `bara` are distinct references; converting between them requires a declared atmospheric reference (store- or project-level `atm_ref`, e.g. `1.01325 bara`), otherwise comparison fails loudly instead of silently passing (preventing ambiguities like the White Rose `240` vs `>330 barg` pressure-envelope mismatch).
     - **Arithmetic rules:**
       - `abs − abs → delta` (e.g. `50 °C − 10 °C = 40 Δ°C`)
       - `abs + delta → abs` (e.g. `10 °C + 10 Δ°C = 20 °C`)
       - `abs + abs → error` (refused loudly)
       - Any multiplication or division involving a temperature converts to kelvin (`K`) first (e.g. ideal gas law `PV = nRT`).
     - **Calculation input contracts:** Calculations declare each input's **dimension** and **kind** (`absolute` or `delta`). For example, heat duty `Q = m · cp · ΔT` declares `ΔT` as `temperature / delta`; passing an absolute `20 °C` is refused. The engine converts valid inputs to the calc's declared units and tags the calc output with its declared unit and kind.
  6. **Tolerance & uncertainty-aware checks (ISO 14253-1 guard bands):** Requirement predicates compare the **worst-case tolerance edge** of a quantity against the constraint (e.g. `pipe.id >= req.min_id` checks `id.min >= req.min_id`; `pressure <= maop` checks `pressure.max <= maop.min`). When measurement uncertainty (`unc`, S1) is present, combined guard-band width `U = hypot(Ua, Ub)` is applied: values strictly inside the guard band **pass**, values strictly outside **fail**, and values whose uncertainty band straddles the limit report **`indeterminate`** (surfaced as a warning rather than a false pass or fail).
  7. **Explicit number-locale parsing:** Stored quantity `v` must be a JSON number. String-to-quantity parsing refuses ambiguous decimal-comma strings such as `"1,005"` unless an explicit locale (`"comma"` or `"dot"`) is declared.
- **Migration from v1:** Legacy bare numbers remain readable and emit a `unitless` advisory warning in `validate`. A schema may declare a `default_unit` for legacy fields so `sot.py migrate-units` upgrades them via an explicit event with provenance `origin: "inferred"`.
- **Open Questions:** Should `case` be an enum per store (e.g. `normal`, `max`, `min`, `upset`) or free-form strings validated against manifest `operating_cases`?

---

### Pivot 2: Coexisting Lifecycle Stages per Field

- **Problem:** A single engineering parameter moves through `designed → specified → purchased → received → as_built`, and multiple stages must remain simultaneously visible. Today each write overwrites the previous stage or forces ad-hoc parallel keys.
- **Evidence:** `known-gaps.md` **V2** (coexisting stages, P1), **V5** (assumption vs measurement), **V6** (field deviation), **V9** (vendor substitution); White Rose Cycle 3 **F-26** (`pipeline_section.land_plat` forced `id_mm_pre_d19` vs `selected_id_d19_mm` across 562 mm design, 552 mm spec, and 566 mm corrective design).
- **Proposed Design:**
  - Any field may hold a **stage map** alongside a declared `governing` stage:
    ```json
    "id_mm": {
      "governing": "purchased",
      "stages": {
        "designed":  {"v": 562.0, "unit": "mm", "provenance": {"kind": "derived", "origin": "designed", "sources": [...]}},
        "specified": {"v": 552.0, "unit": "mm", "provenance": {"kind": "sourced", "origin": "specified", "sources": [...]}},
        "purchased": {"v": 566.0, "unit": "mm", "provenance": {"kind": "sourced", "origin": "purchased", "sources": [...]}}
      }
    }
    ```
  - Default reads (`read`, `context-pack`, predicates, calcs) resolve the `governing` stage automatically so existing queries stay compact; `--all-stages` or `field@designed` inspects any stage directly.
  - Changing `governing` is a governed action (authority-checked and change-controlled under active baselines).
  - Requirement checks can target either the governing stage or a specific stage (e.g. `as_built >= min_required`), and a mismatch between `designed` and `as_built` surfaces as a structured deviation rather than silently overwriting design intent.
- **Migration from v1:** Plain v1 field values map cleanly to a single-stage field whose `governing` stage equals its `field_provenance.origin` (defaulting to `"designed"`).
- **Open Questions:** Should the stage vocabulary be fixed in core or extendable in `manifest.json` (e.g., adding `commissioned` or `decommissioned`)?

---

### Pivot 3: Bi-Temporal Facts (Valid Time vs Recorded Time)

- **Problem:** v1 events carry only `timestamp` (when the event was appended). Backdated field inspections, historical FEED decisions imported later, and future-effective change requests collapse onto ingestion time.
- **Evidence:** `known-gaps.md` **T1** (effective date differs from recorded date, P1), **T2** (backdated fact arrives late, P1), **C8** (CR effectivity); White Rose Cycle 3 (all 72 events carry `2026-12-29`, collapsing 2015 FEED decisions like D-19 and K29 Rev0 with 2026 testbed actions).
- **Proposed Design:**
  - Every event retains immutable `timestamp` (**recorded time**, monotonic in log order) and gains optional `effective_at` (**valid time**, ISO-8601 timestamp or date; defaults to `timestamp` when omitted) plus optional `effective_until` for bounded validity.
  - Materialization supports two-dimensional queries:
    - `--as-of-recorded <seq|ts>`: what the store *knew* at that point in time (audit replay).
    - `--as-of-effective <ts>`: what was *true in the world* at that date (engineering state).
  - Late-arriving backdated facts (`effective_at < current_head_effective_at`) are appended cleanly without rewriting history, and trigger suspect flags on any calculations or decisions whose inputs overlapped the backdated window.
- **Migration from v1:** Existing v1 events have `effective_at = timestamp` implicitly; zero rewrite of `events.jsonl` required.
- **Open Questions:** How should `effective_at` interact with active baselines—does a baseline pin `recorded_seq`, `effective_at`, or both?

---

### Pivot 4: Entity Identity Lifecycle (Split, Merge, Renumber, Retire)

- **Problem:** Real projects split one pipeline into subsea and riser segments, merge redundant headers, fix misprinted P&ID tags, and cancel equipment. Today those require manual workarounds that lose lineage or leave dangling references.
- **Evidence:** `known-gaps.md` **I1** (entity split, P1), **I2** (entity merge, P1), **I3** (renumbered/duplicate tags, P1), **I4** (deleted/cancelled items, P1); White Rose Cycle 3 (`pipeline_section.land_plat` 90 km K29 vs 88.35 km subsea-only K33; cancelled exchanger `03-EX33002` eliminated by D-19; misprinted tag `35-HCV-012` vs `D12`).
- **Proposed Design:**
  - Four first-class, append-only identity events:
    - `entity.split`: retires/marks parent `split` and creates `children[]` carrying `derived_from: [parent_id]` and inherited provenance.
    - `entity.merged`: marks `sources[]` as `merged_into: target_id` and creates/updates `target_id`.
    - `entity.renamed`: records canonical ID change while registering the old ID as an **alias** so historical references, citations, and `read <old_id>` resolve transparently with a redirect notice.
    - `entity.retired`: marks an entity `cancelled` or `retired` (never deleted), flags active requirements/bindings still pointing to it, and blocks accidental edits unless reactivated via a governed event.
  - Internal immutable `uid` (or genesis `event_id`) anchors identity even when human-readable tags change.
- **Migration from v1:** Existing entity IDs become both initial canonical ID and genesis identity; no migration needed for stores that never rename/split.
- **Open Questions:** When a parent entity is split, should open requirements targeting the parent automatically clone to all children or enter a `needs_allocation` suspect state?

---

### Pivot 5: Books and Federation (A Project as a Library of Books)

- **Problem:** A single append-only log works well inside one team, but breaks down when: (a) reusable standards or vendor catalogs must be shared across projects instead of copied; (b) different organizations (owner, EPC contractor, vendor, regulator) have distinct ownership, access, or confidentiality boundaries; or (c) a multi-year mega-project outgrows one file.
- **Evidence:** Owner architecture question on single log vs separate "books"; White Rose Cycle 3 multi-party evidence spanning Capture Power (OPP), National Grid Carbon (T&S), and UK Planning Inspectorate (DCO); `known-gaps.md` **M9** (scoped visibility), **T4** (governing standard updates).
- **Decision & Proposed Design:** **A project is a library of books.**
  - **Each book is a self-contained v2 store:** its own append-only, hash-chained `events.jsonl`, its own `manifest.json`, and its own `authority_policy`.
  - **Split by ownership, access, lifecycle, or reuse—NOT by discipline.** Engineering disciplines (process, pipeline, HSE, electrical) stay together inside one book because cross-discipline catches—like the HSE agent catching the offshore `240` vs `>330 barg` pressure-envelope violation—depend on shared, immediate visibility and atomic cross-discipline commits.
  - **Typical library layout:**
    - `books/design-feed/` — the active project design book (all disciplines together);
    - `books/standards/` — shared company/code standards book (reused read-only across projects);
    - `books/vendor-valves/` — vendor-owned catalog/datasheet book;
    - `books/client-reqs/` — client-owned requirements & basis-of-design book.
  - **Version-pinned cross-book references:** Any field provenance, requirement source, or entity reference can cite `book:<book_id>@<baseline_or_head_hash>:<entity_id>[.<field>]`. When the referenced book advances past the pinned hash/baseline, referencing values in dependent books are automatically flagged as **suspect**—using the exact same mechanism that document revisions use today.
  - **Thin project ledger (`ledger.jsonl`):** A small append-only, hash-chained manifest at the library root records the `(book_id, head_seq, head_hash)` tuple of every book at each project baseline and each cross-book change. This gives one auditable, tamper-evident project timeline without forcing all data into one file.
- **Migration from v1:** A v1 store is simply a 1-book v2 library (no `ledger.jsonl` required until a second book is attached).
- **Open Questions:** Should cross-book sync pull full referenced book snapshots locally (offline-first) or support lazy remote fetch over HTTP MCP?

---

### Pivot 6: Phase-Gate Handover (New Book per Phase)

- **Problem:** At major project phase gates (e.g., Concept → FEED → Detailed Design → Operations), contractual ownership, access rights, and scope freeze change. Keeping one continuous log forever mixes ownership and lets open assumptions/waivers drift silently across phases; starting a brand-new unrelated store destroys traceability back to earlier decisions.
- **Evidence:** Owner architecture question on phase-gate scope freezes and handovers; `known-gaps.md` **R5** (phase-specific requirements), **M12** (lifecycle boundaries).
- **Decision & Proposed Design:** **A new book per phase, joined by a formal handover.**
  1. **Seal the outgoing phase book:** Freeze its final baseline, sign and export its head anchor, and mark the book `read_only: true`. Its full history, rationales, and rejected alternatives remain permanently searchable and verifiable.
  2. **Open the incoming phase book with a `handover.opened` genesis event:** Pins the sealed book's `(book_id, baseline_id, head_hash)` and imports governing values with inherited provenance (e.g., *"inherited from `feed@baseline.feed_final`, originally specified by `doc.k02 rev B`"*).
  3. **Mandatory Handover Register:** Before the handover event commits, every open **issue**, **conflict**, **assumption**, and **waiver** in the outgoing book must receive an explicit disposition:
     - `transferred` (assigned to a named owner/role in the new phase book),
     - `closed` (with closure rationale), or
     - `accepted_residual_risk` (signed off by an authorized approver).
     Nothing crosses a phase gate silently. The gate also evaluates every in-scope requirement and need under [Pivot 10](#pivot-10-needs-independent-vv-and-bidirectional-traceability), computing the result from the store.
  4. **Cross-book traceability:** `lineage` and `read --trace` follow inherited provenance seamlessly across sealed phase books back to the original source document and decision.
- **Migration from v1:** Existing v1 stores can seal a v1 baseline and open a v2 phase book referencing it without rewriting v1 history.
- **Open Questions:** Should `handover.opened` copy all governing entity states into the new book (fast local reads, self-contained) or lazily reference unchanged entities from the sealed book?

---

### Pivot 7: Transactional CR Rollback via Compensating Events

- **Problem:** In v1, if a change request is partially implemented across one or more events and then rejected, the edits remain orphaned in materialized state (flagged as `cr_partial_implementation_rejected` in v1.8.1, but requiring manual reversal).
- **Evidence:** `known-gaps.md` **C4** (rollback, P1); White Rose Cycle 3 **F-21 / F-22** (`cr.barm_partial_reject` left `station.barm.ambient_design_min_c = -10` orphaned after `evt-0174`).
- **Proposed Design:**
  - Add `sot.py cr rollback <cr_id> --role <r> --rationale ...` (and optional `--rollback` flag on `cr transition --to rejected`).
  - Computes the exact pre-CR values and provenance for every field modified by events linked to `<cr_id>`, verifies no subsequent unrelated event has superseded those fields (failing closed with a conflict report if one has), and appends an atomic batch of **compensating `entity.revised` events** tagged with `compensates_cr: <cr_id>` and `compensates_events: [...]`.
  - Preserves the append-only invariant: both the partial edit and its formal reversal remain in the audit log, while materialized state cleanly returns to pre-CR values and clears the `cr_partial_implementation_rejected` warning.
- **Migration from v1:** Purely additive event metadata; works on any v1 store upgraded to v2.
- **Open Questions:** Should a rollback batch automatically re-mark dependent calculations as needing re-run, or restore the prior calc binding if inputs match the pre-CR hash?

---

### Pivot 8: Document Control Completion

- **Problem:** Document revisions track simple linear supersession today, but real engineering projects issue partial clause revisions, place holds on specific sections, withdraw documents outright, receive revisions out of order, and carry legacy free-text citations that never trigger `view suspect`.
- **Evidence:** `known-gaps.md` **D2** (partial hold, P1), **D3** (withdrawn document, P0), **D4** (out-of-order revisions, P1), **D5** (per-clause revisions, P1), **D7** (untracked citations, P0); White Rose Cycle 3 **F-24** (revising `doc.k29` flagged 5 governed fields but missed ~20 legacy fields citing free-text `"K29 p.24"`).
- **Proposed Design:**
  - **Document lifecycle states:** `draft`, `issued`, `on_hold` (whole doc or specific `clauses[]`), `superseded`, `withdrawn`. Withdrawing a document or placing a clause on hold flags every dependent field and requirement as suspect/blocked under `validate --strict`.
  - **Per-clause revision tracking:** A document revision can declare `changed_clauses: ["4.2", "Table 3"]` so only fields citing affected clauses (or citing the whole document without a clause) become suspect—preventing suspect-queue flooding (**M7**).
  - **Typed citations & migration tool:** `sot.py migrate-provenance` scans free-text citations (e.g., `"K29 p.24"`), matches them against registered document aliases/IDs, and proposes a reviewable batch of provenance-linking events so legacy fields join automated suspect tracking.
- **Migration from v1:** Existing `document` entities remain valid; `migrate-provenance` is opt-in and non-destructive.
- **Open Questions:** How should `on_hold` clauses behave during `simulate`—hard block or configurable warning?

---

### Pivot 9: Scale (Optional SQLite Index)

- **Problem:** Replaying `events.jsonl` in memory is fast for hundreds of events, but very large multi-year books (tens or hundreds of thousands of events) will eventually hit startup and query latency limits.
- **Evidence:** Honest empirical check from **White Rose Cycle 3**: at **194 events / 75 entities (309 KB log)**, `validate --strict` and all `view` renderers run in **< 0.5 s**. There is **no empirical scale bottleneck yet**.
- **Proposed Design:**
  - Defer mandatory indexing; offer an **optional, derived SQLite index** (`projections/index.sqlite`) built purely with Python's stdlib `sqlite3`.
  - `events.jsonl` remains the sole canonical source of truth; the SQLite file is strictly a disposable cache keyed by `head_hash` (deleted and rebuilt automatically if out of sync or corrupt).
  - **Trigger threshold:** Activate by default only when a book exceeds **10,000 events** or **1,000 entities** (or via `--use-sqlite-index`), keeping small stores simple and zero-overhead.
- **Migration from v1:** Transparent; no log format change.
- **Open Questions:** Should full-text search (`FTS5`) over rationales and document summaries be included in the optional index?

---

### Pivot 10: Needs, Independent V&V, and Bidirectional Traceability

- **Problem:** Requirement fields record an optional source, allocations and a verification object, but the traceability matrix trusts a stored `passed` status. The four verification methods are declared in `sot_pkg/governance.py:VERIFICATION_METHODS` without being enforced, the designer can verify their own work, and there is no record of stakeholder needs or of validation against them.
- **Evidence:** [Systems engineering gap review](se-gap-review.md) **SE-1**–**SE-4**; related existing cases **R3**, **R4**, **R5**, **R6**, **K5**, **K6**, **S1**, **S7**, **W4**, **W6**.
- **Phase:** `v2.0-beta`, implemented in a new module (for example `sot_pkg/vv.py`) and called from the common write gate, `may-write`, and `simulate`.
- **Phases for a project:** `manifest.json` declares an ordered list such as `phases: ["concept", "feed", "detailed_design", "commissioning", "operations"]`. These names are examples; the core imposes no domain phases. Every requirement is in scope for its allocated elements unless it is superseded or retired; conditional applicability remains **R5**.

**1. Needs and derivation (SE-2).**
- Add entity kind `need`: `category` (`mission` | `stakeholder`), `statement`, `stakeholders[]`, optional `scenarios[]` (text or `artifact_ref`), `acceptance_criteria`, and `status` (`draft` | `accepted` | `rejected` | `withdrawn`). Rejecting or withdrawing a need requires a rationale.
- Add `derives_from[]` to requirements for one or more needs or parent requirements; keep honoring existing `parent_id`, and reject cycles across both. A requirement without such a parent may instead carry `derived_basis: {type: "standard" | "decision" | "risk" | "analysis", ref, rationale}`. Changing a need flags dependent requirements and validations as suspect.

**2. Verification plan (SE-1).**
- Keep the planned check separate from its results. Add `data.verification_plan[]`, reusing the existing method vocabulary:
  ```json
  {"verification_plan": [
    {"id": "vp1", "method": "analysis", "criteria": "all", "stage": "design", "level": "system", "due_phase": "feed"},
    {"id": "vp2", "method": "test", "criteria": "all", "stage": "as_built", "level": "system", "due_phase": "commissioning",
     "procedure": "doc.pressure_test_procedure"}
  ]}
  ```
- `method` is one of `analysis`, `inspection`, `demonstration`, `test`. The beta default is `criteria: "all"`. A plan entry may instead list zero-based constraint indexes; because results pin the requirement version, these indexes remain unambiguous for that version. For non-numeric requirements, use `acceptance_criterion` text. Every constraint must be covered by at least one plan entry, or be fully covered by an active waiver at the gate.
- The plan is required when a requirement becomes `approved`. Changing the statement, constraints, allocations or plan of an approved requirement is a governed change and makes affected results stale. A waiver is a disposition, not a fifth verification method.

**3. Verification results (SE-1).**
- **Implementation status:** The verification write gate is implemented in `sot_pkg/vv.py` and `sot_pkg/vv_evidence.py` as verification policy v1, applied to every new write, including writes to existing stores. In addition to the independence rules below, no author of the requirement may verify it. Inspection, demonstration and test evidence is stored in `document` entities with the matching `record_type`. Legacy requirements that already declare a valid method may use that declaration; other legacy requirements need a plan before verification.
- Append a dedicated `vv.recorded` event instead of revising the requirement, so recording a result does not itself change the requirement version. Payload: `purpose` (`verification` | `validation`), `plan_id`, `method`, `result` (`pass` | `fail` | `indeterminate`), target elements and operating cases, and `evidence[]`. Each event names one requirement; an atomic batch can record results for several.
- Server-side, stamp the verifier, `actor_assurance`, time, requirement version, and the versions or hashes of target values, calculations, source documents and evidence artifacts. Use these pins for staleness under R3/R4.
- Evidence required for a pass:
  - **Analysis:** a passing evaluation of the requirement's predicates, or a current `calc.run_recorded` result that satisfies the criterion.
  - **Inspection:** an inspection record identifying the inspected item and revision, with findings or an `artifact_ref`.
  - **Demonstration:** a record of the observed scenario and its outcome, with an event or `artifact_ref`.
  - **Test:** a test record naming the procedure, conditions and results, with measurements or an `artifact_ref`; measurement evidence must meet S2 calibration rules.
- Reject a pass if the method differs from the plan, evidence is missing, evidence is an unconfirmed candidate, or any current predicate for the covered targets and cases is failing or `indeterminate`. Missing targets (**R6**) cannot produce a pass.
- **Independence:** Add authority action `verify_requirement` and separation-of-duties key `requirement_verification`, enabled by default for fresh enforced v2 stores. The verifier must differ from every actor who created or changed the verified design values since the previous gate (or since creation if there was none), and from the actor who authored the submitted evidence. For regulatory or policy floor requirements, the verifier must also differ from the author of the requirement, and the result must carry token-bound or human-attested identity; self-asserted CLI/stdio identities are recorded but cannot clear a floor requirement under enforcement. Different actor IDs are a minimum technical separation, not proof that two agents reasoned independently.
- Derive each plan entry's state: `verified`, `failed`, `indeterminate`, `stale`, `waived`, or `unverified`. The latest result governs. Under enforcement, `confirm-suspect` cannot restore a stale verification; the verifier records a new result, which may cite still-applicable evidence with a rationale. Passing children do not automatically verify their parent; a parent can declare `method: "analysis"` with a roll-up criterion, and the independent verifier still records that result.

**4. Validation (SE-4).**
- Each accepted need declares `validation_plan[]` in the same form, referencing its operational scenarios. Validation uses `vv.recorded` with `purpose: "validation"` and records the intended environment and whether the validator is the stakeholder or an authorized representative. The same independence rules apply.
- A failed validation raises an issue linked to the need. Changing requirements in response goes through a change request.

**5. Bidirectional traceability (SE-3).**
- Build shared typed edges from needs, requirement derivation, `allocations[]`, `predicates.py:requirement_targets`, and V&V results, and use them in `build_traceability_matrix`, `lineage` and `impact`. Extend `view traceability` with optional reverse and coverage output, paginated and ACL-filtered. Report accepted needs without requirements, approved requirements without justification or (for leaf requirements) allocation, and in-scope design elements without a requirement or a justifying decision.

**6. Phase-gate rule.**
- At `handover.opened`, and in a read-only preview available before sealing the outgoing book, evaluate all in-scope requirements and needs against the outgoing baseline:
  - Every plan entry due at this phase or earlier must be `verified`, or fully covered by an active waiver. A waiver covering only some targets or cases leaves the rest subject to verification. Waived items stay distinct from verified items and enter the handover register.
  - Entries due at a later phase are automatically listed in the register as transferred, with the owner assigned by the handover. They are not counted as verified.
  - Only authorized supersession or retirement removes a requirement from scope. A rejected need needs a recorded rationale; an accepted need with no requirement and no disposition blocks the gate.
  - Due entries that are failed, indeterminate, stale or unverified block the gate unless fully covered by an active waiver. Draft requirements must be approved, or transferred in the register as open drafts with an owner. Missing plans and missing trace links are resolved by adding the plan, correcting the links, or recording the justification (`derived_basis` or a justifying decision).
- Fail closed at the gate if the preview is stale because the outgoing head changed. Introduce the rule together with Pivot 6; its read-only coverage report can land first.

Under enforcement, new writes cannot mark a requirement verified through the legacy `verification` object, and moving an approved requirement back to `draft` requires an approved change request.

**Migration:** Existing `data.verification` remains readable and historical events replay unchanged. In upgraded stores, legacy passes appear as **legacy verification — review required** under the warning mode and do not become verified results under enforcement without a new `vv.recorded` event. Legacy requirements can be upgraded by generating reviewable proposals from their existing method and evidence, without rewriting history. Default v1 `discover` and `context-pack` output stays unchanged. Expose the new operations through existing CLI patterns and the lean MCP read/commit verbs as well as the full profile.

---

## Derived Observations (Proactive Structural Findings)

Beyond answering point queries, a multi-agent project store contains structural patterns that are expensive for each stateless agent to rediscover on every turn. v2 adds a deterministic, read-only **observations** layer:

- **Deterministic topology—no LLM required:** Observations are computed purely from explicit typed links already in the store (`depends_on`, `field_provenance.sources`, `cr_links`, `waivers`, `assumptions`, `requirements`, and cross-book refs). Topology clustering decides what groups together; no probabilistic inference is used to generate findings.
- **Concrete finding classes:**
  1. **Root blockers:** The single open issue, unverified assumption, unapproved CR, or expired waiver upstream of the largest number of suspect or blocked items—e.g., *"Confirm `doc.k29` Rev1 on `pipeline_section.land_plat` and 14 downstream suspect items clear."*
  2. **Chokepoint values:** Entities or fields with high dependency fan-out (many downstream calculations, requirements, or cross-book references) where a single edit carries outsized blast radius.
  3. **Co-stale clusters:** Groups of bindings, requirements, and fields that went stale from the same root cause, collapsed into one actionable cluster instead of flooding the suspect queue (**M7**).
  4. **Recurring conflict sources:** Documents, roles, or interfaces that repeatedly generate competing values across revisions.
- **Surface & pinning:** Exposed as `sot.py view observations [--json]` and an MCP read (`sot://views/observations` / `view_observations` tool). Every observation payload is **pinned to the `head_hash`** it was computed at.
- **Never stored as facts:** Observations are strictly derived, ephemeral projections—never appended to `events.jsonl`. As soon as the log advances and underlying evidence changes, stale observations are regenerated or retired automatically.
- **Optional narration:** A human-facing or coordinator agent may optionally narrate the deterministic JSON findings in plain English, while the underlying grouping and counts remain 100% reproducible.

---

## Compatibility and Migration Strategy

1. **Zero-effort v1 open:** Any v1 store (`v1.0`–`v1.8.x`) opens in v2 as a single-book library with `effective_at = timestamp`, single-stage fields, and unitless numeric advisory notices.
2. **CLI & MCP backward compatibility:** All v1 CLI subcommands and all 28 v1 MCP tools remain supported in v2. New v2 capabilities extend payloads with optional fields and add new subcommands (`book`, `handover`, `cr rollback`, `migrate-provenance`, `view observations`).
3. **Opt-in strictness:** Unit enforcement, multi-stage requirements, and document-hold blocking default to `warn` on upgraded v1 stores and `enforce` on freshly initialized v2 stores, controlled in `manifest.json`.
4. **Upgrade tooling:** `sot.py upgrade-store --to v2` performs non-destructive schema/manifest upgrades, while `migrate-units` and `migrate-provenance` generate reviewable event batches rather than mutating history.

---

## Phasing and Test Plan

v2 will ship in three incremental phases, each validated against **White Rose CCS Cycle 4+** (real multi-agent runs on authentic engineering data) before moving to the next:

Re-phased after the 13-workflow hard-science & physical-engineering storyboard audit ([`docs/workflow-storyboards.md`](../workflow-storyboards.md), gaps `S1`–`S16` in [`docs/known-gaps.md`](../known-gaps.md)):

| Phase | Scope | Primary Validation |
|---|---|---|
| **`v2.0-alpha`** *(Complete: `alpha.1`–`alpha.4`)* | Pivot 1 (Quantities: unit, tolerance, case, affine/delta + optional measurement uncertainty `unc` / guard-band `indeterminate` [**S1**]), Pivot 2 (Coexisting lifecycle stages), Pivot 3 (Bi-temporal facts + **S2** calibration windows), Clean-room foundation consolidation (`FieldClaim`, 7-value `basis`, in-log policy, single-point ACL, `candidate` posture, lean MCP), content-addressed `artifact_ref` + `validate --verify-artifacts` [**S5**], dynamic set-query calc bindings (`stale_set_membership`) + cross-field ordering predicates [**S9**], and client `tx_id` idempotency [**M11**] | Unit + integration suite + **White Rose Cycle 4a**: multi-unit pressure/ID checks, affine/delta temperature trap, guard-band indeterminate checks, multi-stage pipe IDs, bi-temporal replay, hashed artifact refs, and dynamic aggregate-set staleness. |
| **`v2.0-beta`** | Pivot 5 (Books & federation + project ledger), Pivot 6 (Phase-gate handover + register), Pivot 4 (Entity identity lifecycle), gate-scoped hold points [**S7**], verifiable interface exports between company books with bilateral ICD sign-off [**S11**], non-mutating `feedback.challenge` links against sealed phase books [**S12**], and Pivot 10 (stakeholder needs, independent verification and validation, bidirectional traceability, V&V phase-gate rule [**SE-1**–**SE-4**]) | **White Rose Cycle 4b**: split into OPP / NGC / Standards books with bilateral ICD sign-off, FEED → Detailed Design sealed handover with hold points and mandatory register, ops `feedback.challenge` against sealed design book, `land_plat` subsea/riser split and `03-EX33002` retirement; Pivot 10 tests where a designer's self-verification, an evidence-free pass, and a pass contradicting a failing predicate are rejected, a due unverified requirement blocks handover, and a need traces forward to design and back from evidence. |
| **`v2.0`** | Pivot 7 (CR rollback), Pivot 8 (Document control + `migrate-provenance`), Derived observations (`view observations`), Pivot 9 (optional SQLite index), typed architecture links [**SE-5**], integration evidence [**SE-6**], trade-study decisions [**SE-7**], technical performance measures and margins [**SE-8**], and risk and opportunity records [**SE-9**]; smaller follow-ups [**SE-10**–**SE-13**] as needed | **White Rose Cycle 4c**: partial CR rejection + compensating rollback, K29 clause hold + legacy citation migration, deterministic root-blocker observation verification, 10k-event SQLite benchmark, plus systems engineering checks for integrated subsystems, a recorded trade study, shrinking performance margins, and handover of open risks. |

### Dedicated Quantities & Affine/Delta Test Plan (Design)

`v2.0-alpha` will include unit and CLI/MCP tests covering:
- **Compatible unit conversion & source fidelity:** writing `2 in` and comparing against `>= 50.8 mm` passes while preserving `"v": 2, "unit": "in"` as written.
- **Wrong dimension hard-reject:** writing `mm` into a `pressure` field fails pre-commit validation.
- **Affine vs delta temperature conversion:** `10 °C == 50 °F` (absolute), while `10 Δ°C == 18 Δ°F` (delta); `1 K == 1 Δ°C`.
- **Affine arithmetic guards:** `50 °C − 10 °C → 40 Δ°C` (valid); `10 °C + 10 Δ°C → 20 °C` (valid); `10 °C + 20 °C → error` (refused); multiplication/division in ideal-gas calc converts `°C`/`°F` to `K` first.
- **Calc input kind enforcement:** `Q = m · cp · ΔT` declares `ΔT` as `temperature/delta`; passing absolute `20 °C` is refused, passing `20 Δ°C` succeeds and tags output unit/kind.
- **Gauge vs absolute pressure (`barg`/`bara`):** comparing `240 barg` vs `330 bara` fails loudly without a declared `atm_ref`; with `atm_ref = 1.01325 bara`, converts accurately using the same offset mechanism.
- **Tolerance worst-case edge checks:** `{v: 2.00, unit: "in", tol: {abs: 0.05}}` against `>= 1.98 in` fails because worst-case low edge `1.95 in < 1.98 in`.
- **Legacy migration:** bare float emits `unitless` warning; `migrate-units` using schema `default_unit` records `origin: "inferred"`.

---

---

## Future Domain Plugins (Post-Core Extensions)

To keep the core data architecture domain-neutral, discipline-specific ingestion and connectivity models live in optional plugins rather than core schemas. The planned testbed for these plugins is documented in `/workspace/house-sot-x/pid-test-plan.md` (built on public UK Government White Rose CCS KKDs under Open Government Licence v3.0; source PDFs are kept out of git):

1. **Process connectivity & P&ID ingestion plugin**
   - Minimal typed model: `process.equipment`, `process.line`, `process.instrument` (with valve/control subtypes), and `process.port` (nozzles, line ends, tees, off-sheet connectors) linked by `has_port`, `connects_to`, `depicts`/`sourced_from`, and `same_as`/`member_of`. Stable internal IDs remain independent of printed tags.
   - **Evidence-first ingestion:** Every extracted item carries `origin: "extracted"`, method (`text`, `vector`, `raster-trace`, `visual-transcription`), drawing number, PDF page, edition SHA-256, bounding box, raw label, and `unconfirmed` status. Unconfirmed readings never overwrite governing values (e.g., K31 drawing 200 barg vs K05 decision 235 barg on offshore filters `03-FIL32003`); ambiguous bubbles (e.g., `35-HCV-012` vs `35-HCV-D12`) are preserved as uncertain rather than silently normalized.
   - **Three-layer off-sheet connector direction verification** (guarding against flipped connectors across sheet boundaries):
     1. *Three on-sheet signals:* connector symbol/arrow orientation relative to the line, printed `TO`/`FROM` wording or target drawing reference, and adjacent line flow arrows. Disagreement marks direction `uncertain`.
     2. *Cross-sheet pair check:* every connector must match a mate on the target sheet carrying the same line number, with exactly one outgoing and one incoming end; two outgoing or two incoming ends raise a hard `connector_direction_conflict`.
     3. *Process flow-sense check:* direction must agree with equipment physics (pump suction → discharge, check-valve orientation, PIG launcher outlet → receiver inlet), flow direction elsewhere on the line, and the PFD (catches double-flipped pairs). Tested on the Camblesforth receiver-to-launcher pair (`300-PD-34-016-9B0-N-D110`, K31 pages 23–24).
   - **Overlay human-validation workflow:** Reviewers validate against the original drawing image with bounding-box overlays color-coded by status (`confirmed`, `unconfirmed`, `uncertain`, `conflict`), risk-ordered review queues, one-click connector-mate jump, and separation of duties (transcribing agent cannot confirm its own readings).

2. **DEXPI import/export plugin**
   - Stdlib XML mapping for public DEXPI 1.3 (Proteus XML) and DEXPI 2.0 reference test cases (e.g., `E06V01-VER.EX01.xml`, `C01V04-VER.EX01.xml`) into the process-connectivity plugin without external dependencies.

3. **Scanned-table ingestion plugin (per-table number-locale declaration)**
   - Validated against White Rose **K23 Full Chain Heat & Material Balances** (14 tables, 97 stream columns): renders selectable-text pages to image-only inputs so vision transcription can be scored cell-by-cell against the ground-truth text layer.
   - **Locale & physics guards:** Number format (decimal comma vs decimal point, space thousands separators) is declared per document/table (e.g., K23 Table 2.12 uses decimal commas like `"1,005 bar g"` = `1.005 barg` while its composition cells use decimal points and the other 13 tables use decimal points)—never guessed cell by cell. Ambiguous strings without locale context are rejected or stored as uncertain; physics checks verify split/mixer mass balance, phase-plausible density, and cross-document P/T agreement.

4. **SysML v2 import/export plugin**
   - Optional `v2.0` or later exchange plugin, outside the domain-neutral core, starting after Pivot 10. Export parts, interfaces, requirements and V&V links to SysML v2 textual notation first; add candidate-only imports later through the Systems Modeling API and Services representation. Preserve ID mappings and report unmapped constructs, as described in the [systems engineering gap review](se-gap-review.md#sysml-v2-relationship).

---

## How to Comment

This RFC is open for feedback before `v2.0-alpha` implementation begins. Please share questions, counter-examples, or alternative designs in **[GitHub Discussions](https://github.com/lowry77880/agent-SoT/discussions)** (under the *"agent-SoT v2 design proposal (RFC): feedback welcome"* thread) or open an issue referencing the relevant Pivot number.


---

## Clean-Room Adoptions & Open Blind Spots (`v2.0.0-alpha.3`)

Following the clean-room architecture comparison (`docs/design/cleanroom/comparison.md`), all **5 priority foundation adoptions** landed in **`v2.0.0-alpha.3`** before building Increment 4:

| # | Clean-Room Adoption | Status | Implementation |
|---|---|---|---|
| 1 | In-log governance policy (`policy.updated`, `--as-of`, SoD, `migrate-policy`; M4) | **Landed (`alpha.3`)** | `sot_pkg/policy.py`, `sot_pkg/governance.py` |
| 2 | Unified internal `FieldClaim` layer & single 7-value `basis` enum (deprecating `kind`/`origin`) | **Landed (`alpha.3`)** | `sot_pkg/claims.py`, `sot_pkg/provenance.py` |
| 3 | Lean MCP profile (10 core verbs, 5,332 B vs 40,988 B full — 87.0% reduction; `full` remains default until v2.0 final) | **Landed (`alpha.3`)** | `sot_pkg/mcp_profiles.py`, `sot_pkg/mcp_server.py` |
| 4 | Single-point read ACL (`scoped_state`, M9) & standard truncation envelope (F-03/F-14) | **Landed (`alpha.3`)** | `sot_pkg/acl.py`, `sot_pkg/context.py`, `sot_pkg/cli_read.py`, `sot_pkg/mcp_resources.py` |
| 5 | First-class `posture: candidate` (SoD confirmation), explicit `$absent` unset (F-12) & non-deadlocking multi-entity rules (F-01) | **Landed (`alpha.3`)** | `sot_pkg/claims.py`, `sot_pkg/cli_claims.py`, `sot_pkg/predicates.py`, `sot_pkg/schema_check.py` |

### Increment 4 Status & `v2.0-alpha` Completion (`v2.0.0-alpha.4`)
- **`v2.0-alpha` is complete** across `alpha.1`–`alpha.4` (215 tests green on Python 3.10–3.13; 0 B delta on v1 `discover`/`context-pack`):
  - **S5 content-addressed artifacts** landed on `FieldClaim` (`value_type="artifact_ref"`), with `artifact add|verify|list`, `validate --verify-artifacts`, tamper/swap/missing detection, identical-content no-invalidation, suspect flagging on changed `sha256`, and lean/full MCP exposure.
  - **S9 dynamic set-query calc bindings & cross-field ordering predicates** landed on `FieldClaim` (`value_type="set_aggregate"`), with sorted member+version hashing (`stale_set_membership`), candidate exclusion, unit-checked SI sums (including mixed `kW`/`hp` and `kVA`), and `op="ordered"` alarm/safety hierarchies with deadbands.
  - **M11 client `tx_id` idempotency** landed on `propose`, `artifact add`, and MCP `sot_commit`.
- **Entering `v2.0-beta` next:**
  1. **Pivot 5 — Books & federation** (project as a library of ownership-scoped books + project ledger).
  2. **Pivot 6 — Phase-gate handover** (sealed phase books + mandatory carryover register for open issues/waivers/assumptions).
  3. **Pivot 4 — Entity identity lifecycle** (permanent internal IDs separate from printed tags; split, merge, renumber, retire).
  4. **S7 — Gate-scoped hold points** (witness/PSSR/permit blockers that prevent gate advancement until independently cleared).
  5. **S11 — Bilateral ICDs & confidential cross-book interface projection** (verifiable partial sharing between company books).
  6. **S12 — Non-mutating `feedback.challenge` links** (operations pushing back against sealed design-phase books).
  7. **Pivot 10 — Needs, independent V&V and bidirectional traceability** (stakeholder needs, verification plans, independent evidence-backed results, validation, and requirement checks at phase gates).

### Remaining Open Blind Spots (from `comparison.md` §4)
These five architectural blind spots remain **open** for post-alpha design:
1. **Governed Schema Evolution & Attribute Renames** across historical entities while preserving `--as-of` replay.
2. **Operational Human-Attestation Key Lifecycle in MCP** (out-of-band confirmation, key rotation, revocation).
3. **Blob & Candidate Garbage Collection at Multi-Year Scale** (retention/pruning for superseded/rejected candidate blobs and compacted checkpoints).
4. **Correlated Uncertainty Propagation** (covariance / Monte Carlo beyond independent ISO 14253-1 quadrature).
5. **Pre-Work Semantic Intent Board** (lightweight agent work-intent signaling to avoid duplicate effort before commit-time OCC/lease collision).
