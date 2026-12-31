"""Comprehensive tests for clean-room read-path & ingestion gap fixes (FR-02, FR-03, FR-04, FR-05, FR-13, FR-18, QA-02, QA-03, QA-05, QA-06)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOT = str(REPO / "sot.py")
sys.path.insert(0, str(REPO))

from sot_pkg import quantities as Q
from sot_pkg.core import set_root, load_events
from sot_pkg.idempotency import IdempotencyConflictError, check_tx_id_events, event_payload_hash


try:  # noqa: E402
    from tests.rejection_helpers import assertRejected, assert_rejected_result
except ModuleNotFoundError as _test_import_error:
    if _test_import_error.name not in ('tests', 'tests.rejection_helpers'):
        raise
    from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_sot(root: Path, *args: str, check: bool = True):
    proc = subprocess.run(
        [sys.executable, SOT, "--root", str(root), *args],
        capture_output=True,
        text=True,
    )
    if check and proc.returncode != 0:
        raise AssertionError(f"sot.py {' '.join(args)} failed (rc={proc.returncode}):\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}")
    out = None
    if proc.stdout.strip():
        try:
            out = json.loads(proc.stdout)
        except json.JSONDecodeError:
            out = proc.stdout
    return proc.returncode, out, proc.stderr


class TestCleanRoomReads(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "store"
        subprocess.run(
            [sys.executable, SOT, "init", str(self.root), "--domain", "process", "--title", "CR Reads Test"],
            capture_output=True, text=True, check=True,
        )

    def tearDown(self):
        self.tmp.cleanup()

    def _create(self, eid, kind, title, data, field_provenance=None, tx_id=None):
        payload = {"kind": kind, "title": title, "data": data}
        if field_provenance is not None:
            payload["field_provenance"] = field_provenance
        args = [
            "propose", "--type", "entity.created", "--subject", eid,
            "--role", "admin", "--rationale", f"Create {eid}",
            "--evidence", "document:K02",
            "--payload", json.dumps(payload),
        ]
        if tx_id:
            args += ["--tx-id", tx_id]
        _, out, _ = run_sot(self.root, *args)
        return out

    # ------------------------------------------------------------------ FR-04: Units & Verbatim
    def test_fr04_concentration_power_pressure_and_verbatim(self):
        # Mole, mass, and volume fractions are strictly separate dimensions
        self.assertEqual(Q.resolve_unit("mol%")["dimension"], "mole_fraction")
        self.assertEqual(Q.resolve_unit("ppm_mol")["dimension"], "mole_fraction")
        self.assertEqual(Q.resolve_unit("wt%")["dimension"], "mass_fraction")
        self.assertEqual(Q.resolve_unit("ppmw")["dimension"], "mass_fraction")
        self.assertEqual(Q.resolve_unit("vol%")["dimension"], "volume_fraction")
        self.assertEqual(Q.resolve_unit("ppmv")["dimension"], "volume_fraction")

        # Within-dimension conversions work
        c_mol = Q.convert_quantity({"v": 1.0, "unit": "mol%"}, "ppm_mol")
        self.assertAlmostEqual(c_mol["v"], 10000.0, places=5)
        c_wt = Q.convert_quantity({"v": 0.5, "unit": "wt%"}, "ppmw")
        self.assertAlmostEqual(c_wt["v"], 5000.0, places=5)
        c_vol = Q.convert_quantity({"v": 50.0, "unit": "ppmv"}, "vol%")
        self.assertAlmostEqual(c_vol["v"], 0.005, places=6)

        # Cross-dimension conversions fail
        with assertRejected(self, "RULE.cannot_convert", exc_type=Q.DimensionMismatchError):
            Q.convert_quantity({"v": 96.0, "unit": "mol%"}, "wt%")
        with assertRejected(self, "RULE.cannot_convert", exc_type=Q.DimensionMismatchError):
            Q.convert_quantity({"v": 50.0, "unit": "ppmv"}, "ppmw")
        with assertRejected(self, "RULE.cannot_convert", exc_type=Q.DimensionMismatchError):
            Q.convert_quantity({"v": 1.0, "unit": "mol%"}, "vol%")

        # Electrical vs thermal power are distinct
        self.assertEqual(Q.resolve_unit("MWe")["dimension"], "electrical_power")
        self.assertEqual(Q.resolve_unit("MWth")["dimension"], "thermal_power")
        c_el = Q.convert_quantity({"v": 426.0, "unit": "MWe"}, "kWe")
        self.assertAlmostEqual(c_el["v"], 426000.0, places=3)
        c_th = Q.convert_quantity({"v": 1000.0, "unit": "MWth"}, "kWth")
        self.assertAlmostEqual(c_th["v"], 1000000.0, places=3)
        with assertRejected(self, "RULE.cannot_convert", exc_type=Q.DimensionMismatchError):
            Q.convert_quantity({"v": 426.0, "unit": "MWe"}, "MWth")

        # barg vs bara distinct (and aliases 'bar g' / 'bar a' resolve cleanly)
        self.assertEqual(Q.resolve_unit("bar g")["ref"], "gauge")
        self.assertEqual(Q.resolve_unit("bar a")["ref"], "absolute")
        with assertRejected(self, "RULE.cannot_convert_between_gauge_absolute_pressure_without", exc_type=Q.UnitConversionError):
            Q.convert_quantity({"v": 182.0, "unit": "barg"}, "bara")

        # Verbatim source string preserved and surfaced on normalized read
        self._create("plant.wr", "system", "White Rose Plant", {
            "net_output": {"v": 426, "unit": "MWe", "verbatim": "426 MWe (net)"},
            "co2_purity": {"v": 96.0, "unit": "mol%", "verbatim": ">= 96 mol%"},
        })
        _, rd, _ = run_sot(self.root, "read", "plant.wr", "--normalized")
        res = rd["result"]
        self.assertEqual(res["data"]["net_output"]["verbatim"], "426 MWe (net)")
        self.assertEqual(res["normalized_si"]["net_output"]["verbatim"], "426 MWe (net)")
        self.assertEqual(res["normalized_si"]["net_output"]["dimension"], "electrical_power")
        self.assertEqual(res["normalized_si"]["co2_purity"]["dimension"], "mole_fraction")

    # ------------------------------------------------------------------ FR-03: Inline Caveats
    def test_fr03_inline_caveats_on_reads_and_queries(self):
        self._create(
            "pipe.offshore", "system", "Offshore Pipeline",
            {"maop": {"v": 235, "unit": "barg", "verbatim": "235 barg (Note 1)"}},
            field_provenance={
                "maop": {
                    "kind": "sourced",
                    "sources": [{"document": "K02", "table": "Table 4.12"}],
                    "caveats": [
                        {
                            "text": "Applies only to uprated Phase 2 offshore section",
                            "source_ref": "K02 Table 4.12 Note 1",
                            "footnote_id": "Note 1",
                            "modifies_basis": True,
                        },
                        "Subject to subsea valve pressure class upgrade",
                    ],
                }
            },
        )
        _, rd, _ = run_sot(self.root, "read", "pipe.offshore")
        res = rd["result"]
        self.assertIn("field_caveats", res)
        self.assertEqual(len(res["field_caveats"]["maop"]), 2)
        self.assertEqual(res["field_caveats"]["maop"][0]["footnote_id"], "Note 1")
        self.assertTrue(res["field_caveats"]["maop"][0]["modifies_basis"])
        self.assertEqual(res["field_caveats"]["maop"][1]["text"], "Subject to subsea valve pressure class upgrade")

        # Bulk query also includes inline field_caveats without separate read
        _, qd, _ = run_sot(self.root, "query", "--kind", "entity")
        matched = [it for it in qd["items"] if it["id"] == "pipe.offshore"][0]
        self.assertIn("field_caveats", matched)
        self.assertEqual(len(matched["field_caveats"]["maop"]), 2)

    # ------------------------------------------------------------------ FR-05: Entity Aliases & Typo Resolution
    def test_fr05_entity_aliases_and_typo_resolution(self):
        self._create("site.barmston", "site", "Barmston Terminal", {
            "aliases": ["Barmston", "TP-13", "Terminal Point 13"],
            "pressure_rating_barg": 235,
        })
        # Add another alias via CLI
        _, aout, _ = run_sot(
            self.root, "alias", "add", "site.barmston", "Barmston Pumping Station",
            "--role", "admin", "--rationale", "Add contractor alias",
        )
        self.assertIn("Barmston Pumping Station", aout["aliases"])

        # Exact alias read
        _, rd1, _ = run_sot(self.root, "read", "TP-13")
        self.assertEqual(rd1["result"]["id"], "site.barmston")
        self.assertEqual(rd1["result"]["resolved_from_alias"]["match_type"], "exact_alias")
        self.assertEqual(rd1["result"]["resolved_from_alias"]["input"], "TP-13")

        # Typo read: Bramston -> Barmston
        _, rd2, _ = run_sot(self.root, "read", "Bramston")
        self.assertEqual(rd2["result"]["id"], "site.barmston")
        self.assertEqual(rd2["result"]["resolved_from_alias"]["match_type"], "typo_fuzzy")
        self.assertEqual(rd2["result"]["resolved_from_alias"]["edit_distance"], 1)

        # CLI alias resolve & list
        _, rslv, _ = run_sot(self.root, "alias", "resolve", "Bramston")
        self.assertTrue(rslv["found"])
        self.assertEqual(rslv["canonical_id"], "site.barmston")
        _, lst, _ = run_sot(self.root, "alias", "list", "site.barmston")
        self.assertIn("TP-13", lst["aliases"])

    # ------------------------------------------------------------------ FR-02: Context-Qualified Values
    def test_fr02_context_qualified_values(self):
        self._create("pipe.export", "system", "CO2 Export Pipeline", {"diameter_mm": 610})
        run_sot(
            self.root, "context-write", "pipe.export", "operating_pressure",
            "--context", "mode=normal,case=initial_maop,period=Year 1",
            "--value", json.dumps({"v": 182, "unit": "barg", "verbatim": "182 barg"}),
            "--caveats", json.dumps([{"text": "Initial MAOP before uprating", "footnote_id": "N1"}]),
            "--role", "admin", "--rationale", "Record Year 1 normal operating pressure",
        )
        run_sot(
            self.root, "context-write", "pipe.export", "operating_pressure",
            "--context", "mode=upset,case=uprated_mip,period=post-Year 10",
            "--value", json.dumps({"v": 250.5, "unit": "barg", "verbatim": "250.5 barg"}),
            "--role", "admin", "--rationale", "Record post-Year 10 uprated MIP",
        )

        # Unfiltered read returns ALL qualified slots
        _, rd_all, _ = run_sot(self.root, "read", "pipe.export")
        slots = rd_all["result"]["data"]["operating_pressure"]["$context_values"]
        self.assertEqual(len(slots), 2)
        self.assertEqual(rd_all["result"]["context_fields_summary"]["operating_pressure"]["slot_count"], 2)
        # Caveat from context slot is surfaced inline
        self.assertIn("operating_pressure", rd_all["result"]["field_caveats"])

        # Filtered read returns only matching slot
        _, rd_filt, _ = run_sot(self.root, "read", "pipe.export", "--context", "mode=normal,period=Year 1")
        fslots = rd_filt["result"]["data"]["operating_pressure"]["$context_values"]
        self.assertEqual(len(fslots), 1)
        self.assertEqual(fslots[0]["value"]["v"], 182)

    # ------------------------------------------------------------------ FR-13, FR-18, QA-03, QA-05: Status Flags & Coverage
    def test_fr13_fr18_qa03_qa05_status_flags_and_page_coverage(self):
        # 1. Document with per-page coverage including unparsed_image_only
        self._create("doc.k31", "document", "K31 P&ID Set", {"revision": "A"})
        _, cov_out, _ = run_sot(
            self.root, "artifact-coverage", "record", "doc.k31",
            "--pages-json", json.dumps([
                {"page": 1, "state": "text_parsed", "confidence": 0.98, "linked_entities": ["equip.hipps"]},
                {"page": 2, "state": "table_parsed", "confidence": 0.92},
                {"page": 3, "state": "visual_parsed", "confidence": 0.85},
                {"page": 4, "state": "unparsed_image_only", "notes": "Scanned P&ID sheet not OCRd"},
            ]),
            "--role", "admin", "--rationale", "Record K31 page coverage",
        )
        self.assertEqual(cov_out["summary"]["total_pages"], 4)
        self.assertEqual(cov_out["summary"]["unparsed_pages"], [4])
        self.assertTrue(cov_out["summary"]["has_unparsed"])

        # Reading doc.k31 surfaces unparsed_artifact_pages warning
        _, doc_rd, _ = run_sot(self.root, "read", "doc.k31")
        doc_codes = [w["code"] for w in doc_rd["result"]["coverage_warnings"]]
        self.assertIn("unparsed_artifact_pages", doc_codes)
        self.assertEqual(doc_rd["result"]["page_coverage_summary"]["unparsed_pages"], [4])

        # 2. Entity referencing doc.k31@A + held + conflicted + absent field + superseded
        self._create(
            "equip.hipps", "system", "HIPPS Valve",
            {
                "trip_barg": 200,
                "valve_cv": {"$absent": "unextracted"},
                "hold": {"state": "open", "reason": "SIL 3 verification pending"},
                "superseded_by": "equip.hipps_v2",
            },
            field_provenance={
                "trip_barg": {
                    "kind": "conflicted",
                    "sources": [{"document": "doc.k31", "revision": "A"}],
                    "competing": [{"value": 235, "source": "K05 p.30"}],
                }
            },
        )
        # Advance doc.k31 to revision B -> makes equip.hipps.trip_barg STALE!
        run_sot(
            self.root, "propose", "--type", "entity.revised", "--subject", "doc.k31",
            "--role", "admin", "--rationale", "Revise K31 to Rev B",
            "--evidence", "document:K31-RevB",
            "--data", json.dumps({"revision": "B"}),
        )
        _, erd, _ = run_sot(self.root, "read", "equip.hipps")
        res = erd["result"]
        for expected_flag in ("stale", "conflicted", "held", "superseded"):
            self.assertIn(expected_flag, res["status_flags"], f"missing flag {expected_flag}: {res['status_flags']}")
        self.assertIn("stale", res["field_status_flags"]["trip_barg"])
        self.assertIn("conflicted", res["field_status_flags"]["trip_barg"])
        w_codes = [w["code"] for w in res["coverage_warnings"]]
        self.assertIn("source_document_partial_coverage", w_codes)
        self.assertIn("absent_fields_present", w_codes)
        self.assertIn("entity_held", w_codes)
        self.assertIn("active_conflict", w_codes)

        # 3. Candidate-only flag
        self._create("equip.cand", "system", "Candidate Pump", {"head_m": {"$candidates": [{"value": 42, "status": "unconfirmed"}]}})
        _, crd, _ = run_sot(self.root, "read", "equip.cand")
        self.assertIn("candidate-only", crd["result"]["status_flags"])
        self.assertIn("candidate_only_fields", [w["code"] for w in crd["result"]["coverage_warnings"]])

    # ------------------------------------------------------------------ QA-02: Durable Workspace Checkpoints
    def test_qa02_workspace_checkpoints_save_and_resume(self):
        self._create("equip.p101", "system", "Pump P-101", {"flow_m3_h": 120})
        _, saved, _ = run_sot(
            self.root, "workspace", "save", "ws.pid_k31",
            "--role", "admin", "--agent", "ingest-agent-1",
            "--task", "Ingest K31 P&ID sheets 1-8",
            "--verified", "equip.p101",
            "--pending-json", json.dumps([{"sheet": 4, "status": "pending"}]),
            "--blockers-json", json.dumps(["Sheet 6 image-only"]),
            "--notes-json", json.dumps({"last_page": 3}),
        )
        self.assertEqual(saved["checkpoint"]["version"], 1)
        self.assertEqual(saved["checkpoint"]["verified_fact_ids"], ["equip.p101"])

        # Advance store after checkpoint
        self._create("equip.p102", "system", "Pump P-102", {"flow_m3_h": 150})

        # Fresh agent resumes in 1 call with automatic delta
        _, resumed, _ = run_sot(self.root, "workspace", "resume", "ws.pid_k31")
        self.assertTrue(resumed["store_advanced"])
        self.assertEqual(resumed["checkpoint"]["task_summary"], "Ingest K31 P&ID sheets 1-8")
        self.assertEqual(resumed["checkpoint"]["open_blockers"], ["Sheet 6 image-only"])
        changed_ids = [e["id"] for e in resumed["delta_since_checkpoint"]["changed_entities"]]
        self.assertIn("equip.p102", changed_ids)

        # List & delete
        _, listed, _ = run_sot(self.root, "workspace", "list")
        self.assertEqual(listed["count"], 1)
        _, deleted, _ = run_sot(self.root, "workspace", "delete", "ws.pid_k31")
        self.assertTrue(deleted["deleted"])

    # ------------------------------------------------------------------ QA-06: tx_id Payload-Hash Idempotency
    def test_qa06_tx_id_payload_hash_across_mutations(self):
        self._create("equip.v101", "system", "Vessel V-101", {"vol_m3": 10}, tx_id="tx-v101-create")
        # Exact retry -> idempotent replay
        r_dup = self._create("equip.v101", "system", "Vessel V-101", {"vol_m3": 10}, tx_id="tx-v101-create")
        self.assertFalse(r_dup["appended"])
        self.assertTrue(r_dup["idempotent_replay"])

        # Same tx_id, same (type, subject), DIFFERENT payload -> rejected with idempotency_conflict!
        rc, _, err = run_sot(
            self.root, "propose", "--type", "entity.created", "--subject", "equip.v101",
            "--role", "admin", "--rationale", "Create equip.v101",
            "--evidence", "document:K02",
            "--tx-id", "tx-v101-create",
            "--payload", json.dumps({"kind": "system", "title": "Vessel V-101", "data": {"vol_m3": 999}}),
            check=False,
        )
        assert_rejected_result(self, err, "GATE.idempotency_conflict", returncode=rc, expected_exit=3)
        self.assertIn("idempotency_conflict", err)

        # tx_id also works on new mutating commands (alias add) & rejects mismatched payload
        run_sot(self.root, "alias", "add", "equip.v101", "V-101", "--role", "admin", "--tx-id", "tx-alias-1")
        _, rep, _ = run_sot(self.root, "alias", "add", "equip.v101", "V-101", "--role", "admin", "--tx-id", "tx-alias-1")
        self.assertTrue(rep["idempotent_replay"])
        rc_bad, _, err_bad = run_sot(
            self.root, "alias", "add", "equip.v101", "V-999", "--role", "admin", "--tx-id", "tx-alias-1", check=False
        )
        self.assertEqual(rc_bad, 3)
        self.assertIn("idempotency_conflict", err_bad)

        # Direct Python event-level payload-hash check
        ev_orig = {"event_id": "evt-1", "type": "entity.revised", "subject": "equip.v101", "payload": {"data": {"vol_m3": 12}}, "tx_id": "tx-py-1"}
        ev_same = {"type": "entity.revised", "subject": "equip.v101", "payload": {"data": {"vol_m3": 12}}, "tx_id": "tx-py-1", "timestamp": "2026-12-30T12:00:00Z"}
        ev_diff = {"type": "entity.revised", "subject": "equip.v101", "payload": {"data": {"vol_m3": 99}}, "tx_id": "tx-py-1"}
        st_mock = {"events": [ev_orig]}
        self.assertEqual(check_tx_id_events(st_mock, [ev_same]), [ev_orig])
        with assertRejected(self, "GATE.idempotency_conflict", exc_type=IdempotencyConflictError):
            check_tx_id_events(st_mock, [ev_diff])

    # ------------------------------------------------------------------ Ergonomics: batch-get & enriched query
    def test_round1_ergonomics_batch_get_and_enriched_query(self):
        self._create("equip.a", "system", "Unit A", {"aliases": ["UA"], "p": 10})
        self._create("equip.b", "system", "Unit B", {"p": 20})
        _, bg, _ = run_sot(self.root, "batch-get", "UA", "equip.b")
        self.assertEqual(bg["count"], 2)
        self.assertEqual(bg["results"]["UA"]["id"], "equip.a")
        self.assertIn("status_flags", bg["results"]["UA"])
        self.assertIn("coverage_warnings", bg["results"]["equip.b"])

        _, bg_kind, _ = run_sot(self.root, "batch-get", "--kind", "system")
        self.assertEqual(bg_kind["count"], 2)

        _, qfull, _ = run_sot(self.root, "query", "--kind", "entity")
        for it in qfull["items"]:
            self.assertIn("status_flags", it)
            self.assertIn("coverage_warnings", it)


if __name__ == "__main__":
    unittest.main()
