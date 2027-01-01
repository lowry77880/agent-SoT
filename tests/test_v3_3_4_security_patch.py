"""v3.3.4 security regression tests for (a) agent waiver sign-offs in ordinary v3 stores and (b) protected keys on entity.revised."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.rejection_helpers import assert_rejected_result

REPO = Path(__file__).resolve().parent.parent
SOT = str(REPO / "sot.py")


def run_sot(*args, env_extra=None):
    env = dict(os.environ)
    env.pop("SOT_PRINCIPAL_TOKEN", None)
    env.pop("SOT_PRINCIPALS_FILE", None)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, SOT, *args],
        capture_output=True, text=True, cwd=str(REPO), env=env,
    )


def run_mcp(store_dir, principals_file, token, tool_name, arguments):
    req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool_name, "arguments": arguments}}) + "\n"
    cmd = [sys.executable, SOT, "--root", str(store_dir)]
    if principals_file:
        cmd += ["--principals-file", str(principals_file)]
    if token:
        cmd += ["--principal-token", str(token)]
    cmd.append("mcp")
    env = dict(os.environ)
    env.pop("SOT_PRINCIPAL_TOKEN", None)
    env.pop("SOT_PRINCIPALS_FILE", None)
    proc = subprocess.run(cmd, input=req, capture_output=True, text=True, cwd=str(REPO), env=env)
    lines = [ln for ln in proc.stdout.strip().splitlines() if ln.strip()]
    return json.loads(lines[-1]) if lines else {"error": proc.stderr}


def write_principals(td):
    pf = Path(td) / "principals.json"
    pf.write_text(json.dumps({
        "tok-human-admin": {"actor": "maren", "role": "admin", "principal_type": "human"},
        "tok-human-approver": {"actor": "ivo", "role": "approver", "principal_type": "human"},
        "tok-agent-approver": {"actor": "aster", "role": "approver", "principal_type": "agent"},
        "tok-agent-admin": {"actor": "elm", "role": "admin", "principal_type": "agent"},
        "tok-agent-contrib": {"actor": "birch", "role": "contributor", "principal_type": "agent"},
    }), encoding="utf-8")
    return str(pf)


class TestV334SecurityPatch(unittest.TestCase):
    def test_a_agent_waiver_granted_and_closed_rejected_in_ordinary_v3_store(self):
        """(a) Agent committing waiver.granted or waiver.closed in an ordinary v3 store must be rejected via CLI & MCP."""
        with tempfile.TemporaryDirectory() as td:
            pf = write_principals(td)
            store = Path(td) / "store"
            self.assertEqual(run_sot("init", str(store), "--name", "ord-v3", "--v3").returncode, 0)
            # Create a requirement so waiver.granted has a valid target
            r_req = run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-human-admin",
                "propose", "--type", "requirement.defined", "--subject", "req.w1",
                "--payload", json.dumps({"title": "W1", "data": {
                    "statement": "Pressure <= 10 bar", "verification_method": "inspection",
                    "acceptance_criterion": "Pass", "rationale": "Safety",
                }}),
                "--role", "admin", "--actor", "maren", "--rationale", "req",
            )
            self.assertEqual(r_req.returncode, 0, r_req.stdout + r_req.stderr)

            # Agent approver attempting waiver.granted via CLI & MCP -> MUST BE REJECTED
            w_payload = {"target": "req.w1", "reason": "agent bypass", "scope": "temporary"}
            r_g_cli = run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-approver",
                "propose", "--type", "waiver.granted", "--subject", "waiver.w1",
                "--payload", json.dumps(w_payload),
                "--role", "approver", "--actor", "aster", "--rationale", "agent waiver",
            )
            assert_rejected_result(self, r_g_cli, "FR-22.human_principal_required")
            r_g_mcp = run_mcp(store, pf, "tok-agent-approver", "propose", {
                "type": "waiver.granted", "subject": "waiver.w1", "payload": w_payload,
                "role": "approver", "actor": "aster", "rationale": "agent waiver mcp",
            })
            assert_rejected_result(self, r_g_mcp, "FR-22.human_principal_required")

            # Human approver grants waiver.w1 legitimately
            r_h = run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-human-approver",
                "propose", "--type", "waiver.granted", "--subject", "waiver.w1",
                "--payload", json.dumps(w_payload),
                "--role", "approver", "--actor", "ivo", "--rationale", "human waiver",
            )
            self.assertEqual(r_h.returncode, 0, r_h.stdout + r_h.stderr)

            # Agent admin attempting waiver.closed via CLI & MCP -> MUST BE REJECTED
            c_payload = {"reason": "agent close"}
            r_c_cli = run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-admin",
                "propose", "--type", "waiver.closed", "--subject", "waiver.w1",
                "--payload", json.dumps(c_payload),
                "--role", "admin", "--actor", "elm", "--rationale", "agent close",
            )
            assert_rejected_result(self, r_c_cli, "FR-22.human_principal_required")
            r_c_mcp = run_mcp(store, pf, "tok-agent-admin", "propose", {
                "type": "waiver.closed", "subject": "waiver.w1", "payload": c_payload,
                "role": "admin", "actor": "elm", "rationale": "agent close mcp",
            })
            assert_rejected_result(self, r_c_mcp, "FR-22.human_principal_required")

    def test_b_entity_revised_and_status_changed_reject_smuggled_test_mode_false(self):
        """(b) Smuggling test_mode:false in entity.revised or status.changed payload must be rejected via CLI & MCP."""
        with tempfile.TemporaryDirectory() as td:
            pf = write_principals(td)
            store = Path(td) / "store"
            self.assertEqual(run_sot("init", str(store), "--name", "prot-v3", "--v3").returncode, 0)
            r_c = run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "propose", "--type", "entity.created", "--subject", "eq.ht4", "--kind", "equipment",
                "--payload", json.dumps({"title": "HT4", "data": {"service_label": "Line 4"}}),
                "--role", "contributor", "--actor", "birch", "--rationale", "create eq",
            )
            self.assertEqual(r_c.returncode, 0, r_c.stdout + r_c.stderr)

            smuggled = {"data": {"service_label": "Line four"}, "test_mode": False}
            r_cli = run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "propose", "--type", "entity.revised", "--subject", "eq.ht4",
                "--payload", json.dumps(smuggled),
                "--role", "contributor", "--actor", "birch", "--rationale", "smuggle cli",
            )
            assert_rejected_result(self, r_cli, "INV-26.test_mode_irreversible")

            r_mcp = run_mcp(store, pf, "tok-agent-contrib", "propose", {
                "type": "entity.revised", "subject": "eq.ht4", "payload": smuggled,
                "role": "contributor", "actor": "birch", "rationale": "smuggle mcp",
            })
            assert_rejected_result(self, r_mcp, "INV-26.test_mode_irreversible")

            r_st_mcp = run_mcp(store, pf, "tok-agent-contrib", "propose", {
                "type": "status.changed", "subject": "eq.ht4",
                "payload": {"status": "Preliminary", "test_mode": False},
                "role": "contributor", "actor": "birch", "rationale": "smuggle status",
            })
            assert_rejected_result(self, r_st_mcp, "INV-26.test_mode_irreversible")


if __name__ == "__main__":
    unittest.main()
