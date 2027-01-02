# agent-SoT v3 Slice 1 Runbook

This runbook documents the exact commands for operating **agent-SoT v3 Slice 1** (physical engineering Design-Basis Rev A ingestion, Rev A → Rev B clause-level diffing, fact-once governance, provisional propagation, and stamped generated views). Run the commands from the repository root. The sample uses the small synthetic documents in [`fixtures/v3/toy`](../../fixtures/v3/toy).

> **Prerequisites:** Python 3.10–3.13 (standard library only). `pdftotext` (from `poppler-utils`) is needed only for PDF inputs.

---

## 1. Rev A Registration & Extraction

### Build a synthetic toy store
```bash
python3 fixtures/v3/toy/build_toy_store.py --store /tmp/agent-sot-toy
```
This creates a fresh v3 store, registers the synthetic Rev A document, records seven requirements with verbatim clause pointers, and opens a clarification query for two conflicting pressure values. The script refuses to overwrite an existing directory. In the commands below, replace `<store>` with `/tmp/agent-sot-toy` and `<doc_id>` with `document.toy-coverage` unless you are using your own store.

### Register any controlled source document revision
```bash
python3 sot.py --root <store> source register <doc_id> \
  --file <path/to/doc.pdf> \
  --rev "Rev A" \
  --role contributor \
  --rationale "Register controlled source Rev A"
```

### Section-by-section Extraction Coverage Report
```bash
python3 sot.py --root <store> req coverage <doc_id> "Rev A"
```
Lists every section and table, extracted requirement count, clarification query count, and explicitly flags every undispositioned zero-requirement section.

### Human Disposition of Zero-Requirement Sections & Human-Only Agreement
```bash
# Disposition a non-normative zero-requirement section (token-bound human required)
python3 sot.py --root <store> \
  --principals-file <store>/principals.json --principal-token <owner_token> \
  source disposition <doc_id> --rev "Rev A" --section "5 Notes" \
  --disposition non_normative_section --role admin --rationale "Introductory or explanatory notes"

# Agree a requirement (token-bound human ONLY; agents are denied with FR-33)
python3 sot.py --root <store> \
  --principals-file <store>/principals.json --principal-token <owner_token> \
  req agree <req_id> --role admin --rationale "Owner agreement for Baseline 0"

# Two-party sign Requirements Baseline 0 (token-bound human per required party)
python3 sot.py --root <store> \
  --principals-file <store>/principals.json --principal-token <owner_token> \
  baseline sign baseline.req-0 --party owner --role admin --rationale "Owner sign-off"
```

---

## 2. Single-Command Rev A → Rev B Clause Diff Pipeline

To compare the synthetic Rev B document with the toy store created above:

```bash
# Step 1: Register the Rev B document on the existing controlled source document
python3 sot.py --root /tmp/agent-sot-toy source register document.toy-coverage \
  --file fixtures/v3/toy/coverage/coverage-rev-b.txt \
  --rev "Rev B" \
  --role contributor \
  --rationale "Register synthetic toy Design Basis Rev B"

# Step 2: Run the clause-by-clause diff (single command; --record commits flags & selective proof suspects)
python3 sot.py --root /tmp/agent-sot-toy source diff document.toy-coverage \
  --from "Rev A" --to "Rev B" \
  --record --role contributor
```

Omit `--record` and `--role` for a read-only dry diff report. `source register` segments the entire source (prose sentences/paragraphs and table rows/cells) into a fact-once clause registry stored on the document revision (`clause_count`), and `source diff` aligns **all** clauses between revisions so no text change can ever go silent. The JSON output reports:
- `clause_changes[]` — complete whole-document ledger of every non-exact clause alignment (`moved`, `modified`, `deleted`, `added`) with deterministic `change_id` and `citing_requirements[]`
- `uncovered_changes[]` — every changed clause touching no citing requirement (added, deleted, modified, or moved; `flag: "uncovered_change"`). Open `uncovered_change` items block `requirements_baseline` until dispositioned through the gate
- `changed_requirements[]` — requirements on substantively modified clauses (`flag: "source_changed"`), including governed unit-table conversions across all supported dimensions (`unit_change_equivalent` stays on the same requirement, never a deletion) and changes to numbers, number words (`five-stage` -> `six-stage`), units, modal verbs, negations, comparison words, or table cells
- `moved_clauses[]` — identical obligations relocated to a new section/page (`substantive: false`; `--record` updates `clause_pointer` automatically without staling or suspecting `vv.recorded` proofs)
- `cosmetic_edits[]` — pure prose rewords (`classification: "reword"`, only when all numbers, number words, units, modals, negations, and comparison words are identical; never applied to table cells; do NOT flip proofs to `suspect`)
- `deleted_clauses[]` — requirements whose Rev A clause was removed (`action: "propose_requirement_deleted"`, never auto-deleted)
- `uncovered_clauses[]` — newly added normative Rev B clauses (`flag: "uncovered_clause"`)
- `clarification_query_updates[]` & `proposed_query_closures[]` — open `clarification_query` items resolved by Rev B (discrepancy now agrees or TBD filled; agents may only propose closure — closing requires a token-bound human principal)
- `potential_change_orders[]` — scope/threshold changes on a contract-frozen baseline
- `suspect_proofs[]` and `untouched_proofs[]` — selective proof suspect propagation (only proofs bound to substantively changed/deleted clauses flip `suspect`)

### Post-Diff Agent Steps (Reconciling the Store Through the Gate)

After `source diff --record`, reconcile each diff bucket through the commit gate:

#### A. Update a changed requirement (revise statement, constraints, and Rev B `clause_pointer`)
```bash
# Compute sha256:<hex> for the verbatim Rev B quote
Q_REV_B="<verbatim Rev B quote>"
H_REV_B=$(python3 -c 'import hashlib,sys; print("sha256:"+hashlib.sha256(sys.argv[1].encode()).hexdigest())' "$Q_REV_B")

python3 sot.py --root <store> propose \
  --type entity.revised --subject <req_id> \
  --role contributor --actor agent \
  --rationale "Update <req_id> to Rev B value and clause pointer" \
  --evidence "document:<doc_id>:Rev B" \
  --data '{"statement":"<updated statement>","constraints":[{"field":"<field>","op":"<=","value":1650,"unit":"psig"}],"lifecycle_state":"proposed","clause_pointer":{"doc_id":"<doc_id>","revision":"Rev B","section":"<section>","page":1,"line_start":5,"line_end":5,"quote":"'"$Q_REV_B"'","quote_sha256":"'"$H_REV_B"'"}}'
```

#### B. Add a newly uncovered Rev B requirement (quantitative OR qualitative)
```bash
# Quantitative obligation (uses constraints[] with typed units):
python3 sot.py --root /tmp/agent-sot-toy propose \
  --type requirement.defined --subject req.toy.o2-limit \
  --role contributor --actor agent \
  --rationale "Extract newly added Rev B O2 obligation" \
  --evidence "document:document.toy-pdb:Rev B" \
  --title "Discharge O2 limit" \
  --data '{"statement":"An oxygen removal guard bed shall limit discharge O2 concentration to 10 ppmv maximum.","verification_method":"analysis","rationale":"Protect downstream pipeline","constraints":[{"field":"discharge_o2","op":"<=","value":10,"unit":"ppmv"}],"clause_pointer":{"doc_id":"document.toy-pdb","revision":"Rev B","section":"2 Process Operating Basis","page":1,"line_start":9,"line_end":9,"quote":"'"$Q_REV_B"'","quote_sha256":"'"$H_REV_B"'"}}'

# Qualitative obligation (no numeric threshold — declare a measurable acceptance_criterion):
python3 sot.py --root /tmp/agent-sot-toy propose \
  --type requirement.defined --subject req.toy.no-sparing \
  --role contributor --actor agent \
  --rationale "Extract qualitative sparing obligation" \
  --evidence "document:document.toy-pdb:Rev B" \
  --title "No sparing of major rotating equipment" \
  --data '{"statement":"Major rotating equipment shall not be spared.","verification_method":"inspection","acceptance_criterion":"Equipment list and P&ID confirm single-train unspared compressor and pump tags.","rationale":"Project sparing philosophy","clause_pointer":{"doc_id":"document.toy-pdb","revision":"Rev B","section":"2 Process Operating Basis","page":1,"line_start":8,"line_end":8,"quote":"'"$Q_QUAL"'","quote_sha256":"'"$H_QUAL"'"}}'
```

#### C. Disposition `uncovered_change` items (required before freezing a `requirements_baseline`)
Every changed clause touching no citing requirement appears in `uncovered_changes[]` with a `change_id`. Agents disposition each item through the gate as `new_requirement`, `propose_tombstone`, `no_obligation`, or `linked_existing_requirement` with a rationale:
```bash
# Example: disposition an added clause after extracting a new requirement
python3 sot.py --root /tmp/agent-sot-toy source disposition-change document.toy-pdb \
  --change-id <change_id> \
  --disposition new_requirement --req-id req.toy.o2-limit \
  --from-rev "Rev A" --to-rev "Rev B" \
  --role contributor --actor agent \
  --rationale "Extracted Rev B oxygen removal guard bed obligation as req.toy.o2-limit"

# Example: disposition a non-normative prose edit as no_obligation
python3 sot.py --root /tmp/agent-sot-toy source disposition-change document.toy-pdb \
  --change-id <change_id> \
  --disposition no_obligation \
  --from-rev "Rev A" --to-rev "Rev B" \
  --role contributor --actor agent \
  --rationale "Introductory prose rewording; introduces no engineering obligation"
```

#### D. Tombstone a deleted requirement (token-bound human ONLY; tombstones are fully immutable)
```bash
python3 sot.py --root /tmp/agent-sot-toy \
  --principals-file /tmp/agent-sot-toy/principals.json --principal-token tok-owner \
  req delete <req_id> --reason "Deleted in Rev B under CR-001" \
  --change-request cr.001 --role admin
```

#### E. Handle open clarification queries (agents propose closure; token-bound human closes)
```bash
# Agent proposes closure while leaving status open:
python3 sot.py --root /tmp/agent-sot-toy propose \
  --type entity.revised --subject <cq_id> \
  --role contributor --actor agent \
  --rationale "Rev B resolves recorded discrepancy/TBD; proposing closure for human review" \
  --evidence "document:document.toy-pdb:Rev B" \
  --data '{"v3_flags":["proposed_closure"],"proposed_resolution":"Resolved in Rev B."}'

# Token-bound human closes the clarification query through the gate:
python3 sot.py --root /tmp/agent-sot-toy \
  --principals-file /tmp/agent-sot-toy/principals.json --principal-token tok-owner \
  propose --type entity.revised --subject <cq_id> \
  --role admin --actor alice-owner \
  --rationale "Rev B resolves recorded discrepancy/TBD" \
  --evidence "document:document.toy-pdb:Rev B" \
  --data '{"status":"closed","client_response":"Resolved in Rev B.","response_evidence_ref":"document.toy-pdb:Rev B"}'
```

#### F. Check downstream impact, suspect proofs, provisional propagation, and strict validation
```bash
# Traverse clause_pointer citations & downstream dependencies for the revised document
python3 sot.py --root <store> impact <doc_id> --json

# Check provisional roots and downstream blast radius
python3 sot.py --root <store> provisional status

# Strict store-wide validation (hash chain, INV-02, INV-11, INV-13, FR-30, FR-32)
python3 sot.py --root <store> validate --strict --json
```

---

## 3. Fact-Once Audit & Gated Merge (INV-02)

```bash
# Store-wide collision & unregistered fan-out audit
python3 sot.py --root <store> fact audit

# Collapse duplicate literals into one canonical owner + $fact_ref pointers via gated fact.merged
python3 sot.py --root <store> fact merge \
  --canonical equipment.c-101 --field catalyst_bulk_density \
  --duplicates system.line-101 \
  --role contributor --rationale "Consolidate duplicate fact into $fact_ref"
```

---

## 4. Provisional Propagation Status (INV-14)

```bash
python3 sot.py --root <store> provisional status
```
Returns every provisional root (`assumed` / `placeholder` fields and open `missing_input` records), blast radius sorted descending, and every downstream entity, calc binding, and view marked `provisional` with root pointers.

---

## 5. Stamped Generated Views & Staleness Verification (INV-03)

```bash
# Render stamped Requirements Specification
python3 sot.py --root <store> view render-v3 \
  --class requirements_spec --baseline baseline.req-0 \
  --format markdown -o projections/req-spec-b0.md

# Render stamped Requirements Traceability Matrix (RTM)
python3 sot.py --root <store> view render-v3 \
  --class traceability_matrix --baseline baseline.req-0 \
  --format markdown -o projections/rtm-b0.md

# Render stamped Equipment Datasheet (resolves $fact_ref and shows provisional status)
python3 sot.py --root <store> view render-v3 \
  --class equipment_datasheet --entity equipment.c-101 \
  --format markdown -o projections/datasheet-c101.md

# Verify any rendered view's stamp -> FRESH | STALE | TAMPERED
python3 sot.py --root <store> view verify-stamp projections/req-spec-b0.md
```

---

## 6. Store Validation

```bash
python3 sot.py --root <store> validate --strict --json
```

---

## 7. Slice 2 — Native P&ID Connectivity, Layout Stability, Render-Fit & Diff-Since-Viewed

Build the generic synthetic toy P&ID store (vessel `V-101`, pump `P-101`, preheater `E-101`, two process lines referencing `line_spec.cs150`, isolation and control valves, flow transmitter/controller, and `LOOP-101`):

```bash
python3 fixtures/v3/toy/build_toy_pid_store.py
python3 sot.py --root fixtures/v3/toy/pid-store validate
```

### 7.1 Connectivity Graph, Persisted Layout & Stamped SVG P&ID

```bash
# Inspect persisted layout hints (keyed by stable internal object ID)
python3 sot.py --root fixtures/v3/toy/pid-store pid layout show PID-001

# Deterministic render-fit check (unplaced objects, label overflow, collisions, sheet bounds)
python3 sot.py --root fixtures/v3/toy/pid-store view fit-check PID-001

# Render stamped SVG P&ID (enforces fit check with --strict-fit) and verify stamp
python3 sot.py --root fixtures/v3/toy/pid-store view render-pid PID-001 --strict-fit -o fixtures/v3/toy/pid-sample/PID-001.svg
python3 sot.py --root fixtures/v3/toy/pid-store view verify-stamp fixtures/v3/toy/pid-sample/PID-001.svg

# Render stamped Line List and Instrument Index from the same connectivity graph
python3 sot.py --root fixtures/v3/toy/pid-store view render-v3 --class line_list --format markdown
python3 sot.py --root fixtures/v3/toy/pid-store view render-v3 --class instrument_index --format markdown
```

### 7.2 Attribute Edits, New Object Placement & Targeted Layout Fixes

```bash
# Pure attribute edit (tag rename or line_spec update) leaves persisted layout hints byte-identical
python3 sot.py --root <store> pid edit equipment.p101 --tag P-101A --role contributor --rationale "Rename pump tag"

# Adding a new object on PID-001 triggers an unplaced_object layout task on fit-check
python3 sot.py --root <store> pid add instrument.pt101 --kind instrument --tag PT-101 --sheet PID-001 \
  --data '{"function":"transmitter","measured_variable":"pressure","connected_to":{"object_id":"process_line.l101","port_id":"TAP"}}' \
  --role contributor --actor pid-agent
python3 sot.py --root <store> view fit-check PID-001 --raise-tasks --role contributor --actor fit-checker

# Place only the new object via presentation-only layout.updated (other coordinates stay fixed)
python3 sot.py --root <store> pid layout set PID-001 --object instrument.pt101 \
  --x 320 --y 180 --width 44 --height 44 \
  --role contributor --actor layout-agent --rationale "Place PT-101 on PID-001"
```

### 7.3 Tombstone Removal, Atomic Batching, Layout Pruning & Strict Validation

- **Removal policy (`pid remove`):** Removing an object appends a `pid.removed` tombstone event (history is never erased; `id` and `asset_id` are never reused; layout hints are retired automatically). By default the commit gate rejects removal if any active connection or P&ID object still references the target (`INV-05.object_in_use`); pass `--unlink-connections` to unlink touching connections atomically in the same commit, or use `pid batch --file ops.json` for multi-step atomic edits (all or nothing).
- **Evidence rules for system-generated and administrative events:** `view fit-check --raise-tasks` creates layout tasks that record the deterministic fit-check findings in `payload.details`; separate evidence is not required. Administrative events (`policy.updated`, `store.governance_enabled`, `principal.revoked`, and `checkpoint.sealed`) record their own actor, rationale, and applicable approval references, so evidence is optional. These rules are defined in `sot_pkg/evidence_rules.py`. Manually raised issues and other engineering claims still require evidence under strict validation.
- **Evidence for `policy update`:** repeat `--evidence` with `kind:ref` (for example `document:PROJECT-PROCEDURE-1`), a JSON object, or a JSON array of evidence objects. Plain text without a kind is stored as a `statement`. Supplied evidence must still satisfy the event schema.
- **`validate --strict` on P&ID stores:** Designer-originated P&ID graph authoring (`entity.created`/`entity.revised` on P&ID kinds, `connectivity.linked`/`unlinked`, `pid.removed`), presentation metadata (`layout.updated`), and `milestone.labeled` do not demand external evidence records (optional `--evidence kind:ref` is supported where evidence applies). Independent per-object attributes (such as `nominal_size` across separate process lines) do not trigger `INV-02.unregistered_fanout`; fan-out is scoped to records sharing an explicit engineering scope.

```bash
# Strict validation on the clean toy P&ID store (0 errors, 0 warnings)
python3 sot.py --root fixtures/v3/toy/pid-store validate --strict --json

# Unset an attribute cleanly (rejects unknown or protected fields loudly)
python3 sot.py --root <store> pid edit process_line.l101 --unset insulation --role contributor

# Tombstone a P&ID object and atomically unlink touching connections (never erases history)
python3 sot.py --root <store> pid remove instrument.pt901 --reason "De-scoped" --unlink-connections --role contributor --actor pid-agent

# Apply multiple P&ID operations atomically through the commit gate (all or nothing)
python3 sot.py --root <store> pid batch --file ops.json --role contributor --actor pid-agent --evidence drawing:PID-001-REV0

# Prune any orphaned layout hints on a sheet
python3 sot.py --root <store> pid layout prune PID-001 --role contributor --actor layout-agent
```

#### Project policy for removals and other Slice 2 operations

By default, any principal permitted by the commit gate may record a P&ID removal. A project's procedures set stricter rules through a versioned `policy.updated` event (INV-17). The following policy denies removal to contributor agents and requires a token-bound human for every removal:

```bash
cat > removal-policy.json <<'JSON'
{
  "mode": "enforce",
  "rules": [
    {"role": "contributor", "effect": "deny", "actions": ["remove"]},
    {"role": "*", "effect": "require", "actions": ["remove"], "principal": "token_bound_human"},
    {"role": "*", "effect": "allow", "actions": ["*"]}
  ]
}
JSON

python3 sot.py --root <store> --principals-file <principals.json> --principal-token <human-admin-token> \
  policy update --policy @removal-policy.json --role admin --actor alice \
  --rationale "Project procedure: only a signed-in human may remove objects" \
  --evidence document:PROJECT-PROCEDURE-1

# Contributor removal is rejected under this policy
python3 sot.py --root <store> --principals-file <principals.json> --principal-token <contributor-token> \
  pid remove instrument.pt901 --reason "De-scoped" --unlink-connections --role contributor --actor pid-agent

# Human owner removal is accepted
python3 sot.py --root <store> --principals-file <principals.json> --principal-token <human-admin-token> \
  pid remove instrument.pt901 --reason "De-scoped" --unlink-connections --role admin --actor alice
```

- `remove` covers `pid.removed`, `connectivity.unlinked`, `requirement.deleted`, and `calc.retired`. Setting a P&ID object's `deleted` field through a generic edit is checked as a removal as well.
- A constraint with `"effect": "require"` applies in addition to every allow rule; another allow rule, including `"*"`, does not waive it. A rule may also match `"principal_type": "agent"` or `"principal_type": "human"`.
- Every registered event type maps to a policy action in `sot_pkg/policy_actions.py`. A rule can name the action, the exact event type, or a wildcard pattern such as `source.*`. Besides the existing actions, the available actions are `remove`, `connect`, `layout`, `source`, `calculate`, `view`, and `administer`.
- Operations stored as generic entities also accept `source.register`, `clarification_query`, and `pid.write` as action names. `pid.batch` restricts batch commits, and `view.accessed` restricts `view mark-viewed`.
- `pid batch` checks every contained operation against project policy at the commit gate. All operations in a batch run as the batch caller; one rejected operation leaves the whole batch unwritten.
- To define an allow-list for a new action, grant that action explicitly to the permitted roles. For compatibility, if a policy has no allow rule naming one of the newer actions, the related older permissions (`assert`/`supersede`, or `supersede` for removal) continue to grant it; administrative events retain their dedicated authority checks. Unknown event types are denied.

`pid batch` applies its operations to a working copy and validates the final graph. Authority is checked for each operation. Related objects and their connections can therefore be removed in any order, while a final state with dangling references rejects the entire batch.

### 7.4 Non-Engineering Access Tracking, Milestone Labels & Diff-Since-Viewed

```bash
# Record view access (stored in view_access.jsonl; does not modify events.jsonl or state_hash)
python3 sot.py --root <store> view mark-viewed PID-001 --actor alice-checker

# Apply milestone-only revision labels (token-bound human under enforced governance)
python3 sot.py --root <store> baseline create baseline.ifa0 --role admin --actor alice-checker --rationale "Freeze IFA-0"
python3 sot.py --root <store> baseline milestone IFA-0 --baseline baseline.ifa0 --role admin --actor alice-checker --rationale "Issue for Approval 0"

# Render at @head (stamps AT_MILESTONE or CHANGES_SINCE) or replay a historical milestone, then verify stamp
python3 sot.py --root <store> view render-pid PID-001 --strict-fit -o PID-001.svg
python3 sot.py --root <store> view render-pid PID-001 --milestone IFA-0 -o PID-001-IFA0.svg
python3 sot.py --root <store> view verify-stamp PID-001.svg

# Read-only fit-check works for observer principals without a role override; --raise-tasks allocates distinct IDs per problem
python3 sot.py --root <store> view fit-check PID-001

# Return field-level changes since the reviewer last viewed PID-001, or between two milestones
python3 sot.py --root <store> view diff-since-viewed PID-001 --actor alice-checker
python3 sot.py --root <store> view diff-since-viewed PID-001 --from-milestone IFA-0 --to-milestone IFC-1
```

---

## 8. Phase 3 — Lifecycle, Asset Continuity, Findings, Regulator Approvals & Handover (Toy Sample)

All Phase 3 command groups (`stage`, `option-set`, `asset`, `finding`, `approval`, `change-order`, `status`) appear in `python3 sot.py --help` and support group help (for example `python3 sot.py asset --help`). Every Phase 3 event type exposes its payload schema via `python3 sot.py schema --event <type>`.

### Lifecycle stage & project-phase mapping

Canonical stages (`V3_LIFECYCLE_STAGES`) accept common project-phase aliases on `stage transition --to`:

| Canonical stage | Accepted aliases |
|---|---|
| `concept` | `pre_feed`, `fel1`, `fel2`, `select`, `feasibility` |
| `design` | `feed`, `fel3`, `detailed_design`, `detail_design`, `engineering` |
| `specified` | `spec`, `datasheet` |
| `purchased` | `procurement`, `purchasing` |
| `as_built` | `construction`, `fabrication`, `installation`, `commissioning` |
| `as_operated` | `operations`, `operating`, `ops` |
| `decommissioned` | `decommissioning`, `closure`, `abandonment`, `demolition` |

### Post-freeze edit rule (handover / contract freeze)

After a two-party signed `handover_freeze` or `contract_freeze`:
- **Engineering baseline mutations** (`pid add/edit/remove`, `propose entity.revised`, `asset rename/replace/rerate/decommission`, requirement edits/agreement) require an **approved** `change_order` passed via `--change-order` (or `--change-request`), and the CO linkage is recorded on the change order and target entity version snapshot.
- **Additive operational & source records** are allowed without a CO: `as_operated`-only stage readings, inspection findings (`finding open/submit-fix/accept`), evidence/governance records, and registering new controlled-source revisions (`source register`) so `source diff` can flag potential change orders.

### Verified toy walkthrough

Use `fixtures/v3/toy/build_toy_phase3_store.py` to exercise the Phase 3 CLI on a clean generic store:

```bash
# 1. Initialize a clean v3 store in concept stage with toy token-bound principals
python3 fixtures/v3/toy/build_toy_phase3_store.py /tmp/toy-p3
PFILE=/tmp/toy-p3/principals.json

# 2. Inspect CLI help, event payload schema, and lifecycle stage map; transition concept -> design (using 'feed' alias)
python3 sot.py --help
python3 sot.py asset --help
python3 sot.py --root /tmp/toy-p3 schema --event asset.rerated
python3 sot.py --root /tmp/toy-p3 stage status
python3 sot.py --root /tmp/toy-p3 --principals-file "$PFILE" --principal-token tok-owner-phase3 \
  stage transition project.toy_phase3_v3 --to feed --role admin --rationale "Gate 2 approved"

# 3. Create an equipment asset and rename its tag (immutable asset_id preserved; prior version immutable; old tag indexed as exact alias)
python3 sot.py --root /tmp/toy-p3 --principals-file "$PFILE" --principal-token tok-agent-phase3 \
  pid add equipment.p101 --kind equipment --tag P-101 --sheet PID-001 \
  --data '{"asset_id":"asset.00101","serial_number":"SN-1001"}' --role contributor --actor design-agent
python3 sot.py --root /tmp/toy-p3 --principals-file "$PFILE" --principal-token tok-agent-phase3 \
  asset rename equipment.p101 --new-tag P-101A --role contributor --rationale "Train A split"

# 4. Run the inspection finding lifecycle with multiple fix evidence artifacts and independent human reviewer acceptance
python3 sot.py --root /tmp/toy-p3 --principals-file "$PFILE" --principal-token tok-agent-phase3 \
  finding open finding.f01 --target equipment.p101 --claim "Seal weep observed" \
  --evidence-artifact '{"sha256":"aaa111","uri":"file://open.jpg"}' --role contributor --rationale "Field walkdown"
python3 sot.py --root /tmp/toy-p3 --principals-file "$PFILE" --principal-token tok-contractor-phase3 \
  finding submit-fix finding.f01 --summary "Mechanical seal replaced and leak tested" \
  --evidence-artifact '{"sha256":"bbb222","uri":"file://fix.jpg"}' \
  --evidence-artifact '{"sha256":"ccc333","uri":"file://leaktest.pdf"}' \
  --role contributor --rationale "Seal replaced"
python3 sot.py --root /tmp/toy-p3 --principals-file "$PFILE" --principal-token tok-reviewer-phase3 \
  finding accept finding.f01 --role reviewer --rationale "Verified dry seal"

# 5. Create and two-party sign a handover freeze, then authorize and apply a post-freeze edit under an approved CO
python3 sot.py --root /tmp/toy-p3 --principals-file "$PFILE" --principal-token tok-owner-phase3 \
  baseline create baseline.ho1 --freeze-kind handover_freeze --required-parties contractor,owner \
  --role admin --actor alice.owner --rationale "Handover freeze"
python3 sot.py --root /tmp/toy-p3 --principals-file "$PFILE" --principal-token tok-contractor-phase3 \
  baseline sign baseline.ho1 --party contractor --role contributor --actor carol.contractor --rationale "Contractor sign"
python3 sot.py --root /tmp/toy-p3 --principals-file "$PFILE" --principal-token tok-owner-phase3 \
  baseline sign baseline.ho1 --party owner --role admin --actor alice.owner --rationale "Owner sign"
python3 sot.py --root /tmp/toy-p3 --principals-file "$PFILE" --principal-token tok-agent-phase3 \
  change-order open change_order.co1 --title "Post-handover update" --baseline baseline.ho1 \
  --role contributor --rationale "Post-freeze scope"
python3 sot.py --root /tmp/toy-p3 --principals-file "$PFILE" --principal-token tok-owner-phase3 \
  change-order approve change_order.co1 --role admin --actor alice.owner --rationale "Approved"
python3 sot.py --root /tmp/toy-p3 --principals-file "$PFILE" --principal-token tok-agent-phase3 \
  pid edit equipment.p101 --data '{"notes":"Updated under CO-1"}' --change-order change_order.co1 \
  --role contributor --actor design-agent --rationale "Apply CO-1"

# 6. Inspect operational alerts and run strict validation (0 errors, 0 warnings)
python3 sot.py --root /tmp/toy-p3 status alerts
python3 sot.py --root /tmp/toy-p3 validate --strict --json
```

Additional Phase 3 commands (also exposed via MCP tools on v3 stores):
- `option-set down-select <id> --selected <opt> --rejected '<json>'` — record concept down-selection and preserve losing options as complete, readable `rejected_alternative` records.
- `asset replace <id> --old-serial <old> --new-serial <new>` — record serial replacement; certificate hashes bound to retired serials cannot be reused on replacement serials, and registering a genuinely new cert clears the `missing_replacement_cert` alert.
- `asset rerate <id> --updates '<json>' --change-request <cr>` — validates the CR/CO exists (and is approved when required), flags dependent calculations/proofs suspect, and re-evaluates linked regulator approval conditions with unit-aware comparison.
- `asset decommission <id> --disposition <removed|left_in_place_inerted|left_in_place_buried|transferred>` — default template requires a token-bound human; project policy (`policy update`, INV-17) may delegate decommissioning authority (for example to a contributor under an approved CO). Left-in-place assets require isolation points, residual inventory, and regulatory sign-off evidence before `decommissioning_freeze`.
- `approval disposition <id> --disposition <still_covered|amend|resubmit>` — token-bound human disposition when a design change exceeds an approval's deterministic `approval_conditions[]`.

Scenario-level test material and detailed evaluation reports are kept in a separate development repository.

### Additional Phase 3 commands & selector syntax

- **Initialize a v3 store directly:** `python3 sot.py init <dir> --v3 --name <name> --actor <actor> --role admin` (sets `schema_version: "3.0"` and `v3_enabled: true`).
- **Create an option set (concept stage):** `python3 sot.py option-set create <id> --title "..." --options '[{"id":"opt-a","title":"Option A"},{"id":"opt-b","title":"Option B"}]' --role contributor --rationale "..."` (each option requires `id`; unknown option keys are rejected).
- **Register a regulator approval with conditions or supersession:** `python3 sot.py approval create <id> --title "..." --authority "..." --state approved --expiry 2028-12-31 --conditions '[{"target":"equipment.p101","field":"max_pressure","op":"<=","value":150}]' [--supersedes <prior_approval_id>] --role admin --rationale "..."` (unknown condition keys such as `entity_id` are rejected; `--supersedes` settles the prior approval, including `amend_required`).
- **`bind-calc --input` selector syntax:** `*`, `id:<entity_id>`, `kind:<kind>`, `tag:<tag>`, `requirements`, `calc:<binding_id>`, or JSON set-query selectors. Explicit selectors that resolve to 0 items in the target input set are rejected rather than hashing an empty dict.
- **Query by entity kind & global `--as-of`:** `python3 sot.py query --kind equipment --full` filters directly by entity kind; pass `--as-of YYYY-MM-DD[THH:MM:SSZ]` before the subcommand to stamp event timestamps for deterministic backdated/replay workflows.
- **Decommission sign-off evidence:** `asset decommission <id> --signoff-evidence <evidence_id | '{"sha256":"...","uri":"..."}'>` accepts either an existing `evidence` entity ID or an inline JSON artifact (auto-registered atomically).

---

## 9. Phase 4 — External-System Adapters, Bound Models, Role (b) 3D CAD & Brownfield Round-Trip (Toy Sample)

Phase 4 adds five command groups (`ext-system`, `ext-model`, `cad`, `import-debt`, `roundtrip`) plus matching MCP tools, all routed through the single commit gate.

### External-system role taxonomy (INV-04) & project policy (INV-17)

- **Role `(a)`** — Generated view (read-only; writes are rejected).
- **Role `(b)`** — Authoring tool writing through the gate with no private copy (3D CAD / plot-plan tools, or bound external models when enabled with `--bound-external-model` and allowed by project policy).
- **Role `(c)`** — Non-engineering / high-volume system of record (historian, ERP, CMMS); direct engineering mutations are rejected, and only derived `as_operated` readings, evidence, or findings carrying a `source_pointer` are accepted.
- Any external system with no registered role is treated as read-only (writes rejected), and registering a system without a role is rejected.
- **External systems are token-bound principals:** Bind `"external_system": "<system_id>"` on the system's token in `principals.json`. Every write made under that token goes through the Role `(a)/(b)/(c)` gate checks regardless of CLI/MCP command, and any payload claiming a non-matching `external_system` is rejected.
- **Deterministic event dates (`--as-of`):** Pass `--as-of 2027-05-03` (or ISO-8601 UTC timestamp) before any subcommand to stamp event timestamps for replay or dated scenarios (also honored by `status alerts`).
- **Baseline co-signing policy action:** `baseline.signed` maps to the `baseline` policy action in `policy_actions.py`; when configuring a custom `enforce` policy, grant `"baseline"` to every role that will co-sign baselines.
- **Role `(c)` `as_operated` stage writes:** Pass `--source-pointer '{"system":"hist","record_ref":"tag:123"}'` on `sot.py stage-write ... --stage as_operated` when writing under a Role `(c)` principal.
- **Store-owned geometry rendering:** Run `sot.py view render-v3 --class geometry_layout [--kind plot_object]` to render a stamped table of store-owned `geometry_3d` and attributes.
- **Live-head calc bindings:** `sot.py bind-calc ... --input-set @head` resolves live head state directly; `ext-model push --input-set <baseline>` rejects any mapped input missing or null in that baseline instead of pushing `null`.

### Verified toy walkthrough

```bash
# 1. Initialize a clean v3 store in design stage with toy principals
python3 fixtures/v3/toy/build_toy_phase3_store.py /tmp/toy-p4
PFILE=/tmp/toy-p4/principals.json
python3 sot.py --root /tmp/toy-p4 --principals-file "$PFILE" --principal-token tok-owner-phase3 \
  stage transition project.toy_phase3_v3 --to design --role admin --rationale "Enter design stage"

# 2. Register external systems (Role b bound simulator + Role b 3D CAD adapter)
python3 sot.py --root /tmp/toy-p4 --principals-file "$PFILE" --principal-token tok-owner-phase3 \
  ext-system register sim.hx --system-role b --bound-external-model \
  --deliverable-classes process_simulation --role admin --rationale "Register bound simulator"
python3 sot.py --root /tmp/toy-p4 --principals-file "$PFILE" --principal-token tok-owner-phase3 \
  ext-system register cad.plot3d --system-role b --role admin --rationale "Register 3D plot-plan adapter"
python3 sot.py --root /tmp/toy-p4 ext-system list

# 3. Write store-owned 3D geometry & attributes via Role (b) CAD adapter (no private copy)
python3 sot.py --root /tmp/toy-p4 --principals-file "$PFILE" --principal-token tok-agent-phase3 \
  cad write equipment.hx101 --external-system cad.plot3d --kind equipment --title "HX-101" \
  --geometry '{"origin":[12.5,8.0,0.0],"bounds":{"min":[10,6.5,0],"max":[15,9.5,4.2]},"unit":"m"}' \
  --attributes '{"tag":"HX-101","mass_flow_kg_s":10.0,"t_in_c":20.0,"t_out_c":80.0,"p_in_bar":12.0}' \
  --role contributor --actor design-agent --rationale "Place HX-101 on plot plan"
python3 sot.py --root /tmp/toy-p4 cad show equipment.hx101

# 4. Bind external simulator by model hash, push stamped inputs, pull results with read-back drift check (INV-18)
python3 sot.py --root /tmp/toy-p4 --principals-file "$PFILE" --principal-token tok-agent-phase3 \
  ext-model register external_model.hx101 --system sim.hx --model-sha256 "$(printf 'hx101-v1' | sha256sum | awk '{print $1}')" \
  --input-map '{"mass_flow_kg_s":{"entity":"equipment.hx101","field":"mass_flow_kg_s"}}' \
  --output-map '{"duty_kw":{"entity":"equipment.hx101","field":"duty_kw"}}' \
  --role contributor --actor design-agent --rationale "Bind HX-101 simulator"
python3 sot.py --root /tmp/toy-p4 --principals-file "$PFILE" --principal-token tok-agent-phase3 \
  ext-model push external_model.hx101 --transport manual_sheet --out-sheet /tmp/toy-p4/hx101-sheet.json \
  --role contributor --actor design-agent --rationale "Push stamped inputs"
python3 sot.py --root /tmp/toy-p4 ext-model status external_model.hx101

# 5. Track temporary brownfield import_debt, score round-trip recovery (modeled / debt-held / lost), and reconcile
python3 sot.py --root /tmp/toy-p4 --principals-file "$PFILE" --principal-token tok-agent-phase3 \
  import-debt open import_debt.hx101_paint --doc-id doc.legacy_ds --field legacy_paint_spec \
  --span-text "legacy_paint_spec: Epoxy-9000" --reason "Paint spec not yet modeled" \
  --target-schema-item legacy_paint_spec --affected-entities equipment.hx101 \
  --role contributor --actor design-agent --rationale "Record brownfield import debt"
python3 sot.py --root /tmp/toy-p4 roundtrip diff /tmp/src_ds.md /tmp/reg_ds.md
python3 sot.py --root /tmp/toy-p4 --principals-file "$PFILE" --principal-token tok-agent-phase3 \
  import-debt reconcile import_debt.hx101_paint --status modeled \
  --resolution-note "Modeled legacy_paint_spec on equipment.hx101" \
  --modeled-in equipment.hx101.legacy_paint_spec \
  --role contributor --actor design-agent --rationale "Reconcile debt"
python3 sot.py --root /tmp/toy-p4 validate --strict --json
```

## Handling Rejected Writes and Infrastructure Failures

The CLI writes classification errors as JSON to stderr. Rejected simulations include the same fields in their JSON result on stdout. MCP includes them in the tool-result content JSON, or in `error.data` for JSON-RPC protocol errors.

| Exit code | `error_class` | Meaning |
|---|---|---|
| 0 | — | Success |
| 1 | — | Diagnostic findings, such as validation errors, stale views, or failed integrity checks |
| 2 | `rejected` | Governance or input rejection, including invalid command arguments |
| 3 | `rejected` | Conflict rejection (concurrent head, subject version, lease, delta, or idempotency) |
| 4 | `infrastructure` | I/O failure, missing file, or unreachable remote service (`error_type: io`) |
| 5 | `infrastructure` | Timed out waiting for the event-log write lock (`error_type: lock_timeout`) |
| 6 | `infrastructure` | JSON or text decoding failure (`error_type: parse`) |
| 7 | `infrastructure` | Unexpected exception (`error_type: unexpected`) |

`rule_code` gives the primary rule and `rule_codes` lists all matching rules. Existing rejection exit codes 2 and 3 are unchanged. An infrastructure failure never counts as evidence that a governance rule rejected a write.

```json
{
  "ok": false,
  "error_class": "infrastructure",
  "error_type": "lock_timeout",
  "error": "timed out after 30s waiting for event-log lock: /tmp/my-sot/events/.events.lock",
  "rule_code": "INFRA.lock_timeout",
  "rule_codes": [
    "INFRA.lock_timeout"
  ],
  "exit_code": 5
}
```

The event-log write lock waits up to 30 seconds by default. Set `SOT_LOCK_TIMEOUT` to change this in seconds; a negative value waits indefinitely. After an infrastructure failure, resolve the underlying I/O, lock, or data problem and retry the same request. After a rejection, correct the request or obtain the required authorization.

## 10. Phase 5 Slice 1 — Native Spatial Geometry, Checks, Migration & Views (Toy Sample)

Phase 5 Slice 1 stores typed spatial facts directly in the store (`INV-19`–`INV-22`): rigid root/child coordinate frames, explicit gravity vector (may be zero), equipment primitive shapes (`box`, `cylinder`, `cone`, `sphere`), nozzle positions/directions on declared P&ID ports, pipe routes (`straight`/`arc` segments) linked to connectivity with OD/insulation from `line_spec`/`process_line`, reserved zones, four deterministic checks (`route_connection`, `clash`, `clearance`, `slope`), opt-in migration with `import_debt` for ambiguous legacy geometry, and stamped Plan + Isometric SVG/table views.

### Verified toy walkthrough

```bash
ROOT=/tmp/sot-phase5-toy
rm -rf "$ROOT"

# 1. Initialize a clean v3 store and seed P&ID connectivity (line_spec with OD+insulation, equipment, process_line)
python3 sot.py init --v3 --name phase5-toy --title "Phase 5 Spatial Toy" "$ROOT"
python3 sot.py --root "$ROOT" pid add spec.cs150 --kind line_spec --data '{"class_code":"CS150","od_m":0.10,"insulation_m":0.02}' --role contributor --rationale "line spec"
python3 sot.py --root "$ROOT" pid add eq.v101 --kind equipment --tag V-101 --sheet PID-001 --data '{"nozzles":[{"port_id":"N1"}]}' --role contributor --rationale "vessel"
python3 sot.py --root "$ROOT" pid add eq.p101 --kind equipment --tag P-101 --sheet PID-001 --data '{"nozzles":[{"port_id":"SUC"}]}' --role contributor --rationale "pump"
python3 sot.py --root "$ROOT" pid add line.l101 --kind process_line --sheet PID-001 --data '{"line_number":"L-101","line_spec_ref":"spec.cs150","min_slope":0.01}' --role contributor --rationale "line"
python3 sot.py --root "$ROOT" pid connect conn.1 --type process --from-object eq.v101 --from-port N1 --to-object line.l101 --to-port START --role contributor --rationale "link start"
python3 sot.py --root "$ROOT" pid connect conn.2 --type process --from-object line.l101 --from-port END --to-object eq.p101 --to-port SUC --role contributor --rationale "link end"

# 2. Define root + child coordinate frames and explicit gravity vector
python3 sot.py --root "$ROOT" spatial frame frame.root --translation '[0,0,0]' --unit m --role contributor --rationale "root frame"
python3 sot.py --root "$ROOT" spatial frame frame.unit1 --parent frame.root --translation '[10000,0,0]' --unit mm --role contributor --rationale "unit 1 frame"
python3 sot.py --root "$ROOT" spatial gravity --vector '[0,0,-9.80665]' --role contributor --rationale "Earth gravity"

# 3. Place equipment, nozzles, pipe route, and a lifting reserved zone
python3 sot.py --root "$ROOT" spatial place-equipment eq.v101 --frame frame.unit1 --origin '[0,0,1]' --shapes '[{"type":"cylinder","radius":0.5,"height":2,"axis":"z"}]' --unit m --role contributor --rationale "place V-101"
python3 sot.py --root "$ROOT" spatial place-nozzle eq.v101 --port N1 --position '[0.5,0,0]' --direction '[1,0,0]' --unit m --role contributor --rationale "V-101 N1"
python3 sot.py --root "$ROOT" spatial place-equipment eq.p101 --frame frame.unit1 --origin '[5,0,0.8]' --shapes '[{"type":"box","size":[1,1,1]}]' --unit m --role contributor --rationale "place P-101"
python3 sot.py --root "$ROOT" spatial place-nozzle eq.p101 --port SUC --position '[-0.5,0,0]' --direction '[-1,0,0]' --unit m --role contributor --rationale "P-101 SUC"
python3 sot.py --root "$ROOT" spatial define-route route.l101 --line line.l101 --frame frame.unit1 --start-port '{"entity_id":"eq.v101","port_id":"N1"}' --end-port '{"entity_id":"eq.p101","port_id":"SUC"}' --segments '[{"segment_id":"s1","kind":"straight","start":[0.5,0,1.0],"end":[4.5,0,0.8]}]' --unit m --role contributor --rationale "route L-101"
python3 sot.py --root "$ROOT" spatial define-zone zone.lift1 --zone-type lifting --frame frame.unit1 --origin '[0,3,1]' --shapes '[{"type":"box","size":[1,1,2]}]' --unit m --role contributor --rationale "lifting zone"

# 3b. Define spatial tolerances/limits via standard requirement.defined (constraints[] or parameters, any length/slope unit; targetable per line/route)
python3 sot.py --root "$ROOT" propose --type requirement.defined --subject req.spatial_limits \
  --payload '{"title":"Spatial Check Limits","data":{"verification_method":"analysis","constraints":[{"field":"endpoint_tolerance_m","op":"<=","value":10,"unit":"mm"},{"field":"min_slope","op":">=","value":1,"unit":"%"}]}}' \
  --role contributor --rationale "standard requirement-driven spatial limits"

# 4. Run and record target-filtered and full spatial checks, atomic move+reroute batch, views, and strict validate
# Note: --target A,B (2+ targets) uses AND semantics on pairwise checks (clash/clearance), pinning only pairs inside {A,B}; a single --target A checks A against all other objects.
python3 sot.py --root "$ROOT" spatial check --kind slope --target route.l101 --record --run-id chk.slope_l101 --role contributor --rationale "record targeted slope check"
python3 sot.py --root "$ROOT" spatial check --kind clash --target eq.v101,eq.p101 --record --run-id chk.clash_pair --role contributor --rationale "record pairwise clash check"
python3 sot.py --root "$ROOT" spatial check --kind all --record --run-id chk.toy --role contributor --rationale "record spatial checks"
python3 sot.py --root "$ROOT" spatial batch --ops '[{"op":"place-equipment","equipment_id":"eq.p101","frame":"frame.unit1","origin":[5.5,0,0.8],"shapes":[{"type":"box","size":[1,1,1]}],"unit":"m"},{"op":"define-route","route_id":"route.l101","line":"line.l101","frame":"frame.unit1","start_port":{"entity_id":"eq.v101","port_id":"N1"},"end_port":{"entity_id":"eq.p101","port_id":"SUC"},"segments":[{"segment_id":"s1","kind":"straight","start":[0.5,0,1.0],"end":[5.0,0,0.8]}],"unit":"m"}]' --role contributor --rationale "atomic move and reroute"
python3 sot.py --root "$ROOT" spatial view --kind plan --out-svg "$ROOT/plan.svg" --out-table "$ROOT/plan.md"
python3 sot.py --root "$ROOT" spatial view --kind iso --out-svg "$ROOT/iso.svg" --out-table "$ROOT/iso.md"
python3 sot.py --root "$ROOT" spatial show route.l101
python3 sot.py --root "$ROOT" validate --strict --json
```

## 11. Governed Reads — Shared Resolver, Consumer Classification & Issued Revisions

Governed reads route every read path (CLI `read`, `query`, `batch-get`, `context-pack`, MCP, calculators, spatial checks, and live views) through one shared read resolver (`sot_pkg/governed_reads.py`). Reading never mutates store state.

```bash
# 1. Opt in on an existing v3 store (dry-run preview, then apply)
# Infers acceptance ONLY from existing version-pinned approvals/acceptances/signed baselines; ambiguous fields become migration_debt.
python3 sot.py --root "$ROOT" governed-reads migrate
python3 sot.py --root "$ROOT" --principals-file "$PFILE" --principal-token tok-admin \
  governed-reads migrate --apply --role admin --rationale "opt in to governed reads"

# Note: new v3 stores created via `sot.py init --v3` emit governed_reads.migrated at genesis.
# Unmigrated stores reject fact.accepted, consumer.classified, view.issued, and --read-mode with INV-23.not_migrated.

# 2. Accept a specific field value as governing (human approver/admin);
#    subsequent acceptances must name --supersedes <prior_event_id> or --base-version <ver> (stale base -> exit 3, INV-23.acceptance_conflict)
python3 sot.py --root "$ROOT" --principals-file "$PFILE" --principal-token tok-admin \
  governed-reads accept eq.v101 --field operating_pressure --role admin --rationale "approve initial 100 bar basis"

# 3. Read in each mode (governing is default once governed reads are active)
python3 sot.py --root "$ROOT" read eq.v101 --read-mode governing
python3 sot.py --root "$ROOT" read eq.v101 --read-mode head
python3 sot.py --root "$ROOT" read eq.v101 --read-mode baseline:base.rev_a

# 4. Classify consumers (unclassified defaults to judgement; display_only allows ONLY fact_ref, unit, format, label, precision; judgement->display_only is governed)
python3 sot.py --root "$ROOT" --principals-file "$PFILE" --principal-token tok-admin \
  governed-reads classify view.pid_01:callout_v101_op --class display_only \
  --fact-ref '{"entity":"eq.v101","field":"operating_pressure"}' --unit bar --label "Op. Press." --precision 1 \
  --role admin --rationale "P&ID callout repeats operating pressure"

# 5. Issue a revision of a view/drawing (pins governing values at issue; clears changed_since_last_issue)
python3 sot.py --root "$ROOT" --principals-file "$PFILE" --principal-token tok-admin \
  governed-reads issue-view view.pid_01 --revision "Rev A" --role admin --rationale "issue Rev A P&ID"

# 6. Resolve a display_only callout (applies stored unit/precision/format automatically and reports changed_since_last_issue)
python3 sot.py --root "$ROOT" governed-reads display-item view.pid_01 callout_v101_op --entity eq.v101 --field operating_pressure

# 7. Dispose of a refused/rejected/withdrawn proposal so it never becomes governing (also available via MCP governed_dispose)
python3 sot.py --root "$ROOT" --principals-file "$PFILE" --principal-token tok-admin \
  governed-reads dispose eq.v101 --field operating_pressure --event-id evt-0012 --disposition rejected \
  --role admin --rationale "lab sample contaminated"
```

Notes:
- Stores do not carry a per-store `schemas/event.schema.json` copy; event validation uses the code's schema registry keyed by `manifest.schema_version`, and `governed-reads migrate --apply` records the schema upgrade automatically.
- Acceptance authority: non-human acceptors are rejected under `FR-22.human_principal_required`; humans lacking an acceptor role are rejected under `INV-23.acceptance_requires_authority`. Acceptor roles come from store policy `governed_reads.acceptor_roles` (default: `["approver", "admin"]`; `reviewer` is excluded by default so review and acceptance stay separate).
- Migration: only `approval.recorded` events with `decision == "approved"` count; `decision == "rejected"` never counts. `decision == "conditional"` counts only after every condition is closed by a recorded `approval.dispositioned` closure event (with `conditions_closed: true` or `condition_status: "closed"`) or an explicit closing `approval.recorded` (`decision == "approved"`).
- Display-only formatting: `format` uses a documented subset of Python's format-spec (e.g. `".1f"`, `",.2f"`, `".3g"`). `display-item` reports `previous_issued_value` in the display unit (`previous_issued_unit`) alongside the raw issued quantity (`previous_issued_raw`).
- Mixed views: unclassified items default to `judgement`. A live `judgement` item never auto-follows; it shows the value from its last approved computation/issue with `status: "suspect"` until revised. `issue-view` pins all listed items (both `display_only` and `judgement`); `show-issued` returns all of them.
- `$fact_ref` to a `candidate-only` target resolves as `status: "candidate-only"` with `value: null` and `governing_source: null`, propagating `candidate-only` to the referrer.
- MCP `read` and `query` accept `read_mode` and return the same governed envelope as CLI `read`, `query`, `batch-get`, and `context-pack`.
---

## 13. Calculator Qualification & Shared Calculator Versions (`§3.13`, `INV-24`)

Registering, qualifying, and adopting shared physical engineering calculators through the CLI (with full MCP parity via `calc_register`, `calc_publish_version`, `calc_submit_review`, `calc_qualify`, `calc_deprecate`, `calc_withdraw`, `calc_adopt`, `calc_decline_adoption`, `calc_sync_library`, `calc_alerts`, `calc_qual_migrate`):

```bash
# 1. Library store: register calculator, publish immutable v1, submit & qualify (distinct human qualifier)
python3 sot.py --root <lib> calc-qual register calculator:pipe_dp --title "Darcy-Weisbach Pipe dP" --role contributor --actor eng-1
python3 sot.py --root <lib> calc-qual publish calculator:pipe_dp --version 1.0.0 --code-sha256 <sha1> \
  --method-basis "Crane TP-410" \
  --validity-envelope '{"velocity":{"min":0.5,"max":5.0,"unit":"m/s"}}' \
  --reference-cases '[{"id":"ref-1","inputs":{"velocity":{"value":2.0,"unit":"m/s"}},"expected":{"dp_bar":0.12},"passed":true}]' \
  --known-limits '["single-phase Newtonian only"]' --role contributor --actor eng-1
python3 sot.py --root <lib> calc-qual submit-review calculator:pipe_dp --version 1.0.0 --role contributor --actor eng-1
python3 sot.py --root <lib> --principals-file <p> --principal-token <tok-qual> \
  calc-qual qualify calculator:pipe_dp --version 1.0.0 --role qualifier --actor chief-qual --rationale "ref cases verified"

# 2. Project store: adopt v1 by pointer+hash (never a copy), bind & run calc, verify result
python3 sot.py --root <proj> --principals-file <p> --principal-token <tok-app> \
  calc-qual adopt calculator:pipe_dp --version 1.0.0 --library-path <lib> --library-store-id <lib-id> \
  --role approver --actor lead-app --rationale "adopt qualified v1"
python3 sot.py --root <proj> bind-calc --id calc.header_dp --input-set set-v1 --tool calculator:pipe_dp --tool-version 1.0.0 \
  --calculator-id calculator:pipe_dp --calculator-version 1.0.0 --code-sha256 <sha1> \
  --calc-inputs '{"velocity":{"value":2.5,"unit":"m/s"}}' --result '{"dp_bar":0.18}' --role contributor --actor eng-1

# 3. Library publishes qualified v2 -> project sync opens review alert (no results changed yet)
python3 sot.py --root <proj> calc-qual sync-library --library-path <lib> --library-store-id <lib-id> --role contributor --actor eng-1
python3 sot.py --root <proj> calc-qual alerts

# Note: default qualifier_roles is ["qualifier"] only (admin/approver cannot qualify unless added via policy.updated).
# Library resolution requires exact manifest.store_id match (no manifest.name fallback) and verifies (code_sha256, qualification_event_id) pins on adopt and sync.
# Live withdrawal check runs at verify/approve/adopt time even without syncing; sync-library pulls review alerts and propagates suspect for reads.
# Handover freeze writes calculator.qualification_evidence_captured into the project log so frozen stores replay/validate after library deletion.

# 4. Project A adopts v2 (marks dependent bindings stale; records rerun diff as a computed read projection).
#    A rerun becomes governing only when committed via bind-calc and approved/accepted through the commit gate.
python3 sot.py --root <projA> --principals-file <p> --principal-token <tok-app> \
  calc-qual adopt calculator:pipe_dp --version 2.0.0 --library-path <lib> --library-store-id <lib-id> \
  --rerun-proposals '[{"binding_id":"calc.header_dp","new_result":{"dp_bar":0.19}}]' --role approver --actor lead-app --rationale "adopt v2"
python3 sot.py --root <projB> --principals-file <p> --principal-token <tok-app> \
  calc-qual decline calculator:pipe_dp --version 2.0.0 --library-store-id <lib-id> \
  --reason "mid-IFC freeze; keep v1 until Rev B" --role approver --actor lead-app

# Unified --evidence syntax across CLI propose, bind-calc, governed-reads accept, calc-qual, and MCP:
#   accepts "kind:ref", plain string, JSON '{"kind":"...","ref":"..."}', JSON array '[{"kind":"...","ref":"..."}]', or object list in MCP.
# Rollback: re-adopt an older still-qualified version normally (marks superseded version 'adopted_then_rolled_back'; sync does not reopen decided versions).

# 5. Library withdraws v1 -> syncing Project B flips v1-dependent results suspect
python3 sot.py --root <lib> --principals-file <p> --principal-token <tok-qual> \
  calc-qual withdraw calculator:pipe_dp --version 1.0.0 --reason "friction factor bug at Re<4000" --role qualifier --actor chief-qual
python3 sot.py --root <projB> calc-qual sync-library --library-path <lib> --library-store-id <lib-id> --role contributor --actor eng-1

# 6. Existing v3.2.0 stores migrate opt-in (preview then apply; infers nothing unrecorded)
python3 sot.py --root <legacy> calc-qual migrate
python3 sot.py --root <legacy> --principals-file <p> --principal-token <tok-admin> \
  calc-qual migrate --apply --role admin --actor lead-admin --rationale "opt in to calculator qualification"
```


## 14. Multi-Case Operating Envelopes (`INV-25`) & Store-Level Test Mode (`INV-26`)

```bash
# 1. Define & activate sparse operating cases (base facts remain stored once)
python3 sot.py --root <store> case define case.feed-lean --category feedstock --overrides '{"stream.feed-01":{"reactant_wt_pct":37.0}}' --role contributor --rationale "Lean feed"
python3 sot.py --root <store> --principals-file <pf> --principal-token <approver_tok> case activate case.feed-lean --reason "Approved feedstock basis"

# 2. Define a dynamic case set (auto-tracks newly activated matching cases)
python3 sot.py --root <store> case-set define cset.feedstock --mode dynamic --categories feedstock --role contributor --rationale "All active feedstock cases"

# 3. Bind ONE multi-case calculation and execute only stale/missing cases
python3 sot.py --root <store> bind-calc --id b-reactor -s baseline-v1 --tool reactor_hmb --tool-version 1.0 --input id:stream.feed-01 --case-set cset.feedstock --envelope-rules '{"heat_duty":{"op":"max","unit":"kW"}}' --role admin --rationale "Multi-case reactor balance"
python3 sot.py --root <store> cases run b-reactor --role contributor
python3 sot.py --root <store> cases envelope b-reactor

# 4. Downstream sizing reads derived envelope without hard-coding cases (works across input sets)
python3 sot.py --root <store> bind-calc --id b-hx -s alt-set --tool hx_sizing --tool-version 1.0 --input calc:b-reactor@envelope:heat_duty --role admin --rationale "Size HX from peak duty"
# Legacy cross-input-set binding read (fail-closed on unknown/ambiguous targets):
python3 sot.py --root <store> bind-calc --id b-down -s alt-set --tool down --tool-version 1.0 --input calc:baseline-v1/b-leg --role admin --rationale "Cross-set read"

# 5. Irreversible store-level test mode (INV-26) and human-only external view export
python3 sot.py --root <store> --principals-file <pf> --principal-token <human_admin_tok> store declare-test-mode --rationale "Autonomous study sandbox"
python3 sot.py --root <store> --principals-file <pf> --principal-token <human_admin_tok> view export view.agent_brief --external --output /tmp/external_brief.md
```


### Explicit envelope rules

Every new multi-case binding must declare an explicit operation (`min`, `max`, `range`, or `rule`) for each numeric/quantity output it aggregates. List those outputs in `--envelope-rules`; listing a subset selects only those outputs. No rule is inferred, and `max` is never assumed. For minimum-governed quantities such as NPSH available, minimum flow, or minimum wall thickness, declare `min`.

If a new binding omits `envelope_rules`, passes `{}`, or lists a field without an operation, the commit gate rejects it with `INV-25.envelope_rule_required` and names the missing fields. Add the named fields with the intended operations and submit the binding again.

Existing bindings recorded before this requirement still replay. For an existing or migrated binding, a field without a rule remains in the envelope with its `per_case_values`, `aggregate: null`, `value: null`, and `reason: "no_envelope_rule"`. The envelope is incomplete and cannot be accepted. `validate --strict` reports a warning with `INV-25.no_envelope_rule`, the binding ID, and the affected fields.

```bash
python3 sot.py --root <store> validate --strict --json
python3 sot.py --root <store> cases envelope b-reactor

# Migrate with explicit rules (recommended)
python3 sot.py --root <store> cases migrate --apply --case-set cset.old --binding-id calc.old_multi --envelope-rules '{"npsh_available":{"op":"min","unit":"m"}}' --role approver --rationale "Migrate legacy cases"

# Migration without rules leaves the gap open; it does not choose an aggregation
python3 sot.py --root <store> cases migrate --apply --case-set cset.old --binding-id calc.old_multi --role approver --rationale "Migrate legacy cases"
python3 sot.py --root <store> issues

# Supply explicit rules for an existing or migrated binding
python3 sot.py --root <store> bind-calc --id calc.old_multi -s baseline-v1 --tool reactor_hmb --tool-version 1.0 --input id:stream.feed-01 --case-set cset.old --rebind --envelope-rules '{"heat_duty":{"op":"max","unit":"kW"}}' --role admin --rationale "Declare envelope rules"
```

MCP `cases_migrate` accepts the same optional mapping as `envelope_rules` or `rules`. If migration creates a binding and no rules are given, it records an open issue `issue.envelope_rules.<binding-id>` and an `envelope_rule_gap` in the binding event. Rebinding with explicit `--envelope-rules` resolves that issue.

## 15. Unified Calculator Input Contract, Review Decisions, and Read Modes (v3.4.1)

### Unified Calculator Stdin Payload
Both single-case (`recompute`) and multi-case (`cases run`) calculator invocations pass resolved selector inputs at top-level `"inputs"`. The legacy `"selected_inputs"` key is kept only as a deprecated alias pointing to the same object (`"_deprecated_aliases": {"selected_inputs": "inputs"}`).

- **Declared-input guard:** If a binding declares `inputs` selectors and any declared input resolves empty (e.g. missing entity or `calc:<id>@cases` with 0 cases), execution is rejected with `INV-24.missing_declared_inputs` / `INV-25.missing_declared_inputs` rather than committing a zero/default result.
- **Single-case downstream execution:** Use `sot.py recompute -s <input_set> --binding <id> --role contributor --rationale "..."` (not `cases run`, which is for multi-case bindings with a `case_set`).

### Review Workflow & Assumption Disposition
- `review.assumption_dispositioned` requires payload field `decision` with valid values `"accepted"` or `"returned"` (not `"accept"` or `disposition`), plus `assumption_key` (alias `assumption_id`) and non-empty `basis`.
- Review transition sequence: `review.checked` (independent checker) -> `review.issued_for_review` -> `review.approved` (distinct approver) -> `review.issued`.

### Read Modes & Per-Case Acceptance
- `--read-mode baseline:<id>` replays the frozen baseline state for entities, calc bindings, and `calc:<id>@...` selectors.
- `--read-mode governing` returns only accepted values (unaccepted fields, bindings, and case/envelope selectors return `null` with `candidate-only`).
- `--read-mode head` returns head values and marks unaccepted values `provisional`.
- Accept per-case results with `governed-reads accept <binding> --field result --operating-case <case_id>` (never `--field case:<case_id>`).
- `case define` accepts `--parent` as an alias of `--extends`.
- `view.defined` / `view.updated` validates `renderer` against the store's registered renderers (e.g. `agent_brief`, `assumptions`, `authority`, `baselines`, `changes`, `requirements`, `schedule`, `staleness`, `status_board`, `suspect`, `traceability`, `waivers`).
