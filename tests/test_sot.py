"""Zero-dependency stdlib regression tests for house-sot (v0.13.0)."""
import hashlib
import json
import re
import os
from pathlib import Path
import shutil
import tempfile
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOUSE_ROOT = ROOT if os.path.isfile(os.path.join(ROOT, "manifest.json")) else os.path.join(ROOT, "fixtures", "brenham-house")
SOT = [sys.executable, os.path.join(ROOT, "sot.py")]


try:  # noqa: E402
    from tests.rejection_helpers import assertRejected, assert_rejected_result, assert_legitimate_write
except ModuleNotFoundError as _test_import_error:
    if _test_import_error.name not in ('tests', 'tests.rejection_helpers'):
        raise
    from rejection_helpers import assertRejected, assert_rejected_result, assert_legitimate_write  # noqa: E402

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
        log_path = os.path.join(HOUSE_ROOT, "events", "events.jsonl")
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
        assert_rejected_result(self, p, "GATE.calculation_failed", expected_exit=2)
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
                "overrides": {
                    "assembly.wall.ext.cz2a": {
                        "layers_outside_to_inside[2].property": "R-10 nominal",
                    }
                },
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


    def test_parallel_dag_recompute_deterministic(self):
        p_par = run_sot(
            "recompute", "--input-set", "default", "--force", "--dry-run",
            "--role", "system", "--rationale", "test parallel dag",
        )
        self.assertEqual(p_par.returncode, 0, p_par.stderr)
        p_seq = run_sot(
            "recompute", "--input-set", "default", "--force", "--dry-run", "--jobs", "1",
            "--role", "system", "--rationale", "test sequential dag",
        )
        self.assertEqual(p_seq.returncode, 0, p_seq.stderr)
        d_par, d_seq = json.loads(p_par.stdout), json.loads(p_seq.stdout)
        self.assertEqual(len(d_par["actions"]), 9)
        self.assertEqual(
            [(a["binding"], a["event_id"], a["engine"]) for a in d_par["actions"]],
            [(a["binding"], a["event_id"], a["engine"]) for a in d_seq["actions"]],
        )

    def test_optimistic_concurrency_expected_head(self):
        disc = json.loads(run_sot("discover", "--json").stdout)
        head_hash = disc["log_head"]
        head_prefix = head_hash[:12]

        # Mismatched head fails with exit 3 and structured head_conflict JSON
        bad_prop = run_sot(
            "propose", "--type", "decision.recorded", "--subject", "decision.cas_test",
            "--role", "architect", "--status", "Preliminary", "--title", "CAS test", "--rationale", "cas mismatch test",
            "--data", json.dumps({"title": "CAS test", "data": {"decision": "test"}}),
            "--expected-head", "00000000deadbeef", "--dry-run",
        )
        assert_rejected_result(self, bad_prop, "GATE.head_conflict", expected_exit=3)
        err = json.loads(bad_prop.stderr)
        self.assertEqual(err["error"], "head_conflict")
        self.assertEqual(err["actual_head"], head_hash)

        # Matching prefix succeeds in dry-run
        ok_prop = run_sot(
            "propose", "--type", "decision.recorded", "--subject", "decision.cas_test",
            "--role", "architect", "--status", "Preliminary", "--title", "CAS test", "--rationale", "cas match test",
            "--data", json.dumps({"title": "CAS test", "data": {"decision": "test"}}),
            "--expected-head", head_prefix, "--dry-run",
        )
        self.assertEqual(ok_prop.returncode, 0, ok_prop.stderr)

        # simulate also enforces --expected-head
        bad_sim = run_sot(
            "simulate", "--patch", json.dumps({"role": "architect", "rationale": "cas sim test"}),
            "--expected-head", "ffffffff00000000",
        )
        assert_rejected_result(self, bad_sim, "GATE.head_conflict", expected_exit=3)
        self.assertEqual(json.loads(bad_sim.stderr)["error"], "head_conflict")
        # Commit the same legitimate proposal to a disposable copy of this store.
        with tempfile.TemporaryDirectory() as control_td:
            control_store = os.path.join(control_td, "store")
            shutil.copytree(HOUSE_ROOT, control_store)
            control = run_sot(
                "--root", control_store, "propose", "--type", "decision.recorded", "--subject", "decision.cas_test",
                "--role", "architect", "--status", "Preliminary", "--title", "CAS test", "--rationale", "cas match test",
                "--data", json.dumps({"title": "CAS test", "data": {"decision": "test"}}),
                "--expected-head", head_prefix,
            )
            self.assertEqual(control.returncode, 0, control.stderr)

    def test_native_stdio_mcp_server(self):
        req_lines = [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "ping"}),
            json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/list"}),
            json.dumps({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                        "params": {"name": "discover", "arguments": {"role": "inspector", "json": True}}}),
            json.dumps({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                        "params": {"name": "query", "arguments": {
                            "kind": "binding", "input_set": "default",
                            "where": ["result.summary.bracing_pass=true"],
                            "fields": ["id", "status"],
                        }}}),
            json.dumps({"jsonrpc": "2.0", "id": 6, "method": "tools/call",
                        "params": {"name": "no_such_tool", "arguments": {}}}),
        ]
        p = subprocess.run(
            [sys.executable, os.path.join(ROOT, "sot.py"), "mcp"],
            cwd=ROOT, input="\n".join(req_lines) + "\n",
            capture_output=True, text=True,
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        resps = [json.loads(line) for line in p.stdout.strip().splitlines()]
        self.assertEqual([r["id"] for r in resps], [1, 2, 3, 4, 5, 6])
        self.assertEqual(resps[0]["result"]["serverInfo"]["name"], "house-sot")
        self.assertEqual(resps[1]["result"], {})
        tools = resps[2]["result"]["tools"]
        self.assertGreaterEqual(len(tools), 13)
        self.assertIn("simulate", {t["name"] for t in tools})
        disc_call = resps[3]["result"]
        self.assertFalse(disc_call["isError"])
        disc_payload = json.loads(disc_call["content"][0]["text"])
        self.assertEqual(disc_payload["acting_role"], "inspector")
        q_call = resps[4]["result"]
        self.assertFalse(q_call["isError"])
        q_payload = json.loads(q_call["content"][0]["text"])
        self.assertEqual(q_payload["count"], 1)
        self.assertEqual(resps[5]["error"]["code"], -32602)


    def test_domain_plugin_boundary(self):
        import sot
        # 1. Core sot_pkg/views.py must contain zero house-specific renderer functions
        with open(os.path.join(ROOT, "sot_pkg", "views.py"), encoding="utf-8") as f:
            views_code = f.read()
        for house_fn in ("def render_wall_assembly_spec", "def render_structural_schedule", "def render_mep_schedule"):
            self.assertNotIn(house_fn, views_code)

        # 2. Microgrid fixture has no plugins -> only BUILTIN_RENDERERS
        self.assertEqual(
            sot.available_renderers(os.path.join(ROOT, "fixtures", "microgrid")),
            list(sot.BUILTIN_RENDERERS),
        )

        # 3. House store declares domain_plugins/house_renderers.py -> 6 builtin + 3 plugin renderers
        house_r = sot.available_renderers(HOUSE_ROOT)
        self.assertEqual(len(house_r), len(sot.BUILTIN_RENDERERS) + 3)
        for rname in ("wall_assembly_spec", "structural_schedule", "mep_schedule"):
            self.assertIn(rname, house_r)
            p_md = run_sot("view", f"view.{rname}", "--no-write")
            self.assertEqual(p_md.returncode, 0, p_md.stderr)
            p_js = run_sot("view", f"view.{rname}", "--format", "json", "--no-write")
            self.assertEqual(p_js.returncode, 0, p_js.stderr)
            self.assertEqual(json.loads(p_js.stdout)["renderer"], rname)

        # 4. Custom third-party domain plugin plugs into a temp store with zero edits to sot_pkg/
        with tempfile.TemporaryDirectory() as td:
            dst = os.path.join(td, "micro")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), dst)
            os.makedirs(os.path.join(dst, "plugins"), exist_ok=True)
            with open(os.path.join(dst, "plugins", "battery_card.py"), "w", encoding="utf-8") as f:
                f.write(
                    "def _md(st, snap, vs):\n"
                    "    return ['# Battery Card', 'entities=' + str(len(snap['entities']))]\n"
                    "def _js(st, snap, vs, base):\n"
                    "    base['custom_entities'] = sorted(snap['entities'].keys())\n"
                    "    return base\n"
                    "RENDERERS = {'battery_card': {'markdown': _md, 'json': _js}}\n"
                )
            mpath = os.path.join(dst, "manifest.json")
            with open(mpath, encoding="utf-8") as f:
                m = json.load(f)
            m["plugins"] = ["plugins/battery_card.py"]
            with open(mpath, "w", encoding="utf-8") as f:
                json.dump(m, f, indent=2)
            # Define a view using the custom plugin renderer and verify render + validate --strict
            p_def = run_sot(
                "--root", dst, "propose", "--type", "view.defined", "--subject", "view.battery_card",
                "--role", "architect", "--status", "Preliminary", "--input-set", "default", "--rationale", "test custom domain plugin",
                "--data", json.dumps({"renderer": "battery_card", "input_set": "default", "format": "markdown"}),
                "--evidence", "note:plugin-test",
            )
            self.assertEqual(p_def.returncode, 0, p_def.stderr)
            p_md = run_sot("--root", dst, "view", "view.battery_card", "--no-write")
            self.assertEqual(p_md.returncode, 0, p_md.stderr)
            self.assertIn("# Battery Card", p_md.stdout)
            p_js = run_sot("--root", dst, "view", "view.battery_card", "--format", "json", "--no-write")
            self.assertEqual(p_js.returncode, 0, p_js.stderr)
            self.assertIn("system.microgrid", json.loads(p_js.stdout)["custom_entities"])
            p_val = run_sot("--root", dst, "validate", "--strict")
            self.assertEqual(p_val.returncode, 0, p_val.stderr)

    def test_file_locked_concurrent_append(self):
        from concurrent.futures import ThreadPoolExecutor

        with tempfile.TemporaryDirectory() as td:
            dst = os.path.join(td, "micro")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), dst)
            disc = json.loads(run_sot("--root", dst, "discover", "--json").stdout)
            head_hash = disc["log_head"]
            orig_events = disc["counts"]["events"]

            def _worker(i):
                return run_sot(
                    "--root", dst, "propose", "--type", "issue.raised", "--subject", f"issue.race_{i}",
                    "--role", "inspector", "--status", "Preliminary", "--rationale", f"concurrent write {i}",
                    "--data", json.dumps({"severity": "warning", "affects": ["system.microgrid"], "summary": f"race {i}"}),
                    "--evidence", "note:concurrency-test",
                    "--expected-head", head_hash,
                )

            with ThreadPoolExecutor(max_workers=4) as ex:
                results = list(ex.map(_worker, range(4)))
            rcs = [r.returncode for r in results]
            self.assertEqual(rcs.count(0), 1, f"expected exactly 1 winner, got rcs={rcs}")
            self.assertEqual(rcs.count(3), 3, f"expected 3 head conflicts, got rcs={rcs}")
            for r in results:
                if r.returncode == 3:
                    self.assertEqual(json.loads(r.stderr)["error"], "head_conflict")
            p_val = run_sot("--root", dst, "validate", "--strict")
            self.assertEqual(p_val.returncode, 0, p_val.stderr)
            disc2 = json.loads(run_sot("--root", dst, "discover", "--json").stdout)
            self.assertEqual(disc2["counts"]["events"], orig_events + 1)

    def test_mcp_resources_and_state_cache(self):
        import sot

        # 1. MCP resources/list and resources/read over stdio
        req_lines = [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "resources/list"}),
            json.dumps({"jsonrpc": "2.0", "id": 3, "method": "resources/read", "params": {"uri": "sot://manifest"}}),
            json.dumps({"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": "sot://index"}}),
            json.dumps({"jsonrpc": "2.0", "id": 5, "method": "resources/read", "params": {"uri": "sot://views/view.agent_brief"}}),
            json.dumps({"jsonrpc": "2.0", "id": 6, "method": "resources/read", "params": {"uri": "sot://views/view.mep_schedule?format=json"}}),
            json.dumps({"jsonrpc": "2.0", "id": 7, "method": "resources/read", "params": {"uri": "sot://unknown/foo"}}),
        ]
        p = subprocess.run(
            [sys.executable, os.path.join(ROOT, "sot.py"), "mcp"],
            cwd=ROOT, input="\n".join(req_lines) + "\n",
            capture_output=True, text=True,
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        resps = [json.loads(line) for line in p.stdout.strip().splitlines()]
        self.assertIn("resources", resps[0]["result"]["capabilities"])
        uris = {r["uri"] for r in resps[1]["result"]["resources"]}
        self.assertIn("sot://manifest", uris)
        self.assertIn("sot://index", uris)
        self.assertIn("sot://views/view.agent_brief", uris)
        self.assertEqual(json.loads(resps[2]["result"]["contents"][0]["text"])["name"], "house-sot")
        self.assertIn("log_head", json.loads(resps[3]["result"]["contents"][0]["text"]))
        self.assertIn("# Agent brief", resps[4]["result"]["contents"][0]["text"])
        self.assertEqual(json.loads(resps[5]["result"]["contents"][0]["text"])["renderer"], "mep_schedule")
        self.assertEqual(resps[6]["error"]["code"], -32602)

        # 2. In-process read-through state cache hits & invalidates on write
        orig_root = sot.ROOT
        try:
            with tempfile.TemporaryDirectory() as td:
                dst = os.path.join(td, "micro")
                shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), dst)
                sot.set_root(dst)
                before = sot.state_cache_stats()
                sot.handle_mcp_message({"jsonrpc": "2.0", "id": 10, "method": "resources/list"})
                after1 = sot.state_cache_stats()
                sot.handle_mcp_message({"jsonrpc": "2.0", "id": 11, "method": "resources/read",
                                        "params": {"uri": "sot://views/view.agent_brief"}})
                sot.handle_mcp_message({"jsonrpc": "2.0", "id": 12, "method": "tools/call",
                                        "params": {"name": "discover", "arguments": {"json": True}}})
                after2 = sot.state_cache_stats()
                self.assertEqual(after1["misses"], before["misses"] + 1)
                self.assertEqual(after2["misses"], after1["misses"])
                self.assertGreaterEqual(after2["hits"], after1["hits"] + 2)
                # Mutate via MCP tool -> cache must invalidate and reflect new event
                sot.handle_mcp_message({
                    "jsonrpc": "2.0", "id": 13, "method": "tools/call",
                    "params": {"name": "propose", "arguments": {
                        "type": "issue.raised", "subject": "issue.cache_inval",
                        "role": "inspector", "status": "Preliminary", "rationale": "cache invalidation check",
                        "data": {"severity": "info", "affects": ["system.microgrid"], "summary": "cache test"},
                    }},
                })
                r_disc = sot.handle_mcp_message({"jsonrpc": "2.0", "id": 14, "method": "tools/call",
                                                 "params": {"name": "discover", "arguments": {"json": True}}})
                after3 = sot.state_cache_stats()
                self.assertEqual(after3["misses"], after2["misses"])
                self.assertEqual(after3["incremental_hits"], after2["incremental_hits"] + 1)
                self.assertEqual(json.loads(r_disc["result"]["content"][0]["text"])["counts"]["events"], 8)
        finally:
            sot.set_root(orig_root)

    def test_incremental_tail_replay_and_snapshot_checkpoints(self):
        import sot
        orig_root = sot.ROOT
        try:
            with tempfile.TemporaryDirectory() as td:
                dst = os.path.join(td, "mg")
                shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), dst)
                sot.set_root(dst)

                # 1. Cold load -> full miss, then warm read -> exact hit
                s0 = sot.state_cache_stats()
                st1 = sot.cached_state()
                s1 = sot.state_cache_stats()
                self.assertEqual(len(st1["events"]), 7)
                self.assertEqual(s1["misses"], s0["misses"] + 1)
                st2 = sot.cached_state()
                s2 = sot.state_cache_stats()
                self.assertEqual(s2["hits"], s1["hits"] + 1)
                self.assertIs(st1, st2)

                # 2. Write derived snapshot via CLI
                p_sn = run_sot("--root", dst, "snapshot", "--json")
                self.assertEqual(p_sn.returncode, 0, p_sn.stderr)
                sn_info = json.loads(p_sn.stdout)
                self.assertEqual(sn_info["event_count"], 7)
                self.assertTrue(os.path.isfile(sn_info["path"]))

                # 3. Clear in-memory cache -> next cached_state() loads slim v2 snapshot (omitting events[])
                self.assertTrue(sn_info.get("slim"))
                self.assertEqual(sn_info.get("snapshot_version"), 3)
                sot.invalidate_state_cache()
                b_snap = sot.state_cache_stats()
                st3 = sot.cached_state()
                a_snap = sot.state_cache_stats()
                self.assertIsNone(st3["events"])
                self.assertEqual(st3["event_count"], 7)
                self.assertEqual(sot.state_head(st3)[3], 7)
                self.assertEqual(a_snap["snapshot_hits"], b_snap["snapshot_hits"] + 1)
                self.assertEqual(a_snap["misses"], b_snap["misses"])

                # 4. Append event directly (without refreshing snapshot) -> slim snapshot + tail-replay
                sot.invalidate_state_cache()
                evs = sot.load_events()
                new_ev = sot.seal({
                    "type": "issue.raised", "subject": "issue.snap_tail", "role": "inspector",
                    "actor": "inspector.agent", "status": "Preliminary", "rationale": "tail check",
                    "payload": {"severity": "info", "affects": ["system.microgrid"], "summary": "tail"},
                }, evs[-1])
                with open(sot.LOG, "a", encoding="utf-8") as f:
                    f.write(json.dumps(new_ev) + "\n")
                b_tail = sot.state_cache_stats()
                st4 = sot.cached_state()
                a_tail = sot.state_cache_stats()
                self.assertIsNone(st4["events"])
                self.assertEqual(st4["event_count"], 8)
                self.assertEqual(len(sot.ensure_events(st4)), 8)
                self.assertEqual(a_tail["snapshot_hits"], b_tail["snapshot_hits"] + 1)
                self.assertEqual(a_tail["incremental_hits"], b_tail["incremental_hits"] + 1)
                self.assertEqual(a_tail["misses"], b_tail["misses"])

                # 5. Clear snapshot via CLI
                p_cl = run_sot("--root", dst, "snapshot", "--clear")
                self.assertEqual(p_cl.returncode, 0, p_cl.stderr)
                self.assertEqual(json.loads(p_cl.stdout)["action"], "cleared")
                self.assertFalse(os.path.isfile(sn_info["path"]))
        finally:
            sot.set_root(orig_root)

    def test_mcp_resource_templates_and_typed_uri_reads(self):
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "resources/templates/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "resources/read",
             "params": {"uri": "sot://entities/assembly.wall.ext.cz2a?input_set=default&field=data.thermal_params.ci_r"}},
            {"jsonrpc": "2.0", "id": 4, "method": "resources/read",
             "params": {"uri": "sot://bindings/calc.envelope_ua.permit_basis_v9"}},
            {"jsonrpc": "2.0", "id": 5, "method": "resources/read",
             "params": {"uri": "sot://requirements/requirement.ext_wall.thermal_vapor_air?input_set=default"}},
            {"jsonrpc": "2.0", "id": 6, "method": "resources/read",
             "params": {"uri": "sot://input-sets/default"}},
        ]
        p = subprocess.run(
            SOT + ["mcp"],
            cwd=ROOT,
            input="\n".join(json.dumps(r) for r in reqs) + "\n",
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        resps = {r["id"]: r for r in (json.loads(line) for line in p.stdout.strip().splitlines())}
        tpls = {t["uriTemplate"] for t in resps[2]["result"]["resourceTemplates"]}
        self.assertTrue({
            "sot://entities/{id}", "sot://bindings/{id}",
            "sot://requirements/{id}", "sot://input-sets/{id}", "sot://views/{id}",
        }.issubset(tpls))

        ent_field = json.loads(resps[3]["result"]["contents"][0]["text"])
        self.assertEqual(ent_field["id"], "assembly.wall.ext.cz2a")
        self.assertEqual(ent_field["field"], "data.thermal_params.ci_r")
        self.assertIsNotNone(ent_field["value"])

        bind_doc = json.loads(resps[4]["result"]["contents"][0]["text"])
        self.assertEqual(bind_doc["binding"]["id"], "calc.envelope_ua.permit_basis_v9")
        self.assertEqual(bind_doc["state"]["freshness"], "fresh")

        req_doc = json.loads(resps[5]["result"]["contents"][0]["text"])
        self.assertEqual(req_doc["id"], "requirement.ext_wall.thermal_vapor_air")
        self.assertIn("effective", req_doc)

        iset_doc = json.loads(resps[6]["result"]["contents"][0]["text"])
        self.assertEqual(iset_doc["input_set"]["id"], "permit-basis-v9")
        self.assertGreater(iset_doc["entity_count"], 5)

    def test_plugin_entity_kinds_validators_and_custom_calcs_dir(self):
        with tempfile.TemporaryDirectory() as td:
            dst = os.path.join(td, "mg")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), dst)
            # Move calcs/ -> custom_calcs/ and declare in manifest.json
            shutil.move(os.path.join(dst, "calcs"), os.path.join(dst, "custom_calcs"))
            # Add a plugin declaring custom entity kind + domain validator
            os.makedirs(os.path.join(dst, "plugins"), exist_ok=True)
            with open(os.path.join(dst, "plugins", "mg_domain.py"), "w", encoding="utf-8") as pf:
                pf.write(
                    "ENTITY_KINDS = ['battery_bank']\n"
                    "def check_battery_kwh(st):\n"
                    "    out = []\n"
                    "    for eid, e in st['entities'].items():\n"
                    "        if e['kind'] == 'battery_bank':\n"
                    "            if (e['data'].get('capacity_kwh') or 0) <= 0:\n"
                    "                out.append(('error', f'{eid}: capacity_kwh must be > 0'))\n"
                    "    return out\n"
                    "VALIDATORS = [check_battery_kwh]\n"
                )
            mpath = os.path.join(dst, "manifest.json")
            with open(mpath, encoding="utf-8") as mf:
                mdoc = json.load(mf)
            mdoc["calcs_dir"] = "custom_calcs"
            mdoc["plugins"] = ["plugins/mg_domain.py"]
            with open(mpath, "w", encoding="utf-8") as mf:
                json.dump(mdoc, mf, indent=2)

            # 1. Unknown entity kind is rejected fail-closed
            p_bad_kind = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "bogus.one",
                "--kind", "bogus_kind", "--role", "architect",
                "--status", "Preliminary", "--rationale", "bad kind",
                "--data", json.dumps({"title": "Bad", "data": {}}),
            )
            assert_rejected_result(self, p_bad_kind, "FR-22.authority_table_denied")

            # 2. Plugin entity kind with invalid data rejected by plugin validator
            p_bad_val = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "battery.main",
                "--kind", "battery_bank", "--role", "architect",
                "--status", "Preliminary", "--rationale", "invalid kwh",
                "--data", json.dumps({"title": "Main Battery", "data": {"capacity_kwh": -5}}),
            )
            assert_rejected_result(self, p_bad_val, "GATE.plugin_capacity_nonpositive")
            self.assertIn("capacity_kwh must be > 0", p_bad_val.stderr + p_bad_val.stdout)

            # 3. Valid plugin entity kind succeeds and validates strictly
            p_ok = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "battery.main",
                "--kind", "battery_bank", "--role", "architect",
                "--status", "Preliminary", "--rationale", "valid battery",
                "--evidence", "assumption:test:battery",
                "--data", json.dumps({"title": "Main Battery", "data": {"capacity_kwh": 120}}),
            )
            self.assertEqual(p_ok.returncode, 0, p_ok.stderr)

            # 4. bind-calc auto-resolves script under custom_calcs/ and recompute executes it
            p_bind = run_sot(
                "--root", dst, "bind-calc", "--id", "calc.mg.custom",
                "--input-set", "baseline-v1", "--tool", "battery_autonomy", "--tool-version", "0.1.0",
                "--purpose", "custom calcs_dir test", "--role", "energy_modeler",
                "--status", "Preliminary", "--rationale", "test custom calcs_dir",
                "--evidence", "script:custom_calcs/battery_autonomy.py",
                "--input", "system.microgrid",
            )
            self.assertEqual(p_bind.returncode, 0, p_bind.stderr)
            p_rec = run_sot(
                "--root", dst, "recompute", "-s", "baseline-v1", "--binding", "calc.mg.custom",
                "--role", "energy_modeler", "--rationale", "run in custom_calcs", "--force", "--dry-run",
            )
            self.assertEqual(p_rec.returncode, 0, p_rec.stderr)
            self.assertEqual(json.loads(p_rec.stdout)["actions"][0]["action"], "dry_run")

            p_val = run_sot("--root", dst, "validate", "--strict")
            self.assertEqual(p_val.returncode, 0, p_val.stderr + p_val.stdout)

    def test_mcp_resource_subscriptions_and_notifications(self):
        with tempfile.TemporaryDirectory() as td:
            dst = os.path.join(td, "mg")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), dst)
            reqs = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "id": 2, "method": "resources/subscribe", "params": {"uri": "sot://index"}},
                {"jsonrpc": "2.0", "id": 3, "method": "resources/subscribe", "params": {"uri": "sot://views/view.agent_brief"}},
                {"jsonrpc": "2.0", "id": 4, "method": "resources/subscribe", "params": {"uri": "sot://entities/site.remote_outpost"}},
                {"jsonrpc": "2.0", "id": 5, "method": "resources/subscribe", "params": {"uri": "sot://entities/system.microgrid"}},
                # Read-only call emits no notifications
                {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "discover", "arguments": {"json": True}}},
                # Mutating propose on site.remote_outpost triggers notifications for index, views, and site.remote_outpost only
                {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {
                    "name": "propose",
                    "arguments": {
                        "type": "entity.revised",
                        "subject": "site.remote_outpost",
                        "role": "energy_modeler",
                        "status": "Preliminary",
                        "rationale": "Update peak sun hours in MCP subscription test",
                        "evidence": ["assumption:mcp:sub_test"],
                        "data": {"winter_peak_sun_hours": 4.8},
                    },
                }},
                # Unsubscribe from sot://index and sot://views/view.agent_brief
                {"jsonrpc": "2.0", "id": 8, "method": "resources/unsubscribe", "params": {"uri": "sot://index"}},
                {"jsonrpc": "2.0", "id": 9, "method": "resources/unsubscribe", "params": {"uri": "sot://views/view.agent_brief"}},
                # Second mutation should only notify site.remote_outpost
                {"jsonrpc": "2.0", "id": 10, "method": "tools/call", "params": {
                    "name": "propose",
                    "arguments": {
                        "type": "entity.revised",
                        "subject": "site.remote_outpost",
                        "role": "energy_modeler",
                        "status": "Preliminary",
                        "rationale": "Second update after unsubscribe",
                        "evidence": ["assumption:mcp:sub_test2"],
                        "data": {"winter_peak_sun_hours": 4.9},
                    },
                }},
            ]
            p = subprocess.run(
                SOT + ["--root", dst, "mcp"],
                input="\n".join(json.dumps(r) for r in reqs) + "\n",
                capture_output=True, text=True, cwd=ROOT,
            )
            self.assertEqual(p.returncode, 0, p.stderr)
            msgs = [json.loads(line) for line in p.stdout.strip().splitlines()]
            # Verify initialize advertises resources.subscribe
            init_msg = next(m for m in msgs if m.get("id") == 1)
            self.assertTrue(init_msg["result"]["capabilities"]["resources"]["subscribe"])
            # Split responses vs notifications around id 7 and id 10
            idx7 = next(i for i, m in enumerate(msgs) if m.get("id") == 7)
            idx8 = next(i for i, m in enumerate(msgs) if m.get("id") == 8)
            idx10 = next(i for i, m in enumerate(msgs) if m.get("id") == 10)
            notifs_after_7 = [m["params"]["uri"] for m in msgs[idx7 + 1:idx8] if m.get("method") == "notifications/resources/updated"]
            self.assertEqual(notifs_after_7, [
                "sot://entities/site.remote_outpost",
                "sot://index",
                "sot://views/view.agent_brief",
            ])
            # No notifications before id 7 (read-only discover)
            self.assertFalse(any(m.get("method") == "notifications/resources/updated" for m in msgs[:idx7]))
            # After unsubscribe, only site.remote_outpost is notified
            notifs_after_10 = [m["params"]["uri"] for m in msgs[idx10 + 1:] if m.get("method") == "notifications/resources/updated"]
            self.assertEqual(notifs_after_10, ["sot://entities/site.remote_outpost"])

    def test_init_scaffolder_creates_valid_zero_domain_store(self):
        with tempfile.TemporaryDirectory() as td:
            target = os.path.join(td, "drone-sot")
            p_init = run_sot(
                "init", target,
                "--title", "Autonomous Quadrotor SoT",
                "--domain", "robotics",
                "--calcs-dir", "models",
                "--json",
            )
            self.assertEqual(p_init.returncode, 0, p_init.stderr)
            info = json.loads(p_init.stdout)
            self.assertEqual(info["name"], "drone-sot")
            self.assertEqual(info["calcs_dir"], "models")
            self.assertEqual(info["events_written"], 3)
            self.assertTrue(os.path.isdir(os.path.join(target, "models")))

            # Strict validation passes with 0 errors and 0 warnings immediately
            p_val = run_sot("--root", target, "validate", "--strict", "--json")
            self.assertEqual(p_val.returncode, 0, p_val.stderr + p_val.stdout)
            vdoc = json.loads(p_val.stdout)
            self.assertEqual(vdoc["errors"], [])
            self.assertEqual(vdoc["warnings"], [])

            # View and schema introspection work with zero residential assumptions
            p_view = run_sot("--root", target, "view", "view.agent_brief", "--no-write")
            self.assertEqual(p_view.returncode, 0, p_view.stderr)
            self.assertIn("Autonomous Quadrotor SoT", p_view.stdout)

            p_sc = run_sot("--root", target, "schema", "--json")
            self.assertEqual(p_sc.returncode, 0, p_sc.stderr)
            caps = json.loads(p_sc.stdout)["store_capabilities"]
            self.assertEqual(caps["calcs_dir"], "models")
            self.assertEqual(caps["plugins"], [])
            self.assertNotIn("wall_assembly_spec", caps["renderers"])

            # Re-initializing without --force fails cleanly
            p_dup = run_sot("init", target)
            assert_rejected_result(self, p_dup, "RULE.store_already_exists_pass_force_overwrite")

    def test_schema_json_plugin_introspection(self):
        p_main = run_sot("schema", "--json")
        self.assertEqual(p_main.returncode, 0, p_main.stderr)
        caps_main = json.loads(p_main.stdout)["store_capabilities"]
        self.assertEqual(caps_main["calcs_dir"], "calcs")
        self.assertIn("wall_assembly_spec", caps_main["renderers"])
        self.assertTrue(any(pl["path"] == "domain_plugins/house_renderers.py" for pl in caps_main["plugins"]))
        self.assertIn("assembly", caps_main["entity_kinds"])

        p_mg = run_sot("--root", os.path.join(ROOT, "fixtures", "microgrid"), "schema", "--json")
        self.assertEqual(p_mg.returncode, 0, p_mg.stderr)
        caps_mg = json.loads(p_mg.stdout)["store_capabilities"]
        self.assertEqual(caps_mg["calcs_dir"], "calcs")
        self.assertEqual(caps_mg["plugins"], [])
        self.assertNotIn("wall_assembly_spec", caps_mg["renderers"])

    def test_v3_retired_pruned_snapshot_and_lazy_binding_hydration(self):
        with tempfile.TemporaryDirectory() as td:
            # Copy full house-sot store (which has 61 retired bindings) into isolated temp dir
            dst = os.path.join(td, "house-copy")
            os.makedirs(os.path.join(dst, "events"), exist_ok=True)
            shutil.copy2(os.path.join(HOUSE_ROOT, "manifest.json"), os.path.join(dst, "manifest.json"))
            shutil.copy2(os.path.join(HOUSE_ROOT, "events", "events.jsonl"), os.path.join(dst, "events", "events.jsonl"))
            shutil.copytree(os.path.join(ROOT, "schemas"), os.path.join(dst, "schemas"))
            shutil.copytree(os.path.join(HOUSE_ROOT, "domain_plugins"), os.path.join(dst, "domain_plugins"))

            p_sn = run_sot("--root", dst, "snapshot", "--json")
            self.assertEqual(p_sn.returncode, 0, p_sn.stderr)
            info = json.loads(p_sn.stdout)
            self.assertEqual(info["snapshot_version"], 3)
            self.assertTrue(info["retired_pruned"])
            self.assertEqual(info["retired_bindings"], 67)
            self.assertTrue(info.get("compressed"))
            self.assertLess(info["snapshot_bytes"], 64_000, f"v3 compressed snapshot too large: {info['snapshot_bytes']} B")

            # Discover works directly off v3 pruned snapshot without hydrating events
            p_disc = run_sot("--root", dst, "discover", "--json")
            self.assertEqual(p_disc.returncode, 0, p_disc.stderr)
            ddoc = json.loads(p_disc.stdout)
            self.assertEqual(ddoc["retired_bindings_count"], 67)

            # Reading a specific retired binding lazily hydrates full runs[] and result
            p_all = run_sot("--root", dst, "discover", "--all", "--json")
            self.assertEqual(p_all.returncode, 0, p_all.stderr)
            retired_ids = [b["id"] for b in json.loads(p_all.stdout)["bindings"] if b.get("retired")]
            self.assertTrue(retired_ids)
            p_read = run_sot("--root", dst, "read", retired_ids[0], "--role", "architect", "--purpose", "inspect retired")
            self.assertEqual(p_read.returncode, 0, p_read.stderr)
            rdoc = json.loads(p_read.stdout)["result"]
            self.assertFalse(rdoc.get("_pruned", False))
            self.assertIn("runs", rdoc)

    def test_checkpoint_sealing_and_archive_rotation(self):
        with tempfile.TemporaryDirectory() as td:
            mg = os.path.join(td, "mg")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), mg)

            # Seal + rotate the 7 genesis events into events/archive/segment-0001-0007.jsonl
            p_cp = run_sot("--root", mg, "checkpoint", "--rotate", "--json")
            self.assertEqual(p_cp.returncode, 0, p_cp.stderr)
            cp = json.loads(p_cp.stdout)
            self.assertTrue(cp["rotated"])
            self.assertEqual(cp["archive_segment"], "events/archive/segment-0001-0007.jsonl")
            self.assertEqual(cp["active_log_events"], 1)
            self.assertEqual(cp["total_events"], 8)
            self.assertTrue(os.path.isfile(os.path.join(mg, "events", "archive", "segment-0001-0007.jsonl")))
            self.assertTrue(os.path.isfile(os.path.join(mg, "events", "archive", "manifest.json")))

            # Verify checkpoints & strict validation across archive + active log
            p_ver = run_sot("--root", mg, "checkpoint", "--verify", "--json")
            self.assertEqual(p_ver.returncode, 0, p_ver.stderr)
            vdoc = json.loads(p_ver.stdout)
            self.assertTrue(vdoc["ok"])
            self.assertEqual(vdoc["total_events"], 8)
            self.assertEqual(len(vdoc["checkpoints_verified"]), 1)
            self.assertTrue(vdoc["checkpoints_verified"][0]["ok"])

            p_val = run_sot("--root", mg, "validate", "--strict", "--json")
            self.assertEqual(p_val.returncode, 0, p_val.stderr + p_val.stdout)
            self.assertEqual(json.loads(p_val.stdout)["errors"], [])

            # Subsequent mutation appends cleanly to rotated active log and keeps checkpoint verification green
            p_prop = run_sot(
                "--root", mg, "propose",
                "--type", "entity.revised",
                "--status", "Preliminary",
                "--role", "architect",
                "--subject", "site.remote_outpost",
                "--data", '{"notes":"post-rotation revision"}',
                "--rationale", "verify post-rotation append",
            )
            self.assertEqual(p_prop.returncode, 0, p_prop.stderr)
            p_ver2 = run_sot("--root", mg, "checkpoint", "--verify", "--json")
            self.assertEqual(p_ver2.returncode, 0, p_ver2.stderr)
            self.assertEqual(json.loads(p_ver2.stdout)["total_events"], 9)

    def test_mcp_prompts_list_and_get(self):
        reqs = [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "prompts/list"}),
            json.dumps({"jsonrpc": "2.0", "id": 3, "method": "prompts/get", "params": {"name": "architect-review", "arguments": {"focus": "envelope"}}}),
            json.dumps({"jsonrpc": "2.0", "id": 4, "method": "prompts/get", "params": {"name": "energy-tradeoff"}}),
            json.dumps({"jsonrpc": "2.0", "id": 5, "method": "prompts/get", "params": {"name": "inspector-audit", "arguments": {"since_event": "evt-0226"}}}),
            json.dumps({"jsonrpc": "2.0", "id": 6, "method": "prompts/get", "params": {"name": "nonexistent-prompt"}}),
        ]
        p = subprocess.run(
            [sys.executable, os.path.join(ROOT, "sot.py"), "mcp"],
            cwd=ROOT, input="\n".join(reqs) + "\n", capture_output=True, text=True,
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        resps = [json.loads(x) for x in p.stdout.strip().splitlines()]
        self.assertIn("prompts", resps[0]["result"]["capabilities"])
        names = [pr["name"] for pr in resps[1]["result"]["prompts"]]
        self.assertEqual(names, ["role-review", "architect-review", "energy-tradeoff", "inspector-audit"])
        self.assertIn("envelope", resps[2]["result"]["messages"][0]["content"]["text"])
        self.assertIn("compare", resps[3]["result"]["messages"][0]["content"]["text"])
        self.assertIn("evt-0226", resps[4]["result"]["messages"][0]["content"]["text"])
        self.assertEqual(resps[5]["error"]["code"], -32602)

    def test_lineage_graph(self):
        p = run_sot("lineage", "permit-basis-v9", "--depth", "1")
        self.assertEqual(p.returncode, 0, p.stderr)
        g = json.loads(p.stdout)
        self.assertEqual(g["subject_info"]["kind"], "input_set")
        self.assertEqual(g["nodes"]["permit-basis-v8"]["side"], "upstream")
        self.assertEqual(g["nodes"]["calc.envelope_ua.permit_basis_v9"]["side"], "downstream")
        self.assertTrue(all(n["distance"] <= 1 for n in g["nodes"].values()))
        self.assertTrue(any(e["rel"] == "extends" and e["from"] == "permit-basis-v8" for e in g["edges"]))
        self.assertFalse(any(n.get("retired") for n in g["nodes"].values()))
        up = json.loads(run_sot("lineage", "assembly.wall.ext.cz2a", "--direction", "up", "--no-events").stdout)
        self.assertEqual(up["counts"]["downstream"], 0)
        self.assertNotIn("events", up)
        self.assertIn("project.house", up["nodes"])
        full = json.loads(run_sot("lineage", "assembly.wall.ext.cz2a", "--include-retired").stdout)
        self.assertGreater(full["counts"]["downstream"], json.loads(run_sot("lineage", "assembly.wall.ext.cz2a").stdout)["counts"]["downstream"])
        md = run_sot("lineage", "calc.envelope_ua.permit_basis_v9", "--format", "md")
        self.assertEqual(md.returncode, 0, md.stderr)
        self.assertIn("## Upstream", md.stdout)
        self.assertIn("permit-basis-v9", md.stdout)
        bad = run_sot("lineage", "no.such.subject")
        assert_rejected_result(self, bad, "RULE.lineage_unknown_subject")
        import sot
        self.assertTrue(callable(sot.lineage))

    def test_mcp_checkpoint_snapshot_tools_and_resource(self):
        # 1. Verify schema --full --json exposes snapshot & checkpoint tools (22 total)
        p_sc = run_sot("schema", "--full", "--json")
        self.assertEqual(p_sc.returncode, 0, p_sc.stderr)
        tool_names = [t["name"] for t in json.loads(p_sc.stdout)["mcp_tools"]]
        self.assertIn("snapshot", tool_names)
        self.assertIn("checkpoint", tool_names)
        for tname in ("lease", "release", "export-bundle", "import-bundle", "export-delta", "import-delta", "lineage"):
            self.assertIn(tname, tool_names)
        self.assertEqual(len(tool_names), 36)

        # 2. Exercise snapshot, checkpoint (verify + rotate), sot://checkpoints read & subscription over stdio MCP
        with tempfile.TemporaryDirectory() as td:
            mg = os.path.join(td, "mg")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), mg)
            reqs = [
                json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
                json.dumps({"jsonrpc": "2.0", "id": 2, "method": "resources/list"}),
                json.dumps({"jsonrpc": "2.0", "id": 3, "method": "resources/subscribe", "params": {"uri": "sot://checkpoints"}}),
                json.dumps({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "snapshot", "arguments": {"json": True}}}),
                json.dumps({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "checkpoint", "arguments": {"rotate": True, "json": True}}}),
                json.dumps({"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "checkpoint", "arguments": {"verify": True, "json": True}}}),
                json.dumps({"jsonrpc": "2.0", "id": 7, "method": "resources/read", "params": {"uri": "sot://checkpoints"}}),
            ]
            p = subprocess.run(
                [sys.executable, os.path.join(ROOT, "sot.py"), "--root", mg, "mcp"],
                cwd=ROOT, input="\n".join(reqs) + "\n", capture_output=True, text=True,
            )
            self.assertEqual(p.returncode, 0, p.stderr)
            lines = [json.loads(x) for x in p.stdout.strip().splitlines()]
            by_id = {m["id"]: m for m in lines if "id" in m}
            notifs = [m for m in lines if m.get("method") == "notifications/resources/updated"]

            res_uris = [r["uri"] for r in by_id[2]["result"]["resources"]]
            self.assertIn("sot://checkpoints", res_uris)

            snap_res = json.loads(by_id[4]["result"]["content"][0]["text"])
            self.assertEqual(snap_res["snapshot_version"], 3)

            cp_res = json.loads(by_id[5]["result"]["content"][0]["text"])
            self.assertTrue(cp_res["rotated"])
            self.assertTrue(any(n["params"]["uri"] == "sot://checkpoints" for n in notifs))

            ver_res = json.loads(by_id[6]["result"]["content"][0]["text"])
            self.assertTrue(ver_res["ok"])
            self.assertEqual(len(ver_res["checkpoints_verified"]), 1)

            cp_resource = json.loads(by_id[7]["result"]["contents"][0]["text"])
            self.assertTrue(cp_resource["verification"]["ok"])
            self.assertEqual(len(cp_resource["verification"]["archive_segments"]), 1)
            self.assertIsNotNone(cp_resource["archive_manifest"])

    def test_subject_level_optimistic_concurrency(self):
        with tempfile.TemporaryDirectory() as td:
            mg = os.path.join(td, "mg")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), mg)

            # Create a second entity with --expected-subject-version 0 (must not exist)
            p_c = run_sot(
                "--root", mg, "propose",
                "--type", "entity.created",
                "--kind", "system",
                "--subject", "battery.bank_a",
                "--title", "Battery Bank A",
                "--status", "Preliminary",
                "--role", "architect",
                "--data", '{"title": "Battery Bank A", "data": {"kwh": 40}}',
                "--rationale", "create battery bank",
                "--expected-subject-version", "0",
            )
            self.assertEqual(p_c.returncode, 0, p_c.stderr)

            # Creating again with --expected-subject-version 0 must fail with exit 3 subject_conflict
            p_dup = run_sot(
                "--root", mg, "propose",
                "--type", "entity.created",
                "--kind", "system",
                "--subject", "battery.bank_a",
                "--title", "Battery Bank A",
                "--status", "Preliminary",
                "--role", "architect",
                "--data", '{"title": "Battery Bank A", "data": {"kwh": 50}}',
                "--rationale", "duplicate create attempt",
                "--expected-subject-version", "0",
            )
            assert_rejected_result(self, p_dup, "GATE.subject_conflict", expected_exit=3)
            err_dup = json.loads(p_dup.stderr)
            self.assertEqual(err_dup["error"], "subject_conflict")
            self.assertEqual(err_dup["subject"], "battery.bank_a")
            self.assertEqual(err_dup["expected_version"], 0)
            self.assertEqual(err_dup["actual_version"], 1)

            # Agent A revises site.remote_outpost (v1 -> v2)
            p_a = run_sot(
                "--root", mg, "propose",
                "--type", "entity.revised",
                "--subject", "site.remote_outpost",
                "--status", "Preliminary",
                "--role", "architect",
                "--data", '{"notes": "agent A update"}',
                "--rationale", "agent A concurrent edit",
                "--expected-subject-version", "1",
            )
            self.assertEqual(p_a.returncode, 0, p_a.stderr)

            # Agent B concurrently revises disjoint entity battery.bank_a (still v1) — succeeds even though log_head moved!
            p_b = run_sot(
                "--root", mg, "propose",
                "--type", "entity.revised",
                "--subject", "battery.bank_a",
                "--status", "Preliminary",
                "--role", "architect",
                "--data", '{"kwh": 60}',
                "--rationale", "agent B disjoint edit",
                "--expected-subject-version", "1",
            )
            self.assertEqual(p_b.returncode, 0, p_b.stderr)

            # Stale revision on site.remote_outpost expecting v1 (now v2) fails with exit 3
            p_stale = run_sot(
                "--root", mg, "propose",
                "--type", "entity.revised",
                "--subject", "site.remote_outpost",
                "--status", "Preliminary",
                "--role", "architect",
                "--data", '{"notes": "stale overwrite"}',
                "--rationale", "stale write",
                "--expected-subject-version", "1",
            )
            assert_rejected_result(self, p_stale, "GATE.subject_conflict", expected_exit=3)
            self.assertEqual(json.loads(p_stale.stderr)["error"], "subject_conflict")

            # simulate with per-revision expected_version detects stale version and passes matching version
            bad_patch = json.dumps({
                "role": "architect",
                "rationale": "simulate with stale expected_version",
                "revisions": [{"subject": "battery.bank_a", "expected_version": 1, "data": {"kwh": 80}}],
            })
            p_sim_bad = run_sot("--root", mg, "simulate", "--patch", bad_patch)
            assert_rejected_result(self, p_sim_bad, "GATE.subject_conflict", expected_exit=3)
            self.assertEqual(json.loads(p_sim_bad.stderr)["error"], "subject_conflict")

            ok_patch = json.dumps({
                "role": "architect",
                "rationale": "simulate with matching expected_version",
                "revisions": [{"subject": "battery.bank_a", "expected_version": 2, "data": {"kwh": 80}}],
            })
            p_sim_ok = run_sot("--root", mg, "simulate", "--patch", ok_patch)
            self.assertEqual(p_sim_ok.returncode, 0, p_sim_ok.stderr + p_sim_ok.stdout)
            self.assertTrue(json.loads(p_sim_ok.stdout)["ok"])

    def test_bench_scale_mode(self):
        p = subprocess.run(
            [sys.executable, os.path.join(ROOT, "bench.py"), "--scale", "--events", "150", "--json"],
            cwd=ROOT, capture_output=True, text=True,
        )
        self.assertEqual(p.returncode, 0, p.stderr + p.stdout)
        doc = json.loads(p.stdout)
        sc = doc["scale"]
        self.assertGreaterEqual(sc["total_events"], 150)
        self.assertTrue(sc["verify_ok"])
        self.assertEqual(sc["archive_segments"], 1)
        self.assertEqual(sc["checkpoints_verified"], 1)
        self.assertGreaterEqual(sc["incremental_hits"], 1)
        self.assertGreater(sc["snapshot_bytes"], 0)

    def test_cycle34_cli_split_reexports(self):
        """Cycle 34 anti-bloat: cli.py split into command modules; sot/sot_pkg.cli re-export identical objects."""
        import sot
        from pathlib import Path
        import sot_pkg.cli as cli
        import sot_pkg.cli_read as cr, sot_pkg.cli_write as cw, sot_pkg.cli_transport as ct, sot_pkg.store_init as si
        for mod in (cr, cw, ct, si):
            for name in mod.__all__:
                if name.startswith("_"):
                    continue
                self.assertIs(getattr(cli, name), getattr(mod, name), name)
                self.assertIs(getattr(sot, name), getattr(mod, name), name)
        self.assertIs(sot.init_store, si.init_store)
        import sot_pkg.core as core_mod, sot_pkg.bundles as bundles_mod
        import sot_pkg.schema_check as sc_mod, sot_pkg.contract as contract_mod
        import sot_pkg.calcs_dag as cd_mod, sot_pkg.simulate as sim_mod
        import sot_pkg.mcp_server as ms_mod, sot_pkg.mcp_resources as mr_mod
        for parent, child in (
            (core_mod, bundles_mod),
            (sc_mod, contract_mod),
            (cd_mod, sim_mod),
            (ms_mod, mr_mod),
        ):
            for name in child.__all__:
                self.assertIs(getattr(parent, name), getattr(child, name), f"{parent.__name__}.{name}")
                if not name.startswith("_"):
                    self.assertIs(getattr(sot, name), getattr(child, name), f"sot.{name}")
        root = Path(__file__).resolve().parent.parent / "sot_pkg"
        capped = (
            "cli.py", "cli_read.py", "cli_write.py", "cli_transport.py", "store_init.py",
            "bundles.py", "snapshots.py", "leases.py",
            "schema_check.py", "contract.py",
            "calcs_dag.py", "simulate.py",
            "mcp_server.py", "mcp_resources.py", "mcp_http.py",
            "lineage.py", "context.py", "sync.py", "remote.py", "plugins.py",
        )
        for f in capped:
            n = len((root / f).read_text().splitlines())
            self.assertLess(
                n, 700,
                f"sot_pkg/{f} has {n} lines (anti-bloat cap: must be under 700). "
                "Split this module by moving a self-contained feature into a focused submodule in sot_pkg/ "
                "and re-export its public names.",
            )
        # Cover newer and future modules too. Legacy oversized modules may only shrink.
        legacy = {
            "core.py": 1346,
            "governance.py": 2441,
            "predicates.py": 775,
            "quantities.py": 1112,
            "views.py": 1097,
        }
        for path in [root.parent / "sot.py", *sorted(root.rglob("*.py"))]:
            rel = path.relative_to(root).as_posix() if root in path.parents else ""
            if rel in capped:
                continue
            n = len(path.read_text().splitlines())
            name = path.relative_to(root.parent).as_posix()
            if rel in legacy:
                self.assertLessEqual(
                    n, legacy[rel],
                    f"{name} has {n} lines; this legacy module is already over the 700-line cap "
                    f"and must not grow beyond {legacy[rel]} lines. "
                    "Split it by moving a self-contained feature into a focused submodule in sot_pkg/ "
                    "and re-export its public names.",
                )
            else:
                self.assertLess(
                    n, 700,
                    f"{name} has {n} lines (anti-bloat cap: must be under 700). "
                    "Split this module by moving a self-contained feature into a focused submodule in sot_pkg/ "
                    "and re-export its public names.",
                )

    def test_backward_compat_import_sot(self):
        import sot
        self.assertTrue(callable(sot.run_simulate))
        self.assertTrue(callable(sot.handle_mcp_message))
        self.assertTrue(callable(sot.handle_mcp_message_with_notifications))
        self.assertTrue(callable(sot.check_expected_head))
        self.assertTrue(callable(sot.subject_version))
        self.assertTrue(callable(sot.check_expected_subject_versions))
        self.assertTrue(issubclass(sot.SubjectConflictError, sot.SotError))
        self.assertTrue(callable(sot.topo_levels_bindings))
        self.assertTrue(callable(sot.available_renderers))
        self.assertTrue(callable(sot.available_entity_kinds))
        self.assertTrue(callable(sot.get_calcs_dir))
        self.assertTrue(callable(sot.apply_event))
        self.assertTrue(callable(sot.state_head))
        self.assertTrue(callable(sot.ensure_events))
        self.assertTrue(callable(sot.write_snapshot))
        self.assertTrue(callable(sot.load_snapshot))
        self.assertTrue(callable(sot.cached_state))
        self.assertTrue(callable(sot.log_write_lock))
        self.assertTrue(callable(sot.init_store))
        self.assertTrue(callable(sot.seal_checkpoint))
        self.assertTrue(callable(sot.verify_checkpoints))
        self.assertTrue(callable(sot.hydrate_binding))
        self.assertTrue(callable(sot.ensure_full_bindings))
        self.assertTrue(callable(sot.acquire_lease))
        self.assertTrue(callable(sot.release_lease))
        self.assertTrue(callable(sot.list_leases))
        self.assertTrue(issubclass(sot.LeaseConflictError, sot.SotError))
        self.assertTrue(callable(sot.export_bundle))
        self.assertTrue(callable(sot.import_bundle))

    def test_incremental_verified_delta_sync(self):
        with tempfile.TemporaryDirectory() as td:
            a = os.path.join(td, "a")
            b = os.path.join(td, "b")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), a)
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), b)
            base = json.loads(run_sot("--root", b, "discover", "--json").stdout)["head_event"]
            for i, note in enumerate(["sync one", "sync two"]):
                p = run_sot("--root", a, "propose", "--type", "entity.revised", "--subject", "site.remote_outpost",
                            "--role", "architect", "--data", json.dumps({"notes": note}), "--rationale", note,
                            "--evidence", "statement:delta sync test")
                self.assertEqual(p.returncode, 0, p.stderr)
            dpath = os.path.join(td, "d.json")
            p_ex = run_sot("--root", a, "export-delta", "--since", base, "--out", dpath)
            self.assertEqual(p_ex.returncode, 0, p_ex.stderr)
            self.assertEqual(json.loads(p_ex.stdout)["count"], 2)
            # Dry run verifies without writing
            p_dry = run_sot("--root", b, "import-delta", "--delta", dpath, "--dry-run")
            self.assertEqual(p_dry.returncode, 0, p_dry.stderr)
            self.assertEqual(json.loads(p_dry.stdout)["would_apply"], 2)
            self.assertEqual(json.loads(run_sot("--root", b, "discover", "--json").stdout)["head_event"], base)
            # Fast-forward
            p_im = run_sot("--root", b, "import-delta", "--delta", dpath)
            self.assertEqual(p_im.returncode, 0, p_im.stderr)
            r_im = json.loads(p_im.stdout)
            self.assertEqual((r_im["status"], r_im["applied"]), ("fast_forwarded", 2))
            ha = json.loads(run_sot("--root", a, "discover", "--json").stdout)["log_head"]
            hb = json.loads(run_sot("--root", b, "discover", "--json").stdout)["log_head"]
            self.assertEqual(ha, hb)
            self.assertEqual(run_sot("--root", b, "validate", "--strict").returncode, 0)
            # Idempotent re-import
            r_again = json.loads(run_sot("--root", b, "import-delta", "--delta", dpath).stdout)
            self.assertEqual((r_again["status"], r_again["skipped_existing"]), ("up_to_date", 2))
            # Tampered payload rejected
            with open(dpath) as fh:
                d = json.load(fh)
            d["events"][0]["payload"]["data"]["notes"] = "evil"
            p_t = run_sot("--root", b, "import-delta", "--delta", json.dumps(d))
            assert_rejected_result(self, p_t, "RULE.delta_verification_failed_log_unchanged")
            self.assertIn("hash mismatch", p_t.stderr)
            # Divergence fails closed with delta_conflict
            c = os.path.join(td, "c")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), c)
            p_c = run_sot("--root", c, "propose", "--type", "entity.revised", "--subject", "site.remote_outpost",
                          "--role", "architect", "--data", '{"notes": "fork"}', "--rationale", "fork")
            self.assertEqual(p_c.returncode, 0, p_c.stderr)
            p_div = run_sot("--root", c, "import-delta", "--delta", dpath)
            assert_rejected_result(self, p_div, "GATE.delta_conflict", expected_exit=3)
            self.assertEqual(json.loads(p_div.stderr)["reason"], "diverged")

    def test_modular_split_and_archive_spanning_delta(self):
        import sot
        import sot_pkg.core as core_mod
        import sot_pkg.leases as leases_mod
        import sot_pkg.snapshots as snaps_mod
        # Split modules are re-exported identically through core and sot (backward-compatible).
        for n in ("acquire_lease", "release_lease", "list_leases", "enforce_leases", "lease_conflicts"):
            self.assertIs(getattr(core_mod, n), getattr(leases_mod, n))
            self.assertIs(getattr(sot, n), getattr(leases_mod, n))
        for n in ("cached_state", "write_snapshot", "load_snapshot", "invalidate_state_cache", "_STATE_CACHE"):
            self.assertIs(getattr(core_mod, n), getattr(snaps_mod, n))
        with open(core_mod.__file__, encoding="utf-8") as f:
            self.assertLess(sum(1 for _ in f), 1500)
        with tempfile.TemporaryDirectory() as td:
            a = os.path.join(td, "a")
            b = os.path.join(td, "b")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), a)
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), b)
            base = json.loads(run_sot("--root", b, "discover", "--json").stdout)["head_event"]
            p = run_sot("--root", a, "propose", "--type", "entity.revised", "--subject", "site.remote_outpost",
                        "--role", "architect", "--data", '{"notes": "pre-rotate"}', "--rationale", "pre-rotate",
                        "--evidence", "statement:archive delta test")
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(run_sot("--root", a, "checkpoint", "--rotate", "--json").returncode, 0)
            p = run_sot("--root", a, "propose", "--type", "entity.revised", "--subject", "site.remote_outpost",
                        "--role", "architect", "--data", '{"notes": "post-rotate"}', "--rationale", "post-rotate",
                        "--evidence", "statement:archive delta test")
            self.assertEqual(p.returncode, 0, p.stderr)
            # Base lives inside a rotated archive segment; delta spans archive + active log.
            p_ex = run_sot("--root", a, "export-delta", "--since", base)
            self.assertEqual(p_ex.returncode, 0, p_ex.stderr)
            d = json.loads(p_ex.stdout)
            self.assertEqual(d["count"], 3)
            self.assertTrue(d["spans"]["base_location"].startswith("archive/segment-"))
            self.assertEqual(d["spans"]["sources"][-1], "active")
            self.assertEqual(len(d["spans"]["sources"]), 2)
            p_im = run_sot("--root", b, "import-delta", "--delta", p_ex.stdout)
            self.assertEqual(p_im.returncode, 0, p_im.stderr)
            self.assertEqual(json.loads(p_im.stdout)["applied"], 3)
            self.assertEqual(run_sot("--root", b, "validate", "--strict").returncode, 0)
            # last-checkpoint alias
            d_cp = json.loads(run_sot("--root", a, "export-delta", "--since", "last-checkpoint").stdout)
            self.assertEqual(d_cp["count"], 1)
            # sot://delta?since= MCP resource (pull-based sync) + compact schema surface
            orig = sot._core.ROOT
            try:
                sot.set_root(a)
                r = sot.handle_mcp_message({"jsonrpc": "2.0", "id": 1, "method": "resources/read",
                                            "params": {"uri": "sot://delta?since=" + base}})
                r = r[0] if isinstance(r, tuple) else r
                body = json.loads(r["result"]["contents"][0]["text"])
                self.assertEqual((body["count"], body["digest"]), (3, d["digest"]))
                surf = sot.get_schema_contract()["mcp_surface"]
                self.assertIn("sot://delta{?since,meta}", surf["resourceTemplates"])
                self.assertIn("role-review", surf["prompts"])
            finally:
                sot.set_root(orig)

    def test_context_pack_token_budget(self):
        import sot
        subj = "assembly.wall.ext.cz2a"
        head = json.loads(run_sot("discover", "--json").stdout)["head_event"]
        prev_inc = -1
        for budget in (300, 1000, 3000, 50000):
            p = run_sot("context-pack", subj, "--budget", str(budget))
            self.assertEqual(p.returncode, 0, p.stderr)
            pk = json.loads(p.stdout)
            self.assertLessEqual(pk["estimated_tokens"], budget)
            self.assertEqual(pk["head_event"], head)
            self.assertEqual(pk["subject_record"]["id"], subj)
            tr = pk["truncation"]
            self.assertGreaterEqual(tr["included"], prev_inc)
            prev_inc = tr["included"]
            self.assertEqual(tr["included"] + tr["dropped_count"], tr["candidates"])
        self.assertFalse(tr["truncated"])
        self.assertEqual(tr["forms"]["full"], tr["candidates"])
        self.assertTrue(json.loads(run_sot("context-pack", subj, "--budget", "1000").stdout)["truncation"]["truncated"])
        # Deterministic
        self.assertEqual(run_sot("context-pack", subj, "--budget", "1200").stdout, run_sot("context-pack", subj, "--budget", "1200").stdout)
        assert_rejected_result(self, run_sot("context-pack", subj, "--budget", "10"), "RULE.context_pack_budget_must_tokens")
        assert_rejected_result(self, run_sot("context-pack", "nope.missing"), "RULE.lineage_unknown_subject")
        # MCP resource template (no new tool)
        r = sot.handle_mcp_message({"jsonrpc": "2.0", "id": 1, "method": "resources/read",
                                    "params": {"uri": f"sot://context-pack/{subj}?budget=800"}})
        r = r[0] if isinstance(r, tuple) else r
        body = json.loads(r["result"]["contents"][0]["text"])
        self.assertLessEqual(body["estimated_tokens"], 800)
        self.assertIn("sot://context-pack/{subject}{?budget,depth,since}", sot.get_schema_contract()["mcp_surface"]["resourceTemplates"])
        self.assertEqual(len(sot.get_schema_contract()["mcp_tools"]), 36)

    def test_remote_http_delta_pull_push(self):
        import re
        import time
        with tempfile.TemporaryDirectory() as td:
            a, b, c = (os.path.join(td, x) for x in "abc")
            for d in (a, b, c):
                shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), d)

            def serve(root, *extra):
                p = subprocess.Popen(SOT + ["--root", root, "mcp", "--http", "127.0.0.1:0", *extra], cwd=ROOT,
                                     stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True)
                line = p.stderr.readline()
                return p, json.loads(line)["mcp_http"]

            def prop(root, note):
                r = run_sot("--root", root, "propose", "--type", "entity.revised", "--subject", "site.remote_outpost",
                            "--role", "architect", "--data", json.dumps({"notes": note}), "--rationale", note,
                            "--evidence", "statement:remote sync test")
                self.assertEqual(r.returncode, 0, r.stderr)

            def head(root):
                return json.loads(run_sot("--root", root, "discover", "--json").stdout)["log_head"]

            pb, ub = serve(b, "--token", "tok")
            pr, ur = serve(c, "--read-only")
            try:
                prop(a, "remote one")
                prop(a, "remote two")
                assert_rejected_result(self, run_sot("--root", a, "sync", "--push", ub), "RULE.sync_peer_returned_http", expected_exit=2)  # no token -> 401
                dry = run_sot("--root", a, "sync", "--push", ub, "--token", "tok", "--dry-run")
                self.assertEqual(dry.returncode, 0, dry.stderr)
                self.assertEqual((json.loads(dry.stdout)["would_apply"], json.loads(dry.stdout)["applied"]), (2, 0))
                self.assertNotEqual(head(a), head(b))
                ps = run_sot("--root", a, "sync", "--push", ub, "--token", "tok")
                self.assertEqual(ps.returncode, 0, ps.stderr)
                self.assertEqual((json.loads(ps.stdout)["status"], json.loads(ps.stdout)["applied"]), ("fast_forwarded", 2))
                self.assertEqual(head(a), head(b))
                again = json.loads(run_sot("--root", a, "sync", "--push", ub, "--token", "tok").stdout)
                self.assertEqual(again["status"], "up_to_date")
                # read-only peer refuses push
                assert_rejected_result(self, run_sot("--root", a, "sync", "--push", ur), "RULE.sync_push_peer_read_only", expected_exit=2)
                # pull: c (behind) pulls from b
                pl = run_sot("--root", c, "sync", "--pull", ub, "--token", "tok")
                self.assertEqual(pl.returncode, 0, pl.stderr)
                rp = json.loads(pl.stdout)
                self.assertEqual((rp["status"], rp["applied"], rp["direction"]), ("fast_forwarded", 2, "pull"))
                self.assertEqual(head(c), head(b))
                vc = run_sot("--root", c, "validate", "--strict")
                self.assertEqual(vc.returncode, 0, vc.stdout[-1500:] + vc.stderr[-800:])
                # divergence fails closed both ways
                prop(a, "fork a")
                prop(b, "fork b")
                pd = run_sot("--root", a, "sync", "--pull", ub, "--token", "tok")
                assert_rejected_result(self, pd, "GATE.delta_conflict", expected_exit=3)
                self.assertEqual(json.loads(pd.stderr)["reason"], "remote_missing_base")
                fk = json.loads(pd.stderr)["fork"]
                self.assertEqual((fk["fork_hash"], fk["local_ahead"], fk["remote_ahead"]), (head(c), 1, 1))
                pu = run_sot("--root", a, "sync", "--push", ub, "--token", "tok")
                assert_rejected_result(self, pu, "GATE.delta_conflict", expected_exit=3)
                self.assertEqual(json.loads(pu.stderr)["reason"], "remote_ahead_or_diverged")
                self.assertEqual(json.loads(pu.stderr)["fork"]["fork_hash"], head(c))
                # sync --watch: d (fresh clone) follows b over SSE; two pushes to b arrive as two pulls
                dd = os.path.join(td, "d")
                shutil.copytree(c, dd)
                w = subprocess.Popen(SOT + ["--root", dd, "sync", "--pull", ub, "--token", "tok", "--watch",
                                            "--max-pulls", "3", "--idle-timeout", "20"], cwd=ROOT,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                time.sleep(1.0)
                prop(b, "watch one")
                time.sleep(0.5)
                prop(b, "watch two")
                wout, werr = w.communicate(timeout=30)
                self.assertEqual(w.returncode, 0, werr)
                lines = [json.loads(x) for x in wout.splitlines() if x.strip()]
                self.assertEqual(sum(x["applied"] for x in lines), 3, wout)  # catch-up (fork b) + 2 watched
                self.assertEqual(head(dd), head(b))
                self.assertEqual(run_sot("--root", a, "validate", "--strict").returncode, 0)
            finally:
                for p in (pb, pr):
                    p.terminate()
                    p.wait(timeout=10)
                    p.stderr.close()

    def test_http_hardening_replay_expiry_body_cap(self):
        import http.client
        import socket
        import threading
        import time
        import sot
        orig = sot._core.ROOT
        with tempfile.TemporaryDirectory() as td:
            mg = os.path.join(td, "mg")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), mg)
            sot.set_root(mg)
            from sot_pkg.mcp_http import make_http_server
            srv = make_http_server("127.0.0.1", 0, poll_interval=0.05, session_ttl=3600, max_body=4096)
            srv.hub.keepalive = 0.1
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            port = srv.server_address[1]

            def post(body, sid=None, raw=None):
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                h = {"Content-Type": "application/json"}
                if sid:
                    h["Mcp-Session-Id"] = sid
                c.request("POST", "/mcp", raw if raw is not None else json.dumps(body), h)
                r = c.getresponse()
                data = r.read()
                c.close()
                return r.status, r.getheader("Mcp-Session-Id"), (json.loads(data) if data else None)

            def sse(sid, last=None, want=1):
                sk = socket.create_connection(("127.0.0.1", port), timeout=5)
                extra = f"Last-Event-ID: {last}\r\n" if last is not None else ""
                sk.sendall(f"GET /mcp/events HTTP/1.1\r\nHost: x\r\nMcp-Session-Id: {sid}\r\n{extra}\r\n".encode())
                buf, t0 = b"", time.time()
                while (b"\r\n\r\n" not in buf or buf.count(b"event: ") < want) and time.time() - t0 < 5:
                    try:
                        chunk = sk.recv(65536)
                    except socket.timeout:
                        break
                    if not chunk:
                        break
                    buf += chunk
                sk.close()
                return buf.decode()

            try:
                st, sid, _ = post({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
                self.assertEqual(st, 200)
                post({"jsonrpc": "2.0", "id": 2, "method": "resources/subscribe", "params": {"uri": "sot://entities/site.remote_outpost"}}, sid)
                for i in range(3):
                    st, _, resp = post({"jsonrpc": "2.0", "id": 10 + i, "method": "tools/call", "params": {
                        "name": "propose", "arguments": {"type": "entity.revised", "subject": "site.remote_outpost", "role": "architect",
                                                         "data": {"notes": f"hard {i}"}, "rationale": "hardening",
                                                         "evidence": ["statement:hardening test"]}}}, sid)
                    self.assertFalse(resp["result"]["isError"], resp)
                # Events were buffered while no stream was open; reconnect replays those after id 1
                out = sse(sid, last=1, want=2)
                ids = [int(x) for x in re.findall(r"^id: (\d+)$", out, re.M)]
                self.assertEqual(ids, [2, 3], out)
                # Simulate eviction: a gap older than the buffer reports replay_gap
                s = srv.hub.sessions[sid]
                with srv.hub.lock:
                    s.buffer.popleft()
                    s.buffer.popleft()
                self.assertIn("event: replay_gap", sse(sid, last=0, want=2))
                self.assertIn(" 400 ", sse(sid, last="x", want=0).split("\r\n")[0])
                # Body cap -> 413 before reading
                st, _, resp = post(None, sid, raw="[" + ",".join(["{}"] * 3000) + "]")
                self.assertEqual(st, 413)
                self.assertIn("max-body", resp["error"]["message"])
                # Idle expiry drops sessions without open streams
                time.sleep(0.5)  # closed SSE streams are reaped at the next keepalive write
                self.assertEqual(srv.hub.expire_idle(now=time.monotonic() + 7200), 1)
                st, _, resp = post({"jsonrpc": "2.0", "id": 99, "method": "tools/list"}, sid)
                self.assertEqual(st, 400)
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                c.request("GET", "/health")
                h = json.loads(c.getresponse().read())
                c.close()
                self.assertEqual((h["expired_sessions"], h["limits"]["max_body"], h["limits"]["replay_buffer"]), (1, 4096, 256))
            finally:
                srv.hub.stop.set()
                srv.shutdown()
                srv.server_close()
                sot.set_root(orig)

    def test_http_mcp_transport_sse_auth_read_only(self):
        import http.client
        import queue as _queue
        import threading
        import sot
        from sot_pkg.mcp_http import make_http_server

        def post(port, body, sid=None, token=None):
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            h = {"Content-Type": "application/json"}
            if sid:
                h["Mcp-Session-Id"] = sid
            if token:
                h["Authorization"] = "Bearer " + token
            c.request("POST", "/mcp", json.dumps(body), h)
            r = c.getresponse()
            data = r.read()
            out = (r.status, json.loads(data) if data else None, r.getheader("Mcp-Session-Id"))
            c.close()
            return out

        with assertRejected(self, "RULE.mcp_http_binding_non_loopback_address_requires"):
            make_http_server("0.0.0.0", 0)  # non-loopback without token refused
        orig = sot._core.ROOT
        with tempfile.TemporaryDirectory() as td:
            mg = os.path.join(td, "mg")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), mg)
            sot.set_root(mg)
            srv = make_http_server("127.0.0.1", 0, token="s3cret", poll_interval=0.05)
            ro = make_http_server("127.0.0.1", 0, read_only=True, poll_interval=0.05)
            for s in (srv, ro):
                threading.Thread(target=s.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
            port, ro_port = srv.server_address[1], ro.server_address[1]
            try:
                init = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}
                self.assertEqual(post(port, init)[0], 401)
                self.assertEqual(post(port, init, token="nope")[0], 401)
                st, body, sid = post(port, init, token="s3cret")
                self.assertEqual(st, 200)
                self.assertTrue(sid)
                self.assertEqual(body["result"]["serverInfo"]["version"], sot.manifest()["version"])
                self.assertEqual(post(port, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, token="s3cret")[0], 400)  # no session
                st, batch, _ = post(port, [{"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
                                           {"jsonrpc": "2.0", "method": "notifications/initialized"},
                                           {"jsonrpc": "2.0", "id": 4, "method": "resources/subscribe", "params": {"uri": "sot://leases"}}],
                                    sid=sid, token="s3cret")
                self.assertEqual((st, len(batch), len(batch[0]["result"]["tools"])), (200, 2, 36))
                # Second agent session subscribes and listens on SSE
                _, _, sid2 = post(port, init, token="s3cret")
                post(port, {"jsonrpc": "2.0", "id": 5, "method": "resources/subscribe", "params": {"uri": "sot://leases"}}, sid=sid2, token="s3cret")
                got = _queue.Queue()

                def listen():
                    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                    c.request("GET", f"/mcp/events?session={sid2}", headers={"Authorization": "Bearer s3cret"})
                    r = c.getresponse()
                    got.put(("status", r.status))
                    while True:
                        line = r.fp.readline().decode()
                        if not line:
                            break
                        if line.startswith("data: "):
                            got.put(("data", json.loads(line[6:])))
                            break
                    c.close()
                threading.Thread(target=listen, daemon=True).start()
                self.assertEqual(got.get(timeout=5), ("status", 200))
                import time as _t
                _t.sleep(0.2)
                st, r_l, _ = post(port, {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "lease", "arguments": {
                    "subject": "site.remote_outpost", "role": "architect", "actor": "agent-a", "ttl": 60}}}, sid=sid, token="s3cret")
                self.assertFalse(r_l["result"]["isError"], r_l)
                kind, note = got.get(timeout=5)
                self.assertEqual(kind, "data")
                self.assertEqual((note["method"], note["params"]["uri"]), ("notifications/resources/updated", "sot://leases"))
                # Read-only server: reads ok, writes rejected
                _, _, rsid = post(ro_port, init)
                st, rr, _ = post(ro_port, {"jsonrpc": "2.0", "id": 7, "method": "resources/read", "params": {"uri": "sot://context-pack/site.remote_outpost?budget=500"}}, sid=rsid)
                self.assertLessEqual(json.loads(rr["result"]["contents"][0]["text"])["estimated_tokens"], 500)
                st, rw, _ = post(ro_port, {"jsonrpc": "2.0", "id": 8, "method": "tools/call", "params": {"name": "propose", "arguments": {}}}, sid=rsid)
                self.assertEqual(rw["error"]["code"], -32001)
                st, rs, _ = post(ro_port, {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "simulate", "arguments": {"commit": True}}}, sid=rsid)
                self.assertEqual(rs["error"]["code"], -32001)
                c = http.client.HTTPConnection("127.0.0.1", ro_port, timeout=5)
                c.request("GET", "/health", headers={"Origin": "http://evil.example"})
                self.assertEqual(c.getresponse().status, 403)  # DNS-rebinding guard (Cycle 35: 403)
                c.close()
                c = http.client.HTTPConnection("127.0.0.1", ro_port, timeout=5)
                c.request("GET", "/health")
                h = json.loads(c.getresponse().read())
                c.close()
                self.assertTrue(h["ok"] and h["read_only"])
            finally:
                for s in (srv, ro):
                    s.hub.stop.set()
                    s.shutdown()
                    s.server_close()
                sot.set_root(orig)

    def test_incremental_context_pack_since(self):
        import sot
        orig = sot._core.ROOT
        with tempfile.TemporaryDirectory() as td:
            mg = os.path.join(td, "mg")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), mg)
            base = json.loads(run_sot("--root", mg, "discover", "--json").stdout)["head_event"]
            full = json.loads(run_sot("--root", mg, "context-pack", "system.microgrid", "--budget", "4000").stdout)
            self.assertNotIn("since", full)
            # At head: nothing changed -> tiny pack
            p0 = json.loads(run_sot("--root", mg, "context-pack", "system.microgrid", "--since", base).stdout)
            self.assertEqual((p0["since"]["changed"], p0["nodes"], p0["events"]), ([], [], []))
            self.assertEqual(p0["truncation"]["subject_form"], "unchanged_stub")
            self.assertLess(p0["estimated_tokens"], full["estimated_tokens"])
            r = run_sot("--root", mg, "propose", "--type", "entity.revised", "--subject", "site.remote_outpost",
                        "--role", "architect", "--data", '{"notes": "incremental pack"}', "--rationale", "inc",
                        "--evidence", "statement:incremental pack test")
            self.assertEqual(r.returncode, 0, r.stderr)
            p1 = json.loads(run_sot("--root", mg, "context-pack", "system.microgrid", "--since", base).stdout)
            self.assertEqual(p1["since"]["changed"], ["site.remote_outpost"])
            self.assertEqual([n["id"] for n in p1["nodes"]], ["site.remote_outpost"])
            self.assertFalse(p1["since"]["subject_changed"])
            self.assertEqual(p1["since"]["events_scanned"], 1)
            self.assertLess(p1["estimated_tokens"], full["estimated_tokens"])
            p2 = json.loads(run_sot("--root", mg, "context-pack", "site.remote_outpost", "--since", base).stdout)
            self.assertTrue(p2["since"]["subject_changed"])
            self.assertEqual(len(p2["events"]), 1)
            self.assertNotEqual(p2["truncation"]["subject_form"], "unchanged_stub")
            assert_rejected_result(self, run_sot("--root", mg, "context-pack", "system.microgrid", "--since", "evt-9999"), "RULE.unknown_since_event_hash", expected_exit=2)
            try:
                sot.set_root(mg)
                from sot_pkg.mcp_server import _list_mcp_resource_templates
                self.assertIn("sot://context-pack/{subject}{?budget,depth,since}",
                              [t["uriTemplate"] for t in _list_mcp_resource_templates()])
                rr = sot.handle_mcp_message({"jsonrpc": "2.0", "id": 1, "method": "resources/read",
                                             "params": {"uri": f"sot://context-pack/system.microgrid?since={base}"}})
                self.assertEqual(json.loads(rr["result"]["contents"][0]["text"])["since"]["changed"], ["site.remote_outpost"])
            finally:
                sot.set_root(orig)

    def test_live_lineage_resource_and_impact_preview(self):
        import sot
        orig = sot._core.ROOT
        with tempfile.TemporaryDirectory() as td:
            mg = os.path.join(td, "mg")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), mg)
            base = json.loads(run_sot("--root", mg, "discover", "--json").stdout)["head_event"]
            try:
                sot.set_root(mg)
                g0 = sot.lineage("project.microgrid", direction="up", depth=1, include_events=False)
                self.assertNotIn("site.remote_outpost", g0["nodes"])
                subs = {"sot://lineage/project.microgrid?direction=up&depth=1",
                        "sot://lineage/system.microgrid",
                        "sot://context-pack/system.microgrid?budget=800"}
                from sot_pkg.mcp_server import _list_mcp_resource_templates
                self.assertIn("sot://lineage/{subject}{?depth,direction,since}",
                              [t["uriTemplate"] for t in _list_mcp_resource_templates()])
                resp, notifs = sot.handle_mcp_message_with_notifications({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                    "name": "propose", "arguments": {"type": "entity.revised", "subject": "site.remote_outpost", "role": "architect",
                                                     "data": {"notes": "live lineage"}, "rationale": "live lineage test",
                                                     "evidence": ["statement:live lineage test"]}}}, subscriptions=subs)
                self.assertFalse(resp["result"]["isError"], resp)
                uris = {n["params"]["uri"] for n in notifs}
                self.assertIn("sot://lineage/system.microgrid", uris)
                self.assertIn("sot://context-pack/system.microgrid?budget=800", uris)
                self.assertNotIn("sot://lineage/project.microgrid?direction=up&depth=1", uris)
                r = sot.handle_mcp_message({"jsonrpc": "2.0", "id": 2, "method": "resources/read",
                                            "params": {"uri": f"sot://lineage/system.microgrid?since={base}"}})
                imp = json.loads(r["result"]["contents"][0]["text"])["impact"]
                self.assertTrue(imp["impacted"])
                self.assertEqual(imp["events_scanned"], 1)
                self.assertIn("site.remote_outpost", [n["id"] for n in imp["changed_nodes"]])
            finally:
                sot.set_root(orig)
            p = run_sot("--root", mg, "lineage", "system.microgrid", "--since", base, "--format", "md")
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("## Impact since", p.stdout)
            head = json.loads(run_sot("--root", mg, "discover", "--json").stdout)["head_event"]
            imp2 = json.loads(run_sot("--root", mg, "lineage", "system.microgrid", "--since", head).stdout)["impact"]
            self.assertEqual((imp2["impacted"], imp2["events_scanned"]), (False, 0))
            assert_rejected_result(self, run_sot("--root", mg, "lineage", "system.microgrid", "--since", "evt-9999"), "RULE.unknown_since_event_hash")

    def test_respect_leases_enforcement_and_subject_lease_template(self):
        from sot_pkg.mcp_server import _lease_notifications, _list_mcp_resource_templates
        with tempfile.TemporaryDirectory() as td:
            mg = os.path.join(td, "mg")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), mg)
            p_acq = run_sot("--root", mg, "lease", "--subject", "site.remote_outpost", "--role", "architect",
                            "--actor", "agent-a", "--ttl", "120", "--json")
            self.assertEqual(p_acq.returncode, 0, p_acq.stderr)
            base = ["--root", mg, "propose", "--type", "entity.revised", "--subject", "site.remote_outpost",
                    "--role", "architect", "--data", '{"notes": "x"}', "--rationale", "lease test", "--dry-run"]
            # Advisory by default: agent-b may still write
            p_adv = run_sot(*(base + ["--actor", "agent-b"]))
            self.assertEqual(p_adv.returncode, 0, p_adv.stderr)
            # Opt-in enforcement fails closed for agent-b
            p_blk = run_sot(*(base + ["--actor", "agent-b", "--respect-leases"]))
            assert_rejected_result(self, p_blk, "GATE.lease_conflict", expected_exit=3)
            err = json.loads(p_blk.stderr)
            self.assertEqual(err["error"], "lease_conflict")
            self.assertEqual(err["holder"], "agent-a")
            # Holder passes with enforcement on
            p_own = run_sot(*(base + ["--actor", "agent-a", "--respect-leases"]))
            self.assertEqual(p_own.returncode, 0, p_own.stderr)
            # Env var opt-in works too
            env = dict(os.environ, SOT_RESPECT_LEASES="1")
            p_env = subprocess.run(SOT + base + ["--actor", "agent-b"], cwd=ROOT, capture_output=True, text=True, env=env)
            assert_rejected_result(self, p_env, "GATE.lease_conflict", expected_exit=3)
            # simulate patch.respect_leases fails closed on a written subject
            patch = json.dumps({"role": "architect", "actor": "agent-b", "rationale": "sim lease", "respect_leases": True,
                                "revisions": [{"subject": "site.remote_outpost", "data": {"notes": "y"}}]})
            p_sim = run_sot("--root", mg, "simulate", "--patch", patch)
            assert_rejected_result(self, p_sim, "GATE.lease_conflict", expected_exit=3)
            self.assertEqual(json.loads(p_sim.stderr)["error"], "lease_conflict")
            # MCP sot://leases/{subject} template + read
            self.assertIn("sot://leases/{subject}", [t["uriTemplate"] for t in _list_mcp_resource_templates()])
            import sot_pkg.core as core_mod
            from sot_pkg.mcp_server import _read_mcp_resource
            prev_root = core_mod.ROOT
            core_mod.set_root(mg)
            try:
                held = json.loads(_read_mcp_resource("sot://leases/site.remote_outpost")[0]["contents"][0]["text"])
                free = json.loads(_read_mcp_resource("sot://leases/system.microgrid")[0]["contents"][0]["text"])
            finally:
                core_mod.set_root(prev_root)
            self.assertTrue(held["held"])
            self.assertEqual(held["lease"]["holder"], "agent-a")
            self.assertFalse(free["held"])
            self.assertIsNone(free["lease"])
            subs = {"sot://leases", "sot://leases/site.remote_outpost", "sot://leases/system.microgrid", "sot://manifest"}
            uris = [n["params"]["uri"] for n in _lease_notifications(subs, "site.remote_outpost")]
            self.assertEqual(uris, ["sot://leases", "sot://leases/site.remote_outpost"])
            self.assertEqual(len(_lease_notifications(subs)), 3)

    def test_lease_aware_recompute_and_simulate_diagnostics(self):
        with tempfile.TemporaryDirectory() as td:
            mg = os.path.join(td, "mg")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), mg)
            bid = "calc.battery_autonomy.baseline_v1"
            p_acq = run_sot("--root", mg, "lease", "--subject", bid, "--role", "energy_modeler",
                            "--actor", "agent-a", "--ttl", "120", "--json")
            self.assertEqual(p_acq.returncode, 0, p_acq.stderr)
            base = ["--root", mg, "recompute", "-s", "default", "--role", "energy_modeler",
                    "--rationale", "lease recompute", "--force", "--dry-run"]
            # Advisory by default: runs, but surfaces the foreign holder
            p_adv = run_sot(*(base + ["--actor", "agent-b"]))
            self.assertEqual(p_adv.returncode, 0, p_adv.stderr)
            out = json.loads(p_adv.stdout)
            self.assertFalse(out["lease_diagnostics"]["enforced"])
            self.assertEqual([c["holder"] for c in out["lease_diagnostics"]["conflicts"]], ["agent-a"])
            self.assertEqual(out["lease_diagnostics"]["conflicts"][0]["subject"], bid)
            # Opt-in enforcement fails closed before any calc runs
            p_blk = run_sot(*(base + ["--actor", "agent-b", "--respect-leases"]))
            assert_rejected_result(self, p_blk, "GATE.lease_conflict", expected_exit=3)
            err = json.loads(p_blk.stderr)
            self.assertEqual(err["error"], "lease_conflict")
            self.assertEqual(err["holder"], "agent-a")
            # Holder passes; no conflicts reported
            p_own = run_sot(*(base + ["--actor", "agent-a", "--respect-leases"]))
            self.assertEqual(p_own.returncode, 0, p_own.stderr)
            own = json.loads(p_own.stdout)
            self.assertTrue(own["lease_diagnostics"]["enforced"])
            self.assertEqual(own["lease_diagnostics"]["conflicts"], [])
            # Env var opt-in
            env = dict(os.environ, SOT_RESPECT_LEASES="1")
            p_env = subprocess.run(SOT + base + ["--actor", "agent-b"], cwd=ROOT, capture_output=True, text=True, env=env)
            assert_rejected_result(self, p_env, "GATE.lease_conflict", expected_exit=3)
            # simulate dry-run surfaces the lease holder without enforcing
            run_sot("--root", mg, "lease", "--subject", "site.remote_outpost", "--role", "architect",
                    "--actor", "agent-a", "--ttl", "120", "--json")
            patch = json.dumps({"role": "architect", "actor": "agent-b", "rationale": "sim diag",
                                "revisions": [{"subject": "site.remote_outpost", "data": {"notes": "y"}}]})
            p_sim = run_sot("--root", mg, "simulate", "--patch", patch)
            sim = json.loads(p_sim.stdout)
            self.assertFalse(sim["lease_diagnostics"]["enforced"])
            self.assertEqual(sim["lease_diagnostics"]["conflicts"][0]["holder"], "agent-a")
            self.assertFalse(sim["committed"])
            # MCP recompute schema + argv mapping
            from sot_pkg.mcp_server import _tool_args_to_argv
            argv = _tool_args_to_argv("recompute", {"input_set": "default", "role": "energy_modeler",
                                                    "rationale": "x", "respect_leases": True})
            self.assertIn("--respect-leases", argv)
            import sot
            self.assertTrue(callable(sot.lease_conflicts))
            self.assertTrue(callable(sot.lease_diagnostics))
            # Positive control in the same store.
            assert_legitimate_write(self, mg, actor="control-architect", role="architect")

    def test_advisory_subject_leases_cli_and_mcp(self):
        with tempfile.TemporaryDirectory() as td:
            mg = os.path.join(td, "mg")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), mg)

            # Initially no active_leases key in discover --json
            p0 = run_sot("--root", mg, "discover", "--json")
            self.assertEqual(p0.returncode, 0, p0.stderr)
            self.assertNotIn("active_leases", json.loads(p0.stdout))

            # Acquire lease as agent-a
            p_acq = run_sot(
                "--root", mg, "lease",
                "--subject", "system.microgrid",
                "--role", "architect",
                "--actor", "agent-a",
                "--ttl", "120",
                "--purpose", "sizing battery bank",
                "--json",
            )
            self.assertEqual(p_acq.returncode, 0, p_acq.stderr)
            rec = json.loads(p_acq.stdout)
            self.assertEqual(rec["holder"], "agent-a")
            self.assertFalse(rec["renewed"])

            # Same holder renews cleanly
            p_ren = run_sot(
                "--root", mg, "lease",
                "--subject", "system.microgrid",
                "--role", "architect",
                "--actor", "agent-a",
                "--ttl", "240",
                "--json",
            )
            self.assertEqual(p_ren.returncode, 0, p_ren.stderr)
            self.assertTrue(json.loads(p_ren.stdout)["renewed"])

            # Different holder hits exit 3 lease_conflict
            p_conf = run_sot(
                "--root", mg, "lease",
                "--subject", "system.microgrid",
                "--role", "energy_modeler",
                "--actor", "agent-b",
                "--json",
            )
            assert_rejected_result(self, p_conf, "GATE.lease_conflict", expected_exit=3)
            self.assertEqual(json.loads(p_conf.stderr)["error"], "lease_conflict")

            # discover --json now surfaces active_leases
            p1 = run_sot("--root", mg, "discover", "--json")
            self.assertEqual(p1.returncode, 0, p1.stderr)
            d1 = json.loads(p1.stdout)
            self.assertEqual(len(d1.get("active_leases", [])), 1)
            self.assertEqual(d1["active_leases"][0]["holder"], "agent-a")

            # Force override by agent-b succeeds
            p_ovr = run_sot(
                "--root", mg, "lease",
                "--subject", "system.microgrid",
                "--role", "energy_modeler",
                "--actor", "agent-b",
                "--force",
                "--json",
            )
            self.assertEqual(p_ovr.returncode, 0, p_ovr.stderr)
            self.assertTrue(json.loads(p_ovr.stdout)["overridden"])

            # Release by wrong actor fails with exit 3; release by holder succeeds
            p_rel_bad = run_sot("--root", mg, "release", "--subject", "system.microgrid", "--actor", "agent-a", "--json")
            assert_rejected_result(self, p_rel_bad, "GATE.lease_conflict", expected_exit=3)
            p_rel_ok = run_sot("--root", mg, "release", "--subject", "system.microgrid", "--actor", "agent-b", "--json")
            self.assertEqual(p_rel_ok.returncode, 0, p_rel_ok.stderr)
            self.assertTrue(json.loads(p_rel_ok.stdout)["released"])

            # Expired leases are pruned automatically
            lp = os.path.join(mg, "events", ".leases.json")
            with open(lp, "w", encoding="utf-8") as f:
                json.dump({"version": 1, "leases": {
                    "site.remote_outpost": {
                        "subject": "site.remote_outpost",
                        "holder": "stale-agent",
                        "role": "architect",
                        "purpose": "old",
                        "acquired_at": "2020-01-01T00:00:00-06:00",
                        "expires_at": "2020-01-01T00:05:00-06:00",
                        "ttl_seconds": 300,
                        "token": "deadbeef1234",
                    }
                }}, f)
            p_ls = run_sot("--root", mg, "lease", "--list", "--json")
            self.assertEqual(p_ls.returncode, 0, p_ls.stderr)
            ls_doc = json.loads(p_ls.stdout)
            self.assertEqual(ls_doc["count"], 0)
            self.assertEqual(ls_doc["expired_pruned"], 1)

            # MCP sot://leases resource + subscription notification on lease/release
            reqs = [
                json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
                json.dumps({"jsonrpc": "2.0", "id": 2, "method": "resources/list"}),
                json.dumps({"jsonrpc": "2.0", "id": 3, "method": "resources/subscribe", "params": {"uri": "sot://leases"}}),
                json.dumps({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
                    "name": "lease",
                    "arguments": {"subject": "site.remote_outpost", "role": "architect", "actor": "mcp-agent", "ttl": 180, "purpose": "mcp test"},
                }}),
                json.dumps({"jsonrpc": "2.0", "id": 5, "method": "resources/read", "params": {"uri": "sot://leases"}}),
                json.dumps({"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {
                    "name": "release",
                    "arguments": {"subject": "site.remote_outpost", "actor": "mcp-agent"},
                }}),
            ]
            p_mcp = subprocess.run(
                [sys.executable, os.path.join(ROOT, "sot.py"), "--root", mg, "mcp"],
                cwd=ROOT, input="\n".join(reqs) + "\n", capture_output=True, text=True,
            )
            self.assertEqual(p_mcp.returncode, 0, p_mcp.stderr)
            msgs = [json.loads(x) for x in p_mcp.stdout.strip().splitlines()]
            by_id = {m["id"]: m for m in msgs if "id" in m}
            notifs = [m for m in msgs if m.get("method") == "notifications/resources/updated"]
            self.assertIn("sot://leases", [r["uri"] for r in by_id[2]["result"]["resources"]])
            lease_res = json.loads(by_id[5]["result"]["contents"][0]["text"])
            self.assertEqual(lease_res["count"], 1)
            self.assertEqual(lease_res["leases"][0]["holder"], "mcp-agent")
            self.assertGreaterEqual(sum(1 for n in notifs if n["params"]["uri"] == "sot://leases"), 2)
            # Positive control in the same store.
            assert_legitimate_write(self, mg, actor="control-architect", role="architect")

    def test_simulate_commit_disjoint_subject_auto_rebase(self):
        import sot
        import sot_pkg.calcs_dag as calcs_dag

        with tempfile.TemporaryDirectory() as td:
            mg = os.path.join(td, "mg")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), mg)
            prev_root = sot.core.ROOT
            sot.set_root(mg)
            try:
                # Create a disjoint entity that baseline-v1 calcs do not read
                sot.append_event({
                    "type": "entity.created",
                    "subject": "decision.maintenance_plan",
                    "actor": "architect.agent",
                    "role": "architect",
                    "rationale": "create disjoint entity",
                    "evidence": [{"kind": "statement", "ref": "test"}],
                    "parents": [],
                    "input_set": None,
                    "status": "Preliminary",
                    "payload": {"kind": "decision", "title": "Maintenance plan", "data": {"interval_days": 30}},
                })

                # Hook _run_level_parallel so a concurrent agent revises decision.maintenance_plan while simulate runs calcs
                orig_run = calcs_dag._run_level_parallel
                injected = {"done": False}

                def hooked_run(*args, **kwargs):
                    out = orig_run(*args, **kwargs)
                    if not injected["done"]:
                        injected["done"] = True
                        sot.append_event({
                            "type": "entity.revised",
                            "subject": "decision.maintenance_plan",
                            "actor": "gc.agent",
                            "role": "energy_modeler",
                            "rationale": "concurrent disjoint edit",
                            "evidence": [{"kind": "statement", "ref": "concurrent"}],
                            "parents": [],
                            "input_set": None,
                            "status": "Preliminary",
                            "payload": {"data": {"interval_days": 60}},
                        })
                    return out

                calcs_dag._run_level_parallel = hooked_run
                try:
                    patch = {
                        "role": "architect",
                        "rationale": "upgrade battery capacity with subject-level CAS",
                        "base_input_set": "baseline-v1",
                        "revisions": [
                            {"subject": "system.microgrid", "expected_version": 1, "data": {"battery_nominal_kwh": 60}}
                        ],
                        "new_input_set": {
                            "id": "baseline-v2",
                            "title": "Baseline v2 (60 kWh)",
                            "extends": "baseline-v1",
                            "inherit_bindings": True,
                        },
                    }
                    res = sot.run_simulate(patch, commit=True)
                finally:
                    calcs_dag._run_level_parallel = orig_run

                self.assertTrue(res["ok"])
                self.assertTrue(res["committed"])
                self.assertTrue(res["rebased"])
                self.assertTrue(injected["done"])
                self.assertNotEqual(res["rebased_from_head"], res["rebased_onto_head"])

                # Verify full store integrity after auto-rebase
                st = sot.replay(sot.load_events())
                errs, warns = sot.validate(st)
                self.assertEqual(errs, [])
                self.assertEqual(warns, [])
                self.assertEqual(st["entities"]["decision.maintenance_plan"]["data"]["interval_days"], 60)
                self.assertEqual(st["entities"]["system.microgrid"]["data"]["battery_nominal_kwh"], 60)

                # Now verify overlapping concurrent edit on guarded subject fails closed with SubjectConflictError
                injected2 = {"done": False}

                def hooked_conflict(*args, **kwargs):
                    out = orig_run(*args, **kwargs)
                    if not injected2["done"]:
                        injected2["done"] = True
                        sot.append_event({
                            "type": "entity.revised",
                            "subject": "system.microgrid",
                            "actor": "other.agent",
                            "role": "architect",
                            "rationale": "overlapping concurrent edit",
                            "evidence": [{"kind": "statement", "ref": "conflict"}],
                            "parents": [],
                            "input_set": None,
                            "status": "Preliminary",
                            "payload": {"data": {"battery_nominal_kwh": 75}},
                        })
                    return out

                calcs_dag._run_level_parallel = hooked_conflict
                try:
                    patch2 = {
                        "role": "architect",
                        "rationale": "conflicting battery edit",
                        "base_input_set": "baseline-v2",
                        "revisions": [
                            {"subject": "system.microgrid", "expected_version": 2, "data": {"battery_nominal_kwh": 90}}
                        ],
                        "new_input_set": {
                            "id": "baseline-v3",
                            "title": "Baseline v3",
                            "extends": "baseline-v2",
                            "inherit_bindings": True,
                        },
                    }
                    with assertRejected(self, "GATE.subject_conflict", exc_type=sot.SubjectConflictError):
                        sot.run_simulate(patch2, commit=True)
                finally:
                    calcs_dag._run_level_parallel = orig_run
            finally:
                sot.set_root(prev_root)

    def test_portable_verified_store_bundles(self):
        import io
        import tarfile

        with tempfile.TemporaryDirectory() as td:
            mg = os.path.join(td, "mg_src")
            shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), mg)

            # Rotate a checkpoint so the bundle exercises archive segments + active log + v3 snapshot
            p_cp = run_sot("--root", mg, "checkpoint", "--rotate", "--json")
            self.assertEqual(p_cp.returncode, 0, p_cp.stderr)

            bundle_path = os.path.join(td, "mg.sotbundle.tar.gz")
            p_exp = run_sot("--root", mg, "export-bundle", "--out", bundle_path, "--json")
            self.assertEqual(p_exp.returncode, 0, p_exp.stderr)
            exp = json.loads(p_exp.stdout)
            self.assertTrue(exp["ok"])
            self.assertTrue(os.path.isfile(bundle_path))
            self.assertGreater(exp["file_count"], 5)

            # Verify-only passes
            p_ver = run_sot("import-bundle", "--bundle", bundle_path, "--verify-only", "--json")
            self.assertEqual(p_ver.returncode, 0, p_ver.stderr)
            ver = json.loads(p_ver.stdout)
            self.assertTrue(ver["ok"])
            self.assertTrue(ver["verified_only"])
            self.assertEqual(ver["bundle_hash"], exp["bundle_hash"])

            # Full import into a fresh directory passes strict validation & checkpoint verification
            dest = os.path.join(td, "mg_imported")
            p_imp = run_sot("import-bundle", "--bundle", bundle_path, "--dest", dest, "--json")
            self.assertEqual(p_imp.returncode, 0, p_imp.stderr)
            imp = json.loads(p_imp.stdout)
            self.assertTrue(imp["ok"])
            self.assertEqual(imp["head_event"], exp["head_event"])
            self.assertTrue(os.path.isfile(os.path.join(dest, "views", "index.json")))

            p_val = run_sot("--root", dest, "validate", "--strict", "--json")
            self.assertEqual(p_val.returncode, 0, p_val.stderr)
            p_cpv = run_sot("--root", dest, "checkpoint", "--verify", "--json")
            self.assertEqual(p_cpv.returncode, 0, p_cpv.stderr)
            self.assertTrue(json.loads(p_cpv.stdout)["ok"])

            # Tamper detection: corrupt a file inside the bundle -> must fail closed
            tampered = os.path.join(td, "tampered.tar.gz")
            with tarfile.open(bundle_path, "r:gz") as tin, tarfile.open(tampered, "w:gz") as tout:
                for m in tin.getmembers():
                    data = tin.extractfile(m).read()
                    if m.name == "manifest.json":
                        data = data + b" "
                    ti = tarfile.TarInfo(name=m.name)
                    ti.size = len(data)
                    tout.addfile(ti, io.BytesIO(data))
            p_bad = run_sot("import-bundle", "--bundle", tampered, "--verify-only", "--json")
            assert_rejected_result(self, p_bad, "RULE.bundle_integrity_failure_hash_byte_length_mismatch")
            self.assertIn("integrity failure", p_bad.stderr)

            # Path traversal rejection
            evil = os.path.join(td, "evil.tar.gz")
            with tarfile.open(evil, "w:gz") as tout:
                ti = tarfile.TarInfo(name="../escape.txt")
                ti.size = 4
                tout.addfile(ti, io.BytesIO(b"evil"))
            p_evil = run_sot("import-bundle", "--bundle", evil, "--verify-only", "--json")
            assert_rejected_result(self, p_evil, "RULE.path_traversal_bundle_member")
            self.assertIn("traversal", p_evil.stderr)




    def test_cold_start_onboarding_under_10kb(self):
        p = run_sot("discover")
        self.assertEqual(p.returncode, 0, p.stderr)
        disc_b = len(p.stdout.encode("utf-8"))
        man_b = os.path.getsize(os.path.join(HOUSE_ROOT, "manifest.json"))
        idx_b = os.path.getsize(os.path.join(HOUSE_ROOT, "views", "index.json"))
        total_b = disc_b + man_b + idx_b
        self.assertLess(
            total_b,
            10_000,
            f"Cold-start onboarding exceeded 10,000 B: total={total_b} B (discover={disc_b}, manifest={man_b}, index={idx_b})",
        )

    def test_declarative_cross_field_invariants_validate_and_simulate(self):
        # 1. Plugin invariant catches unsynced thermal_params.ci_r vs layers_outside_to_inside[2] at simulate time
        bad_patch = {
            "role": "energy_modeler",
            "rationale": "Test invariant rejection on unsynced CI layer",
            "evidence": [{"kind": "assumption", "ref": "unittest:inv-bad"}],
            "revisions": [{
                "subject": "assembly.wall.ext.cz2a",
                "data": {"thermal_params": {"ci_r": 12}},
            }],
        }
        p_bad = run_sot("simulate", "--patch", json.dumps(bad_patch))
        assert_rejected_result(self, p_bad, "GATE.declarative_invariant_violation")
        res_bad = json.loads(p_bad.stdout)
        self.assertFalse(res_bad["ok"])
        self.assertTrue(
            any("wall.ci_layer_matches_thermal_params" in e for e in res_bad["validation_errors"]),
            res_bad["validation_errors"],
        )

        # 2. Domain-agnostic manifest.json declarative invariant on an initialized store
        with tempfile.TemporaryDirectory() as td:
            dst = os.path.join(td, "inv-store")
            self.assertEqual(run_sot("init", dst, "--domain", "aerospace", "--json").returncode, 0)
            man_path = os.path.join(dst, "manifest.json")
            with open(man_path, encoding="utf-8") as mf:
                man = json.load(mf)
            man["invariants"] = [{
                "id": "tank.max_pressure_gte_operating",
                "severity": "error",
                "entity_kind": "system",
                "input_sets": "all",
                "assert": {"path": "max_pressure_bar", "op": "gte", "ref_path": "operating_pressure_bar"},
            }]
            with open(man_path, "w", encoding="utf-8") as mf:
                json.dump(man, mf, indent=2)

            # Create valid entity + input set
            p_ok = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "system.tank",
                "--role", "admin", "--kind", "system", "--title", "Propellant Tank",
                "--rationale", "Add propellant tank", "--evidence", "note:spec",
                "--data", json.dumps({"operating_pressure_bar": 30, "max_pressure_bar": 45}),
            )
            self.assertEqual(p_ok.returncode, 0, p_ok.stderr)
            p_is = run_sot(
                "--root", dst, "propose", "--type", "input_set.defined", "--subject", "flight-v1",
                "--role", "admin", "--rationale", "Define flight baseline", "--evidence", "note:flight",
                "--payload", json.dumps({"kind": "baseline", "extends": "baseline-v1", "members": "*", "overrides": {}}),
            )
            self.assertEqual(p_is.returncode, 0, p_is.stderr)
            self.assertEqual(run_sot("--root", dst, "validate", "--strict").returncode, 0)

            # Violating invariant via simulate fails closed
            sim_fail = run_sot(
                "--root", dst, "simulate", "--patch", json.dumps({
                    "role": "admin",
                    "base_input_set": "flight-v1",
                    "rationale": "Over-pressurize operating pressure above max",
                    "evidence": [{"kind": "assumption", "ref": "test:bad-pressure"}],
                    "revisions": [{"subject": "system.tank", "data": {"operating_pressure_bar": 60}}],
                }),
            )
            assert_rejected_result(self, sim_fail, "GATE.declarative_invariant_violation")
            sdoc = json.loads(sim_fail.stdout)
            self.assertTrue(any("tank.max_pressure_gte_operating" in e for e in sdoc["validation_errors"]))

    def test_mcp_push_flush_immediate_and_cross_process_subscription(self):
        import select
        with tempfile.TemporaryDirectory() as td:
            dst = os.path.join(td, "mcp-watch")
            self.assertEqual(run_sot("init", dst, "--json").returncode, 0)
            proc = subprocess.Popen(
                [sys.executable, os.path.join(ROOT, "sot.py"), "--root", dst, "mcp"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=0,
            )
            rx_buf = bytearray()

            def _send(obj):
                proc.stdin.write((json.dumps(obj) + "\n").encode("utf-8"))
                proc.stdin.flush()

            def _read_msg(timeout=3.0):
                import time as _time
                deadline = _time.monotonic() + timeout
                while True:
                    nl = rx_buf.find(b"\n")
                    if nl != -1:
                        raw = bytes(rx_buf[:nl])
                        del rx_buf[:nl + 1]
                        return json.loads(raw.decode("utf-8"))
                    rem = deadline - _time.monotonic()
                    if rem <= 0:
                        return None
                    r, _, _ = select.select([proc.stdout], [], [], rem)
                    if not r:
                        return None
                    chunk = os.read(proc.stdout.fileno(), 4096)
                    if not chunk:
                        return None
                    rx_buf.extend(chunk)

            try:
                _send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
                self.assertEqual(_read_msg()["id"], 1)
                _send({"jsonrpc": "2.0", "id": 2, "method": "resources/subscribe", "params": {"uri": "sot://index"}})
                self.assertEqual(_read_msg()["id"], 2)

                # 1. Immediate push flush after mutating tools/call WITHOUT sending another client request
                _send({
                    "jsonrpc": "2.0", "id": 3, "method": "tools/call",
                    "params": {
                        "name": "propose",
                        "arguments": {
                            "type": "entity.created",
                            "subject": "system.sensor",
                            "role": "admin",
                            "kind": "system",
                            "title": "IMU Sensor",
                            "rationale": "Add IMU",
                            "data": {"rate_hz": 200},
                            "evidence": ["note:imu"],
                        },
                    },
                })
                m1 = _read_msg(timeout=3.0)
                m2 = _read_msg(timeout=3.0)
                self.assertIsNotNone(m1)
                self.assertIsNotNone(m2, "Expected immediate notifications/resources/updated before next request")
                self.assertEqual(m1["id"], 3)
                self.assertFalse(m1["result"]["isError"], m1["result"])
                self.assertEqual(m2["method"], "notifications/resources/updated")
                self.assertEqual(m2["params"]["uri"], "sot://index")

                # 2. Cross-process write via external CLI triggers notification on idle MCP server
                p_ext = run_sot(
                    "--root", dst, "propose", "--type", "entity.revised", "--subject", "system.sensor",
                    "--role", "admin", "--rationale", "Bump IMU rate", "--evidence", "note:imu2",
                    "--data", json.dumps({"rate_hz": 400}),
                )
                self.assertEqual(p_ext.returncode, 0, p_ext.stderr)
                m3 = _read_msg(timeout=3.0)
                self.assertIsNotNone(m3, "Expected cross-process notifications/resources/updated on idle MCP server")
                self.assertEqual(m3["method"], "notifications/resources/updated")
                self.assertEqual(m3["params"]["uri"], "sot://index")
            finally:
                proc.stdin.close()
                proc.stdout.close()
                proc.stderr.close()
                proc.wait(timeout=3.0)

    def test_mcp_propose_default_status_and_structured_json_errors(self):
        import sot
        from sot_pkg.mcp_server import handle_mcp_message
        with tempfile.TemporaryDirectory() as td:
            dst = os.path.join(td, "mcp-err")
            self.assertEqual(run_sot("init", dst, "--json").returncode, 0)
            orig_root = sot.ROOT
            try:
                sot.set_root(dst)
                # Omitting status succeeds with default Preliminary
                resp_ok = handle_mcp_message({
                    "jsonrpc": "2.0", "id": 10, "method": "tools/call",
                    "params": {
                        "name": "propose",
                        "arguments": {
                            "type": "entity.created",
                            "subject": "system.radio",
                            "role": "admin",
                            "kind": "system",
                            "title": "Telemetry Radio",
                            "rationale": "Add radio",
                            "data": {"freq_mhz": 915},
                            "evidence": ["note:radio"],
                        },
                    },
                })
                self.assertFalse(resp_ok["result"]["isError"], resp_ok)
                ev = json.loads(resp_ok["result"]["content"][0]["text"])["event"]
                self.assertEqual(ev["status"], "Preliminary")
                self.assertEqual(ev["payload"]["title"], "Telemetry Radio")
                self.assertEqual(ev["payload"]["data"]["freq_mhz"], 915)

                # Failing call returns structured JSON error
                resp_err = handle_mcp_message({
                    "jsonrpc": "2.0", "id": 11, "method": "tools/call",
                    "params": {
                        "name": "propose",
                        "arguments": {
                            "type": "entity.created",
                            "subject": "system.radio",
                            "role": "admin",
                            "rationale": "Duplicate should fail",
                            "strict": True,
                            "evidence": [],
                        },
                    },
                })
                assert_rejected_result(self, resp_err["result"], "RULE.already_exists_use_type_entity_revised")
                err_doc = json.loads(resp_err["result"]["content"][0]["text"])
                self.assertFalse(err_doc["ok"])
                self.assertEqual(err_doc["tool"], "propose")
                self.assertIn("error", err_doc)
            finally:
                sot.set_root(orig_root)

    def test_cli_propose_ergonomics_members_star_and_init_hygiene(self):
        with tempfile.TemporaryDirectory() as td:
            dst = os.path.join(td, "clean-sot")
            p_init = run_sot("init", dst, "--domain", "satellites", "--json")
            self.assertEqual(p_init.returncode, 0, p_init.stderr)

            # Zero residential RBAC role leakage & zero house-sot $id in any schema
            with open(os.path.join(dst, "manifest.json"), encoding="utf-8") as mf:
                man = json.load(mf)
            for res_role in ("architect", "structural_engineer", "energy_modeler", "homeowner", "general_contractor", "inspector", "code_official"):
                self.assertNotIn(res_role, man["roles"])
            for fname in os.listdir(os.path.join(dst, "schemas")):
                if fname.endswith(".schema.json"):
                    with open(os.path.join(dst, "schemas", fname), encoding="utf-8") as sf:
                        sdoc = json.load(sf)
                    self.assertFalse(str(sdoc.get("$id", "")).startswith("house-sot/"), f"{fname} leaked house-sot $id")

            # CLI propose --strict rejects empty evidence
            p_strict = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "system.bus",
                "--role", "admin", "--kind", "system", "--title", "Power Bus",
                "--rationale", "Missing evidence", "--data", json.dumps({"v": 28}), "--strict",
            )
            assert_rejected_result(self, p_strict, "RULE.propose_strict_requires_least_one_evidence_entry")
            self.assertIn("evidence", p_strict.stderr)

            # CLI propose --data preserves --title and wraps payload.data; --data + --payload together rejected
            p_both = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "system.bus",
                "--role", "admin", "--rationale", "Conflict", "--data", "{}", "--payload", "{}",
            )
            assert_rejected_result(self, p_both, "RULE.pass_either_data_payload_not_both")

            p_bus = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "system.bus",
                "--role", "admin", "--kind", "system", "--title", "28V Power Bus",
                "--rationale", "Add power bus", "--evidence", "note:bus",
                "--data", json.dumps({"voltage_v": 28}),
            )
            self.assertEqual(p_bus.returncode, 0, p_bus.stderr)
            bus_ev = json.loads(p_bus.stdout)["event"]
            self.assertEqual(bus_ev["payload"]["title"], "28V Power Bus")
            self.assertEqual(bus_ev["payload"]["data"]["voltage_v"], 28)

            # input_set.defined with extends + members: "*" expands active entities for override validation
            p_star = run_sot(
                "--root", dst, "propose", "--type", "input_set.defined", "--subject", "orbit-v1",
                "--role", "admin", "--title", "Orbit Scenario v1", "--rationale", "Override newly added bus",
                "--evidence", "note:orbit",
                "--payload", json.dumps({
                    "kind": "scenario",
                    "extends": "baseline-v1",
                    "members": "*",
                    "overrides": {"system.bus": {"voltage_v": 32}},
                }),
            )
            self.assertEqual(p_star.returncode, 0, p_star.stderr)
            p_res = run_sot("--root", dst, "resolve", "orbit-v1")
            self.assertEqual(p_res.returncode, 0, p_res.stderr)
            self.assertEqual(json.loads(p_res.stdout)["entities"]["system.bus"]["data"]["voltage_v"], 32)

    def test_cycle35_cold_eyes_v4_fixes(self):
        """Cycle 35: simulate pre-validation, dynamic roles, Origin 403, domain-neutral init, contract polish."""
        import http.client
        import threading
        import sot
        from sot_pkg.mcp_http import make_http_server, read_only_violation
        from sot_pkg.plugins import available_evidence_kinds
        with tempfile.TemporaryDirectory() as td:
            d = os.path.join(td, "brew")
            self.assertEqual(run_sot("init", d, "--domain", "microbrew").returncode, 0)
            # P0: dict entities -> structured validation error, no traceback
            p = run_sot("--root", d, "simulate", "--patch", json.dumps({"role": "admin", "rationale": "x", "entities": {"a": 1}}))
            self.assertNotIn("Traceback", p.stderr)
            res = json.loads(p.stdout)
            self.assertTrue(res["pre_validation"] and not res["ok"])
            self.assertEqual(res["schema_errors"][0]["path"], "$.entities")
            # P0: generic init roles accepted by simulate; residential roles rejected on a neutral store
            patch = {"role": "admin", "rationale": "add fermenter",
                     "entities": [{"subject": "system.fermenter", "kind": "system", "title": "Fermenter",
                                   "data": {"v": 1}, "refs": ["project.brew"]}],
                     "issues": [{"id": "issue.seal", "action": "open", "summary": "check seal",
                                 "affects": ["system.fermenter"], "severity": "warning"}]}
            p = run_sot("--root", d, "simulate", "--commit", "--patch", json.dumps(patch))
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertTrue(json.loads(p.stdout)["committed"])
            p = run_sot("--root", d, "simulate", "--patch", json.dumps({"role": "homeowner", "rationale": "x"}))
            assert_rejected_result(self, p, "RULE.unknown_role_store_known_roles")
            self.assertIn("unknown role", p.stderr)
            self.assertEqual(run_sot("--root", d, "validate", "--strict").returncode, 0)
            # P2: lineage sees ref + issue-affects edges on a fresh init store; --since errors carry no export-delta prefix
            g = json.loads(run_sot("--root", d, "lineage", "system.fermenter").stdout)
            rels = {e["rel"] for e in g["edges"]}
            self.assertTrue({"ref", "affects"} <= rels, rels)
            p = run_sot("--root", d, "lineage", "system.fermenter", "--since", "bogus")
            assert_rejected_result(self, p, "RULE.unknown_since_event_hash")
            self.assertNotIn("export-delta", p.stderr)
            # P2: CLI context-pack is compact JSON within its byte budget
            out = run_sot("--root", d, "context-pack", "system.fermenter", "--budget", "300").stdout.strip()
            self.assertNotIn("\n", out)
            self.assertLessEqual(len(out.encode()), 300 * 4)
            # P1: init is domain-neutral (schemas, manifest, prompts); house keeps residential vocab via plugin
            blob = "".join(Path(d, "schemas", f).read_text(encoding="utf-8") for f in os.listdir(os.path.join(d, "schemas")))
            for word in ('"national_code"', '"code_citation"', '"wall"', '"architect"'):
                self.assertNotIn(word, blob)
            man = json.loads(Path(d, "manifest.json").read_text(encoding="utf-8"))
            self.assertNotIn("national_code", man["requirement_layers"])
            p = subprocess.run(SOT + ["--root", d, "mcp"], cwd=ROOT, capture_output=True, text=True,
                               input=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "prompts/list"}) + "\n")
            self.assertEqual([x["name"] for x in json.loads(p.stdout)["result"]["prompts"]], ["role-review"])
        self.assertNotIn("code_citation", sot.EVIDENCE_KINDS)
        self.assertNotIn("wall", sot.ENTITY_KINDS)
        self.assertIn("code_citation", available_evidence_kinds())
        man = json.loads(Path(HOUSE_ROOT, "manifest.json").read_text(encoding="utf-8"))
        for k in ("context-pack", "lineage", "export-delta", "import-delta", "sync", "mcp --http"):
            self.assertIn(k, man["supporting_commands"])
        # P2: read-only allows propose dry-run only
        call = lambda a: {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "propose", "arguments": a}}
        self.assertIsNone(read_only_violation(call({"dry_run": True})))
        self.assertIsNotNone(read_only_violation(call({})))
        # P1: non-loopback Origin -> 403 even with a valid token, unless allowlisted
        srv = make_http_server("127.0.0.1", 0, token="t0k", poll_interval=0.05)
        ok_srv = make_http_server("127.0.0.1", 0, token="t0k", poll_interval=0.05, allow_origins=["https://app.example/"])
        for s in (srv, ok_srv):
            threading.Thread(target=s.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        try:
            def get(port, origin, path="/health"):
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                c.request("GET", path, headers={"Origin": origin, "Authorization": "Bearer t0k"})
                code = c.getresponse().status
                c.close()
                return code
            self.assertEqual(get(srv.server_address[1], "http://evil.example"), 403)
            self.assertEqual(get(srv.server_address[1], "http://evil.example", "/mcp/events"), 403)
            self.assertEqual(get(srv.server_address[1], "http://127.0.0.1:9"), 200)
            self.assertEqual(get(ok_srv.server_address[1], "https://app.example"), 200)
            self.assertEqual(get(ok_srv.server_address[1], "http://evil.example"), 403)
        finally:
            for s in (srv, ok_srv):
                s.shutdown()
                s.server_close()



    def test_cycle36_gap83_shared_store_vocabulary_zero_leak_and_roundtrip(self):
        """GAP-83: single shared store-vocabulary lookup emits zero house leaks on init stores & passes full round-trip."""
        with tempfile.TemporaryDirectory() as td:
            d = os.path.join(td, "aero")
            p_init = run_sot("init", d, "--domain", "aerospace", "--name", "aero-sot", "--json")
            self.assertEqual(p_init.returncode, 0, p_init.stderr)

            # 1. schema --full --json must leak zero house roles or residential requirement layers
            p_sch = run_sot("--root", d, "schema", "--full", "--json")
            self.assertEqual(p_sch.returncode, 0, p_sch.stderr)
            raw_sch = p_sch.stdout
            leaked_roles = (
                "architect", "homeowner", "inspector", "general_contractor",
                "structural_engineer", "energy_modeler", "code_official",
            )
            leaked_layers = ("national_code", "state_local")
            for term in leaked_roles + leaked_layers:
                self.assertNotIn(term, raw_sch, f"schema --json leaked house term {term!r}")

            sch_doc = json.loads(raw_sch)
            expected_roles = ["admin", "contributor", "reviewer", "observer", "system"]
            role_enums = [
                t["inputSchema"]["properties"]["role"]["enum"]
                for t in sch_doc["mcp_tools"]
                if "enum" in t.get("inputSchema", {}).get("properties", {}).get("role", {})
            ]
            self.assertTrue(role_enums, "expected MCP tools with role enum")
            for enum in role_enums:
                self.assertEqual(enum, expected_roles)

            # Copied schemas (including prose descriptions) must also be free of residential terms
            for fname in os.listdir(os.path.join(d, "schemas")):
                txt = Path(d, "schemas", fname).read_text(encoding="utf-8")
                for term in leaked_roles + leaked_layers:
                    self.assertNotIn(term, txt, f"schemas/{fname} leaked {term!r}")

            # 2. Undeclared residential role fails closed via shared check_role()
            p_bad = run_sot(
                "--root", d, "propose", "--type", "entity.created",
                "--subject", "system.avionics", "--role", "architect",
                "--kind", "system", "--title", "Avionics",
                "--rationale", "should reject", "--data", "{}",
            )
            assert_rejected_result(self, p_bad, "RULE.unknown_role_known_roles")
            self.assertIn("unknown role 'architect'", p_bad.stderr)
            self.assertIn("admin", p_bad.stderr)

            # 3. Round-trip propose (entity + neutral layered requirement) + simulate --commit + default-role lease + validate --strict
            p_ent = run_sot(
                "--root", d, "propose", "--type", "entity.created",
                "--subject", "system.avionics", "--role", "admin",
                "--kind", "system", "--title", "Flight Avionics Bus",
                "--rationale", "Add avionics bus", "--evidence", "note:icd-1",
                "--data", json.dumps({"voltage_v": 28, "mass_kg": 4.2}),
            )
            self.assertEqual(p_ent.returncode, 0, p_ent.stderr)

            req_data = {
                "applies_to": ["system.avionics"],
                "parameters": {"voltage_v": {"direction": "min", "unit": "V", "description": "Min bus voltage"}},
                "layers": [
                    {"layer": "regulatory", "status": "Verified", "source": "MIL-STD-704F",
                     "claims": {"voltage_v": {"value": 24, "display": ">=24V"}},
                     "provenance": {"role": "admin", "actor": "admin.test", "timestamp": "2026-12-28T00:00:00Z",
                                    "rationale": "Regulatory floor", "evidence": [{"kind": "standard", "ref": "MIL-STD-704F"}]}},
                    {"layer": "owner", "status": "Preliminary", "source": "Mission spec",
                     "claims": {"voltage_v": {"value": 28, "display": ">=28V"}},
                     "provenance": {"role": "admin", "actor": "admin.test", "timestamp": "2026-12-28T00:00:00Z",
                                    "rationale": "Mission nominal", "evidence": [{"kind": "document", "ref": "mission-spec"}]}},
                ],
            }
            p_req = run_sot(
                "--root", d, "propose", "--type", "requirement.defined",
                "--subject", "requirement.avionics.power", "--role", "admin",
                "--title", "Avionics Power Requirements",
                "--rationale", "Define regulatory + owner layers", "--evidence", "standard:MIL-STD-704F",
                "--data", json.dumps(req_data),
            )
            self.assertEqual(p_req.returncode, 0, p_req.stderr)

            sim_patch = {
                "role": "contributor",
                "rationale": "Revise avionics mass via simulate",
                "evidence": [{"kind": "document", "ref": "mass-budget"}],
                "revisions": [{"subject": "system.avionics", "data": {"mass_kg": 4.5}}],
            }
            p_sim = run_sot("--root", d, "simulate", "--patch", json.dumps(sim_patch), "--commit")
            self.assertEqual(p_sim.returncode, 0, p_sim.stderr + p_sim.stdout)
            self.assertTrue(json.loads(p_sim.stdout)["committed"])

            # Lease without --role should default to store's first role ('admin'), never 'architect'
            p_ls = run_sot("--root", d, "lease", "--subject", "system.avionics", "--actor", "agent.aero", "--purpose", "review", "--json")
            self.assertEqual(p_ls.returncode, 0, p_ls.stderr)
            self.assertEqual(json.loads(p_ls.stdout)["role"], "admin")

            p_val = run_sot("--root", d, "validate", "--strict", "--json")
            self.assertEqual(p_val.returncode, 0, p_val.stderr + p_val.stdout)
            vdoc = json.loads(p_val.stdout)
            self.assertTrue(vdoc["ok"])
            self.assertEqual(vdoc["errors"], [])
            self.assertEqual(vdoc["warnings"], [])


    def test_cycle37_gap84_post_init_custom_roles_layers(self):
        """GAP-84: roles/layers added to manifest.json after init validate dynamically; unknown roles are least-privilege."""
        with tempfile.TemporaryDirectory() as td:
            d = os.path.join(td, "flight")
            self.assertEqual(run_sot("init", d, "--domain", "aerospace", "--json").returncode, 0)
            mp = os.path.join(d, "manifest.json")
            m = json.loads(Path(mp).read_text(encoding="utf-8"))
            m["roles"] = m["roles"] + ["flight_director", "external_auditor"]
            m["requirement_layers"] = m["requirement_layers"] + ["faa_reg"]
            m["role_permissions"] = {"flight_director": ["discover", "read", "propose", "bind-calc", "view", "verify"]}
            Path(mp).write_text(json.dumps(m, indent=2), encoding="utf-8")
            sch = json.loads(run_sot("--root", d, "schema", "--full", "--json").stdout)
            caps = sch["store_capabilities"]
            self.assertIn("faa_reg", caps["requirement_layers"])
            self.assertIn("flight_director", caps["roles"])
            self.assertIn("external_auditor", sch["mcp_tools"][0]["inputSchema"]["properties"]["role"]["enum"])
            import sot as _sot
            from sot_pkg import core as _core
            perms = _core.store_permissions(root=d)
            self.assertEqual(perms["external_auditor"], {"discover", "read", "view"})
            self.assertIn("verify", perms["flight_director"])
            self.assertIsNotNone(_sot)
            ok = run_sot("--root", d, "propose", "--type", "entity.created", "--subject", "system.gnc",
                         "--role", "flight_director", "--kind", "system", "--title", "GNC",
                         "--rationale", "custom role write", "--evidence", "note:icd", "--data", json.dumps({"mass_kg": 3}))
            self.assertEqual(ok.returncode, 0, ok.stderr)
            bad = run_sot("--root", d, "propose", "--type", "entity.created", "--subject", "system.x",
                          "--role", "external_auditor", "--kind", "system", "--title", "X",
                          "--rationale", "observer cannot propose", "--evidence", "note:x", "--data", "{}")
            assert_rejected_result(self, bad, "RULE.role_not_permitted")
            req = {"applies_to": ["system.gnc"],
                   "parameters": {"mass_kg": {"direction": "max", "unit": "kg", "description": "Max mass"}},
                   "layers": [{"layer": "faa_reg", "status": "Preliminary", "source": "14 CFR",
                               "claims": {"mass_kg": {"value": 5, "display": "<=5kg"}},
                               "provenance": {"role": "flight_director", "actor": "fd.test", "timestamp": "2026-12-28T00:00:00Z",
                                              "rationale": "FAA layer", "evidence": [{"kind": "standard", "ref": "14 CFR"}]}}]}
            pr = run_sot("--root", d, "propose", "--type", "requirement.defined", "--subject", "requirement.gnc.mass",
                         "--role", "flight_director", "--title", "GNC mass", "--rationale", "custom layer",
                         "--evidence", "standard:14CFR", "--data", json.dumps(req))
            self.assertEqual(pr.returncode, 0, pr.stderr)
            sim = {"role": "flight_director", "rationale": "simulate custom role",
                   "evidence": [{"kind": "document", "ref": "mass-budget"}],
                   "revisions": [{"subject": "system.gnc", "data": {"mass_kg": 3.5}}]}
            ps = run_sot("--root", d, "simulate", "--patch", json.dumps(sim), "--commit")
            self.assertEqual(ps.returncode, 0, ps.stderr + ps.stdout)
            pv = run_sot("--root", d, "validate", "--strict", "--json")
            self.assertEqual(pv.returncode, 0, pv.stdout)
            kinds = json.loads(Path(d, "schemas", "simulate.schema.json").read_text())["properties"]["new_input_set"]["properties"]["kind"]["enum"]
            self.assertNotIn("permit_basis", kinds)
            self.assertNotIn("value_engineering", kinds)

    def test_cycle37_revised_payload_keeps_refs_tags_title_and_issue_affects_validated(self):
        """entity.revised --payload preserves title/refs/tags; issue.raised affects must reference existing ids."""
        with tempfile.TemporaryDirectory() as td:
            d = os.path.join(td, "s")
            self.assertEqual(run_sot("init", d, "--json").returncode, 0)
            for sid in ("system.a", "system.b"):
                p = run_sot("--root", d, "propose", "--type", "entity.created", "--subject", sid, "--role", "admin",
                            "--kind", "system", "--title", sid, "--rationale", "seed", "--evidence", "note:s", "--data", "{}")
                self.assertEqual(p.returncode, 0, p.stderr)
            pay = {"data": {"mass_kg": 2}, "title": "System A rev", "refs": ["system.b"], "tags": ["flight"]}
            p = run_sot("--root", d, "propose", "--type", "entity.revised", "--subject", "system.a", "--role", "admin",
                        "--rationale", "revise", "--evidence", "note:r", "--payload", json.dumps(pay))
            self.assertEqual(p.returncode, 0, p.stderr)
            ent = json.loads(Path(d, "entities", "system.a.json").read_text(encoding="utf-8"))
            self.assertEqual(ent["title"], "System A rev")
            self.assertEqual(ent["refs"], ["system.b"])
            self.assertEqual(ent["tags"], ["flight"])
            self.assertEqual(ent["data"]["mass_kg"], 2)
            bad = run_sot("--root", d, "propose", "--type", "issue.raised", "--subject", "issue.ghost", "--role", "admin",
                          "--rationale", "ghost", "--evidence", "note:g",
                          "--payload", json.dumps({"summary": "ghost", "severity": "warning", "affects": ["system.nope"]}))
            assert_rejected_result(self, bad, "RULE.issue_affects_unknown_target")
            self.assertIn("affects unknown target system.nope", bad.stderr + bad.stdout)
            good = run_sot("--root", d, "propose", "--type", "issue.raised", "--subject", "issue.real", "--role", "admin",
                           "--rationale", "real", "--evidence", "note:g",
                           "--payload", json.dumps({"summary": "real", "severity": "warning", "affects": ["system.a"]}))
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertEqual(run_sot("--root", d, "validate", "--strict").returncode, 0)

if __name__ == "__main__":
    unittest.main()
