
"""CLI and MCP distinguish governance rejections from infrastructure failures."""
import contextlib
import fcntl
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tests"))

from sot_pkg import core, mcp_server  # noqa: E402
from rejection_helpers import assert_rejected_result  # noqa: E402


class TestErrorClassification(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="sot-errors-")
        self.store = Path(self.tmp.name) / "store"
        shutil.copytree(REPO / "fixtures" / "governance-demo", self.store)
        self.old_root = core.ROOT
        self.log = self.store / "events" / "events.jsonl"

    def tearDown(self):
        core.set_root(self.old_root)
        core.invalidate_state_cache()
        self.tmp.cleanup()

    def proposal(self, subject="system.classification_control", role="admin"):
        return [
            "propose", "--type", "entity.created", "--subject", subject,
            "--kind", "system", "--title", "Classification control",
            "--role", role, "--actor", "tester", "--status", "Preliminary",
            "--data", json.dumps({"description": "control"}),
            "--rationale", "classification test", "--evidence", "statement:test",
        ]

    def cli(self, *args, env=None, root=None):
        e = dict(os.environ)
        e.update(env or {})
        return subprocess.run(
            [sys.executable, str(REPO / "sot.py"), "--root", str(root or self.store), *args],
            capture_output=True, text=True, env=e, cwd=str(REPO), timeout=30,
        )

    def mcp(self, name, arguments, lean=False):
        core.set_root(str(self.store))
        core.invalidate_state_cache()
        msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": name, "arguments": arguments}}
        return mcp_server.handle_mcp_message(msg, profile="lean" if lean else None)

    def mcp_payload(self, response):
        body = json.loads(response["result"]["content"][0]["text"])
        self.assertEqual(body.get("error_class"), "infrastructure", response)
        self.assertFalse(body.get("ok"), response)
        return body

    def assert_infrastructure(self, result, code, kind):
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        body = json.loads(result.stderr)
        self.assertEqual(body["error_class"], "infrastructure", body)
        self.assertEqual(body["error_type"], kind, body)
        self.assertEqual(body["exit_code"], code, body)
        # An infrastructure failure must never satisfy a must-reject assertion.
        rejected_as_governance = False
        try:
            assert_rejected_result(self, result, "GATE.unknown_role")
        except AssertionError as exc:
            self.assertIn(f"Expected a rejection exit code (2 or 3), got {code}", str(exc))
        else:
            rejected_as_governance = True
        self.assertFalse(rejected_as_governance, "Infrastructure failure was counted as a governance rejection")
        return body

    def test_lock_timeout_is_infrastructure_in_cli_and_mcp(self):
        before = self.log.read_bytes()
        lock = self.log.parent / ".events.lock"
        with open(lock, "a+", encoding="utf-8") as held:
            fcntl.flock(held.fileno(), fcntl.LOCK_EX)
            try:
                r = self.cli(*self.proposal(), env={"SOT_LOCK_TIMEOUT": "0.1"})
                self.assert_infrastructure(r, 5, "lock_timeout")
                args = {
                    "type": "entity.created", "subject": "system.classification_mcp",
                    "kind": "system", "title": "MCP control", "role": "admin", "actor": "tester",
                    "data": {"description": "control"}, "rationale": "classification test",
                    "evidence": ["statement:test"],
                }
                with mock.patch.dict(os.environ, {"SOT_LOCK_TIMEOUT": "0.1"}):
                    response = self.mcp("propose", args)
                body = self.mcp_payload(response)
                self.assertEqual(body["error_class"], "infrastructure", body)
                self.assertEqual(body["error_type"], "lock_timeout", body)
                self.assertEqual(body["exit_code"], 5, body)
            finally:
                fcntl.flock(held.fileno(), fcntl.LOCK_UN)
        self.assertEqual(self.log.read_bytes(), before)
        ok = self.cli(*self.proposal())
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertGreater(len(self.log.read_bytes()), len(before))

    def test_missing_and_corrupt_store_are_infrastructure(self):
        missing = Path(self.tmp.name) / "missing-proposals.json"
        self.assert_infrastructure(self.cli("append", str(missing)), 4, "io")

        self.log.write_text(self.log.read_text(encoding="utf-8") + "{not json\n", encoding="utf-8")
        self.assert_infrastructure(self.cli("discover", "--json"), 6, "parse")
        for lean in (False, True):
            with self.subTest(lean=lean):
                response = self.mcp("sot_brief" if lean else "discover", {}, lean=lean)
                body = self.mcp_payload(response)
                self.assertEqual(body["error_class"], "infrastructure", body)
                self.assertEqual(body["error_type"], "parse", body)

    def test_missing_manifest_is_infrastructure(self):
        (self.store / "manifest.json").unlink()
        self.assert_infrastructure(self.cli("discover", "--json"), 4, "io")

    def test_unexpected_exception_is_infrastructure(self):
        def broken(argv=None):
            raise RuntimeError("unexpected test failure")
        from sot_pkg.error_types import classified_cli
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = classified_cli(broken)([])
        result = subprocess.CompletedProcess([], rc, "", err.getvalue())
        self.assert_infrastructure(result, 7, "unexpected")

        with mock.patch.object(mcp_server, "_invoke_profile_tool", side_effect=RuntimeError("unexpected test failure")):
            response = self.mcp("discover", {})
        self.assertEqual(response["error"]["data"]["error_class"], "infrastructure", response)

        response_input = io.StringIO("{bad json\n")
        output = io.StringIO()
        core.set_root(str(self.store))
        mcp_server.serve_stdio(response_input, output, poll_interval=0.1)
        body = json.loads(output.getvalue().splitlines()[0])
        self.assertEqual(body["error"]["code"], -32700)
        self.assertEqual(body["error"]["data"]["error_class"], "infrastructure")

    def test_governance_rejection_retains_exit_codes(self):
        before = self.log.read_bytes()
        r = self.cli(*self.proposal(role="observer"))
        body = json.loads(r.stderr)
        self.assertEqual(body["error_class"], "rejected", body)
        assert_rejected_result(self, r, "GATE.role_not_permitted", expected_exit=2)

        conflict = self.cli(*self.proposal(), "--expected-head", "00000000deadbeef")
        self.assertEqual(json.loads(conflict.stderr)["error_class"], "rejected")
        assert_rejected_result(self, conflict, "GATE.head_conflict", expected_exit=3)
        self.assertEqual(self.log.read_bytes(), before)

        ok = self.cli(*self.proposal())
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

        absent = Path(self.tmp.name) / "absent.md"
        v3 = self.cli("source", "register", "document.classification", "--file", str(absent), "--rev", "A")
        self.assert_infrastructure(v3, 4, "io")


if __name__ == "__main__":
    unittest.main()
