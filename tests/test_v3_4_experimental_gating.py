"""Contract tests for v3.4.0 experimental feature opt-in gating (multicase)."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rejection_helpers import assert_rejected_result

REPO = Path(__file__).resolve().parent.parent
SOT = str(REPO / "sot.py")


class TestExperimentalGating(unittest.TestCase):
    def _write_principals(self, td):
        pf = Path(td) / "principals.json"
        pf.write_text(json.dumps({
            "tokens": {
                "tok-admin": {"actor": "marta.admin", "role": "admin", "principal_type": "human"},
                "tok-approver": {"actor": "kenneth.approver", "role": "approver", "principal_type": "human"},
                "tok-qualifier": {"actor": "farah.qual", "role": "qualifier", "principal_type": "human"},
                "tok-contrib": {"actor": "bot.agent", "role": "contributor", "principal_type": "agent"},
                "tok-agent-admin": {"actor": "bot.admin", "role": "admin", "principal_type": "agent"},
            }
        }))
        return str(pf)

    def _cli(self, store, pf, token, *args):
        cmd = [sys.executable, SOT, "--root", str(store)]
        if pf:
            cmd += ["--principals-file", pf]
        if token:
            cmd += ["--principal-token", token]
        cmd += list(args)
        return subprocess.run(cmd, capture_output=True, text=True)

    def _ok(self, p, label=""):
        self.assertEqual(p.returncode, 0, f"{label} failed:\nSTDOUT: {p.stdout}\nSTDERR: {p.stderr}")
        return p

    def _mcp(self, store, pf, token, tool, arguments):
        req = {
            "jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": tool, "arguments": arguments},
        }
        cmd = [sys.executable, SOT, "--root", str(store), "--principals-file", pf]
        if token:
            cmd += ["--principal-token", token]
        cmd += ["mcp"]
        p = subprocess.run(cmd, input=json.dumps(req) + "\n", capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, f"MCP transport failed: {p.stderr}")
        resp = json.loads(p.stdout.strip().splitlines()[-1])
        res = resp.get("result") or {}
        content = res.get("content") or []
        txt = content[0].get("text", "{}") if content else "{}"
        return bool(res.get("isError")), json.loads(txt)

    def _event_count(self, store):
        evf = Path(store) / "events" / "events.jsonl"
        return sum(1 for ln in evf.read_text().splitlines() if ln.strip()) if evf.exists() else 0

    def test_multicase_writes_rejected_until_human_admin_opt_in_and_reads_marked_experimental(self):
        with tempfile.TemporaryDirectory() as td:
            pf = self._write_principals(td)
            store = Path(td) / "store"
            self._ok(self._cli(store, None, None, "init", str(store), "--name", "exp-gate", "--v3"), "init")
            self._ok(self._cli(store, pf, "tok-admin", "governed-reads", "migrate", "--apply",
                               "--role", "admin", "--actor", "marta.admin", "--rationale", "gr"), "gr")
            self._ok(self._cli(store, pf, "tok-admin", "calc-qual", "migrate", "--apply",
                               "--role", "admin", "--actor", "marta.admin", "--rationale", "cq"), "cq")

            # Seed entity + qualified calculator (CORE single-case must work without experimental opt-in)
            self._ok(self._cli(store, pf, "tok-contrib", "propose", "--type", "entity.created", "--subject", "eq.p1",
                               "--data", json.dumps({"flow": {"v": 10.0, "unit": "kg/s"}}),
                               "--role", "contributor", "--actor", "bot.agent", "--rationale", "seed"), "seed")
            self._ok(self._cli(store, pf, "tok-admin", "propose", "--type", "input_set.defined", "--subject", "set-1",
                               "--payload", json.dumps({"title": "S1", "members": "*"}),
                               "--role", "admin", "--actor", "marta.admin", "--rationale", "is1"), "is1")
            cdir = store / "calcs"
            cdir.mkdir(parents=True, exist_ok=True)
            cpath = cdir / "c1.py"
            cpath.write_text("import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'result': {'y': 20.0}}))\n")
            sha = hashlib.sha256(cpath.read_bytes()).hexdigest()
            self._ok(self._cli(store, pf, "tok-contrib", "calc-qual", "register", "calculator:c1",
                               "--title", "C1", "--discipline", "process", "--role", "contributor", "--actor", "bot.agent"), "reg")
            self._ok(self._cli(store, pf, "tok-contrib", "calc-qual", "publish", "calculator:c1",
                               "--version", "1.0.0", "--code-sha256", sha, "--method-basis", "linear", "--validity-envelope", json.dumps({"flow": {"min": 0, "max": 1000, "unit": "kg/s"}}),
                               "--reference-cases", json.dumps([{"id": "r1", "inputs": {"flow": 10}, "expected": {"y": 20}, "passed": True}]),
                               "--role", "contributor", "--actor", "bot.agent"), "pub")
            self._ok(self._cli(store, pf, "tok-contrib", "calc-qual", "submit-review", "calculator:c1",
                               "--version", "1.0.0", "--role", "contributor", "--actor", "bot.agent"), "sub")
            self._ok(self._cli(store, pf, "tok-qualifier", "calc-qual", "qualify", "calculator:c1",
                               "--version", "1.0.0", "--role", "qualifier", "--actor", "farah.qual"), "qual")
            self._ok(self._cli(store, pf, "tok-contrib", "bind-calc", "--id", "calc.single", "--input-set", "set-1",
                               "--tool", "c1", "--tool-version", "1.0.0", "--calculator-id", "calculator:c1",
                               "--calculator-version", "1.0.0", "--code-sha256", sha, "--input", "id:eq.p1",
                               "--result", json.dumps({"y": 20.0}),
                               "--role", "contributor", "--actor", "bot.agent", "--rationale", "single"), "single-bind")
            single_rd = json.loads(self._ok(self._cli(store, pf, "tok-admin", "read", "calc.single", "--read-mode", "head", "--json"), "single-rd").stdout)["result"]
            self.assertNotIn("experimental", single_rd)

            n0 = self._event_count(store)

            # 1. All multi-case writes rejected with EXPERIMENTAL.feature_not_enabled and hint (CLI + MCP + raw propose)
            for label, cmd in [
                ("cases migrate", ("cases", "migrate", "--apply", "--role", "admin", "--actor", "marta.admin", "--rationale", "mig")),
                ("case define", ("case", "define", "case.norm", "--category", "normal", "--role", "contributor", "--actor", "bot.agent", "--rationale", "def")),
                ("case-set define", ("case-set", "define", "cset.all", "--mode", "dynamic", "--categories", "normal", "--role", "contributor", "--actor", "bot.agent", "--rationale", "cs")),
                ("bind-calc --case-set", ("bind-calc", "--id", "calc.mc", "--input-set", "set-1", "--case-set", "cset.all",
                                          "--tool", "c1", "--tool-version", "1.0.0", "--calculator-id", "calculator:c1",
                                          "--calculator-version", "1.0.0", "--code-sha256", sha, "--input", "id:eq.p1",
                                          "--role", "contributor", "--actor", "bot.agent", "--rationale", "mc")),
                ("cases run", ("cases", "run", "calc.single", "--role", "contributor", "--actor", "bot.agent", "--rationale", "run")),
                ("raw propose case.defined", ("propose", "--type", "case.defined", "--subject", "case.raw",
                                              "--payload", json.dumps({"label": "Raw", "category": "normal"}),
                                              "--role", "contributor", "--actor", "bot.agent", "--rationale", "raw")),
            ]:
                with self.subTest(blocked_cli=label):
                    r = self._cli(store, pf, "tok-admin" if "migrate" in label else "tok-contrib", *cmd)
                    assert_rejected_result(self, r, "EXPERIMENTAL.feature_not_enabled")
                    self.assertIn("store enable-experimental --feature multicase", r.stderr)

            is_err, mcp_blk = self._mcp(store, pf, "tok-contrib", "case_define", {
                "case_id": "case.mcp", "category": "normal", "role": "contributor", "actor": "bot.agent", "rationale": "mcp"
            })
            self.assertTrue(is_err)
            self.assertEqual(mcp_blk.get("rule_code"), "EXPERIMENTAL.feature_not_enabled")
            self.assertEqual(self._event_count(store), n0, "Rejected experimental writes must append 0 events")

            # 2. Agent and non-admin human cannot enable experimental
            for label, tok, role, actor in [
                ("agent contributor", "tok-contrib", "contributor", "bot.agent"),
                ("agent admin", "tok-agent-admin", "admin", "bot.admin"),
                ("human approver", "tok-approver", "approver", "kenneth.approver"),
            ]:
                with self.subTest(blocked_enable=label):
                    r = self._cli(store, pf, tok, "store", "enable-experimental", "--feature", "multicase",
                                  "--role", role, "--actor", actor, "--rationale", "try enable")
                    assert_rejected_result(self, r, "EXPERIMENTAL.requires_human_admin")
            self.assertEqual(self._event_count(store), n0)

            # Unknown feature rejected
            r_unk = self._cli(store, pf, "tok-admin", "store", "enable-experimental", "--feature", "bogus",
                              "--role", "admin", "--actor", "marta.admin", "--rationale", "unknown")
            assert_rejected_result(self, r_unk, "EXPERIMENTAL.unknown_feature")

            # 3. Human admin opts in via CLI
            self._ok(self._cli(store, pf, "tok-admin", "store", "enable-experimental", "--feature", "multicase",
                               "--role", "admin", "--actor", "marta.admin", "--rationale", "opt in"), "enable-exp")

            # 4. Multi-case writes now succeed, and all multi-case reads carry experimental: true
            self._ok(self._cli(store, pf, "tok-admin", "cases", "migrate", "--apply",
                               "--role", "admin", "--actor", "marta.admin", "--rationale", "mig"), "mig")
            self._ok(self._cli(store, pf, "tok-approver", "case", "define", "case.norm", "--category", "normal", "--activate",
                               "--role", "approver", "--actor", "kenneth.approver", "--rationale", "norm"), "cdef")
            self._ok(self._cli(store, pf, "tok-contrib", "case-set", "define", "cset.all", "--mode", "dynamic", "--categories", "normal",
                               "--role", "contributor", "--actor", "bot.agent", "--rationale", "cs"), "csdef")
            self._ok(self._cli(store, pf, "tok-contrib", "bind-calc", "--id", "calc.mc", "--input-set", "set-1", "--case-set", "cset.all",
                               "--tool", "c1", "--tool-version", "1.0.0", "--calculator-id", "calculator:c1",
                               "--calculator-version", "1.0.0", "--code-sha256", sha, "--input", "id:eq.p1",
                               "--envelope-rules", json.dumps({"y": {"op": "max"}}),
                               "--role", "contributor", "--actor", "bot.agent", "--rationale", "mc"), "mc-bind")
            self._ok(self._cli(store, pf, "tok-contrib", "cases", "run", "calc.mc",
                               "--role", "contributor", "--actor", "bot.agent", "--rationale", "run"), "mc-run")

            for label, cmd in [
                ("case list", ("case", "list")),
                ("case show", ("case", "show", "case.norm")),
                ("case-set list", ("case-set", "list")),
                ("case-set show", ("case-set", "show", "cset.all")),
                ("cases envelope", ("cases", "envelope", "calc.mc")),
            ]:
                with self.subTest(exp_read=label):
                    doc = json.loads(self._ok(self._cli(store, pf, "tok-admin", *cmd), label).stdout)
                    self.assertTrue(doc.get("experimental"), f"{label} missing experimental=true: {doc}")

            for rm in ("governing", "head"):
                rd = json.loads(self._ok(self._cli(store, pf, "tok-admin", "read", "calc.mc", "--read-mode", rm, "--json"), rm).stdout)["result"]
                self.assertTrue(rd.get("experimental"), f"read calc.mc {rm} missing experimental=true")
            is_err, mcp_rd = self._mcp(store, pf, "tok-admin", "read", {"target": "calc.mc", "read_mode": "head"})
            self.assertFalse(is_err)
            self.assertTrue(mcp_rd["result"].get("experimental"))

            # 5. Even in a test-mode store, agent cannot enable experimental
            tstore = Path(td) / "tstore"
            self._ok(self._cli(tstore, None, None, "init", str(tstore), "--name", "tm-exp", "--v3", "--test-mode"), "init-tm")
            r_tm = self._cli(tstore, pf, "tok-agent-admin", "store", "enable-experimental", "--feature", "multicase",
                             "--role", "admin", "--actor", "bot.admin", "--rationale", "agent in tm")
            assert_rejected_result(self, r_tm, "EXPERIMENTAL.requires_human_admin")
            is_err, mcp_ok = self._mcp(tstore, pf, "tok-admin", "store_enable_experimental", {
                "feature": "multicase", "role": "admin", "actor": "marta.admin", "rationale": "mcp opt in"
            })
            self.assertFalse(is_err, f"MCP human admin enable failed: {mcp_ok}")


if __name__ == "__main__":
    unittest.main()
