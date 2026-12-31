"""Phase 5 Slice 1 real-CLI/gate contract tests (no hand-built dicts) covering Fixes 2, 3, 4, and 5."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOT_PY = str(REPO / "sot.py")
sys.path.insert(0, str(REPO))

from sot_pkg import core
from sot_pkg.gov_principals import clear_principal_context, set_principal_context
from sot_pkg.mcp_server import handle_mcp_message
from tests.rejection_helpers import assertRejected, assert_rejected_result


def _cli(root, *args, principals_file=None, token=None):
    cmd = [sys.executable, SOT_PY, "--root", str(root)]
    if principals_file:
        cmd.extend(["--principals-file", str(principals_file)])
    if token:
        cmd.extend(["--principal-token", token])
    cmd.extend(args)
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(REPO))


def _ok(tc, root, *args, principals_file=None, token=None):
    r = _cli(root, *args, principals_file=principals_file, token=token)
    tc.assertEqual(r.returncode, 0, f"CLI failed {args}:\nSTDOUT: {r.stdout}\nSTDERR: {r.stderr}")
    return r


class TestPhase5Slice1Contracts(unittest.TestCase):
    def setUp(self):
        self._prev_root = core.ROOT
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "store"
        self.pfile = Path(self.tmp.name) / "principals.json"
        self.pfile.write_text(json.dumps({
            "tok-admin": {"actor": "nadia.admin", "role": "admin", "principal_type": "human", "party": "owner"},
            "tok-rev": {"actor": "bram.rev", "role": "reviewer", "principal_type": "human", "party": "client"},
            "tok-sorrel": {"actor": "sorrel.eng", "role": "contributor", "principal_type": "agent"},
            "tok-cad": {"actor": "gridform-bot", "role": "contributor", "principal_type": "agent", "external_system": "gridform-cad"},
        }, indent=2), encoding="utf-8")
        _ok(self, self.root, "init", "--v3", "--name", "p5-contracts", "--title", "P5 Contracts", str(self.root))
        # Seed P&ID entities, frames, gravity
        _ok(self, self.root, "pid", "add", "spec.cs150", "--kind", "line_spec",
            "--data", '{"class_code":"CS150","od_m":0.10,"insulation_m":0.02}',
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "spec",
            principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "pid", "add", "eq.v101", "--kind", "equipment", "--tag", "V-101", "--sheet", "PID-1",
            "--data", '{"nozzles":[{"port_id":"N1"},{"port_id":"N2"}]}',
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "v101",
            principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "pid", "add", "eq.p101", "--kind", "equipment", "--tag", "P-101", "--sheet", "PID-1",
            "--data", '{"nozzles":[{"port_id":"SUC"}]}',
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "p101",
            principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "pid", "add", "eq.c350", "--kind", "equipment", "--tag", "C-350", "--sheet", "PID-1",
            "--data", '{"nozzles":[{"port_id":"N1"}]}',
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "c350",
            principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "pid", "add", "line.l101", "--kind", "process_line", "--sheet", "PID-1",
            "--data", '{"line_number":"L-101","line_spec_ref":"spec.cs150","min_slope":0.01}',
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "l101",
            principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "pid", "add", "line.l102", "--kind", "process_line", "--sheet", "PID-1",
            "--data", '{"line_number":"L-102","line_spec_ref":"spec.cs150"}',
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "l102 (no slope req)",
            principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "pid", "connect", "conn.1", "--type", "process",
            "--from-object", "eq.v101", "--from-port", "N1", "--to-object", "line.l101", "--to-port", "START",
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "c1",
            principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "pid", "connect", "conn.2", "--type", "process",
            "--from-object", "line.l101", "--from-port", "END", "--to-object", "eq.p101", "--to-port", "SUC",
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "c2",
            principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "pid", "connect", "conn.3", "--type", "process",
            "--from-object", "eq.v101", "--from-port", "N2", "--to-object", "line.l102", "--to-port", "START",
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "c3",
            principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "pid", "connect", "conn.4", "--type", "process",
            "--from-object", "line.l102", "--from-port", "END", "--to-object", "eq.c350", "--to-port", "N1",
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "c4",
            principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "spatial", "frame", "frame.root", "--translation", "[0,0,0]", "--unit", "m",
            "--rationale", "root", principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "spatial", "gravity", "--vector", "[0,0,-9.80665]",
            "--rationale", "gravity", principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "spatial", "place-equipment", "eq.v101", "--frame", "frame.root",
            "--origin", "[0,0,1]", "--shapes", '[{"type":"cylinder","radius":0.5,"height":2,"axis":"z"}]', "--unit", "m",
            "--rationale", "place v101", principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "spatial", "place-nozzle", "eq.v101", "--port", "N1",
            "--position", "[0.5,0,0]", "--direction", "[1,0,0]", "--unit", "m",
            "--rationale", "v101 N1", principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "spatial", "place-nozzle", "eq.v101", "--port", "N2",
            "--position", "[0,0.5,0]", "--direction", "[0,1,0]", "--unit", "m",
            "--rationale", "v101 N2", principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "spatial", "place-equipment", "eq.p101", "--frame", "frame.root",
            "--origin", "[5,0,0.8]", "--shapes", '[{"type":"box","size":[1,1,1]}]', "--unit", "m",
            "--rationale", "place p101", principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "spatial", "place-nozzle", "eq.p101", "--port", "SUC",
            "--position", "[-0.5,0,0]", "--direction", "[-1,0,0]", "--unit", "m",
            "--rationale", "p101 SUC", principals_file=self.pfile, token="tok-sorrel")

    def tearDown(self):
        clear_principal_context()
        core.set_root(self._prev_root)
        self.tmp.cleanup()

    def test_contract_clash_finding_schema_and_waiver_grant_unblocks_handover(self):
        """Real CLI clash --open-clash-findings creates a schema-valid finding, and real 'waiver grant' unblocks handover_freeze."""
        # Place eq.c350 directly in the path of route.l101 to create a real clash
        _ok(self, self.root, "spatial", "place-equipment", "eq.c350", "--frame", "frame.root",
            "--origin", "[2.5,0,0.9]", "--shapes", '[{"type":"box","size":[1,1,1]}]', "--unit", "m",
            "--rationale", "place c350 in clash", principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "spatial", "define-route", "route.l101", "--line", "line.l101", "--frame", "frame.root",
            "--start-port", '{"entity_id":"eq.v101","port_id":"N1"}', "--end-port", '{"entity_id":"eq.p101","port_id":"SUC"}',
            "--segments", '[{"segment_id":"s1","kind":"straight","start":[0.5,0,1.0],"end":[4.5,0,0.8]}]', "--unit", "m",
            "--rationale", "route l101", principals_file=self.pfile, token="tok-sorrel")

        # 1. Real CLI --open-clash-findings must succeed and pass strict validation
        r_chk = _ok(self, self.root, "spatial", "check", "--read-mode", "head", "--kind", "clash", "--record", "--run-id", "chk.clash_1",
                    "--open-clash-findings", "--rationale", "record clash and open findings",
                    principals_file=self.pfile, token="tok-sorrel")
        out = json.loads(r_chk.stdout)
        opened = [e for e in out["events"] if e["type"] == "finding.opened"]
        self.assertEqual(len(opened), 1, f"Expected 1 finding.opened, got {out}")
        v_open = json.loads(_ok(self, self.root, "validate", "--json").stdout)
        self.assertEqual(v_open["errors"], [])
        self.assertTrue(v_open["hash_chain_intact"])

        # 2. handover_freeze is blocked by INV-21.clash_blocks_handover
        r_blk = _cli(self.root, "baseline", "create", "baseline.h1", "--freeze-kind", "handover_freeze",
                     "--required-parties", "owner,client", "--role", "admin", "--actor", "nadia.admin",
                     "--rationale", "attempt handover", principals_file=self.pfile, token="tok-admin")
        assert_rejected_result(self, r_blk, "INV-21.clash_blocks_handover")

        # 3. Grant a real waiver via 'waiver grant' (using targets[]) and verify handover_freeze now succeeds!
        _ok(self, self.root, "propose", "--type", "requirement.defined", "--subject", "req.clash_gap",
            "--payload", json.dumps({"title": "Clash gap", "data": {"verification_method": "analysis", "parameters": {"min_clash_gap_m": 0.0}}}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "define clash req",
            principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "waiver", "grant", "waiver.dev_01", "--requirement", "req.clash_gap",
            "--targets", '[{"subject":"eq.c350<->route.l101"}]',
            "--basis", '{"kind":"engineering_judgment","summary":"Approved field routing deviation"}',
            "--residual-risk", "Low; verified by field fit-up", "--review-by", "2028-01-01",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "waive clash for handover",
            principals_file=self.pfile, token="tok-admin")
        _ok(self, self.root, "baseline", "create", "baseline.h1", "--freeze-kind", "handover_freeze",
            "--required-parties", "owner,client", "--role", "admin", "--actor", "nadia.admin",
            "--rationale", "handover after waiver", principals_file=self.pfile, token="tok-admin")
        v_post = json.loads(_ok(self, self.root, "validate", "--json").stdout)
        self.assertEqual(v_post["errors"], [])

    def test_contract_phase4_cad_write_then_spatial_migrate_apply(self):
        """Real Phase 4 'cad write' (data.geometry_3d) followed by 'spatial migrate --apply' converts known item and opens import_debt for ambiguous item."""
        _ok(self, self.root, "ext-system", "register", "gridform-cad", "--system-role", "b",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "register CAD",
            principals_file=self.pfile, token="tok-admin")
        # Known convertible item: equipment with coord_frame + bounds + unit
        _ok(self, self.root, "cad", "write", "eq.lg801", "--kind", "equipment", "--title", "LG-801",
            "--external-system", "gridform-cad",
            "--geometry", '{"coord_frame":"frame.root","origin":[10,5,1],"bounds":{"min":[9,4,0],"max":[11,6,2]},"unit":"m"}',
            "--attributes", '{"tag":"LG-801"}',
            "--role", "contributor", "--actor", "gridform-bot", "--rationale", "legacy cad known",
            principals_file=self.pfile, token="tok-cad")
        _ok(self, self.root, "cad", "write", "eq.lg803", "--kind", "equipment", "--title", "LG-803",
            "--external-system", "gridform-cad",
            "--geometry", '{"coord_frame":"frame.root","origin":[6000,12000,1000],"envelope":{"type":"sphere","radius":750},"unit":"mm"}',
            "--role", "contributor", "--actor", "gridform-bot", "--rationale", "legacy cad sphere",
            principals_file=self.pfile, token="tok-cad")
        # Ambiguous item: missing unit and unknown coord_frame / no bounds
        _ok(self, self.root, "cad", "write", "eq.lg802", "--kind", "equipment", "--title", "LG-802",
            "--external-system", "gridform-cad",
            "--geometry", '{"origin":[15,5,0]}',
            "--attributes", '{"tag":"LG-802"}',
            "--role", "contributor", "--actor", "gridform-bot", "--rationale", "legacy cad ambiguous",
            principals_file=self.pfile, token="tok-cad")

        dry = json.loads(_ok(self, self.root, "spatial", "migrate").stdout)
        by_id = {x["entity_id"]: x["outcome"] for x in dry["plan"]}
        self.assertEqual(by_id.get("eq.lg801"), "converted")
        self.assertEqual(by_id.get("eq.lg802"), "import_debt")
        self.assertEqual(by_id.get("eq.lg803"), "converted")

        _ok(self, self.root, "spatial", "migrate", "--apply", "--rationale", "opt-in migration",
            principals_file=self.pfile, token="tok-sorrel")
        show_801 = json.loads(_ok(self, self.root, "spatial", "show", "eq.lg801").stdout)
        self.assertIn("frame.root", show_801["frame_chain"])
        self.assertFalse(show_801.get("missing"))
        debts = json.loads(_ok(self, self.root, "import-debt", "list").stdout)
        self.assertTrue(any("eq.lg802" in (d.get("affected_entities") or []) for d in debts.get("import_debt", [])))
        v_mig = json.loads(_ok(self, self.root, "validate", "--json").stdout)
        self.assertEqual(v_mig["errors"], [])
        self.assertTrue(v_mig["hash_chain_intact"])

    def test_contract_slope_not_applicable_unpinned_and_target_filter(self):
        """not_applicable slope check does not pin features, and --target prevents unrelated-edit staleness."""
        _ok(self, self.root, "spatial", "place-equipment", "eq.c350", "--frame", "frame.root",
            "--origin", "[0,6,1]", "--shapes", '[{"type":"box","size":[1,1,1]}]', "--unit", "m",
            "--rationale", "place c350 clear", principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "spatial", "place-nozzle", "eq.c350", "--port", "N1",
            "--position", "[0,-0.5,0]", "--direction", "[0,-1,0]", "--unit", "m",
            "--rationale", "c350 N1", principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "spatial", "define-route", "route.l101", "--line", "line.l101", "--frame", "frame.root",
            "--start-port", '{"entity_id":"eq.v101","port_id":"N1"}', "--end-port", '{"entity_id":"eq.p101","port_id":"SUC"}',
            "--segments", '[{"segment_id":"s1","kind":"straight","start":[0.5,0,1.0],"end":[4.5,0,0.8]}]', "--unit", "m",
            "--rationale", "route l101", principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "spatial", "define-route", "route.l102", "--line", "line.l102", "--frame", "frame.root",
            "--start-port", '{"entity_id":"eq.v101","port_id":"N2"}', "--end-port", '{"entity_id":"eq.c350","port_id":"N1"}',
            "--segments", '[{"segment_id":"u1","kind":"straight","start":[0,0.5,1.0],"end":[0,5.5,1.0]}]', "--unit", "m",
            "--rationale", "route l102", principals_file=self.pfile, token="tok-sorrel")

        # Record slope check (all routes): route.l102 has no slope req -> not_applicable -> must NOT be pinned!
        _ok(self, self.root, "spatial", "check", "--read-mode", "head", "--kind", "slope", "--record", "--run-id", "chk.slope_1",
            "--rationale", "record slope", principals_file=self.pfile, token="tok-sorrel")
        # Record targeted clash check on route.l101 only
        _ok(self, self.root, "spatial", "check", "--read-mode", "head", "--kind", "clash", "--target", "route.l101",
            "--record", "--run-id", "chk.clash_t", "--rationale", "targeted clash",
            principals_file=self.pfile, token="tok-sorrel")

        # Edit route.l102 (unrelated to route.l101's slope)
        _ok(self, self.root, "spatial", "define-route", "route.l102", "--line", "line.l102", "--frame", "frame.root",
            "--start-port", '{"entity_id":"eq.v101","port_id":"N2"}', "--end-port", '{"entity_id":"eq.c350","port_id":"N1"}',
            "--segments", '[{"segment_id":"u1","kind":"straight","start":[0,0.5,1.0],"end":[0,3.0,1.2]},{"segment_id":"u2","kind":"straight","start":[0,3.0,1.2],"end":[0,5.5,1.0]}]',
            "--unit", "m", "--rationale", "reroute l102", principals_file=self.pfile, token="tok-sorrel")

        st_slope = json.loads(_ok(self, self.root, "spatial", "show", "chk.slope_1").stdout)
        self.assertFalse(st_slope["staleness"]["stale"], f"chk.slope_1 should NOT be stale after unrelated route.l102 edit: {st_slope}")

    def test_contract_scalar_req_read_spatial_batch_readonly_check_and_mcp_actor(self):
        """Fixes 5a-5d: scalar req parameters, atomic spatial batch, read-only check with admin token, MCP actor derivation."""
        # 5a: Scalar requirement parameter must not crash 'read' or 'query'
        _ok(self, self.root, "propose", "--type", "requirement.defined", "--subject", "req.scalar_tol",
            "--payload", json.dumps({"title": "Scalar Tol", "data": {"verification_method": "analysis", "parameters": {"endpoint_tolerance_m": 0.01, "min_slope": 0.01}}}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "scalar req",
            principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "read", "eq.v101")
        _ok(self, self.root, "query", "--kind", "coord_frame")

        # 5b: Atomic 'spatial batch' move + reroute leaves segments ok
        _ok(self, self.root, "spatial", "define-route", "route.l101", "--line", "line.l101", "--frame", "frame.root",
            "--start-port", '{"entity_id":"eq.v101","port_id":"N1"}', "--end-port", '{"entity_id":"eq.p101","port_id":"SUC"}',
            "--segments", '[{"segment_id":"s1","kind":"straight","start":[0.5,0,1.0],"end":[4.5,0,0.8]}]', "--unit", "m",
            "--rationale", "initial route", principals_file=self.pfile, token="tok-sorrel")
        batch_ops = [
            {"op": "place-equipment", "equipment_id": "eq.p101", "frame": "frame.root",
             "origin": [6, 0, 0.8], "shapes": [{"type": "box", "size": [1, 1, 1]}], "unit": "m"},
            {"op": "define-route", "route_id": "route.l101", "line": "line.l101", "frame": "frame.root",
             "start_port": {"entity_id": "eq.v101", "port_id": "N1"}, "end_port": {"entity_id": "eq.p101", "port_id": "SUC"},
             "segments": [{"segment_id": "s1", "kind": "straight", "start": [0.5, 0, 1.0], "end": [5.5, 0, 0.8]}], "unit": "m"},
        ]
        _ok(self, self.root, "spatial", "batch", "--ops", json.dumps(batch_ops),
            "--rationale", "atomic move+reroute", principals_file=self.pfile, token="tok-sorrel")
        rc = json.loads(_ok(self, self.root, "spatial", "check", "--read-mode", "head", "--kind", "route_connection", "--target", "route.l101").stdout)
        self.assertEqual(rc["results"][0]["status"], "pass")

        # 5c: Read-only spatial check with admin token must NOT require --role contributor or fail FR-22.identity_binding
        r_ro = _ok(self, self.root, "spatial", "check", "--read-mode", "head", "--kind", "all", principals_file=self.pfile, token="tok-admin")
        self.assertIn("results", json.loads(r_ro.stdout))

        # 5d: MCP spatial_equipment_place derives actor & role from token-bound principal without needing explicit actor/role
        core.set_root(str(self.root))
        set_principal_context(principal_type="agent", assurance="token_bound", actor="sorrel.eng", role="contributor")
        try:
            resp = handle_mcp_message({
                "jsonrpc": "2.0", "id": 10, "method": "tools/call",
                "params": {"name": "spatial_equipment_place", "arguments": {
                    "equipment_id": "eq.c350", "frame": "frame.root", "origin": [0, 8, 1],
                    "shapes": [{"type": "box", "size": [1, 1, 1]}], "unit": "m", "rationale": "mcp token actor",
                }},
            })
            self.assertNotIn("error", resp, f"MCP spatial_equipment_place failed: {resp}")
            self.assertFalse(resp.get("result", {}).get("isError"), f"MCP spatial_equipment_place returned error: {resp}")
        finally:
            clear_principal_context()


    def test_contract_spatial_limits_standard_requirement_schema_and_staleness(self):
        """Fix 1: resolve_spatial_limits reads standard requirement.defined constraints[]/parameters with unit conversion, per-line override, and staleness on revision."""
        # Define a store-wide requirement using standard constraints[] in mm and % (no ad-hoc spatial_check key)
        _ok(self, self.root, "propose", "--type", "requirement.defined", "--subject", "req.sp_global",
            "--payload", json.dumps({
                "title": "Global Spatial Limits",
                "data": {
                    "verification_method": "analysis",
                    "constraints": [
                        {"field": "endpoint_tolerance_m", "op": "<=", "value": 25, "unit": "mm"},
                        {"field": "min_slope", "op": ">=", "value": 1.0, "unit": "%"},
                    ],
                },
            }),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "define global spatial limits",
            principals_file=self.pfile, token="tok-sorrel")
        # Route L101 drops 0.2m over 4.0m => 5% slope, endpoint gap 20mm (within 25mm tolerance)
        _ok(self, self.root, "spatial", "define-route", "route.l101", "--line", "line.l101", "--frame", "frame.root",
            "--start-port", '{"entity_id":"eq.v101","port_id":"N1"}', "--end-port", '{"entity_id":"eq.p101","port_id":"SUC"}',
            "--segments", '[{"segment_id":"s1","kind":"straight","start":[0.52,0,1.0],"end":[4.5,0,0.8]}]',
            "--unit", "m", "--rationale", "route with 20mm start gap and 5% slope",
            principals_file=self.pfile, token="tok-sorrel")

        _ok(self, self.root, "spatial", "check", "--read-mode", "head", "--kind", "route_connection",
            "--target", "route.l101", "--record", "--run-id", "chk.rc_lim",
            "--rationale", "record rc with 25mm tol", principals_file=self.pfile, token="tok-sorrel")
        r1 = json.loads(_ok(self, self.root, "spatial", "show", "chk.rc_lim").stdout)["check_run"]
        self.assertEqual(r1["results"][0]["status"], "pass")
        self.assertAlmostEqual(r1["results"][0]["details"]["tolerance_m"], 0.025, places=6)

        _ok(self, self.root, "spatial", "check", "--read-mode", "head", "--kind", "slope",
            "--target", "route.l101", "--record", "--run-id", "chk.sl_lim",
            "--rationale", "record slope with 1% min", principals_file=self.pfile, token="tok-sorrel")
        s1 = json.loads(_ok(self, self.root, "spatial", "show", "chk.sl_lim").stdout)["check_run"]
        self.assertEqual(s1["results"][0]["status"], "pass")
        self.assertAlmostEqual(s1["results"][0]["details"]["required_min_slope"], 0.01, places=6)

        # Revise the requirement to tighten endpoint_tolerance_m to 5mm and min_slope to 10%
        _ok(self, self.root, "propose", "--type", "entity.revised", "--subject", "req.sp_global",
            "--payload", json.dumps({
                "data": {
                    "constraints": [
                        {"field": "endpoint_tolerance_m", "op": "<=", "value": 5, "unit": "mm"},
                        {"field": "min_slope", "op": ">=", "value": 10.0, "unit": "%"},
                    ],
                },
            }),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "tighten spatial limits",
            principals_file=self.pfile, token="tok-sorrel")

        # Both recorded checks must now be stale
        st_rc = json.loads(_ok(self, self.root, "spatial", "show", "chk.rc_lim").stdout)
        st_sl = json.loads(_ok(self, self.root, "spatial", "show", "chk.sl_lim").stdout)
        self.assertTrue(st_rc["staleness"]["stale"], f"chk.rc_lim should be stale after requirement revision: {st_rc}")
        self.assertTrue(st_sl["staleness"]["stale"], f"chk.sl_lim should be stale after requirement revision: {st_sl}")

        # Rerun must produce fail under the tightened limits
        r2 = json.loads(_ok(self, self.root, "spatial", "check", "--read-mode", "head", "--kind", "route_connection", "--target", "route.l101").stdout)
        self.assertEqual(r2["results"][0]["status"], "fail")
        self.assertAlmostEqual(r2["results"][0]["details"]["tolerance_m"], 0.005, places=6)
        s2 = json.loads(_ok(self, self.root, "spatial", "check", "--read-mode", "head", "--kind", "slope", "--target", "route.l101").stdout)
        self.assertEqual(s2["results"][0]["status"], "fail")
        self.assertAlmostEqual(s2["results"][0]["details"]["required_min_slope"], 0.10, places=6)

        # Per-line targeted override restores pass for line.l101 specifically
        _ok(self, self.root, "propose", "--type", "requirement.defined", "--subject", "req.l101_slope",
            "--payload", json.dumps({
                "title": "Line 101 Specific Slope",
                "data": {
                    "verification_method": "analysis",
                    "target": "line.l101",
                    "parameters": {"min_slope": {"value": 2, "unit": "%"}},
                },
            }),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "line-specific slope override",
            principals_file=self.pfile, token="tok-sorrel")
        s3 = json.loads(_ok(self, self.root, "spatial", "check", "--read-mode", "head", "--kind", "slope", "--target", "route.l101").stdout)
        self.assertEqual(s3["results"][0]["status"], "pass")
        self.assertAlmostEqual(s3["results"][0]["details"]["required_min_slope"], 0.02, places=6)

    def test_contract_waiver_by_clash_finding_id_clears_handover_and_stays_active(self):
        """Fix 2: Waiver granted on a spatial_clash finding ID satisfies live-clash handover_freeze and stays active (not ready_to_close) in waiver list."""
        # Create a real clash between eq.v101 (origin [0,0,1], box 1x1x1) and eq.p101 (move to [0.5,0,1])
        _ok(self, self.root, "spatial", "place-equipment", "eq.p101", "--frame", "frame.root",
            "--origin", "[0.5,0,1]", "--shapes", '[{"type":"box","size":[1,1,1]}]', "--unit", "m",
            "--rationale", "force clash with eq.v101", principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "propose", "--type", "requirement.defined", "--subject", "req.no_clash",
            "--payload", json.dumps({"title": "No Clashes", "data": {"verification_method": "analysis", "constraints": [{"field": "min_clash_gap_m", "op": ">=", "value": 0, "unit": "m"}]}}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "clash req",
            principals_file=self.pfile, token="tok-sorrel")

        chk = json.loads(_ok(self, self.root, "spatial", "check", "--read-mode", "head", "--kind", "clash", "--open-clash-findings",
            "--rationale", "open clash finding", principals_file=self.pfile, token="tok-sorrel").stdout)
        evts = [e for e in (chk.get("events") or []) if e.get("type") == "finding.opened"]
        self.assertTrue(evts, f"Expected opened clash finding: {chk}")
        fid = evts[0]["subject"]

        # Handover freeze must fail before waiver
        r_block = _cli(self.root, "baseline", "create", "base.ho_fail", "--freeze-kind", "handover_freeze",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "try handover",
            principals_file=self.pfile, token="tok-admin")
        assert_rejected_result(self, r_block, "INV-21.clash_blocks_handover")

        # Grant waiver targeting ONLY the clash finding ID
        _ok(self, self.root, "waiver", "grant", "waiver.clash_f1",
            "--requirement", "req.no_clash",
            "--target", fid,
            "--residual-risk", "Temporary skid interference accepted for phase 1 handover", "--expires-at", "2027-12-31T00:00:00Z",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "waive clash finding",
            principals_file=self.pfile, token="tok-admin")

        # waiver list must NOT mark it ready_to_close while the clash/finding is still open
        wlist = json.loads(_ok(self, self.root, "waiver", "list", "--json").stdout)
        wrec = next(w for w in wlist["waivers"] if w["id"] == "waiver.clash_f1")
        self.assertEqual(wrec["state"], "active", f"Expected waiver state 'active', not 'ready_to_close': {wrec}")

        # Handover freeze must now succeed (finding-ID waiver clears both finding and live_clash blockers)
        _ok(self, self.root, "baseline", "create", "base.ho_ok", "--freeze-kind", "handover_freeze",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "handover with waived clash",
            principals_file=self.pfile, token="tok-admin")

    def test_contract_pairwise_target_and_semantics(self):
        """Fix 3: --target A,B uses AND semantics on pairwise checks (clash/clearance), while single --target A checks A against all others."""
        # 3 equipment objects: eq.v101, eq.p101, eq.c350
        # Pairwise AND with 2 targets: only eq.p101<->eq.v101 evaluated and pinned
        _ok(self, self.root, "spatial", "check", "--read-mode", "head", "--kind", "clash",
            "--target", "eq.v101,eq.p101", "--record", "--run-id", "chk.clash_ab",
            "--rationale", "AND target check", principals_file=self.pfile, token="tok-sorrel")
        r_pair = json.loads(_ok(self, self.root, "spatial", "show", "chk.clash_ab").stdout)["check_run"]
        self.assertEqual(len(r_pair["results"]), 1)
        self.assertEqual(set(r_pair["results"][0]["entities"]), {"eq.v101", "eq.p101"})
        self.assertNotIn("eq.c350", r_pair["feature_versions"])

        # Moving unrelated eq.c350 must NOT invalidate chk.clash_ab
        _ok(self, self.root, "spatial", "place-equipment", "eq.c350", "--frame", "frame.root",
            "--origin", "[0,9,1]", "--shapes", '[{"type":"box","size":[1,1,1]}]', "--unit", "m",
            "--rationale", "move unrelated eq.c350", principals_file=self.pfile, token="tok-sorrel")
        st_ab = json.loads(_ok(self, self.root, "spatial", "show", "chk.clash_ab").stdout)
        self.assertFalse(st_ab["staleness"]["stale"], f"chk.clash_ab should stay fresh when eq.c350 moves: {st_ab}")

        # Single target eq.v101 checks eq.v101 against both eq.p101 and eq.c350
        r_one = json.loads(_ok(self, self.root, "spatial", "check", "--read-mode", "head", "--kind", "clash", "--target", "eq.v101").stdout)
        self.assertEqual(len(r_one["results"]), 2)
        for res in r_one["results"]:
            self.assertIn("eq.v101", res["entities"])

    def test_contract_strict_validate_governed_state_is_info_not_warning(self):
        """Fix 4: validate --strict reports waived open findings and properly linked import_debt as info, skips missing spatial-only constraint fields, and still warns on ungoverned open findings."""
        # 1. Spatial requirement with constraints on spatial-check-only field targeting eq.v101 (which has no min_slope field)
        _ok(self, self.root, "propose", "--type", "requirement.defined", "--subject", "req.sp_val",
            "--payload", json.dumps({
                "title": "Spatial Limit Req",
                "data": {
                    "verification_method": "analysis",
                    "target": "eq.v101",
                    "constraints": [{"field": "min_clash_gap_m", "op": ">=", "value": 0, "unit": "m"}],
                },
            }),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "spatial limit req",
            "--evidence", "Project BoD spatial check tolerances",
            principals_file=self.pfile, token="tok-sorrel")

        # 2. Properly linked import_debt (source_passage + reason)
        _ok(self, self.root, "propose", "--type", "entity.created", "--subject", "doc.legacy",
            "--payload", json.dumps({"kind": "document", "title": "Legacy Plot Plan", "data": {"revision": "Rev 0"}}),
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "register legacy doc",
            "--evidence", "Legacy brownfield drawing register",
            principals_file=self.pfile, token="tok-sorrel")
        _ok(self, self.root, "import-debt", "open", "import_debt.legacy_1",
            "--doc-id", "doc.legacy", "--field", "cad_geometry",
            "--span-text", "unitless legacy envelope", "--reason", "Legacy geometry lacks declared unit",
            "--target-schema-item", "cad_geometry", "--affected-entities", "eq.c350",
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "linked import debt",
            principals_file=self.pfile, token="tok-sorrel")

        # 3. Open clash finding covered by an active waiver
        _ok(self, self.root, "spatial", "place-equipment", "eq.p101", "--frame", "frame.root",
            "--origin", "[0.5,0,1]", "--shapes", '[{"type":"box","size":[1,1,1]}]', "--unit", "m",
            "--rationale", "force clash", principals_file=self.pfile, token="tok-sorrel")
        chk = json.loads(_ok(self, self.root, "spatial", "check", "--read-mode", "head", "--kind", "clash", "--open-clash-findings",
            "--rationale", "open clash finding", principals_file=self.pfile, token="tok-sorrel").stdout)
        fid = [e for e in chk["events"] if e["type"] == "finding.opened"][0]["subject"]
        _ok(self, self.root, "waiver", "grant", "waiver.clash_val",
            "--requirement", "req.sp_val", "--target", f"{fid}.clash",
            "--residual-risk", "Accepted temporary overlap", "--expires-at", "2027-12-31T00:00:00Z",
            "--role", "admin", "--actor", "nadia.admin", "--rationale", "waive clash",
            principals_file=self.pfile, token="tok-admin")

        # validate --strict --json must pass with 0 blocking warnings and governed items in info
        v_clean = json.loads(_ok(self, self.root, "validate", "--strict", "--json").stdout)
        self.assertTrue(v_clean["ok"], f"Expected strict validate ok=True for governed state: {v_clean}")
        self.assertEqual(v_clean["blocking_warnings_count"], 0, f"Unexpected blocking warnings: {v_clean['warnings']}")
        info_text = "\n".join(v_clean["info"])
        self.assertIn("INV-09.open_finding", info_text)
        self.assertIn("INV-14.provisional", info_text)

        # Adding an UNWAIVED open finding must cause validate --strict to fail with a blocking warning
        _ok(self, self.root, "finding", "open", "finding.unwaived_1", "--target", "eq.c350",
            "--claim", "Ungoverned field defect",
            "--evidence-artifact", '{"sha256":"abc123","uri":"file://photo.jpg"}',
            "--role", "contributor", "--actor", "sorrel.eng", "--rationale", "open unwaived finding",
            principals_file=self.pfile, token="tok-sorrel")
        r_fail = _cli(self.root, "validate", "--strict", "--json")
        self.assertEqual(r_fail.returncode, 1)
        v_fail = json.loads(r_fail.stdout)
        self.assertFalse(v_fail["ok"])
        self.assertGreaterEqual(v_fail["blocking_warnings_count"], 1)

if __name__ == "__main__":
    unittest.main()
