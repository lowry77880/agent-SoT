"""Zero-dependency stdlib regression tests for house-sot (v0.12.0)."""
import hashlib
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOT = [sys.executable, os.path.join(ROOT, "sot.py")]


def run_sot(*args):
    return subprocess.run(SOT + list(args), cwd=ROOT, capture_output=True, text=True)


class TestHouseSoT(unittest.TestCase):
    def test_validate_strict_since_and_microgrid(self):
        p = run_sot("validate", "--strict", "--since", "evt-0226", "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        data = json.loads(p.stdout)
        self.assertTrue(data["ok"])
        self.assertTrue(data["hash_chain_intact"])
        self.assertEqual(data["errors"], [])
        self.assertEqual(data["warnings"], [])

        pm = run_sot("--root", os.path.join(ROOT, "fixtures", "microgrid"), "validate", "--strict")
        self.assertEqual(pm.returncode, 0, pm.stderr)

    def test_check_stale_active_clean(self):
        p = run_sot("check-stale", "--active-only")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("0 flagged", p.stdout)

    def test_scoped_view_json_compact(self):
        for vid in ("view.agent_brief", "view.mep_schedule", "view.structural_schedule", "view.wall_assembly_spec"):
            c = run_sot("view", vid, "--format", "json", "--no-write")
            f = run_sot("view", vid, "--format", "json", "--full", "--no-write")
            self.assertEqual(c.returncode, 0, c.stderr)
            self.assertEqual(f.returncode, 0, f.stderr)
            self.assertLess(len(c.stdout), len(f.stdout) * 0.25, f"{vid} compact JSON should be <25% of full")
            parsed = json.loads(c.stdout)
            self.assertEqual(parsed["view"], vid)
            self.assertNotIn("snapshot", parsed)

    def test_query_where_and_dotted_fields(self):
        p = run_sot(
            "query", "--kind", "binding", "-s", "default",
            "--where", "engine=wind-lateral",
            "--where", "result.summary.lateral_pass=true",
            "--fields", "id,engine,result.summary.max_bracing_dcr,result.summary.lateral_pass",
            "--json",
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        data = json.loads(p.stdout)
        self.assertEqual(data["count"], 1)
        item = data["items"][0]
        self.assertEqual(item["engine"], "wind-lateral")
        self.assertTrue(item["result.summary.lateral_pass"])
        self.assertLess(item["result.summary.max_bracing_dcr"], 1.0)

    def test_simulate_fail_closed_zero_dead_events(self):
        log_path = os.path.join(ROOT, "events", "events.jsonl")
        with open(log_path, "rb") as _f:
            h0 = hashlib.sha256(_f.read()).hexdigest()
        cur = json.loads(run_sot(
            "query", "--kind", "entity", "-s", "default",
            "--where", "id=structure.framing", "--fields", "data", "--json"
        ).stdout)["items"][0]["data"]
        cur["exposure_category"] = "C"
        cur["lateral_bracing"]["braced_wall_lines"][2]["provided_braced_ft"] = 3.5
        patch = {
            "role": "structural_engineer",
            "rationale": "Regression test: fail-closed Exposure C bracing check",
            "evidence": [{"kind": "code_citation", "ref": "2021 IRC R602.10"}],
            "revisions": [{"subject": "structure.framing", "data": cur}],
            "new_input_set": {"id": "sim-test-fail", "kind": "scenario", "extends": "default", "inherit_bindings": True},
        }
        p = run_sot("simulate", "--patch", json.dumps(patch), "--commit")
        self.assertEqual(p.returncode, 2)
        res = json.loads(p.stdout)
        self.assertFalse(res["ok"])
        self.assertFalse(res["committed"])
        self.assertTrue(any(f["field"] == "bracing_pass" for f in res["calc_failures"]))
        with open(log_path, "rb") as _f:
            h1 = hashlib.sha256(_f.read()).hexdigest()
        self.assertEqual(h0, h1, "failed simulate --commit must not modify events.jsonl")

    def test_simulate_dry_run_issues_staging(self):
        patch = {
            "role": "inspector",
            "rationale": "Dry-run test: verify issue.raised stages cleanly with schema check",
            "evidence": [{"kind": "note", "ref": "unittest"}],
            "issues": [{
                "id": "issue.unittest_dry_run",
                "action": "open",
                "summary": "Verify dry-run issue staging",
                "affects": ["structure.framing"],
                "severity": "info",
            }],
        }
        p = run_sot("simulate", "--patch", json.dumps(patch))
        self.assertEqual(p.returncode, 0, p.stderr + p.stdout)
        res = json.loads(p.stdout)
        self.assertTrue(res["ok"])
        self.assertFalse(res["committed"])
        self.assertEqual(res["schema_errors"], [])
        self.assertEqual(res["staged_issues"], [{"id": "issue.unittest_dry_run", "action": "open"}])


if __name__ == "__main__":
    unittest.main()
