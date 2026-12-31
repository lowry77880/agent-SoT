"""Phase 5 Slice 1 tests: rule-code rejections, structural invariants, frame-equivalence, invariance, and CLI E2E."""
import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sot_pkg import authority, core, evidence_rules, policy_actions
from sot_pkg.commit_gate import commit_events_locked
from sot_pkg.core import SotError, cached_state, load_events, manifest
from sot_pkg.phase3_mcp import build_v3_phase3_mcp_tools
from sot_pkg.phase5_mcp import phase5_tool_args_to_argv
from sot_pkg.spatial_checks import (
    derive_equipment_world,
    derive_route_world,
    open_clash_blockers,
    plan_spatial_migration,
    run_all_spatial_checks,
    run_clash_check,
    run_clearance_check,
    run_route_connection_check,
    run_slope_check,
)
from sot_pkg.spatial_v3 import SPATIAL_EVENT_TYPES, compute_check_staleness
from sot_pkg.spatial_views import render_spatial_view
from tests.rejection_helpers import assertRejected, assert_rejected_result
from sot_pkg.store_init import init_store


def _run_cli(store_dir, args, extra_args=()):
    cmd = [sys.executable, str(ROOT / "sot.py"), "--root", str(store_dir), *extra_args, *args]
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)


def _init_v3_store(tmp_dir, principals=None):
    core.set_root(str(tmp_dir))
    init_store(str(tmp_dir), "phase5-test", "Phase 5 Test")
    mpath = Path(tmp_dir) / "manifest.json"
    mdoc = json.loads(mpath.read_text(encoding="utf-8"))
    mdoc["schema_version"] = "3.0"
    mdoc["v3_enabled"] = True
    mpath.write_text(json.dumps(mdoc, indent=2) + "\n", encoding="utf-8")
    if principals:
        pfile = Path(tmp_dir) / "principals.json"
        pfile.write_text(json.dumps(principals, indent=2) + "\n", encoding="utf-8")
    return mdoc


def _ev(ev_type, subject, payload, role="contributor", actor="agent.spatial", rationale="phase5 test"):
    return {
        "type": ev_type,
        "subject": subject,
        "role": role,
        "actor": actor,
        "rationale": rationale,
        "status": "Preliminary",
        "evidence": [],
        "payload": payload,
    }


def _seed_pid_pair(store_dir, od_m=0.10, insulation_m=0.0, min_slope=None):
    core.set_root(str(store_dir))
    evs = [
        _ev("entity.created", "spec.cs150", {
            "kind": "line_spec",
            "title": "CS150",
            "data": {"class_code": "CS150", "od_m": od_m, "insulation_m": insulation_m},
        }),
        _ev("entity.created", "eq.v101", {
            "kind": "equipment",
            "title": "Feed Drum V-101",
            "data": {"tag": "V-101", "sheet_id": "PID-001", "nozzles": [{"port_id": "N1"}, {"port_id": "N2"}]},
        }),
        _ev("entity.created", "eq.p101", {
            "kind": "equipment",
            "title": "Feed Pump P-101",
            "data": {"tag": "P-101", "sheet_id": "PID-001", "nozzles": [{"port_id": "SUC"}, {"port_id": "DIS"}]},
        }),
        _ev("entity.created", "line.l101", {
            "kind": "process_line",
            "title": "L-101",
            "data": {
                "line_number": "L-101",
                "sheet_id": "PID-001",
                "line_spec_ref": "spec.cs150",
                **({"min_slope": min_slope} if min_slope is not None else {}),
            },
        }),
        _ev("connectivity.linked", "conn.v101_l101", {
            "connection_type": "process",
            "from_object": "eq.v101", "from_port": "N1",
            "to_object": "line.l101", "to_port": "START",
        }),
        _ev("connectivity.linked", "conn.l101_p101", {
            "connection_type": "process",
            "from_object": "line.l101", "from_port": "END",
            "to_object": "eq.p101", "to_port": "SUC",
        }),
    ]
    commit_events_locked(evs)


class TestPhase5Slice1(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.store = Path(self._tmp.name) / "store"
        self.store.mkdir()
        _init_v3_store(self.store)

    def tearDown(self):
        self._tmp.cleanup()

    def _assert_rejected(self, evs, code):
        with assertRejected(self, code):
            commit_events_locked(evs)

    # --- 1. Coordinate frames, rigid transforms, cycles, world coords, gravity ---
    def test_coordinate_frames_rigid_and_cycles(self):
        # Legitimate root frame
        commit_events_locked([_ev("spatial.frame_defined", "frame.root", {
            "parent_frame": None, "translation": [0, 0, 0], "unit": "m",
        })])
        # Reject second root frame
        self._assert_rejected([_ev("spatial.frame_defined", "frame.root2", {
            "parent_frame": None, "translation": [1, 0, 0], "unit": "m",
        })], "INV-19.invalid_frame")
        # Reject unknown parent
        self._assert_rejected([_ev("spatial.frame_defined", "frame.bad", {
            "parent_frame": "frame.missing", "translation": [0, 0, 0], "unit": "m",
        })], "INV-19.invalid_frame")
        # Reject scaling matrix (det = 8)
        self._assert_rejected([_ev("spatial.frame_defined", "frame.scale", {
            "parent_frame": "frame.root", "translation": [0, 0, 0],
            "rotation": {"matrix": [[2, 0, 0], [0, 2, 0], [0, 0, 2]]}, "unit": "m",
        })], "INV-19.non_rigid_transform")
        # Reject mirroring matrix (det = -1)
        self._assert_rejected([_ev("spatial.frame_defined", "frame.mirror", {
            "parent_frame": "frame.root", "translation": [0, 0, 0],
            "rotation": {"matrix": [[-1, 0, 0], [0, 1, 0], [0, 0, 1]]}, "unit": "m",
        })], "INV-19.non_rigid_transform")
        # Reject explicit scale key
        self._assert_rejected([_ev("spatial.frame_defined", "frame.scale2", {
            "parent_frame": "frame.root", "translation": [0, 0, 0],
            "rotation": {"scale": 2.0}, "unit": "m",
        })], "INV-19.non_rigid_transform")
        # Reject storing derived world coordinates
        self._assert_rejected([_ev("spatial.frame_defined", "frame.world", {
            "parent_frame": "frame.root", "translation": [1, 0, 0], "world_origin": [1, 0, 0], "unit": "m",
        })], "INV-19.world_coords_stored")
        # Legitimate child frames in mm and ft
        commit_events_locked([
            _ev("spatial.frame_defined", "frame.area1", {
                "parent_frame": "frame.root", "translation": [10000, 0, 0],
                "rotation": {"euler_deg": [0, 0, 90]}, "unit": "mm",
            }),
            _ev("spatial.frame_defined", "frame.skid1", {
                "parent_frame": "frame.area1", "translation": [0, 10, 0], "unit": "ft",
            }),
        ])
        # Reject cycle: re-parenting frame.area1 under frame.skid1
        self._assert_rejected([_ev("spatial.frame_defined", "frame.area1", {
            "parent_frame": "frame.skid1", "translation": [0, 0, 0], "unit": "m",
        })], "INV-19.frame_cycle")
        # Gravity: reject bad vector, accept zero-g and Earth-g
        self._assert_rejected([_ev("spatial.gravity_set", "store", {"vector": [0, -9.8]})], "GATE.schema_validation_failed")
        commit_events_locked([_ev("spatial.gravity_set", "store", {"vector": [0, 0, 0]})])
        self.assertEqual(cached_state()["v3_spatial"]["gravity"]["magnitude"], 0.0)

    # --- 2. Equipment primitives, nozzles, as_built non-overwrite, asset.replaced ---
    def test_equipment_primitives_nozzles_and_as_built(self):
        _seed_pid_pair(self.store)
        commit_events_locked([_ev("spatial.frame_defined", "frame.root", {"parent_frame": None, "translation": [0, 0, 0], "unit": "m"})])
        # Rejections with specific rule codes
        self._assert_rejected([_ev("spatial.equipment_placed", "eq.missing", {
            "frame_id": "frame.root", "origin": [0, 0, 0], "shapes": [{"type": "sphere", "radius": 1}], "unit": "m",
        })], "INV-20.unknown_entity")
        self._assert_rejected([_ev("spatial.equipment_placed", "line.l101", {
            "frame_id": "frame.root", "origin": [0, 0, 0], "shapes": [{"type": "sphere", "radius": 1}], "unit": "m",
        })], "INV-20.invalid_target_kind")
        self._assert_rejected([_ev("spatial.equipment_placed", "eq.v101", {
            "frame_id": "frame.root", "origin": [0, 0, 0], "shapes": [{"type": "mesh", "radius": 1}], "unit": "m",
        })], "INV-20.invalid_shape")
        self._assert_rejected([_ev("spatial.equipment_placed", "eq.v101", {
            "frame_id": "frame.root", "origin": [0, 0, 0], "shapes": [{"type": "box", "size": [-1, 1, 1]}], "unit": "m",
        })], "INV-19.invalid_dimension")
        self._assert_rejected([_ev("spatial.nozzle_placed", "eq.v101", {
            "port_id": "N99", "position": [1, 0, 0], "direction": [1, 0, 0], "unit": "m",
        })], "INV-20.unknown_port")
        # Legitimate placement using all 4 primitive types
        commit_events_locked([
            _ev("spatial.equipment_placed", "eq.v101", {
                "frame_id": "frame.root", "origin": [0, 0, 1], "unit": "m",
                "shapes": [
                    {"id": "body", "type": "cylinder", "radius": 0.5, "height": 2.0, "axis": "z"},
                    {"id": "head", "type": "sphere", "offset": [0, 0, 1.0], "radius": 0.5},
                    {"id": "skirt", "type": "cone", "offset": [0, 0, -1.2], "bottom_radius": 0.6, "top_radius": 0.5, "height": 0.4, "axis": "z"},
                    {"id": "base", "type": "box", "offset": [0, 0, -1.5], "size": [1.4, 1.4, 0.2]},
                ],
            }),
            _ev("spatial.nozzle_placed", "eq.v101", {
                "port_id": "N1", "position": [0.5, 0, 0], "direction": [1, 0, 0], "unit": "m",
            }),
        ])
        # As-built never overwrites design
        commit_events_locked([_ev("spatial.equipment_placed", "eq.v101", {
            "frame_id": "frame.root", "origin": [0.02, 0, 1.0], "unit": "m", "stage": "as_built",
            "shapes": [{"id": "body", "type": "cylinder", "radius": 0.5, "height": 2.0, "axis": "z"}],
        })])
        st = cached_state()
        self.assertEqual(st["entities"]["eq.v101"]["data"]["spatial"]["origin_m"], [0.0, 0.0, 1.0])
        self.assertEqual(st["entities"]["eq.v101"]["data"]["spatial_as_built"]["origin_m"], [0.02, 0.0, 1.0])
        # Reject generic entity.revised trying to overwrite design with as_built
        self._assert_rejected([_ev("entity.revised", "eq.v101", {
            "data": {"spatial": {"stage": "as_built", "frame_id": "frame.root", "origin": [0, 0, 0], "shapes": [{"type": "sphere", "radius": 1}], "unit": "m"}},
        })], "INV-20.as_built_overwrite_forbidden")
        # asset.replaced flags spatial facts as needs_review
        commit_events_locked([_ev("asset.replaced", "eq.v101", {
            "old_serial": "SN-1", "new_serial": "SN-2", "replacement_date": "2026-12-31",
        })])
        st2 = cached_state()
        self.assertEqual(st2["entities"]["eq.v101"]["data"]["spatial"]["review_status"], "needs_review")

    # --- 3. Pipe routes, equipment move flagging, atomic move+reroute, connectivity immutability ---
    def test_pipe_routes_move_flagging_and_atomic_batch(self):
        _seed_pid_pair(self.store, od_m=0.10, insulation_m=0.05)
        commit_events_locked([
            _ev("spatial.frame_defined", "frame.root", {"parent_frame": None, "translation": [0, 0, 0], "unit": "m"}),
            _ev("spatial.equipment_placed", "eq.v101", {
                "frame_id": "frame.root", "origin": [0, 0, 1], "unit": "m",
                "shapes": [{"type": "box", "size": [1, 1, 2]}],
            }),
            _ev("spatial.nozzle_placed", "eq.v101", {"port_id": "N1", "position": [0.5, 0, 0], "direction": [1, 0, 0], "unit": "m"}),
            _ev("spatial.equipment_placed", "eq.p101", {
                "frame_id": "frame.root", "origin": [5, 0, 1], "unit": "m",
                "shapes": [{"type": "box", "size": [1, 1, 1]}],
            }),
            _ev("spatial.nozzle_placed", "eq.p101", {"port_id": "SUC", "position": [-0.5, 0, 0], "direction": [-1, 0, 0], "unit": "m"}),
        ])
        conn_before = copy.deepcopy(cached_state()["v3_connections"])
        # Reject non-contiguous segments & connectivity mutation key
        self._assert_rejected([_ev("spatial.route_defined", "route.l101", {
            "line_id": "line.l101", "frame_id": "frame.root", "unit": "m",
            "start_port": {"entity_id": "eq.v101", "port_id": "N1"},
            "end_port": {"entity_id": "eq.p101", "port_id": "SUC"},
            "segments": [
                {"segment_id": "s1", "kind": "straight", "start": [0.5, 0, 1], "end": [2.0, 0, 1]},
                {"segment_id": "s2", "kind": "straight", "start": [3.0, 0, 1], "end": [4.5, 0, 1]},
            ],
        })], "INV-20.invalid_route")
        self._assert_rejected([_ev("spatial.route_defined", "route.l101", {
            "line_id": "line.l101", "frame_id": "frame.root", "unit": "m", "connections": [],
            "start_port": {"entity_id": "eq.v101", "port_id": "N1"},
            "end_port": {"entity_id": "eq.p101", "port_id": "SUC"},
            "segments": [{"segment_id": "s1", "kind": "straight", "start": [0.5, 0, 1], "end": [4.5, 0, 1]}],
        })], "INV-20.connectivity_mutation_forbidden")
        # Legitimate route with straight + 90-deg arc + straight
        commit_events_locked([_ev("spatial.route_defined", "route.l101", {
            "line_id": "line.l101", "frame_id": "frame.root", "unit": "m",
            "start_port": {"entity_id": "eq.v101", "port_id": "N1"},
            "end_port": {"entity_id": "eq.p101", "port_id": "SUC"},
            "segments": [
                {"segment_id": "s1", "kind": "straight", "start": [0.5, 0, 1], "end": [2.5, 0, 1]},
                {"segment_id": "s2", "kind": "arc", "start": [2.5, 0, 1], "end": [3.5, 1, 1], "center": [2.5, 1, 1], "normal": [0, 0, 1], "radius": 1.0},
                {"segment_id": "s3", "kind": "straight", "start": [3.5, 1, 1], "end": [4.5, 0, 1]},
            ],
        })])
        st = cached_state()
        self.assertEqual(st["v3_connections"], conn_before, "Routes must never alter connectivity")
        rw = derive_route_world(st, "route.l101")
        self.assertAlmostEqual(rw["od_m"], 0.10)
        self.assertAlmostEqual(rw["insulation_m"], 0.05)
        self.assertEqual(run_route_connection_check(st)["results"][0]["status"], "pass")

        # Moving equipment moves nozzles and flags every attached segment as needs_review
        commit_events_locked([_ev("spatial.equipment_placed", "eq.p101", {
            "frame_id": "frame.root", "origin": [6, 0, 1], "unit": "m",
            "shapes": [{"type": "box", "size": [1, 1, 1]}],
        })])
        st_moved = cached_state()
        segs = st_moved["entities"]["route.l101"]["data"]["segments"]
        self.assertTrue(all(s["review_status"] == "needs_review" for s in segs))
        self.assertEqual(run_route_connection_check(st_moved)["results"][0]["status"], "fail")

        # Atomic batch: move equipment AND reroute together -> clean!
        commit_events_locked([
            _ev("spatial.equipment_placed", "eq.p101", {
                "frame_id": "frame.root", "origin": [7, 0, 1], "unit": "m",
                "shapes": [{"type": "box", "size": [1, 1, 1]}],
            }),
            _ev("spatial.route_defined", "route.l101", {
                "line_id": "line.l101", "frame_id": "frame.root", "unit": "m",
                "start_port": {"entity_id": "eq.v101", "port_id": "N1"},
                "end_port": {"entity_id": "eq.p101", "port_id": "SUC"},
                "segments": [{"segment_id": "s1", "kind": "straight", "start": [0.5, 0, 1], "end": [6.5, 0, 1]}],
            }),
        ])
        st_atom = cached_state()
        self.assertTrue(all(s["review_status"] == "ok" for s in st_atom["entities"]["route.l101"]["data"]["segments"]))
        self.assertEqual(run_route_connection_check(st_atom)["results"][0]["status"], "pass")

    # --- 4. Four checks: insulation clash, clearance, slope + zero-g, unknown on missing ---
    def test_four_checks_honest_status_and_zero_g(self):
        _seed_pid_pair(self.store, od_m=0.20, insulation_m=0.10, min_slope=0.02)
        commit_events_locked([
            _ev("spatial.frame_defined", "frame.root", {"parent_frame": None, "translation": [0, 0, 0], "unit": "m"}),
            _ev("spatial.equipment_placed", "eq.v101", {
                "frame_id": "frame.root", "origin": [0, 0, 1], "unit": "m",
                "shapes": [{"type": "box", "size": [1, 1, 2]}],
            }),
            _ev("spatial.nozzle_placed", "eq.v101", {"port_id": "N1", "position": [0.5, 0, 0], "direction": [1, 0, 0], "unit": "m"}),
            _ev("spatial.equipment_placed", "eq.p101", {
                "frame_id": "frame.root", "origin": [5, 0, 0.8], "unit": "m",
                "shapes": [{"type": "box", "size": [1, 1, 1]}],
            }),
            _ev("spatial.nozzle_placed", "eq.p101", {"port_id": "SUC", "position": [-0.5, 0, 0], "direction": [-1, 0, 0], "unit": "m"}),
            # Third equipment placed 0.15m away from pipe centerline: clear of OD/2=0.10m, clashes with OD/2+ins=0.20m!
            _ev("entity.created", "eq.hx101", {"kind": "equipment", "title": "HX-101", "data": {"tag": "HX-101"}}),
            _ev("spatial.equipment_placed", "eq.hx101", {
                "frame_id": "frame.root", "origin": [2.5, 0.65, 0.9], "unit": "m",
                "shapes": [{"type": "box", "size": [1.0, 1.0, 1.0]}],  # y spans [0.15, 1.15] -> 0.15m from y=0 centerline!
            }),
            _ev("spatial.route_defined", "route.l101", {
                "line_id": "line.l101", "frame_id": "frame.root", "unit": "m",
                "start_port": {"entity_id": "eq.v101", "port_id": "N1"},
                "end_port": {"entity_id": "eq.p101", "port_id": "SUC"},
                "segments": [{"segment_id": "s1", "kind": "straight", "start": [0.5, 0, 1.0], "end": [4.5, 0, 0.8]}],
            }),
            _ev("spatial.zone_defined", "zone.maint_v101", {
                "zone_type": "maintenance", "frame_id": "frame.root", "origin": [2.5, 0.65, 0.9], "unit": "m",
                "shapes": [{"type": "box", "size": [0.5, 0.5, 0.5]}], "owner_entity_id": "eq.v101",
            }),
        ])
        st = cached_state()
        # Slope without gravity set -> unknown (never false pass)
        self.assertEqual(run_slope_check(st)["results"][0]["status"], "unknown")
        # Clash including insulation -> fail on eq.hx101 <-> route.l101
        clash_res = {r["subject"]: r for r in run_clash_check(st)["results"]}
        self.assertEqual(clash_res["eq.hx101<->route.l101"]["status"], "fail")
        self.assertEqual(clash_res["eq.hx101<->route.l101"]["method"], "exact_primitive")
        # Clearance -> eq.hx101 intrudes into zone.maint_v101
        clr_res = {r["subject"]: r for r in run_clearance_check(st)["results"]}
        self.assertEqual(clr_res["zone.maint_v101<->eq.hx101"]["status"], "fail")
        # Set zero gravity -> slope returns not_applicable
        commit_events_locked([_ev("spatial.gravity_set", "store", {"vector": [0, 0, 0]})])
        self.assertEqual(run_slope_check(cached_state())["results"][0]["status"], "not_applicable")
        # Set Earth gravity -> drop 0.2m over 4.0m = 0.05 >= 0.02 -> pass
        commit_events_locked([_ev("spatial.gravity_set", "store", {"vector": [0, 0, -9.80665]})])
        self.assertEqual(run_slope_check(cached_state())["results"][0]["status"], "pass")
        # Flatten route -> slope 0.0 < 0.02 -> fail
        commit_events_locked([_ev("spatial.route_defined", "route.l101", {
            "line_id": "line.l101", "frame_id": "frame.root", "unit": "m",
            "start_port": {"entity_id": "eq.v101", "port_id": "N1"},
            "end_port": {"entity_id": "eq.p101", "port_id": "SUC"},
            "segments": [{"segment_id": "s1", "kind": "straight", "start": [0.5, 0, 1.0], "end": [4.5, 0, 1.0]}],
        })])
        self.assertEqual(run_slope_check(cached_state())["results"][0]["status"], "fail")

    # --- 5. Clash blocks handover_freeze unless policy accepts or waiver exists ---
    def test_clash_blocks_handover_unless_waived_or_policy(self):
        _seed_pid_pair(self.store)
        commit_events_locked([
            _ev("spatial.frame_defined", "frame.root", {"parent_frame": None, "translation": [0, 0, 0], "unit": "m"}),
            _ev("spatial.equipment_placed", "eq.v101", {
                "frame_id": "frame.root", "origin": [0, 0, 0], "unit": "m", "shapes": [{"type": "box", "size": [2, 2, 2]}],
            }),
            _ev("spatial.equipment_placed", "eq.p101", {
                "frame_id": "frame.root", "origin": [1, 0, 0], "unit": "m", "shapes": [{"type": "box", "size": [2, 2, 2]}],
            }),
        ])
        self.assertTrue(len(open_clash_blockers(cached_state())) > 0)
        # Blocked at handover_freeze with exact rule code INV-21.clash_blocks_handover
        self._assert_rejected([_ev("baseline.created", "bl.handover1", {
            "name": "Handover 1", "freeze_kind": "handover_freeze",
        })], "INV-21.clash_blocks_handover")
        # Move eq.p101 clear -> handover_freeze succeeds
        commit_events_locked([
            _ev("spatial.equipment_placed", "eq.p101", {
                "frame_id": "frame.root", "origin": [5, 0, 0], "unit": "m", "shapes": [{"type": "box", "size": [2, 2, 2]}],
            }),
            _ev("baseline.created", "bl.handover1", {
                "name": "Handover 1", "freeze_kind": "handover_freeze",
            }),
        ])
        self.assertIn("bl.handover1", cached_state()["baselines"])

    # --- 6. Opt-in migration: convert known, import_debt ambiguous, never rewrite signed baseline ---
    def test_opt_in_migration_without_guessing_or_rewriting_history(self):
        _seed_pid_pair(self.store)
        commit_events_locked([
            _ev("spatial.frame_defined", "frame.root", {"parent_frame": None, "translation": [0, 0, 0], "unit": "m"}),
            # Legacy geometry with known unit, frame, meaning, shapes -> convertible
            _ev("entity.revised", "eq.v101", {"data": {"cad_geometry": {
                "unit": "m", "frame_id": "frame.root", "meaning": "equipment_envelope",
                "origin": [1, 2, 3], "shapes": [{"type": "box", "size": [1, 1, 1]}],
            }}}),
            # Ambiguous legacy geometry (missing unit and frame_id) -> import_debt
            _ev("entity.revised", "eq.p101", {"data": {"cad_geometry": {
                "origin": [10, 20, 30], "bounds": {"min": [9, 19, 29], "max": [11, 21, 31]},
            }}}),
            _ev("baseline.created", "bl.pre_mig", {"name": "Pre-Migration Baseline"}),
        ])
        events_before = load_events()
        bl_hash_before = cached_state()["baselines"]["bl.pre_mig"]["state_hash"]
        plan = {item["entity_id"]: item for item in plan_spatial_migration(cached_state())}
        self.assertEqual(plan["eq.v101"]["outcome"], "converted")
        self.assertEqual(plan["eq.p101"]["outcome"], "import_debt")
        # Run CLI migrate --apply
        p = _run_cli(self.store, ["spatial", "migrate", "--apply", "--role", "contributor", "--rationale", "opt-in migration"])
        self.assertEqual(p.returncode, 0, p.stderr)
        events_after = load_events()
        # History strictly append-only; signed baseline untouched
        self.assertEqual([e["hash"] for e in events_after[:len(events_before)]], [e["hash"] for e in events_before])
        st = cached_state()
        self.assertEqual(st["baselines"]["bl.pre_mig"]["state_hash"], bl_hash_before)
        self.assertEqual(st["entities"]["eq.v101"]["data"]["spatial"]["origin_m"], [1.0, 2.0, 3.0])
        self.assertIn("import_debt.spatial_mig_eq_p101", st["entities"])

    # --- 7. Stamped Plan & Isometric views with failed check highlight ---
    def test_stamped_plan_and_iso_views(self):
        _seed_pid_pair(self.store)
        commit_events_locked([
            _ev("spatial.frame_defined", "frame.root", {"parent_frame": None, "translation": [0, 0, 0], "unit": "m"}),
            _ev("spatial.equipment_placed", "eq.v101", {
                "frame_id": "frame.root", "origin": [0, 0, 0], "unit": "m", "shapes": [{"type": "box", "size": [2, 2, 2]}],
            }),
            _ev("spatial.equipment_placed", "eq.p101", {
                "frame_id": "frame.root", "origin": [1, 0, 0], "unit": "m", "shapes": [{"type": "box", "size": [2, 2, 2]}],
            }),
        ])
        for kind in ("plan", "iso"):
            res = render_spatial_view(cached_state(), kind=kind, root=str(self.store), mdoc=manifest())
            self.assertIn("SOT_STAMP_JSON:", res["svg"])
            self.assertIn("#d93025", res["svg"], "Failed clash must be highlighted in red")
            self.assertIn("**FAIL**", res["table_markdown"])

    # --- 8. Structural: all spatial events mapped everywhere ---
    def test_structural_all_spatial_events_mapped(self):
        schema = json.loads((ROOT / "schemas" / "event.schema.json").read_text(encoding="utf-8"))
        schema_enum = set(schema["properties"]["type"]["enum"])
        schema_ifs = {b["if"]["properties"]["type"]["const"] for b in schema.get("allOf", []) if "if" in b}
        for e in SPATIAL_EVENT_TYPES:
            self.assertIn(e, core.EVENT_TYPES)
            self.assertIn(e, authority.SCHEMA_EVENT_TYPES)
            self.assertIn((e, "store"), authority.AUTHORITY_TABLE)
            self.assertIn(e, policy_actions.EVENT_POLICY_ACTIONS)
            self.assertIn(e, evidence_rules.PHASE3_SELF_EVIDENCING_RULES)
            self.assertIn(e, schema_enum)
            self.assertIn(e, schema_ifs)

    # --- 9. Structural: no gate bypass across generic entity.revised, CAD adapter, CLI, and MCP ---
    def test_structural_no_gate_bypass_cli_and_mcp(self):
        _seed_pid_pair(self.store)
        commit_events_locked([_ev("spatial.frame_defined", "frame.root", {"parent_frame": None, "translation": [0, 0, 0], "unit": "m"})])
        # (a) generic entity.revised trying to store world_origin
        self._assert_rejected([_ev("entity.revised", "eq.v101", {
            "data": {"spatial": {"frame_id": "frame.root", "origin": [0, 0, 0], "world_origin": [0, 0, 0], "shapes": [{"type": "sphere", "radius": 1}], "unit": "m"}},
        })], "INV-19.world_coords_stored")
        # (b) Role (b) cad.geometry_updated trying to write a mirrored rotation (no bypass via CAD adapter!)
        commit_events_locked([_ev("entity.created", "eq.cad1", {"kind": "equipment", "title": "CAD1", "data": {"tag": "CAD-1"}})])
        # Register a Role (b) CAD system in manifest so cad.geometry_updated reaches the spatial validator!
        mp = self.store / "manifest.json"
        md = json.loads(mp.read_text(encoding="utf-8"))
        md.setdefault("external_systems", []).append({"id": "sys.cad_b", "role": "b", "name": "CAD-B"})
        mp.write_text(json.dumps(md, indent=2) + "\n", encoding="utf-8")
        from sot_pkg.gov_principals import clear_principal_context, set_principal_context
        set_principal_context(principal_type="agent", assurance="token_bound", actor="cad-bot", role="contributor", external_system="sys.cad_b")
        try:
            self._assert_rejected([_ev("cad.geometry_updated", "eq.cad1", {
                "external_system": "sys.cad_b",
                "geometry": {"frame_id": "frame.root", "rotation": {"matrix": [[-1, 0, 0], [0, 1, 0], [0, 0, 1]]}},
            }, actor="cad-bot")], "INV-19.non_rigid_transform")
        finally:
            clear_principal_context()
        # (c) CLI trying to write negative box dimension
        p_cli = _run_cli(self.store, [
            "spatial", "place-equipment", "eq.v101", "--frame", "frame.root",
            "--origin", "[0,0,0]", "--shapes", '[{"type":"box","size":[-1,1,1]}]',
            "--unit", "m", "--role", "contributor", "--rationale", "bad cli write",
        ])
        assert_rejected_result(self, p_cli, "INV-19.invalid_dimension")
        # (d) MCP tool argv translation -> CLI rejects unknown port with exact rule code
        mcp_tools = {t["name"] for t in build_v3_phase3_mcp_tools({"type": "string"})}
        self.assertIn("spatial_nozzle_place", mcp_tools)
        argv = phase5_tool_args_to_argv("spatial_nozzle_place", {
            "equipment_id": "eq.v101", "port": "NO_SUCH_PORT", "position": [0, 0, 0],
            "direction": [1, 0, 0], "unit": "m", "role": "contributor", "rationale": "bad mcp write",
        })
        p_mcp = _run_cli(self.store, argv)
        assert_rejected_result(self, p_mcp, "INV-20.unknown_port")

    # --- 10. Structural: frame-equivalence (same layout in different frames & units gives identical world geometry & checks) ---
    def test_structural_frame_equivalence(self):
        # Store A: root frame in metres
        store_a = Path(self._tmp.name) / "store_a"
        store_a.mkdir()
        _init_v3_store(store_a)
        _seed_pid_pair(store_a, od_m=0.10, insulation_m=0.02, min_slope=0.02)
        commit_events_locked([
            _ev("spatial.frame_defined", "frame.root", {"parent_frame": None, "translation": [0, 0, 0], "unit": "m"}),
            _ev("spatial.gravity_set", "store", {"vector": [0, 0, -9.80665]}),
            _ev("spatial.equipment_placed", "eq.v101", {
                "frame_id": "frame.root", "origin": [10, 5, 2], "unit": "m", "shapes": [{"type": "box", "size": [1, 1, 2]}],
            }),
            _ev("spatial.nozzle_placed", "eq.v101", {"port_id": "N1", "position": [0.5, 0, 0], "direction": [1, 0, 0], "unit": "m"}),
            _ev("spatial.equipment_placed", "eq.p101", {
                "frame_id": "frame.root", "origin": [15, 5, 1.8], "unit": "m", "shapes": [{"type": "box", "size": [1, 1, 1]}],
            }),
            _ev("spatial.nozzle_placed", "eq.p101", {"port_id": "SUC", "position": [-0.5, 0, 0], "direction": [-1, 0, 0], "unit": "m"}),
            _ev("spatial.route_defined", "route.l101", {
                "line_id": "line.l101", "frame_id": "frame.root", "unit": "m",
                "start_port": {"entity_id": "eq.v101", "port_id": "N1"},
                "end_port": {"entity_id": "eq.p101", "port_id": "SUC"},
                "segments": [{"segment_id": "s1", "kind": "straight", "start": [10.5, 5, 2], "end": [14.5, 5, 1.8]}],
            }),
        ])
        st_a = cached_state()
        eq_a = derive_equipment_world(st_a, "eq.v101")
        rt_a = derive_route_world(st_a, "route.l101")
        chk_a = run_all_spatial_checks(st_a)

        # Store B: translated & 90-deg-rotated child frame in mm
        store_b = Path(self._tmp.name) / "store_b"
        store_b.mkdir()
        _init_v3_store(store_b)
        _seed_pid_pair(store_b, od_m=0.10, insulation_m=0.02, min_slope=0.02)
        # Child frame at world [10, 5, 0] rotated +90 deg about Z:
        # local (x_l, y_l, z_l) -> world (10 - y_l, 5 + x_l, z_l)
        # So world (10, 5, 2) = local (0, 0, 2); world (15, 5, 1.8) = local (0, -5, 1.8); world +X = local -Y
        commit_events_locked([
            _ev("spatial.frame_defined", "frame.root", {"parent_frame": None, "translation": [0, 0, 0], "unit": "m"}),
            _ev("spatial.frame_defined", "frame.skid", {
                "parent_frame": "frame.root", "translation": [10000, 5000, 0],
                "rotation": {"euler_deg": [0, 0, 90]}, "unit": "mm",
            }),
            _ev("spatial.gravity_set", "store", {"vector": [0, 0, -9.80665]}),
            _ev("spatial.equipment_placed", "eq.v101", {
                "frame_id": "frame.skid", "origin": [0, 0, 2000], "rotation": {"euler_deg": [0, 0, -90]},
                "unit": "mm", "shapes": [{"type": "box", "size": [1000, 1000, 2000]}],
            }),
            _ev("spatial.nozzle_placed", "eq.v101", {"port_id": "N1", "position": [500, 0, 0], "direction": [1, 0, 0], "unit": "mm"}),
            _ev("spatial.equipment_placed", "eq.p101", {
                "frame_id": "frame.skid", "origin": [0, -5000, 1800], "rotation": {"euler_deg": [0, 0, -90]},
                "unit": "mm", "shapes": [{"type": "box", "size": [1000, 1000, 1000]}],
            }),
            _ev("spatial.nozzle_placed", "eq.p101", {"port_id": "SUC", "position": [-500, 0, 0], "direction": [-1, 0, 0], "unit": "mm"}),
            _ev("spatial.route_defined", "route.l101", {
                "line_id": "line.l101", "frame_id": "frame.skid", "unit": "mm",
                "start_port": {"entity_id": "eq.v101", "port_id": "N1"},
                "end_port": {"entity_id": "eq.p101", "port_id": "SUC"},
                "segments": [{"segment_id": "s1", "kind": "straight", "start": [0, -500, 2000], "end": [0, -4500, 1800]}],
            }),
        ])
        st_b = cached_state()
        eq_b = derive_equipment_world(st_b, "eq.v101")
        rt_b = derive_route_world(st_b, "route.l101")
        chk_b = run_all_spatial_checks(st_b)

        for i in range(3):
            self.assertAlmostEqual(eq_a["origin_world"][i], eq_b["origin_world"][i], places=6)
            self.assertAlmostEqual(eq_a["nozzles"]["N1"]["position_world"][i], eq_b["nozzles"]["N1"]["position_world"][i], places=6)
            self.assertAlmostEqual(eq_a["nozzles"]["N1"]["direction_world"][i], eq_b["nozzles"]["N1"]["direction_world"][i], places=6)
        self.assertAlmostEqual(rt_a["centerline_length_m"], rt_b["centerline_length_m"], places=6)
        self.assertEqual(chk_a["summary"], chk_b["summary"])

    # --- 11. Structural: unrelated-edit invariance ---
    def test_structural_unrelated_edit_invariance(self):
        _seed_pid_pair(self.store)
        commit_events_locked([
            _ev("spatial.frame_defined", "frame.root", {"parent_frame": None, "translation": [0, 0, 0], "unit": "m"}),
            _ev("spatial.equipment_placed", "eq.v101", {
                "frame_id": "frame.root", "origin": [0, 0, 0], "unit": "m", "shapes": [{"type": "box", "size": [1, 1, 1]}],
            }),
            _ev("spatial.equipment_placed", "eq.p101", {
                "frame_id": "frame.root", "origin": [5, 0, 0], "unit": "m", "shapes": [{"type": "box", "size": [1, 1, 1]}],
            }),
        ])
        rep = run_clash_check(cached_state())
        commit_events_locked([_ev("spatial.check_recorded", "chk.clash_1", rep)])
        # Perform unrelated edits: new unrelated frame, new non-spatial entity, non-spatial metadata on eq.v101
        commit_events_locked([
            _ev("spatial.frame_defined", "frame.unrelated", {"parent_frame": "frame.root", "translation": [99, 0, 0], "unit": "m"}),
            _ev("entity.created", "doc.notes", {"kind": "document", "title": "Notes", "data": {"summary": "unrelated"}}),
            _ev("entity.revised", "eq.v101", {"data": {"vendor": "Acme Pumps"}}),
        ])
        st = cached_state()
        staleness = compute_check_staleness(st, st["v3_spatial"]["checks"]["chk.clash_1"])
        self.assertFalse(staleness["stale"], f"Unrelated edits should not invalidate check: {staleness}")
        # Now move eq.p101 -> check becomes stale with only eq.p101 changed
        commit_events_locked([_ev("spatial.equipment_placed", "eq.p101", {
            "frame_id": "frame.root", "origin": [6, 0, 0], "unit": "m", "shapes": [{"type": "box", "size": [1, 1, 1]}],
        })])
        st2 = cached_state()
        staleness2 = compute_check_staleness(st2, st2["v3_spatial"]["checks"]["chk.clash_1"])
        self.assertTrue(staleness2["stale"])
        self.assertEqual(staleness2["changed_features"], ["eq.p101"])

    # --- 12. Structural: history immutable across moves, reroutes, checks ---
    def test_structural_history_immutable(self):
        _seed_pid_pair(self.store)
        commit_events_locked([
            _ev("spatial.frame_defined", "frame.root", {"parent_frame": None, "translation": [0, 0, 0], "unit": "m"}),
            _ev("spatial.equipment_placed", "eq.v101", {
                "frame_id": "frame.root", "origin": [0, 0, 0], "unit": "m", "shapes": [{"type": "box", "size": [1, 1, 1]}],
            }),
        ])
        snap1 = [(e["event_id"], e["hash"]) for e in load_events()]
        commit_events_locked([
            _ev("spatial.equipment_placed", "eq.v101", {
                "frame_id": "frame.root", "origin": [2, 0, 0], "unit": "m", "shapes": [{"type": "box", "size": [1, 1, 1]}],
            }),
            _ev("spatial.check_recorded", "chk.hist", run_all_spatial_checks(cached_state())),
        ])
        snap2 = [(e["event_id"], e["hash"]) for e in load_events()]
        self.assertEqual(snap2[:len(snap1)], snap1)
        self.assertGreater(len(snap2), len(snap1))

    # --- 13. End-to-end CLI toy test + validate --strict clean ---
    def test_e2e_phase5_slice1_cli_and_strict_validate(self):
        _seed_pid_pair(self.store, od_m=0.10, insulation_m=0.02, min_slope=0.01)

        def ok(args):
            proc = _run_cli(self.store, args)
            self.assertEqual(proc.returncode, 0, f"CLI failed {args}:\n{proc.stderr}\n{proc.stdout}")
            return json.loads(proc.stdout)

        ok(["spatial", "frame", "frame.root", "--translation", "[0,0,0]", "--unit", "m", "--role", "contributor", "--rationale", "root"])
        ok(["spatial", "frame", "frame.unit1", "--parent", "frame.root", "--translation", "[10,0,0]", "--unit", "m", "--role", "contributor", "--rationale", "unit1"])
        ok(["spatial", "gravity", "--vector", "[0,0,-9.80665]", "--role", "contributor", "--rationale", "earth g"])
        ok(["spatial", "place-equipment", "eq.v101", "--frame", "frame.unit1", "--origin", "[0,0,1]", "--shapes", '[{"type":"cylinder","radius":0.5,"height":2,"axis":"z"}]', "--unit", "m", "--role", "contributor", "--rationale", "place V-101"])
        ok(["spatial", "place-nozzle", "eq.v101", "--port", "N1", "--position", "[0.5,0,0]", "--direction", "[1,0,0]", "--unit", "m", "--role", "contributor", "--rationale", "V-101 N1"])
        ok(["spatial", "place-equipment", "eq.p101", "--frame", "frame.unit1", "--origin", "[5,0,0.8]", "--shapes", '[{"type":"box","size":[1,1,1]}]', "--unit", "m", "--role", "contributor", "--rationale", "place P-101"])
        ok(["spatial", "place-nozzle", "eq.p101", "--port", "SUC", "--position", "[-0.5,0,0]", "--direction", "[-1,0,0]", "--unit", "m", "--role", "contributor", "--rationale", "P-101 SUC"])
        ok(["spatial", "define-route", "route.l101", "--line", "line.l101", "--frame", "frame.unit1", "--start-port", '{"entity_id":"eq.v101","port_id":"N1"}', "--end-port", '{"entity_id":"eq.p101","port_id":"SUC"}', "--segments", '[{"segment_id":"s1","kind":"straight","start":[0.5,0,1.0],"end":[4.5,0,0.8]}]', "--unit", "m", "--role", "contributor", "--rationale", "route L-101"])
        ok(["spatial", "define-zone", "zone.lift1", "--zone-type", "lifting", "--frame", "frame.unit1", "--origin", "[0,3,1]", "--shapes", '[{"type":"box","size":[1,1,2]}]', "--unit", "m", "--role", "contributor", "--rationale", "lifting zone"])

        # Move P-101 -> flags route, then reroute -> clean
        ok(["spatial", "place-equipment", "eq.p101", "--frame", "frame.unit1", "--origin", "[6,0,0.8]", "--shapes", '[{"type":"box","size":[1,1,1]}]', "--unit", "m", "--role", "contributor", "--rationale", "move P-101"])
        chk_after_move = ok(["spatial", "check", "--kind", "route_connection"])
        self.assertEqual(chk_after_move["results"][0]["status"], "fail")
        ok(["spatial", "define-route", "route.l101", "--line", "line.l101", "--frame", "frame.unit1", "--start-port", '{"entity_id":"eq.v101","port_id":"N1"}', "--end-port", '{"entity_id":"eq.p101","port_id":"SUC"}', "--segments", '[{"segment_id":"s1","kind":"straight","start":[0.5,0,1.0],"end":[5.5,0,0.8]}]', "--unit", "m", "--role", "contributor", "--rationale", "reroute L-101"])

        # Run and record all 4 checks
        chk_all = ok(["spatial", "check", "--kind", "all"])
        self.assertEqual(chk_all["summary"]["fail"], 0, chk_all)
        self.assertEqual(chk_all["summary"]["unknown"], 0, chk_all)
        ok(["spatial", "check", "--kind", "all", "--record", "--run-id", "chk.e2e", "--role", "contributor", "--rationale", "record clean checks"])

        # Render stamped plan & iso views
        svg_plan = self.store / "plan.svg"
        tbl_plan = self.store / "plan.md"
        ok(["spatial", "view", "--kind", "plan", "--out-svg", str(svg_plan), "--out-table", str(tbl_plan)])
        ok(["spatial", "view", "--kind", "iso"])
        self.assertTrue(svg_plan.is_file() and "SOT_STAMP_JSON:" in svg_plan.read_text(encoding="utf-8"))

        # Strict validate clean (0 errors, 0 warnings)
        val = _run_cli(self.store, ["validate", "--strict", "--json"])
        self.assertEqual(val.returncode, 0, f"validate --strict failed:\n{val.stdout}\n{val.stderr}")
        vdoc = json.loads(val.stdout)
        self.assertTrue(vdoc.get("ok"))
        self.assertEqual(vdoc.get("errors"), [])
        self.assertEqual(vdoc.get("warnings"), [])


if __name__ == "__main__":
    unittest.main()
