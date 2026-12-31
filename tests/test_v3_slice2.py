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
            self.assertNotEqual(r_dup.returncode, 0)
            self.assertIn("INV-05.duplicate_tag", r_dup.stderr)

            # 2. Dangling port on process_line rejected
            r_port = _run_cli(
                sdir, "pid", "add", "process_line.l999", "--kind", "process_line", "--tag", "2-P-999-CS150", "--sheet", "PID-001",
                "--data", json.dumps({"from_object": "equipment.v101", "from_port": "N99", "to_object": "equipment.p101", "to_port": "N1"}),
                "--role", "contributor",
            )
            self.assertNotEqual(r_port.returncode, 0)
            self.assertIn("INV-05.dangling_port", r_port.stderr)

            # 3. Invalid connection type rejected (process -> instrument, impulse -> equipment)
            r_ctype1 = _run_cli(
                sdir, "pid", "connect", "conn.bad.1", "--type", "process",
                "--from-object", "equipment.p101", "--from-port", "N2",
                "--to-object", "instrument.ft101", "--to-port", "PROCESS",
                "--role", "contributor",
            )
            self.assertNotEqual(r_ctype1.returncode, 0)
            self.assertIn("INV-05.invalid_connection_type", r_ctype1.stderr)

            r_ctype2 = _run_cli(
                sdir, "pid", "connect", "conn.bad.2", "--type", "impulse",
                "--from-object", "equipment.v101", "--from-port", "N2",
                "--to-object", "equipment.p101", "--to-port", "N1",
                "--role", "contributor",
            )
            self.assertNotEqual(r_ctype2.returncode, 0)
            self.assertIn("INV-05.invalid_connection_type", r_ctype2.stderr)

            # 4. Dangling line_spec_ref rejected
            r_spec = _run_cli(
                sdir, "pid", "add", "process_line.l998", "--kind", "process_line", "--tag", "2-P-998", "--sheet", "PID-001",
                "--data", json.dumps({"from_object": "equipment.v101", "from_port": "N2", "to_object": "equipment.p101", "to_port": "N1", "line_spec_ref": "line_spec.nonexistent"}),
                "--role", "contributor",
            )
            self.assertNotEqual(r_spec.returncode, 0)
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
            self.assertNotEqual(r_strict.returncode, 0)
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
            self.assertNotEqual(r_hoard.returncode, 0)
            self.assertIn("FR-30.generated_view_not_authority", r_hoard.stderr)

            # TAMPERED
            tampered = Path(td) / "PID-001-tampered.svg"
            tampered.write_text(svg_text.replace('"state_hash": "', '"state_hash": "deadbeef'), encoding="utf-8")
            r_tamp = _run_cli(sdir, "view", "verify-stamp", str(tampered))
            self.assertEqual(r_tamp.returncode, 1)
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
            self.assertNotEqual(r_obs.returncode, 0)

            # Enable governance -> agent cannot mint milestone.labeled, human can
            r_en = _run_cli(sdir, "propose", "--type", "store.governance_enabled", "--subject", "store", "--payload", json.dumps({"mode": "enforce"}), "--role", "admin", "--actor", "alice-eng", "--rationale", "enable gov", principals_file=pfile, token="tok-human")
            self.assertEqual(r_en.returncode, 0, r_en.stdout + r_en.stderr)
            r_ag_ms = _run_cli(sdir, "baseline", "milestone", "IFC-AGENT", "--role", "contributor", "--actor", "pid-bot", "--rationale", "agent try", principals_file=pfile, token="tok-agent")
            self.assertNotEqual(r_ag_ms.returncode, 0)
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


if __name__ == "__main__":
    unittest.main()
