"""Contract tests for v3.3.6: default governing reads and latest accepted calculation results."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOT = str(ROOT / "sot.py")


class TestV336GoverningReads(unittest.TestCase):
    def _cli(self, store, pfile, tok, *args):
        cmd = [sys.executable, SOT]
        if args and args[0] != "init":
            cmd += ["--root", str(store)]
        if pfile and tok:
            cmd += ["--principals-file", pfile, "--principal-token", tok]
        cmd += list(args)
        return subprocess.run(cmd, cwd=str(ROOT), text=True, capture_output=True)

    def _mcp(self, store, pfile, tok, tool, arguments):
        cmd = [sys.executable, SOT, "--root", str(store),
               "--principals-file", pfile, "--principal-token", tok, "mcp"]
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool, "arguments": arguments}},
        ]
        p = subprocess.run(cmd, cwd=str(ROOT), input="\n".join(json.dumps(r) for r in reqs) + "\n",
                           text=True, capture_output=True)
        lines = [ln for ln in p.stdout.splitlines() if ln.strip()]
        resp = json.loads(lines[-1])
        txt = ((resp.get("result") or {}).get("content") or [{}])[0].get("text", "")
        return json.loads(txt)

    def _ok(self, p, label):
        self.assertEqual(p.returncode, 0, f"{label} failed: {p.stdout} {p.stderr}")
        return p

    def test_default_read_mode_and_accepted_vs_rebound_governing(self):
        with tempfile.TemporaryDirectory() as td:
            s = Path(td) / "st"
            pf = Path(td) / "p.json"
            pf.write_text(json.dumps({
                "tok-admin": {"actor": "a.admin", "principal_type": "human", "role": "admin"},
                "tok-approver": {"actor": "a.approver", "principal_type": "human", "role": "approver"},
                "tok-qualifier": {"actor": "a.qual", "principal_type": "human", "role": "qualifier"},
                "tok-contrib": {"actor": "c.agent", "principal_type": "agent", "role": "contributor"},
            }), encoding="utf-8")

            self._ok(self._cli(s, None, None, "init", str(s), "--name", "V336-READ", "--v3"), "init")
            self._ok(self._cli(s, str(pf), "tok-admin", "governed-reads", "migrate", "--apply",
                               "--role", "admin", "--actor", "a.admin", "--rationale", "enable gr"), "gr")
            self._ok(self._cli(s, str(pf), "tok-contrib", "propose", "--type", "entity.created",
                               "--subject", "eq.v1", "--kind", "equipment", "--title", "V1",
                               "--data", json.dumps({"design_temp": 100, "plate_thk": 12}),
                               "--role", "contributor", "--actor", "c.agent", "--rationale", "create"), "e1")
            self._ok(self._cli(s, str(pf), "tok-admin", "propose", "--type", "input_set.defined",
                               "--subject", "set-1", "--payload", json.dumps({"title": "S1", "members": "*"}),
                               "--role", "admin", "--actor", "a.admin", "--rationale", "is"), "is")
            # Accept ONLY design_temp
            acc1 = json.loads(self._ok(self._cli(s, str(pf), "tok-approver", "governed-reads", "accept", "eq.v1",
                               "--field", "design_temp", "--role", "approver", "--actor", "a.approver",
                               "--rationale", "accept temp"), "acc-temp").stdout)
            r_gov0 = json.loads(self._ok(self._cli(s, str(pf), "tok-admin", "read", "eq.v1",
                                                   "--read-mode", "governing", "--json"), "gov0").stdout)["result"]
            acc1_id = r_gov0["governed_fields"]["design_temp"]["governing_source"]["event_id"]

            # E08.2: head read marks unaccepted plate_thk provisional, keeps accepted design_temp clean
            r_head = json.loads(self._ok(self._cli(s, str(pf), "tok-admin", "read", "eq.v1",
                                                   "--read-mode", "head", "--json"), "head-e1").stdout)["result"]
            self.assertEqual(r_head["governed_fields"]["design_temp"]["status"], "none")
            self.assertEqual(r_head["governed_fields"]["plate_thk"]["status"], "provisional")
            self.assertIn("provisional", r_head["inline_statuses"])

            # Bind a calc and run it
            cdir = s / "calcs"
            cdir.mkdir(parents=True, exist_ok=True)
            code = (
                "import json, sys\n"
                "req = json.load(sys.stdin)\n"
                "sel = req.get('selected_inputs') or req.get('inputs') or {}\n"
                "ent = sel.get('id:eq.v1') or sel.get('eq.v1') or {}\n"
                "if isinstance(ent, list) and ent: ent = ent[0]\n"
                "d = ent.get('data') if isinstance(ent, dict) and isinstance(ent.get('data'), dict) else (ent if isinstance(ent, dict) else {})\n"
                "print(json.dumps({'y': float(d.get('design_temp', 0)) * 2.0}))\n"
            )
            (cdir / "c1.py").write_text(code, encoding="utf-8")
            sha = hashlib.sha256(code.encode()).hexdigest()

            self._ok(self._cli(s, str(pf), "tok-admin", "calc-qual", "migrate", "--apply",
                               "--role", "admin", "--actor", "a.admin", "--rationale", "cq"), "cq")
            self._ok(self._cli(s, str(pf), "tok-contrib", "calc-qual", "register", "calculator:c1",
                               "--title", "C1", "--role", "contributor", "--actor", "c.agent"), "cq-reg")
            self._ok(self._cli(s, str(pf), "tok-contrib", "calc-qual", "publish", "calculator:c1",
                               "--version", "1.0.0", "--code-sha256", sha, "--method-basis", "linear",
                               "--validity-envelope", json.dumps({"design_temp": {"min": 0, "max": 1000}}),
                               "--reference-cases", json.dumps([{"id": "r1", "inputs": {"design_temp": 100}, "expected": {"y": 200}, "passed": True}]),
                               "--role", "contributor", "--actor", "c.agent"), "cq-pub")
            self._ok(self._cli(s, str(pf), "tok-contrib", "calc-qual", "submit-review", "calculator:c1",
                               "--version", "1.0.0", "--role", "contributor", "--actor", "c.agent"), "cq-sub")
            self._ok(self._cli(s, str(pf), "tok-qualifier", "calc-qual", "qualify", "calculator:c1",
                               "--version", "1.0.0", "--role", "qualifier", "--actor", "a.qual"), "cq-qual")
            self._ok(self._cli(s, str(pf), "tok-contrib", "bind-calc", "--id", "calc.b1", "--input-set", "set-1",
                               "--tool", "c1", "--tool-version", "1.0.0", "--calculator-id", "calculator:c1",
                               "--calculator-version", "1.0.0", "--code-sha256", sha,
                               "--input", "id:eq.v1", "--result", json.dumps({"y": 200.0}),
                               "--role", "contributor", "--actor", "c.agent", "--rationale", "bind"), "bind")

            # E08.5: governing read on unaccepted calc binding returns candidate-only (result=None)
            c_gov_pre = json.loads(self._ok(self._cli(s, str(pf), "tok-admin", "read", "calc.b1",
                                                      "--read-mode", "governing", "--json"), "calc-gov-pre").stdout)["result"]
            self.assertIsNone(c_gov_pre["result"])
            self.assertEqual(c_gov_pre["inline_status"], "candidate-only")
            self.assertEqual(c_gov_pre["pending_proposals_count"], 1)

            # Omitted read mode must apply the same governing semantics (CLI and MCP).
            d = json.loads(self._ok(self._cli(s, str(pf), "tok-admin", "read", "calc.b1", "--json"), "default").stdout)["result"]
            dm = self._mcp(s, str(pf), "tok-admin", "read", {"target": "calc.b1"})["result"]
            for got in (d, dm):
                with self.subTest(stage="never accepted", mcp=got is dm):
                    self.assertEqual(got["read_mode"], "governing")
                    self.assertIsNone(got["result"])
                    self.assertIn("candidate-only", got["inline_statuses"])
                    self.assertEqual([p["value"] for p in got["pending_proposals"]["result"]], [{"y": 200.0}])

            # Head read on unaccepted calc binding marks provisional=True
            c_head_pre = json.loads(self._ok(self._cli(s, str(pf), "tok-admin", "read", "calc.b1",
                                                       "--read-mode", "head", "--json"), "calc-head-pre").stdout)["result"]
            self.assertEqual(c_head_pre["result"], {"y": 200.0})
            self.assertTrue(c_head_pre["provisional"])
            self.assertIn("provisional", c_head_pre["inline_statuses"])

            # Accept calc.b1 result -> governing read now returns {"y": 200.0}
            self._ok(self._cli(s, str(pf), "tok-approver", "governed-reads", "accept", "calc.b1",
                               "--field", "result", "--role", "approver", "--actor", "a.approver",
                               "--rationale", "accept calc"), "acc-calc")
            c_gov_post = json.loads(self._ok(self._cli(s, str(pf), "tok-admin", "read", "calc.b1",
                                                       "--read-mode", "governing", "--json"), "calc-gov-post").stdout)["result"]
            self.assertEqual(c_gov_post["result"], {"y": 200.0})

            # E19.6: create baseline bl1, revise eq.v1 to 500, recompute calc.b1 -> y=1000.0
            self._ok(self._cli(s, str(pf), "tok-admin", "baseline", "create", "bl1", "--input-set", "set-1",
                               "--role", "admin", "--actor", "a.admin", "--rationale", "freeze bl1"), "bl1")
            self._ok(self._cli(s, str(pf), "tok-admin", "propose", "--type", "entity.revised",
                               "--subject", "eq.v1", "--data", json.dumps({"design_temp": 500, "plate_thk": 12}),
                               "--role", "admin", "--actor", "a.admin", "--rationale", "rev"), "rev")
            self._ok(self._cli(s, str(pf), "tok-approver", "governed-reads", "accept", "eq.v1",
                               "--field", "design_temp", "--supersedes", acc1_id,
                               "--role", "approver", "--actor", "a.approver",
                               "--rationale", "accept revised temp"), "acc-temp-2")
            self._ok(self._cli(s, str(pf), "tok-admin", "propose", "--type", "input_set.defined",
                               "--subject", "set-2", "--payload", json.dumps({"title": "S2", "members": "*"}),
                               "--role", "admin", "--actor", "a.admin", "--rationale", "is2"), "is2")
            self._ok(self._cli(s, str(pf), "tok-admin", "bind-calc", "--id", "calc.b1", "--input-set", "set-2",
                               "--tool", "c1", "--tool-version", "1.0.0", "--calculator-id", "calculator:c1",
                               "--calculator-version", "1.0.0", "--code-sha256", sha, "--rebind",
                               "--input", "id:eq.v1", "--result", json.dumps({"y": 1000.0}),
                               "--role", "admin", "--actor", "a.admin", "--rationale", "rebind after bl1"), "rebind")

            c_head_after = json.loads(self._ok(self._cli(s, str(pf), "tok-admin", "read", "calc.b1",
                                                         "--read-mode", "head", "--json"), "head-after").stdout)["result"]
            self.assertEqual(c_head_after["result"], {"y": 1000.0})

            # Governing reads retain the accepted 200 and expose the unaccepted rebound 1000.
            self.assertIn("provisional", c_head_after["inline_statuses"])
            reads = []
            for mode_args in ([], ["--read-mode", "governing"]):
                reads.append(json.loads(self._ok(self._cli(s, str(pf), "tok-admin", "read", "calc.b1", *mode_args, "--json"), "after").stdout)["result"])
            for args in ({"target": "calc.b1"}, {"target": "calc.b1", "read_mode": "governing"}):
                reads.append(self._mcp(s, str(pf), "tok-admin", "read", args)["result"])
            for i, got in enumerate(reads):
                with self.subTest(stage="rebound", read=i):
                    self.assertEqual(got["result"], {"y": 200.0})
                    self.assertEqual([p["value"] for p in (got.get("pending_proposals") or {}).get("result", [])], [{"y": 1000.0}])

            # CLI baseline:bl1 read MUST return frozen 200.0, NOT current 1000.0
            c_bl_cli = json.loads(self._ok(self._cli(s, str(pf), "tok-admin", "read", "calc.b1",
                                                     "--read-mode", "baseline:bl1", "--json"), "bl-cli").stdout)["result"]
            self.assertEqual(c_bl_cli["result"], {"y": 200.0})
            self.assertEqual(c_bl_cli["baseline_id"], "bl1")

            # MCP baseline:bl1 read MUST also return frozen 200.0
            c_bl_mcp = self._mcp(s, str(pf), "tok-admin", "read", {"target": "calc.b1", "read_mode": "baseline:bl1"})["result"]
            self.assertEqual(c_bl_mcp["result"], {"y": 200.0})
            self.assertEqual(c_bl_mcp["baseline_id"], "bl1")


            # Accept the newer result: it becomes governing and is no longer pending.
            prior = c_gov_post["governing_source"]["event_id"]
            self._ok(self._cli(s, str(pf), "tok-approver", "governed-reads", "accept", "calc.b1",
                               "--field", "result", "--supersedes", prior,
                               "--role", "approver", "--actor", "a.approver",
                               "--rationale", "accept rebound calc"), "accept rebound")
            final = json.loads(self._ok(self._cli(s, str(pf), "tok-admin", "read", "calc.b1", "--json"), "final").stdout)["result"]
            self.assertEqual(final["result"], {"y": 1000.0})
            self.assertFalse(final.get("pending_proposals"))


if __name__ == "__main__":
    unittest.main()
