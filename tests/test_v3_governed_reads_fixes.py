"""Contract tests for all 9 Governed Reads fix-round structural fixes (CLI + MCP)."""
import json
import os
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
from sot_pkg.mcp_server import handle_mcp_message
from tests.rejection_helpers import assert_rejected_result


def _cli(root, *args, principals_file=None, token=None, sot_py=SOT_PY, cwd=REPO):
    cmd = [sys.executable, str(sot_py), "--root", str(root)]
    if principals_file:
        cmd.extend(["--principals-file", str(principals_file)])
    if token:
        cmd.extend(["--principal-token", token])
    cmd.extend(args)
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(cwd))


def _ok(tc, root, *args, principals_file=None, token=None, sot_py=SOT_PY, cwd=REPO):
    r = _cli(root, *args, principals_file=principals_file, token=token, sot_py=sot_py, cwd=cwd)
    tc.assertEqual(r.returncode, 0, f"CLI failed {args}:\nSTDOUT: {r.stdout}\nSTDERR: {r.stderr}")
    return r


def _mcp(root, tool_name, arguments, *, principal=None):
    prev = core.ROOT
    core.set_root(str(root))
    if principal:
        set_principal_context(**principal, assurance="token_bound")
    else:
        clear_principal_context()
    try:
        return handle_mcp_message({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        })
    finally:
        clear_principal_context()
        core.set_root(prev)


def _mcp_json(tc, resp):
    tc.assertNotIn("error", resp, f"MCP error: {resp}")
    res = resp["result"]
    tc.assertFalse(res.get("isError"), f"MCP tool failed: {res}")
    return json.loads(res["content"][0]["text"])


class TestGovernedReadsFixRound(unittest.TestCase):
    def setUp(self):
        self._prev_root = core.ROOT
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "store"
        self.pfile = Path(self.tmp.name) / "principals.json"
        self.principals = {
            "tok-admin": {"actor": "ruth.admin", "role": "admin", "principal_type": "human", "party": "owner"},
            "tok-client": {"actor": "mara.client", "role": "reviewer", "principal_type": "human", "party": "client"},
            "tok-human-contrib": {"actor": "sam.eng", "role": "contributor", "principal_type": "human", "party": "owner"},
            "tok-agent": {"actor": "juniper.agent", "role": "contributor", "principal_type": "agent"},
        }
        self.pfile.write_text(json.dumps(self.principals, indent=2), encoding="utf-8")
        _ok(self, self.root, "init", "--v3", "--name", "gr-fixes", "--title", "GR Fixes", str(self.root))

    def tearDown(self):
        core.set_root(self._prev_root)
        self.tmp.cleanup()

    def test_fix1_legacy_v310_store_migration_and_schema_registry(self):
        """Fix 1: no per-store event.schema.json; real v3.1.0 store rejects unmigrated with INV-23.not_migrated and migrates cleanly."""
        # New init --v3 store must NOT carry a per-store event.schema.json copy
        self.assertFalse((self.root / "schemas" / "event.schema.json").exists())
        man = json.loads((self.root / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(man.get("schema_version"), __import__("sot_pkg.schema_registry", fromlist=["CURRENT_V3_SCHEMA_VERSION"]).CURRENT_V3_SCHEMA_VERSION)
        self.assertNotIn("schemas/event.schema.json", man.get("schemas") or [])

        # Create a real legacy store using git worktree at tag v3.1.0
        wt_dir = Path(self.tmp.name) / "wt-v310"
        legacy_store = Path(self.tmp.name) / "legacy-v310-store"
        add_r = subprocess.run(
            ["git", "worktree", "add", "--detach", str(wt_dir), "v3.1.0"],
            cwd=str(REPO), capture_output=True, text=True,
        )
        self.assertEqual(add_r.returncode, 0, f"git worktree add failed: {add_r.stderr}")
        try:
            _ok(self, legacy_store, "init", "--v3", "--name", "legacy-310", "--title", "Legacy 3.1.0",
                str(legacy_store), sot_py=wt_dir / "sot.py", cwd=wt_dir)
            # Confirm real v3.1.0 store DID copy event.schema.json
            self.assertTrue((legacy_store / "schemas" / "event.schema.json").is_file())

            # Create an entity in the legacy store
            _ok(self, legacy_store, "propose", "--type", "entity.created", "--subject", "eq.w1",
                "--payload", json.dumps({"kind": "equipment", "title": "Well 1", "data": {"depth": {"v": 120, "unit": "m"}}}),
                "--role", "contributor", "--actor", "juniper.agent", "--rationale", "create well",
                "--evidence", "well log", principals_file=self.pfile, token="tok-agent")

            # On unmigrated legacy store, governed-reads events must reject with INV-23.not_migrated (NOT GATE.schema_validation_failed)
            r_acc = _cli(legacy_store, "governed-reads", "accept", "eq.w1", "--field", "depth",
                         "--role", "admin", "--actor", "ruth.admin", "--rationale", "try accept unmigrated",
                         principals_file=self.pfile, token="tok-admin")
            assert_rejected_result(self, r_acc, "INV-23.not_migrated")

            r_cls = _cli(legacy_store, "governed-reads", "classify", "view.p1:depth", "--class", "display_only",
                         "--fact-ref", json.dumps({"entity": "eq.w1", "field": "depth"}),
                         "--role", "admin", "--actor", "ruth.admin", "--rationale", "try classify unmigrated",
                         principals_file=self.pfile, token="tok-admin")
            assert_rejected_result(self, r_cls, "INV-23.not_migrated")

            r_iss = _cli(legacy_store, "governed-reads", "issue-view", "view.p1", "--revision", "Rev A",
                         "--role", "admin", "--actor", "ruth.admin", "--rationale", "try issue unmigrated",
                         principals_file=self.pfile, token="tok-admin")
            assert_rejected_result(self, r_iss, "INV-23.not_migrated")

            # Migration authority rejects contributor and agent with INV-23.migration_requires_authority
            r_mig_contrib = _cli(legacy_store, "governed-reads", "migrate", "--apply",
                                 "--role", "contributor", "--actor", "sam.eng", "--rationale", "contrib migrate",
                                 principals_file=self.pfile, token="tok-human-contrib")
            assert_rejected_result(self, r_mig_contrib, "INV-23.migration_requires_authority")

            r_mig_agent = _cli(legacy_store, "governed-reads", "migrate", "--apply",
                               "--role", "contributor", "--actor", "juniper.agent", "--rationale", "agent migrate",
                               principals_file=self.pfile, token="tok-agent")
            assert_rejected_result(self, r_mig_agent, "INV-23.migration_requires_authority")

            # Admin migration succeeds, upgrades manifest schema_version, and removes stale event.schema.json
            _ok(self, legacy_store, "governed-reads", "migrate", "--apply",
                "--role", "admin", "--actor", "ruth.admin", "--rationale", "migrate legacy store",
                principals_file=self.pfile, token="tok-admin")
            man_after = json.loads((legacy_store / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(man_after.get("schema_version"), "3.2")
            self.assertFalse((legacy_store / "schemas" / "event.schema.json").exists())

            # Now accept + resolve work cleanly
            _ok(self, legacy_store, "governed-reads", "accept", "eq.w1", "--field", "depth",
                "--role", "admin", "--actor", "ruth.admin", "--rationale", "accept depth",
                principals_file=self.pfile, token="tok-admin")
            res = json.loads(_ok(self, legacy_store, "governed-reads", "resolve", "eq.w1", "--field", "depth").stdout)
            self.assertEqual(res["value"], {"v": 120, "unit": "m"})
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(wt_dir)], cwd=str(REPO), capture_output=True)

    def test_fix2_post_handover_fact_accepted_requires_approved_change_order_cli_and_mcp(self):
        """Fix 2: after signed handover_freeze, fact.accepted requires an approved change_order via both CLI and MCP."""
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.sub1",
            "--payload", json.dumps({"kind": "equipment", "title": "Substation", "data": {"secondary_pressure": {"v": 6, "unit": "bar"}}}),
            "--role", "contributor", "--actor", "juniper.agent", "--rationale", "create sub1",
            "--evidence", "spec", principals_file=self.pfile, token="tok-agent")
        acc1 = json.loads(_ok(self, self.root, "governed-reads", "accept", "eq.sub1", "--field", "secondary_pressure",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "accept 6 bar",
            principals_file=self.pfile, token="tok-admin").stdout)["events"][0]["event_id"]

        # Create and two-party sign handover_freeze baseline
        _ok(self, self.root, "baseline", "create", "baseline.ho", "--title", "Handover",
            "--freeze-kind", "handover_freeze", "--required-parties", "owner,client",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "create handover",
            principals_file=self.pfile, token="tok-admin")
        _ok(self, self.root, "baseline", "sign", "baseline.ho", "--party", "owner",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "owner sign",
            principals_file=self.pfile, token="tok-admin")
        _ok(self, self.root, "baseline", "sign", "baseline.ho", "--party", "client",
            "--role", "reviewer", "--actor", "mara.client", "--rationale", "client sign",
            principals_file=self.pfile, token="tok-client")

        # 1. CLI accept without CO -> INV-23.change_order_required_after_handover
        r_no_co = _cli(
            self.root, "governed-reads", "accept", "eq.sub1", "--field", "secondary_pressure",
            "--value", json.dumps({"v": 6.5, "unit": "bar"}), "--supersedes", "baseline.ho",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "no co",
            principals_file=self.pfile, token="tok-admin",
        )
        assert_rejected_result(self, r_no_co, "INV-23.change_order_required_after_handover")

        # 2. Open unapproved CO -> both CLI and MCP reject with INV-23.change_order_required_after_handover
        _ok(self, self.root, "change-order", "open", "change_order.co1", "--title", "Pressure uprate",
            "--baseline", "baseline.ho", "--role", "contributor", "--actor", "juniper.agent",
            "--rationale", "open CO", principals_file=self.pfile, token="tok-agent")

        r_unapp_cli = _cli(self.root, "governed-reads", "accept", "eq.sub1", "--field", "secondary_pressure",
                           "--value", json.dumps({"v": 6.5, "unit": "bar"}), "--supersedes", "baseline.ho",
                           "--change-order", "change_order.co1",
                           "--role", "admin", "--actor", "ruth.admin", "--rationale", "unapproved co",
                           principals_file=self.pfile, token="tok-admin")
        assert_rejected_result(self, r_unapp_cli, "INV-23.change_order_required_after_handover")

        mcp_unapp = _mcp(
            self.root, "governed_accept",
            {
                "entity_id": "eq.sub1", "field": "secondary_pressure",
                "value": {"v": 6.5, "unit": "bar"}, "supersedes": "baseline.ho",
                "change_order": "change_order.co1", "role": "admin", "actor": "ruth.admin", "rationale": "mcp unapproved co",
            },
            principal=self.principals["tok-admin"],
        )
        assert_rejected_result(self, mcp_unapp, "INV-23.change_order_required_after_handover")

        # 3. Approve CO -> fact.accepted with approved CO succeeds via MCP
        _ok(self, self.root, "change-order", "approve", "change_order.co1",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "approve CO",
            principals_file=self.pfile, token="tok-admin")
        mcp_ok = _mcp(
            self.root, "governed_accept",
            {
                "entity_id": "eq.sub1", "field": "secondary_pressure",
                "value": {"v": 6.5, "unit": "bar"}, "supersedes": "baseline.ho",
                "change_order": "change_order.co1", "role": "admin", "actor": "ruth.admin", "rationale": "mcp approved co",
            },
            principal=self.principals["tok-admin"],
        )
        _mcp_json(self, mcp_ok)
        res = json.loads(_ok(self, self.root, "governed-reads", "resolve", "eq.sub1", "--field", "secondary_pressure").stdout)
        self.assertEqual(res["value"], {"v": 6.5, "unit": "bar"})

        # 4. Other post-freeze engineering mutation (fact.merged) also requires CO
        r_merge = _cli(self.root, "propose", "--type", "fact.merged", "--subject", "eq.sub1",
                       "--payload", json.dumps({"canonical": {"entity": "eq.sub1", "field": "secondary_pressure"}, "merged_from": []}),
                       "--role", "admin", "--actor", "ruth.admin", "--rationale", "merge post freeze",
                       principals_file=self.pfile, token="tok-admin")
        assert_rejected_result(self, r_merge, "INV-06.frozen_store_requires_change_order")

    def test_fix3_signed_baseline_supplies_governing_values(self):
        """Fix 3: signed baseline supplies governing value for frozen fields with governing_source pointing to baseline."""
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.v743",
            "--payload", json.dumps({"kind": "equipment", "title": "Expansion", "data": {"precharge_pressure": {"v": 3, "unit": "bar"}}}),
            "--role", "contributor", "--actor", "juniper.agent", "--rationale", "create v743",
            "--evidence", "calc", principals_file=self.pfile, token="tok-agent")

        # Before baseline is signed: candidate-only
        before = json.loads(_ok(self, self.root, "governed-reads", "resolve", "eq.v743", "--field", "precharge_pressure").stdout)
        self.assertEqual(before["status"], "candidate-only")
        self.assertIsNone(before["value"])

        # Create and sign internal_gate baseline
        _ok(self, self.root, "baseline", "create", "baseline.gate_a", "--title", "Gate A",
            "--freeze-kind", "internal_gate", "--required-parties", "owner,client",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "gate a",
            principals_file=self.pfile, token="tok-admin")
        _ok(self, self.root, "baseline", "sign", "baseline.gate_a", "--party", "owner",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "owner sign",
            principals_file=self.pfile, token="tok-admin")
        _ok(self, self.root, "baseline", "sign", "baseline.gate_a", "--party", "client",
            "--role", "reviewer", "--actor", "mara.client", "--rationale", "client sign",
            principals_file=self.pfile, token="tok-client")

        after = json.loads(_ok(self, self.root, "governed-reads", "resolve", "eq.v743", "--field", "precharge_pressure").stdout)
        self.assertEqual(after["value"], {"v": 3, "unit": "bar"})
        self.assertEqual(after["governing_source"]["kind"], "baseline")
        self.assertEqual(after["governing_source"]["id"], "baseline.gate_a")
        self.assertEqual(after["status"], "none")

        # Supersede baseline with explicit acceptance
        _ok(self, self.root, "governed-reads", "accept", "eq.v743", "--field", "precharge_pressure",
            "--value", json.dumps({"v": 3.5, "unit": "bar"}), "--supersedes", "baseline.gate_a",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "update precharge",
            principals_file=self.pfile, token="tok-admin")
        rep = json.loads(_ok(self, self.root, "governed-reads", "resolve", "eq.v743", "--field", "precharge_pressure").stdout)
        self.assertEqual(rep["value"], {"v": 3.5, "unit": "bar"})
        self.assertEqual(rep["governing_source"]["kind"], "acceptance")

    def test_fix4_migration_approval_decisions_and_exact_versions(self):
        """Fix 4: migration infers acceptance only from approved or closed-conditional approvals, pinned to exact versions."""
        wt_dir = Path(self.tmp.name) / "wt-v310-m"
        mstore = Path(self.tmp.name) / "mstore"
        add_r = subprocess.run(["git", "worktree", "add", "--detach", str(wt_dir), "v3.1.0"], cwd=str(REPO), capture_output=True, text=True)
        self.assertEqual(add_r.returncode, 0, add_r.stderr)
        try:
            _ok(self, mstore, "init", "--v3", "--name", "mstore", "--title", "Mig", str(mstore), sot_py=wt_dir / "sot.py", cwd=wt_dir)
            # Create 4 entities
            for eid, val in (("eq.w1", 30), ("eq.w2", 35), ("eq.w3", 40), ("eq.w4", 50)):
                _ok(self, mstore, "propose", "--type", "entity.created", "--subject", eid,
                    "--payload", json.dumps({"kind": "equipment", "title": eid, "data": {"flow": {"v": val, "unit": "m3/h"}}}),
                    "--role", "contributor", "--actor", "juniper.agent", "--rationale", f"create {eid}",
                    "--evidence", "test", principals_file=self.pfile, token="tok-agent")
            # Revise eq.w4 to v2 (unapproved 60 m3/h)
            _ok(self, mstore, "propose", "--type", "entity.revised", "--subject", "eq.w4",
                "--payload", json.dumps({"data": {"flow": {"v": 60, "unit": "m3/h"}}}),
                "--role", "contributor", "--actor", "juniper.agent", "--rationale", "revise w4 to 60",
                "--evidence", "test", principals_file=self.pfile, token="tok-agent")

            # eq.w1: rejected approval -> must NOT count
            _ok(self, mstore, "propose", "--type", "approval.recorded", "--subject", "eq.w1",
                "--payload", json.dumps({"decision": "rejected", "target_version": 1}),
                "--role", "admin", "--actor", "ruth.admin", "--rationale", "reject w1",
                principals_file=self.pfile, token="tok-admin")
            # eq.w2: conditional approval with open condition -> goes to migration_debt
            _ok(self, mstore, "propose", "--type", "approval.recorded", "--subject", "eq.w2",
                "--payload", json.dumps({"decision": "conditional", "conditions": "Pending pumping test", "target_version": 1}),
                "--role", "admin", "--actor", "ruth.admin", "--rationale", "cond w2",
                principals_file=self.pfile, token="tok-admin")
            # eq.w3: conditional approval with all conditions closed -> counts!
            _ok(self, mstore, "propose", "--type", "approval.recorded", "--subject", "eq.w3",
                "--payload", json.dumps({"decision": "conditional", "conditions": [{"text": "pumping test", "status": "closed"}], "target_version": 1}),
                "--role", "admin", "--actor", "ruth.admin", "--rationale", "cond closed w3",
                principals_file=self.pfile, token="tok-admin")
            # eq.w4: approved pinned to exact target_version=1 (50 m3/h, NOT v2's 60 m3/h)
            _ok(self, mstore, "propose", "--type", "approval.recorded", "--subject", "eq.w4",
                "--payload", json.dumps({"decision": "approved", "target_version": 1}),
                "--role", "admin", "--actor", "ruth.admin", "--rationale", "approve w4 v1",
                principals_file=self.pfile, token="tok-admin")

            preview = json.loads(_ok(self, mstore, "governed-reads", "migrate").stdout)
            inf_map = {(x["entity_id"], x["field"]): x for x in preview["inferred_acceptances"]}
            debt_keys = {(x["entity_id"], x["field"]) for x in preview["migration_debt"]}

            self.assertNotIn(("eq.w1", "flow"), inf_map)
            self.assertIn(("eq.w1", "flow"), debt_keys)
            self.assertNotIn(("eq.w2", "flow"), inf_map)
            self.assertIn(("eq.w2", "flow"), debt_keys)
            self.assertIn(("eq.w3", "flow"), inf_map)
            self.assertEqual(inf_map[("eq.w3", "flow")]["value"], {"v": 40, "unit": "m3/h"})
            self.assertIn(("eq.w4", "flow"), inf_map)
            self.assertEqual(inf_map[("eq.w4", "flow")]["value"], {"v": 50, "unit": "m3/h"})
            self.assertEqual(inf_map[("eq.w4", "flow")]["entity_version"], 1)
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(wt_dir)], cwd=str(REPO), capture_output=True)

    def test_fix5_and_fix6_display_item_and_issue_view_pins_all_items(self):
        """Fix 5 & 6: display-item uses canonical key + stored unit/precision/format; issue-view pins display_only and judgement items."""
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.h740",
            "--payload", json.dumps({"kind": "equipment", "title": "Header", "data": {
                "header_pressure": {"v": 8, "unit": "bar"},
                "exchanger_design": {"v": 11.25, "unit": "bar"},
            }}),
            "--role", "contributor", "--actor", "juniper.agent", "--rationale", "create header",
            "--evidence", "spec", principals_file=self.pfile, token="tok-agent")
        acc_hp = json.loads(_ok(self, self.root, "governed-reads", "accept", "eq.h740", "--field", "header_pressure",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "accept 8 bar",
            principals_file=self.pfile, token="tok-admin").stdout)["events"][0]["event_id"]
        _ok(self, self.root, "governed-reads", "accept", "eq.h740", "--field", "exchanger_design",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "accept 11.25 bar",
            principals_file=self.pfile, token="tok-admin")

        # Classify display_only with unit=kPa, precision=0 and judgement consumer
        _ok(self, self.root, "governed-reads", "classify", "view.dh740:header_pressure", "--class", "display_only",
            "--kind", "callout", "--item-key", "header_pressure",
            "--fact-ref", json.dumps({"entity": "eq.h740", "field": "header_pressure"}),
            "--unit", "kPa", "--precision", "0",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "classify callout",
            principals_file=self.pfile, token="tok-admin")
        _ok(self, self.root, "governed-reads", "classify", "view.dh740:exchanger_design", "--class", "judgement",
            "--kind", "equipment_field", "--item-key", "exchanger_design",
            "--fact-ref", json.dumps({"entity": "eq.h740", "field": "exchanger_design"}),
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "classify judgement",
            principals_file=self.pfile, token="tok-admin")

        # Issue Rev A passing list of items (both display_only and judgement, no --baseline)
        items_list = [
            {"item_key": "header_pressure", "entity": "eq.h740", "field": "header_pressure"},
            {"item_key": "exchanger_design", "entity": "eq.h740", "field": "exchanger_design"},
        ]
        _ok(self, self.root, "governed-reads", "issue-view", "view.dh740", "--revision", "Rev A",
            "--items", json.dumps(items_list),
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "issue Rev A",
            principals_file=self.pfile, token="tok-admin")

        issued = json.loads(_ok(self, self.root, "governed-reads", "show-issued", "view.dh740", "--revision", "Rev A").stdout)["issued_revision"]
        self.assertIn("header_pressure", issued["pinned_items"])
        self.assertIn("exchanger_design", issued["pinned_items"])
        self.assertEqual(issued["pinned_items"]["exchanger_design"]["value"], {"v": 11.25, "unit": "bar"})

        # display-item WITHOUT --unit/--format applies stored unit=kPa, precision=0
        di1 = json.loads(_ok(self, self.root, "governed-reads", "display-item", "view.dh740", "header_pressure",
            "--entity", "eq.h740", "--field", "header_pressure").stdout)
        self.assertEqual(di1["value"], 800)
        self.assertEqual(di1["unit"], "kPa")
        self.assertEqual(di1["formatted"], "800 kPa")
        self.assertFalse(di1["changed_since_last_issue"])

        # Accept 9 bar -> display-item converts to 900 kPa and marks changed_since_last_issue=True persistently
        _ok(self, self.root, "governed-reads", "accept", "eq.h740", "--field", "header_pressure",
            "--value", json.dumps({"v": 9, "unit": "bar"}), "--supersedes", acc_hp,
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "accept 9 bar",
            principals_file=self.pfile, token="tok-admin")
        for _ in range(2):
            di2 = json.loads(_ok(self, self.root, "governed-reads", "display-item", "view.dh740", "header_pressure",
                "--entity", "eq.h740", "--field", "header_pressure").stdout)
            self.assertEqual(di2["value"], 900)
            self.assertEqual(di2["unit"], "kPa")
            self.assertEqual(di2["formatted"], "900 kPa")
            self.assertTrue(di2["changed_since_last_issue"])
            self.assertEqual(di2["previous_issued_value"], 800)
            self.assertEqual(di2["previous_issued_unit"], "kPa")
            self.assertEqual(di2["previous_issued_raw"], {"v": 8, "unit": "bar"})

    def test_fix7_calc_bindings_hashing_suspect_and_strict_provisional_info(self):
        """Fix 7: identical input hashing, selective suspect on dependent judgement calcs, head-mode provisional as info in strict mode."""
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.h1",
            "--payload", json.dumps({"kind": "equipment", "title": "H1", "data": {"p": {"v": 8, "unit": "bar"}, "unacc": {"v": 1, "unit": "bar"}}}),
            "--role", "contributor", "--actor", "juniper.agent", "--rationale", "create h1",
            "--evidence", "spec", principals_file=self.pfile, token="tok-agent")
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.p1",
            "--payload", json.dumps({"kind": "equipment", "title": "P1", "data": {"flow": {"v": 100, "unit": "m3/h"}}}),
            "--role", "contributor", "--actor", "juniper.agent", "--rationale", "create p1",
            "--evidence", "spec", principals_file=self.pfile, token="tok-agent")
        acc_h1 = json.loads(_ok(self, self.root, "governed-reads", "accept", "eq.h1", "--field", "p",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "accept h1.p",
            principals_file=self.pfile, token="tok-admin").stdout)["events"][0]["event_id"]
        _ok(self, self.root, "governed-reads", "accept", "eq.p1", "--field", "flow",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "accept p1.flow",
            principals_file=self.pfile, token="tok-admin")

        # Bind 3 calcs: dp (depends on eq.h1), pump (depends on eq.p1), whatif (head mode)
        _ok(self, self.root, "bind-calc", "--id", "calc.dp", "-s", "baseline-v1", "--tool", "dp_tool", "--tool-version", "1.0",
            "--input", "eq.h1", "--result", json.dumps({"dp_bar": 0.4}),
            "--role", "contributor", "--actor", "juniper.agent", "--rationale", "bind dp",
            principals_file=self.pfile, token="tok-agent")
        _ok(self, self.root, "bind-calc", "--id", "calc.pump", "-s", "baseline-v1", "--tool", "pump_tool", "--tool-version", "1.0",
            "--input", "eq.p1", "--result", json.dumps({"kw": 12.5}),
            "--role", "contributor", "--actor", "juniper.agent", "--rationale", "bind pump",
            principals_file=self.pfile, token="tok-agent")
        _ok(self, self.root, "bind-calc", "--id", "calc.whatif", "-s", "baseline-v1", "--tool", "whatif_tool", "--tool-version", "1.0",
            "--input", "eq.h1", "--read-mode", "head", "--result", json.dumps({"note": "exploratory"}),
            "--role", "contributor", "--actor", "juniper.agent", "--rationale", "bind whatif",
            principals_file=self.pfile, token="tok-agent")

        cs1 = json.loads(_ok(self, self.root, "check-stale", "--json").stdout)
        by_id1 = {b["binding"]: b for b in cs1["bindings"]}
        for bid in ("calc.dp", "calc.pump", "calc.whatif"):
            self.assertEqual(by_id1[bid]["freshness"], "fresh", f"{bid} should be fresh: {by_id1[bid]}")
            self.assertFalse(by_id1[bid]["suspect"])

        # Accept new governing value on eq.h1.p -> ONLY calc.dp becomes suspect; calc.pump stays fresh
        _ok(self, self.root, "governed-reads", "accept", "eq.h1", "--field", "p",
            "--value", json.dumps({"v": 9, "unit": "bar"}), "--supersedes", acc_h1,
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "accept 9 bar",
            principals_file=self.pfile, token="tok-admin")
        cs2 = json.loads(_ok(self, self.root, "check-stale", "--json").stdout)
        by_id2 = {b["binding"]: b for b in cs2["bindings"]}
        self.assertTrue(by_id2["calc.dp"]["suspect"])
        self.assertEqual(by_id2["calc.dp"]["freshness"], "suspect")
        self.assertFalse(by_id2["calc.pump"]["suspect"])
        self.assertEqual(by_id2["calc.pump"]["freshness"], "fresh")

        # validate --strict passes cleanly (exit 0; head-mode provisional is info, no spurious STALE warnings)
        val_r = _ok(self, self.root, "validate", "--strict", "--json")
        vdoc = json.loads(val_r.stdout)
        self.assertTrue(vdoc["ok"])
        non_info = [w for w in vdoc["warnings"] if not w.startswith("[info:governed]")]
        self.assertEqual(non_info, [])
        self.assertTrue(any("[info:governed] [INV-14.provisional]" in w for w in vdoc["warnings"]))

    def test_fix8_unified_read_envelope_and_mcp_parity(self):
        """Fix 8: one response-envelope across read, query, batch-get, context-pack, and MCP read/query/governed_resolve + governed_dispose."""
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.r1",
            "--payload", json.dumps({"kind": "equipment", "title": "R1", "data": {"p": {"v": 50, "unit": "bar"}}}),
            "--role", "contributor", "--actor", "juniper.agent", "--rationale", "create r1",
            "--evidence", "spec", principals_file=self.pfile, token="tok-agent")
        _ok(self, self.root, "governed-reads", "accept", "eq.r1", "--field", "p",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "accept 50",
            principals_file=self.pfile, token="tok-admin")
        prop_ev = json.loads(_ok(self, self.root, "propose", "--type", "entity.revised", "--subject", "eq.r1",
            "--payload", json.dumps({"data": {"p": {"v": 60, "unit": "bar"}}}),
            "--role", "contributor", "--actor", "juniper.agent", "--rationale", "propose 60",
            "--evidence", "lab", principals_file=self.pfile, token="tok-agent").stdout)["event"]["event_id"]

        cli_read = json.loads(_ok(self, self.root, "read", "eq.r1").stdout)["result"]
        cli_query = [e for e in json.loads(_ok(self, self.root, "query", "--kind", "equipment").stdout)["items"] if e["id"] == "eq.r1"][0]
        cli_bg = json.loads(_ok(self, self.root, "batch-get", "eq.r1", "--role", "admin").stdout)["results"]["eq.r1"]
        cli_cp = json.loads(_ok(self, self.root, "context-pack", "--subject", "eq.r1").stdout)["subject_record"]
        cli_res = json.loads(_ok(self, self.root, "governed-reads", "resolve", "eq.r1").stdout)

        mcp_read = _mcp_json(self, _mcp(self.root, "read", {"target": "eq.r1", "role": "admin", "purpose": "parity", "read_mode": "governing"}))["result"]
        mcp_query = [e for e in _mcp_json(self, _mcp(self.root, "query", {"kind": "entity", "where": ["kind=equipment"], "role": "admin", "read_mode": "governing"}))["items"] if e["id"] == "eq.r1"][0]
        mcp_res = _mcp_json(self, _mcp(self.root, "governed_resolve", {"entity_id": "eq.r1", "read_mode": "governing"}))

        surfaces = {
            "cli_read": cli_read, "cli_query": cli_query, "cli_batch_get": cli_bg,
            "cli_context_pack": cli_cp, "cli_resolve": cli_res,
            "mcp_read": mcp_read, "mcp_query": mcp_query, "mcp_resolve": mcp_res,
        }
        for name, rec in surfaces.items():
            self.assertEqual(rec.get("read_mode"), "governing", f"{name} read_mode mismatch")
            self.assertEqual(rec.get("inline_status"), "none", f"{name} inline_status mismatch")
            self.assertEqual(rec.get("pending_proposals_count"), 1, f"{name} pending_proposals_count mismatch")
            self.assertIn("p", rec.get("governed_fields") or {}, f"{name} missing governed_fields.p")
            self.assertEqual(rec["governed_fields"]["p"]["pending_proposals"][0]["event_id"], prop_ev, f"{name} pending mismatch")

        # MCP read/query in head mode return 60 bar
        mcp_read_h = _mcp_json(self, _mcp(self.root, "read", {"target": "eq.r1", "role": "admin", "purpose": "head", "read_mode": "head"}))["result"]
        self.assertEqual(mcp_read_h["data"]["p"], {"v": 60, "unit": "bar"})
        mcp_query_h = [e for e in _mcp_json(self, _mcp(self.root, "query", {"kind": "entity", "where": ["kind=equipment"], "role": "admin", "read_mode": "head"}))["items"] if e["id"] == "eq.r1"][0]
        self.assertEqual(mcp_query_h["data"]["p"], {"v": 60, "unit": "bar"})

        # MCP governed_dispose clears pending proposal across all surfaces
        _mcp_json(self, _mcp(
            self.root, "governed_dispose",
            {"entity_id": "eq.r1", "field": "p", "event_id": prop_ev, "disposition": "rejected", "reason": "bad lab sample", "role": "admin", "actor": "ruth.admin"},
            principal=self.principals["tok-admin"],
        ))
        after_q = [e for e in json.loads(_ok(self, self.root, "query", "--kind", "equipment").stdout)["items"] if e["id"] == "eq.r1"][0]
        self.assertEqual(after_q["pending_proposals_count"], 0)

    def test_fix9_authority_fr22_agent_vs_inv23_human_lacking_role(self):
        """Fix 9: agent accept blocked by FR-22.human_principal_required; human lacking acceptor role blocked by INV-23.acceptance_requires_authority."""
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.a1",
            "--payload", json.dumps({"kind": "equipment", "title": "A1", "data": {"p": {"v": 10, "unit": "bar"}}}),
            "--role", "contributor", "--actor", "juniper.agent", "--rationale", "create a1",
            "--evidence", "spec", principals_file=self.pfile, token="tok-agent")

        # Agent trying to accept -> FR-22.human_principal_required
        r_agent = _cli(self.root, "governed-reads", "accept", "eq.a1", "--field", "p",
                       "--role", "contributor", "--actor", "juniper.agent", "--rationale", "agent accept",
                       principals_file=self.pfile, token="tok-agent")
        assert_rejected_result(self, r_agent, "FR-22.human_principal_required")

        # Human with contributor role (lacking approver/admin/reviewer) -> INV-23.acceptance_requires_authority
        r_human_contrib = _cli(self.root, "governed-reads", "accept", "eq.a1", "--field", "p",
                               "--role", "contributor", "--actor", "sam.eng", "--rationale", "human contrib accept",
                               principals_file=self.pfile, token="tok-human-contrib")
        assert_rejected_result(self, r_human_contrib, "INV-23.acceptance_requires_authority")

    def test_clarification_ab_acceptor_roles_policy_and_reviewer_separation(self):
        """(a) & (b): reviewer is excluded from default acceptor_roles [approver, admin]; policy governed_reads.acceptor_roles controls it."""
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.sep1",
            "--payload", json.dumps({"kind": "equipment", "title": "Sep1", "data": {"p": {"v": 10, "unit": "bar"}}}),
            "--role", "contributor", "--actor", "juniper.agent", "--rationale", "create sep1",
            "--evidence", "spec", principals_file=self.pfile, token="tok-agent")

        # Default acceptor_roles = [approver, admin] -> human reviewer is rejected under INV-23.acceptance_requires_authority
        r_rev = _cli(self.root, "governed-reads", "accept", "eq.sep1", "--field", "p",
                     "--role", "reviewer", "--actor", "mara.client", "--rationale", "reviewer accept",
                     principals_file=self.pfile, token="tok-client")
        assert_rejected_result(self, r_rev, "INV-23.acceptance_requires_authority")

        # Update store policy governed_reads.acceptor_roles to include reviewer -> human reviewer now succeeds
        _ok(self, self.root, "propose", "--type", "policy.updated", "--subject", "policy.authority",
            "--payload", json.dumps({"policy": {"mode": "off", "governed_reads": {"acceptor_roles": ["approver", "admin", "reviewer"]}}}),
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "allow reviewer as acceptor",
            principals_file=self.pfile, token="tok-admin")
        _ok(self, self.root, "governed-reads", "accept", "eq.sep1", "--field", "p",
            "--role", "reviewer", "--actor", "mara.client", "--rationale", "reviewer accept allowed by policy",
            principals_file=self.pfile, token="tok-client")
        res = json.loads(_ok(self, self.root, "governed-reads", "resolve", "eq.sep1", "--field", "p").stdout)
        self.assertEqual(res["value"], {"v": 10, "unit": "bar"})

    def test_clarification_c_migration_conditional_closed_by_disposition_event(self):
        """(c): conditional approval counts in migration only after approval.dispositioned closes its conditions."""
        wt_dir = Path(self.tmp.name) / "wt-v310-c"
        cstore = Path(self.tmp.name) / "cstore"
        add_r = subprocess.run(["git", "worktree", "add", "--detach", str(wt_dir), "v3.1.0"], cwd=str(REPO), capture_output=True, text=True)
        self.assertEqual(add_r.returncode, 0, add_r.stderr)
        try:
            _ok(self, cstore, "init", "--v3", "--name", "cstore", "--title", "Cond", str(cstore), sot_py=wt_dir / "sot.py", cwd=wt_dir)
            _ok(self, cstore, "propose", "--type", "entity.created", "--subject", "eq.c1",
                "--payload", json.dumps({"kind": "equipment", "title": "C1", "data": {"flow": {"v": 45, "unit": "m3/h"}}}),
                "--role", "contributor", "--actor", "juniper.agent", "--rationale", "create c1",
                "--evidence", "test", principals_file=self.pfile, token="tok-agent")
            _ok(self, cstore, "propose", "--type", "approval.recorded", "--subject", "eq.c1",
                "--payload", json.dumps({"decision": "conditional", "conditions": "Pending hydrotest", "target_version": 1}),
                "--role", "admin", "--actor", "ruth.admin", "--rationale", "conditional approval",
                principals_file=self.pfile, token="tok-admin")

            # Before closure event: goes to migration_debt
            p1 = json.loads(_ok(self, cstore, "governed-reads", "migrate").stdout)
            self.assertEqual(p1["inferred_acceptances"], [])
            self.assertTrue(any(d["entity_id"] == "eq.c1" and d["field"] == "flow" for d in p1["migration_debt"]))

            # Create approval entity and record approval.dispositioned closure event with conditions_closed: true
            _ok(self, cstore, "propose", "--type", "entity.created", "--subject", "approval.c1_cond",
                "--payload", json.dumps({"kind": "approval", "title": "C1 Hydrotest Condition", "data": {"state": "active", "authority": "QA", "bound_entities": ["eq.c1"]}}),
                "--role", "admin", "--actor", "ruth.admin", "--rationale", "register approval entity",
                "--evidence", "qa", principals_file=self.pfile, token="tok-admin")
            _ok(self, cstore, "propose", "--type", "approval.dispositioned", "--subject", "approval.c1_cond",
                "--payload", json.dumps({"disposition": "still_covered", "conditions_closed": True, "condition_status": "closed", "target_subject": "eq.c1"}),
                "--role", "admin", "--actor", "ruth.admin", "--rationale", "hydrotest passed, conditions closed",
                principals_file=self.pfile, token="tok-admin")

            # After closure event: inferred acceptance counts
            p2 = json.loads(_ok(self, cstore, "governed-reads", "migrate").stdout)
            inf_map = {(x["entity_id"], x["field"]): x for x in p2["inferred_acceptances"]}
            self.assertIn(("eq.c1", "flow"), inf_map)
            self.assertEqual(inf_map[("eq.c1", "flow")]["value"], {"v": 45, "unit": "m3/h"})
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(wt_dir)], cwd=str(REPO), capture_output=True)

    def test_clarification_d_and_e_format_spec_display_unit_and_mixed_view_judgement(self):
        """(d) & (e): display_only Python format-spec ('.1f') + previous_issued_value in display unit & raw; unclassified mixed-view item defaults to judgement and never auto-follows."""
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.m1",
            "--payload", json.dumps({"kind": "equipment", "title": "M1", "data": {
                "header_p": {"v": 8, "unit": "bar"},
                "design_p": {"v": 10, "unit": "bar"},
            }}),
            "--role", "contributor", "--actor", "juniper.agent", "--rationale", "create m1",
            "--evidence", "spec", principals_file=self.pfile, token="tok-agent")
        acc_hp = json.loads(_ok(self, self.root, "governed-reads", "accept", "eq.m1", "--field", "header_p",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "accept 8 bar",
            principals_file=self.pfile, token="tok-admin").stdout)["events"][0]["event_id"]
        acc_dp = json.loads(_ok(self, self.root, "governed-reads", "accept", "eq.m1", "--field", "design_p",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "accept 10 bar",
            principals_file=self.pfile, token="tok-admin").stdout)["events"][0]["event_id"]

        # Classify ONLY header_p as display_only with format=".1f" and unit="kPa"; leave design_p UNCLASSIFIED
        _ok(self, self.root, "governed-reads", "classify", "view.mix:header_p", "--class", "display_only",
            "--kind", "callout", "--item-key", "header_p",
            "--fact-ref", json.dumps({"entity": "eq.m1", "field": "header_p"}),
            "--unit", "kPa", "--format", ".1f",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "classify display_only .1f",
            principals_file=self.pfile, token="tok-admin")

        # Issue Rev A pinning both items
        _ok(self, self.root, "governed-reads", "issue-view", "view.mix", "--revision", "Rev A",
            "--items", json.dumps([
                {"item_key": "header_p", "entity": "eq.m1", "field": "header_p"},
                {"item_key": "design_p", "entity": "eq.m1", "field": "design_p"},
            ]),
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "issue Rev A",
            principals_file=self.pfile, token="tok-admin")

        # Update both governing values
        _ok(self, self.root, "governed-reads", "accept", "eq.m1", "--field", "header_p",
            "--value", json.dumps({"v": 9, "unit": "bar"}), "--supersedes", acc_hp,
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "accept 9 bar",
            principals_file=self.pfile, token="tok-admin")
        _ok(self, self.root, "governed-reads", "accept", "eq.m1", "--field", "design_p",
            "--value", json.dumps({"v": 12, "unit": "bar"}), "--supersedes", acc_dp,
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "accept 12 bar",
            principals_file=self.pfile, token="tok-admin")

        # (d) display_only item auto-follows with ".1f" format-spec, previous_issued_value in kPa + raw in bar
        di_disp = json.loads(_ok(self, self.root, "governed-reads", "display-item", "view.mix", "header_p",
            "--entity", "eq.m1", "--field", "header_p").stdout)
        self.assertEqual(di_disp["consumer_class"], "display_only")
        self.assertEqual(di_disp["value"], 900.0)
        self.assertEqual(di_disp["unit"], "kPa")
        self.assertEqual(di_disp["formatted"], "900.0 kPa")
        self.assertTrue(di_disp["changed_since_last_issue"])
        self.assertEqual(di_disp["previous_issued_value"], 800.0)
        self.assertEqual(di_disp["previous_issued_unit"], "kPa")
        self.assertEqual(di_disp["previous_issued_raw"], {"v": 8, "unit": "bar"})

        # (e) unclassified item in mixed view defaults to judgement, NEVER auto-follows, returns last approved 10 bar with status='suspect'
        di_judg = json.loads(_ok(self, self.root, "governed-reads", "display-item", "view.mix", "design_p",
            "--entity", "eq.m1", "--field", "design_p").stdout)
        self.assertEqual(di_judg["consumer_class"], "judgement")
        self.assertEqual(di_judg["value"], {"v": 10, "unit": "bar"})
        self.assertEqual(di_judg["status"], "suspect")
        self.assertIn("suspect", di_judg["statuses"])
        self.assertTrue(di_judg["changed_since_last_issue"])

    def test_clarification_f_fact_ref_to_candidate_only_target_propagates(self):
        """(f): $fact_ref to a candidate-only target resolves as candidate-only with no governing value and propagates to referrer."""
        # Create target eq.src with UNACCEPTED (candidate-only) pressure
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.src",
            "--payload", json.dumps({"kind": "equipment", "title": "Src", "data": {"p": {"v": 75, "unit": "bar"}}}),
            "--role", "contributor", "--actor", "juniper.agent", "--rationale", "create src candidate",
            "--evidence", "prelim", principals_file=self.pfile, token="tok-agent")

        # Create referrer eq.dst with accepted $fact_ref pointing to eq.src.p
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "eq.dst",
            "--payload", json.dumps({"kind": "equipment", "title": "Dst", "data": {"p_ref": {"$fact_ref": {"entity": "eq.src", "field": "p"}}}}),
            "--role", "contributor", "--actor", "juniper.agent", "--rationale", "create dst ref",
            "--evidence", "ref", principals_file=self.pfile, token="tok-agent")
        _ok(self, self.root, "governed-reads", "accept", "eq.dst", "--field", "p_ref",
            "--role", "admin", "--actor", "ruth.admin", "--rationale", "accept ref pointer",
            principals_file=self.pfile, token="tok-admin")

        # Resolve field: candidate-only, value=None, governing_source=None
        rf = json.loads(_ok(self, self.root, "governed-reads", "resolve", "eq.dst", "--field", "p_ref").stdout)
        self.assertIsNone(rf["value"])
        self.assertIsNone(rf["governing_source"])
        self.assertEqual(rf["status"], "candidate-only")
        self.assertIn("candidate-only", rf["statuses"])
        self.assertEqual(rf["fact_ref"], {"entity": "eq.src", "field": "p"})

        # Entity read: candidate-only propagates to referrer's inline_status and data.p_ref is None
        rd = json.loads(_ok(self, self.root, "read", "eq.dst").stdout)["result"]
        self.assertIsNone(rd["data"]["p_ref"])
        self.assertEqual(rd["inline_status"], "candidate-only")
        self.assertIn("candidate-only", rd["inline_statuses"])


if __name__ == "__main__":
    unittest.main()
