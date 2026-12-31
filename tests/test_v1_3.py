"""Unit tests for Agent-SoT v1.3.0: O(delta) propose/simulate/materialize, set_root() cache preservation, and conservative disjoint-entity sync --rebase."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import sot


try:  # noqa: E402
    from tests.rejection_helpers import assertRejected, assert_rejected_result
except ModuleNotFoundError as _test_import_error:
    if _test_import_error.name not in ('tests', 'tests.rejection_helpers'):
        raise
    from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def _free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _run_cli(args, store_root):
    env = dict(os.environ, SOT_ROOT=store_root)
    return subprocess.run(
        [sys.executable, os.path.join(ROOT, "sot.py")] + args,
        capture_output=True, text=True, env=env, cwd=ROOT,
    )


def _wait_health(port, timeout=10.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=0.5) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.05)
    return False


class TestV13ScaleAndRebase(unittest.TestCase):
    def _clone_microgrid(self, td, name="mg"):
        dst = os.path.join(td, name)
        shutil.copytree(os.path.join(ROOT, "fixtures", "microgrid"), dst)
        return dst

    def test_set_root_preserves_cache_on_same_path(self):
        orig_root = sot.ROOT
        try:
            with tempfile.TemporaryDirectory() as td:
                a = self._clone_microgrid(td, "a")
                b = self._clone_microgrid(td, "b")
                sot.set_root(a)
                sot.invalidate_state_cache()
                s0 = sot.state_cache_stats()
                st1 = sot.cached_state()
                s1 = sot.state_cache_stats()
                self.assertEqual(s1["misses"], s0["misses"] + 1)

                # Calling set_root with the same path (including unnormalized) preserves cache
                sot.set_root(a + os.sep + ".")
                st2 = sot.cached_state()
                s2 = sot.state_cache_stats()
                self.assertIs(st1, st2)
                self.assertEqual(s2["misses"], s1["misses"])
                self.assertEqual(s2["hits"], s1["hits"] + 1)

                # Switching to a different root invalidates cache
                sot.set_root(b)
                self.assertIsNone(sot.state_cache_stats()["cached_log"])
                sot.cached_state()
                s3 = sot.state_cache_stats()
                self.assertEqual(s3["misses"], s2["misses"] + 1)
        finally:
            sot.set_root(orig_root)

    def test_odelta_propose_parity_and_rejection_no_cache_poison(self):
        orig_root = sot.ROOT
        try:
            with tempfile.TemporaryDirectory() as td:
                dst = self._clone_microgrid(td)
                sot.set_root(dst)
                sot.invalidate_state_cache()
                st0 = sot.cached_state()
                s0 = sot.state_cache_stats()
                orig_head = st0["head_hash"]

                # Add a floor requirement with predicate on system.microgrid
                req_ev = {
                    "type": "requirement.defined",
                    "subject": "requirement.min_voltage",
                    "actor": "architect.agent",
                    "role": "architect",
                    "status": "Preliminary",
                    "rationale": "Enforce minimum bus voltage",
                    "evidence": [{"kind": "standard", "ref": "IEEE-1547"}],
                    "parents": [],
                    "input_set": None,
                    "payload": {
                        "kind": "requirement",
                        "title": "Minimum bus voltage",
                        "data": {
                            "target": "system.microgrid",
                            "constraints": [{"field": "bus_voltage_v", "op": ">=", "value": 400}],
                            "layers": [{
                                "layer": "national_code",
                                "value": 400,
                                "unit": "V",
                                "direction": "min",
                                "provenance": {
                                    "role": "architect",
                                    "actor": "architect.agent",
                                    "timestamp": sot.now_iso(),
                                    "rationale": "Grid code minimum",
                                    "evidence": [{"kind": "standard", "ref": "IEEE-1547"}],
                                },
                            }],
                        },
                    },
                }
                sot.append_event(req_ev)
                s1 = sot.state_cache_stats()
                self.assertEqual(s1["misses"], s0["misses"])
                self.assertEqual(s1["incremental_hits"], s0["incremental_hits"] + 1)

                # Valid O(delta) revise via cmd_propose
                r_ok = _run_cli([
                    "propose", "--type", "entity.revised", "--subject", "system.microgrid",
                    "--role", "architect", "--rationale", "Set valid bus voltage",
                    "--evidence", "statement:test", "--data", '{"bus_voltage_v": 480}',
                ], dst)
                self.assertEqual(r_ok.returncode, 0, r_ok.stderr)

                # Refresh cache in-process, then attempt a violating revise that must fail closed
                st_before_bad = sot.cached_state()
                head_before_bad = st_before_bad["head_hash"]
                ver_before_bad = st_before_bad["entities"]["system.microgrid"]["version"]

                from sot_pkg.predicates import RequirementViolationError
                class _Args:
                    type = "entity.revised"
                    subject = "system.microgrid"
                    role = "architect"
                    actor = "architect.agent"
                    status = "Preliminary"
                    rationale = "Invalid low voltage"
                    evidence = ["statement:bad"]
                    parents = []
                    input_set = None
                    data = '{"bus_voltage_v": 120}'
                    payload = None
                    kind = None
                    title = None
                    dry_run = False
                    strict = False
                    respect_leases = False
                    expected_head = None
                    expected_subject_version = None
                    inherit_bindings = False

                with assertRejected(self, "GATE.requirement_violation", exc_type=RequirementViolationError):
                    sot.cmd_propose(_Args())

                # Cache must be completely untouched
                st_after_bad = sot.cached_state()
                self.assertEqual(st_after_bad["head_hash"], head_before_bad)
                self.assertEqual(st_after_bad["entities"]["system.microgrid"]["version"], ver_before_bad)
                self.assertEqual(st_after_bad["entities"]["system.microgrid"]["data"]["bus_voltage_v"], 480)

                # Bit-for-bit parity with full replay(load_events())
                full_st = sot.replay(sot.load_events())
                self.assertEqual(sot.compute_state_hash(st_after_bad), sot.compute_state_hash(full_st))
                self.assertNotEqual(st_after_bad["head_hash"], orig_head)
        finally:
            sot.set_root(orig_root)

    def test_odelta_simulate_and_materialize_cache_integrity(self):
        orig_root = sot.ROOT
        try:
            with tempfile.TemporaryDirectory() as td:
                dst = self._clone_microgrid(td)
                sot.set_root(dst)
                sot.invalidate_state_cache()
                st0 = sot.cached_state()
                s0 = sot.state_cache_stats()
                orig_hash = sot.compute_state_hash(st0)

                # Dry-run simulate must use cache (0 misses) and NOT mutate cached state
                patch = {
                    "role": "architect",
                    "rationale": "Counterfactual capacity tweak",
                    "revisions": [{"subject": "system.microgrid", "data": {"sim_probe": 999}}],
                }
                sim_dry = sot.run_simulate(patch, commit=False)
                self.assertTrue(sim_dry["ok"])
                self.assertFalse(sim_dry["committed"])
                s1 = sot.state_cache_stats()
                self.assertEqual(s1["misses"], s0["misses"])
                self.assertNotIn("sim_probe", sot.cached_state()["entities"]["system.microgrid"]["data"])
                self.assertEqual(sot.compute_state_hash(sot.cached_state()), orig_hash)

                # Commit simulate must advance cache and match full replay bit-for-bit
                sim_com = sot.run_simulate(patch, commit=True)
                self.assertTrue(sim_com["ok"])
                self.assertTrue(sim_com["committed"])
                s2 = sot.state_cache_stats()
                self.assertEqual(s2["misses"], s0["misses"])
                self.assertEqual(sot.cached_state()["entities"]["system.microgrid"]["data"]["sim_probe"], 999)
                self.assertEqual(
                    sot.compute_state_hash(sot.cached_state()),
                    sot.compute_state_hash(sot.replay(sot.load_events())),
                )

                # cmd_materialize must use cached_state() with 0 misses
                class _MatArgs:
                    pass
                s_pre_mat = sot.state_cache_stats()
                sot.cmd_materialize(_MatArgs())
                s_post_mat = sot.state_cache_stats()
                self.assertEqual(s_post_mat["misses"], s_pre_mat["misses"])
                self.assertGreater(s_post_mat["hits"], s_pre_mat["hits"])
        finally:
            sot.set_root(orig_root)

    def test_import_delta_rebase_disjoint_and_fail_closed_cases(self):
        with tempfile.TemporaryDirectory() as td:
            a = self._clone_microgrid(td, "store_a")
            b = self._clone_microgrid(td, "store_b")

            # Add two independent entities in both stores from common ancestor
            for ent in ("system.branch_a", "system.branch_b"):
                r = _run_cli([
                    "propose", "--type", "entity.created", "--subject", ent, "--kind", "system",
                    "--role", "architect", "--rationale", f"Create {ent}", "--evidence", "statement:init",
                    "--data", '{"value": 1}',
                ], a)
                self.assertEqual(r.returncode, 0, r.stderr)
            shutil.rmtree(b)
            shutil.copytree(a, b)

            # Record common ancestor event id
            anc_id = json.loads(_run_cli(["discover", "--json"], a).stdout)["head_event"]

            # Store A edits system.branch_a; Store B edits system.branch_b (disjoint!)
            self.assertEqual(_run_cli([
                "propose", "--type", "entity.revised", "--subject", "system.branch_a",
                "--role", "architect", "--rationale", "A edit", "--evidence", "statement:a",
                "--data", '{"value": 10}',
            ], a).returncode, 0)
            self.assertEqual(_run_cli([
                "propose", "--type", "entity.revised", "--subject", "system.branch_b",
                "--role", "architect", "--rationale", "B edit", "--evidence", "statement:b",
                "--data", '{"value": 20}',
            ], b).returncode, 0)

            delta_a = _run_cli(["export-delta", "--since", anc_id], a).stdout
            b_log_before = sot.core._read_jsonl_file(os.path.join(b, "events", "events.jsonl"))

            # 1. Default import-delta (no --rebase) MUST fail closed with rc=3 delta_conflict
            r_def = _run_cli(["import-delta", "--delta", delta_a], b)
            assert_rejected_result(self, r_def, "GATE.delta_conflict", expected_exit=3)
            self.assertEqual(json.loads(r_def.stderr)["error"], "delta_conflict")
            self.assertEqual(sot.core._read_jsonl_file(os.path.join(b, "events", "events.jsonl")), b_log_before)

            # 2. Dry-run --rebase verifies cleanly without mutating log
            r_dry = _run_cli(["import-delta", "--delta", delta_a, "--rebase", "--dry-run"], b)
            self.assertEqual(r_dry.returncode, 0, r_dry.stderr)
            self.assertEqual(json.loads(r_dry.stdout)["status"], "verified_rebase")
            self.assertEqual(sot.core._read_jsonl_file(os.path.join(b, "events", "events.jsonl")), b_log_before)

            # 3. Live --rebase merges disjoint edits cleanly and passes validate --strict
            r_rb = _run_cli(["import-delta", "--delta", delta_a, "--rebase"], b)
            self.assertEqual(r_rb.returncode, 0, r_rb.stderr)
            rb_doc = json.loads(r_rb.stdout)
            self.assertEqual(rb_doc["status"], "rebased")
            self.assertEqual(rb_doc["applied"], 1)
            self.assertEqual(rb_doc["rebased_local_events"], 1)

            r_val = _run_cli(["validate", "--strict"], b)
            self.assertEqual(r_val.returncode, 0, r_val.stdout + r_val.stderr)
            ent_a = json.loads(_run_cli(["read", "system.branch_a", "--role", "architect", "--purpose", "verify"], b).stdout)
            ent_b = json.loads(_run_cli(["read", "system.branch_b", "--role", "architect", "--purpose", "verify"], b).stdout)
            self.assertEqual(ent_a["result"]["data"]["value"], 10)
            self.assertEqual(ent_b["result"]["data"]["value"], 20)

            # 4. Same-entity divergence MUST fail closed with rc=3 rebase_conflict and zero mutation
            c1 = self._clone_microgrid(td, "same_1")
            c2 = self._clone_microgrid(td, "same_2")
            anc2 = json.loads(_run_cli(["discover", "--json"], c1).stdout)["head_event"]
            self.assertEqual(_run_cli([
                "propose", "--type", "entity.revised", "--subject", "system.microgrid",
                "--role", "architect", "--rationale", "c1 edit", "--evidence", "statement:c1",
                "--data", '{"tag": "c1"}',
            ], c1).returncode, 0)
            self.assertEqual(_run_cli([
                "propose", "--type", "entity.revised", "--subject", "system.microgrid",
                "--role", "architect", "--rationale", "c2 edit", "--evidence", "statement:c2",
                "--data", '{"tag": "c2"}',
            ], c2).returncode, 0)
            delta_c1 = _run_cli(["export-delta", "--since", anc2], c1).stdout
            c2_log_before = sot.core._read_jsonl_file(os.path.join(c2, "events", "events.jsonl"))
            r_same = _run_cli(["import-delta", "--delta", delta_c1, "--rebase"], c2)
            assert_rejected_result(self, r_same, "GATE.rebase_conflict", expected_exit=3)
            err_same = json.loads(r_same.stderr)
            self.assertEqual(err_same["error"], "rebase_conflict")
            self.assertTrue(any("system.microgrid" in c for c in err_same["conflicts"]))
            self.assertEqual(sot.core._read_jsonl_file(os.path.join(c2, "events", "events.jsonl")), c2_log_before)

            # 5. Global/requirement event divergence MUST fail closed with rc=3 rebase_conflict
            g1 = self._clone_microgrid(td, "glob_1")
            g2 = self._clone_microgrid(td, "glob_2")
            anc3 = json.loads(_run_cli(["discover", "--json"], g1).stdout)["head_event"]
            self.assertEqual(_run_cli([
                "propose", "--type", "requirement.defined", "--subject", "requirement.new_policy",
                "--role", "architect", "--rationale", "policy add", "--evidence", "statement:pol",
                "--data", '{"layers": []}',
            ], g1).returncode, 0)
            self.assertEqual(_run_cli([
                "propose", "--type", "entity.revised", "--subject", "system.microgrid",
                "--role", "architect", "--rationale", "g2 edit", "--evidence", "statement:g2",
                "--data", '{"tag": "g2"}',
            ], g2).returncode, 0)
            delta_g1 = _run_cli(["export-delta", "--since", anc3], g1).stdout
            g2_log_before = sot.core._read_jsonl_file(os.path.join(g2, "events", "events.jsonl"))
            r_glob = _run_cli(["import-delta", "--delta", delta_g1, "--rebase"], g2)
            assert_rejected_result(self, r_glob, "GATE.rebase_conflict", expected_exit=3)
            self.assertEqual(json.loads(r_glob.stderr)["error"], "rebase_conflict")
            self.assertEqual(sot.core._read_jsonl_file(os.path.join(g2, "events", "events.jsonl")), g2_log_before)

    def test_http_sync_pull_and_push_rebase(self):
        with tempfile.TemporaryDirectory() as td:
            a = self._clone_microgrid(td, "http_a")
            for ent in ("system.left", "system.right"):
                self.assertEqual(_run_cli([
                    "propose", "--type", "entity.created", "--subject", ent, "--kind", "system",
                    "--role", "architect", "--rationale", f"Create {ent}", "--evidence", "statement:init",
                    "--data", '{"v": 0}',
                ], a).returncode, 0)
            b = os.path.join(td, "http_b")
            shutil.copytree(a, b)

            # Diverge disjointly
            self.assertEqual(_run_cli([
                "propose", "--type", "entity.revised", "--subject", "system.left",
                "--role", "architect", "--rationale", "A left", "--evidence", "statement:a",
                "--data", '{"v": 11}',
            ], a).returncode, 0)
            self.assertEqual(_run_cli([
                "propose", "--type", "entity.revised", "--subject", "system.right",
                "--role", "architect", "--rationale", "B right", "--evidence", "statement:b",
                "--data", '{"v": 22}',
            ], b).returncode, 0)

            port = _free_port()
            proc = subprocess.Popen(
                [sys.executable, os.path.join(ROOT, "sot.py"), "mcp", "--http", f"127.0.0.1:{port}"],
                env=dict(os.environ, SOT_ROOT=a),
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=ROOT,
            )
            try:
                self.assertTrue(_wait_health(port), "HTTP MCP server failed to start")
                url = f"http://127.0.0.1:{port}/mcp"

                # Without --rebase: fail closed rc=3
                r_fail = _run_cli(["sync", "--pull", url], b)
                assert_rejected_result(self, r_fail, "GATE.delta_conflict", expected_exit=3)

                # With --push --rebase: pulls & rebases B onto A, then pushes rebased event to A!
                r_push = _run_cli(["sync", "--push", url, "--rebase"], b)
                self.assertEqual(r_push.returncode, 0, r_push.stderr)
                pdoc = json.loads(r_push.stdout)
                self.assertTrue(pdoc["rebased_before_push"])
                self.assertEqual(pdoc["applied"], 1)

                # Both stores now have identical @head hash and pass validate --strict
                da = json.loads(_run_cli(["discover", "--json"], a).stdout)
                db = json.loads(_run_cli(["discover", "--json"], b).stdout)
                self.assertEqual(da["log_head"], db["log_head"])
                self.assertEqual(_run_cli(["validate", "--strict"], a).returncode, 0)
                self.assertEqual(_run_cli(["validate", "--strict"], b).returncode, 0)
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                if proc.stdout:
                    proc.stdout.close()
                if proc.stderr:
                    proc.stderr.close()


if __name__ == "__main__":
    unittest.main()
