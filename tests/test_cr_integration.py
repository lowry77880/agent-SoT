"""Integration tests bridging feat/cr-governance and feat/cr-reads (v2.0.0-beta.1)."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SOT_PY = str(ROOT_DIR / "sot.py")


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def _run_sot(store_root, *args):
    return subprocess.run(
        [sys.executable, SOT_PY, "--root", str(store_root), *args],
        capture_output=True,
        text=True,
    )


class TestCleanRoomIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="sot-cr-int-"))
        self.store = self.tmp / "store"
        r = _run_sot(self.store, "init", str(self.store), "--name", "int-test", "--title", "Integration Test Store")
        self.assertEqual(r.returncode, 0, r.stderr)
        for args in [
            ("propose", "--type", "entity.created", "--subject", "spec.export_line", "--kind", "system", "--title", "CO2 Export Line Spec",
             "--data", json.dumps({"design_pressure_barg": 235}),
             "--role", "contributor", "--actor", "eng-1", "--rationale", "seed spec"),
            ("propose", "--type", "entity.created", "--subject", "doc.k31_pid", "--kind", "document", "--title", "K31 P&ID Package",
             "--data", json.dumps({"doc_no": "K31"}),
             "--role", "contributor", "--actor", "eng-1", "--rationale", "seed doc"),
            ("propose", "--type", "entity.created", "--subject", "decision.well_tubing", "--kind", "decision", "--title", "Well Tubing Size Decision",
             "--data", json.dumps({"summary": "Selected 7-inch tubing"}),
             "--role", "contributor", "--actor", "eng-1", "--rationale", "seed decision"),
        ]:
            res = _run_sot(self.store, *args)
            self.assertEqual(res.returncode, 0, res.stderr)

        self.pfile = str(Path(self.tmp) / "principals.json")
        with open(self.pfile, "w", encoding="utf-8") as _pf:
            json.dump({"tokens": {"tok-human-rev": {"actor": "rev-1", "role": "reviewer", "principal_type": "human"}}}, _pf)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_1_point_read_status_flags_held_from_hold_item_blocks(self):
        """Point-read status_flags must include 'held' when an open hold_item blocks[] the entity, and clear on close."""
        r0 = _run_sot(self.store, "read", "spec.export_line")
        self.assertEqual(r0.returncode, 0, r0.stderr)
        self.assertNotIn("held", json.loads(r0.stdout)["result"].get("status_flags", []))

        rh = _run_sot(
            self.store, "hold", "add", "hold.thermal_relief",
            "--blocks", "spec.export_line",
            "--owner", "process-safety",
            "--hold-kind", "HOLD",
            "--closure-phase", "Detailed Design",
            "--reason", "Awaiting thermal relief study",
            "--role", "reviewer", "--actor", "rev-1",
        )
        self.assertEqual(rh.returncode, 0, rh.stderr)

        r1 = _run_sot(self.store, "read", "spec.export_line")
        self.assertEqual(r1.returncode, 0, r1.stderr)
        d1 = json.loads(r1.stdout)["result"]
        self.assertIn("held", d1.get("status_flags", []))
        hold_warns = [w for w in d1.get("coverage_warnings", []) if w.get("code") == "entity_held"]
        self.assertTrue(hold_warns, f"Expected entity_held coverage warning, got {d1.get('coverage_warnings')}")
        self.assertIn("hold.thermal_relief", hold_warns[0].get("hold_ids", []))

        rc = _run_sot(
            self.store, "--principals-file", self.pfile, "--principal-token", "tok-human-rev",
            "hold", "close", "hold.thermal_relief",
            "--role", "reviewer", "--actor", "rev-1", "--rationale", "Study complete",
        )
        self.assertEqual(rc.returncode, 0, rc.stderr)
        r2 = _run_sot(self.store, "read", "spec.export_line")
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertNotIn("held", json.loads(r2.stdout)["result"].get("status_flags", []))

    def test_2_discover_shows_rejected_alternatives_and_coverage_warnings_together(self):
        """discover (--json and text) must surface rejected_alternatives and coverage_warnings together."""
        ra = _run_sot(
            self.store, "rejected-alt", "add", "ra.tubing_4_5in",
            "--option", "4-1/2 inch tubing",
            "--reason", "Excessive friction drop at 2.68 Mtpa",
            "--evidence-ref", "K18 p.12",
            "--decider", "Subsurface Lead",
            "--phase", "FEED",
            "--decision-ref", "decision.well_tubing",
            "--reopen-condition", "Injection rate cut below 1.2 Mtpa",
            "--role", "contributor", "--actor", "eng-1",
        )
        self.assertEqual(ra.returncode, 0, ra.stderr)

        cov = _run_sot(
            self.store, "artifact-coverage", "record", "doc.k31_pid",
            "--pages-json", json.dumps([
                {"page": 1, "state": "text_parsed"},
                {"page": 23, "state": "unparsed_image_only"},
            ]),
            "--role", "contributor", "--actor", "eng-1",
        )
        self.assertEqual(cov.returncode, 0, cov.stderr)

        dj = _run_sot(self.store, "discover", "--json")
        self.assertEqual(dj.returncode, 0, dj.stderr)
        payload = json.loads(dj.stdout)
        self.assertIn("governance_v2", payload)
        ra_ids = [x["subject"] for x in payload["governance_v2"].get("rejected_alternatives", [])]
        self.assertIn("ra.tubing_4_5in", ra_ids)
        self.assertIn("coverage_warnings", payload)
        cw_docs = [w["entity_id"] for w in payload["coverage_warnings"] if w.get("code") == "unparsed_artifact_pages"]
        self.assertIn("doc.k31_pid", cw_docs)

        dt = _run_sot(self.store, "discover")
        self.assertEqual(dt.returncode, 0, dt.stderr)
        self.assertIn("rejected_alternatives (1):", dt.stdout)
        self.assertIn("ra.tubing_4_5in", dt.stdout)
        self.assertIn("coverage_warnings (1):", dt.stdout)
        self.assertIn("doc.k31_pid", dt.stdout)

    def test_3_tx_id_idempotency_on_governance_commands(self):
        """--tx-id idempotent replay and payload-hash conflict detection on rejected-alt, maturity, and hold close."""
        ra_args = [
            "rejected-alt", "add", "ra.downhole_choking",
            "--option", "Downhole choking",
            "--reason", "Hydrate risk",
            "--evidence-ref", "K18 p.22",
            "--decider", "Wells Lead",
            "--phase", "FEED",
            "--decision-ref", "decision.well_tubing",
            "--role", "contributor", "--actor", "eng-1",
            "--tx-id", "tx-gov-ra-1",
        ]
        r1 = _run_sot(self.store, *ra_args)
        self.assertEqual(r1.returncode, 0, r1.stderr)
        r2 = _run_sot(self.store, *ra_args)
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertTrue(json.loads(r2.stdout).get("idempotent_replay"))
        ra_conflict = list(ra_args)
        ra_conflict[ra_conflict.index("Hydrate risk")] = "Different reason"
        r3 = _run_sot(self.store, *ra_conflict)
        assert_rejected_result(self, r3, "GATE.idempotency_conflict", expected_exit=3)
        self.assertEqual(json.loads(r3.stderr).get("error"), "idempotency_conflict")

        mat_args = [
            "maturity", "set", "spec.export_line",
            "--level", "feed_complete_hazop",
            "--gate", "DG2",
            "--role", "reviewer", "--actor", "rev-1",
            "--tx-id", "tx-gov-mat-1",
        ]
        m1 = _run_sot(self.store, *mat_args)
        self.assertEqual(m1.returncode, 0, m1.stderr)
        m2 = _run_sot(self.store, *mat_args)
        self.assertEqual(m2.returncode, 0, m2.stderr)
        self.assertTrue(json.loads(m2.stdout).get("idempotent_replay"))
        mat_conflict = list(mat_args)
        mat_conflict[mat_conflict.index("feed_complete_hazop")] = "detailed_design"
        m3 = _run_sot(self.store, *mat_conflict)
        assert_rejected_result(self, m3, "GATE.idempotency_conflict", expected_exit=3)
        self.assertEqual(json.loads(m3.stderr).get("error"), "idempotency_conflict")

        ha = _run_sot(
            self.store, "hold", "add", "hold.vendor_data",
            "--blocks", "spec.export_line",
            "--owner", "pkg-eng",
            "--role", "reviewer", "--actor", "rev-1",
            "--tx-id", "tx-gov-hold-add-1",
        )
        self.assertEqual(ha.returncode, 0, ha.stderr)
        hc_args = [
            "--principals-file", self.pfile, "--principal-token", "tok-human-rev",
            "hold", "close", "hold.vendor_data",
            "--role", "reviewer", "--actor", "rev-1",
            "--rationale", "Vendor datasheet verified",
            "--tx-id", "tx-gov-hold-close-1",
        ]
        c1 = _run_sot(self.store, *hc_args)
        self.assertEqual(c1.returncode, 0, c1.stderr)
        c2 = _run_sot(self.store, *hc_args)
        self.assertEqual(c2.returncode, 0, c2.stderr)
        self.assertTrue(json.loads(c2.stdout).get("idempotent_replay"))
        hc_conflict = list(hc_args)
        hc_conflict[hc_conflict.index("Vendor datasheet verified")] = "Altered rationale"
        c3 = _run_sot(self.store, *hc_conflict)
        assert_rejected_result(self, c3, "GATE.idempotency_conflict", expected_exit=3)
        self.assertEqual(json.loads(c3.stderr).get("error"), "idempotency_conflict")


if __name__ == "__main__":
    unittest.main()
