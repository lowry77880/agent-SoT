"""Tests for agent-SoT v2.0.0-alpha.2 (Increment 2):
- Pivot 2: Coexisting lifecycle stages, per-stage provenance, governed governing-stage switch,
  stage-targeted requirements & calcs, divergence review items, compact read/context-pack/view/diff, MCP.
- Pivot 3: Bi-temporal facts (effective_at / effective_until), --as-of recorded replay,
  --effective-at valid-time slice, late-arriving backdated facts without rewriting history.
- S2 groundwork: Instrument calibration validity windows & retroactive calibration.drift_discovered.
- Preflight: may-write CLI + MCP (allowed / needs_change_request / denied).
- Backward compatibility: v1 stores completely unchanged.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOT_PY = os.path.join(REPO, "sot.py")
sys.path.insert(0, REPO)

import sot_pkg as sot  # noqa: E402


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_cli(store_root, *args, check=False):
    env = dict(os.environ, SOT_ROOT=store_root)
    proc = subprocess.run(
        [sys.executable, SOT_PY, *args],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
    )
    if check and proc.returncode != 0:
        raise AssertionError(
            f"CLI failed ({proc.returncode}): {' '.join(args)}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def init_test_store(tmp, manifest_patch=None):
    store = os.path.join(tmp, "store")
    run_cli(store, "init", store, "--name", "test-v2a2", "--domain", "process", check=True)
    if manifest_patch:
        mp = os.path.join(store, "manifest.json")
        with open(mp, "r", encoding="utf-8") as f:
            m = json.load(f)
        m.update(manifest_patch)
        with open(mp, "w", encoding="utf-8") as f:
            json.dump(m, f, indent=2)
    return store


class TestLifecycleStagesUnit(unittest.TestCase):
    def test_01_stage_envelope_disjoint_from_quantity(self):
        qty = {"v": 10.0, "unit": "mm", "tol": {"abs": 0.2}}
        env = {
            "governing": "design",
            "stages": {
                "design": qty,
                "as_built": {"v": 9.6, "unit": "mm"},
            },
        }
        self.assertTrue(sot.is_quantity(qty))
        self.assertFalse(sot.is_stage_envelope(qty))
        self.assertTrue(sot.is_stage_envelope(env))
        self.assertFalse(sot.is_quantity(env))
        ok, val, stg, _ = sot.unwrap_stage_value(env)
        self.assertTrue(ok)
        self.assertEqual(stg, "design")
        self.assertEqual(val["v"], 10.0)
        ok2, val2, stg2, _ = sot.unwrap_stage_value(env, stage="as_built")
        self.assertTrue(ok2)
        self.assertEqual(stg2, "as_built")
        self.assertEqual(val2["v"], 9.6)

    def test_08_stages_compose_with_quantities_and_tolerance(self):
        # Mix mm and inches across stages; 0.3937 in ~= 10.0 mm
        env = {
            "governing": "design",
            "stages": {
                "design": {"v": 10.0, "unit": "mm", "tol": {"abs": 0.2}},
                "purchased": {"v": 0.3937, "unit": "in"},
                "as_built": {"v": 0.378, "unit": "in"},  # ~9.601 mm -> diverges by ~0.4 mm > 0.2 mm
            },
        }
        st = {"entities": {"assembly.pipe": {"id": "assembly.pipe", "kind": "assembly", "data": {"wall_thickness": env}}}, "units": {}}
        divs = sot.check_stage_divergence(st)
        self.assertEqual(len(divs), 1)
        self.assertEqual(divs[0]["divergent_stage"], "as_built")
        self.assertEqual(divs[0]["reference_stage"], "design")
        # Predicate check against governing passes (>= 9.7 mm with tol 0.2 -> worst-case 9.8 >= 9.7)
        from sot_pkg.predicates import get_dotted
        found, v_gov = get_dotted({"wall_thickness": env}, "wall_thickness")
        self.assertTrue(found)
        res_gov = sot.eval_quantity_predicate(v_gov, ">=", {"v": 9.7, "unit": "mm"})
        self.assertEqual(res_gov["status"], "pass")
        # Predicate check against as_built fails (9.601 < 9.7)
        found_ab, v_ab = get_dotted({"wall_thickness": env}, "wall_thickness@as_built")
        self.assertTrue(found_ab)
        res_ab = sot.eval_quantity_predicate(v_ab, ">=", {"v": 9.7, "unit": "mm"})
        self.assertEqual(res_ab["status"], "fail")

    def test_09_calc_uses_governing_and_named_stage(self):
        snap = {
            "entities": {
                "assembly.pipe": {
                    "id": "assembly.pipe",
                    "kind": "assembly",
                    "data": {
                        "wall_thickness": {
                            "governing": "design",
                            "stages": {
                                "design": {"v": 10.0, "unit": "mm"},
                                "as_built": {"v": 9.6, "unit": "mm"},
                            },
                        }
                    },
                }
            }
        }
        contracts = {
            "t_gov": {"path": "assembly.pipe.wall_thickness", "dimension": "length", "unit": "mm"},
            "t_as_built": {"path": "assembly.pipe.wall_thickness@as_built", "dimension": "length", "unit": "mm"},
            "t_named": {"path": "assembly.pipe.wall_thickness", "stage": "as_built", "dimension": "length", "unit": "mm"},
        }
        typed = sot.prepare_calc_inputs(snap, contracts)
        self.assertAlmostEqual(typed["t_gov"]["v"], 10.0)
        self.assertAlmostEqual(typed["t_as_built"]["v"], 9.6)
        self.assertAlmostEqual(typed["t_named"]["v"], 9.6)


class TestLifecycleStagesStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sot_v2a2_stages_")
        self.store = init_test_store(self.tmp)
        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "assembly.pipe",
            "--kind", "assembly", "--title", "Transfer Pipe",
            "--data", json.dumps({
                "wall_thickness": {
                    "governing": "design",
                    "stages": {
                        "design": {
                            "v": 10.0,
                            "unit": "mm",
                            "tol": {"abs": 0.2},
                            "provenance": {"kind": "derived", "origin": "design", "sources": [{"document": "CALC-01"}]},
                        }
                    },
                }
            }),
            "--role", "admin", "--rationale", "Initial design thickness", check=True,
        )

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_02_03_stage_write_preserves_siblings_and_provenance(self):
        run_cli(
            self.store, "stage-write", "assembly.pipe", "wall_thickness",
            "--stage", "purchased", "--value", '{"v": 9.8, "unit": "mm"}',
            "--provenance", '{"kind": "sourced", "sources": [{"document": "MTR-442"}]}',
            "--role", "contributor", "--rationale", "Mill test report received", check=True,
        )
        run_cli(
            self.store, "stage-write", "assembly.pipe", "wall_thickness",
            "--stage", "as_built", "--value", "9.6", "--unit", "mm",
            "--provenance", '{"kind": "sourced", "sources": [{"document": "UT-INSP-09"}]}',
            "--role", "contributor", "--rationale", "Field UT measurement", check=True,
        )
        p = run_cli(self.store, "read", "assembly.pipe", "--role", "admin", "--purpose", "check", check=True)
        res = json.loads(p.stdout)["result"]
        wt = res["data"]["wall_thickness"]
        self.assertEqual(wt["governing"], "design")
        self.assertEqual(set(wt["stages"].keys()), {"design", "purchased", "as_built"})
        self.assertEqual(wt["stages"]["design"]["provenance"]["sources"][0]["document"], "CALC-01")
        self.assertEqual(wt["stages"]["purchased"]["provenance"]["sources"][0]["document"], "MTR-442")
        self.assertEqual(wt["stages"]["as_built"]["provenance"]["sources"][0]["document"], "UT-INSP-09")
        # Compact stages_summary present
        self.assertIn("stages_summary", res)
        self.assertEqual(res["stages_summary"]["wall_thickness"]["governing"], "design")

    def test_04_governing_switch_requires_governed_write(self):
        run_cli(
            self.store, "stage-write", "assembly.pipe", "wall_thickness",
            "--stage", "purchased", "--value", '{"v": 9.8, "unit": "mm"}',
            "--role", "contributor", "--rationale", "MTR received", check=True,
        )
        # contributor lacks 'verify' permission -> governing switch must be blocked
        bad = run_cli(
            self.store, "set-governing", "assembly.pipe", "wall_thickness",
            "--stage", "purchased", "--role", "contributor", "--rationale", "Try ungoverned flip",
        )
        assert_rejected_result(self, bad, "RULE.role_cannot_switch_governing_stage_requires_role")
        self.assertIn("stageerror", bad.stderr.lower())

        # admin (has 'verify' permission) succeeds
        ok = run_cli(
            self.store, "set-governing", "assembly.pipe", "wall_thickness",
            "--stage", "purchased", "--role", "admin", "--rationale", "Promote purchased MTR as governing",
            check=True,
        )
        out = json.loads(ok.stdout)
        self.assertEqual(out["from_governing"], "design")
        self.assertEqual(out["to_governing"], "purchased")

    def test_05_custom_lifecycle_stages_in_manifest(self):
        mp = os.path.join(self.store, "manifest.json")
        with open(mp, "r", encoding="utf-8") as f:
            m = json.load(f)
        m["lifecycle_stages"] = ["design", "purchased", "as_built", "commissioned"]
        with open(mp, "w", encoding="utf-8") as f:
            json.dump(m, f, indent=2)
        run_cli(
            self.store, "stage-write", "assembly.pipe", "wall_thickness",
            "--stage", "commissioned", "--value", '{"v": 9.85, "unit": "mm"}',
            "--role", "admin", "--rationale", "Commissioning baseline", check=True,
        )
        bad = run_cli(
            self.store, "stage-write", "assembly.pipe", "wall_thickness",
            "--stage", "bogus_stage", "--value", '{"v": 9.85, "unit": "mm"}',
            "--role", "admin", "--rationale", "Should reject",
        )
        assert_rejected_result(self, bad, "RULE.unknown_lifecycle_stage_allowed_stages_configure_manifest")
        self.assertIn("unknown lifecycle stage", bad.stderr.lower())

    def test_06_stage_divergence_review_item(self):
        run_cli(
            self.store, "stage-write", "assembly.pipe", "wall_thickness",
            "--stage", "purchased", "--value", '{"v": 9.8, "unit": "mm"}',
            "--role", "contributor", "--rationale", "Within 0.2 mm tol", check=True,
        )
        run_cli(
            self.store, "stage-write", "assembly.pipe", "wall_thickness",
            "--stage", "as_built", "--value", '{"v": 9.6, "unit": "mm"}',
            "--role", "contributor", "--rationale", "0.4 mm below design", check=True,
        )
        vp = run_cli(self.store, "validate", "--json", check=True)
        vout = json.loads(vp.stdout)
        div_warns = [w for w in vout["warnings"] if w.startswith("stage_divergence:")]
        self.assertEqual(len(div_warns), 1)
        self.assertIn("as_built", div_warns[0])
        self.assertNotIn("purchased", div_warns[0])

    def test_07_requirement_check_governing_vs_named_stage(self):
        run_cli(
            self.store, "stage-write", "assembly.pipe", "wall_thickness",
            "--stage", "as_built", "--value", '{"v": 9.6, "unit": "mm"}',
            "--role", "contributor", "--rationale", "Field UT 9.6 mm", check=True,
        )
        # Requirement on governing stage (>= 9.7 mm) -> passes (governing is design 10.0 +-0.2 -> min 9.8 >= 9.7)
        run_cli(
            self.store, "propose", "--type", "requirement.defined", "--subject", "req.min_wall_gov",
            "--kind", "requirement", "--title", "Min governing wall",
            "--data", json.dumps({
                "applies_to": ["assembly.pipe"],
                "constraints": [{"field": "wall_thickness", "op": ">=", "value": {"v": 9.7, "unit": "mm"}, "layer": "code"}],
            }),
            "--role", "admin", "--rationale", "Governing check", check=True,
        )
        # Requirement targeting named as_built stage (>= 9.7 mm) -> detects violation (9.6 < 9.7)
        run_cli(
            self.store, "propose", "--type", "requirement.defined", "--subject", "req.min_wall_asbuilt",
            "--kind", "requirement", "--title", "Min as-built wall",
            "--data", json.dumps({
                "applies_to": ["assembly.pipe"],
                "constraints": [{"field": "wall_thickness", "stage": "as_built", "op": ">=", "value": {"v": 9.7, "unit": "mm"}, "layer": "design_basis"}],
            }),
            "--role", "admin", "--rationale", "As-built check", check=True,
        )
        sot.set_root(self.store)
        st = sot.cached_state()
        viols = sot.evaluate_requirement_predicates(st["entities"], st=st)
        req_ids = [v.get("requirement_id") or v.get("requirement") for v in viols]
        self.assertNotIn("req.min_wall_gov", req_ids)
        self.assertIn("req.min_wall_asbuilt", req_ids)

    def test_10_read_context_pack_view_diff_stage_aware(self):
        run_cli(
            self.store, "stage-write", "assembly.pipe", "wall_thickness",
            "--stage", "as_built", "--value", '{"v": 9.6, "unit": "mm"}',
            "--role", "contributor", "--rationale", "Field UT", check=True,
        )
        # read --stage as_built
        rp = run_cli(self.store, "read", "assembly.pipe", "--stage", "as_built", "--role", "admin", "--purpose", "inspect", check=True)
        rbody = json.loads(rp.stdout)["result"]
        self.assertEqual(rbody["stage_view"], "as_built")
        self.assertEqual(rbody["stage_data"]["wall_thickness"]["v"], 9.6)

        # context-pack includes stages_summary in full form and compact stage string in summary form
        cp = run_cli(self.store, "context-pack", "assembly.pipe", "--budget", "800", "--json", check=True)
        cbody = json.loads(cp.stdout)
        self.assertIn("stages_summary", cbody["subject_record"])
        from sot_pkg.context import _scalars_with_truncated
        summ, _ = _scalars_with_truncated(cbody["subject_record"]["data"])
        self.assertIn("governing=design", summ["wall_thickness"])

        # _fmt_val and _diff_data compact stage diff
        a = {"wall_thickness": {"governing": "design", "stages": {"design": {"v": 10.0, "unit": "mm"}}}}
        b = {"wall_thickness": {"governing": "as_built", "stages": {"design": {"v": 10.0, "unit": "mm"}, "as_built": {"v": 9.6, "unit": "mm"}}}}
        from sot_pkg.views import _diff_data
        diffs = _diff_data(a, b)
        self.assertEqual(len(diffs), 1)
        self.assertEqual(diffs[0][0], "wall_thickness")
        self.assertIn("governing=design", diffs[0][1])
        self.assertIn("governing=as_built", diffs[0][2])

    def test_11_mcp_stage_write_and_set_governing(self):
        sot.set_root(self.store)
        tools = {t["name"] for t in sot.build_mcp_tools()}
        self.assertTrue({"stage-write", "set-governing", "record-drift", "may-write"}.issubset(tools))
        resp1 = sot.handle_mcp_message({
            "jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": "stage-write", "arguments": {
                "subject": "assembly.pipe", "field": "wall_thickness",
                "stage": "purchased", "value": {"v": 9.85, "unit": "mm"},
                "role": "admin", "rationale": "MCP stage write",
            }},
        })
        self.assertFalse(resp1["result"].get("isError"))
        resp2 = sot.handle_mcp_message({
            "jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "set-governing", "arguments": {
                "subject": "assembly.pipe", "field": "wall_thickness",
                "stage": "purchased", "role": "admin", "rationale": "MCP governing switch",
            }},
        })
        self.assertFalse(resp2["result"].get("isError"))
        payload = json.loads(resp2["result"]["content"][0]["text"])
        self.assertEqual(payload["to_governing"], "purchased")


class TestBiTemporalAndCalibration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sot_v2a2_temp_")
        self.store = init_test_store(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_12_13_14_as_of_and_effective_at_and_effective_until(self):
        # Create entity with effective_at 2026-01-01
        r1 = run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "system.line1",
            "--kind", "system", "--title", "Line 1",
            "--data", '{"maop_barg": 200}',
            "--effective-at", "2026-01-01",
            "--role", "admin", "--rationale", "FEED basis", check=True,
        )
        ev1_id = json.loads(r1.stdout)["event"]["event_id"]

        # Revise with effective_at 2026-03-01 and effective_until 2026-06-01
        run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "system.line1",
            "--data", '{"maop_barg": 235}',
            "--effective-at", "2026-03-01", "--effective-until", "2026-06-01",
            "--role", "admin", "--rationale", "Temporary uprate", check=True,
        )

        # --as-of ev1_id sees 200
        p_asof = run_cli(self.store, "read", "system.line1", "--as-of", ev1_id, "--role", "admin", "--purpose", "audit", check=True)
        d_asof = json.loads(p_asof.stdout)
        self.assertEqual(d_asof["result"]["data"]["maop_barg"], 200)
        self.assertEqual(d_asof["read_receipt"]["as_of"], ev1_id)

        # --effective-at 2026-02-01 sees 200
        p_feb = run_cli(self.store, "read", "system.line1", "--effective-at", "2026-02-01", "--role", "admin", "--purpose", "valid-time", check=True)
        self.assertEqual(json.loads(p_feb.stdout)["result"]["data"]["maop_barg"], 200)

        # --effective-at 2026-04-01 sees 235
        p_apr = run_cli(self.store, "read", "system.line1", "--effective-at", "2026-04-01", "--role", "admin", "--purpose", "valid-time", check=True)
        self.assertEqual(json.loads(p_apr.stdout)["result"]["data"]["maop_barg"], 235)

        # --effective-at 2026-07-01 (after effective_until) -> temporary uprate expired, falls back to 200
        p_jul = run_cli(self.store, "read", "system.line1", "--effective-at", "2026-07-01", "--role", "admin", "--purpose", "valid-time", check=True)
        self.assertEqual(json.loads(p_jul.stdout)["result"]["data"]["maop_barg"], 200)

        # validate --as-of and --effective-at work without clobbering head
        v_slice = run_cli(self.store, "validate", "--as-of", ev1_id, "--json", check=True)
        v_out = json.loads(v_slice.stdout)
        self.assertTrue(v_out["ok"])
        self.assertEqual(v_out["as_of"], ev1_id)
        self.assertFalse(v_out["materialized"])

    def test_15_16_backdated_late_fact_no_rewrite_and_suspect(self):
        # Create sample entity at T0 = 2026-01-01
        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "system.well",
            "--kind", "system", "--title", "Wellhead",
            "--data", '{"pressure_barg": 150}', "--effective-at", "2026-01-01",
            "--role", "admin", "--rationale", "Initial", check=True,
        )
        # Bind a calc reading system.well
        run_cli(
            self.store, "bind-calc", "--id", "calc.well_check", "--input-set", "baseline-v1",
            "--tool", "well_check", "--tool-version", "1.0",
            "--input", "id:system.well", "--result", '{"outputs": {"ok": true}}',
            "--role", "admin", "--rationale", "Bind calc", check=True,
        )
        # Revise at T3 = 2026-03-01
        r3 = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "system.well",
            "--data", '{"pressure_barg": 180}', "--effective-at", "2026-03-01",
            "--role", "admin", "--rationale", "March reading", check=True,
        )
        ev_march = json.loads(r3.stdout)["event"]["event_id"]

        # Late-arriving backdated fact for T1 = 2026-02-01 (appended AFTER March event)
        run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "system.well",
            "--data", '{"pressure_barg": 165}', "--effective-at", "2026-02-01",
            "--role", "admin", "--rationale", "Late Feb field log arrived", check=True,
        )

        # Log hash chain must be intact
        vp = run_cli(self.store, "validate", "--json", check=True)
        self.assertTrue(json.loads(vp.stdout)["hash_chain_intact"])

        # Recorded-time replay before late arrival does NOT see 165
        p_asof = run_cli(self.store, "read", "system.well", "--as-of", ev_march, "--role", "admin", "--purpose", "audit", check=True)
        self.assertEqual(json.loads(p_asof.stdout)["result"]["data"]["pressure_barg"], 180)

        # Valid-time slice at 2026-02-15 sees the backdated 165
        p_feb = run_cli(self.store, "read", "system.well", "--effective-at", "2026-02-15", "--role", "admin", "--purpose", "valid-time", check=True)
        self.assertEqual(json.loads(p_feb.stdout)["result"]["data"]["pressure_barg"], 165)

        # Valid-time slice at 2026-03-15 sees 180 (NOT overwritten by backdated Feb fact!)
        p_mar = run_cli(self.store, "read", "system.well", "--effective-at", "2026-03-15", "--role", "admin", "--purpose", "valid-time", check=True)
        self.assertEqual(json.loads(p_mar.stdout)["result"]["data"]["pressure_barg"], 180)

        # Downstream calc is flagged suspect for backdated_fact
        sp = run_cli(self.store, "view", "suspect", "--format", "json", "--no-write", check=True)
        sitems = json.loads(sp.stdout)["items"]
        self.assertTrue(any(i["subject"] == "calc.well_check" and i["reason"] == "backdated_fact" for i in sitems))

    def test_17_18_19_calibration_window_accept_reject_warn(self):
        # Create calibrated pressure gauge valid 2026-01-01..2026-04-01 (policy=reject)
        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "inst.pg_12",
            "--kind", "instrument", "--title", "Pressure Gauge PG-12",
            "--data", json.dumps({
                "calibration": {
                    "certificate": "cal.pg_12_2026",
                    "valid_from": "2026-01-01",
                    "valid_to": "2026-04-01",
                    "policy": "reject",
                }
            }),
            "--role", "admin", "--rationale", "Register calibrated gauge", check=True,
        )
        # In-window measurement (2026-02-10) succeeds
        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "system.test_ok",
            "--kind", "system", "--title", "Hydrotest OK",
            "--data", '{"test_pressure_barg": 210}',
            "--instrument", "inst.pg_12", "--effective-at", "2026-02-10",
            "--role", "admin", "--rationale", "In-window hydrotest", check=True,
        )
        # Out-of-window measurement (2026-05-01 > 2026-04-01) is REJECTED with certificate & expiry named
        bad = run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "system.test_expired",
            "--kind", "system", "--title", "Hydrotest Expired",
            "--data", '{"test_pressure_barg": 212}',
            "--instrument", "inst.pg_12", "--effective-at", "2026-05-01",
            "--role", "admin", "--rationale", "Expired gauge reading",
        )
        assert_rejected_result(self, bad, "GATE.calibration_violation")
        self.assertIn("calibrationerror", bad.stderr.lower())
        self.assertIn("cal.pg_12_2026", bad.stderr)
        self.assertIn("2026-04-01", bad.stderr)

        # Under warn policy, out-of-window measurement is accepted and flagged suspect
        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "inst.pg_warn",
            "--kind", "instrument", "--title", "Warn Gauge",
            "--data", json.dumps({
                "calibration": {
                    "certificate": "cal.pg_warn",
                    "valid_from": "2026-01-01",
                    "valid_to": "2026-04-01",
                    "policy": "warn",
                }
            }),
            "--role", "admin", "--rationale", "Register warn gauge", check=True,
        )
        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "system.test_warn",
            "--kind", "system", "--title", "Warn reading",
            "--data", '{"test_pressure_barg": 205}',
            "--instrument", "inst.pg_warn", "--effective-at", "2026-05-02",
            "--role", "admin", "--rationale", "Accepted under warn policy", check=True,
        )
        sp = run_cli(self.store, "view", "suspect", "--format", "json", "--no-write", check=True)
        sitems = json.loads(sp.stdout)["items"]
        self.assertTrue(any(i["subject"] == "system.test_warn" and i["reason"] == "expired_calibration" for i in sitems))

    def test_20_21_drift_discovery_flags_only_compromised_window_and_mcp(self):
        # TC-04 exact scenario: GC-MS inst.gcms_01
        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "inst.gcms_01",
            "--kind", "instrument", "--title", "GC-MS 01",
            "--data", json.dumps({
                "calibration": {
                    "certificate": "cal.gcms_2026",
                    "valid_from": "2026-01-01",
                    "valid_to": "2026-06-01",
                    "last_good_check": "2026-02-15",
                }
            }),
            "--role", "admin", "--rationale", "Day 0 calibration", check=True,
        )
        # SMP-A (Day 20: 2026-01-21) - BEFORE last good check
        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "material.smp_a",
            "--kind", "material", "--title", "Sample A",
            "--data", '{"conc_ppm": 12.1}', "--instrument", "inst.gcms_01", "--effective-at", "2026-01-21",
            "--role", "admin", "--rationale", "Day 20 sample", check=True,
        )
        # SMP-B (Day 60: 2026-03-02) - INSIDE drift window
        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "material.smp_b",
            "--kind", "material", "--title", "Sample B",
            "--data", '{"conc_ppm": 14.5}', "--instrument", "inst.gcms_01", "--effective-at", "2026-03-02",
            "--role", "admin", "--rationale", "Day 60 sample", check=True,
        )
        # SMP-C (Day 80: 2026-03-22) - INSIDE drift window
        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "material.smp_c",
            "--kind", "material", "--title", "Sample C",
            "--data", '{"conc_ppm": 15.0}', "--instrument", "inst.gcms_01", "--effective-at", "2026-03-22",
            "--role", "admin", "--rationale", "Day 80 sample", check=True,
        )
        # Downstream calc reading SMP-B
        run_cli(
            self.store, "bind-calc", "--id", "calc.smp_b_assay", "--input-set", "baseline-v1",
            "--tool", "assay", "--tool-version", "1.0",
            "--input", "id:material.smp_b", "--result", '{"outputs": {"pass": true}}',
            "--role", "admin", "--rationale", "Assay calc on SMP-B", check=True,
        )
        # Record drift via MCP tool on Day 85 (2026-03-27) with out_of_tolerance_since=2026-02-15
        sot.set_root(self.store)
        resp = sot.handle_mcp_message({
            "jsonrpc": "2.0", "id": 10, "method": "tools/call",
            "params": {"name": "record-drift", "arguments": {
                "instrument": "inst.gcms_01",
                "since": "2026-02-15",
                "detected_at": "2026-03-27",
                "drift": "+1.2%",
                "role": "admin",
                "rationale": "Day 85 check failed with +1.2% drift",
            }},
        })
        self.assertFalse(resp["result"].get("isError"))

        # Check view suspect --format json
        sp = run_cli(self.store, "view", "suspect", "--format", "json", "--no-write", check=True)
        sitems = json.loads(sp.stdout)["items"]
        drift_subjects = {i["subject"] for i in sitems if i.get("reason") == "calibration_drift"}
        self.assertIn("material.smp_b", drift_subjects)
        self.assertIn("material.smp_c", drift_subjects)
        self.assertIn("calc.smp_b_assay", drift_subjects)
        self.assertNotIn("material.smp_a", drift_subjects)

        # Also verify markdown rendering of view suspect does not crash
        sp_md = run_cli(self.store, "view", "suspect", "--format", "markdown", "--no-write", check=True)
        self.assertIn("material.smp_b", sp_md.stdout)


class TestMayWritePreflightAndBackCompat(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sot_v2a2_pre_")
        self.store = init_test_store(self.tmp)
        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "assembly.valve",
            "--kind", "assembly", "--title", "Control Valve",
            "--data", json.dumps({
                "cv": {"governing": "design", "stages": {"design": 42.0, "purchased": 40.5}},
            }),
            "--role", "admin", "--rationale", "Create valve", check=True,
        )

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_22_may_write_allowed_and_no_mutation(self):
        before = len(sot.load_events(os.path.join(self.store, "events", "events.jsonl")))
        p = run_cli(self.store, "may-write", "assembly.valve.cv", "--role", "admin", check=True)
        out = json.loads(p.stdout)
        self.assertEqual(out["decision"], "allowed")
        self.assertEqual(out["subject"], "assembly.valve")
        self.assertEqual(out["field"], "cv")
        after = len(sot.load_events(os.path.join(self.store, "events", "events.jsonl")))
        self.assertEqual(before, after)

    def test_23_may_write_denied_for_readonly_role(self):
        p = run_cli(self.store, "may-write", "assembly.valve.cv", "--role", "observer", check=True)
        out = json.loads(p.stdout)
        self.assertEqual(out["decision"], "denied")
        self.assertTrue(any("propose" in r for r in out["reasons"]))
        self.assertTrue(len(out["hints"]) >= 1)

    def test_24_may_write_needs_change_request_under_baseline(self):
        # Create input set containing assembly.valve and freeze baseline with change control
        run_cli(
            self.store, "propose", "--type", "input_set.defined", "--subject", "phase1-set",
            "--payload", json.dumps({"title": "Phase 1", "members": {"assembly.valve": 1}}),
            "--role", "admin", "--rationale", "Pin phase 1", check=True,
        )
        mp = os.path.join(self.store, "manifest.json")
        with open(mp, "r", encoding="utf-8") as f:
            m = json.load(f)
        m["change_control"] = {"mode": "enforce"}
        with open(mp, "w", encoding="utf-8") as f:
            json.dump(m, f, indent=2)
        run_cli(
            self.store, "baseline", "create", "bl.phase1",
            "--input-set", "phase1-set", "--title", "Phase 1 Freeze",
            "--role", "admin", "--rationale", "Freeze baseline", check=True,
        )
        p = run_cli(self.store, "may-write", "assembly.valve.cv", "--role", "admin", check=True)
        out = json.loads(p.stdout)
        self.assertEqual(out["decision"], "needs_change_request")
        self.assertIn("bl.phase1", out["active_baselines"])
        self.assertTrue(any("change request" in h.lower() for h in out["hints"]))

    def test_25_may_write_hold_and_governing_switch(self):
        # Contributor trying to switch governing stage -> needs_change_request
        p_gov = run_cli(
            self.store, "may-write", "assembly.valve.cv",
            "--stage", "purchased", "--set-governing", "--role", "contributor", check=True,
        )
        self.assertEqual(json.loads(p_gov.stdout)["decision"], "needs_change_request")

        # Put entity on hold -> denied even for admin
        run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "assembly.valve",
            "--data", '{"hold": true}', "--role", "admin", "--rationale", "Hold point active", check=True,
        )
        p_hold = run_cli(self.store, "may-write", "assembly.valve.cv", "--role", "admin", check=True)
        out_hold = json.loads(p_hold.stdout)
        self.assertEqual(out_hold["decision"], "denied")
        self.assertTrue(any("hold" in r.lower() for r in out_hold["reasons"]))

    def test_26_mcp_may_write(self):
        sot.set_root(self.store)
        resp = sot.handle_mcp_message({
            "jsonrpc": "2.0", "id": 99, "method": "tools/call",
            "params": {"name": "may-write", "arguments": {"target": "assembly.valve.cv", "role": "observer"}},
        })
        self.assertFalse(resp["result"].get("isError"))
        body = json.loads(resp["result"]["content"][0]["text"])
        self.assertEqual(body["decision"], "denied")

    def test_27_v1_fixture_unchanged(self):
        micro = os.path.join(REPO, "fixtures", "microgrid")
        sot.set_root(micro)
        st = sot.cached_state()
        errs, _ = sot.validate(st)
        self.assertEqual(errs, [])
        # discover & context-pack have no v2 stage/temporal keys injected on v1 store
        p_disc = run_cli(micro, "discover", "--json", check=True)
        disc = json.loads(p_disc.stdout)
        self.assertNotIn("stages_summary", disc)
        p_read = run_cli(micro, "read", "system.microgrid", "--role", "architect", "--purpose", "compat", check=True)
        rb = json.loads(p_read.stdout)
        self.assertNotIn("stages_summary", rb["result"])
        self.assertNotIn("as_of", rb["read_receipt"])
        self.assertNotIn("effective_at", rb["read_receipt"])


    def test_28_may_write_text_mode_and_unknown_stage(self):
        p = run_cli(self.store, "may-write", "assembly.valve.cv", "--stage", "nonexistent", "--role", "admin", "--text", check=True)
        self.assertIn("decision: denied", p.stdout)
        self.assertIn("unknown lifecycle stage", p.stdout)

    def test_29_as_of_integer_seq_and_iso_timestamp(self):
        events = sot.load_events(os.path.join(self.store, "events", "events.jsonl"))
        st_seq1 = sot.replay_bitemporal(events, as_of=1)
        self.assertEqual(st_seq1["event_count"], 1)
        ts_first = events[0]["timestamp"]
        st_ts = sot.replay_bitemporal(events, as_of=ts_first)
        self.assertGreaterEqual(st_ts["event_count"], 1)

    def test_30_stage_upgrade_from_plain_v1_field(self):
        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "assembly.legacy",
            "--kind", "assembly", "--title", "Legacy Pipe",
            "--data", '{"od_mm": 100.0}',
            "--role", "admin", "--rationale", "Plain v1 field", check=True,
        )
        run_cli(
            self.store, "stage-write", "assembly.legacy", "od_mm",
            "--stage", "as_built", "--value", "99.5",
            "--role", "contributor", "--rationale", "Add as-built stage", check=True,
        )
        p = run_cli(self.store, "read", "assembly.legacy", "--role", "admin", "--purpose", "check", check=True)
        od = json.loads(p.stdout)["result"]["data"]["od_mm"]
        self.assertEqual(od["governing"], "design")
        self.assertEqual(od["stages"]["design"], 100.0)
        self.assertEqual(od["stages"]["as_built"], 99.5)

    def test_31_view_with_as_of_and_effective_at(self):
        p = run_cli(self.store, "view", "agent_brief", "--as-of", "3", "--no-write", check=True)
        self.assertTrue(len(p.stdout) > 0)


if __name__ == "__main__":
    unittest.main()
