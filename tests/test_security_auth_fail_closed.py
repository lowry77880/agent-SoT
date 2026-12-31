"""Structural security tests: fail-closed authentication for external_system writes and enforced governance (CLI + MCP)."""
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
from sot_pkg.mcp_server import handle_mcp_message
from tests.rejection_helpers import assertRejected, assert_rejected_result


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


class TestSecurityAuthFailClosed(unittest.TestCase):
    def setUp(self):
        self._prev_root = core.ROOT
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "store"
        self.pfile = Path(self.tmp.name) / "principals.json"
        self.pfile.write_text(json.dumps({
            "tok-admin": {"actor": "alice.admin", "role": "admin", "principal_type": "human", "party": "owner"},
            "tok-contrib": {"actor": "design-agent", "role": "contributor", "principal_type": "agent"},
            "tok-cad": {"actor": "cad-bot", "role": "contributor", "principal_type": "agent", "external_system": "sys.cad_b"},
        }, indent=2), encoding="utf-8")
        _ok(self, self.root, "init", "--v3", "--name", "sec-test", "--title", "Security Test", str(self.root))
        _ok(
            self, self.root, "ext-system", "register", "sys.cad_b", "--system-role", "b",
            "--role", "admin", "--actor", "alice.admin", "--rationale", "Register Role (b) CAD",
            principals_file=self.pfile, token="tok-admin",
        )
        _ok(
            self, self.root, "propose", "--type", "entity.created", "--subject", "eq.e101",
            "--kind", "equipment", "--data", '{"tag":"E-101"}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Seed E-101",
            principals_file=self.pfile, token="tok-contrib",
        )

    def tearDown(self):
        core.set_root(self._prev_root)
        self.tmp.cleanup()

    def _enable_governance_enforce(self, rules=None):
        pol_rules = rules if rules is not None else [
            {"effect": "allow", "role": "admin", "actions": ["*"]},
            {"effect": "allow", "role": "contributor", "actions": ["assert", "revise", "supersede", "connect", "remove", "layout"]},
        ]
        pol_json = json.dumps({"mode": "enforce", "rules": pol_rules})
        _ok(
            self, self.root, "policy", "update", "--policy", pol_json,
            "--role", "admin", "--actor", "alice.admin", "--rationale", "Enable enforce policy",
            principals_file=self.pfile, token="tok-admin",
        )
        _ok(
            self, self.root, "propose", "--type", "store.governance_enabled", "--subject", "store",
            "--payload", json.dumps({"mode": "enforce"}),
            "--role", "admin", "--actor", "alice.admin", "--rationale", "Enable governance",
            principals_file=self.pfile, token="tok-admin",
        )

    def test_external_system_write_without_token_fails_closed_cli_and_mcp(self):
        """Any write declaring --external-system or payload.external_system without a token-bound principal fails closed."""
        # CLI sweep: cad write, propose with external_system payload
        cli_cases = [
            ["cad", "write", "eq.e101", "--external-system", "sys.cad_b", "--geometry", '{"origin":[1,2,0]}',
             "--role", "contributor", "--actor", "cad-bot", "--rationale", "unauth cad write"],
            ["propose", "--type", "cad.geometry_updated", "--subject", "eq.e101",
             "--payload", json.dumps({"external_system": "sys.cad_b", "geometry": {"origin": [1, 2, 0]}}),
             "--role", "contributor", "--actor", "cad-bot", "--rationale", "unauth raw cad"],
            ["propose", "--type", "entity.revised", "--subject", "eq.e101",
             "--payload", json.dumps({"external_system": "sys.cad_b", "data": {"tag": "E-101X"}}),
             "--role", "contributor", "--actor", "cad-bot", "--rationale", "unauth ext revise"],
        ]
        for argv in cli_cases:
            res = _cli(self.root, *argv, principals_file=self.pfile)
            assert_rejected_result(self, res, "INV-04.external_system_auth_required")

        # MCP sweep without token: cad_write must fail closed
        core.set_root(str(self.root))
        resp = handle_mcp_message({
            "jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": "cad_write", "arguments": {
                "entity_id": "eq.e101", "external_system": "sys.cad_b",
                "geometry": {"origin": [1, 2, 0]}, "role": "contributor", "actor": "cad-bot", "rationale": "unauth mcp cad",
            }},
        })
        txt = json.dumps(resp)
        self.assertIn("INV-04.external_system_auth_required", txt)

        # Positive control: token-bound external_system principal succeeds
        _ok(
            self, self.root, "cad", "write", "eq.e101", "--external-system", "sys.cad_b",
            "--geometry", '{"origin":[1,2,0]}', "--role", "contributor", "--actor", "cad-bot",
            "--rationale", "authorized cad write", principals_file=self.pfile, token="tok-cad",
        )

    def test_enforced_governance_rejects_unauthenticated_writes_cli_and_mcp(self):
        """With governance enabled and policy mode=enforce, unauthenticated CLI and MCP writes fail closed."""
        self._enable_governance_enforce()

        cli_writes = [
            ["propose", "--type", "entity.revised", "--subject", "eq.e101", "--data", '{"tag":"E-101-UNAUTH"}',
             "--role", "contributor", "--actor", "design-agent", "--rationale", "unauth propose"],
            ["pid", "add", "eq.e202", "--kind", "equipment", "--tag", "E-202", "--sheet", "PID-1",
             "--role", "contributor", "--actor", "design-agent"],
            ["pid", "edit", "eq.e101", "--tag", "E-101-PID",
             "--role", "contributor", "--actor", "design-agent", "--rationale", "unauth pid edit"],
            ["import-debt", "open", "import_debt.unauth", "--doc-id", "doc.x", "--span-text", "x", "--reason", "r",
             "--role", "contributor", "--actor", "design-agent", "--rationale", "unauth debt"],
            ["finding", "open", "finding.unauth", "--target", "eq.e101", "--claim", "c",
             "--evidence-artifact", '{"sha256":"abc"}',
             "--role", "contributor", "--actor", "design-agent", "--rationale", "unauth finding"],
        ]
        for argv in cli_writes:
            res = _cli(self.root, *argv, principals_file=self.pfile)
            assert_rejected_result(self, res, "FR-22.auth_required")

        # MCP write path sweep without token
        core.set_root(str(self.root))
        mcp_writes = [
            ("propose", {"type": "entity.revised", "subject": "eq.e101", "data": {"tag": "E-101-MCP"},
                         "role": "contributor", "actor": "design-agent", "rationale": "unauth mcp propose"}),
            ("pid_add", {"id": "eq.e203", "kind": "equipment", "tag": "E-203", "sheet": "PID-1",
                         "role": "contributor", "actor": "design-agent"}),
        ]
        for tname, targs in mcp_writes:
            resp = handle_mcp_message({
                "jsonrpc": "2.0", "id": 2, "method": "tools/call",
                "params": {"name": tname, "arguments": targs},
            })
            self.assertIn("FR-22.auth_required", json.dumps(resp), f"Expected FR-22.auth_required on MCP {tname}")

        # Positive control: token-bound write succeeds
        _ok(
            self, self.root, "propose", "--type", "entity.revised", "--subject", "eq.e101",
            "--data", '{"tag":"E-101-AUTH"}', "--role", "contributor", "--actor", "design-agent",
            "--rationale", "authorized revise", principals_file=self.pfile, token="tok-contrib",
        )

    def test_enforced_governance_explicit_anonymous_grant_only(self):
        """Policy explicitly granting an action to 'anonymous' allows only that action; wildcard '*' does not grant anonymous."""
        self._enable_governance_enforce(rules=[
            {"effect": "allow", "role": "admin", "actions": ["*"]},
            {"effect": "allow", "role": "*", "actions": ["revise", "supersede"]},
            {"effect": "allow", "role": "contributor", "actions": ["assert"]},
            {"effect": "allow", "role": "anonymous", "actions": ["assert"]},
        ])
        # Explicitly granted to anonymous: assert (entity.created) succeeds without token
        _ok(
            self, self.root, "propose", "--type", "entity.created", "--subject", "eq.anon1",
            "--kind", "equipment", "--data", '{"tag":"A-1"}',
            "--role", "contributor", "--actor", "anon.cli", "--rationale", "explicit anon assert",
        )
        # Wildcard '*' rule for 'revise' does NOT explicitly grant 'anonymous': fails closed
        r_rev = _cli(
            self.root, "propose", "--type", "entity.revised", "--subject", "eq.e101",
            "--data", '{"tag":"E-101-ANON"}', "--role", "contributor", "--actor", "anon.cli",
            "--rationale", "wildcard must not grant anon",
        )
        assert_rejected_result(self, r_rev, "FR-22.auth_required")


if __name__ == "__main__":
    unittest.main()
