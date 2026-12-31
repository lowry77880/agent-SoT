"""Tests for the thin Process P&ID & HMB domain plugin (White Rose Cycle 4)."""
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from plugins.process_pid import (
    detect_tag_digit_mismatch,
    normalize_tag_alias,
    parse_equipment_tag,
    parse_instrument_tag,
    parse_line_tag,
)
from plugins.pid_ingest import confirm_field, ingest_candidate_entity, run_sot, stable_id
from sot_pkg.claims import extract_candidates, resolve_value

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN_PATH = str((REPO_ROOT / "plugins" / "process_pid.py").resolve())


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

class TestProcessPidPlugin(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="sot_pid_test_"))
        self.store = self.tmp / "store"
        run_sot(self.store, ["init", str(self.store), "--name", "pid-test", "--title", "P&ID Plugin Test"])
        mpath = self.store / "manifest.json"
        m = json.loads(mpath.read_text(encoding="utf-8"))
        m["plugins"] = [PLUGIN_PATH]
        m["roles"] = ["admin", "transcriber", "reviewer"]
        m["role_permissions"] = {
            "admin": ["discover", "read", "propose", "bind-calc", "view", "verify", "promote"],
            "transcriber": ["discover", "read", "propose", "view"],
            "reviewer": ["discover", "read", "propose", "view", "verify"],
        }
        mpath.write_text(json.dumps(m, indent=2), encoding="utf-8")
        run_sot(self.store, ["upgrade-schemas"])
        # Workaround for real store gap: upgrade-schemas does not merge plugin RENDERERS into view-spec.schema.json
        vsp = self.store / "schemas" / "view-spec.schema.json"
        vs = json.loads(vsp.read_text(encoding="utf-8"))
        enum = vs["properties"]["renderer"]["enum"]
        if "process_review_queue" not in enum:
            enum.append("process_review_queue")
            vsp.write_text(json.dumps(vs, indent=2), encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_tag_parsers_and_aliases(self):
        ln = parse_line_tag("300-PD-34-016-9B0-N-D110")
        self.assertTrue(ln["parsed"])
        self.assertEqual(ln["size_mm"], 300)
        self.assertEqual(ln["piping_class"], "9B0")
        self.assertFalse(ln["non_standard_site"])
        self.assertTrue(parse_line_tag("300-PD-34-010-9AZ0-N-HU01")["non_standard_site"])

        self.assertEqual(normalize_tag_alias("03-VE-35002-D110"), "03-VE35002-D110")
        grp = parse_equipment_tag("03-FIL32003-A/B/C-D200")
        self.assertTrue(grp["is_group"])
        self.assertEqual(grp["members"], ["A", "B", "C"])

        # Known conflict: 03-EX33002 vs 03-EX330002
        self.assertTrue(detect_tag_digit_mismatch("03-EX33002-D200", "03-EX330002-D200"))
        self.assertTrue(detect_tag_digit_mismatch("03-EX33002", "03-EX330002"))
        self.assertFalse(detect_tag_digit_mismatch("03-VE35002-D110", "03-VE35003-D110"))

        # Ambiguous instrument tag 35-HCV-D12 vs 35-HCV-012
        self.assertTrue(parse_instrument_tag("35-HCV-D12")["ambiguous"])
        self.assertFalse(parse_instrument_tag("35-HCV-012")["ambiguous"])

    def test_scenario_1_extract_idempotent_and_sod_confirm(self):
        """Scenario 1: candidate-only extract, idempotent re-import, separation-of-duties confirm."""
        subj = stable_id("process_equipment", "03-VE35002-D110")
        r1 = ingest_candidate_entity(
            self.store, subject=subj, kind="process_equipment",
            title="Camblesforth PIG Receiver",
            fields={"tag": "03-VE35002-D110", "design_pressure_barg": 148.5, "design_temp_c": "-46/50", "material": "LTCS"},
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD110/0001", pdf_page=23, file_sha256="c6587f5f0649",
            bbox=[397, 4, 263, 86],
        )
        self.assertFalse(r1["idempotent_replay"])
        # Re-importing exact same file hash is idempotent (0 new events)
        r2 = ingest_candidate_entity(
            self.store, subject=subj, kind="process_equipment",
            title="Camblesforth PIG Receiver",
            fields={"tag": "03-VE35002-D110", "design_pressure_barg": 148.5, "design_temp_c": "-46/50", "material": "LTCS"},
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD110/0001", pdf_page=23, file_sha256="c6587f5f0649",
            bbox=[397, 4, 263, 86],
        )
        self.assertTrue(r2["idempotent_replay"])

        # Same actor self-confirmation MUST be rejected (separation of duties)
        bad = confirm_field(
            self.store, subject=subj, field="design_pressure_barg",
            role="transcriber", actor="agent_transcriber",
            rationale="Self-confirm attempt", check=False,
        )
        assert_rejected_result(self, bad, "RULE.separation_duties_violation_actor_cannot_confirm_their", returncode=bad["rc"])

        # Different reviewer actor confirms design_pressure_barg; material stays candidate
        ok = confirm_field(
            self.store, subject=subj, field="design_pressure_barg",
            role="reviewer", actor="agent_reviewer",
            rationale="Verified against GD110/0001 databox and K24 p.22",
        )
        self.assertEqual(ok["rc"], 0)
        raw_r = run_sot(self.store, ["read", subj, "--role", "reviewer", "--purpose", "check", "--json"])["out"]
        ent = raw_r.get("result") or raw_r.get("record") or raw_r.get("entity") or raw_r
        self.assertEqual(ent["data"]["design_pressure_barg"], 148.5)
        self.assertEqual(ent["data"]["material"]["posture"], "candidate")

    def test_scenario_8_governing_value_never_overwritten(self):
        """Scenario 8: K05 D-19 governing 235 barg preserved when K31 p.49 extracts 200 barg."""
        subj = "process_equipment.endurance_fil32003"
        run_sot(self.store, [
            "propose", "--type", "entity.created", "--subject", subj,
            "--role", "admin", "--actor", "lead_eng",
            "--rationale", "K05 Decision D-19 sets 235 barg governing",
            "--evidence", "document:K05#p30",
            "--payload", json.dumps({
                "kind": "process_equipment",
                "title": "Offshore CO2 Fine Filters (03-FIL32003-A/B/C-D200)",
                "data": {"tag": "03-FIL32003-A/B/C-D200", "design_pressure_barg": 235},
            }),
        ])
        ingest_candidate_entity(
            self.store, subject=subj, kind="process_equipment",
            title="Offshore CO2 Fine Filters",
            fields={"design_pressure_barg": 200},
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD200/0009", pdf_page=49, file_sha256="4a22f59e217f",
        )
        raw_r = run_sot(self.store, ["read", subj, "--role", "reviewer", "--purpose", "check", "--json"])["out"]
        ent = raw_r.get("result") or raw_r.get("record") or raw_r.get("entity") or raw_r
        # Governing 235 barg MUST remain intact while 200 barg is stored as candidate
        found_gov, gov_val, _ = resolve_value(ent["data"], "design_pressure_barg", include_candidates=False)
        self.assertTrue(found_gov)
        self.assertEqual(gov_val, 235)
        cands = extract_candidates(ent["data"]["design_pressure_barg"])
        self.assertEqual(len(cands), 1)
        self.assertEqual(cands[0]["value"], 200)
        val = run_sot(self.store, ["validate", "--json"], check=False)["out"]
        msgs = " ".join(val.get("warnings", []) + val.get("errors", []))
        self.assertIn("candidate_conflicts_with_governing", msgs)

    def test_scenario_9_connector_direction_true_single_and_double_flip(self):
        """Scenario 9: true p23<->p24 pair passes; single-flip and double-flip both caught."""
        def make_pair(p23_dir, p24_dir, prefix):
            c23 = f"process_port.{prefix}_p23"
            c24 = f"process_port.{prefix}_p24"
            ingest_candidate_entity(
                self.store, subject=c23, kind="process_port", title="p23 off-page connector",
                fields={
                    "subtype": "off_page_connector", "sheet_drawing": "C001/15/28/99/GD110/0001",
                    "target_drawing": "C001/15/28/99/GD110/0002", "line_number": "300-PD-34-016-9B0-N-D110",
                    "direction": p23_dir, "expected_sense_direction": "outgoing",
                    "direction_signals": {"symbol_arrow": p23_dir, "printed_text": p23_dir, "adjacent_flow_arrow": p23_dir},
                },
                role="transcriber", actor="agent_transcriber",
                drawing="C001/15/28/99/GD110/0001", pdf_page=23, file_sha256=f"hash23{prefix}",
            )
            ingest_candidate_entity(
                self.store, subject=c24, kind="process_port", title="p24 off-page connector",
                fields={
                    "subtype": "off_page_connector", "sheet_drawing": "C001/15/28/99/GD110/0002",
                    "target_drawing": "C001/15/28/99/GD110/0001", "line_number": "300-PD-34-016-9B0-N-D110",
                    "direction": p24_dir, "expected_sense_direction": "incoming",
                    "direction_signals": {"symbol_arrow": p24_dir, "printed_text": p24_dir, "adjacent_flow_arrow": p24_dir},
                },
                role="transcriber", actor="agent_transcriber",
                drawing="C001/15/28/99/GD110/0002", pdf_page=24, file_sha256=f"hash24{prefix}",
            )

        # 1) True pair passes with 0 connector errors
        make_pair("outgoing", "incoming", "true")
        val_ok = run_sot(self.store, ["validate", "--json"], check=False)["out"]
        self.assertEqual([e for e in val_ok.get("errors", []) if "connector_" in e], [])

        # 2) Single-flip (both incoming) caught by pair check
        make_pair("incoming", "incoming", "sflip")
        val_s = run_sot(self.store, ["validate", "--json"], check=False)["out"]
        self.assertTrue(any("connector_direction_conflict" in e for e in val_s.get("warnings", []) + val_s.get("errors", [])))

        # 3) Double-flip (p23 incoming, p24 outgoing -> mutually consistent but wrong) caught by process-sense check
        self.setUp()
        make_pair("incoming", "outgoing", "dflip")
        val_d = run_sot(self.store, ["validate", "--json"], check=False)["out"]
        self.assertFalse(any("connector_direction_conflict" in e for e in val_d.get("warnings", []) + val_d.get("errors", [])))
        self.assertTrue(any("connector_process_sense_conflict" in e for e in val_d.get("warnings", []) + val_d.get("errors", [])))

    def test_hmb_locale_1000x_comma_trap_and_mass_balance(self):
        """K23 Table 2.12: valid mass balance passes; 1000x decimal-comma error caught by density plausibility."""
        for sid, p, t, mf, rho, bal in [
            ("hmb_stream.t212_23a", 1.005, 351.7, 1309900, 0.56, None),
            ("hmb_stream.t212_23e", 1.01, 11.1, 1800, 921, None),
            ("hmb_stream.t212_23b", 1.005, 351.7, 1311700, 0.56, ["hmb_stream.t212_23a", "hmb_stream.t212_23e"]),
        ]:
            ingest_candidate_entity(
                self.store, subject=sid, kind="hmb_stream", title=sid,
                fields={
                    "table": "Table 2.12", "declared_numeric_decimal": ",",
                    "phase": "Liquid" if sid.endswith("23e") else "Gas",
                    "pressure_barg": p, "temperature_c": t,
                    "mass_flow": mf, "mass_flow_unit": "kg/h", "density_kg_m3": rho,
                    **({"mass_balance_inputs": bal} if bal else {}),
                },
                role="transcriber", actor="agent_transcriber",
                drawing="K23/Table2.12", pdf_page=20, file_sha256="a48b1f5b38a2",
            )
        val_ok = run_sot(self.store, ["validate", "--json"], check=False)["out"]
        self.assertEqual([e for e in val_ok.get("errors", []) if "hmb_" in e], [])

        # Inject 1000x decimal-comma error (1,005 -> 1005 barg)
        ingest_candidate_entity(
            self.store, subject="hmb_stream.t212_23a_err", kind="hmb_stream", title="23-A 1000x error",
            fields={
                "table": "Table 2.12", "declared_numeric_decimal": ".",
                "phase": "Gas", "pressure_barg": 1005, "temperature_c": 351.7,
                "mass_flow": 1309900, "mass_flow_unit": "kg/h", "density_kg_m3": 0.56,
            },
            role="transcriber", actor="agent_transcriber",
            drawing="K23/Table2.12", pdf_page=20, file_sha256="a48b1f5b38a2",
        )
        val_err = run_sot(self.store, ["validate", "--json"], check=False)["out"]
        self.assertTrue(any("hmb_density_plausibility_fail" in e for e in val_err.get("warnings", []) + val_err.get("errors", [])))


    def test_scenarios_3_4_7_conflicts_ambiguous_and_duplicate_tags(self):
        """Scenarios 3, 4, 7: Barmston 3.48m vs 3.84m, 15C0 vs 1C0, 35-HCV-D12, 35-XS-004, 34-PRV-053."""
        # Scenario 3: Barmston filter 03-FIL32001-A/B-D150 height 3.84m (K24) vs 3.48m (K31 p.29)
        run_sot(self.store, [
            "propose", "--type", "entity.created", "--subject", "process_equipment.barm_fil32001",
            "--role", "admin", "--actor", "lead_eng",
            "--rationale", "Seed K24 p.22 Barmston filter height 3.84 m",
            "--evidence", "document:K24#p22",
            "--payload", json.dumps({
                "kind": "process_equipment",
                "title": "Barmston CO2 Fine Filters (03-FIL32001-A/B-D150)",
                "data": {"tag": "03-FIL32001-A/B-D150", "height_m": 3.84},
            }),
        ])
        ingest_candidate_entity(
            self.store, subject="process_equipment.barm_fil32001", kind="process_equipment",
            title="Barmston CO2 Fine Filters", fields={"height_m": 3.48},
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD150/0002", pdf_page=29, file_sha256="barmp29hash1",
        )
        # Scenario 3: relief outlet 15C0 vs 1C0 review
        ingest_candidate_entity(
            self.store, subject="process_line.barm_prv_a_out", kind="process_line",
            title="Filter A relief outlet",
            fields={"tag": "25-PG-42-023-15C0-N-D150", "spec_break_review": "15C0 differs from Filter B 1C0; nearby break reads 1C0/9B0"},
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD150/0002", pdf_page=29, file_sha256="barmp29hash1",
        )
        # Scenario 7: ambiguous 35-HCV-D12/012 + repeated 35-XS-004 + p47 duplicate 34-PRV-053
        ingest_candidate_entity(
            self.store, subject="process_instrument.p23_hcv_d12", kind="process_instrument",
            title="Drain valve HCV (ambiguous D12/012)",
            fields={"tag": "35-HCV-D12", "subtype": "valve", "sheet_drawing": "C001/15/28/99/GD110/0001", "uncertain_reading": True, "possible_tags": ["35-HCV-D12", "35-HCV-012"]},
            role="transcriber", actor="agent_transcriber",
            drawing="C001/15/28/99/GD110/0001", pdf_page=23, file_sha256="c6587f5f0649",
        )
        for loc in ("field", "panel"):
            ingest_candidate_entity(
                self.store, subject=f"process_instrument.p23_xs004_{loc}", kind="process_instrument",
                title=f"Door switch 35-XS-004 ({loc})",
                fields={"tag": "35-XS-004", "subtype": "instrument", "location": loc, "sheet_drawing": "C001/15/28/99/GD110/0001"},
                role="transcriber", actor="agent_transcriber",
                drawing="C001/15/28/99/GD110/0001", pdf_page=23, file_sha256="c6587f5f0649",
            )
        for stype in ("relief_valve", "esdv"):
            ingest_candidate_entity(
                self.store, subject=f"process_instrument.p47_prv053_{stype}", kind="process_instrument",
                title=f"34-PRV-053 ({stype})",
                fields={"tag": "34-PRV-053", "subtype": stype, "sheet_drawing": "C001/15/28/99/GD200/0007"},
                role="transcriber", actor="agent_transcriber",
                drawing="C001/15/28/99/GD200/0007", pdf_page=47, file_sha256="p47hash12345",
            )

        val = run_sot(self.store, ["validate", "--json"], check=False)["out"]
        all_msgs = " ".join(val.get("warnings", []) + val.get("errors", []))
        self.assertIn("candidate_conflicts_with_governing", all_msgs)
        self.assertIn("spec_break_review", all_msgs)
        self.assertIn("ambiguous_tag_reading", all_msgs)
        self.assertIn("repeated_tag_depiction", all_msgs)
        self.assertIn("duplicate_tag_different_type", all_msgs)

        # Render the risk-ordered review queue via the plugin renderer
        q = run_sot(self.store, ["view", "process_review_queue", "-s", "@head", "--format", "json"], check=False)
        self.assertEqual(q["rc"], 0)
        self.assertGreaterEqual(len(q["out"].get("review_queue", [])), 5)


if __name__ == "__main__":
    unittest.main()
