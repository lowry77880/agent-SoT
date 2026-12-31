"""Tests for the deliverable review chain & assumption review queue (FR-29).

Every rule is tested through the real commit gate via CLI subprocesses and MCP tool calls.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOT = str(ROOT / "sot.py")


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_cli(store_dir, *args, principals_file=None, token=None, stdin_text=None):
    cmd = [sys.executable, SOT, "--root", str(store_dir)]
    if principals_file:
        cmd += ["--principals-file", str(principals_file)]
    if token:
        cmd += ["--principal-token", str(token)]
    cmd += list(args)
    return subprocess.run(cmd, input=stdin_text, capture_output=True, text=True)


def init_review_store(tmp_dir):
    store = Path(tmp_dir) / "store"
    pfile = Path(tmp_dir) / "principals.json"
    pfile.write_text(json.dumps({
        "tok-orig-agent": {"actor": "agent.originator", "role": "contributor", "principal_type": "agent"},
        "tok-coauthor-agent": {"actor": "agent.coauthor", "role": "contributor", "principal_type": "agent"},
        "tok-checker-agent": {"actor": "agent.checker", "role": "reviewer", "principal_type": "agent"},
        "tok-human-orig": {"actor": "human.originator", "role": "contributor", "principal_type": "human", "party": "engineering"},
        "tok-human-checker": {"actor": "human.checker", "role": "reviewer", "principal_type": "human", "party": "engineering"},
        "tok-human-approver": {"actor": "human.approver", "role": "admin", "principal_type": "human", "party": "owner"},
    }), encoding="utf-8")
    r = run_cli(store, "init", str(store), "--name", "review-sot", "--domain", "physical-engineering")
    assert r.returncode == 0, r.stderr + r.stdout
    return store, pfile


def append_raw(store, pfile, token, events):
    return run_cli(store, "append", "-", principals_file=pfile, token=token, stdin_text=json.dumps(events))


class TestDeliverableReviewChain(unittest.TestCase):
    def test_full_design_deliverable_chain_and_negative_gates(self):
        with tempfile.TemporaryDirectory() as td:
            store, pfile = init_review_store(td)

            # 1. Author assembly.wall.north (alice + bob co-author) with field-level & list assumptions
            r = append_raw(store, pfile, "tok-orig-agent", [{
                "type": "entity.created",
                "subject": "assembly.wall.north",
                "actor": "agent.originator",
                "role": "contributor",
                "timestamp": "2026-12-30T16:00:00-06:00",
                "rationale": "Initial north wall design",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Preliminary",
                "payload": {
                    "kind": "assembly",
                    "title": "North Exterior Wall",
                    "data": {
                        "nominal_r_value": 24,
                        "assumptions": ["Assume 2x6 framing at 16 in OC"],
                    },
                    "field_provenance": {
                        "nominal_r_value": {"kind": "assumed", "rationale": "Placeholder R-value before thermal calc"},
                    },
                    "refs": [],
                    "tags": ["envelope"],
                },
            }])
            self.assertEqual(r.returncode, 0, r.stderr)

            # Co-author revises content
            r = append_raw(store, pfile, "tok-coauthor-agent", [{
                "type": "entity.revised",
                "subject": "assembly.wall.north",
                "actor": "agent.coauthor",
                "role": "contributor",
                "timestamp": "2026-12-30T16:01:00-06:00",
                "rationale": "Add sheathing thickness",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Preliminary",
                "payload": {
                    "data": {"sheathing_in": 0.5},
                },
            }])
            self.assertEqual(r.returncode, 0, r.stderr)

            # Downstream dependent entity referencing assembly.wall.north
            r = append_raw(store, pfile, "tok-orig-agent", [{
                "type": "entity.created",
                "subject": "system.hvac.main",
                "actor": "agent.originator",
                "role": "contributor",
                "timestamp": "2026-12-30T16:02:00-06:00",
                "rationale": "HVAC sizing depends on north wall",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Preliminary",
                "payload": {
                    "kind": "system",
                    "title": "Main HVAC",
                    "data": {"cooling_tons": 3.5},
                    "refs": ["assembly.wall.north"],
                    "tags": ["hvac"],
                },
            }])
            self.assertEqual(r.returncode, 0, r.stderr)

            # NEGATIVE: self-check by originator denied
            r_self = run_cli(
                store, "review", "check", "assembly.wall.north",
                "--result", "pass", "--basis", "Self check attempt",
                "--role", "contributor", "--actor", "agent.originator",
                principals_file=pfile, token="tok-orig-agent",
            )
            assert_rejected_result(self, r_self, "FR-29.self_check_denied")
            self.assertIn("self_check_denied", r_self.stderr)

            # NEGATIVE: self-check by co-author also denied
            r_co = run_cli(
                store, "review", "check", "assembly.wall.north",
                "--result", "pass", "--basis", "Co-author check attempt",
                "--role", "contributor", "--actor", "agent.coauthor",
                principals_file=pfile, token="tok-coauthor-agent",
            )
            assert_rejected_result(self, r_co, "FR-29.self_check_denied")
            self.assertIn("self_check_denied", r_co.stderr)

            # POSITIVE: non-originator checker agent passes check
            r_chk = run_cli(
                store, "review", "check", "assembly.wall.north",
                "--result", "pass", "--basis", "Independently re-derived R-24 assembly UA=0.0417",
                "--role", "reviewer", "--actor", "agent.checker",
                principals_file=pfile, token="tok-checker-agent",
            )
            self.assertEqual(r_chk.returncode, 0, r_chk.stderr)

            st_doc = json.loads(run_cli(store, "review", "status", "assembly.wall.north", "--json").stdout)
            self.assertEqual(st_doc["status"], "Checked")

            # NEGATIVE/AUTO-RESET: any content edit after Checked drops status back to Draft
            r_edit = append_raw(store, pfile, "tok-human-orig", [{
                "type": "entity.revised",
                "subject": "assembly.wall.north",
                "actor": "human.originator",
                "role": "contributor",
                "timestamp": "2026-12-30T16:05:00-06:00",
                "rationale": "Change sheathing to 0.75 in",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Preliminary",
                "payload": {"data": {"sheathing_in": 0.75}},
            }])
            self.assertEqual(r_edit.returncode, 0, r_edit.stderr)

            st_after_edit = json.loads(run_cli(store, "review", "status", "assembly.wall.north", "--json").stdout)
            self.assertEqual(st_after_edit["status"], "Draft")
            self.assertIn("human.originator", st_after_edit["originators"])
            self.assertIsNotNone(st_after_edit["last_reset"])

            # Cannot issue-for-review directly from Draft
            r_skip = run_cli(
                store, "review", "issue", "assembly.wall.north", "--for-review",
                "--role", "reviewer", "--actor", "agent.checker",
                principals_file=pfile, token="tok-checker-agent",
            )
            assert_rejected_result(self, r_skip, "FR-29.invalid_transition")
            self.assertIn("invalid_transition", r_skip.stderr)

            # Re-check by non-originator checker agent -> Checked
            r_chk2 = run_cli(
                store, "review", "check", "assembly.wall.north",
                "--result", "pass", "--basis", "Re-derived UA with 0.75 in sheathing",
                "--role", "reviewer", "--actor", "agent.checker",
                principals_file=pfile, token="tok-checker-agent",
            )
            self.assertEqual(r_chk2.returncode, 0, r_chk2.stderr)

            # NEGATIVE: undispositioned assumptions block Issued for Review
            r_ifr_blk1 = run_cli(
                store, "review", "issue", "assembly.wall.north", "--for-review",
                "--role", "reviewer", "--actor", "agent.checker",
                principals_file=pfile, token="tok-checker-agent",
            )
            assert_rejected_result(self, r_ifr_blk1, "FR-29.completeness_gate_blocked")
            self.assertIn("completeness_gate_blocked", r_ifr_blk1.stderr)
            self.assertIn("assumption", r_ifr_blk1.stderr)

            # NEGATIVE: agent cannot accept an assumption
            r_ag_assump = run_cli(
                store, "review", "assume", "accept", "assembly.wall.north", "nominal_r_value",
                "--basis", "Agent trying to accept",
                "--role", "reviewer", "--actor", "agent.checker",
                principals_file=pfile, token="tok-checker-agent",
            )
            assert_rejected_result(self, r_ag_assump, "FR-22.human_principal_required")

            # NEGATIVE: human originator cannot accept their own deliverable's assumption
            r_ho_assump = run_cli(
                store, "review", "assume", "accept", "assembly.wall.north", "nominal_r_value",
                "--basis", "Originator trying to accept",
                "--role", "contributor", "--actor", "human.originator",
                principals_file=pfile, token="tok-human-orig",
            )
            assert_rejected_result(self, r_ho_assump, "FR-29.originator_assumption_denied")
            self.assertIn("originator_assumption_denied", r_ho_assump.stderr)

            # Return an assumption -> STILL blocks Issued for Review
            r_ret = run_cli(
                store, "review", "assume", "return", "assembly.wall.north", "nominal_r_value",
                "--basis", "Need manufacturer datasheet",
                "--role", "reviewer", "--actor", "human.checker",
                principals_file=pfile, token="tok-human-checker",
            )
            self.assertEqual(r_ret.returncode, 0, r_ret.stderr)
            r_ifr_blk_ret = run_cli(
                store, "review", "issue", "assembly.wall.north", "--for-review",
                "--role", "reviewer", "--actor", "agent.checker",
                principals_file=pfile, token="tok-checker-agent",
            )
            assert_rejected_result(self, r_ifr_blk_ret, "FR-29.completeness_gate_blocked")
            self.assertIn("returned", r_ifr_blk_ret.stderr)

            # Accept both assumptions as token-bound non-originator human
            for akey in ("nominal_r_value", "assumptions[0]"):
                r_acc = run_cli(
                    store, "review", "assume", "accept", "assembly.wall.north", akey,
                    "--basis", "Accepted for preliminary design phase per IECC CZ2A basis",
                    "--role", "reviewer", "--actor", "human.checker",
                    principals_file=pfile, token="tok-human-checker",
                )
                self.assertEqual(r_acc.returncode, 0, r_acc.stderr)

            # Add an open missing_input in scope -> blocks Issued for Review
            r_mi = run_cli(
                store, "ref", "add",
                "--from", "assembly.wall.north",
                "--page", "1",
                "--to", "DOC-MISSING-001",
                "--affects", "assembly.wall.north",
                "--context", "Wall thermal test report",
                "--role", "contributor", "--actor", "agent.originator",
                principals_file=pfile, token="tok-orig-agent",
            )
            self.assertEqual(r_mi.returncode, 0, r_mi.stderr)

            r_ifr_blk_mi = run_cli(
                store, "review", "issue", "assembly.wall.north", "--for-review",
                "--role", "reviewer", "--actor", "agent.checker",
                principals_file=pfile, token="tok-checker-agent",
            )
            assert_rejected_result(self, r_ifr_blk_mi, "FR-29.completeness_gate_blocked")
            self.assertIn("missing_input", r_ifr_blk_mi.stderr)

            # Register the missing document -> auto-resolves missing_input!
            r_doc = append_raw(store, pfile, "tok-human-approver", [{
                "type": "entity.created",
                "subject": "DOC-MISSING-001",
                "actor": "human.approver",
                "role": "admin",
                "timestamp": "2026-12-30T16:10:00-06:00",
                "rationale": "Register thermal test report",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Verified",
                "payload": {"kind": "document", "title": "Thermal Test Report", "data": {"doc_id": "DOC-MISSING-001", "revision": "A"}, "refs": [], "tags": []},
            }])
            self.assertEqual(r_doc.returncode, 0, r_doc.stderr)

            # Define a project requirement NOT traced to assembly.wall.north -> blocks Issued for Review
            r_req = append_raw(store, pfile, "tok-human-approver", [{
                "type": "requirement.defined",
                "subject": "requirement.wall.r_min",
                "actor": "human.approver",
                "role": "admin",
                "timestamp": "2026-12-30T16:11:00-06:00",
                "rationale": "Define wall thermal requirement",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Preliminary",
                "payload": {"kind": "requirement", "title": "Min Wall R-Value", "data": {"target": "system.hvac.main"}, "refs": [], "tags": []},
            }])
            self.assertEqual(r_req.returncode, 0, r_req.stderr)

            r_ifr_blk_req = run_cli(
                store, "review", "issue", "assembly.wall.north", "--for-review",
                "--role", "reviewer", "--actor", "agent.checker",
                principals_file=pfile, token="tok-checker-agent",
            )
            assert_rejected_result(self, r_ifr_blk_req, "FR-29.completeness_gate_blocked")
            self.assertIn("traced requirement", r_ifr_blk_req.stderr)

            # Link requirement to assembly.wall.north
            r_req2 = append_raw(store, pfile, "tok-human-approver", [{
                "type": "entity.revised",
                "subject": "requirement.wall.r_min",
                "actor": "human.approver",
                "role": "admin",
                "timestamp": "2026-12-30T16:12:00-06:00",
                "rationale": "Trace requirement to north wall",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Preliminary",
                "payload": {"data": {"target": "assembly.wall.north"}, "refs": ["assembly.wall.north"]},
            }])
            self.assertEqual(r_req2.returncode, 0, r_req2.stderr)

            # POSITIVE: completeness gate now passes -> Issued for Review!
            r_ifr = run_cli(
                store, "review", "issue", "assembly.wall.north", "--for-review",
                "--role", "reviewer", "--actor", "agent.checker",
                principals_file=pfile, token="tok-checker-agent",
            )
            self.assertEqual(r_ifr.returncode, 0, r_ifr.stderr)
            st_ifr = json.loads(run_cli(store, "review", "status", "assembly.wall.north", "--json").stdout)
            self.assertEqual(st_ifr["status"], "Issued for Review")

            # NEGATIVE: agent cannot approve
            r_ag_app = run_cli(
                store, "review", "approve", "assembly.wall.north", "--stage", "checker",
                "--role", "reviewer", "--actor", "agent.checker",
                principals_file=pfile, token="tok-checker-agent",
            )
            assert_rejected_result(self, r_ag_app, "FR-22.human_principal_required")

            # NEGATIVE: unauthenticated caller cannot approve
            r_unauth_app = run_cli(
                store, "review", "approve", "assembly.wall.north", "--stage", "checker",
                "--role", "reviewer", "--actor", "human.checker",
            )
            assert_rejected_result(self, r_unauth_app, "FR-22.human_principal_required")

            # NEGATIVE: approver cannot sign before checker
            r_early_app = run_cli(
                store, "review", "approve", "assembly.wall.north", "--stage", "approver",
                "--role", "admin", "--actor", "human.approver",
                principals_file=pfile, token="tok-human-approver",
            )
            assert_rejected_result(self, r_early_app, "FR-29.checker_approval_required")
            self.assertIn("checker_approval_required", r_early_app.stderr)

            # NEGATIVE: originator human cannot approve
            r_orig_app = run_cli(
                store, "review", "approve", "assembly.wall.north", "--stage", "checker",
                "--role", "contributor", "--actor", "human.originator",
                principals_file=pfile, token="tok-human-orig",
            )
            assert_rejected_result(self, r_orig_app, "FR-29.originator_approval_denied")
            self.assertIn("originator_approval_denied", r_orig_app.stderr)

            # POSITIVE: human checker approves
            r_hchk = run_cli(
                store, "review", "approve", "assembly.wall.north", "--stage", "checker",
                "--role", "reviewer", "--actor", "human.checker",
                "--rationale", "Checked calculations and assumptions",
                principals_file=pfile, token="tok-human-checker",
            )
            self.assertEqual(r_hchk.returncode, 0, r_hchk.stderr)

            # NEGATIVE: SAME human cannot also be the approver
            r_same = run_cli(
                store, "review", "approve", "assembly.wall.north", "--stage", "approver",
                "--role", "reviewer", "--actor", "human.checker",
                "--rationale", "Trying to self-approve as approver",
                principals_file=pfile, token="tok-human-checker",
            )
            assert_rejected_result(self, r_same, "FR-29.same_checker_and_approver")
            self.assertIn("same_checker_and_approver", r_same.stderr)

            # POSITIVE: DIFFERENT human approver signs -> Approved
            r_happ = run_cli(
                store, "review", "approve", "assembly.wall.north", "--stage", "approver",
                "--role", "admin", "--actor", "human.approver",
                "--rationale", "Approved for IFC",
                principals_file=pfile, token="tok-human-approver",
            )
            self.assertEqual(r_happ.returncode, 0, r_happ.stderr)
            st_app = json.loads(run_cli(store, "review", "status", "assembly.wall.north", "--json").stdout)
            self.assertEqual(st_app["status"], "Approved")

            # NEGATIVE: agent cannot issue IFC
            r_ag_iss = run_cli(
                store, "review", "issue", "assembly.wall.north", "--purpose", "IFC",
                "--role", "reviewer", "--actor", "agent.checker",
                principals_file=pfile, token="tok-checker-agent",
            )
            assert_rejected_result(self, r_ag_iss, "FR-22.human_principal_required")

            # POSITIVE: human issues IFC -> creates enforcing baseline
            r_ifc = run_cli(
                store, "review", "issue", "assembly.wall.north", "--purpose", "IFC",
                "--role", "admin", "--actor", "human.approver",
                "--rationale", "Issue north wall IFC",
                principals_file=pfile, token="tok-human-approver",
            )
            self.assertEqual(r_ifc.returncode, 0, r_ifc.stderr)
            ifc_out = json.loads(r_ifc.stdout)
            self.assertEqual(ifc_out["status"], "Issued")
            self.assertEqual(ifc_out["purpose"], "IFC")
            self.assertTrue(ifc_out["baseline_id"].startswith("baseline.issue."))

            # NEGATIVE: post-Issued edit without an approved CR is DENIED
            r_nocr = append_raw(store, pfile, "tok-orig-agent", [{
                "type": "entity.revised",
                "subject": "assembly.wall.north",
                "actor": "agent.originator",
                "role": "contributor",
                "timestamp": "2026-12-30T16:20:00-06:00",
                "rationale": "Uncontrolled edit after IFC",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Preliminary",
                "payload": {"data": {"sheathing_in": 1.0}},
            }])
            assert_rejected_result(self, r_nocr, "RULE.under_change_control_since_baseline_revision_requires")
            self.assertIn("change_control", r_nocr.stderr)

            # POSITIVE: create & approve a CR, then revise -> succeeds, resets to Draft, flags downstream HVAC suspect!
            r_cr = run_cli(
                store, "cr", "create", "cr.wall.001",
                "--title", "Increase sheathing thickness",
                "--targets", "assembly.wall.north",
                "--role", "contributor", "--actor", "agent.originator",
                "--rationale", "Structural stiffening",
                principals_file=pfile, token="tok-orig-agent",
            )
            self.assertEqual(r_cr.returncode, 0, r_cr.stderr)
            r_cr_app = run_cli(
                store, "cr", "transition", "cr.wall.001", "--to", "approved",
                "--role", "admin", "--actor", "human.approver",
                "--rationale", "Approve CR",
                principals_file=pfile, token="tok-human-approver",
            )
            self.assertEqual(r_cr_app.returncode, 0, r_cr_app.stderr)

            r_rev_cr = append_raw(store, pfile, "tok-orig-agent", [{
                "type": "entity.revised",
                "subject": "assembly.wall.north",
                "actor": "agent.originator",
                "role": "contributor",
                "timestamp": "2026-12-30T16:25:00-06:00",
                "rationale": "Apply approved CR cr.wall.001",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Preliminary",
                "payload": {"data": {"sheathing_in": 1.0}, "change_request_ref": "cr.wall.001"},
            }])
            self.assertEqual(r_rev_cr.returncode, 0, r_rev_cr.stderr)

            # Status dropped back to Draft, originator set reset to only post-approval author!
            st_post = json.loads(run_cli(store, "review", "status", "assembly.wall.north", "--json").stdout)
            self.assertEqual(st_post["status"], "Draft")
            self.assertEqual(st_post["originators"], ["agent.originator"])

            # Downstream dependent system.hvac.main is now flagged suspect!
            r_sus = run_cli(store, "view", "suspect", "--format", "json")
            self.assertEqual(r_sus.returncode, 0, r_sus.stderr)
            sus_doc = json.loads(r_sus.stdout)
            sus_items = sus_doc.get("items") or sus_doc.get("suspect_items") or []
            self.assertTrue(
                any(i.get("kind") == "issued_deliverable_downstream_suspect" and i.get("subject") == "system.hvac.main" for i in sus_items),
                f"Expected downstream suspect for system.hvac.main, got: {sus_items}",
            )

    def test_calculation_deliverable_and_post_issue_cr(self):
        with tempfile.TemporaryDirectory() as td:
            store, pfile = init_review_store(td)
            disc = json.loads(run_cli(store, "discover", "--json").stdout)
            iset = (disc.get("input_sets") or ["input_set.default"])[0]
            if isinstance(iset, dict): iset = iset.get("id")
            r = append_raw(store, pfile, "tok-orig-agent", [{
                "type": "calc.bound",
                "subject": "calc.heat_loss",
                "actor": "agent.originator",
                "role": "contributor",
                "timestamp": "2026-12-30T16:00:00-06:00",
                "rationale": "Bind heat loss calc",
                "evidence": [],
                "parents": [],
                "input_set": iset,
                "status": "Calculated",
                "payload": {
                    "engine": {"name": "manual-j", "version": "8.0"},
                    "inputs": [],
                    "result": {"btu_hr": 28500},
                },
            }])
            self.assertEqual(r.returncode, 0, r.stderr)

            # Check -> IFR -> Checker approve -> Approver approve -> Issue IFD
            self.assertEqual(run_cli(store, "review", "check", "calc.heat_loss", "--result", "pass", "--basis", "Re-derived 28.5 kBTU/hr", "--role", "reviewer", "--actor", "agent.checker", principals_file=pfile, token="tok-checker-agent").returncode, 0)
            self.assertEqual(run_cli(store, "review", "issue", "calc.heat_loss", "--for-review", "--role", "reviewer", "--actor", "agent.checker", principals_file=pfile, token="tok-checker-agent").returncode, 0)
            self.assertEqual(run_cli(store, "review", "approve", "calc.heat_loss", "--role", "reviewer", "--actor", "human.checker", principals_file=pfile, token="tok-human-checker").returncode, 0)
            self.assertEqual(run_cli(store, "review", "approve", "calc.heat_loss", "--role", "admin", "--actor", "human.approver", principals_file=pfile, token="tok-human-approver").returncode, 0)
            self.assertEqual(run_cli(store, "review", "issue", "calc.heat_loss", "--purpose", "IFD", "--role", "admin", "--actor", "human.approver", principals_file=pfile, token="tok-human-approver").returncode, 0)

            # Post-IFD calc.run_recorded without approved CR is DENIED
            r_bad_run = append_raw(store, pfile, "tok-orig-agent", [{
                "type": "calc.run_recorded",
                "subject": "calc.heat_loss",
                "actor": "agent.originator",
                "role": "contributor",
                "timestamp": "2026-12-30T16:15:00-06:00",
                "rationale": "Uncontrolled rerun after IFD",
                "evidence": [],
                "parents": [],
                "input_set": iset,
                "status": "Calculated",
                "payload": {"input_hash": "sha256:test", "result": {"btu_hr": 31000}},
            }])
            assert_rejected_result(self, r_bad_run, "FR-29.issued_requires_cr")
            self.assertIn("issued_requires_cr", r_bad_run.stderr)

    def test_queue_handover_and_mcp_tools(self):
        with tempfile.TemporaryDirectory() as td:
            store, pfile = init_review_store(td)
            append_raw(store, pfile, "tok-orig-agent", [{
                "type": "entity.created",
                "subject": "assembly.roof.main",
                "actor": "agent.originator",
                "role": "contributor",
                "timestamp": "2026-12-30T16:00:00-06:00",
                "rationale": "Roof assembly with assumption",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Preliminary",
                "payload": {
                    "kind": "assembly",
                    "title": "Main Roof",
                    "data": {"nominal_r_value": 49},
                    "field_provenance": {"nominal_r_value": {"kind": "assumed", "rationale": "Preliminary attic insulation"}},
                    "refs": [],
                    "tags": [],
                },
            }])

            # CLI queue JSON & Markdown
            rq_json = run_cli(store, "review", "queue", "--json")
            self.assertEqual(rq_json.returncode, 0, rq_json.stderr)
            q = json.loads(rq_json.stdout)
            self.assertEqual(q["summary"]["pending_assumptions"], 1)
            self.assertGreaterEqual(q["summary"]["awaiting_check"], 1)

            rq_md = run_cli(store, "review", "queue")
            self.assertEqual(rq_md.returncode, 0, rq_md.stderr)
            self.assertIn("Deliverable Review & Assumption Queue", rq_md.stdout)

            # Handover brief includes Section 11 & review_queue JSON
            ho_json = run_cli(store, "handover", "--json")
            self.assertEqual(ho_json.returncode, 0, ho_json.stderr)
            ho = json.loads(ho_json.stdout)
            self.assertIn("review_queue", ho)
            self.assertEqual(ho["review_queue"]["summary"]["pending_assumptions"], 1)

            ho_md = run_cli(store, "handover")
            self.assertEqual(ho_md.returncode, 0, ho_md.stderr)
            self.assertIn("## 11. Deliverable Review & Assumption Queue", ho_md.stdout)

            # MCP tools listed and callable
            import sot_pkg.core as core_mod
            from sot_pkg.mcp_server import build_mcp_tools, handle_mcp_message
            tool_names = {t["name"] for t in build_mcp_tools()}
            self.assertIn("review", tool_names)

            prev_root = core_mod.ROOT
            try:
                core_mod.set_root(str(store))
                resp = handle_mcp_message({
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "review", "arguments": {"action": "queue"}},
                })
                self.assertNotIn("error", resp)
                txt = resp["result"]["content"][0]["text"]
                mcp_q = json.loads(txt)
                self.assertEqual(mcp_q["summary"]["pending_assumptions"], 1)

                # Call review-check via MCP
                resp_chk = handle_mcp_message({
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "review",
                        "arguments": {
                            "action": "check",
                            "subject": "assembly.roof.main",
                            "result": "pass",
                            "basis": "Independent R-49 check",
                            "role": "reviewer",
                            "actor": "agent.checker",
                        },
                    },
                })
                self.assertNotIn("error", resp_chk)
                self.assertFalse(resp_chk["result"].get("isError", False), resp_chk)
            finally:
                core_mod.set_root(prev_root)


    def test_open_conflict_and_stale_assumption_block_issued_for_review(self):
        with tempfile.TemporaryDirectory() as td:
            store, pfile = init_review_store(td)
            r = append_raw(store, pfile, "tok-orig-agent", [{
                "type": "entity.created",
                "subject": "assembly.floor.slab",
                "actor": "agent.originator",
                "role": "contributor",
                "timestamp": "2026-12-30T16:00:00-06:00",
                "rationale": "Slab with conflict and assumption",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Preliminary",
                "payload": {
                    "kind": "assembly",
                    "title": "Slab on Grade",
                    "data": {"thickness_in": 4.0, "psi": 3500},
                    "field_provenance": {
                        "thickness_in": {"kind": "assumed", "rationale": "Initial slab thickness"},
                        "psi": {"kind": "conflicted", "competing": [{"value": 3000, "source": "geotech_a"}, {"value": 3500, "source": "geotech_b"}], "rationale": "Two geotech notes disagree"},
                    },
                    "refs": [],
                    "tags": [],
                },
            }])
            self.assertEqual(r.returncode, 0, r.stderr)

            # Check pass -> Checked
            self.assertEqual(run_cli(store, "review", "check", "assembly.floor.slab", "--result", "pass", "--basis", "Re-derived slab moment", "--role", "reviewer", "--actor", "agent.checker", principals_file=pfile, token="tok-checker-agent").returncode, 0)
            # Accept assumption
            self.assertEqual(run_cli(store, "review", "assume", "accept", "assembly.floor.slab", "thickness_in", "--basis", "OK for schematic", "--role", "reviewer", "--actor", "human.checker", principals_file=pfile, token="tok-human-checker").returncode, 0)

            # Open conflict still blocks Issued for Review!
            r_conf_blk = run_cli(store, "review", "issue", "assembly.floor.slab", "--for-review", "--role", "reviewer", "--actor", "agent.checker", principals_file=pfile, token="tok-checker-agent")
            assert_rejected_result(self, r_conf_blk, "FR-29.completeness_gate_blocked")
            self.assertIn("open conflict", r_conf_blk.stderr)

            # Edit assumed value -> drops to Draft AND invalidates prior assumption acceptance (stale)!
            r_edit = append_raw(store, pfile, "tok-orig-agent", [{
                "type": "entity.revised",
                "subject": "assembly.floor.slab",
                "actor": "agent.originator",
                "role": "contributor",
                "timestamp": "2026-12-30T16:10:00-06:00",
                "rationale": "Change assumed thickness to 5 in",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Preliminary",
                "payload": {"data": {"thickness_in": 5.0}},
            }])
            self.assertEqual(r_edit.returncode, 0, r_edit.stderr)
            st_doc = json.loads(run_cli(store, "review", "status", "assembly.floor.slab", "--json").stdout)
            self.assertEqual(st_doc["status"], "Draft")
            thick_a = [a for a in st_doc["assumptions"] if a["key"] == "thickness_in"][0]
            self.assertEqual(thick_a["disposition"]["effective_state"], "stale")

            # Return with comments keeps status in Draft
            r_rwc = run_cli(store, "review", "check", "assembly.floor.slab", "--result", "return_with_comments", "--basis", "Slab thickness changed without calc update", "--comment", "Update rebar calc", "--role", "reviewer", "--actor", "agent.checker", principals_file=pfile, token="tok-checker-agent")
            self.assertEqual(r_rwc.returncode, 0, r_rwc.stderr)
            st_rwc = json.loads(run_cli(store, "review", "status", "assembly.floor.slab", "--json").stdout)
            self.assertEqual(st_rwc["status"], "Draft")


if __name__ == "__main__":
    unittest.main()
