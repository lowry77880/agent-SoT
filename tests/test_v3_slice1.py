"""agent-SoT v3 Slice 1 tests: source registration, revision diffing, provisional propagation, Fact-Once (INV-02), Stamped Views & Round-Trip."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOT = str(ROOT / "sot.py")
TOY_REV_A = ROOT / "fixtures" / "v3" / "toy" / "rev-a" / "toy-pdb-rev-a.txt"
TOY_REV_B = ROOT / "fixtures" / "v3" / "toy" / "rev-b" / "toy-pdb-rev-b.txt"

import sot  # noqa: E402
from sot_pkg.commit_gate import commit_events_locked  # noqa: E402
from sot_pkg.core import SotError, cached_state, set_root  # noqa: E402
from sot_pkg.fact_once import audit_facts, get_entity_field_resolved  # noqa: E402
from sot_pkg.gov_principals import clear_principal_context, set_principal_context  # noqa: E402
from sot_pkg.provisional import compute_provisional_status  # noqa: E402
from sot_pkg.req_quality import sha256_text  # noqa: E402
from sot_pkg.source_diff import compute_coverage_report, diff_source_revisions, parse_source_document  # noqa: E402
from sot_pkg.store_init import init_store  # noqa: E402
from sot_pkg.views import materialize  # noqa: E402
from sot_pkg.views_v3 import (  # noqa: E402
    render_equipment_datasheet,
    render_requirements_spec,
    render_traceability_matrix,
    verify_stamp,
)


try:  # noqa: E402
    from tests.rejection_helpers import assertRejected, assert_rejected_result
except ModuleNotFoundError as _test_import_error:
    if _test_import_error.name not in ('tests', 'tests.rejection_helpers'):
        raise
    from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_cli(store_dir, *args, principals_file=None, token=None):
    cmd = [sys.executable, SOT, "--root", str(store_dir)]
    if principals_file:
        cmd += ["--principals-file", str(principals_file)]
    if token:
        cmd += ["--principal-token", str(token)]
    cmd += list(args)
    return subprocess.run(cmd, capture_output=True, text=True)


def make_v3_store(tmp_dir, name="v3-test"):
    store = Path(tmp_dir) / name
    init_store(str(store), name=name, title=f"Test Store {name}")
    mp = store / "manifest.json"
    mdoc = json.loads(mp.read_text(encoding="utf-8"))
    mdoc["schema_version"] = "3.0"
    mdoc["v3_enabled"] = True
    mdoc["store_id"] = name
    mdoc["layers"] = [
        "regulation",
        "codes_and_standards",
        "company_standards",
        "project_basis_of_design",
        "discipline_criteria",
    ]
    mdoc["floor_layers"] = ["regulation", "codes_and_standards"]
    mp.write_text(json.dumps(mdoc, indent=2) + "\n", encoding="utf-8")

    principals = {
        "tok-owner": {"actor": "alice-owner", "role": "admin", "principal_type": "human", "party": "owner"},
        "tok-client": {"actor": "bob-client", "role": "reviewer", "principal_type": "human", "party": "client"},
        "tok-verifier": {"actor": "carol-ver", "role": "reviewer", "principal_type": "human", "party": "owner"},
        "tok-agent": {"actor": "ext-agent", "role": "contributor", "principal_type": "agent"},
    }
    pfile = store / "principals.json"
    pfile.write_text(json.dumps(principals, indent=2) + "\n", encoding="utf-8")
    return store, pfile


class TestUC02DesignBasisRevA(unittest.TestCase):
    def tearDown(self):
        clear_principal_context()

    def test_toy_rev_a_store_and_coverage(self):
        """Synthetic toy store passes strict validation, coverage, and raises a conflicting-values query."""
        import importlib.util
        path = ROOT / "fixtures" / "v3" / "toy" / "build_toy_store.py"
        spec = importlib.util.spec_from_file_location("build_toy_store", path)
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        with tempfile.TemporaryDirectory() as td:
            store = Path(td) / "toy-store"
            builder.build(store)
            r_val = run_cli(store, "validate", "--strict", "--json")
            self.assertEqual(r_val.returncode, 0, r_val.stdout + r_val.stderr)
            val = json.loads(r_val.stdout)
            self.assertTrue(val["ok"])
            self.assertEqual(val["errors"], [])

            r_cov = run_cli(store, "req", "coverage", "document.toy-coverage", "Rev A")
            self.assertEqual(r_cov.returncode, 0, r_cov.stdout + r_cov.stderr)
            cov = json.loads(r_cov.stdout)
            self.assertEqual(cov["total_requirements"], 7)
            self.assertEqual(cov["total_clarification_queries"], 1)
            self.assertIn("5 Notes", cov["undispositioned_zero_req_sections"])

            set_root(str(store))
            st = cached_state()
            for entity in st["entities"].values():
                cp = entity.get("data", {}).get("clause_pointer")
                if isinstance(cp, dict):
                    self.assertEqual(cp["quote_sha256"], sha256_text(cp["quote"]))
            cq = st["entities"].get("cq.toy.pressure-discrepancy")
            self.assertIsNotNone(cq)
            self.assertEqual(cq["data"]["status"], "open")
            self.assertIn("40 psig", cq["data"]["question"])
            self.assertIn("45 psig", cq["data"]["question"])

    def test_requirement_quality_and_clause_pointer_gates_enforced(self):
        """Real commit gate enforces INV-11 quality checks and INV-13 quote_sha256 / source resolution."""
        with tempfile.TemporaryDirectory() as td:
            store, pfile = make_v3_store(td, "uc02-quality")
            r = run_cli(store, "source", "register", "document.toy-pdb", "--file", str(TOY_REV_A), "--rev", "Rev A", "--role", "contributor")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            set_root(str(store))

            base_req = {
                "type": "requirement.defined",
                "subject": "req.bad.1",
                "role": "contributor",
                "actor": "ext-agent",
                "rationale": "Test quality gate",
                "status": "Preliminary",
                "evidence": [{"kind": "document", "ref": "document.toy-pdb:Rev A"}],
                "payload": {"title": "Bad Req", "data": {}},
            }

            # 1. Not singular (two 'shall' clauses)
            ev = json.loads(json.dumps(base_req))
            ev["payload"]["data"] = {
                "statement": "The pump shall deliver 100 psig and the motor shall use 4160 VAC.",
                "verification_method": "analysis",
                "rationale": "Test",
                "constraints": [{"field": "p", "op": "<=", "value": 100, "unit": "psig"}],
            }
            with assertRejected(self, "INV-11.not_singular") as ctx:
                commit_events_locked([ev])
            self.assertIn("INV-11.not_singular", str(ctx.exception))

            # 2. Vague / not verifiable
            ev = json.loads(json.dumps(base_req))
            ev["payload"]["data"] = {
                "statement": "The facility shall provide adequate cooling.",
                "verification_method": "inspection",
                "rationale": "Test",
                "acceptance_criterion": "Cooling is adequate.",
            }
            with assertRejected(self, "INV-11.not_verifiable") as ctx:
                commit_events_locked([ev])
            self.assertIn("INV-11.not_verifiable", str(ctx.exception))

            # 3. Missing unit on numeric constraint
            ev = json.loads(json.dumps(base_req))
            ev["payload"]["data"] = {
                "statement": "Pressure shall not exceed 1500.",
                "verification_method": "analysis",
                "rationale": "Test",
                "constraints": [{"field": "design_pressure", "op": "<=", "value": 1500}],
            }
            with assertRejected(self, "INV-11.missing_unit") as ctx:
                commit_events_locked([ev])
            self.assertIn("INV-11.missing_unit", str(ctx.exception))

            # 4. Missing verification_method
            ev = json.loads(json.dumps(base_req))
            ev["payload"]["data"] = {
                "statement": "Pressure shall not exceed 1500 psig.",
                "rationale": "Test",
                "constraints": [{"field": "design_pressure", "op": "<=", "value": 1500, "unit": "psig"}],
            }
            with assertRejected(self, "INV-11.missing_verification_method") as ctx:
                commit_events_locked([ev])
            self.assertIn("INV-11.missing_verification_method", str(ctx.exception))

            # 5. Bad quote_sha256
            quote = "The booster compressor shall deliver CO2 at a maximum discharge pressure of 1500 psig."
            ev = json.loads(json.dumps(base_req))
            ev["payload"]["data"] = {
                "statement": "Max discharge pressure shall not exceed 1500 psig.",
                "verification_method": "analysis",
                "rationale": "Test",
                "constraints": [{"field": "design_pressure", "op": "<=", "value": 1500, "unit": "psig"}],
                "clause_pointer": {
                    "doc_id": "document.toy-pdb", "revision": "Rev A", "section": "2 Process Operating Basis",
                    "page": 1, "line_start": 5, "line_end": 5, "quote": quote, "quote_sha256": "sha256:deadbeef",
                },
            }
            with assertRejected(self, "INV-13.invalid_quote_sha256") as ctx:
                commit_events_locked([ev])
            self.assertIn("INV-13.invalid_quote_sha256", str(ctx.exception))

            # 6. Fabricated quote not in source
            fake = "The booster compressor shall deliver CO2 at 9999 psig."
            ev["payload"]["data"]["clause_pointer"]["quote"] = fake
            ev["payload"]["data"]["clause_pointer"]["quote_sha256"] = sha256_text(fake)
            with assertRejected(self, "INV-13.quote_not_in_source") as ctx:
                commit_events_locked([ev])
            self.assertIn("INV-13.quote_not_in_source", str(ctx.exception))

    def test_human_only_agreement_baseline_zero_and_tombstone(self):
        """Agents blocked from requirement.agreed; open CQ & undispositioned sections block Baseline 0; two-party sign freezes."""
        with tempfile.TemporaryDirectory() as td:
            store, pfile = make_v3_store(td, "uc02-b0")
            r = run_cli(store, "source", "register", "document.toy-pdb", "--file", str(TOY_REV_A), "--rev", "Rev A", "--role", "contributor")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            set_root(str(store))

            quote = "The booster compressor shall deliver CO2 at a maximum discharge pressure of 1500 psig."
            commit_events_locked([
                {
                    "type": "requirement.defined",
                    "subject": "req.toy.max-p",
                    "role": "contributor",
                    "actor": "ext-agent",
                    "rationale": "Extract max pressure",
                    "status": "Preliminary",
                    "evidence": [{"kind": "document", "ref": "document.toy-pdb:Rev A"}],
                    "payload": {
                        "title": "Max Discharge Pressure",
                        "data": {
                            "statement": "Discharge pressure shall not exceed 1500 psig.",
                            "authority_level": "project_basis_of_design",
                            "lifecycle_state": "proposed",
                            "verification_method": "analysis",
                            "rationale": "Basis of design limit",
                            "constraints": [{"field": "design_pressure", "op": "<=", "value": 1500, "unit": "psig"}],
                            "clause_pointer": {
                                "doc_id": "document.toy-pdb", "revision": "Rev A", "section": "2 Process Operating Basis",
                                "page": 1, "line_start": 5, "line_end": 5, "quote": quote, "quote_sha256": sha256_text(quote),
                            },
                        },
                    },
                },
                {
                    "type": "entity.created",
                    "subject": "cq.toy.1",
                    "role": "contributor",
                    "actor": "ext-agent",
                    "rationale": "Open clarification query",
                    "status": "Preliminary",
                    "evidence": [{"kind": "document", "ref": "document.toy-pdb:Rev A"}],
                    "payload": {
                        "kind": "clarification_query",
                        "title": "Clarify utility pressure",
                        "data": {"status": "open", "question": "Confirm min air pressure."},
                    },
                },
            ])

            # Agent attempting requirement.agreed -> DENIED
            r_ag = run_cli(
                store, "req", "agree", "req.toy.max-p", "--role", "contributor", "--actor", "ext-agent",
                "--rationale", "Agent trying to agree", principals_file=pfile, token="tok-agent",
            )
            assert_rejected_result(self, r_ag, "FR-22.human_principal_required")

            # Open CQ blocks Baseline 0
            bl_ev = {
                "type": "baseline.created",
                "subject": "baseline.req-0",
                "role": "admin",
                "actor": "alice-owner",
                "rationale": "Freeze Requirements Baseline 0",
                "status": "Preliminary",
                "evidence": [{"kind": "baseline", "ref": "baseline.req-0"}],
                "payload": {
                    "title": "Requirements Baseline 0",
                    "freeze_kind": "requirements_baseline",
                    "required_parties": ["owner", "client"],
                    "bound_sources": [{"doc_id": "document.toy-pdb", "revision": "Rev A"}],
                },
            }
            set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="alice-owner", role="admin")
            with assertRejected(self, "INV-13.open_clarification_query") as ctx:
                commit_events_locked([bl_ev])
            self.assertIn("INV-13.open_clarification_query", str(ctx.exception))

            # Close CQ -> still blocked by un-agreed requirement
            commit_events_locked([{
                "type": "entity.revised",
                "subject": "cq.toy.1",
                "role": "admin",
                "actor": "alice-owner",
                "rationale": "Client answered",
                "status": "Preliminary",
                "evidence": [{"kind": "statement", "ref": "client-email-01"}],
                "payload": {"data": {"status": "closed", "client_response": "60 psig min confirmed."}},
            }])
            with assertRejected(self, "INV-11.unagreed_requirement_blocks_baseline") as ctx:
                commit_events_locked([bl_ev])
            self.assertIn("INV-11.unagreed_requirement_blocks_baseline", str(ctx.exception))

            # Human owner agrees requirement -> still blocked by undispositioned zero-req sections
            r_ok = run_cli(
                store, "req", "agree", "req.toy.max-p", "--role", "admin", "--actor", "alice-owner",
                "--rationale", "Owner agrees requirement", principals_file=pfile, token="tok-owner",
            )
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
            set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="alice-owner", role="admin")
            with assertRejected(self, "INV-13.uncovered_section") as ctx:
                commit_events_locked([bl_ev])
            self.assertIn("INV-13.uncovered_section", str(ctx.exception))

            # Human dispositions zero-req sections -> Baseline 0 succeeds as pending_signatures
            cov = compute_coverage_report(cached_state(), "document.toy-pdb", "Rev A")
            for sec in cov["undispositioned_zero_req_sections"]:
                r_d = run_cli(
                    store, "source", "disposition", "document.toy-pdb", "--rev", "Rev A",
                    "--section", sec, "--disposition", "non_normative_section",
                    "--role", "admin", "--actor", "alice-owner", "--rationale", "Non-normative section",
                    principals_file=pfile, token="tok-owner",
                )
                self.assertEqual(r_d.returncode, 0, r_d.stdout + r_d.stderr)

            set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="alice-owner", role="admin")
            commit_events_locked([bl_ev])
            clear_principal_context()
            self.assertEqual(cached_state()["baselines"]["baseline.req-0"]["freeze_state"], "pending_signatures")

            # Owner signs -> still pending_signatures until client signs
            r_s1 = run_cli(
                store, "baseline", "sign", "baseline.req-0", "--party", "owner",
                "--role", "admin", "--actor", "alice-owner", "--rationale", "Owner sign-off",
                principals_file=pfile, token="tok-owner",
            )
            self.assertEqual(r_s1.returncode, 0, r_s1.stdout + r_s1.stderr)
            self.assertEqual(json.loads(r_s1.stdout)["freeze_state"], "pending_signatures")

            # Client signs -> frozen!
            r_s2 = run_cli(
                store, "baseline", "sign", "baseline.req-0", "--party", "client",
                "--role", "reviewer", "--actor", "bob-client", "--rationale", "Client sign-off",
                principals_file=pfile, token="tok-client",
            )
            self.assertEqual(r_s2.returncode, 0, r_s2.stdout + r_s2.stderr)
            self.assertEqual(json.loads(r_s2.stdout)["freeze_state"], "frozen")

            # Attempting to erase requirement -> DENIED; tombstone via requirement.deleted -> ACCEPTED
            set_root(str(store))
            with assertRejected(self, "INV-11.requirement_never_erased") as ctx:
                commit_events_locked([{
                    "type": "entity.revised",
                    "subject": "req.toy.max-p",
                    "role": "admin",
                    "actor": "alice-owner",
                    "rationale": "Try erase",
                    "status": "Preliminary",
                    "evidence": [{"kind": "statement", "ref": "test"}],
                    "payload": {"data": {"erased": True}},
                }])
            self.assertIn("INV-11.requirement_never_erased", str(ctx.exception))

            r_del = run_cli(
                store, "req", "delete", "req.toy.max-p", "--reason", "Superseded in test",
                "--role", "admin", "--actor", "alice-owner", principals_file=pfile, token="tok-owner",
            )
            self.assertEqual(r_del.returncode, 0, r_del.stdout + r_del.stderr)
            self.assertTrue(cached_state()["entities"]["req.toy.max-p"]["data"]["deleted"])

    def test_contradictory_requirements_flagged(self):
        """Contradictory bounds on same target/field are caught by validate (FR-32)."""
        with tempfile.TemporaryDirectory() as td:
            store, _ = make_v3_store(td, "uc02-contra")
            set_root(str(store))
            commit_events_locked([{
                "type": "requirement.defined",
                "subject": "req.c1",
                "role": "contributor",
                "actor": "a",
                "rationale": "Upper bound",
                "status": "Preliminary",
                "evidence": [{"kind": "statement", "ref": "r1"}],
                "payload": {
                    "title": "Max 100",
                    "data": {
                        "statement": "Pressure shall not exceed 100 psig.",
                        "verification_method": "analysis",
                        "rationale": "Upper",
                        "constraints": [{"target": "equipment.v-101", "field": "design_pressure", "op": "<=", "value": 100, "unit": "psig"}],
                    },
                },
            }])
            with assertRejected(self, "FR-32.contradictory_requirements") as ctx:
                commit_events_locked([{
                    "type": "requirement.defined",
                    "subject": "req.c2",
                    "role": "contributor",
                    "actor": "a",
                    "rationale": "Contradicting lower bound",
                    "status": "Preliminary",
                    "evidence": [{"kind": "statement", "ref": "r2"}],
                    "payload": {
                        "title": "Min 120",
                        "data": {
                            "statement": "Pressure shall be at least 120 psig.",
                            "verification_method": "analysis",
                            "rationale": "Lower",
                            "constraints": [{"target": "equipment.v-101", "field": "design_pressure", "op": ">=", "value": 120, "unit": "psig"}],
                        },
                    },
                }])
            self.assertIn("FR-32.contradictory_requirements", str(ctx.exception))


class TestFactOnceINV02(unittest.TestCase):
    def test_duplicate_fact_blocked_fact_ref_resolves_and_gated_merge(self):
        with tempfile.TemporaryDirectory() as td:
            store, _ = make_v3_store(td, "fact-once")
            set_root(str(store))
            commit_events_locked([{
                "type": "entity.created",
                "subject": "equipment.c-101",
                "role": "contributor",
                "actor": "des-agent",
                "rationale": "Create compressor with canonical design_pressure",
                "status": "Preliminary",
                "evidence": [{"kind": "statement", "ref": "pdb"}],
                "payload": {
                    "kind": "equipment",
                    "title": "CO2 Compressor C-101",
                    "data": {
                        "fact_scope": "co2-discharge",
                        "design_pressure": {"v": 1500, "unit": "psig"},
                        "catalyst_bulk_density": {"v": 750, "unit": "kg/m3"},
                    },
                },
            }])

            # Attempt to write duplicate literal design_pressure in same scope -> DENIED
            with assertRejected(self, "INV-02.duplicate_fact") as ctx:
                commit_events_locked([{
                    "type": "entity.created",
                    "subject": "system.line-101",
                    "role": "contributor",
                    "actor": "des-agent",
                    "rationale": "Duplicate design pressure",
                    "status": "Preliminary",
                    "evidence": [{"kind": "statement", "ref": "pdb"}],
                    "payload": {
                        "kind": "system",
                        "title": "Discharge Line L-101",
                        "data": {
                            "fact_scope": "co2-discharge",
                            "design_pressure": {"v": 1500, "unit": "psig"},
                        },
                    },
                }])
            self.assertIn("INV-02.duplicate_fact", str(ctx.exception))

            # Rewrite using $fact_ref -> ACCEPTED and resolves cleanly!
            # Also write unregistered field catalyst_bulk_density as literal on 2nd entity to test fan-out audit + merge
            commit_events_locked([{
                "type": "entity.created",
                "subject": "system.line-101",
                "role": "contributor",
                "actor": "des-agent",
                "rationale": "Reference canonical design_pressure via $fact_ref",
                "status": "Preliminary",
                "evidence": [{"kind": "statement", "ref": "pdb"}],
                "payload": {
                    "kind": "system",
                    "title": "Discharge Line L-101",
                    "data": {
                        "fact_scope": "co2-discharge",
                        "design_pressure": {"$fact_ref": {"entity": "equipment.c-101", "field": "design_pressure"}},
                        "catalyst_bulk_density": {"v": 750, "unit": "kg/m3"},
                    },
                },
            }])
            st = cached_state()
            self.assertEqual(get_entity_field_resolved(st, "system.line-101", "design_pressure"), {"v": 1500, "unit": "psig"})

            # Fact audit flags unregistered fan-out on catalyst_bulk_density
            r_aud = run_cli(store, "fact", "audit")
            self.assertEqual(r_aud.returncode, 0, r_aud.stdout + r_aud.stderr)
            aud = json.loads(r_aud.stdout)
            self.assertEqual(aud["duplicate_count"], 0)
            self.assertEqual(aud["fanout_count"], 1)
            self.assertEqual(aud["unregistered_fanout"][0]["field"], "catalyst_bulk_density")

            # Gated fact.merged collapses duplicate into $fact_ref with attribution
            r_m = run_cli(
                store, "fact", "merge",
                "--canonical", "equipment.c-101", "--field", "catalyst_bulk_density",
                "--duplicates", "system.line-101",
                "--role", "contributor", "--actor", "des-agent", "--rationale", "Consolidate bulk density fact",
            )
            self.assertEqual(r_m.returncode, 0, r_m.stdout + r_m.stderr)
            st2 = cached_state()
            self.assertIn("$fact_ref", st2["entities"]["system.line-101"]["data"]["catalyst_bulk_density"])
            self.assertEqual(len(st2["fact_merges"]), 1)
            self.assertEqual(st2["fact_merges"][0]["merged_by"], "des-agent")
            self.assertEqual(audit_facts(st2)["fanout_count"], 0)


class TestUC03RevADiffToRevB(unittest.TestCase):
    def tearDown(self):
        clear_principal_context()

    def test_toy_rev_a_to_rev_b_clause_diff_selective_suspects_and_cr(self):
        """Full UC-03 pipeline on synthetic toy design basis: changed, cosmetic, deleted, uncovered, selective suspects, CR, Baseline 1."""
        with tempfile.TemporaryDirectory() as td:
            store, pfile = make_v3_store(td, "uc03-toy")
            r = run_cli(store, "source", "register", "document.toy-pdb", "--file", str(TOY_REV_A), "--rev", "Rev A", "--role", "contributor")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            set_root(str(store))

            # Bind Rev A to contract_freeze
            set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="alice-owner", role="admin")
            commit_events_locked([{
                "type": "baseline.created",
                "subject": "baseline.contract_freeze",
                "role": "admin",
                "actor": "alice-owner",
                "rationale": "Contract freeze at Rev A",
                "status": "Preliminary",
                "evidence": [{"kind": "baseline", "ref": "baseline.contract_freeze"}],
                "payload": {
                    "title": "Contract Freeze",
                    "freeze_kind": "contract_freeze",
                    "bound_sources": [{"doc_id": "document.toy-pdb", "revision": "Rev A"}],
                },
            }])
            clear_principal_context()

            parsed_a = parse_source_document(str(TOY_REV_A))
            def _cp(needle):
                for c in parsed_a["clauses"]:
                    if needle.lower() in c["quote"].lower():
                        return {
                            "doc_id": "document.toy-pdb", "revision": "Rev A", "section": c["section"],
                            "page": c["page"], "line_start": c["line_start"], "line_end": c["line_end"],
                            "quote": c["quote"], "quote_sha256": sha256_text(c["quote"]),
                        }
                raise AssertionError(f"missing {needle}")

            commit_events_locked([{
                "type": "entity.created", "subject": "equipment.toy-unit", "role": "contributor", "actor": "ext-agent",
                "rationale": "Toy booster unit meeting Rev A basis", "status": "Preliminary",
                "evidence": [{"kind": "document", "ref": "document.toy-pdb:Rev A"}],
                "payload": {"kind": "equipment", "title": "Toy Booster Unit", "data": {"p": 1450, "w": 10, "t": 80, "wb": 78.2, "ia": 80}},
            }])
            reqs = [
                ("req.toy.pressure", "1500 psig", "Max discharge pressure shall not exceed 1500 psig.", [{"field": "p", "op": "<=", "value": 1500, "unit": "psig"}]),
                ("req.toy.water", "30 lb/MMscf", "Max water content shall not exceed 30 lb/MMscf.", [{"field": "w", "op": "<=", "value": 30, "unit": "lb/MMscf"}]),
                ("req.toy.inlet-temp", "80 °F", "Inlet gas temperature shall be 80 °F.", [{"field": "t", "op": "==", "value": 80, "unit": "degF"}]),
                ("req.toy.wet-bulb", "78.2 °F", "Cooling wet bulb temperature shall be 78.2 °F.", [{"field": "wb", "op": "==", "value": 78.2, "unit": "degF"}]),
                ("req.toy.no-sparing", "not be spared", "Major rotating equipment shall not be spared.", []),
                ("req.toy.inst-air", "60 to 100 psig", "Instrument air shall be supplied at 60 to 100 psig.", [{"field": "ia", "op": ">=", "value": 60, "unit": "psig"}]),
                ("req.toy.strainer", "startup strainer", "A temporary startup strainer shall be installed upstream.", []),
            ]
            evs = []
            for rid, needle, stmt, cons in reqs:
                cp = _cp(needle)
                d = {
                    "statement": stmt, "authority_level": "project_basis_of_design", "lifecycle_state": "proposed",
                    "verification_method": "analysis" if cons else "inspection", "rationale": "Rev A BoD",
                    "clause_pointer": cp, "constraints": cons,
                }
                if cons:
                    d["target"] = ["equipment.toy-unit"]
                else:
                    d["acceptance_criterion"] = "Confirmed by equipment list / P&ID inspection."
                evs.append({
                    "type": "requirement.defined", "subject": rid, "role": "contributor", "actor": "ext-agent",
                    "rationale": "Extract Rev A", "status": "Preliminary",
                    "evidence": [{"kind": "document", "ref": "document.toy-pdb:Rev A"}],
                    "payload": {"title": rid, "data": d},
                })
            commit_events_locked(evs)

            # Agree all requirements and attach independent vv.recorded proofs to all 7
            set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="alice-owner", role="admin")
            commit_events_locked([
                {"type": "requirement.agreed", "subject": rid, "role": "admin", "actor": "alice-owner",
                 "rationale": "Agree", "status": "Preliminary", "evidence": [{"kind": "statement", "ref": "agree"}], "payload": {}}
                for rid, *_ in reqs
            ])
            clear_principal_context()
            commit_events_locked([{
                "type": "entity.created", "subject": "document.toy-insp-report", "role": "contributor", "actor": "ext-agent",
                "rationale": "Inspection record for non-quantitative requirements", "status": "Preliminary",
                "evidence": [{"kind": "document", "ref": "insp-01"}],
                "payload": {"kind": "document", "title": "Inspection Report", "refs": ["req.toy.no-sparing", "req.toy.strainer"], "data": {"record_type": "inspection", "result": "pass", "requirements": ["req.toy.no-sparing", "req.toy.strainer"], "inspected_item": "equipment.toy-unit", "revision": 1, "findings": "All inspection items conform", "report_id": "INSP-01"}},
            }])
            set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="carol-ver", role="reviewer")
            commit_events_locked([
                {"type": "vv.recorded", "subject": rid, "role": "reviewer", "actor": "carol-ver",
                 "rationale": "Independent verification pass", "status": "Preliminary",
                 "evidence": [{"kind": "document", "ref": "document.toy-insp-report"}],
                 "payload": {
                     "method": "analysis" if cons else "inspection",
                     "result": "pass",
                     "evidence": [{"kind": "predicate", "ref": rid}] if cons else [{"kind": "inspection", "ref": "document.toy-insp-report"}],
                 }}
                for rid, _n, _s, cons in reqs
            ])
            clear_principal_context()

            # Render Rev A Requirements Spec & RTM stamped at baseline.req-0 (after dispositioning intro)
            r_d = run_cli(
                store, "source", "disposition", "document.toy-pdb", "--rev", "Rev A",
                "--section", "1 Introduction", "--role", "admin", "--actor", "alice-owner",
                "--rationale", "Intro is non-normative", principals_file=pfile, token="tok-owner",
            )
            self.assertEqual(r_d.returncode, 0, r_d.stdout + r_d.stderr)
            set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="alice-owner", role="admin")
            commit_events_locked([{
                "type": "baseline.created", "subject": "baseline.req-0", "role": "admin", "actor": "alice-owner",
                "rationale": "Baseline 0", "status": "Preliminary", "evidence": [{"kind": "baseline", "ref": "baseline.req-0"}],
                "payload": {"title": "Req Baseline 0", "freeze_kind": "requirements_baseline", "bound_sources": [{"doc_id": "document.toy-pdb", "revision": "Rev A"}]},
            }])
            clear_principal_context()

            spec_rev_a_path = Path(td) / "req-spec-rev-a.md"
            r_v0 = run_cli(store, "view", "render-v3", "--class", "requirements_spec", "--baseline", "baseline.req-0", "-o", str(spec_rev_a_path))
            self.assertEqual(r_v0.returncode, 0, r_v0.stdout + r_v0.stderr)
            r_chk0 = run_cli(store, "view", "verify-stamp", str(spec_rev_a_path))
            self.assertEqual(r_chk0.returncode, 0)
            self.assertEqual(json.loads(r_chk0.stdout)["status"], "FRESH")

            # Register Rev B and run single-command clause diff!
            r_rb = run_cli(store, "source", "register", "document.toy-pdb", "--file", str(TOY_REV_B), "--rev", "Rev B", "--role", "contributor")
            self.assertEqual(r_rb.returncode, 0, r_rb.stdout + r_rb.stderr)

            r_diff = run_cli(
                store, "source", "diff", "document.toy-pdb", "--from", "Rev A", "--to", "Rev B",
                "--record", "--role", "contributor", "--actor", "ext-agent",
            )
            self.assertEqual(r_diff.returncode, 0, r_diff.stdout + r_diff.stderr)
            diff = json.loads(r_diff.stdout)

            # Verify M4/M5/M6/M7/M8/M9 on toy Rev B!
            changed_ids = {c["req_id"] for c in diff["changed_requirements"]}
            self.assertEqual(changed_ids, {"req.toy.pressure", "req.toy.water"})
            cosmetic_ids = {c["req_id"] for c in diff["cosmetic_edits"]}
            self.assertEqual(cosmetic_ids, {"req.toy.wet-bulb"})
            deleted_ids = {d["req_id"] for d in diff["deleted_clauses"]}
            self.assertEqual(deleted_ids, {"req.toy.strainer"})
            self.assertEqual(len(diff["uncovered_clauses"]), 2)
            self.assertGreaterEqual(len(diff["potential_change_orders"]), 5)

            # M8 = 100% sensitivity, M9 = 0% false positives on proofs!
            suspect_reqs = {p["requirement"] for p in diff["suspect_proofs"]}
            untouched_reqs = {p["requirement"] for p in diff["untouched_proofs"]}
            self.assertEqual(suspect_reqs, {"req.toy.pressure", "req.toy.water", "req.toy.strainer"})
            self.assertEqual(untouched_reqs, {"req.toy.inlet-temp", "req.toy.wet-bulb", "req.toy.no-sparing", "req.toy.inst-air"})

            # Verify old baseline.req-0 printout is now STALE!
            r_stale = run_cli(store, "view", "verify-stamp", str(spec_rev_a_path))
            self.assertEqual(r_stale.returncode, 1)  # diagnostic findings
            self.assertEqual(json.loads(r_stale.stdout)["status"], "STALE")


class TestUC05ProvisionalAndVendorData(unittest.TestCase):
    def test_provisional_propagation_vendor_replacement_and_datasheet_regen(self):
        """UC-05: assumed motor power propagates provisional downstream; vendor evidence replaces it, calc reruns, flags clear."""
        with tempfile.TemporaryDirectory() as td:
            store, pfile = make_v3_store(td, "uc05-vendor")
            set_root(str(store))

            # 1. Equipment C-101 with assumed motor_power + downstream substation + calc binding
            commit_events_locked([
                {
                    "type": "entity.created",
                    "subject": "equipment.c-101",
                    "role": "contributor",
                    "actor": "des-agent",
                    "rationale": "Preliminary compressor motor sizing (assumed)",
                    "status": "Preliminary",
                    "evidence": [{"kind": "assumption", "ref": "prelim-est"}],
                    "payload": {
                        "kind": "equipment",
                        "title": "CO2 Reciprocating Compressor C-101",
                        "data": {
                            "fact_scope": "c-101",
                            "motor_power": {"governing": "design", "stages": {"design": {"value": {"v": 4500, "unit": "kW"}}}},
                            "design_pressure": {"v": 1500, "unit": "psig"},
                        },
                        "field_provenance": {
                            "motor_power": {"basis": "assumed", "rationale": "Vendor datasheet not yet received"},
                            "design_pressure": {"basis": "cited", "sources": ["toy-pdb-rev-a"]},
                        },
                    },
                },
                {
                    "type": "entity.created",
                    "subject": "system.substation-1",
                    "role": "contributor",
                    "actor": "des-agent",
                    "rationale": "Substation references C-101 motor power via $fact_ref",
                    "status": "Preliminary",
                    "evidence": [{"kind": "statement", "ref": "elec-basis"}],
                    "payload": {
                        "kind": "system",
                        "title": "4160 VAC Substation",
                        "data": {
                            "c101_load": {"$fact_ref": {"entity": "equipment.c-101", "field": "motor_power"}},
                        },
                    },
                },
                {
                    "type": "calc.bound",
                    "subject": "calc.elec-load",
                    "role": "contributor",
                    "actor": "calc-agent",
                    "rationale": "Bind electrical load sizing calc to C-101",
                    "status": "Preliminary",
                    "input_set": "baseline-v1",
                    "evidence": [{"kind": "calc_spec", "ref": "elec-load-v1"}],
                    "payload": {
                        "engine": {"name": "elec-load", "version": "1.0"},
                        "selectors": ["equipment.c-101"],
                        "inputs": [{"entity": "equipment.c-101", "field": "motor_power"}],
                    },
                },
            ])

            # Verify provisional propagation marks C-101, substation, AND calc.elec-load provisional with root pointer!
            prov1 = compute_provisional_status(cached_state())
            self.assertTrue(prov1["has_provisional"])
            self.assertIn("equipment.c-101", prov1["provisional_items"])
            self.assertIn("system.substation-1", prov1["provisional_items"])
            self.assertIn("calc.elec-load", prov1["provisional_items"])
            sub_roots = prov1["provisional_items"]["system.substation-1"]["provisional_roots"]
            self.assertEqual(sub_roots[0]["root_id"], "equipment.c-101.motor_power")

            # Render preliminary datasheet -> provisional == True
            _, ds_prelim = render_equipment_datasheet(cached_state(), "equipment.c-101", fmt="json")
            self.assertTrue(ds_prelim["provisional"])

            # 2. Attach vendor certified datasheet as version-bound evidence entity
            commit_events_locked([{
                "type": "entity.created",
                "subject": "evidence.vendor-c101-rev1",
                "role": "contributor",
                "actor": "des-agent",
                "rationale": "Attach certified vendor datasheet for C-101",
                "status": "Preliminary",
                "evidence": [{"kind": "document", "ref": "PO-9941/SN-C101-001"}],
                "payload": {
                    "kind": "evidence",
                    "title": "Vendor Certified Datasheet C-101 (PO-9941)",
                    "data": {
                        "evidence_type": "vendor_test_cert",
                        "claim": "Certified motor shaft power 4,850 kW for C-101",
                        "po_number": "PO-9941",
                        "serial_number": "SN-C101-001",
                        "bindings": [{"kind": "entity_version", "entity_id": "equipment.c-101", "version": 2, "fields": ["motor_power"]}],
                        "state": "active",
                    },
                },
            }])

            # 3. Replace assumed motor_power with vendor attested value in purchased stage through commit gate
            commit_events_locked([{
                "type": "entity.revised",
                "subject": "equipment.c-101",
                "role": "reviewer",
                "actor": "lead-eng",
                "rationale": "Replace assumed motor power with vendor certified datasheet value",
                "status": "Calculated",
                "evidence": [{"kind": "document", "ref": "evidence.vendor-c101-rev1"}],
                "payload": {
                    "data": {
                        "motor_power": {
                            "governing": "purchased",
                            "stages": {
                                "design": {"value": {"v": 4500, "unit": "kW"}},
                                "purchased": {"value": {"v": 4850, "unit": "kW"}},
                            },
                        },
                    },
                    "field_provenance": {
                        "motor_power": {
                            "basis": "cited",
                            "sources": ["evidence.vendor-c101-rev1"],
                            "rationale": "Certified vendor datasheet PO-9941",
                        },
                    },
                },
            }])

            # 4. Rerun calc binding and verify provisional flags clear completely!
            commit_events_locked([{
                "type": "calc.run_recorded",
                "subject": "calc.elec-load",
                "role": "contributor",
                "actor": "calc-agent",
                "rationale": "Rerun electrical load calc with vendor 4850 kW",
                "status": "Calculated",
                "input_set": "baseline-v1",
                "evidence": [{"kind": "calc_run", "ref": "elec-load-run-2"}],
                "payload": {"input_hash": "sha256:vendor-c101-v2", "result": {"total_load_kw": 4850, "transformer_kva": 6000}},
            }])

            prov2 = compute_provisional_status(cached_state())
            self.assertFalse(prov2["has_provisional"])
            self.assertEqual(prov2["provisional_count"], 0)

            # Regenerate stamped Equipment Datasheet -> provisional == False, value == 4850 kW, FRESH!
            ds_path = Path(td) / "c101-datasheet.md"
            r_ds = run_cli(store, "view", "render-v3", "--class", "equipment_datasheet", "--entity", "equipment.c-101", "-o", str(ds_path))
            self.assertEqual(r_ds.returncode, 0, r_ds.stdout + r_ds.stderr)
            ds_text = ds_path.read_text(encoding="utf-8")
            self.assertIn("4850 kW", ds_text)
            self.assertIn("**Provisional:** `NO`", ds_text)
            r_vs = run_cli(store, "view", "verify-stamp", str(ds_path))
            self.assertEqual(r_vs.returncode, 0)
            self.assertEqual(json.loads(r_vs.stdout)["status"], "FRESH")


class TestViewsStampsAndRoundTrip(unittest.TestCase):
    def test_anti_hoarding_and_round_trip_lossless_regeneration(self):
        """FR-30 blocks generated view registered as document; deleting projections & regenerating loses 0 facts; tamper detected."""
        with tempfile.TemporaryDirectory() as td:
            store, _ = make_v3_store(td, "views-rt")
            set_root(str(store))
            commit_events_locked([
                {
                    "type": "equipment.created" if False else "entity.created",
                    "subject": "equipment.b-101",
                    "role": "contributor",
                    "actor": "des-agent",
                    "rationale": "Create blower",
                    "status": "Preliminary",
                    "evidence": [{"kind": "statement", "ref": "pdb"}],
                    "payload": {
                        "kind": "equipment",
                        "title": "Centrifugal Blower B-101",
                        "data": {"fact_scope": "b-101", "design_pressure": {"v": 15, "unit": "psig"}},
                    },
                },
                {
                    "type": "requirement.defined",
                    "subject": "req.b101.p",
                    "role": "contributor",
                    "actor": "ext-agent",
                    "rationale": "Blower pressure limit",
                    "status": "Preliminary",
                    "evidence": [{"kind": "statement", "ref": "pdb"}],
                    "payload": {
                        "title": "Blower Discharge Pressure",
                        "refs": ["equipment.b-101"],
                        "data": {
                            "statement": "Blower discharge pressure shall not exceed 15 psig.",
                            "authority_level": "project_basis_of_design",
                            "verification_method": "analysis",
                            "rationale": "Suction boost basis",
                            "constraints": [{"target": "equipment.b-101", "field": "design_pressure", "op": "<=", "value": 15, "unit": "psig"}],
                        },
                    },
                },
            ])

            # Render all 3 views in JSON & Markdown before deleting materialized directories
            st1 = cached_state()
            md_spec1, j_spec1 = render_requirements_spec(st1, fmt="markdown")
            _, j_rtm1 = render_traceability_matrix(st1, fmt="json")
            _, j_ds1 = render_equipment_datasheet(st1, "equipment.b-101", fmt="json")

            spec_file = Path(td) / "spec.md"
            spec_file.write_text(md_spec1, encoding="utf-8")

            # FR-30 Anti-hoarding: attempting to register rendered view as authoritative document -> DENIED!
            with assertRejected(self, "FR-30.generated_view_not_authority") as ctx:
                commit_events_locked([{
                    "type": "entity.created",
                    "subject": "document.hoarded-spec",
                    "role": "contributor",
                    "actor": "des-agent",
                    "rationale": "Try to hoard generated view",
                    "status": "Preliminary",
                    "evidence": [{"kind": "document", "ref": str(spec_file)}],
                    "payload": {"kind": "document", "title": "Hoarded Spec", "data": {"source_path": str(spec_file)}},
                }])
            self.assertIn("FR-30.generated_view_not_authority", str(ctx.exception))

            # Tamper detection on stamp
            tampered = dict(j_spec1["stamp"])
            tampered["state_hash"] = "sha256:0000000000000000"
            self.assertEqual(verify_stamp(st1, tampered)["status"], "TAMPERED")

            # Round-trip lossless regeneration: wipe materialized folders, re-materialize from event log, compare 100%!
            for sub in ("entities", "input-sets", "bindings", "views", "projections"):
                p = store / sub
                if p.exists():
                    shutil.rmtree(p)
            set_root(str(store))
            st2 = cached_state()
            materialize(st2)
            _, j_spec2 = render_requirements_spec(st2, fmt="json")
            _, j_rtm2 = render_traceability_matrix(st2, fmt="json")
            _, j_ds2 = render_equipment_datasheet(st2, "equipment.b-101", fmt="json")

            self.assertEqual(j_spec1["requirements"], j_spec2["requirements"])
            self.assertEqual(j_rtm1["rows"], j_rtm2["rows"])
            self.assertEqual(j_ds1["fields"], j_ds2["fields"])
            self.assertEqual(j_spec1["stamp"]["state_hash"], j_spec2["stamp"]["state_hash"])
            self.assertEqual(verify_stamp(st2, spec_file)["status"], "FRESH")



class TestV3Slice1DefectFixes(unittest.TestCase):
    """Toy-fixture regression tests proving Slice 1 fix-round defects 1..7."""

    def tearDown(self):
        clear_principal_context()

    def _init_toy_v3_store(self):
        td = tempfile.mkdtemp(prefix="sot-v3-fix-")
        self.addCleanup(lambda: shutil.rmtree(td, ignore_errors=True))
        sdir, pfile = make_v3_store(td, name="toy-fix")
        set_root(str(sdir))
        return Path(td), sdir, pfile, "tok-owner"

    def _cli(self, sdir, *args, pfile=None, token=None):
        proc = run_cli(sdir, *args, principals_file=pfile, token=token)
        return proc.returncode, proc.stdout, proc.stderr

    def _register_text_rev(self, sdir, doc_id, rev, text, fname):
        fpath = sdir.parent / fname
        fpath.write_text(text, encoding="utf-8")
        code, out, err = self._cli(sdir, "source", "register", doc_id,
            "--file", str(fpath), "--rev", rev, "--role", "contributor",
        )
        self.assertEqual(code, 0, f"source register failed: {err}\n{out}")
        return fpath, parse_source_document(str(fpath))

    def _cp_for(self, parsed, doc_id, rev, section_sub, needle):
        for s in parsed["sections"]:
            if section_sub.lower() in s["name"].lower():
                for c in s["clauses"]:
                    if needle.lower() in c["quote"].lower():
                        return {
                            "doc_id": doc_id,
                            "revision": rev,
                            "section": s["name"],
                            "page": c["page"],
                            "line_start": c["line_start"],
                            "line_end": c["line_end"],
                            "quote": c["quote"],
                            "quote_sha256": sha256_text(c["quote"]),
                        }
        raise AssertionError(f"Clause not found: {needle!r} in {section_sub!r}")

    def test_defect1_source_diff_resolves_and_touches_open_clarification_queries(self):
        """Defect 1: source diff proposes closing resolved discrepancy & TBD queries and flags touched open queries."""
        _, sdir, _, _ = self._init_toy_v3_store()
        rev_a_txt = (
            "1. Process Specifications\n"
            "Maximum water content shall not exceed 30 lb/MMscf (633 ppmv).\n"
            "Dehydration equipment may be located indoors or outdoors per client preference.\n"
            "\n"
            "Table 1. Delivery Limits\n"
            "Maximum Water Content 30 lb/MMscf or 663 ppmv (limit).\n"
            "Minimum Injection Temperature To be supplied by permitting team.\n"
        )
        rev_b_txt = (
            "1. Process Specifications\n"
            "Maximum water content shall not exceed 30 lb/MMscf (633 ppmv).\n"
            "Dehydration equipment shall be located indoors in a heated building or shelter.\n"
            "\n"
            "Table 1. Delivery Limits\n"
            "Maximum Water Content 30 lb/MMscf or 633 ppmv (limit).\n"
            "Minimum Injection Temperature 40 °F.\n"
        )
        _, pa = self._register_text_rev(sdir, "document.toy-cq", "Rev A", rev_a_txt, "cq-a.txt")
        self._register_text_rev(sdir, "document.toy-cq", "Rev B", rev_b_txt, "cq-b.txt")

        cp_633 = self._cp_for(pa, "document.toy-cq", "Rev A", "Process Specifications", "633 ppmv")
        cp_663 = self._cp_for(pa, "document.toy-cq", "Rev A", "Table 1", "663 ppmv")
        cp_tbd = self._cp_for(pa, "document.toy-cq", "Rev A", "Table 1", "To be supplied")
        cp_loc = self._cp_for(pa, "document.toy-cq", "Rev A", "Process Specifications", "indoors or outdoors")

        set_root(str(sdir))
        commit_events_locked([
            {
                "type": "entity.created",
                "subject": "cq.toy.water-discrepancy",
                "role": "contributor",
                "actor": "extract-agent",
                "rationale": "Conflicting water ppmv values",
                "status": "Preliminary",
                "evidence": [{"kind": "statement", "ref": "rev-a"}],
                "payload": {
                    "kind": "clarification_query",
                    "title": "633 ppmv vs 663 ppmv discrepancy",
                    "data": {
                        "status": "open",
                        "clause_pointer": cp_633,
                        "conflicting_clause_pointer": cp_663,
                        "question": "Section 1 says 633 ppmv while Table 1 says 663 ppmv.",
                    },
                },
            },
            {
                "type": "entity.created",
                "subject": "cq.toy.min-temp-tbd",
                "role": "contributor",
                "actor": "extract-agent",
                "rationale": "TBD minimum temperature",
                "status": "Preliminary",
                "evidence": [{"kind": "statement", "ref": "rev-a"}],
                "payload": {
                    "kind": "clarification_query",
                    "title": "TBD minimum injection temperature",
                    "data": {
                        "status": "open",
                        "clause_pointer": cp_tbd,
                        "question": "Minimum injection temperature is TBD pending permitting.",
                    },
                },
            },
            {
                "type": "entity.created",
                "subject": "cq.toy.dehy-location",
                "role": "contributor",
                "actor": "extract-agent",
                "rationale": "Indoor vs outdoor preference",
                "status": "Preliminary",
                "evidence": [{"kind": "statement", "ref": "rev-a"}],
                "payload": {
                    "kind": "clarification_query",
                    "title": "Indoor vs outdoor dehydration placement",
                    "data": {
                        "status": "open",
                        "clause_pointer": cp_loc,
                        "question": "Confirm indoor or outdoor placement.",
                    },
                },
            },
        ])

        code, out, err = self._cli(sdir, "source", "diff", "document.toy-cq", "--from", "Rev A", "--to", "Rev B",
            "--record", "--role", "contributor",
        )
        self.assertEqual(code, 0, f"source diff failed: {err}\n{out}")
        rep = json.loads(out)

        closures = {u["query_id"]: u for u in rep["proposed_query_closures"]}
        self.assertIn("cq.toy.water-discrepancy", closures)
        self.assertEqual(closures["cq.toy.water-discrepancy"]["resolution_kind"], "discrepancy_resolved")
        self.assertEqual(closures["cq.toy.water-discrepancy"]["evidence_clause_pointer"]["revision"], "Rev B")

        self.assertIn("cq.toy.min-temp-tbd", closures)
        self.assertEqual(closures["cq.toy.min-temp-tbd"]["resolution_kind"], "tbd_filled")
        self.assertIn("40", closures["cq.toy.min-temp-tbd"]["evidence_clause_pointer"]["quote"])

        all_updates = {u["query_id"]: u for u in rep["clarification_query_updates"]}
        self.assertIn("cq.toy.dehy-location", all_updates)
        self.assertEqual(all_updates["cq.toy.dehy-location"]["action"], "review_open_clarification_query")

        # Governance check: queries stay open until explicitly closed through the gate
        set_root(str(sdir))
        st = cached_state()
        for qid in ("cq.toy.water-discrepancy", "cq.toy.min-temp-tbd", "cq.toy.dehy-location"):
            self.assertEqual(st["entities"][qid]["data"]["status"], "open")
        self.assertIn("proposed_closure", st["entities"]["cq.toy.water-discrepancy"]["data"]["v3_flags"])

    def test_defect2_unit_change_matched_with_normalization_not_delete_and_new(self):
        """Defect 2: °F -> °C unit changes (equivalent and non-equivalent) match the same requirement with SI normalization."""
        _, sdir, _, _ = self._init_toy_v3_store()
        rev_a_txt = (
            "1. Thermal Basis\n"
            "The design inlet gas temperature shall be 80 °F at normal operating conditions.\n"
            "Maximum pipeline inlet temperature shall not exceed 120 °F.\n"
        )
        rev_b_txt = (
            "1. Thermal Basis\n"
            "The design inlet gas temperature shall be 26.7 °C at normal operating conditions.\n"
            "Maximum pipeline inlet temperature shall not exceed 60 °C.\n"
        )
        _, pa = self._register_text_rev(sdir, "document.toy-unit", "Rev A", rev_a_txt, "unit-a.txt")
        self._register_text_rev(sdir, "document.toy-unit", "Rev B", rev_b_txt, "unit-b.txt")

        cp_inlet = self._cp_for(pa, "document.toy-unit", "Rev A", "Thermal Basis", "80 °F")
        cp_max = self._cp_for(pa, "document.toy-unit", "Rev A", "Thermal Basis", "120 °F")
        set_root(str(sdir))
        commit_events_locked([
            {
                "type": "requirement.defined",
                "subject": "req.toy.inlet-temp",
                "role": "contributor",
                "actor": "agent",
                "rationale": "Inlet gas temperature basis",
                "status": "Preliminary",
                "evidence": [{"kind": "statement", "ref": "rev-a"}],
                "payload": {
                    "title": "Inlet gas temperature",
                    "data": {
                        "statement": "Design inlet gas temperature shall be 80 °F.",
                        "verification_method": "analysis",
                        "rationale": "Thermal basis",
                        "clause_pointer": cp_inlet,
                        "constraints": [{"field": "inlet_temp", "op": "==", "value": 80, "unit": "degF"}],
                    },
                },
            },
            {
                "type": "requirement.defined",
                "subject": "req.toy.max-temp",
                "role": "contributor",
                "actor": "agent",
                "rationale": "Pipeline inlet temperature limit",
                "status": "Preliminary",
                "evidence": [{"kind": "statement", "ref": "rev-a"}],
                "payload": {
                    "title": "Max pipeline inlet temperature",
                    "data": {
                        "statement": "Maximum pipeline inlet temperature shall not exceed 120 °F.",
                        "verification_method": "analysis",
                        "rationale": "Coating protection",
                        "clause_pointer": cp_max,
                        "constraints": [{"field": "max_inlet_temp", "op": "<=", "value": 120, "unit": "degF"}],
                    },
                },
            },
        ])

        rep = diff_source_revisions(cached_state(), "document.toy-unit", "Rev A", "Rev B")
        self.assertEqual(rep["deleted_clauses"], [])
        self.assertEqual(rep["uncovered_clauses"], [])
        by_id = {c["req_id"]: c for c in rep["changed_requirements"]}
        self.assertEqual(set(by_id.keys()), {"req.toy.inlet-temp", "req.toy.max-temp"})

        self.assertTrue(by_id["req.toy.inlet-temp"]["unit_change"])
        self.assertTrue(by_id["req.toy.inlet-temp"]["numerically_equivalent"])
        self.assertEqual(by_id["req.toy.inlet-temp"]["reason"], "unit_change_equivalent")
        self.assertFalse(by_id["req.toy.inlet-temp"]["scope_or_threshold_changed"])

        self.assertTrue(by_id["req.toy.max-temp"]["unit_change"])
        self.assertFalse(by_id["req.toy.max-temp"]["numerically_equivalent"])
        self.assertEqual(by_id["req.toy.max-temp"]["reason"], "value_and_unit_change")
        self.assertTrue(by_id["req.toy.max-temp"]["scope_or_threshold_changed"])

    def test_defect3_quote_granularity_neighbor_isolation_and_reword_detection(self):
        """Defect 3: narrow quotes isolate unchanged neighbors; synonym rewords are non-substantive and not suspect; modal shifts are substantive."""
        _, sdir, _, _ = self._init_toy_v3_store()
        rev_a_txt = (
            "1. Design Basis\n"
            "The booster compressor shall deliver CO2 at 1500 psig maximum. The suction drum shall be carbon steel.\n"
            "Instrument air shall be supplied dry at 100 psig without oil carryover.\n"
            "Relief valve shall open at 200 psig.\n"
        )
        rev_b_txt = (
            "1. Design Basis\n"
            "The booster compressor shall deliver CO2 at 1650 psig maximum. The suction drum shall be carbon steel.\n"
            "Plant instrument air shall be provided moisture-free at 100 psig without lubricant entrainment.\n"
            "Relief valve should open at 200 psig.\n"
        )
        _, pa = self._register_text_rev(sdir, "document.toy-gran", "Rev A", rev_a_txt, "gran-a.txt")
        self._register_text_rev(sdir, "document.toy-gran", "Rev B", rev_b_txt, "gran-b.txt")

        cp_a = self._cp_for(pa, "document.toy-gran", "Rev A", "Design Basis", "1500 psig")
        cp_b = self._cp_for(pa, "document.toy-gran", "Rev A", "Design Basis", "suction drum")
        cp_rw = self._cp_for(pa, "document.toy-gran", "Rev A", "Design Basis", "Instrument air")
        cp_mod = self._cp_for(pa, "document.toy-gran", "Rev A", "Design Basis", "200 psig")
        self.assertNotEqual(cp_a["quote"], cp_b["quote"])

        set_root(str(sdir))
        req_defs = [
            ("req.toy.neighbor-a", cp_a, "Booster compressor shall deliver CO2 at 1500 psig.", [{"target": "equipment.toy-unit", "field": "p", "op": "<=", "value": {"v": 1500, "unit": "psig"}}]),
            ("req.toy.neighbor-b", cp_b, "Suction drum shall be carbon steel.", []),
            ("req.toy.reword", cp_rw, "Instrument air shall be dry at 100 psig without oil.", [{"target": "equipment.toy-unit", "field": "ia_p", "op": "==", "value": {"v": 100, "unit": "psig"}}]),
            ("req.toy.modal-shift", cp_mod, "Relief valve shall open at 200 psig.", [{"target": "equipment.toy-unit", "field": "relief_p", "op": "<=", "value": {"v": 200, "unit": "psig"}}]),
        ]
        commit_events_locked([
            {
                "type": "entity.created",
                "subject": "equipment.toy-unit",
                "role": "contributor",
                "actor": "agent",
                "rationale": "Toy unit for verification",
                "status": "Preliminary",
                "evidence": [{"kind": "statement", "ref": "rev-a"}],
                "payload": {
                    "kind": "equipment",
                    "title": "Toy Booster Unit",
                    "data": {
                        "p": {"v": 1450, "unit": "psig"},
                        "ia_p": {"v": 100, "unit": "psig"},
                        "relief_p": {"v": 195, "unit": "psig"},
                    },
                },
            },
            *[
                {
                    "type": "requirement.defined",
                    "subject": rid,
                    "role": "contributor",
                    "actor": "agent",
                    "rationale": "Extract",
                    "status": "Preliminary",
                    "evidence": [{"kind": "statement", "ref": "rev-a"}],
                    "payload": {
                        "title": rid,
                        "data": {
                            "statement": stmt,
                            "verification_method": "analysis" if cstr else "inspection",
                            "verification_plan": [{"id": f"plan.{rid}", "method": "analysis" if cstr else "inspection", "criteria": "all"}],
                            "rationale": "Test requirement",
                            "target": "equipment.toy-unit",
                            "clause_pointer": cp,
                            "constraints": cstr,
                            **({} if cstr else {"acceptance_criterion": "Material certificate confirms carbon steel."}),
                        },
                    },
                }
                for rid, cp, stmt, cstr in req_defs
            ],
            {
                "type": "entity.created",
                "subject": "document.toy-insp",
                "role": "reviewer",
                "actor": "insp-author",
                "rationale": "Inspection record",
                "status": "Preliminary",
                "evidence": [{"kind": "document", "ref": "insp-01"}],
                "payload": {
                    "kind": "document",
                    "title": "Inspection Report",
                    "refs": ["req.toy.neighbor-b"],
                    "data": {
                        "record_type": "inspection",
                        "result": "pass",
                        "requirements": ["req.toy.neighbor-b"],
                        "inspected_item": "equipment.toy-unit",
                        "revision": 1,
                        "findings": "Conforms",
                        "report_id": "INSP-GRAN",
                    },
                },
            },
        ])
        set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="verifier", role="reviewer")
        commit_events_locked([
            {
                "type": "vv.recorded",
                "subject": rid,
                "role": "reviewer",
                "actor": "verifier",
                "rationale": "Verify",
                "status": "Preliminary",
                "evidence": [{"kind": "document", "ref": "document.toy-insp"}],
                "payload": {
                    "plan_id": f"plan.{rid}",
                    "result": "pass",
                    "method": "analysis" if cstr else "inspection",
                    "evidence": [{"kind": "predicate", "ref": rid}] if cstr else [{"kind": "inspection", "ref": "document.toy-insp"}],
                },
            }
            for rid, _, _, cstr in req_defs
        ])
        clear_principal_context()

        rep = diff_source_revisions(cached_state(), "document.toy-gran", "Rev A", "Rev B")
        changed_ids = {c["req_id"] for c in rep["changed_requirements"]}
        self.assertEqual(changed_ids, {"req.toy.neighbor-a", "req.toy.modal-shift"})
        self.assertIn("req.toy.neighbor-b", rep["unchanged_requirements"])

        cosmetic_by_id = {c["req_id"]: c for c in rep["cosmetic_edits"]}
        self.assertIn("req.toy.reword", cosmetic_by_id)
        self.assertEqual(cosmetic_by_id["req.toy.reword"]["classification"], "reword")
        self.assertFalse(cosmetic_by_id["req.toy.reword"]["substantive"])

        suspect_reqs = {sp["requirement"] for sp in rep["suspect_proofs"]}
        self.assertEqual(suspect_reqs, {"req.toy.neighbor-a", "req.toy.modal-shift"})
        self.assertNotIn("req.toy.neighbor-b", suspect_reqs)
        self.assertNotIn("req.toy.reword", suspect_reqs)

    def test_defect4_moved_clause_updates_pointer_not_substantive_not_suspect(self):
        """Defect 4: identical obligation moved to a new section is classified as moved, updates pointer, not substantive, not suspect."""
        _, sdir, _, _ = self._init_toy_v3_store()
        rev_a_txt = (
            "1. Process Operating Basis\n"
            "The booster compressor shall deliver CO2 at 1500 psig.\n"
            "Major rotating equipment shall not be spared.\n"
            "\n"
            "2. Reliability\n"
            "Cooling water pumps shall be spared.\n"
        )
        rev_b_txt = (
            "1. Process Operating Basis\n"
            "The booster compressor shall deliver CO2 at 1500 psig.\n"
            "\n"
            "2. Reliability\n"
            "Cooling water pumps shall be spared.\n"
            "Major rotating equipment shall not be spared.\n"
        )
        _, pa = self._register_text_rev(sdir, "document.toy-move", "Rev A", rev_a_txt, "move-a.txt")
        self._register_text_rev(sdir, "document.toy-move", "Rev B", rev_b_txt, "move-b.txt")

        cp_sp = self._cp_for(pa, "document.toy-move", "Rev A", "Process Operating Basis", "shall not be spared")
        set_root(str(sdir))
        commit_events_locked([
            {
                "type": "entity.created",
                "subject": "equipment.toy-unit",
                "role": "contributor",
                "actor": "agent",
                "rationale": "Toy unit",
                "status": "Preliminary",
                "evidence": [{"kind": "statement", "ref": "rev-a"}],
                "payload": {"kind": "equipment", "title": "Toy Unit", "data": {}},
            },
            {
                "type": "requirement.defined",
                "subject": "req.toy.sparing",
                "role": "contributor",
                "actor": "agent",
                "rationale": "Single-train basis",
                "status": "Preliminary",
                "evidence": [{"kind": "statement", "ref": "rev-a"}],
                "payload": {
                    "title": "No major sparing",
                    "data": {
                        "statement": "Major rotating equipment shall not be spared.",
                        "verification_method": "inspection",
                        "verification_plan": [{"id": "plan.sparing", "method": "inspection", "criteria": "all"}],
                        "rationale": "Capital cost basis",
                        "acceptance_criterion": "Equipment list shows single unspared compressor.",
                        "clause_pointer": cp_sp,
                    },
                },
            },
            {
                "type": "entity.created",
                "subject": "document.toy-insp-move",
                "role": "reviewer",
                "actor": "insp-author",
                "rationale": "Inspection record",
                "status": "Preliminary",
                "evidence": [{"kind": "document", "ref": "insp-move"}],
                "payload": {
                    "kind": "document",
                    "title": "Inspection Report",
                    "refs": ["req.toy.sparing"],
                    "data": {
                        "record_type": "inspection",
                        "result": "pass",
                        "requirements": ["req.toy.sparing"],
                        "inspected_item": "equipment.toy-unit",
                        "revision": 1,
                        "findings": "Single unspared train verified",
                        "report_id": "INSP-MOVE",
                    },
                },
            },
        ])
        set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="verifier", role="reviewer")
        commit_events_locked([
            {
                "type": "vv.recorded",
                "subject": "req.toy.sparing",
                "role": "reviewer",
                "actor": "verifier",
                "rationale": "Verified equipment list",
                "status": "Preliminary",
                "evidence": [{"kind": "document", "ref": "document.toy-insp-move"}],
                "payload": {
                    "plan_id": "plan.sparing",
                    "result": "pass",
                    "method": "inspection",
                    "evidence": [{"kind": "inspection", "ref": "document.toy-insp-move"}],
                },
            },
        ])
        clear_principal_context()

        code, out, err = self._cli(sdir, "source", "diff", "document.toy-move", "--from", "Rev A", "--to", "Rev B",
            "--record", "--role", "contributor",
        )
        self.assertEqual(code, 0, f"source diff failed: {err}\n{out}")
        rep = json.loads(out)
        self.assertEqual(rep["changed_requirements"], [])
        self.assertEqual(rep["deleted_clauses"], [])
        self.assertEqual(rep["uncovered_clauses"], [])
        self.assertEqual(rep["suspect_proofs"], [])
        self.assertEqual(len(rep["moved_clauses"]), 1)
        mv = rep["moved_clauses"][0]
        self.assertEqual(mv["req_id"], "req.toy.sparing")
        self.assertFalse(mv["substantive"])
        self.assertIn("Reliability", mv["to_section"])

        # Pointer updated in store and store validates strictly
        set_root(str(sdir))
        st = cached_state()
        new_cp = st["entities"]["req.toy.sparing"]["data"]["clause_pointer"]
        self.assertEqual(new_cp["revision"], "Rev B")
        self.assertIn("Reliability", new_cp["section"])
        vcode, _, verr = self._cli(sdir, "validate", "--strict")
        self.assertEqual(vcode, 0, f"validate --strict failed after move pointer update: {verr}")

    def test_defect5_source_register_rejects_stamped_generated_view(self):
        """Defect 5: source register and commit gate reject Markdown and JSON stamped generated views (FR-30)."""
        td, sdir, _, _ = self._init_toy_v3_store()
        md_view = td / "req-spec.md"
        json_view = td / "req-spec.json"

        code, _, err = self._cli(sdir, "view", "render-v3", "--class", "requirements_spec", "--format", "markdown", "-o", str(md_view),
        )
        self.assertEqual(code, 0, err)
        code, _, err = self._cli(sdir, "view", "render-v3", "--class", "requirements_spec", "--format", "json", "-o", str(json_view),
        )
        self.assertEqual(code, 0, err)

        for idx, vf in enumerate((md_view, json_view), 1):
            rc, out, serr = self._cli(sdir, "source", "register", f"document.hoarded-{idx}",
                "--file", str(vf), "--rev", "Rev A", "--role", "contributor",
            )
            assert_rejected_result(self, serr, "FR-30.generated_view_not_authority", returncode=rc)
            self.assertIn("FR-30.generated_view_not_authority", out + serr)

        # Also prove the commit gate rejects direct entity.created with revisions[*].source_path pointing to a stamped view
        set_root(str(sdir))
        with assertRejected(self, "FR-30.generated_view_not_authority") as ctx:
            commit_events_locked([{
                "type": "entity.created",
                "subject": "document.hoarded-direct",
                "role": "contributor",
                "actor": "agent",
                "rationale": "Try bypassing CLI",
                "status": "Preliminary",
                "evidence": [{"kind": "statement", "ref": "test"}],
                "payload": {
                    "kind": "document",
                    "title": "Sneaky View",
                    "data": {"revisions": {"Rev A": {"source_path": str(md_view)}}},
                },
            }])
        self.assertIn("FR-30.generated_view_not_authority", str(ctx.exception))

    def test_defect6_req_delete_requires_token_bound_human_and_tombstone_immutable(self):
        """Defect 6: req delete requires token-bound human principal; tombstones are immutable (second delete rejected)."""
        _, sdir, pfile, token = self._init_toy_v3_store()
        set_root(str(sdir))
        commit_events_locked([{
            "type": "requirement.defined",
            "subject": "req.toy.del-target",
            "role": "contributor",
            "actor": "agent",
            "rationale": "Initial requirement",
            "status": "Preliminary",
            "evidence": [{"kind": "statement", "ref": "rev-a"}],
            "payload": {
                "title": "Delete Target",
                "data": {
                    "statement": "Strainer shall be installed at suction.",
                    "verification_method": "inspection",
                    "rationale": "Startup protection",
                    "acceptance_criterion": "Strainer shown on P&ID.",
                },
            },
        }])

        # 1. Agent (no human token) cannot delete
        rc, out, err = self._cli(sdir, "req", "delete", "req.toy.del-target", "--reason", "Agent trying to delete", "--role", "admin",
        )
        assert_rejected_result(self, err, "FR-22.human_principal_required", returncode=rc)
        self.assertTrue(
            "FR-33.agent_cannot_delete_requirement" in (out + err) or "token_bound_human" in (out + err) or "human" in (out + err).lower(),
            f"unexpected error: {out} {err}",
        )

        # 2. Token-bound human succeeds once
        rc, out, err = self._cli(sdir, "req", "delete", "req.toy.del-target", "--reason", "Removed in Rev B", "--role", "admin", pfile=pfile, token=token)
        self.assertEqual(rc, 0, f"human req delete failed: {err}\n{out}")

        # 3. Second delete on already-tombstoned requirement is rejected
        rc2, out2, err2 = self._cli(sdir, "req", "delete", "req.toy.del-target", "--reason", "Duplicate delete attempt", "--role", "admin", pfile=pfile, token=token)
        assert_rejected_result(self, err2, "INV-11.tombstone_immutable", returncode=rc2)
        self.assertIn("INV-11.tombstone_immutable", out2 + err2)

    def test_defect7_impact_document_traverses_clause_pointer_citations(self):
        """Defect 7: impact <document> traverses clause_pointer citations so citing requirements appear."""
        _, sdir, _, _ = self._init_toy_v3_store()
        rev_a_txt = (
            "1. Process Operating Basis\n"
            "The booster compressor shall deliver CO2 at 1500 psig.\n"
        )
        _, pa = self._register_text_rev(sdir, "document.toy-imp", "Rev A", rev_a_txt, "imp-a.txt")
        cp = self._cp_for(pa, "document.toy-imp", "Rev A", "Process Operating Basis", "1500 psig")
        set_root(str(sdir))
        commit_events_locked([{
            "type": "requirement.defined",
            "subject": "req.toy.cited",
            "role": "contributor",
            "actor": "agent",
            "rationale": "Cites document only via clause_pointer",
            "status": "Preliminary",
            "evidence": [{"kind": "statement", "ref": "rev-a"}],
            "payload": {
                "title": "Cited Requirement",
                "data": {
                    "statement": "The booster compressor shall deliver CO2 at 1500 psig.",
                    "verification_method": "analysis",
                    "rationale": "Delivery basis",
                    "clause_pointer": cp,
                    "constraints": [{"field": "p", "op": "<=", "value": 1500, "unit": "psig"}],
                },
            },
        }])

        code, out, err = self._cli(sdir, "impact", "document.toy-imp", "--json")
        self.assertEqual(code, 0, f"impact failed: {err}\n{out}")
        imp = json.loads(out)
        req_map = {r["id"]: r for r in imp["requirements"]}
        self.assertIn("req.toy.cited", req_map)
        self.assertIn("clause_pointer:document.toy-imp@Rev A", req_map["req.toy.cited"]["relations"])


if __name__ == "__main__":
    unittest.main()
