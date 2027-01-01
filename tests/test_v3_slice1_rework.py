"""Tests for agent-SoT v3 Slice 1 whole-document clause diff rework (toy fixtures only)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sot_pkg.commit_gate import commit_events_locked  # noqa: E402
from sot_pkg.core import SotError, cached_state, set_root  # noqa: E402
from sot_pkg.fact_once import audit_facts  # noqa: E402
from sot_pkg.gov_principals import clear_principal_context, set_principal_context  # noqa: E402
from sot_pkg.req_quality import sha256_text  # noqa: E402
from sot_pkg.source_diff import diff_source_revisions, parse_source_document  # noqa: E402
from sot_pkg.source_diff_units import classify_clause_change  # noqa: E402
from sot_pkg.vv import changed_pins, effective_verification  # noqa: E402


try:  # noqa: E402
    from tests.rejection_helpers import assertRejected, assert_rejected_result
except ModuleNotFoundError as _test_import_error:
    if _test_import_error.name not in ('tests', 'tests.rejection_helpers'):
        raise
    from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def _run_cli(store_dir, *args, principals_file=None, token=None):
    cmd = [sys.executable, str(ROOT / "sot.py"), "--root", str(store_dir)]
    if principals_file:
        cmd += ["--principals-file", str(principals_file)]
    if token:
        cmd += ["--principal-token", token]
    cmd += list(args)
    return subprocess.run(cmd, capture_output=True, text=True)


def _init_v3_store(tmp_path):
    sdir = Path(tmp_path) / "store"
    r = _run_cli(sdir, "init", str(sdir), "--title", "Rework Toy Store", "--actor", "tester", "--role", "admin")
    assert r.returncode == 0, r.stdout + r.stderr
    mpath = sdir / "manifest.json"
    m = json.loads(mpath.read_text(encoding="utf-8"))
    m["schema_version"] = "3.0"
    m["v3_enabled"] = True
    mpath.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
    pfile = sdir / "principals.json"
    pfile.write_text(json.dumps({
        "tok-owner": {"actor": "alice-owner", "role": "admin", "principal_type": "human", "party": "owner"},
        "tok-client": {"actor": "bob-client", "role": "reviewer", "principal_type": "human", "party": "client"},
    }, indent=2) + "\n", encoding="utf-8")
    return sdir, pfile


def _register_text_rev(sdir, doc_id, rev, text, filename):
    fpath = sdir / filename
    fpath.write_text(text, encoding="utf-8")
    r = _run_cli(sdir, "source", "register", doc_id, "--file", str(fpath), "--rev", rev, "--role", "contributor")
    assert r.returncode == 0, r.stdout + r.stderr
    return json.loads(r.stdout), fpath


def _cp_for(fpath, doc_id, rev, sec_substr, quote_substr):
    parsed = parse_source_document(str(fpath))
    for c in parsed["clauses"]:
        if sec_substr.lower() in c["section"].lower() and quote_substr in c["quote"]:
            return {
                "doc_id": doc_id, "revision": rev, "clause_id": c["clause_id"],
                "section": c["section"], "page": c["page"],
                "line_start": c["line_start"], "line_end": c["line_end"],
                "quote": c["quote"], "quote_sha256": c["quote_sha256"],
            }
    raise AssertionError(f"clause not found: {sec_substr!r} / {quote_substr!r}")


class TestV3Slice1WholeDocRework(unittest.TestCase):
    def tearDown(self):
        clear_principal_context()

    def test_clause_registry_segments_whole_source_prose_and_tables_fact_once(self):
        """Item 1: source register segments prose + table rows/cells into fact-once clause records."""
        with tempfile.TemporaryDirectory() as tmp:
            sdir, _ = _init_v3_store(tmp)
            txt = (
                "1. Scope\n"
                "The station shall operate continuously for 350 days/year. Ambient conditions govern sizing.\n"
                "\n"
                "2. Equipment Schedule\n"
                "| Tag | Service | Max Mass |\n"
                "| --- | --- | --- |\n"
                "| C-101 | Main Booster | 500 kg |\n"
                "| V-101 | Suction Drum | 250 kg |\n"
            )
            reg_out, _ = _register_text_rev(sdir, "document.toy-reg", "Rev A", txt, "reg-a.txt")
            self.assertGreaterEqual(reg_out["clause_count"], 5)

            set_root(str(sdir))
            st = cached_state()
            rev_rec = st["entities"]["document.toy-reg"]["data"]["revisions"]["Rev A"]
            clauses = rev_rec["clauses"]
            self.assertEqual(len(clauses), reg_out["clause_count"])
            prose_clauses = [c for c in clauses if c["kind"] == "prose"]
            table_clauses = [c for c in clauses if c["kind"] == "table_row"]
            self.assertGreaterEqual(len(prose_clauses), 2)
            self.assertGreaterEqual(len(table_clauses), 3)
            for c in clauses:
                self.assertTrue(c["clause_id"].startswith("cl."))
                self.assertEqual(c["quote_sha256"], sha256_text(c["quote"]))
            c101 = next(c for c in table_clauses if "C-101" in c["quote"])
            self.assertEqual(c101["cells"], ["C-101", "Main Booster", "500 kg"])
            # Fact-once audit stays clean
            fa = audit_facts(st)
            self.assertEqual(fa["registered_collisions"], [])
            self.assertEqual(fa["broken_refs"], [])

    def test_deleted_uncited_obligation_and_uncovered_change_blocks_baseline(self):
        """Item 2: deletion of uncited obligation surfaces as uncovered_change and blocks requirements_baseline until dispositioned."""
        with tempfile.TemporaryDirectory() as tmp:
            sdir, pfile = _init_v3_store(tmp)
            rev_a = (
                "1. Process Basis\n"
                "The booster compressor shall deliver CO2 at 1500 psig maximum.\n"
                "A nitrogen purge header shall be provided at all compressor seals.\n"
            )
            rev_b = (
                "1. Process Basis\n"
                "The booster compressor shall deliver CO2 at 1500 psig maximum.\n"
                "Acoustic insulation shall limit noise to 85 dBA at 1 meter.\n"
            )
            _, pa = _register_text_rev(sdir, "document.toy-uc", "Rev A", rev_a, "uc-a.txt")
            _register_text_rev(sdir, "document.toy-uc", "Rev B", rev_b, "uc-b.txt")

            # Extract ONLY the first obligation; leave the nitrogen purge obligation uncited
            cp1 = _cp_for(pa, "document.toy-uc", "Rev A", "Process Basis", "1500 psig")
            set_root(str(sdir))
            commit_events_locked([{
                "type": "requirement.defined",
                "subject": "req.toy.pmax",
                "role": "contributor",
                "actor": "extract-agent",
                "rationale": "Extract discharge pressure obligation",
                "status": "Preliminary",
                "evidence": [{"kind": "document", "ref": "document.toy-uc:Rev A"}],
                "payload": {
                    "title": "Max discharge pressure",
                    "data": {
                        "statement": "The booster compressor shall deliver CO2 at 1500 psig maximum.",
                        "verification_method": "analysis",
                        "rationale": "Design basis",
                        "constraints": [{"field": "discharge_pressure", "op": "<=", "value": 1500, "unit": "psig"}],
                        "clause_pointer": cp1,
                    },
                },
            }])
            # Agree req as human
            r_ag = _run_cli(
                sdir, "req", "agree", "req.toy.pmax", "--role", "admin", "--actor", "alice-owner",
                "--rationale", "Agreed", principals_file=pfile, token="tok-owner",
            )
            self.assertEqual(r_ag.returncode, 0, r_ag.stdout + r_ag.stderr)

            # Run source diff --record
            r_diff = _run_cli(
                sdir, "source", "diff", "document.toy-uc", "--from", "Rev A", "--to", "Rev B",
                "--record", "--role", "contributor",
            )
            self.assertEqual(r_diff.returncode, 0, r_diff.stdout + r_diff.stderr)
            rep = json.loads(r_diff.stdout)
            ucs = rep["uncovered_changes"]
            alignments = {u["alignment"] for u in ucs}
            self.assertIn("deleted", alignments)
            self.assertIn("added", alignments)
            del_uc = next(u for u in ucs if u["alignment"] == "deleted")
            self.assertIn("nitrogen purge header", del_uc["rev_a_quote"])

            # Baseline bound to Rev B MUST be blocked while uncovered_changes are open
            set_root(str(sdir))
            set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="alice-owner", role="admin")
            bl_ev = {
                "type": "baseline.created",
                "subject": "baseline.req-b",
                "role": "admin",
                "actor": "alice-owner",
                "rationale": "Freeze Rev B baseline",
                "status": "Preliminary",
                "evidence": [{"kind": "document", "ref": "document.toy-uc:Rev B"}],
                "payload": {
                    "title": "Rev B Baseline",
                    "freeze_kind": "requirements_baseline",
                    "bound_sources": [{"doc_id": "document.toy-uc", "revision": "Rev B"}],
                },
            }
            with assertRejected(self, "INV-13.open_uncovered_change") as ctx:
                commit_events_locked([bl_ev])
            self.assertIn("INV-13.open_uncovered_change", str(ctx.exception))

            # Agent dispositions all uncovered_changes through the gate
            for u in ucs:
                disp = "propose_tombstone" if u["alignment"] == "deleted" else "no_obligation"
                r_dc = _run_cli(
                    sdir, "source", "disposition-change", "document.toy-uc",
                    "--change-id", u["change_id"], "--disposition", disp,
                    "--from-rev", "Rev A", "--to-rev", "Rev B",
                    "--role", "contributor", "--actor", "review-agent",
                    "--rationale", f"Agent dispositioned {u['alignment']} clause",
                )
                self.assertEqual(r_dc.returncode, 0, r_dc.stdout + r_dc.stderr)

            # Also disposition Rev B section coverage so baseline can proceed
            r_sd = _run_cli(
                sdir, "source", "disposition", "document.toy-uc", "--rev", "Rev B",
                "--section", "1 Process Basis", "--disposition", "non_normative_section",
                "--role", "admin", "--actor", "alice-owner", "--rationale", "Reviewed for baseline test",
                principals_file=pfile, token="tok-owner",
            )
            self.assertEqual(r_sd.returncode, 0, r_sd.stdout + r_sd.stderr)

            # Now requirements_baseline succeeds!
            set_root(str(sdir))
            set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="alice-owner", role="admin")
            sealed = commit_events_locked([bl_ev])
            self.assertEqual(len(sealed), 1)

    def test_never_cosmetic_number_words_comparisons_and_unextracted_table_cell(self):
        """Item 3: number words (five-stage -> six-stage), comparison words, and unextracted table cell edits are never cosmetic."""
        sim = lambda a, b: 0.9

        # Number words (including hyphenated compounds)
        cls, det = classify_clause_change(
            "The compressor shall be a five-stage integrally geared machine.",
            "The compressor shall be a six-stage integrally geared machine.",
            sim,
        )
        self.assertEqual(cls, "source_changed")
        self.assertEqual(det["reason"], "number_word_changed")
        self.assertTrue(det["substantive"])

        cls2, det2 = classify_clause_change(
            "A single train shall handle full capacity.",
            "A double train shall handle full capacity.",
            sim,
        )
        self.assertEqual(cls2, "source_changed")
        self.assertEqual(det2["reason"], "number_word_changed")

        # Comparison words
        cls3, det3 = classify_clause_change(
            "Supply pressure shall be at least 60 psig.",
            "Supply pressure shall be at most 60 psig.",
            sim,
        )
        self.assertEqual(cls3, "source_changed")
        self.assertEqual(det3["reason"], "comparison_word_changed")

        # Pure wording change with all guarded tokens identical -> reword
        cls4, det4 = classify_clause_change(
            "This document defines the synthetic process design basis.",
            "This document establishes the synthetic process design basis.",
            sim,
        )
        self.assertEqual(cls4, "cosmetic_edit")
        self.assertEqual(det4["reason"], "reword")
        self.assertFalse(det4["substantive"])

        # End-to-end unextracted table-cell change in a store diff
        with tempfile.TemporaryDirectory() as tmp:
            sdir, _ = _init_v3_store(tmp)
            rev_a = (
                "1. Catalyst Table\n"
                "| Parameter | Value |\n"
                "| --- | --- |\n"
                "| Catalyst Support | Alumina |\n"
                "| Bed Configuration | Five-stage |\n"
            )
            rev_b = (
                "1. Catalyst Table\n"
                "| Parameter | Value |\n"
                "| --- | --- |\n"
                "| Catalyst Support | Silica |\n"
                "| Bed Configuration | Six-stage |\n"
            )
            _register_text_rev(sdir, "document.toy-tbl", "Rev A", rev_a, "tbl-a.txt")
            _register_text_rev(sdir, "document.toy-tbl", "Rev B", rev_b, "tbl-b.txt")
            set_root(str(sdir))
            rep = diff_source_revisions(cached_state(), "document.toy-tbl", "Rev A", "Rev B")
            ucs = rep["uncovered_changes"]
            self.assertEqual(len(ucs), 2)
            for u in ucs:
                self.assertEqual(u["alignment"], "modified")
                self.assertTrue(u["substantive"])
                self.assertNotEqual(u["classification"], "reword")
            reasons = {u["reason"] for u in ucs}
            self.assertIn("table_cell_changed", reasons)
            self.assertIn("number_word_changed", reasons)

    def test_governed_unit_equivalence_mass_and_other_dimensions(self):
        """Item 4: governed quantity table handles mass, mass flow, vol flow, length, pressure, temp as unit_change_equivalent."""
        sim = lambda a, b: 0.85
        cases = [
            ("Catalyst charge shall not exceed 500 kg.", "Catalyst charge shall not exceed 1102.3 lb."),
            ("Mass flow shall be 1000 kg/h.", "Mass flow shall be 2204.6 lb/h."),
            ("Cooling water flow shall be 100 m3/h.", "Cooling water flow shall be 440.3 gpm."),
            ("Pipe length shall not exceed 10 ft.", "Pipe length shall not exceed 3.048 m."),
            ("Discharge pressure shall be 1500 psig.", "Discharge pressure shall be 103.42 barg."),
            ("Inlet temperature shall be 80 °F.", "Inlet temperature shall be 26.7 °C."),
        ]
        for qa, qb in cases:
            cls, det = classify_clause_change(qa, qb, sim)
            self.assertEqual(cls, "source_changed", f"failed for {qa} -> {qb}: {det}")
            self.assertEqual(det["reason"], "unit_change_equivalent", f"failed for {qa} -> {qb}: {det}")
            self.assertTrue(det["unit_change"])
            self.assertTrue(det["numerically_equivalent"])

        # End-to-end store diff: mass unit equivalent conversion stays on SAME requirement, never a deletion
        with tempfile.TemporaryDirectory() as tmp:
            sdir, _ = _init_v3_store(tmp)
            rev_a = "1. Mechanical\nThe catalyst bed mass shall not exceed 500 kg.\n"
            rev_b = "1. Mechanical\nThe catalyst bed mass shall not exceed 1102.3 lb.\n"
            _, pa = _register_text_rev(sdir, "document.toy-mass", "Rev A", rev_a, "mass-a.txt")
            _register_text_rev(sdir, "document.toy-mass", "Rev B", rev_b, "mass-b.txt")
            cp = _cp_for(pa, "document.toy-mass", "Rev A", "Mechanical", "500 kg")
            set_root(str(sdir))
            commit_events_locked([{
                "type": "requirement.defined",
                "subject": "req.toy.cat-mass",
                "role": "contributor",
                "actor": "extract-agent",
                "rationale": "Extract catalyst mass limit",
                "status": "Preliminary",
                "evidence": [{"kind": "document", "ref": "document.toy-mass:Rev A"}],
                "payload": {
                    "title": "Catalyst mass limit",
                    "data": {
                        "statement": "The catalyst bed mass shall not exceed 500 kg.",
                        "verification_method": "analysis",
                        "rationale": "Vessel weight limit",
                        "constraints": [{"field": "catalyst_mass", "op": "<=", "value": 500, "unit": "kg"}],
                        "clause_pointer": cp,
                    },
                },
            }])
            rep = diff_source_revisions(cached_state(), "document.toy-mass", "Rev A", "Rev B")
            self.assertEqual(rep["deleted_clauses"], [])
            self.assertEqual(rep["uncovered_clauses"], [])
            self.assertEqual(len(rep["changed_requirements"]), 1)
            ch = rep["changed_requirements"][0]
            self.assertEqual(ch["req_id"], "req.toy.cat-mass")
            self.assertEqual(ch["reason"], "unit_change_equivalent")
            self.assertTrue(ch["numerically_equivalent"])

    def test_pure_move_updates_pointer_without_staling_or_suspecting_proof(self):
        """Item 5: pure move updates clause_pointer through gated event while vv.recorded proof stays valid and non-suspect."""
        with tempfile.TemporaryDirectory() as tmp:
            sdir, _ = _init_v3_store(tmp)
            rev_a = (
                "1. Process Basis\n"
                "The booster compressor shall deliver CO2 at a maximum discharge pressure of 1500 psig.\n"
                "\n"
                "2. Utilities\n"
                "Instrument air shall be supplied dry at 60 to 100 psig.\n"
            )
            rev_b = (
                "1. Process Basis\n"
                "Instrument air shall be supplied dry at 60 to 100 psig.\n"
                "\n"
                "2. Utilities\n"
                "The booster compressor shall deliver CO2 at a maximum discharge pressure of 1500 psig.\n"
            )
            _, pa = _register_text_rev(sdir, "document.toy-mv", "Rev A", rev_a, "mv-a.txt")
            _register_text_rev(sdir, "document.toy-mv", "Rev B", rev_b, "mv-b.txt")
            cp = _cp_for(pa, "document.toy-mv", "Rev A", "Process Basis", "1500 psig")

            set_root(str(sdir))
            # Create equipment target + requirement + independent vv.recorded proof
            commit_events_locked([
                {
                    "type": "entity.created",
                    "subject": "equipment.c-101",
                    "role": "contributor",
                    "actor": "design-agent",
                    "rationale": "Define booster compressor",
                    "status": "Preliminary",
                    "evidence": [{"kind": "statement", "ref": "rev-a"}],
                    "payload": {
                        "kind": "equipment",
                        "title": "Booster Compressor",
                        "data": {"discharge_pressure": {"v": 1450, "unit": "psig"}},
                    },
                },
                {
                    "type": "requirement.defined",
                    "subject": "req.toy.pmax-mv",
                    "role": "contributor",
                    "actor": "extract-agent",
                    "rationale": "Extract pressure obligation",
                    "status": "Preliminary",
                    "evidence": [{"kind": "document", "ref": "document.toy-mv:Rev A"}],
                    "payload": {
                        "title": "Max discharge pressure",
                        "data": {
                            "statement": "The booster compressor shall deliver CO2 at a maximum discharge pressure of 1500 psig.",
                            "verification_method": "analysis",
                            "verification_plan": [{"id": "vp-1", "method": "analysis", "criteria": "all"}],
                            "rationale": "Design basis",
                            "target": "equipment.c-101",
                            "constraints": [{"target": "equipment.c-101", "field": "discharge_pressure", "op": "<=", "value": {"v": 1500, "unit": "psig"}, "unit": "psig"}],
                            "clause_pointer": cp,
                        },
                    },
                },
            ])
            from sot_pkg.gov_principals import set_principal_context, clear_principal_context
            set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="independent-verifier", role="reviewer")
            commit_events_locked([{
                "type": "vv.recorded",
                "subject": "req.toy.pmax-mv",
                "role": "reviewer",
                "actor": "independent-verifier",
                "rationale": "Predicate passes against equipment.c-101",
                "status": "Verified",
                "evidence": [{"kind": "entity", "ref": "equipment.c-101"}],
                "payload": {
                    "plan_id": "vp-1",
                    "method": "analysis",
                    "result": "pass",
                    "evidence": [{"kind": "predicate", "ref": "req.toy.pmax-mv#0"}],
                },
            }])
            clear_principal_context()

            st_before = cached_state()
            vv_before = st_before["entities"]["req.toy.pmax-mv"]["vv_results"]["vp-1"]
            self.assertEqual(changed_pins(st_before, "req.toy.pmax-mv", vv_before), [])
            eff_before = effective_verification(st_before, "req.toy.pmax-mv", {})
            self.assertEqual(eff_before["status"], "passed")

            # Record diff (pure move updates clause_pointer)
            r_diff = _run_cli(
                sdir, "source", "diff", "document.toy-mv", "--from", "Rev A", "--to", "Rev B",
                "--record", "--role", "contributor",
            )
            self.assertEqual(r_diff.returncode, 0, r_diff.stdout + r_diff.stderr)
            rep = json.loads(r_diff.stdout)
            self.assertEqual(len(rep["moved_clauses"]), 1)
            self.assertEqual(rep["suspect_proofs"], [])

            st_after = cached_state()
            req_after = st_after["entities"]["req.toy.pmax-mv"]
            self.assertEqual(req_after["data"]["clause_pointer"]["revision"], "Rev B")
            self.assertIn("Utilities", req_after["data"]["clause_pointer"]["section"])
            vv_after = req_after["vv_results"]["vp-1"]
            self.assertFalse(vv_after.get("v3_suspect", False))
            self.assertEqual(changed_pins(st_after, "req.toy.pmax-mv", vv_after), [])
            eff_after = effective_verification(st_after, "req.toy.pmax-mv", {})
            self.assertEqual(eff_after["status"], "passed")

            # Also verify requirement.clause_moved rejects smuggling a quote_sha256 edit
            bad_cp = dict(req_after["data"]["clause_pointer"], quote="Tampered text", quote_sha256=sha256_text("Tampered text"))
            with assertRejected(self, "INV-13.move_must_preserve_quote") as ctx:
                commit_events_locked([{
                    "type": "requirement.clause_moved",
                    "subject": "req.toy.pmax-mv",
                    "role": "contributor",
                    "actor": "agent",
                    "rationale": "Attempted text edit via move event",
                    "status": "Preliminary",
                    "evidence": [{"kind": "statement", "ref": "bad"}],
                    "payload": {"clause_pointer": bad_cp},
                }])
            self.assertIn("INV-13.move_must_preserve_quote", str(ctx.exception))

    def test_tombstone_fully_immutable_and_agent_cannot_close_clarification_query(self):
        """Item 6: tombstoned requirement is fully immutable (statement + fields); agent cannot close/disposition clarification query."""
        with tempfile.TemporaryDirectory() as tmp:
            sdir, pfile = _init_v3_store(tmp)
            set_root(str(sdir))
            commit_events_locked([
                {
                    "type": "requirement.defined",
                    "subject": "req.toy.imm",
                    "role": "contributor",
                    "actor": "extract-agent",
                    "rationale": "Define requirement",
                    "status": "Preliminary",
                    "evidence": [{"kind": "statement", "ref": "rev-a"}],
                    "payload": {
                        "title": "Startup strainer",
                        "data": {
                            "statement": "A startup strainer shall be installed upstream of the booster suction.",
                            "verification_method": "inspection",
                            "acceptance_criterion": "Strainer verified installed on isometric and field punchlist.",
                            "rationale": "Protect compressor internals",
                        },
                    },
                },
                {
                    "type": "entity.created",
                    "subject": "cq.toy.gov",
                    "role": "contributor",
                    "actor": "extract-agent",
                    "rationale": "Open clarification query",
                    "status": "Preliminary",
                    "evidence": [{"kind": "statement", "ref": "rev-a"}],
                    "payload": {
                        "kind": "clarification_query",
                        "title": "Confirm strainer mesh size",
                        "data": {"status": "open", "question": "What mesh size is required?"},
                    },
                },
            ])

            # Human tombstones req.toy.imm
            r_del = _run_cli(
                sdir, "req", "delete", "req.toy.imm", "--reason", "Removed in Rev B",
                "--role", "admin", "--actor", "alice-owner",
                principals_file=pfile, token="tok-owner",
            )
            self.assertEqual(r_del.returncode, 0, r_del.stdout + r_del.stderr)

            # Mutating statement OR any other field on tombstoned requirement is REJECTED (even for human)
            set_root(str(sdir))
            set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="alice-owner", role="admin")
            for field, val in [
                ("statement", "Modified statement after tombstone."),
                ("notes", "Trying to annotate tombstoned req"),
                ("acceptance_criterion", "New criterion"),
            ]:
                with assertRejected(self, "INV-11.tombstone_immutable") as ctx:
                    commit_events_locked([{
                        "type": "entity.revised",
                        "subject": "req.toy.imm",
                        "role": "admin",
                        "actor": "alice-owner",
                        "rationale": f"Try mutating {field}",
                        "status": "Preliminary",
                        "evidence": [{"kind": "statement", "ref": "x"}],
                        "payload": {"data": {field: val}},
                    }])
                self.assertIn("INV-11.tombstone_immutable", str(ctx.exception))

            # Agent MAY propose closure on clarification_query while status stays open
            clear_principal_context()
            commit_events_locked([{
                "type": "entity.revised",
                "subject": "cq.toy.gov",
                "role": "contributor",
                "actor": "review-agent",
                "rationale": "Propose closure based on Rev B",
                "status": "Preliminary",
                "evidence": [{"kind": "statement", "ref": "rev-b"}],
                "payload": {"data": {"v3_flags": ["proposed_closure"], "proposed_resolution": "40 mesh confirmed in Rev B"}},
            }])

            # Agent CANNOT close or disposition clarification_query
            for bad_data in [
                {"status": "closed", "client_response": "Agent tried to close"},
                {"disposition": "resolved"},
            ]:
                with assertRejected(self, "FR-33.agent_cannot_close_clarification_query") as ctx:
                    commit_events_locked([{
                        "type": "entity.revised",
                        "subject": "cq.toy.gov",
                        "role": "reviewer",
                        "actor": "review-agent",
                        "rationale": "Agent trying to close query",
                        "status": "Preliminary",
                        "evidence": [{"kind": "statement", "ref": "rev-b"}],
                        "payload": {"data": bad_data},
                    }])
                self.assertIn("FR-33.agent_cannot_close_clarification_query", str(ctx.exception))

            # Token-bound human CAN close clarification_query
            set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="alice-owner", role="admin")
            sealed = commit_events_locked([{
                "type": "entity.revised",
                "subject": "cq.toy.gov",
                "role": "admin",
                "actor": "alice-owner",
                "rationale": "Human closes query with client confirmation",
                "status": "Preliminary",
                "evidence": [{"kind": "statement", "ref": "client-email"}],
                "payload": {"data": {"status": "closed", "client_response": "40 mesh confirmed."}},
            }])
            self.assertEqual(len(sealed), 1)
            self.assertEqual(cached_state()["entities"]["cq.toy.gov"]["data"]["status"], "closed")


if __name__ == "__main__":
    unittest.main()
