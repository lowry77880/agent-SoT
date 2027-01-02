"""Contract and performance tests for Multi-Case Operating Envelopes (§3.14, INV-25).

Exercises every write and read through the real CLI and real MCP server,
asserting every rejection via assert_rejected_result with explicit INV-25.* rule codes.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from tests.rejection_helpers import assert_rejected_result

ROOT = Path(__file__).resolve().parent.parent
SOT = str(ROOT / "sot.py")


class _MCBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.root = self.base / "store"
        self.pfile = self.base / "principals.json"
        self._setup_principals()
        p = self.cli("init", str(self.root), "--name", "mc-test", "--v3", "--role", "admin", "--actor", "alice.admin")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.cli_json("store", "enable-experimental", "--feature", "multicase", "--rationale", "opt in", token_key="admin")
        self.cli_json("cases", "migrate", "--apply", "--rationale", "enable cases", token_key="admin")
        self.calcs_dir = self.root / "calcs"
        self.calcs_dir.mkdir(exist_ok=True)
        self._write_calculators()

    def tearDown(self):
        self._tmp.cleanup()

    def _setup_principals(self):
        self.tokens = {
            "admin": "tok-admin-mc",
            "approver": "tok-approver-mc",
            "qualifier": "tok-qualifier-mc",
            "contributor_human": "tok-contrib-human-mc",
            "agent": "tok-agent-mc",
        }
        self.pfile.write_text(json.dumps({
            self.tokens["admin"]: {"actor": "alice.admin", "role": "admin", "principal_type": "human"},
            self.tokens["approver"]: {"actor": "alice.approver", "role": "approver", "principal_type": "human"},
            self.tokens["qualifier"]: {"actor": "quinn.qualifier", "role": "qualifier", "principal_type": "human"},
            self.tokens["contributor_human"]: {"actor": "carl.engineer", "role": "contributor", "principal_type": "human"},
            self.tokens["agent"]: {"actor": "design.agent", "role": "contributor", "principal_type": "agent"},
        }), encoding="utf-8")

    def _write_calculators(self):
        # Reactor HMB calc: computes heat_duty (kW), solids_load (kg/h), conversion (%) from stream.feed-01
        reactor_code = (
            "import json, sys\n"
            "req = json.loads(sys.stdin.read())\n"
            "d = req['inputs'].get('stream.feed-01', {}).get('data', req['inputs'].get('stream.feed-01', {}))\n"
            "reactant = float(d.get('reactant_wt_pct', 50.0))\n"
            "inert = float(d.get('inert_wt_pct', 10.0))\n"
            "unit = d.get('duty_unit', 'kW')\n"
            "duty_kw = round(100.0 + 5.0 * reactant, 2)\n"
            "duty_val = {'v': round(duty_kw / 1000.0, 5), 'unit': 'MW'} if unit == 'MW' else {'v': duty_kw, 'unit': 'kW'}\n"
            "if unit == 'bad_unit':\n"
            "    duty_val = {'v': duty_kw, 'unit': 'kg'}\n"
            "solids = {'v': round(1.5 * inert, 2), 'unit': 'kg/h'}\n"
            "conv = round(95.0 - 0.5 * inert - 0.1 * max(0.0, 60.0 - reactant), 2)\n"
            "print(json.dumps({'heat_duty': duty_val, 'solids_load': solids, 'conversion': conv}))\n"
        )
        (self.calcs_dir / "reactor_hmb.py").write_text(reactor_code, encoding="utf-8")
        # Downstream exchanger sizing calc: reads calc:b-reactor@envelope:heat_duty
        hx_code = (
            "import json, sys\n"
            "req = json.loads(sys.stdin.read())\n"
            "env = req['inputs'].get('calc:b-reactor@envelope:heat_duty', {})\n"
            "v = env.get('value') or {}\n"
            "kw = float(v.get('v', 0.0)) * (1000.0 if v.get('unit') == 'MW' else 1.0)\n"
            "print(json.dumps({'hx_area_m2': round(kw / 12.0, 2), 'governing_cases': env.get('governing_cases', [])}))\n"
        )
        (self.calcs_dir / "hx_sizing.py").write_text(hx_code, encoding="utf-8")

    def cli(self, *args, token_key=None, root=None):
        cmd = [sys.executable, SOT]
        if args and args[0] != "init":
            cmd += ["--root", str(root or self.root)]
        if token_key:
            cmd += ["--principals-file", str(self.pfile), "--principal-token", self.tokens[token_key]]
        cmd += list(args)
        return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)

    def cli_json(self, *args, token_key=None, root=None):
        p = self.cli(*args, token_key=token_key, root=root)
        self.assertEqual(p.returncode, 0, f"CLI failed ({args}):\n{p.stdout}\n{p.stderr}")
        return json.loads(p.stdout)

    def mcp(self, tool_name, arguments, token_key=None, root=None):
        cmd = [sys.executable, SOT, "--root", str(root or self.root)]
        if token_key:
            cmd += ["--principals-file", str(self.pfile), "--principal-token", self.tokens[token_key]]
        cmd += ["mcp"]
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool_name, "arguments": arguments}},
        ]
        p = subprocess.run(cmd, cwd=ROOT, input="\n".join(json.dumps(r) for r in reqs) + "\n", text=True, capture_output=True)
        lines = [ln for ln in p.stdout.splitlines() if ln.strip()]
        resp = json.loads(lines[-1]) if lines else {}
        return p, resp

    def _seed_base_entities(self):
        p = self.cli(
            "propose", "--type", "entity.created", "--subject", "stream.feed-01",
            "--kind", "process_line", "--title", "Reactor Feed Stream",
            "--data", json.dumps({"reactant_wt_pct": 48.0, "inert_wt_pct": 6.0, "inlet_temp_c": 180.0}),
            "--role", "admin", "--actor", "alice.admin", "--rationale", "seed feed stream",
            "--evidence", "note:feed",
        )
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def _seed_4_feedstock_cases(self):
        cases = [
            ("case.feed-lean", "Lean Feed", {"stream.feed-01": {"reactant_wt_pct": 37.0, "inert_wt_pct": 4.0}}),
            ("case.feed-nominal", "Nominal Feed", {"stream.feed-01": {"reactant_wt_pct": 48.0, "inert_wt_pct": 6.0}}),
            ("case.feed-rich", "Rich Feed", {"stream.feed-01": {"reactant_wt_pct": 64.0, "inert_wt_pct": 8.0}}),
            ("case.feed-high-inert", "High-Inert Feed", {"stream.feed-01": {"reactant_wt_pct": 42.0, "inert_wt_pct": 12.0}}),
        ]
        for cid, label, ov in cases:
            self.cli_json(
                "case", "define", cid, "--label", label, "--category", "feedstock",
                "--overrides", json.dumps(ov), "--role", "contributor", "--actor", "design.agent",
                "--rationale", f"define {cid}",
            )
            self.cli_json("case", "activate", cid, "--reason", "approved feedstock basis", token_key="approver")
        self.cli_json(
            "case-set", "define", "cset.feedstock", "--mode", "dynamic",
            "--categories", "feedstock", "--role", "contributor", "--actor", "design.agent",
            "--rationale", "all active feedstock cases",
        )


class TestV3MultiCaseContract(_MCBase):
    def test_4_feedstock_cases_envelope_downstream_and_scoped_staleness_cli_and_mcp(self):
        self._seed_base_entities()
        self._seed_4_feedstock_cases()

        # Bind ONE multi-case calc via CLI
        erules = {
            "heat_duty": {"op": "max", "unit": "kW"},
            "solids_load": {"op": "max", "unit": "kg/h"},
            "conversion": {"op": "min"},
        }
        self.cli_json(
            "bind-calc", "--id", "b-reactor", "-s", "baseline-v1",
            "--tool", "reactor_hmb", "--tool-version", "1.0",
            "--input", "id:stream.feed-01",
            "--case-set", "cset.feedstock",
            "--envelope-rules", json.dumps(erules),
            "--role", "admin", "--actor", "alice.admin", "--rationale", "bind multi-case reactor calc",
        )

        # Run via MCP cases_run
        _, run_resp = self.mcp("cases_run", {"binding_id": "b-reactor", "role": "contributor"})
        run_out = json.loads(run_resp["result"]["content"][0]["text"])
        self.assertTrue(run_out["ok"])
        self.assertEqual(len(run_out["executed"]), 4)
        self.assertEqual(run_out["skipped_fresh"], [])

        env = run_out["envelope"]
        self.assertTrue(env["complete"])
        self.assertEqual(env["outputs"]["heat_duty"]["governing_cases"], ["case.feed-rich"])
        self.assertEqual(env["outputs"]["heat_duty"]["value"]["v"], 420.0)
        self.assertEqual(env["outputs"]["solids_load"]["governing_cases"], ["case.feed-high-inert"])
        self.assertEqual(env["outputs"]["solids_load"]["value"]["v"], 18.0)

        # Bind downstream exchanger calc reading @envelope:heat_duty (no hard-coded 4 bindings!)
        self.cli_json(
            "bind-calc", "--id", "b-hx", "-s", "baseline-v1",
            "--tool", "hx_sizing", "--tool-version", "1.0",
            "--input", "calc:b-reactor@envelope:heat_duty",
            "--role", "admin", "--actor", "alice.admin", "--rationale", "size HX from envelope peak duty",
        )

        # Scoped staleness: edit ONLY case.feed-lean
        self.cli_json(
            "case", "override", "case.feed-lean",
            "--overrides", json.dumps({"stream.feed-01": {"reactant_wt_pct": 35.0}}),
            "--role", "contributor", "--actor", "design.agent", "--rationale", "refine lean feed",
        )
        env_check = self.cli_json("cases", "envelope", "b-reactor")
        self.assertEqual(env_check["cases"]["case.feed-lean"]["freshness"], "stale")
        self.assertEqual(env_check["cases"]["case.feed-nominal"]["freshness"], "fresh")
        self.assertEqual(env_check["cases"]["case.feed-rich"]["freshness"], "fresh")
        self.assertEqual(env_check["cases"]["case.feed-high-inert"]["freshness"], "fresh")
        self.assertEqual(env_check["envelope"]["status"], "stale")

        # Re-run: executes ONLY case.feed-lean and skips the 3 fresh cases!
        rerun = self.cli_json("cases", "run", "b-reactor", "--role", "contributor")
        self.assertEqual(rerun["executed"], ["case.feed-lean"])
        self.assertEqual(sorted(rerun["skipped_fresh"]), ["case.feed-high-inert", "case.feed-nominal", "case.feed-rich"])
        self.assertTrue(rerun["envelope"]["complete"])

        # Dynamic case_set membership: adding a 5th feedstock case marks envelope incomplete
        self.cli_json(
            "case", "define", "case.feed-extreme", "--category", "feedstock",
            "--overrides", json.dumps({"stream.feed-01": {"reactant_wt_pct": 70.0, "inert_wt_pct": 5.0}}),
            "--role", "contributor", "--rationale", "add extreme case",
        )
        self.cli_json("case", "activate", "case.feed-extreme", "--reason", "new extreme feedstock", token_key="approver")
        _, mcp_env_resp = self.mcp("calc_envelope_read", {"binding_id": "b-reactor"})
        mcp_env = json.loads(mcp_env_resp["result"]["content"][0]["text"])
        self.assertFalse(mcp_env["envelope"]["complete"])
        self.assertIn("case.feed-extreme", mcp_env["envelope"]["missing_cases"])

        # Human marks 5th case N/A -> envelope becomes complete again
        self.cli_json("case", "mark-na", "b-reactor", "case.feed-extreme", "--reason", "handled by separate train", token_key="approver")
        after_na = self.cli_json("cases", "envelope", "b-reactor")
        self.assertTrue(after_na["envelope"]["complete"])
        self.assertIn("case.feed-extreme", after_na["envelope"]["na_cases"])

    def test_unit_conversion_ties_and_incompatible_unit_rejection(self):
        self._seed_base_entities()
        # Two cases with identical heat_duty (340 kW vs 0.34 MW) -> exact tie in sorted ID order!
        self.cli_json(
            "case", "define", "case.tie-b", "--category", "feedstock",
            "--overrides", json.dumps({"stream.feed-01": {"reactant_wt_pct": 48.0, "duty_unit": "MW"}}),
            "--role", "contributor", "--rationale", "tie b in MW",
        )
        self.cli_json(
            "case", "define", "case.tie-a", "--category", "feedstock",
            "--overrides", json.dumps({"stream.feed-01": {"reactant_wt_pct": 48.0, "duty_unit": "kW"}}),
            "--role", "contributor", "--rationale", "tie a in kW",
        )
        self.cli_json("case", "activate", "case.tie-b", "--reason", "ok", token_key="approver")
        self.cli_json("case", "activate", "case.tie-a", "--reason", "ok", token_key="approver")
        self.cli_json(
            "case-set", "define", "cset.ties", "--mode", "explicit",
            "--cases", "case.tie-b,case.tie-a", "--role", "contributor",
            "--rationale", "explicit tie check",
        )
        self.cli_json(
            "bind-calc", "--id", "b-tie", "-s", "baseline-v1",
            "--tool", "reactor_hmb", "--tool-version", "1.0",
            "--input", "id:stream.feed-01", "--case-set", "cset.ties",
            "--envelope-rules", json.dumps({"heat_duty": {"op": "max", "unit": "kW"}}),
            "--role", "admin", "--rationale", "tie binding",
        )
        run = self.cli_json("cases", "run", "b-tie", "--role", "contributor")
        hd = run["envelope"]["outputs"]["heat_duty"]
        self.assertTrue(hd["tie"])
        self.assertEqual(hd["governing_cases"], ["case.tie-a", "case.tie-b"])
        self.assertAlmostEqual(hd["value"]["v"], 340.0, places=3)

        # Incompatible dimension (kg vs kW) rejected at commit gate
        self.cli_json(
            "case", "override", "case.tie-b",
            "--overrides", json.dumps({"stream.feed-01": {"duty_unit": "bad_unit"}}),
            "--role", "contributor", "--rationale", "inject bad unit",
        )
        bad = self.cli("cases", "run", "b-tie", "--role", "contributor")
        assert_rejected_result(self, bad, "INV-25.incompatible_envelope_units")

    def test_all_rejections_cli_and_mcp(self):
        self._seed_base_entities()
        self._seed_4_feedstock_cases()

        # 1. Agent cannot activate case (CLI + MCP)
        r_cli = self.cli("case", "activate", "case.feed-lean", "--reason", "agent try", token_key="agent")
        assert_rejected_result(self, r_cli, "INV-25.case_governance_requires_human")
        _, r_mcp = self.mcp("case_lifecycle", {"case_id": "case.feed-lean", "action": "activate", "reason": "agent try"}, token_key="agent")
        assert_rejected_result(self, r_mcp, "INV-25.case_governance_requires_human")

        # 2. Human contributor lacks approver authority
        r_auth = self.cli("case", "retire", "case.feed-lean", "--reason", "no authority", token_key="contributor_human")
        assert_rejected_result(self, r_auth, "INV-25.case_change_requires_authority")

        # 3. Unknown override target entity
        r_miss = self.cli(
            "case", "define", "case.bad-target", "--category", "feedstock",
            "--overrides", json.dumps({"stream.does-not-exist": {"x": 1}}),
            "--role", "contributor", "--rationale", "bad target",
        )
        assert_rejected_result(self, r_miss, "INV-25.override_target_missing")

        # 4. Explicit case_set without rationale
        r_rat = self.cli(
            "propose", "--type", "case_set.defined", "--subject", "cset.no-rat",
            "--payload", json.dumps({"mode": "explicit", "case_ids": ["case.feed-lean"], "rationale": ""}),
            "--role", "admin", "--rationale", " ",
        )
        # Note: propose requires non-empty --rationale, so test via case-set define with empty rationale
        _, r_exp = self.mcp("case_set_define", {"case_set_id": "cset.no-rat", "mode": "explicit", "cases": ["case.feed-lean"], "role": "contributor", "rationale": ""})
        assert_rejected_result(self, r_exp, "INV-25.explicit_case_set_requires_rationale")

        # 5. Retired case rejects overrides
        self.cli_json("case", "retire", "case.feed-lean", "--reason", "obsolete", token_key="approver")
        r_ret = self.cli(
            "case", "override", "case.feed-lean",
            "--overrides", json.dumps({"stream.feed-01": {"reactant_wt_pct": 30.0}}),
            "--role", "contributor", "--rationale", "edit retired",
        )
        assert_rejected_result(self, r_ret, "INV-25.case_retired")

        # 6. Ambiguous unqualified selector on multi-case binding
        self.cli_json(
            "bind-calc", "--id", "b-reactor", "-s", "baseline-v1",
            "--tool", "reactor_hmb", "--tool-version", "1.0",
            "--input", "id:stream.feed-01", "--case-set", "cset.feedstock",
            "--envelope-rules", json.dumps({"heat_duty": {"op": "max"}}),
            "--role", "admin", "--rationale", "bind mc",
        )
        r_amb = self.cli(
            "bind-calc", "--id", "b-bad-down", "-s", "baseline-v1",
            "--tool", "hx_sizing", "--tool-version", "1.0",
            "--input", "calc:b-reactor",
            "--role", "admin", "--rationale", "unqualified selector",
        )
        assert_rejected_result(self, r_amb, "INV-25.ambiguous_selector")

        # 7. Incomplete envelope acceptance rejected (register & qualify calc so INV-25.envelope_incomplete fires)
        r_sha = hashlib.sha256((self.calcs_dir / "reactor_hmb.py").read_bytes()).hexdigest()
        self.cli_json("calc-qual", "register", "calculator:reactor_hmb", "--title", "Reactor HMB", "--role", "contributor", "--actor", "design.agent")
        self.cli_json("calc-qual", "publish", "calculator:reactor_hmb", "--version", "1.0", "--code-sha256", r_sha, "--method-basis", "HMB", "--validity-envelope", json.dumps({"reactant_wt_pct": {"min": 20.0, "max": 80.0}}), "--reference-cases", json.dumps([{"name": "ref1", "inputs": {"reactant_wt_pct": 50.0}, "expected": {"heat_duty": 350.0}, "passed": True}]), "--role", "contributor", "--actor", "design.agent")
        self.cli_json("calc-qual", "submit-review", "calculator:reactor_hmb", "--version", "1.0", "--role", "contributor", "--actor", "design.agent")
        self.cli_json("calc-qual", "qualify", "calculator:reactor_hmb", "--version", "1.0", token_key="qualifier")
        self.cli_json("bind-calc", "--id", "b-reactor-q", "-s", "baseline-v1", "--tool", "reactor_hmb", "--tool-version", "1.0", "--calculator-id", "calculator:reactor_hmb", "--calculator-version", "1.0", "--code-sha256", r_sha, "--input", "id:stream.feed-01", "--case-set", "cset.feedstock", "--envelope-rules", json.dumps({"heat_duty": {"op": "max"}}), "--role", "admin", "--rationale", "qualified mc binding")
        r_env_acc = self.cli(
            "governed-reads", "accept", "b-reactor-q", "--field", "envelope",
            "--operating-case", "@envelope", "--rationale", "premature accept",
            token_key="approver",
        )
        assert_rejected_result(self, r_env_acc, "INV-25.envelope_incomplete")

    def test_propose_batch_case_events_atomic_and_rollback(self):
        self._seed_base_entities()
        batch_ok = [
            {
                "type": "case.defined", "subject": "case.b1",
                "payload": {"label": "Batch 1", "category": "feedstock", "overrides": {"stream.feed-01": {"reactant_wt_pct": 40.0}}},
                "rationale": "batch case 1", "evidence": ["note:b1"],
            },
            {
                "type": "case.override_updated", "subject": "case.b1",
                "payload": {"overrides": {"stream.feed-01": {"inert_wt_pct": 5.0}}},
                "rationale": "batch override", "evidence": ["note:b1"],
            },
            {
                "type": "case_set.defined", "subject": "cset.batch",
                "payload": {"mode": "dynamic", "query": {"categories": ["feedstock"]}},
                "rationale": "batch case set", "evidence": ["note:b1"],
            },
        ]
        bp = self.base / "cases_batch.jsonl"
        bp.write_text("".join(json.dumps(x) + "\n" for x in batch_ok), encoding="utf-8")
        res = self.cli_json("propose", "--batch", "@" + str(bp), "--role", "admin", "--tx-id", "mc-batch-1")
        self.assertTrue(res["ok"])
        self.assertEqual(res["count"], 3)

        # Rollback when middle item targets nonexistent entity
        bad_batch = [
            {"type": "case.defined", "subject": "case.b2", "payload": {"category": "feedstock"}, "rationale": "ok item", "evidence": ["note:b2"]},
            {"type": "case.override_updated", "subject": "case.b2", "payload": {"overrides": {"stream.missing": {"x": 1}}}, "rationale": "bad item", "evidence": ["note:b2"]},
        ]
        bp2 = self.base / "cases_batch_bad.jsonl"
        bp2.write_text("".join(json.dumps(x) + "\n" for x in bad_batch), encoding="utf-8")
        r_bad = self.cli("propose", "--batch", "@" + str(bp2), "--role", "admin", "--tx-id", "mc-batch-bad")
        assert_rejected_result(self, r_bad, "INV-25.override_target_missing")
        # Verify case.b2 was NOT committed
        listed = self.cli_json("case", "list")
        self.assertNotIn("case.b2", [c["id"] for c in listed["cases"]])

    def test_opt_in_migration_on_unmigrated_store(self):
        # Create a v2/non-v3 store where cases.migrated is absent
        legacy = self.base / "legacy"
        p = self.cli("init", str(legacy), "--name", "legacy-s", "--role", "admin", "--actor", "alice.admin")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.cli_json("store", "enable-experimental", "--feature", "multicase", "--rationale", "opt in", token_key="admin", root=legacy)
        r_unmig = self.cli("case", "define", "case.x", "--category", "normal", "--role", "admin", "--rationale", "too early", root=legacy)
        assert_rejected_result(self, r_unmig, "INV-25.not_migrated")
        prev = self.cli_json("cases", "migrate", root=legacy)
        self.assertTrue(prev["preview"])
        self.assertEqual(prev["plan"]["inferred_approvals"], 0)
        self.cli_json("cases", "migrate", "--apply", "--rationale", "opt into INV-25", token_key="admin", root=legacy)
        listed = self.cli_json("case", "list", root=legacy)
        self.assertTrue(listed["migrated"])
        self.assertIn("case.normal", [c["id"] for c in listed["cases"]])


class TestMultiCasePerformance(_MCBase):
    def test_multicase_4_cases_over_1000_events_under_3s(self):
        self._seed_base_entities()
        self._seed_4_feedstock_cases()

        # Seed 1000 events via two fast atomic batches (500 each)
        for batch_idx in range(2):
            items = [
                {
                    "type": "entity.created",
                    "subject": f"eq.perf-{batch_idx}-{i}",
                    "kind": "equipment",
                    "title": f"Perf Equip {batch_idx}-{i}",
                    "data": {"tag_num": i},
                    "rationale": "perf seed",
                    "evidence": ["note:perf"],
                }
                for i in range(500)
            ]
            bp = self.base / f"perf_batch_{batch_idx}.jsonl"
            bp.write_text("".join(json.dumps(x) + "\n" for x in items), encoding="utf-8")
            self.cli_json("propose", "--batch", "@" + str(bp), "--role", "admin", "--tx-id", f"perf-seed-{batch_idx}")

        erules = {"heat_duty": {"op": "max", "unit": "kW"}, "solids_load": {"op": "max", "unit": "kg/h"}}
        self.cli_json(
            "bind-calc", "--id", "b-reactor", "-s", "baseline-v1",
            "--tool", "reactor_hmb", "--tool-version", "1.0",
            "--input", "id:stream.feed-01",
            "--case-set", "cset.feedstock",
            "--envelope-rules", json.dumps(erules),
            "--role", "admin", "--rationale", "perf mc binding",
        )

        t0 = time.perf_counter()
        run = self.cli_json("cases", "run", "b-reactor", "--role", "contributor")
        dt_run = time.perf_counter() - t0
        self.assertEqual(len(run["executed"]), 4)
        self.assertTrue(run["envelope"]["complete"])
        self.assertLess(dt_run, 3.0, f"4-case run over >1000 events took {dt_run:.3f}s (budget < 3.0s)")

        t1 = time.perf_counter()
        env = self.cli_json("cases", "envelope", "b-reactor")
        dt_env = time.perf_counter() - t1
        self.assertTrue(env["envelope"]["complete"])
        self.assertLess(dt_env, 3.0, f"envelope read over >1000 events took {dt_env:.3f}s (budget < 3.0s)")
