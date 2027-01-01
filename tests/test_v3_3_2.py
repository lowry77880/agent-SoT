"""Contract tests for v3.3.2 security patch: approve/review/verify require token-bound human + authorized role."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sot_pkg import mcp_server as ms
from tests.rejection_helpers import assert_rejected_result


def run_sot(*args):
    return subprocess.run([sys.executable, str(ROOT / "sot.py"), *args], capture_output=True, text=True)


class TestV332SecurityPatch(unittest.TestCase):
    def test_agent_contributor_rejected_from_approve_verify_review_cli_and_mcp(self):
        with tempfile.TemporaryDirectory() as td:
            store = Path(td) / "store"
            pfile = Path(td) / "principals.json"
            pfile.write_text(json.dumps({
                "tok-lark": {"actor": "lark", "role": "contributor", "principal_type": "agent", "party": "contractor"},
                "tok-maren": {"actor": "maren", "role": "approver", "principal_type": "human", "party": "owner"},
                "tok-petra": {"actor": "petra", "role": "qualifier", "principal_type": "human", "party": "qa"},
                "tok-agent-app": {"actor": "bot-app", "role": "approver", "principal_type": "agent", "party": "contractor"},
            }), encoding="utf-8")
            pf = str(pfile)

            r = run_sot("init", str(store), "--name", "sec-v332", "--v3")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

            # Agent contributor creates an equipment entity
            r = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-lark",
                        "propose", "--type", "entity.created", "--subject", "equipment:P-101",
                        "--role", "contributor", "--actor", "lark", "--rationale", "create pump",
                        "--payload", json.dumps({"kind": "equipment", "title": "Pump 101", "data": {}}))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

            # 1. CLI: agent contributor calling approve -> REJECTED with FR-22.human_principal_required
            p_ap = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-lark",
                           "approve", "equipment:P-101", "--actor", "lark", "--role", "contributor", "--rationale", "agent approve")
            assert_rejected_result(self, p_ap, "FR-22.human_principal_required")

            # 2. CLI: agent with approver role calling approve -> REJECTED with FR-22.human_principal_required
            p_ap2 = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-app",
                            "approve", "equipment:P-101", "--actor", "bot-app", "--role", "approver", "--rationale", "agent approver")
            assert_rejected_result(self, p_ap2, "FR-22.human_principal_required")

            # 3. CLI: unauthenticated human claim calling approve -> REJECTED with FR-22.human_principal_required
            p_ap3 = run_sot("--root", str(store), "approve", "equipment:P-101",
                            "--actor", "maren", "--role", "approver", "--rationale", "no token")
            assert_rejected_result(self, p_ap3, "FR-22.human_principal_required")

            # 4. MCP: agent contributor calling approve -> REJECTED with FR-22.human_principal_required
            req_line = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                "name": "approve",
                "arguments": {"subject": "equipment:P-101", "role": "contributor", "actor": "lark", "rationale": "mcp agent approve"}
            }}) + "\n"
            p_mcp = subprocess.run(
                [sys.executable, str(ROOT / "sot.py"), "--root", str(store), "--principals-file", pf, "--principal-token", "tok-lark", "mcp"],
                input=req_line, capture_output=True, text=True
            )
            mcp_out = json.loads(p_mcp.stdout.strip().splitlines()[-1])
            assert_rejected_result(self, mcp_out, "FR-22.human_principal_required")

            # 5. CLI: agent contributor calling vv.recorded on a requirement -> REJECTED with FR-22.human_principal_required
            r_req = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-maren",
                            "propose", "--type", "requirement.defined", "--subject", "req.sec.1",
                            "--role", "approver", "--actor", "maren", "--rationale", "add req",
                            "--payload", json.dumps({"title": "Sec Req", "data": {"statement": "Pump shall be verified.", "verification_method": "inspection", "acceptance_criterion": "Pump inspection record shows pass.", "rationale": "Safety basis"}}))
            self.assertEqual(r_req.returncode, 0, r_req.stdout + r_req.stderr)
            r_doc = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-maren",
                            "propose", "--type", "entity.created", "--subject", "doc.insp.1",
                            "--role", "approver", "--actor", "maren", "--rationale", "add insp doc",
                            "--payload", json.dumps({"kind": "document", "title": "Insp", "refs": ["req.sec.1"], "data": {"record_type": "inspection", "result": "pass", "requirements": ["req.sec.1"], "inspected_item": "equipment:P-101", "revision": 1, "findings": "ok", "report_id": "INSP-1"}}))
            self.assertEqual(r_doc.returncode, 0, r_doc.stdout + r_doc.stderr)
            p_vv = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-lark",
                           "propose", "--type", "vv.recorded", "--subject", "req.sec.1",
                           "--role", "contributor", "--actor", "lark", "--rationale", "agent verify",
                           "--evidence", "document:doc.insp.1", "--payload", json.dumps({"method": "inspection", "result": "pass", "evidence": [{"kind": "inspection", "ref": "doc.insp.1"}]}))
            assert_rejected_result(self, p_vv, "FR-22.human_principal_required")
            # Human qualifier calling vv.recorded on req.sec.1 -> SUCCEEDS
            p_vv_ok = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-petra",
                              "propose", "--type", "vv.recorded", "--subject", "req.sec.1",
                              "--role", "qualifier", "--actor", "petra", "--rationale", "qualifier verify",
                              "--evidence", "document:doc.insp.1", "--payload", json.dumps({"method": "inspection", "result": "pass", "evidence": [{"kind": "inspection", "ref": "doc.insp.1"}]}))
            self.assertEqual(p_vv_ok.returncode, 0, p_vv_ok.stdout + p_vv_ok.stderr)

            # 6. CLI: token-bound human approver calling approve -> SUCCEEDS
            p_ok = run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-maren",
                           "approve", "equipment:P-101", "--actor", "maren", "--role", "approver", "--rationale", "human approve")
            self.assertEqual(p_ok.returncode, 0, p_ok.stdout + p_ok.stderr)


if __name__ == "__main__":
    unittest.main()
