"""v1.7.1 calc-bound requirements regression tests (calculated -> specified handoff)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
try:
    from legacy_verification import run_legacy_verification
except ImportError:
    from tests.legacy_verification import run_legacy_verification

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOT = os.path.join(REPO, "sot.py")


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_sot(root, *args, check=True, stdin_text=None):
    cmd = [sys.executable, SOT, "--root", root, *args]
    res = subprocess.run(cmd, input=stdin_text, capture_output=True, text=True)
    if check and res.returncode != 0:
        raise AssertionError(
            f"command failed ({res.returncode}): {' '.join(cmd)}\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )
    return res


PIPE_CALC_SRC = '''#!/usr/bin/env python3
"""Minimal deterministic pipe minimum-ID sizing calc (stdlib-only)."""
import json
import math
import sys


def compute(bundle):
    ents = bundle.get("entities", {})
    loop = ents["system.fluid_loop"]["data"]
    flow_gpm = float(loop["flow_gpm"])
    max_vel_fps = float(loop.get("max_velocity_fps", 6.0))
    # Q (gpm) = 2.448 * d(in)^2 * v(fps) -> d_min = sqrt(Q / (2.448 * v))
    min_id_in = round(math.sqrt(flow_gpm / (2.448 * max_vel_fps)), 3)
    return {
        "engine": {"name": "pipe-sizing", "version": "1.0.0"},
        "summary": {
            "flow_gpm": flow_gpm,
            "max_velocity_fps": max_vel_fps,
            "min_pipe_id_in": min_id_in,
        },
    }


def main():
    bundle = json.load(sys.stdin)
    json.dump(compute(bundle), sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
'''


class TestV171CalcBoundRequirements(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sot_v171_")
        self.root = os.path.join(self.tmp, "store")
        run_sot(
            self.root, "init", self.root,
            "--name", "calc-req-test",
            "--title", "Calc-Bound Requirements Test",
            "--domain", "process-engineering",
            "--role", "admin",
        )
        # Write deterministic pipe sizing calc under calcs/
        calcs_dir = os.path.join(self.root, "calcs")
        os.makedirs(calcs_dir, exist_ok=True)
        calc_path = os.path.join(calcs_dir, "pipe_sizing.py")
        with open(calc_path, "w", encoding="utf-8") as f:
            f.write(PIPE_CALC_SRC)
        os.chmod(calc_path, 0o755)

        # Register PO document
        run_sot(
            self.root, "propose", "--type", "entity.created", "--subject", "doc.po_123",
            "--kind", "document", "--role", "admin", "--rationale", "Register PO-123 RevA",
            "--title", "Purchase Order PO-123", "--evidence", "document:PO-123@RevA",
            "--data", json.dumps({"doc_number": "PO-123", "revision": "RevA", "doc_type": "vendor_data"}),
        )
        # Create fluid loop (flow_gpm=45 at max_vel=6 -> min_pipe_id_in = sqrt(45/14.688) = 1.750 in)
        run_sot(
            self.root, "propose", "--type", "entity.created", "--subject", "system.fluid_loop",
            "--kind", "system", "--role", "admin", "--rationale", "Define initial loop flow",
            "--title", "Process Fluid Loop", "--evidence", "document:BOD@RevA",
            "--data", json.dumps({"flow_gpm": 45.0, "max_velocity_fps": 6.0}),
        )
        # Create supply pipe entity initially at calculated minimum
        run_sot(
            self.root, "propose", "--type", "entity.created", "--subject", "assembly.supply_pipe",
            "--kind", "assembly", "--role", "admin", "--rationale", "Initial supply pipe",
            "--title", "Supply Header Pipe", "--evidence", "document:BOD@RevA",
            "--data", json.dumps({"actual_id_in": 1.75, "schedule": "40"}),
        )
        # Define floor-layer calc-bound requirement: actual_id_in >= calc.pipe_sizing.design_v1.min_pipe_id_in
        run_legacy_verification(
            self.root, "propose", "--type", "requirement.defined", "--subject", "requirement.pipe_min_id",
            "--role", "admin", "--rationale", "Enforce ordered pipe ID >= calculated minimum ID",
            "--title", "Supply Pipe Minimum ID", "--evidence", "document:BOD@RevA",
            "--data", json.dumps({
                "layer": "regulatory",
                "statement": "Ordered supply pipe actual_id_in shall be >= calculated min_pipe_id_in",
                "req_status": "approved",
                "target": ["assembly.supply_pipe"],
                "allocations": [{"subject": "assembly.supply_pipe", "field": "actual_id_in", "confirmed_req_version": 1}],
                "constraints": [
                    {
                        "field": "actual_id_in",
                        "op": "gte_ref",
                        "value": {"binding": "calc.pipe_sizing.design_v1", "output": "min_pipe_id_in"},
                        "message": "ordered pipe ID must meet or exceed calculated minimum ID",
                    }
                ],
                "verification": {"method": "analysis", "status": "passed", "verified_req_version": 1},
            }),
        )

        # Define live input set design-v1 (members: "*") and bind + run calc
        run_sot(
            self.root, "propose", "--type", "input_set.defined", "--subject", "design-v1",
            "--role", "admin", "--rationale", "Live design input set",
            "--title", "Design v1", "--evidence", "decision:init",
            "--payload", json.dumps({"kind": "baseline", "members": "*", "overrides": {}}),
        )
        run_sot(
            self.root, "bind-calc", "--id", "calc.pipe_sizing.design_v1",
            "--input-set", "design-v1",
            "--tool", "pipe-sizing", "--tool-version", "1.0.0",
            "--input", "id:system.fluid_loop",
            "--purpose", "Minimum pipe ID for velocity limit",
            "--role", "admin", "--rationale", "Bind pipe sizing calc",
        )
        run_sot(
            self.root, "recompute", "--input-set", "design-v1",
            "--role", "admin", "--rationale", "Initial pipe sizing run",
        )

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_01_ordered_value_passes_and_supersedes_calc_traceability(self):
        # Promote calculated 1.75 -> ordered 2.067 (2" Sch 40) with --supersedes-calc
        run_sot(
            self.root, "propose", "--type", "entity.revised", "--subject", "assembly.supply_pipe",
            "--role", "admin", "--rationale", "Order placed: 2-inch Sch 40 pipe (2.067 in ID)",
            "--evidence", "document:PO-123@RevA",
            "--data", json.dumps({"actual_id_in": 2.067}),
            "--field-provenance", json.dumps({
                "actual_id_in": {
                    "kind": "sourced",
                    "origin": "specified",
                    "sources": [{"document": "doc.po_123", "revision": "RevA", "clause": "Line 1"}],
                }
            }),
            "--supersedes-calc", "calc.pipe_sizing.design_v1:min_pipe_id_in",
        )
        # Validate passes cleanly (2.067 >= 1.750)
        val = json.loads(run_sot(self.root, "validate", "--strict", "--json").stdout)
        self.assertTrue(val["ok"], val)

        # Traceability shows the calc -> specified handoff
        trace = json.loads(run_sot(self.root, "view", "traceability", "--format", "json").stdout)
        row = next(r for r in trace["rows"] if r["requirement_id"] == "requirement.pipe_min_id")
        alloc = row["allocations"][0]
        self.assertEqual(alloc["value"], 2.067)
        self.assertEqual(alloc["origin"], "specified")
        self.assertIsNotNone(alloc["basis"])
        self.assertEqual(alloc["basis"]["binding"], "calc.pipe_sizing.design_v1")
        self.assertEqual(alloc["basis"]["output"], "min_pipe_id_in")
        self.assertAlmostEqual(alloc["basis"]["value_at_time"], 1.75, places=3)

        trace_md = run_sot(self.root, "view", "traceability").stdout
        self.assertIn("calc.pipe_sizing.design_v1.min_pipe_id_in=1.75 -> 2.067", trace_md)

        # Proposing a value below the calculated minimum is rejected
        bad = run_sot(
            self.root, "propose", "--type", "entity.revised", "--subject", "assembly.supply_pipe",
            "--role", "admin", "--rationale", "Too-small pipe", "--evidence", "document:PO-123@RevA",
            "--data", json.dumps({"actual_id_in": 1.5}),
            check=False,
        )
        assert_rejected_result(self, bad, "RULE.requirement_violation")
        self.assertIn("requirement_violation", bad.stderr)

    def test_02_stale_binding_yields_unverified_and_recompute_violation_suspect_confirm(self):
        # Order 2.067 in pipe with calc basis
        run_sot(
            self.root, "propose", "--type", "entity.revised", "--subject", "assembly.supply_pipe",
            "--role", "admin", "--rationale", "Order 2-inch Sch 40 pipe",
            "--evidence", "document:PO-123@RevA",
            "--data", json.dumps({"actual_id_in": 2.067}),
            "--field-provenance", json.dumps({
                "actual_id_in": {
                    "kind": "sourced", "origin": "specified",
                    "sources": [{"document": "doc.po_123", "revision": "RevA"}],
                }
            }),
            "--supersedes-calc", "calc.pipe_sizing.design_v1:min_pipe_id_in",
        )

        # First simulate a large flow jump (80 gpm -> min ID = sqrt(80/14.688) = 2.334 > 2.067)
        sim_patch = json.dumps({
            "base_input_set": "design-v1",
            "rationale": "Test 80 gpm flow increase",
            "revisions": [{"subject": "system.fluid_loop", "data": {"flow_gpm": 80.0}}],
            "recompute_affected": True,
        })
        sim_res = json.loads(run_sot(self.root, "simulate", "--patch", "-", "--role", "admin", stdin_text=sim_patch, check=False).stdout)
        self.assertFalse(sim_res["ok"])
        req_chk = next(r for r in sim_res["requirement_checks"] if r["id"] == "requirement.pipe_min_id")
        self.assertFalse(req_chk["ok"])
        self.assertTrue(len(req_chk["entity_violations"]) >= 1)

        # Now revise flow to 53 gpm (min ID = 1.900 <= 2.067): first binding becomes stale -> unverified!
        run_sot(
            self.root, "propose", "--type", "entity.revised", "--subject", "system.fluid_loop",
            "--role", "admin", "--rationale", "Moderate flow bump to 53 gpm",
            "--evidence", "document:BOD@RevB",
            "--data", json.dumps({"flow_gpm": 53.0}),
        )
        val_stale = json.loads(run_sot(self.root, "validate", "--json", check=False).stdout)
        self.assertFalse(val_stale["ok"])
        self.assertTrue(
            any(("unverified (calc stale)" in e or "unverified (calc not current)" in e) for e in val_stale["errors"]),
            f"expected unverified (calc stale) in errors, got: {val_stale['errors']}",
        )

        # Define design-v2 with updated flow (v2), rebind calc, and recompute at 53 gpm -> min ID rises 1.750 -> 1.900
        run_sot(
            self.root, "propose", "--type", "input_set.defined", "--subject", "design-v2",
            "--role", "admin", "--rationale", "Design v2 at 53 gpm",
            "--title", "Design v2", "--evidence", "document:BOD@RevB",
            "--payload", json.dumps({"kind": "baseline", "members": "*", "overrides": {}}),
        )
        run_sot(
            self.root, "bind-calc", "--id", "calc.pipe_sizing.design_v1", "--rebind",
            "--input-set", "design-v2",
            "--tool", "pipe-sizing", "--tool-version", "1.0.0",
            "--input", "id:system.fluid_loop",
            "--purpose", "Minimum pipe ID for velocity limit",
            "--role", "admin", "--rationale", "Rebind pipe sizing to design-v2",
        )
        recomp1 = json.loads(run_sot(
            self.root, "recompute", "--input-set", "design-v2",
            "--role", "admin", "--rationale", "Recompute at 53 gpm",
        ).stdout)
        val_ok = json.loads(run_sot(self.root, "validate", "--strict", "--json").stdout)
        self.assertTrue(val_ok["ok"], val_ok)
        susp1 = json.loads(run_sot(self.root, "view", "suspect", "--format", "json").stdout)
        self.assertTrue(
            any(it["kind"] == "calc_basis_changed" and it["subject"] == "assembly.supply_pipe" for it in susp1["items"]),
            f"expected calc_basis_changed suspect, got: {susp1}",
        )
        self.assertIn("suspect_items", recomp1)

        # Now increase flow to 80 gpm and recompute -> min ID rises to 2.334 > 2.067 -> violates requirement!
        run_sot(
            self.root, "propose", "--type", "entity.revised", "--subject", "system.fluid_loop",
            "--role", "admin", "--rationale", "High flow bump to 80 gpm",
            "--evidence", "document:BOD@RevC",
            "--data", json.dumps({"flow_gpm": 80.0}),
        )
        run_sot(
            self.root, "propose", "--type", "input_set.defined", "--subject", "design-v3",
            "--role", "admin", "--rationale", "Design v3 at 80 gpm",
            "--title", "Design v3", "--evidence", "document:BOD@RevC",
            "--payload", json.dumps({"kind": "baseline", "members": "*", "overrides": {}}),
        )
        run_sot(
            self.root, "bind-calc", "--id", "calc.pipe_sizing.design_v1", "--rebind",
            "--input-set", "design-v3",
            "--tool", "pipe-sizing", "--tool-version", "1.0.0",
            "--input", "id:system.fluid_loop",
            "--purpose", "Minimum pipe ID for velocity limit",
            "--role", "admin", "--rationale", "Rebind pipe sizing to design-v3",
        )
        recomp2 = json.loads(run_sot(
            self.root, "recompute", "--input-set", "design-v3",
            "--role", "admin", "--rationale", "Recompute at 80 gpm",
        ).stdout)
        self.assertIn("requirement_violations", recomp2)
        self.assertTrue(len(recomp2["requirement_violations"]) >= 1)

        # Validate fails with calc-bound requirement violation
        val_fail = json.loads(run_sot(self.root, "validate", "--json", check=False).stdout)
        self.assertFalse(val_fail["ok"])
        self.assertTrue(
            any("calc.pipe_sizing.design_v1.min_pipe_id_in" in e for e in val_fail["errors"]),
            f"expected calc violation in errors, got: {val_fail['errors']}",
        )

        # Suspect queue has calc_requirement_violated
        susp2 = json.loads(run_sot(self.root, "view", "suspect", "--format", "json").stdout)
        viol_item = next(
            (it for it in susp2["items"] if it["kind"] == "calc_requirement_violated" and it["subject"] == "assembly.supply_pipe"),
            None,
        )
        self.assertIsNotNone(viol_item, f"expected calc_requirement_violated in {susp2}")

        # Impact analysis on binding AND on upstream entity both list requirement & supply pipe
        imp_b = json.loads(run_sot(self.root, "impact", "calc.pipe_sizing.design_v1", "--json").stdout)
        self.assertTrue(any(r["id"] == "requirement.pipe_min_id" for r in imp_b["requirements"]), imp_b)
        self.assertTrue(any(d["subject"] == "assembly.supply_pipe" for d in imp_b["derived_fields"]), imp_b)

        imp_e = json.loads(run_sot(self.root, "impact", "system.fluid_loop", "--json").stdout)
        self.assertTrue(any(r["id"] == "requirement.pipe_min_id" for r in imp_e["requirements"]), imp_e)
        self.assertTrue(any(d["subject"] == "assembly.supply_pipe" for d in imp_e["derived_fields"]), imp_e)

        # Confirm-suspect clears the suspect entry
        run_sot(
            self.root, "confirm-suspect", "assembly.supply_pipe",
            "--field", "actual_id_in",
            "--source", "calc.pipe_sizing.design_v1",
            "--revision", viol_item["current_revision"],
            "--role", "admin", "--rationale", "Reviewed violation; pipe upsize PO in progress",
        )
        susp3 = json.loads(run_sot(self.root, "view", "suspect", "--format", "json").stdout)
        self.assertFalse(
            any(it["subject"] == "assembly.supply_pipe" and it["source_id"] == "calc.pipe_sizing.design_v1" for it in susp3["items"]),
            f"expected suspect cleared, got: {susp3}",
        )

    def test_03_all_ref_operators_entity_and_tolerance(self):
        # Exercise lte_ref, gt_ref, lt_ref, eq_ref with entity references and tolerance
        run_sot(
            self.root, "propose", "--type", "entity.created", "--subject", "system.limits",
            "--kind", "system", "--role", "admin", "--rationale", "Reference limits",
            "--title", "Limits", "--evidence", "document:BOD@RevA",
            "--data", json.dumps({"max_p": 100.0, "min_t": 10.0, "max_t": 50.0, "nom_v": 24.0}),
        )
        run_sot(
            self.root, "propose", "--type", "entity.created", "--subject", "assembly.pump",
            "--kind", "assembly", "--role", "admin", "--rationale", "Pump specs",
            "--title", "Pump", "--evidence", "document:BOD@RevA",
            "--data", json.dumps({"p": 95.0, "t": 25.0, "v": 24.05}),
        )
        run_sot(
            self.root, "propose", "--type", "requirement.defined", "--subject", "requirement.pump_bounds",
            "--role", "admin", "--rationale", "Test lte_ref, gt_ref, lt_ref, eq_ref+tolerance",
            "--title", "Pump Bounds", "--evidence", "document:BOD@RevA",
            "--data", json.dumps({
                "layer": "regulatory",
                "target": ["assembly.pump"],
                "constraints": [
                    {"field": "p", "op": "lte_ref", "value": "system.limits:max_p"},
                    {"field": "t", "op": "gt_ref", "value": {"entity": "system.limits", "field": "min_t"}},
                    {"field": "t", "op": "lt_ref", "value": "system.limits.max_t"},
                    {"field": "v", "op": "eq_ref", "value": "system.limits:nom_v", "tolerance": 0.1},
                ],
            }),
        )
        val = json.loads(run_sot(self.root, "validate", "--strict", "--json").stdout)
        self.assertTrue(val["ok"], val)

        # Violate lte_ref
        bad = run_sot(
            self.root, "propose", "--type", "entity.revised", "--subject", "assembly.pump",
            "--role", "admin", "--rationale", "Exceed max_p", "--evidence", "document:BOD@RevA",
            "--data", json.dumps({"p": 105.0}),
            check=False,
        )
        assert_rejected_result(self, bad, "RULE.requirement_violation")
        self.assertIn("requirement_violation", bad.stderr)

    def test_04_existing_fixtures_backward_compatible(self):
        for fixture in ("brenham-house", "microgrid"):
            fpath = os.path.join(REPO, "fixtures", fixture)
            if os.path.isdir(fpath):
                val = json.loads(run_sot(fpath, "validate", "--json").stdout)
                self.assertTrue(val["ok"], f"{fixture} failed validate: {val}")


if __name__ == "__main__":
    unittest.main()
