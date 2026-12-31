"""Unit and real-CLI/MCP contract tests for v3 Governed Reads (§3.12, INV-23)."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOT_PY = str(REPO / "sot.py")
sys.path.insert(0, str(REPO))

from sot_pkg import core
from sot_pkg.gov_principals import clear_principal_context, set_principal_context
from sot_pkg.governed_reads import (
    parse_read_mode,
    resolve_consumer_class,
    resolve_display_item,
    resolve_entity_read,
    resolve_field,
)
from sot_pkg.mcp_server import handle_mcp_message
from tests.rejection_helpers import assert_rejected_result


def _cli(root, *args, principals_file=None, token=None):
    cmd = [sys.executable, SOT_PY, "--root", str(root)]
    if principals_file:
        cmd.extend(["--principals-file", str(principals_file)])
    if token:
        cmd.extend(["--principal-token", token])
    cmd.extend(args)
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(REPO))


def _ok(tc, root, *args, principals_file=None, token=None):
    r = _cli(root, *args, principals_file=principals_file, token=token)
    tc.assertEqual(r.returncode, 0, f"CLI failed {args}:\nSTDOUT: {r.stdout}\nSTDERR: {r.stderr}")
    return r


class TestGovernedReadsUnit(unittest.TestCase):
    def setUp(self):
        self._prev_root = core.ROOT
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "store"
        self.pfile = Path(self.tmp.name) / "principals.json"
        self.pfile.write_text(json.dumps({
            "tok-admin": {"actor": "nadia.admin", "role": "admin", "principal_type": "human", "party": "owner"},
            "tok-rev": {"actor": "bram.rev", "role": "reviewer", "principal_type": "human", "party": "client"},
            "tok-agent": {"actor": "sorrel.eng", "role": "contributor", "principal_type": "agent"},
        }, indent=2), encoding="utf-8")
        _ok(self, self.root, "init", "--v3", "--name", "gr-unit", "--title", "GR Unit", str(self.root))

    def tearDown(self):
        core.set_root(self._prev_root)
        self.tmp.cleanup()

    def test_unit_fact_ref_cycle_missing_and_provisional_propagation(self):
        """$fact_ref resolves in active read_mode, propagates provisional status, and blocks on cycles and missing targets."""
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.a",
            "--payload", json.dumps({"kind": "equipment", "title": "A", "data": {"p_op": {"value": 50, "unit": "bar"}}}),
            "--field-provenance", json.dumps({"p_op": {"basis": "assumed", "rationale": "initial estimate"}}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "create A",
            "--evidence", "preliminary note", principals_file=self.pfile, token="tok-agent")
        _ok(self, self.root, "governed-reads", "accept", "eq.a", "--field", "p_op", "--as-working-basis",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "accept working basis",
            principals_file=self.pfile, token="tok-admin")

        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.b",
            "--payload", json.dumps({"kind": "equipment", "title": "B", "data": {
                "p_ref": {"$fact_ref": {"entity": "eq.a", "field": "p_op"}},
            }}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "create B",
            "--evidence", "ref test", principals_file=self.pfile, token="tok-agent")
        _ok(self, self.root, "governed-reads", "accept", "eq.b", "--field", "p_ref",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "accept p_ref",
            principals_file=self.pfile, token="tok-admin")

        core.set_root(str(self.root))
        ev_file = self.root / "events" / "events.jsonl"
        before_sha = hashlib.sha256(ev_file.read_bytes()).hexdigest()

        st = core.cached_state()
        r_ref = resolve_field(st, "eq.b", "p_ref", read_mode="governing")
        self.assertEqual(r_ref["value"], 50)
        self.assertEqual(r_ref["unit"], "bar")
        self.assertEqual(r_ref["fact_ref"], {"entity": "eq.a", "field": "p_op"})
        self.assertEqual(r_ref["status"], "provisional")
        self.assertIn("provisional", r_ref["statuses"])
        self.assertTrue(r_ref["root_causes"])

        r_compact = resolve_field(st, "eq.b", "p_ref", read_mode="governing", compact=True)
        self.assertEqual(r_compact["status"], "provisional")
        self.assertTrue(r_compact["root_causes"])
        self.assertIn("pending_proposals", r_compact)

        # Missing and cyclic $fact_ref return blocked status
        st_syn = dict(st)
        st_syn["entities"] = dict(st["entities"], **{"eq.b": dict(st["entities"]["eq.b"], data={
            **st["entities"]["eq.b"]["data"],
            "p_missing": {"$fact_ref": {"entity": "eq.ghost", "field": "x"}},
            "p_cyc": {"$fact_ref": {"entity": "eq.b", "field": "p_cyc"}},
        })})
        r_miss = resolve_field(st_syn, "eq.b", "p_missing", read_mode="head")
        self.assertEqual(r_miss["status"], "blocked")
        self.assertIsNone(r_miss["value"])

        r_cyc = resolve_field(st_syn, "eq.b", "p_cyc", read_mode="head")
        self.assertEqual(r_cyc["status"], "blocked")
        self.assertIsNone(r_cyc["value"])

        after_sha = hashlib.sha256(ev_file.read_bytes()).hexdigest()
        self.assertEqual(before_sha, after_sha)

    def test_unit_disposed_proposal_never_governs_and_defaults_to_judgement(self):
        """Disposed (rejected/refused/withdrawn) proposals never govern and cannot be accepted; unclassified consumers default to judgement."""
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.v1",
            "--payload", json.dumps({"kind": "equipment", "title": "V1", "data": {"p": {"value": 100, "unit": "bar"}}}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "init",
            "--evidence", "basis", principals_file=self.pfile, token="tok-agent")
        _ok(self, self.root, "governed-reads", "accept", "eq.v1", "--field", "p",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "accept 100",
            principals_file=self.pfile, token="tok-admin")

        r_bad = json.loads(_ok(self, self.root, "propose", "--type", "entity.revised", "--subject", "eq.v1",
            "--payload", json.dumps({"data": {"p": {"value": 999, "unit": "bar"}}}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "bad reading",
            "--evidence", "faulty gauge", principals_file=self.pfile, token="tok-agent").stdout)
        bad_eid = r_bad["event"]["event_id"]

        _ok(self, self.root, "governed-reads", "dispose", "eq.v1", "--field", "p", "--event-id", bad_eid,
            "--disposition", "rejected", "--role", "admin", "--actor", "nadia.admin", "--rationale", "reject faulty gauge",
            principals_file=self.pfile, token="tok-admin")

        r_rej = _cli(self.root, "governed-reads", "accept", "eq.v1", "--field", "p", "--event-id", bad_eid,
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "try accept rejected",
            principals_file=self.pfile, token="tok-admin")
        assert_rejected_result(self, r_rej, "INV-23.proposal_disposed")

        res = json.loads(_ok(self, self.root, "governed-reads", "resolve", "eq.v1", "--field", "p").stdout)
        self.assertEqual(res["value"], 100)
        self.assertEqual(res["pending_proposals"], [])

        core.set_root(str(self.root))
        st = core.cached_state()
        self.assertEqual(resolve_consumer_class(st, "unknown.consumer"), "judgement")
        self.assertEqual(resolve_consumer_class(st, "any.callout", consumer_kind="callout"), "display_only")


class TestGovernedReadsContracts(unittest.TestCase):
    def setUp(self):
        self._prev_root = core.ROOT
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "store"
        self.pfile = Path(self.tmp.name) / "principals.json"
        self.pfile.write_text(json.dumps({
            "tok-admin": {"actor": "nadia.admin", "role": "admin", "principal_type": "human", "party": "owner"},
            "tok-rev": {"actor": "bram.rev", "role": "reviewer", "principal_type": "human", "party": "client"},
            "tok-agent": {"actor": "sorrel.eng", "role": "contributor", "principal_type": "agent"},
        }, indent=2), encoding="utf-8")
        _ok(self, self.root, "init", "--v3", "--name", "gr-demo", "--title", "GR Demo", str(self.root))

    def tearDown(self):
        core.set_root(self._prev_root)
        self.tmp.cleanup()

    def test_contract_six_step_demonstration_cli_and_mcp(self):
        """All 6 demonstration steps through real CLI and MCP: 100 bar accepted -> lab 110 pending -> accept 110 -> display_only changed + judgement suspect -> agent design_pressure governs only after approval -> baseline & issued drawing still 100 -> candidate-only -> CLI == MCP."""
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.v101",
            "--payload", json.dumps({"kind": "equipment", "title": "Separator V-101", "data": {
                "operating_pressure": {"value": 100, "unit": "bar"},
                "design_pressure": {"value": 115, "unit": "bar"},
                "corrosion_allowance": {"value": 3, "unit": "mm"},
            }}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "initial V-101",
            "--evidence", "BoD Rev A", principals_file=self.pfile, token="tok-agent")

        acc_op1 = json.loads(_ok(self, self.root, "governed-reads", "accept", "eq.v101", "--field", "operating_pressure",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "accept 100 bar",
            principals_file=self.pfile, token="tok-admin").stdout)["events"][0]["event_id"]
        acc_dp1 = json.loads(_ok(self, self.root, "governed-reads", "accept", "eq.v101", "--field", "design_pressure",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "accept 115 bar",
            principals_file=self.pfile, token="tok-admin").stdout)["events"][0]["event_id"]

        _ok(self, self.root, "governed-reads", "classify", "view.pid_01:callout_v101_op", "--class", "display_only",
            "--kind", "callout", "--item-key", "callout_v101_op",
            "--fact-ref", '{"entity":"eq.v101","field":"operating_pressure"}', "--unit", "bar", "--label", "Op. Pressure", "--precision", "1",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "P&ID callout",
            principals_file=self.pfile, token="tok-admin")
        _ok(self, self.root, "bind-calc", "--id", "calc.vessel_dp", "--input-set", "baseline-v1",
            "--tool", "vessel-dp", "--tool-version", "1.0", "--input", "eq.v101",
            "--result", json.dumps({"design_pressure_bar": 115}), "--read-mode", "governing",
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "vessel design pressure calc",
            principals_file=self.pfile, token="tok-agent")

        _ok(self, self.root, "baseline", "create", "base.rev_a", "--freeze-kind", "design_freeze",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "freeze Rev A at 100 bar",
            principals_file=self.pfile, token="tok-admin")
        _ok(self, self.root, "governed-reads", "issue-view", "view.pid_01", "--revision", "Rev A",
            "--baseline", "base.rev_a", "--entities", "eq.v101",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "issue Rev A P&ID",
            principals_file=self.pfile, token="tok-admin")

        # STEP 1: Record lab evidence proposing 110 bar; default read returns 100 bar + pending 110 bar
        _ok(self, self.root, "propose", "--type", "entity.revised", "--subject", "eq.v101",
            "--payload", json.dumps({"data": {"operating_pressure": {"value": 110, "unit": "bar"}}}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "lab report 110 bar",
            "--evidence", "lab-report-2026-12", principals_file=self.pfile, token="tok-agent")

        rd1 = json.loads(_ok(self, self.root, "read", "eq.v101").stdout)
        self.assertEqual(rd1["read_receipt"]["read_mode"], "governing")
        op1 = rd1["result"]["governed_fields"]["operating_pressure"]
        self.assertEqual(op1["value"], 100)
        self.assertEqual(op1["unit"], "bar")
        self.assertEqual(len(op1["pending_proposals"]), 1)
        self.assertEqual(op1["pending_proposals"][0]["value"], 110)

        # STEP 2: Accept 110 bar (superseding acc_op1) -> display_only shows 110 bar marked changed; judgement calc goes suspect
        _ok(self, self.root, "governed-reads", "accept", "eq.v101", "--field", "operating_pressure",
            "--supersedes", acc_op1,
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "accept 110 bar lab basis",
            principals_file=self.pfile, token="tok-admin")

        disp2 = json.loads(_ok(self, self.root, "governed-reads", "display-item", "view.pid_01", "callout_v101_op",
            "--entity", "eq.v101", "--field", "operating_pressure").stdout)
        self.assertEqual(disp2["value"], 110)
        self.assertTrue(disp2["changed_since_last_issue"])
        self.assertEqual(disp2["previous_issued_value"], 100)
        self.assertEqual(disp2["last_issued_revision"], "Rev A")

        disp2_again = json.loads(_ok(self, self.root, "governed-reads", "display-item", "view.pid_01", "callout_v101_op",
            "--entity", "eq.v101", "--field", "operating_pressure").stdout)
        self.assertTrue(disp2_again["changed_since_last_issue"])

        core.set_root(str(self.root))
        from sot_pkg.governance import compute_suspect_items
        sus = compute_suspect_items(core.cached_state())
        self.assertTrue(any(s.get("id") == "calc.vessel_dp" for s in sus), f"Expected calc.vessel_dp suspect: {sus}")

        # STEP 3: Agent proposes revised design_pressure 125 bar -> governs ONLY after approval
        _ok(self, self.root, "propose", "--type", "entity.revised", "--subject", "eq.v101",
            "--payload", json.dumps({"data": {"design_pressure": {"value": 125, "unit": "bar"}}}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "propose revised design pressure",
            "--evidence", "calc.vessel_dp rerun", principals_file=self.pfile, token="tok-agent")

        rd3_before = json.loads(_ok(self, self.root, "read", "eq.v101").stdout)
        dp_before = rd3_before["result"]["governed_fields"]["design_pressure"]
        self.assertEqual(dp_before["value"], 115)
        self.assertEqual(dp_before["pending_proposals"][0]["value"], 125)

        _ok(self, self.root, "governed-reads", "accept", "eq.v101", "--field", "design_pressure",
            "--supersedes", acc_dp1,
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "approve 125 bar design pressure",
            principals_file=self.pfile, token="tok-admin")

        rd3_after = json.loads(_ok(self, self.root, "read", "eq.v101").stdout)
        self.assertEqual(rd3_after["result"]["governed_fields"]["design_pressure"]["value"], 125)

        # STEP 4: Earlier baseline and previously issued drawing still show 100 bar
        rd_base = json.loads(_ok(self, self.root, "read", "eq.v101", "--read-mode", "baseline:base.rev_a").stdout)
        self.assertEqual(rd_base["result"]["governed_fields"]["operating_pressure"]["value"], 100)

        iss_a = json.loads(_ok(self, self.root, "governed-reads", "show-issued", "view.pid_01", "--revision", "Rev A").stdout)
        self.assertEqual((iss_a.get("issued_revision") or iss_a)["pinned_items"]["callout_v101_op"]["value"], 100)

        # STEP 5: Field with no accepted value (corrosion_allowance) is candidate-only, never governing
        ca = rd3_after["result"]["governed_fields"]["corrosion_allowance"]
        self.assertIsNone(ca["value"])
        self.assertEqual(ca["status"], "candidate-only")
        self.assertEqual(ca["pending_proposals"][0]["value"], 3)
        self.assertIsNone(rd3_after["result"]["data"]["corrosion_allowance"])

        # STEP 6: CLI and MCP produce identical results
        cli_gov = json.loads(_ok(self, self.root, "governed-reads", "resolve", "eq.v101", "--field", "operating_pressure").stdout)
        cli_base = json.loads(_ok(self, self.root, "governed-reads", "resolve", "eq.v101", "--field", "operating_pressure", "--read-mode", "baseline:base.rev_a").stdout)
        cli_disp = json.loads(_ok(self, self.root, "governed-reads", "display-item", "view.pid_01", "callout_v101_op", "--entity", "eq.v101", "--field", "operating_pressure").stdout)

        core.set_root(str(self.root))
        set_principal_context(principal_type="agent", assurance="token_bound", actor="sorrel.eng", role="contributor")
        try:
            def _mcp_json(tool, args):
                resp = handle_mcp_message({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": args}})
                self.assertNotIn("error", resp, f"MCP {tool} error: {resp}")
                self.assertFalse(resp["result"].get("isError"), f"MCP {tool} isError: {resp}")
                return json.loads(resp["result"]["content"][0]["text"])

            mcp_gov = _mcp_json("governed_resolve", {"entity_id": "eq.v101", "field": "operating_pressure"})
            mcp_base = _mcp_json("governed_resolve", {"entity_id": "eq.v101", "field": "operating_pressure", "read_mode": "baseline:base.rev_a"})
            mcp_disp = _mcp_json("governed_display_item", {"view_id": "view.pid_01", "item_key": "callout_v101_op", "entity": "eq.v101", "field": "operating_pressure"})
            self.assertEqual(cli_gov, mcp_gov)
            self.assertEqual(cli_base, mcp_base)
            self.assertEqual(cli_disp, mcp_disp)
        finally:
            clear_principal_context()

    def test_contract_edge_cases_conflicts_reclassification_calc_migration_and_head_provisional(self):
        """Edge cases: conflicting acceptances, governed judgement->display_only reclassification, display_only forbidding calculation, migration inferring only from real records, head reads marking outputs provisional."""
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.x1",
            "--payload", json.dumps({"kind": "equipment", "title": "X-1", "data": {
                "temp": {"value": 200, "unit": "C"},
                "unapproved_note": "draft only",
            }}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "create X-1",
            "--evidence", "seed", principals_file=self.pfile, token="tok-agent")

        # 1. Opt-in migration BEFORE any acceptance must NOT treat current fields as accepted; puts them in migration_debt
        mig_plan = json.loads(_ok(self, self.root, "governed-reads", "migrate").stdout)
        debt_fields = {(d["entity_id"], d["field"]) for d in mig_plan["migration_debt"]}
        self.assertIn(("eq.x1", "temp"), debt_fields)
        self.assertIn(("eq.x1", "unapproved_note"), debt_fields)
        self.assertEqual(mig_plan["summary"]["inferred_count"], 0)

        # Create a signed baseline freezing eq.x1.temp (200 C), then add a new unapproved field 'extra'
        _ok(self, self.root, "baseline", "create", "base.signed1", "--freeze-kind", "design_freeze",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "signed baseline",
            principals_file=self.pfile, token="tok-admin")
        _ok(self, self.root, "propose", "--type", "entity.revised", "--subject", "eq.x1",
            "--payload", json.dumps({"data": {"extra": "never_approved"}}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "add unapproved extra",
            "--evidence", "draft", principals_file=self.pfile, token="tok-agent")

        mig_plan2 = json.loads(_ok(self, self.root, "governed-reads", "migrate").stdout)
        inf_fields = {(x["entity_id"], x["field"]) for x in mig_plan2["inferred_acceptances"]}
        debt_fields2 = {(d["entity_id"], d["field"]) for d in mig_plan2["migration_debt"]}
        self.assertIn(("eq.x1", "temp"), inf_fields)
        self.assertIn(("eq.x1", "extra"), debt_fields2)
        self.assertNotIn(("eq.x1", "extra"), inf_fields)

        _ok(self, self.root, "governed-reads", "migrate", "--apply",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "apply opt-in governed reads migration",
            principals_file=self.pfile, token="tok-admin")

        # 2a. Online acceptance conflict: missing or stale --supersedes MUST be rejected with INV-23.acceptance_conflict (exit 3)
        #     (eq.x1.temp was inferred from base.signed1 during migration -> already has a governing acceptance)
        r_no_base = _cli(self.root, "governed-reads", "accept", "eq.x1", "--field", "temp", "--value", "210", "--unit", "C",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "missing supersedes base",
            principals_file=self.pfile, token="tok-admin")
        assert_rejected_result(self, r_no_base, "INV-23.acceptance_conflict", expected_exit=3)

        r_stale_base = _cli(self.root, "governed-reads", "accept", "eq.x1", "--field", "temp", "--value", "210", "--unit", "C",
            "--supersedes", "evt-stale-nonexistent",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "stale supersedes base",
            principals_file=self.pfile, token="tok-admin")
        assert_rejected_result(self, r_stale_base, "INV-23.acceptance_conflict", expected_exit=3)

        # Online MCP conflict rejection check as well
        core.set_root(str(self.root))
        set_principal_context(principal_type="human", assurance="token_bound", actor="nadia.admin", role="admin")
        try:
            mcp_conf = handle_mcp_message({"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {
                "name": "governed_accept",
                "arguments": {"entity_id": "eq.x1", "field": "temp", "value": 215, "unit": "C", "supersedes": "evt-wrong", "rationale": "stale mcp"},
            }})
            assert_rejected_result(self, mcp_conf, "INV-23.acceptance_conflict", expected_exit=3)
        finally:
            clear_principal_context()

        # 2b. Divergent acceptance pair from store state (DIRECT EVENT-LOG FIXTURE simulating offline sync merge,
        #     which is a backlog gap — online CLI/MCP never allow creating a conflict):
        #     First accept a clean base on eq.x1.extra, then append two valid hash-chained fact.accepted events
        #     that BOTH supersede that same prior acceptance.
        base_acc_id = json.loads(_ok(self, self.root, "governed-reads", "accept", "eq.x1", "--field", "extra",
            "--value", '"v1"', "--role", "admin", "--actor", "nadia.admin", "--rationale", "initial acceptance v1",
            principals_file=self.pfile, token="tok-admin").stdout)["events"][0]["event_id"]

        ev_path = os.path.join(self.root, "events", "events.jsonl")
        with open(ev_path, "r", encoding="utf-8") as fh:
            existing_evts = [json.loads(line) for line in fh if line.strip()]
        prev_ev = existing_evts[-1]
        div_a = core.seal({
            "type": "fact.accepted",
            "subject": "eq.x1",
            "actor": "nadia.admin",
            "role": "admin",
            "principal_type": "human",
            "rationale": "offline branch A accepts v2A",
            "status": "Verified",
            "evidence": [{"kind": "note", "ref": "offline-sync-fixture-A"}],
            "payload": {"field": "extra", "value": "v2A", "stage": "design", "operating_case": "normal", "supersedes_event_id": base_acc_id},
        }, prev_ev)
        div_b = core.seal({
            "type": "fact.accepted",
            "subject": "eq.x1",
            "actor": "bram.rev",
            "role": "reviewer",
            "principal_type": "human",
            "rationale": "offline branch B accepts v2B",
            "status": "Verified",
            "evidence": [{"kind": "note", "ref": "offline-sync-fixture-B"}],
            "payload": {"field": "extra", "value": "v2B", "stage": "design", "operating_case": "normal", "supersedes_event_id": base_acc_id},
        }, div_a)
        with open(ev_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(div_a, ensure_ascii=False) + "\n")
            fh.write(json.dumps(div_b, ensure_ascii=False) + "\n")
        # Clear any cached snapshot so replay reads the updated event log
        snap_p = os.path.join(self.root, ".sot_cache")
        if os.path.isdir(snap_p):
            shutil.rmtree(snap_p)

        conf = json.loads(_ok(self, self.root, "governed-reads", "resolve", "eq.x1", "--field", "extra").stdout)
        self.assertIsNone(conf["value"])
        self.assertEqual(conf["status"], "conflicted")
        conf_roots = [c for c in conf["root_causes"] if c["kind"] == "conflicting_acceptance"]
        self.assertEqual(len(conf_roots), 2)
        self.assertEqual({c["id"] for c in conf_roots}, {div_a["event_id"], div_b["event_id"]})

        # Resolving the conflict requires superseding BOTH active divergent acceptances
        _ok(self, self.root, "governed-reads", "accept", "eq.x1", "--field", "extra", "--value", '"v3_resolved"',
            "--supersedes-ids", f"{div_a['event_id']},{div_b['event_id']}",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "resolve divergent offline acceptances",
            principals_file=self.pfile, token="tok-admin")
        resolved = json.loads(_ok(self, self.root, "governed-reads", "resolve", "eq.x1", "--field", "extra").stdout)
        self.assertEqual(resolved["value"], "v3_resolved")
        self.assertEqual(resolved["status"], "none")

        # 3. Judgement -> display_only reclassification by contributor/agent must be rejected with INV-23.reclassification_requires_governance
        r_reclass = _cli(self.root, "governed-reads", "classify", "calc.vessel_dp", "--class", "display_only",
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "try bypass review",
            principals_file=self.pfile, token="tok-agent")
        assert_rejected_result(self, r_reclass, "INV-23.reclassification_requires_governance")

        # 4. Display-only strict allowlist: only fact_ref, unit, format, label, precision allowed; any other key -> INV-23.display_only_forbids_calculation
        r_calc = _cli(self.root, "governed-reads", "classify", "view.bad:item1", "--class", "display_only",
            "--expression", "p * 1.1", "--role", "admin", "--actor", "nadia.admin", "--rationale", "bad calc in display_only",
            principals_file=self.pfile, token="tok-admin")
        assert_rejected_result(self, r_calc, "INV-23.display_only_forbids_calculation")

        r_extra = _cli(self.root, "governed-reads", "classify", "view.bad:item2", "--class", "display_only",
            "--definition", '{"fact_ref":{"entity":"eq.x1","field":"temp"},"custom_multiplier":1.15}',
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "non-allowlisted key in display_only",
            principals_file=self.pfile, token="tok-admin")
        assert_rejected_result(self, r_extra, "INV-23.display_only_forbids_calculation")

        # 5. Head read on calc binding marks output provisional
        _ok(self, self.root, "bind-calc", "--id", "calc.head_explore", "--input-set", "baseline-v1",
            "--tool", "what-if", "--tool-version", "1.0", "--input", "eq.x1",
            "--result", json.dumps({"est_temp": 225}), "--read-mode", "head",
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "exploratory head calc",
            principals_file=self.pfile, token="tok-agent")
        prov_out = json.loads(_ok(self, self.root, "provisional", "status").stdout)
        self.assertTrue(prov_out["has_provisional"])
        self.assertTrue(any(r.get("root_id") == "calc.head_explore" and r.get("basis") == "head_read" for r in prov_out["roots"]),
                        f"Expected calc.head_explore provisional root: {prov_out}")


    def test_contract_all_read_paths_and_rejection_codes(self):
        """All read paths (CLI read, query, batch-get, context-pack, MCP read/query/governed_resolve) share the resolver, never write, and enforce rejection rule codes."""
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.r1",
            "--payload", json.dumps({"kind": "equipment", "title": "Reactor R1", "data": {
                "operating_pressure": {"value": 50, "unit": "bar"},
            }}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "create R1",
            "--evidence", "basis", principals_file=self.pfile, token="tok-agent")
        _ok(self, self.root, "governed-reads", "accept", "eq.r1", "--field", "operating_pressure",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "accept 50 bar",
            principals_file=self.pfile, token="tok-admin")
        _ok(self, self.root, "propose", "--type", "entity.revised", "--subject", "eq.r1",
            "--payload", json.dumps({"data": {"operating_pressure": {"value": 60, "unit": "bar"}}}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "propose 60 bar",
            "--evidence", "test", principals_file=self.pfile, token="tok-agent")

        ev_path = os.path.join(self.root, "events", "events.jsonl")
        with open(ev_path, "r", encoding="utf-8") as fh:
            before_lines = fh.read().splitlines()

        # CLI read, query, batch-get, context-pack all return governing 50 bar
        rd = json.loads(_ok(self, self.root, "read", "eq.r1").stdout)
        self.assertEqual(rd["result"]["data"]["operating_pressure"], {"value": 50, "unit": "bar"})
        self.assertEqual(rd["read_receipt"]["read_mode"], "governing")

        qr = json.loads(_ok(self, self.root, "query", "--kind", "equipment").stdout)
        r1_q = [e for e in (qr.get("items") or qr.get("results") or []) if e["id"] == "eq.r1"][0]
        self.assertEqual(r1_q["data"]["operating_pressure"], {"value": 50, "unit": "bar"})

        bg = json.loads(_ok(self, self.root, "read", "eq.r1,eq.r1").stdout)
        self.assertEqual(bg["results"]["eq.r1"]["data"]["operating_pressure"], {"value": 50, "unit": "bar"})
        self.assertEqual(bg["read_receipt"]["read_mode"], "governing")

        cp = json.loads(_ok(self, self.root, "context-pack", "--subject", "eq.r1").stdout)
        cp_ent = cp.get("subject_entity") or cp.get("subject") or (cp.get("entities") or {}).get("eq.r1")
        if isinstance(cp_ent, dict) and "data" in cp_ent:
            self.assertEqual(cp_ent["data"]["operating_pressure"], {"value": 50, "unit": "bar"})
        else:
            self.assertIn("50", json.dumps(cp))
            self.assertNotIn('"value": 60', json.dumps(cp))

        # Head mode returns 60 bar across read and query
        rd_h = json.loads(_ok(self, self.root, "read", "eq.r1", "--read-mode", "head").stdout)
        self.assertEqual(rd_h["result"]["data"]["operating_pressure"], {"value": 60, "unit": "bar"})
        qr_h = json.loads(_ok(self, self.root, "query", "--kind", "equipment", "--read-mode", "head").stdout)
        r1_qh = [e for e in (qr_h.get("items") or qr_h.get("results") or []) if e["id"] == "eq.r1"][0]
        self.assertEqual(r1_qh["data"]["operating_pressure"], {"value": 60, "unit": "bar"})

        # Reads never write to events.jsonl
        with open(ev_path, "r", encoding="utf-8") as fh:
            after_lines = fh.read().splitlines()
        self.assertEqual(len(before_lines), len(after_lines))

        # Rejection rule codes for invalid read_mode and unknown baseline
        r_bad_mode = _cli(self.root, "read", "eq.r1", "--read-mode", "bogus")
        assert_rejected_result(self, r_bad_mode, "INV-23.invalid_read_mode")
        r_bad_base = _cli(self.root, "read", "eq.r1", "--read-mode", "baseline:does_not_exist")
        assert_rejected_result(self, r_bad_base, "INV-23.unknown_baseline")


    def test_contract_explicit_activation_only_and_init_v3_default(self):
        """Governed reads activates ONLY via governed_reads.migrated; init --v3 emits it at genesis; unmigrated stores reject accept/classify/issue-view/--read-mode with INV-23.not_migrated."""
        # A. Fresh init --v3 store already has governed_reads.migrated at genesis
        ev_path = os.path.join(self.root, "events", "events.jsonl")
        with open(ev_path, "r", encoding="utf-8") as fh:
            gen_types = [json.loads(line)["type"] for line in fh if line.strip()]
        self.assertIn("governed_reads.migrated", gen_types)

        # B. Pre-migration legacy v3 store (no governed_reads.migrated) must NEVER auto-activate
        leg_dir = os.path.join(self.tmp.name, "legacy_v3")
        _ok(self, leg_dir, "init", leg_dir, "--name", "legacy-v3", "--title", "Legacy v3")
        mpath = os.path.join(leg_dir, "manifest.json")
        with open(mpath, "r", encoding="utf-8") as fh:
            mdoc = json.load(fh)
        mdoc["schema_version"] = "3.0"
        mdoc["v3_enabled"] = True
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(mdoc, fh, indent=2)

        _ok(self, leg_dir, "propose", "--type", "entity.created", "--subject", "eq.leg1",
            "--payload", json.dumps({"kind": "equipment", "title": "Legacy Eq", "data": {"p": {"value": 40, "unit": "bar"}}}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "seed legacy",
            "--evidence", "seed", principals_file=self.pfile, token="tok-agent")

        # Reject fact.accepted, consumer.classified, view.issued with INV-23.not_migrated
        r_acc = _cli(leg_dir, "governed-reads", "accept", "eq.leg1", "--field", "p",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "try accept before migrate",
            principals_file=self.pfile, token="tok-admin")
        assert_rejected_result(self, r_acc, "INV-23.not_migrated")

        r_cls = _cli(leg_dir, "governed-reads", "classify", "view.v1:c1", "--class", "display_only",
            "--fact-ref", '{"entity":"eq.leg1","field":"p"}',
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "try classify before migrate",
            principals_file=self.pfile, token="tok-admin")
        assert_rejected_result(self, r_cls, "INV-23.not_migrated")

        r_iss = _cli(leg_dir, "governed-reads", "issue-view", "view.v1", "--revision", "Rev A",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "try issue before migrate",
            principals_file=self.pfile, token="tok-admin")
        assert_rejected_result(self, r_iss, "INV-23.not_migrated")

        # Reject explicit --read-mode on unmigrated store with INV-23.not_migrated (never activates!)
        r_rm1 = _cli(leg_dir, "read", "eq.leg1", "--read-mode", "governing")
        assert_rejected_result(self, r_rm1, "INV-23.not_migrated")
        r_rm2 = _cli(leg_dir, "query", "--kind", "equipment", "--read-mode", "head")
        assert_rejected_result(self, r_rm2, "INV-23.not_migrated")

        # Normal read without --read-mode still returns legacy value (unchanged behavior)
        rd_leg = json.loads(_ok(self, leg_dir, "read", "eq.leg1").stdout)
        self.assertEqual(rd_leg["result"]["data"]["p"], {"value": 40, "unit": "bar"})
        self.assertNotIn("read_mode", rd_leg["read_receipt"])

        # After explicit governed-reads migrate --apply, governed reads IS active
        _ok(self, leg_dir, "governed-reads", "migrate", "--apply",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "explicit migration",
            principals_file=self.pfile, token="tok-admin")
        rd_after = json.loads(_ok(self, leg_dir, "read", "eq.leg1").stdout)
        self.assertEqual(rd_after["read_receipt"]["read_mode"], "governing")
        self.assertEqual(rd_after["result"]["governed_fields"]["p"]["status"], "candidate-only")


if __name__ == "__main__":
    unittest.main()
