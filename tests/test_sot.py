"""Zero-dependency stdlib regression tests for house-sot (v0.13.0)."""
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


    def test_simulate_rfc7396_deep_merge_and_inherited_pending(self):
        patch = {
            "role": "energy_modeler",
            "rationale": "Regression test: RFC 7396 nested merge + auto-run inherited pending bindings",
            "evidence": [{"kind": "assumption", "ref": "unittest:rfc7396"}],
            "revisions": [{
                "subject": "assembly.wall.ext.cz2a",
                "data": {"thermal_params": {"ci_r": 10}},
            }],
            "new_input_set": {
                "id": "sim-test-rfc7396",
                "kind": "scenario",
                "extends": "default",
                "inherit_bindings": True,
            },
        }
        p = run_sot("simulate", "--patch", json.dumps(patch))
        self.assertEqual(p.returncode, 0, p.stderr + p.stdout)
        res = json.loads(p.stdout)
        self.assertTrue(res["ok"])
        self.assertFalse(res["committed"])
        self.assertEqual(res["schema_errors"], [])
        self.assertEqual(res["validation_warnings"], [])
        self.assertEqual(len(res["inherited_bindings"]), 9)
        self.assertEqual(len(res["calc_diffs"]), 9)
        ua_diff = res["calc_diffs"]["calc.envelope_ua.sim_test_rfc7396"]
        self.assertTrue(ua_diff["passed"])
        self.assertLess(
            ua_diff["changed"]["total_envelope_ua_btu_hr_f"]["after"],
            ua_diff["changed"]["total_envelope_ua_btu_hr_f"]["before"],
        )

    def test_compare_calcs_and_fields_scoping(self):
        p1 = run_sot(
            "compare", "permit-basis-v9", "high-r-envelope-v9",
            "--calcs", "envelope-ua",
            "--fields", "total_envelope_ua_btu_hr_f",
            "--format", "json",
        )
        self.assertEqual(p1.returncode, 0, p1.stderr)
        d1 = json.loads(p1.stdout)
        self.assertNotIn("entity_deltas", d1)
        self.assertNotIn("requirement_deltas", d1)
        self.assertEqual(len(d1["calculation_deltas"]), 1)
        self.assertEqual(d1["calculation_deltas"][0]["engine"], "envelope-ua")
        self.assertEqual([m["metric"] for m in d1["calculation_deltas"][0]["metrics"]], ["total_envelope_ua_btu_hr_f"])

        p2 = run_sot(
            "compare", "permit-basis-v9", "builder-value-opt-v9",
            "--fields", "total_envelope_ua_btu_hr_f",
            "--format", "json",
        )
        self.assertEqual(p2.returncode, 0, p2.stderr)
        d2 = json.loads(p2.stdout)
        self.assertNotIn("entity_deltas", d2)
        self.assertNotIn("requirement_deltas", d2)
        self.assertEqual([c["engine"] for c in d2["calculation_deltas"]], ["envelope-ua"])

    def test_discover_json_compact_and_role_scoped(self):
        p_def = run_sot("discover", "--json")
        self.assertEqual(p_def.returncode, 0, p_def.stderr)
        self.assertLess(len(p_def.stdout), 10000, "compact discover --json should be <10 KB")
        d_def = json.loads(p_def.stdout)
        self.assertIn("other_set_bindings_counts", d_def)
        self.assertTrue(all(b["input_set"] == d_def["default_input_set"] for b in d_def["bindings"]))
        self.assertIn("permissions_by_role", d_def)

        p_role = run_sot("discover", "--role", "inspector", "--json")
        self.assertEqual(p_role.returncode, 0, p_role.stderr)
        d_role = json.loads(p_role.stdout)
        self.assertEqual(d_role["acting_role"], "inspector")
        self.assertNotIn("permissions_by_role", d_role)
        self.assertLess(len(p_role.stdout), len(p_def.stdout))

    def test_microgrid_view_agent_brief(self):
        p = run_sot("--root", os.path.join(ROOT, "fixtures", "microgrid"), "view", "view.agent_brief", "--no-write")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("baseline-v1", p.stdout)
        self.assertIn("battery-autonomy", p.stdout)


if __name__ == "__main__":
    unittest.main()
