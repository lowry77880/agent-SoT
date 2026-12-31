"""Tests for agent-SoT v3 Item 0 (source_parser fixes) and Slice 2 (P&ID graph, layout, render-fit, stamped SVG, diff-since-viewed)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fixtures.v3.toy.build_toy_pid_store import build_toy_pid_store  # noqa: E402
from sot_pkg.core import cached_state, compute_state_hash, load_events, set_root  # noqa: E402
from sot_pkg.mcp_server import build_mcp_tools, handle_mcp_message  # noqa: E402
from sot_pkg.source_diff import diff_source_revisions  # noqa: E402
from sot_pkg.source_parser import parse_source_document  # noqa: E402


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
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
    r = _run_cli(sdir, "init", str(sdir), "--name", "slice2-test", "--title", "Slice 2 Test Store", "--actor", "tester", "--role", "admin")
    assert r.returncode == 0, r.stdout + r.stderr
    mpath = sdir / "manifest.json"
    m = json.loads(mpath.read_text(encoding="utf-8"))
    m["schema_version"] = "3.0"
    m["v3_enabled"] = True
    mpath.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
    pfile = sdir / "principals.json"
    pfile.write_text(json.dumps({
        "tok-human": {"actor": "alice-eng", "role": "admin", "principal_type": "human", "party": "owner"},
        "tok-agent": {"actor": "pid-bot", "role": "contributor", "principal_type": "agent", "party": "owner"},
    }, indent=2) + "\n", encoding="utf-8")
    return sdir, pfile


class TestV3Item0SourceParser(unittest.TestCase):
    """Item 0: multi-line PDF table rows grouped into one row clause; table footnotes parsed as prose."""

    def test_multiline_pdf_table_row_grouped_into_single_clause_and_unit_diff(self):
        with tempfile.TemporaryDirectory(prefix="sot_item0_ml_") as td:
            rev_a = Path(td) / "rev_a.txt"
            rev_b = Path(td) / "rev_b.txt"
            rev_a.write_text(
                "Table 1 Process Design Conditions\n"
                "Max. Pipeline Inlet Temp.\n"
                "110 °F\n"
                "\n"
                "Normal Feed Pressure\n"
                "\n"
                "150 psig\n",
                encoding="utf-8",
            )
            rev_b.write_text(
                "Table 1 Process Design Conditions\n"
                "Max. Pipeline Inlet Temp.\n"
                "43.3 °C\n"
                "\n"
                "Normal Feed Pressure\n"
                "\n"
                "150 psig\n",
                encoding="utf-8",
            )
            pa = parse_source_document(str(rev_a))
            pb = parse_source_document(str(rev_b))
            self.assertEqual(len(pa["clauses"]), 2, pa["clauses"])
            self.assertEqual(len(pb["clauses"]), 2, pb["clauses"])
            self.assertEqual(pa["clauses"][0]["kind"], "table_row")
            self.assertIn("Max. Pipeline Inlet Temp.", pa["clauses"][0]["quote"])
            self.assertIn("110 °F", pa["clauses"][0]["quote"])
            self.assertIn("Normal Feed Pressure", pa["clauses"][1]["quote"])
            self.assertIn("150 psig", pa["clauses"][1]["quote"])

            # Verify diff classifies 110 F -> 43.3 C as unit_change_equivalent (not deleted + added)
            sdir, _ = _init_v3_store(td)
            r1 = _run_cli(sdir, "source", "register", "document.toy", "--file", str(rev_a), "--rev", "A", "--role", "contributor")
            self.assertEqual(r1.returncode, 0, r1.stderr)
            r2 = _run_cli(sdir, "source", "register", "document.toy", "--file", str(rev_b), "--rev", "B", "--role", "contributor")
            self.assertEqual(r2.returncode, 0, r2.stderr)
            set_root(str(sdir))
            diff = diff_source_revisions(cached_state(), "document.toy", "A", "B")
            self.assertEqual(len(diff["uncovered_changes"]), 1, diff["uncovered_changes"])
            self.assertEqual(diff["uncovered_changes"][0]["reason"], "unit_change_equivalent")

    def test_table_footnotes_parsed_as_prose_and_reword_detected(self):
        with tempfile.TemporaryDirectory(prefix="sot_item0_fn_") as td:
            rev_a = Path(td) / "rev_a.txt"
            rev_b = Path(td) / "rev_b.txt"
            rev_a.write_text(
                "Table 2 Utility Conditions\n"
                "Instrument Air Pressure    90 psig\n"
                "1 Values are based on preliminary vendor estimate for conceptual planning.\n"
                "Note: Ambient conditions reflect summer design basis.\n",
                encoding="utf-8",
            )
            rev_b.write_text(
                "Table 2 Utility Conditions\n"
                "Instrument Air Pressure    90 psig\n"
                "1 Values reflect preliminary vendor estimates for conceptual planning.\n"
                "Note: Ambient conditions reflect summer design basis.\n",
                encoding="utf-8",
            )
            pa = parse_source_document(str(rev_a))
            kinds = [c["kind"] for c in pa["clauses"]]
            self.assertEqual(kinds, ["table_row", "prose", "prose"], pa["clauses"])

            sdir, _ = _init_v3_store(td)
            self.assertEqual(_run_cli(sdir, "source", "register", "document.toy2", "--file", str(rev_a), "--rev", "A", "--role", "contributor").returncode, 0)
            self.assertEqual(_run_cli(sdir, "source", "register", "document.toy2", "--file", str(rev_b), "--rev", "B", "--role", "contributor").returncode, 0)
            set_root(str(sdir))
            diff = diff_source_revisions(cached_state(), "document.toy2", "A", "B")
            self.assertEqual(len(diff["uncovered_changes"]), 1, diff["uncovered_changes"])
            self.assertEqual(diff["uncovered_changes"][0]["classification"], "reword")
            self.assertFalse(diff["uncovered_changes"][0]["substantive"])


class TestV3Slice2PidAndViews(unittest.TestCase):
    """Slice 2: P&ID connectivity graph, persisted layout stability, render-fit, stamped SVG, diff-since-viewed, governance, MCP."""

    def test_graph_integrity_rejects_dangling_ports_duplicate_tags_and_bad_connection_types(self):
        with tempfile.TemporaryDirectory(prefix="sot_s2_graph_") as td:
            sdir = Path(td) / "pid-store"
            build_toy_pid_store(sdir)

            # 1. Duplicate tag rejected
            r_dup = _run_cli(sdir, "pid", "add", "equipment.p102", "--kind", "equipment", "--tag", "P-101", "--sheet", "PID-001", "--role", "contributor")
            assert_rejected_result(self, r_dup, "INV-05.duplicate_tag")
            self.assertIn("INV-05.duplicate_tag", r_dup.stderr)

            # 2. Dangling port on process_line rejected
            r_port = _run_cli(
                sdir, "pid", "add", "process_line.l999", "--kind", "process_line", "--tag", "2-P-999-CS150", "--sheet", "PID-001",
                "--data", json.dumps({"from_object": "equipment.v101", "from_port": "N99", "to_object": "equipment.p101", "to_port": "N1"}),
                "--role", "contributor",
            )
            assert_rejected_result(self, r_port, "INV-05.dangling_port")
            self.assertIn("INV-05.dangling_port", r_port.stderr)

            # 3. Invalid connection type rejected (process -> instrument, impulse -> equipment)
            r_ctype1 = _run_cli(
                sdir, "pid", "connect", "conn.bad.1", "--type", "process",
                "--from-object", "equipment.p101", "--from-port", "N2",
                "--to-object", "instrument.ft101", "--to-port", "PROCESS",
                "--role", "contributor",
            )
            assert_rejected_result(self, r_ctype1, "INV-05.invalid_connection_type")
            self.assertIn("INV-05.invalid_connection_type", r_ctype1.stderr)

            r_ctype2 = _run_cli(
                sdir, "pid", "connect", "conn.bad.2", "--type", "impulse",
                "--from-object", "equipment.v101", "--from-port", "N2",
                "--to-object", "equipment.p101", "--to-port", "N1",
                "--role", "contributor",
            )
            assert_rejected_result(self, r_ctype2, "INV-05.invalid_connection_type")
            self.assertIn("INV-05.invalid_connection_type", r_ctype2.stderr)

            # 4. Dangling line_spec_ref rejected
            r_spec = _run_cli(
                sdir, "pid", "add", "process_line.l998", "--kind", "process_line", "--tag", "2-P-998", "--sheet", "PID-001",
                "--data", json.dumps({"from_object": "equipment.v101", "from_port": "N2", "to_object": "equipment.p101", "to_port": "N1", "line_spec_ref": "line_spec.nonexistent"}),
                "--role", "contributor",
            )
            assert_rejected_result(self, r_spec, "INV-05.dangling_line_spec")
            self.assertIn("INV-05.dangling_line_spec", r_spec.stderr)

    def test_layout_stability_attribute_edits_and_tag_rename_leave_layout_byte_identical(self):
        with tempfile.TemporaryDirectory(prefix="sot_s2_stable_") as td:
            sdir = Path(td) / "pid-store"
            build_toy_pid_store(sdir)
            set_root(str(sdir))
            before_layout = json.dumps(cached_state()["v3_layout_hints"]["PID-001"], sort_keys=True)

            # Tag rename + line_spec edit + process_line attribute edit
            self.assertEqual(_run_cli(sdir, "pid", "edit", "equipment.p101", "--tag", "P-101A", "--role", "contributor", "--rationale", "rename pump tag").returncode, 0)
            self.assertEqual(_run_cli(sdir, "pid", "edit", "line_spec.cs150", "--data", json.dumps({"pressure_rating": "ASME Class 300"}), "--role", "contributor", "--rationale", "upgrade class rating").returncode, 0)
            self.assertEqual(_run_cli(sdir, "pid", "edit", "process_line.l101", "--data", json.dumps({"nominal_size": "6 in"}), "--role", "contributor", "--rationale", "upsize suction line").returncode, 0)

            set_root(str(sdir))
            after_layout = json.dumps(cached_state()["v3_layout_hints"]["PID-001"], sort_keys=True)
            self.assertEqual(before_layout, after_layout, "Attribute edits must leave persisted layout hints byte-identical")

            # Re-rendered SVG and Line List reflect updated tag and dereferenced line_spec
            svg_path = Path(td) / "PID-001.svg"
            r_svg = _run_cli(sdir, "view", "render-pid", "PID-001", "--strict-fit", "--output", str(svg_path))
            self.assertEqual(r_svg.returncode, 0, r_svg.stderr)
            self.assertIn("P-101A", svg_path.read_text(encoding="utf-8"))

            r_ll = _run_cli(sdir, "view", "render-v3", "--class", "line_list", "--format", "json")
            self.assertEqual(r_ll.returncode, 0, r_ll.stderr)
            ll_doc = json.loads(r_ll.stdout)
            self.assertEqual(ll_doc["count"], 2)
            self.assertTrue(all(row["pressure_rating"] == "ASME Class 300" for row in ll_doc["lines"]))

    def test_render_fit_pass_and_overflow_raises_layout_task_and_fixes_cleanly(self):
        with tempfile.TemporaryDirectory(prefix="sot_s2_fit_") as td:
            sdir = Path(td) / "pid-store"
            build_toy_pid_store(sdir)
            set_root(str(sdir))
            orig_objs = json.loads(json.dumps(cached_state()["v3_layout_hints"]["PID-001"]["objects"]))

            # Case A: 26-char normal label fits within default 170pt box -> silent pass, zero tasks
            self.assertEqual(
                _run_cli(sdir, "pid", "edit", "equipment.v101", "--data", json.dumps({"display_name": "V-101 Feed Surge Drum 01"}), "--role", "contributor").returncode,
                0,
            )
            r_fit_ok = _run_cli(sdir, "view", "fit-check", "PID-001")
            self.assertEqual(r_fit_ok.returncode, 0, r_fit_ok.stdout + r_fit_ok.stderr)
            fit_ok = json.loads(r_fit_ok.stdout)
            self.assertTrue(fit_ok["ok"])
            self.assertFalse(fit_ok["needs_agent_layout"])

            # Case B: 30-char wide-glyph string overflows 170pt box -> deterministic fail + governed layout task
            self.assertEqual(
                _run_cli(sdir, "pid", "edit", "equipment.v101", "--data", json.dumps({"display_name": "WWWW-MAIN-FEED-SURGE-VESSEL-01"}), "--role", "contributor").returncode,
                0,
            )
            r_fit_fail = _run_cli(sdir, "view", "fit-check", "PID-001", "--raise-tasks", "--role", "contributor", "--actor", "fit-checker")
            self.assertEqual(r_fit_fail.returncode, 1)
            fit_fail = json.loads(r_fit_fail.stdout)
            self.assertFalse(fit_fail["ok"])
            self.assertTrue(fit_fail["needs_agent_layout"])
            ov = [i for i in fit_fail["issues"] if i["kind"] == "label_overflow" and i["object_id"] == "equipment.v101"]
            self.assertEqual(len(ov), 1, fit_fail["issues"])
            self.assertGreater(ov[0]["overflow_pt"], 0)
            self.assertIn("raised_task", fit_fail)
            self.assertTrue(fit_fail["raised_task"]["issue_id"].startswith("issue.layout.pid-001."))

            # --strict-fit blocks SVG release while overflow exists
            r_strict = _run_cli(sdir, "view", "render-pid", "PID-001", "--strict-fit", "--output", str(Path(td) / "blocked.svg"))
            assert_rejected_result(self, r_strict, "INV-05.render_fit_failed")
            self.assertIn("INV-05.render_fit_failed", r_strict.stderr)

            # Agent widens ONLY equipment.v101's label_box (or wraps to 2 lines); all other objects stay byte-identical
            self.assertEqual(
                _run_cli(
                    sdir, "pid", "layout", "set", "PID-001", "--object", "equipment.v101",
                    "--label-box", json.dumps({"max_width": 270}),
                    "--role", "contributor", "--actor", "layout-agent", "--rationale", "widen V-101 label box",
                ).returncode,
                0,
            )
            set_root(str(sdir))
            new_objs = cached_state()["v3_layout_hints"]["PID-001"]["objects"]
            for oid, hint in orig_objs.items():
                if oid != "equipment.v101":
                    self.assertEqual(json.dumps(hint, sort_keys=True), json.dumps(new_objs[oid], sort_keys=True))

            r_fit_after = _run_cli(sdir, "view", "fit-check", "PID-001")
            self.assertEqual(r_fit_after.returncode, 0, r_fit_after.stdout + r_fit_after.stderr)

    def test_new_object_placement_task_and_targeted_layout_update(self):
        with tempfile.TemporaryDirectory(prefix="sot_s2_place_") as td:
            sdir = Path(td) / "pid-store"
            build_toy_pid_store(sdir)
            set_root(str(sdir))
            orig_objs = json.loads(json.dumps(cached_state()["v3_layout_hints"]["PID-001"]["objects"]))

            # Add new PT-101 on PID-001 (topology change without layout entry yet)
            self.assertEqual(
                _run_cli(
                    sdir, "pid", "add", "instrument.pt101", "--kind", "instrument", "--tag", "PT-101", "--sheet", "PID-001",
                    "--data", json.dumps({"function": "transmitter", "measured_variable": "pressure", "connected_to": {"object_id": "process_line.l101", "port_id": "TAP"}}),
                    "--role", "contributor", "--actor", "pid-agent",
                ).returncode,
                0,
            )

            # fit-check immediately flags unplaced_object and raises a layout task
            r_fc = _run_cli(sdir, "view", "fit-check", "PID-001", "--raise-tasks", "--role", "contributor", "--actor", "fit-checker")
            self.assertEqual(r_fc.returncode, 1)
            fc = json.loads(r_fc.stdout)
            unp = [i for i in fc["issues"] if i["kind"] == "unplaced_object" and i["object_id"] == "instrument.pt101"]
            self.assertEqual(len(unp), 1, fc["issues"])
            self.assertIn("raised_task", fc)

            # Agent places ONLY instrument.pt101
            self.assertEqual(
                _run_cli(
                    sdir, "pid", "layout", "set", "PID-001", "--object", "instrument.pt101",
                    "--x", "320", "--y", "180", "--width", "44", "--height", "44",
                    "--label-box", json.dumps({"dx": 0, "dy": -36, "max_width": 110, "max_lines": 1, "font_size": 11}),
                    "--role", "contributor", "--actor", "layout-agent", "--rationale", "place PT-101 on PID-001",
                ).returncode,
                0,
            )
            set_root(str(sdir))
            new_objs = cached_state()["v3_layout_hints"]["PID-001"]["objects"]
            for oid, hint in orig_objs.items():
                self.assertEqual(json.dumps(hint, sort_keys=True), json.dumps(new_objs[oid], sort_keys=True))
            self.assertEqual(_run_cli(sdir, "view", "fit-check", "PID-001").returncode, 0)

    def test_stamped_svg_verify_fresh_stale_tampered_and_fr30_anti_hoarding(self):
        with tempfile.TemporaryDirectory(prefix="sot_s2_stamp_") as td:
            sdir = Path(td) / "pid-store"
            svg_path = Path(td) / "PID-001.svg"
            build_toy_pid_store(sdir, svg_out=svg_path)

            # Valid XML SVG with expected elements
            svg_text = svg_path.read_text(encoding="utf-8")
            root = ET.fromstring(svg_text)
            self.assertTrue(root.tag.endswith("svg"))
            self.assertIn("SOT_STAMP_JSON:", svg_text)
            self.assertIn("equipment.p101", svg_text)

            # FRESH
            r_fresh = _run_cli(sdir, "view", "verify-stamp", str(svg_path))
            self.assertEqual(r_fresh.returncode, 0, r_fresh.stdout)
            self.assertEqual(json.loads(r_fresh.stdout)["status"], "FRESH")

            # FR-30: cannot register generated SVG back as an authoritative source
            r_hoard = _run_cli(sdir, "source", "register", "document.fake_pid", "--file", str(svg_path), "--rev", "A", "--role", "contributor")
            assert_rejected_result(self, r_hoard, "FR-30.generated_view_not_authority")
            self.assertIn("FR-30.generated_view_not_authority", r_hoard.stderr)

            # TAMPERED
            tampered = Path(td) / "PID-001-tampered.svg"
            tampered.write_text(svg_text.replace('"state_hash": "', '"state_hash": "deadbeef'), encoding="utf-8")
            r_tamp = _run_cli(sdir, "view", "verify-stamp", str(tampered))
            self.assertEqual(r_tamp.returncode, 1)  # diagnostic findings
            self.assertEqual(json.loads(r_tamp.stdout)["status"], "TAMPERED")

            # STALE after store edit
            self.assertEqual(_run_cli(sdir, "pid", "edit", "equipment.e101", "--tag", "E-101A", "--role", "contributor").returncode, 0)
            r_stale = _run_cli(sdir, "view", "verify-stamp", str(svg_path))
            self.assertEqual(r_stale.returncode, 1)
            self.assertEqual(json.loads(r_stale.stdout)["status"], "STALE")

    def test_view_access_tracking_diff_since_viewed_and_milestone_to_milestone_diff(self):
        with tempfile.TemporaryDirectory(prefix="sot_s2_diff_") as td:
            sdir = Path(td) / "pid-store"
            svg_path = Path(td) / "PID-001.svg"
            build_toy_pid_store(sdir, svg_out=svg_path)
            pfile = sdir / "principals.json"
            pfile.write_text(json.dumps({
                "tok-human": {"actor": "alice-checker", "role": "admin", "principal_type": "human", "party": "owner"},
                "tok-agent": {"actor": "pid-bot", "role": "contributor", "principal_type": "agent", "party": "owner"},
            }, indent=2) + "\n", encoding="utf-8")

            set_root(str(sdir))
            seq_before = len(load_events())
            hash_before = compute_state_hash(cached_state())

            # mark-viewed is an access record, NOT an engineering fact (events.jsonl & state_hash unchanged)
            r_mv = _run_cli(sdir, "view", "mark-viewed", "PID-001", "--actor", "alice-checker")
            self.assertEqual(r_mv.returncode, 0, r_mv.stderr)
            set_root(str(sdir))
            self.assertEqual(len(load_events()), seq_before)
            self.assertEqual(compute_state_hash(cached_state()), hash_before)
            self.assertEqual(json.loads(_run_cli(sdir, "view", "verify-stamp", str(svg_path)).stdout)["status"], "FRESH")

            # Milestone label IFA-0 (human principal)
            r_m0 = _run_cli(sdir, "baseline", "milestone", "IFA-0", "--role", "admin", "--actor", "alice-checker", "--rationale", "Issue for Approval 0", principals_file=pfile, token="tok-human")
            self.assertEqual(r_m0.returncode, 0, r_m0.stderr)

            # 4 changes: line_spec edit, tag rename, add PT-101, place PT-101
            self.assertEqual(_run_cli(sdir, "pid", "edit", "line_spec.cs150", "--data", json.dumps({"material": "ASTM A312 TP316L"}), "--role", "contributor", "--actor", "proc-agent", "--rationale", "CR-012 corrosion upgrade").returncode, 0)
            self.assertEqual(_run_cli(sdir, "pid", "edit", "equipment.p101", "--tag", "P-101A", "--role", "contributor", "--actor", "proc-agent", "--rationale", "rename pump").returncode, 0)
            self.assertEqual(_run_cli(sdir, "pid", "add", "instrument.pt101", "--kind", "instrument", "--tag", "PT-101", "--sheet", "PID-001", "--data", json.dumps({"function": "transmitter", "measured_variable": "pressure", "connected_to": {"object_id": "process_line.l101", "port_id": "TAP"}}), "--role", "contributor", "--actor", "inst-agent", "--rationale", "add suction PT").returncode, 0)
            self.assertEqual(_run_cli(sdir, "pid", "layout", "set", "PID-001", "--object", "instrument.pt101", "--x", "300", "--y", "240", "--width", "44", "--height", "44", "--role", "contributor", "--actor", "layout-agent", "--rationale", "place PT-101").returncode, 0)

            # Milestone label IFC-1
            r_m1 = _run_cli(sdir, "baseline", "milestone", "IFC-1", "--role", "admin", "--actor", "alice-checker", "--rationale", "Issue for Construction 1", principals_file=pfile, token="tok-human")
            self.assertEqual(r_m1.returncode, 0, r_m1.stderr)

            # diff-since-viewed for alice-checker
            r_dsv = _run_cli(sdir, "view", "diff-since-viewed", "PID-001", "--actor", "alice-checker")
            self.assertEqual(r_dsv.returncode, 0, r_dsv.stderr)
            dsv = json.loads(r_dsv.stdout)
            self.assertEqual(dsv["mode"], "since_viewed")
            self.assertGreaterEqual(dsv["change_count"], 4)
            self.assertIn("line_spec_propagated", dsv["by_change_kind"])
            self.assertIn("attribute_edit", dsv["by_change_kind"])
            self.assertIn("topology_added", dsv["by_change_kind"])
            self.assertIn("layout_change", dsv["by_change_kind"])
            self.assertIn("equipment.p101", dsv["by_object"])
            self.assertIn("instrument.pt101", dsv["by_object"])
            # Popup detail check on tag rename
            p101_ch = [c for c in dsv["by_object"]["equipment.p101"] if c["field"] == "tag"][0]
            self.assertEqual((p101_ch["old"], p101_ch["new"], p101_ch["author"]), ("P-101", "P-101A", "proc-agent"))
            self.assertTrue(p101_ch["event_id"])

            # Milestone-to-milestone diff (IFA-0 -> IFC-1)
            r_md = _run_cli(sdir, "view", "diff-since-viewed", "PID-001", "--from-milestone", "IFA-0", "--to-milestone", "IFC-1")
            self.assertEqual(r_md.returncode, 0, r_md.stderr)
            md = json.loads(r_md.stdout)
            self.assertEqual(md["mode"], "milestone_diff")
            self.assertEqual(md["change_count"], dsv["change_count"])

    def test_gate_governance_and_mcp_exposure(self):
        with tempfile.TemporaryDirectory(prefix="sot_s2_gov_") as td:
            sdir = Path(td) / "pid-store"
            build_toy_pid_store(sdir)
            pfile = sdir / "principals.json"
            pfile.write_text(json.dumps({
                "tok-human": {"actor": "alice-eng", "role": "admin", "principal_type": "human", "party": "owner"},
                "tok-agent": {"actor": "pid-bot", "role": "contributor", "principal_type": "agent", "party": "owner"},
            }, indent=2) + "\n", encoding="utf-8")

            # Observer role rejected by RBAC on P&ID writes
            r_obs = _run_cli(sdir, "pid", "edit", "equipment.p101", "--tag", "P-999", "--role", "observer")
            assert_rejected_result(self, r_obs, "RULE.role_not_permitted")

            # Enable governance -> agent cannot mint milestone.labeled, human can
            r_en = _run_cli(sdir, "propose", "--type", "store.governance_enabled", "--subject", "store", "--payload", json.dumps({"mode": "enforce"}), "--role", "admin", "--actor", "alice-eng", "--rationale", "enable gov", principals_file=pfile, token="tok-human")
            self.assertEqual(r_en.returncode, 0, r_en.stdout + r_en.stderr)
            r_ag_ms = _run_cli(sdir, "baseline", "milestone", "IFC-AGENT", "--role", "contributor", "--actor", "pid-bot", "--rationale", "agent try", principals_file=pfile, token="tok-agent")
            assert_rejected_result(self, r_ag_ms, "FR-22.human_principal_required")
            r_hu_ms = _run_cli(sdir, "baseline", "milestone", "IFC-HUMAN", "--role", "admin", "--actor", "alice-eng", "--rationale", "human milestone", principals_file=pfile, token="tok-human")
            self.assertEqual(r_hu_ms.returncode, 0, r_hu_ms.stderr)

            # MCP exposure on v3 store
            set_root(str(sdir))
            tool_names = {t["name"] for t in build_mcp_tools()}
            for expected in ("pid_add", "pid_connect", "pid_edit", "pid_layout", "view_render_pid", "view_fit_check", "view_mark_viewed", "view_diff_since_viewed", "baseline_milestone"):
                self.assertIn(expected, tool_names)

            resp = handle_mcp_message({
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "view_fit_check", "arguments": {"sheet_id": "PID-001"}},
            })
            self.assertIn("result", resp)
            body = json.loads(resp["result"]["content"][0]["text"])
            self.assertTrue(body["ok"])



    def test_pid_remove_tombstone_no_dangling_refs_and_edit_unset(self):
        with tempfile.TemporaryDirectory(prefix="sot_s2_rm_") as td:
            sdir = Path(td) / "pid-store"
            build_toy_pid_store(sdir)

            # 1. Removing an in-use equipment is rejected fail-closed
            r_inuse = _run_cli(sdir, "pid", "remove", "equipment.p101", "--reason", "try remove active pump", "--role", "contributor")
            assert_rejected_result(self, r_inuse, "INV-05.object_in_use")
            self.assertIn("INV-05.object_in_use", r_inuse.stderr)

            # 2. Add a standalone instrument + asset_id + impulse connection + layout hint, then remove cleanly
            self.assertEqual(
                _run_cli(
                    sdir, "pid", "add", "instrument.pt901", "--kind", "instrument", "--tag", "PT-901", "--sheet", "PID-001",
                    "--data", json.dumps({"asset_id": "asset.pt901", "function": "transmitter", "measured_variable": "pressure", "connected_to": {"object_id": "process_line.l101", "port_id": "TAP"}}),
                    "--role", "contributor", "--actor", "pid-agent",
                ).returncode,
                0,
            )
            self.assertEqual(
                _run_cli(
                    sdir, "pid", "connect", "conn.imp.pt901", "--type", "impulse",
                    "--from-object", "process_line.l101", "--from-port", "TAP",
                    "--to-object", "instrument.pt901", "--to-port", "PROCESS",
                    "--role", "contributor", "--actor", "pid-agent",
                ).returncode,
                0,
            )
            self.assertEqual(
                _run_cli(
                    sdir, "pid", "layout", "set", "PID-001", "--object", "instrument.pt901",
                    "--x", "220", "--y", "160", "--width", "44", "--height", "44",
                    "--role", "contributor", "--actor", "layout-agent",
                ).returncode,
                0,
            )

            # Mark viewed before removal so diff-since-viewed records object_removed
            self.assertEqual(_run_cli(sdir, "view", "mark-viewed", "PID-001", "--actor", "checker").returncode, 0)

            # Without --unlink-connections -> rejected
            r_blk = _run_cli(sdir, "pid", "remove", "instrument.pt901", "--reason", "de-scoped", "--role", "contributor")
            assert_rejected_result(self, r_blk, "INV-05.object_in_use")
            self.assertIn("INV-05.object_in_use", r_blk.stderr)

            # With --unlink-connections -> succeeds atomically
            r_rm = _run_cli(
                sdir, "pid", "remove", "instrument.pt901", "--reason", "de-scoped",
                "--unlink-connections", "--role", "contributor", "--actor", "pid-agent",
            )
            self.assertEqual(r_rm.returncode, 0, r_rm.stdout + r_rm.stderr)
            rm_out = json.loads(r_rm.stdout)
            self.assertTrue(rm_out["removed"])
            self.assertEqual(rm_out["unlinked_count"], 1)

            set_root(str(sdir))
            st = cached_state()
            # Tombstoned in history (never erased), layout hint retired, connection unlinked
            self.assertTrue(st["entities"]["instrument.pt901"]["data"]["deleted"])
            self.assertGreaterEqual(len(st["entities"]["instrument.pt901"]["history"]), 2)
            self.assertNotIn("conn.imp.pt901", st.get("v3_connections") or {})
            self.assertNotIn("instrument.pt901", st["v3_layout_hints"]["PID-001"]["objects"])

            # ID and asset_id cannot be reused; removed object cannot be revised
            r_reuse_id = _run_cli(sdir, "pid", "add", "instrument.pt901", "--kind", "instrument", "--tag", "PT-901B", "--sheet", "PID-001", "--role", "contributor")
            assert_rejected_result(self, r_reuse_id, "INV-05.asset_id_retired")
            self.assertIn("INV-05.asset_id_retired", r_reuse_id.stderr)

            r_reuse_asset = _run_cli(
                sdir, "pid", "add", "instrument.pt902", "--kind", "instrument", "--tag", "PT-902", "--sheet", "PID-001",
                "--data", json.dumps({"asset_id": "asset.pt901"}), "--role", "contributor",
            )
            assert_rejected_result(self, r_reuse_asset, "INV-05.asset_id_retired")
            self.assertIn("INV-05.asset_id_retired", r_reuse_asset.stderr)

            r_rev_rm = _run_cli(sdir, "pid", "edit", "instrument.pt901", "--tag", "PT-901X", "--role", "contributor")
            assert_rejected_result(self, r_rev_rm, "INV-05.removed_object_immutable")
            self.assertIn("INV-05.removed_object_immutable", r_rev_rm.stderr)

            # Absent from rendered SVG and Instrument Index
            svg_path = Path(td) / "after_rm.svg"
            self.assertEqual(_run_cli(sdir, "view", "render-pid", "PID-001", "--strict-fit", "--output", str(svg_path)).returncode, 0)
            self.assertNotIn("PT-901", svg_path.read_text(encoding="utf-8"))
            r_ii = _run_cli(sdir, "view", "render-v3", "--class", "instrument_index", "--format", "json")
            self.assertEqual(r_ii.returncode, 0)
            ii_ids = [row["id"] for row in json.loads(r_ii.stdout)["instruments"]]
            self.assertNotIn("instrument.pt901", ii_ids)

            # diff-since-viewed shows object_removed
            r_diff = _run_cli(sdir, "view", "diff-since-viewed", "PID-001", "--actor", "checker")
            self.assertEqual(r_diff.returncode, 0)
            diff = json.loads(r_diff.stdout)
            self.assertIn("object_removed", diff["by_change_kind"])

            # 3. pid edit --unset actually removes fields and rejects missing/protected fields
            r_unset_ok = _run_cli(sdir, "pid", "edit", "process_line.l101", "--unset", "insulation", "--role", "contributor")
            self.assertEqual(r_unset_ok.returncode, 0, r_unset_ok.stdout + r_unset_ok.stderr)
            set_root(str(sdir))
            self.assertNotIn("insulation", cached_state()["entities"]["process_line.l101"]["data"])

            r_unset_bad = _run_cli(sdir, "pid", "edit", "process_line.l101", "--unset", "nonexistent_field", "--role", "contributor")
            assert_rejected_result(self, r_unset_bad, "INV-05.unset_missing_field")
            self.assertIn("INV-05.unset_missing_field", r_unset_bad.stderr)

    def test_milestone_labels_in_stamps_title_block_and_verify_stamp(self):
        with tempfile.TemporaryDirectory(prefix="sot_s2_ms_") as td:
            sdir = Path(td) / "pid-store"
            build_toy_pid_store(sdir)

            # Create a baseline and apply a milestone label bound to it (token-bound human admin)
            pfile = Path(td) / "principals.json"
            pfile.write_text(json.dumps({"tok-lead": {"actor": "lead", "role": "admin", "principal_type": "human"}}), encoding="utf-8")
            r_bl = _run_cli(sdir, "baseline", "create", "baseline.ifa0", "--role", "admin", "--actor", "lead", "--rationale", "Freeze IFA-0", principals_file=pfile, token="tok-lead")
            self.assertEqual(r_bl.returncode, 0, r_bl.stdout + r_bl.stderr)
            r_ms = _run_cli(sdir, "baseline", "milestone", "IFA-0", "--baseline", "baseline.ifa0", "--role", "admin", "--actor", "lead", "--rationale", "Label IFA-0", principals_file=pfile, token="tok-lead")
            self.assertEqual(r_ms.returncode, 0, r_ms.stdout + r_ms.stderr)

            # Render at @head with zero changes since milestone -> AT_MILESTONE with label + baseline_id
            svg_at = Path(td) / "at_ms.svg"
            r_svg = _run_cli(sdir, "view", "render-pid", "PID-001", "--strict-fit", "--output", str(svg_at))
            self.assertEqual(r_svg.returncode, 0, r_svg.stdout + r_svg.stderr)
            out_svg = json.loads(r_svg.stdout)
            self.assertEqual(out_svg["stamp"]["milestone_label"], "IFA-0")
            self.assertEqual(out_svg["stamp"]["baseline_id"], "baseline.ifa0")
            self.assertEqual(out_svg["stamp"]["milestone_status"], "AT_MILESTONE")
            self.assertEqual(out_svg["stamp"]["changes_since_milestone"], 0)
            svg_txt = svg_at.read_text(encoding="utf-8")
            self.assertIn("IFA-0", svg_txt)
            self.assertIn("baseline.ifa0", svg_txt)

            # view verify-stamp reports FRESH + milestone_label + baseline_id
            r_ver = _run_cli(sdir, "view", "verify-stamp", str(svg_at))
            self.assertEqual(r_ver.returncode, 0, r_ver.stdout + r_ver.stderr)
            ver = json.loads(r_ver.stdout)
            self.assertEqual(ver["status"], "FRESH")
            self.assertEqual(ver["milestone_label"], "IFA-0")
            self.assertEqual(ver["baseline_id"], "baseline.ifa0")

            # Make a post-milestone edit -> old stamp becomes STALE; new @head stamp shows CHANGES_SINCE
            self.assertEqual(_run_cli(sdir, "pid", "edit", "equipment.p101", "--tag", "P-101B", "--role", "contributor").returncode, 0)
            r_ver_stale = _run_cli(sdir, "view", "verify-stamp", str(svg_at))
            self.assertEqual(json.loads(r_ver_stale.stdout)["status"], "STALE")

            svg_after = Path(td) / "after_edit.svg"
            r_svg2 = _run_cli(sdir, "view", "render-pid", "PID-001", "--strict-fit", "--output", str(svg_after))
            self.assertEqual(r_svg2.returncode, 0, r_svg2.stdout + r_svg2.stderr)
            st2 = json.loads(r_svg2.stdout)["stamp"]
            self.assertEqual(st2["milestone_label"], "IFA-0")
            self.assertEqual(st2["milestone_status"], "CHANGES_SINCE")
            self.assertEqual(st2["changes_since_milestone"], 1)
            self.assertIn("IFA-0 (+1 changes since)", svg_after.read_text(encoding="utf-8"))

            r_ver2 = _run_cli(sdir, "view", "verify-stamp", str(svg_after))
            ver2 = json.loads(r_ver2.stdout)
            self.assertEqual(ver2["status"], "FRESH")
            self.assertEqual(ver2["milestone_status"], "CHANGES_SINCE")
            self.assertEqual(ver2["changes_since_milestone"], 1)

            # Rendering explicitly at --milestone IFA-0 replays historical tag P-101
            svg_hist = Path(td) / "hist_ifa0.svg"
            r_hist = _run_cli(sdir, "view", "render-pid", "PID-001", "--milestone", "IFA-0", "--output", str(svg_hist))
            self.assertEqual(r_hist.returncode, 0, r_hist.stdout + r_hist.stderr)
            hist_txt = svg_hist.read_text(encoding="utf-8")
            self.assertIn("P-101", hist_txt)
            self.assertNotIn("P-101B", hist_txt)

    def test_validate_strict_clean_pid_store_and_inv02_per_object_attributes(self):
        with tempfile.TemporaryDirectory(prefix="sot_s2_val_") as td:
            sdir = Path(td) / "pid-store"
            build_toy_pid_store(sdir)
            # Add a second 4 in line so nominal_size repeats across two independent lines
            self.assertEqual(
                _run_cli(
                    sdir, "pid", "add", "process_line.l103", "--kind", "process_line", "--tag", "4-P-103-CS150", "--sheet", "PID-001",
                    "--data", json.dumps({"from_object": "equipment.v101", "from_port": "N2", "to_object": "equipment.p101", "to_port": "N1", "line_spec_ref": "line_spec.cs150", "nominal_size": "4 in", "fluid_service": "process_feed"}),
                    "--role", "contributor",
                ).returncode,
                0,
            )
            self.assertEqual(
                _run_cli(
                    sdir, "pid", "layout", "set", "PID-001", "--route", "process_line.l103",
                    "--waypoints", json.dumps([[200, 440], [360, 440]]), "--label-box", json.dumps({"x": 280, "y": 465, "max_width": 180}),
                    "--role", "contributor",
                ).returncode,
                0,
            )
            r_val = _run_cli(sdir, "validate", "--strict", "--json")
            self.assertEqual(r_val.returncode, 0, r_val.stdout + r_val.stderr)
            val = json.loads(r_val.stdout)
            self.assertTrue(val["ok"])
            self.assertEqual(val["errors"], [])
            self.assertEqual(val["warnings"], [])

            r_fa = _run_cli(sdir, "fact", "audit")
            self.assertEqual(r_fa.returncode, 0)
            self.assertEqual(json.loads(r_fa.stdout)["fanout_count"], 0)

    def test_fit_check_observer_readonly_and_distinct_layout_task_ids(self):
        with tempfile.TemporaryDirectory(prefix="sot_s2_obs_") as td:
            sdir = Path(td) / "pid-store"
            build_toy_pid_store(sdir)
            pfile = Path(td) / "principals.json"
            pfile.write_text(json.dumps({
                "tok-obs": {"actor": "bob-observer", "role": "observer", "principal_type": "human"},
                "tok-contrib": {"actor": "pid-agent", "role": "contributor", "principal_type": "agent"},
            }, indent=2), encoding="utf-8")

            # Observer runs read-only fit-check without explicit --role override -> passes
            r_obs = _run_cli(sdir, "view", "fit-check", "PID-001", principals_file=pfile, token="tok-obs")
            self.assertEqual(r_obs.returncode, 0, r_obs.stdout + r_obs.stderr)
            self.assertTrue(json.loads(r_obs.stdout)["ok"])

            # Create two distinct fit problems: overflow on V-101 + unplaced instrument PT-201
            self.assertEqual(
                _run_cli(sdir, "pid", "edit", "equipment.v101", "--data", json.dumps({"display_name": "WWWW-MAIN-FEED-SURGE-VESSEL-01"}), "--role", "contributor").returncode,
                0,
            )
            self.assertEqual(
                _run_cli(sdir, "pid", "add", "instrument.pt201", "--kind", "instrument", "--tag", "PT-201", "--sheet", "PID-001", "--role", "contributor").returncode,
                0,
            )

            # Observer cannot --raise-tasks
            r_obs_mut = _run_cli(sdir, "view", "fit-check", "PID-001", "--raise-tasks", principals_file=pfile, token="tok-obs")
            assert_rejected_result(self, r_obs_mut, "RULE.role_not_permitted")

            # Contributor raises 2 distinct issue IDs
            r_t1 = _run_cli(sdir, "view", "fit-check", "PID-001", "--raise-tasks", principals_file=pfile, token="tok-contrib")
            self.assertEqual(r_t1.returncode, 1, r_t1.stdout + r_t1.stderr)
            out1 = json.loads(r_t1.stdout)
            ids1 = [t["issue_id"] for t in out1["raised_tasks"]]
            self.assertEqual(len(ids1), 2)
            self.assertEqual(len(set(ids1)), 2)

            # Re-running with same unresolved problems reuses both IDs without duplicating
            r_t2 = _run_cli(sdir, "view", "fit-check", "PID-001", "--raise-tasks", principals_file=pfile, token="tok-contrib")
            out2 = json.loads(r_t2.stdout)
            self.assertEqual(out2["raised_tasks"], [])
            self.assertEqual(sorted(t["issue_id"] for t in out2["reused_tasks"]), sorted(ids1))

            # Adding a 3rd distinct problem allocates a 3rd distinct ID
            self.assertEqual(
                _run_cli(sdir, "pid", "add", "instrument.pt202", "--kind", "instrument", "--tag", "PT-202", "--sheet", "PID-001", "--role", "contributor").returncode,
                0,
            )
            r_t3 = _run_cli(sdir, "view", "fit-check", "PID-001", "--raise-tasks", principals_file=pfile, token="tok-contrib")
            out3 = json.loads(r_t3.stdout)
            self.assertEqual(len(out3["raised_tasks"]), 1)
            self.assertNotIn(out3["raised_tasks"][0]["issue_id"], ids1)

    def test_pid_batch_atomic_layout_prune_and_optional_evidence(self):
        with tempfile.TemporaryDirectory(prefix="sot_s2_batch_") as td:
            sdir = Path(td) / "pid-store"
            build_toy_pid_store(sdir)
            set_root(str(sdir))
            seq_before = cached_state()["head_seq"]

            # 1. Failing batch is atomic (all-or-nothing: 0 events committed)
            bad_ops = Path(td) / "bad_ops.json"
            bad_ops.write_text(json.dumps([
                {"op": "add", "id": "instrument.pt301", "kind": "instrument", "tag": "PT-301", "sheet": "PID-001"},
                {"op": "connect", "conn_id": "conn.bad", "connection_type": "impulse", "from_object": "process_line.l101", "from_port": "NO_SUCH_PORT", "to_object": "instrument.pt301", "to_port": "PROCESS"},
            ]), encoding="utf-8")
            r_bad = _run_cli(sdir, "pid", "batch", "--file", str(bad_ops), "--role", "contributor", "--actor", "pid-agent")
            assert_rejected_result(self, r_bad, "INV-05.dangling_port")
            set_root(str(sdir))
            self.assertEqual(cached_state()["head_seq"], seq_before)
            self.assertNotIn("instrument.pt301", cached_state()["entities"])

            # 2. Valid batch commits atomically with optional --evidence
            good_ops = Path(td) / "good_ops.json"
            good_ops.write_text(json.dumps({"ops": [
                {"op": "add", "id": "instrument.pt301", "kind": "instrument", "tag": "PT-301", "sheet": "PID-001", "data": {"function": "transmitter", "measured_variable": "pressure", "connected_to": {"object_id": "process_line.l101", "port_id": "TAP"}}},
                {"op": "connect", "conn_id": "conn.imp.pt301", "connection_type": "impulse", "from_object": "process_line.l101", "from_port": "TAP", "to_object": "instrument.pt301", "to_port": "PROCESS"},
                {"op": "layout_set", "sheet_id": "PID-001", "objects": {"instrument.pt301": {"x": 210, "y": 170, "width": 44, "height": 44}}},
            ]}), encoding="utf-8")
            r_ok = _run_cli(sdir, "pid", "batch", "--file", str(good_ops), "--role", "contributor", "--actor", "pid-agent", "--evidence", "drawing:PID-001-REV0")
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
            ok_out = json.loads(r_ok.stdout)
            self.assertEqual(ok_out["event_count"], 3)
            set_root(str(sdir))
            st = cached_state()
            self.assertIn("instrument.pt301", st["entities"])
            self.assertIn("conn.imp.pt301", st["v3_connections"])
            self.assertEqual(st["entities"]["instrument.pt301"]["provenance"]["evidence"][0]["ref"], "PID-001-REV0")

            # 3. layout prune cleans up orphaned hints when an object moves off-sheet
            self.assertEqual(_run_cli(sdir, "pid", "edit", "instrument.pt301", "--data", json.dumps({"sheet_id": "PID-002"}), "--role", "contributor").returncode, 0)
            r_prune = _run_cli(sdir, "pid", "layout", "prune", "PID-001", "--role", "contributor", "--actor", "layout-agent")
            self.assertEqual(r_prune.returncode, 0, r_prune.stdout + r_prune.stderr)
            prune_out = json.loads(r_prune.stdout)
            self.assertIn("instrument.pt301", prune_out["removed_objects"])
            set_root(str(sdir))
            self.assertNotIn("instrument.pt301", cached_state()["v3_layout_hints"]["PID-001"]["objects"])


if __name__ == "__main__":
    unittest.main()
