# agent-SoT v3 Slice 1 Runbook (UC-02, UC-03, UC-05)

This runbook documents the exact commands for operating **agent-SoT v3 Slice 1** (physical engineering Design-Basis Rev A ingestion, Rev A → Rev B clause-level diffing, fact-once governance, provisional propagation, and stamped generated views). It is designed so an independent outside scorer can run the Rev B evaluation pipeline in a single command against the real Rev B PDF.

> **Prerequisites:** Python 3.10–3.13 (standard library only) and `pdftotext` (from `poppler-utils`) on `PATH`.

---

## 1. Rev A Registration & Extraction (UC-02)

### Build the One Earth Energy Rev A store (`OSTI 3022392`)
```bash
python3 fixtures/v3/one-earth/extract_oee_rev_a.py
```
This initializes `fixtures/v3/one-earth/store` with `schema_version: "3.0"` / `v3_enabled: true`, registers `fixtures/v3/one-earth/rev-a/one-earth-pdb-rev-a.pdf` (`document.oee-pdb`, `Rev A`) with its SHA-256 digest and `evidence.oee-pdb.rev-a`, extracts 35 normative requirements with verbatim `clause_pointer` (`section`, `page`, `line_start..end`, `quote`, `quote_sha256`), and opens 4 `clarification_query` items (including `cq.oee.water-content-ppmv-discrepancy` for the `633 ppmv` vs `663 ppmv` discrepancy).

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
python3 sot.py --root fixtures/v3/one-earth/store req coverage document.oee-pdb "Rev A"
```
Lists every section and table, extracted requirement count, clarification query count, and explicitly flags every undispositioned zero-requirement section.

### Human Disposition of Zero-Requirement Sections & Human-Only Agreement
```bash
# Disposition a non-normative zero-requirement section (token-bound human required)
python3 sot.py --root <store> \
  --principals-file <store>/principals.json --principal-token <owner_token> \
  source disposition <doc_id> --rev "Rev A" --section "DISCLAIMER" \
  --disposition non_normative_section --role admin --rationale "Standard DOE disclaimer"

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

## 2. Single-Command Rev A → Rev B Clause Diff Pipeline (UC-03)

To evaluate a real Rev B PDF against an existing Rev A store:

```bash
# Step 1: Register the Rev B PDF on the existing controlled source document
python3 sot.py --root <store> source register document.oee-pdb \
  --file <path/to/one-earth-pdb-rev-b.pdf> \
  --rev "Rev B" \
  --role contributor \
  --rationale "Register client Design Basis Rev B"

# Step 2: Run the clause-by-clause diff (single command; --record commits flags & selective proof suspects)
python3 sot.py --root <store> source diff document.oee-pdb \
  --from "Rev A" --to "Rev B" \
  --record --role contributor
```

Omit `--record` and `--role` for a read-only dry diff report. The JSON output reports:
- `changed_requirements[]` — requirements on substantively/quantitatively modified clauses (`flag: "source_changed"`)
- `cosmetic_edits[]` — non-normative rewording edits (NOT flagged `source_changed`; do NOT flip proofs to `suspect`)
- `deleted_clauses[]` — requirements whose Rev A clause was removed (`action: "propose_requirement_deleted"`, never auto-deleted)
- `uncovered_clauses[]` — newly added normative Rev B clauses (`flag: "uncovered_clause"`)
- `potential_change_orders[]` — scope/threshold changes on a contract-frozen baseline
- `suspect_proofs[]` and `untouched_proofs[]` — selective proof suspect propagation (only proofs bound to changed/deleted clauses flip `suspect`)

### Tombstoning a Deleted Requirement (Never Erased)
```bash
python3 sot.py --root <store> \
  --principals-file <store>/principals.json --principal-token <owner_token> \
  req delete <req_id> --reason "Deleted in Rev B under CR-001" \
  --change-request cr.001 --role admin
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

## 4. Provisional Propagation Status (UC-05 / INV-14)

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
python3 sot.py --root fixtures/v3/one-earth/store validate --strict --json
```
