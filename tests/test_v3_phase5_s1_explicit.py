"""Phase 5 Slice 1: explicit primitive, dimension, endpoint-mismatch, and move-confirmation rules."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sot_pkg.commit_gate import commit_events_locked
from tests.rejection_helpers import assertRejected
from sot_pkg.core import SotError, cached_state, load_events
from sot_pkg.spatial_checks import derive_equipment_world, run_route_connection_check
from tests.test_v3_phase5_s1 import _ev, _init_v3_store, _seed_pid_pair


class TestPhase5ExplicitRules(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.store = Path(self._tmp.name) / "store"
        self.store.mkdir()
        _init_v3_store(self.store)
        _seed_pid_pair(self.store)
        commit_events_locked([
            _ev("spatial.frame_defined", "frame.root", {"parent_frame": None, "translation": [0, 0, 0], "unit": "m"}),
            self.place("eq.v101", [0, 0, 1]),
            self.place("eq.p101", [5, 0, 1]),
            _ev("spatial.nozzle_placed", "eq.v101", {"port_id": "N1", "position": [0.5, 0, 0], "direction": [1, 0, 0], "unit": "m"}),
            _ev("spatial.nozzle_placed", "eq.v101", {"port_id": "N2", "position": [0.5, 0, 0], "direction": [1, 0, 0], "unit": "m"}),
            _ev("spatial.nozzle_placed", "eq.p101", {"port_id": "SUC", "position": [-0.5, 0, 0], "direction": [-1, 0, 0], "unit": "m"}),
        ])

    def tearDown(self):
        self._tmp.cleanup()

    def place(self, eid, origin, shapes=None, rotation=None):
        p = {"frame_id": "frame.root", "origin": origin, "unit": "m", "shapes": shapes or [{"type": "box", "size": [1, 1, 1]}]}
        if rotation is not None:
            p["rotation"] = rotation
        return _ev("spatial.equipment_placed", eid, p)

    def route(self, start=None, end=None, rid="route.l101", start_port="N1"):
        start = start or [0.5, 0, 1]
        end = end or [4.5, 0, 1]
        mid = [(start[i] + end[i]) / 2 for i in range(3)]
        return _ev("spatial.route_defined", rid, {
            "line_id": "line.l101", "frame_id": "frame.root", "unit": "m",
            "start_port": {"entity_id": "eq.v101", "port_id": start_port},
            "end_port": {"entity_id": "eq.p101", "port_id": "SUC"},
            "segments": [
                {"segment_id": "s1", "kind": "straight", "start": start, "end": mid},
                {"segment_id": "s2", "kind": "straight", "start": mid, "end": end},
            ],
        })

    def rejected(self, events, code):
        before = copy.deepcopy(load_events())
        with assertRejected(self, code):
            commit_events_locked(events)
        self.assertEqual(load_events(), before)

    def statuses(self, rid="route.l101"):
        return [s["review_status"] for s in cached_state()["entities"][rid]["data"]["segments"]]

    def check(self, rid="route.l101"):
        return run_route_connection_check(cached_state(), [rid])["results"][0]

    def test_every_primitive_offset_is_its_centre(self):
        shapes = [
            {"id": "b", "type": "box", "offset": [1, 2, 3], "size": [2, 4, 6]},
            {"id": "c", "type": "cylinder", "offset": [1, 2, 3], "radius": 1, "height": 4, "axis": "x"},
            {"id": "k", "type": "cone", "offset": [1, 2, 3], "bottom_radius": 1, "top_radius": 0, "height": 4, "axis": "y"},
            {"id": "s", "type": "sphere", "offset": [1, 2, 3], "radius": 1},
        ]
        commit_events_locked([self.place("eq.v101", [10, 20, 30], shapes)])
        world = derive_equipment_world(cached_state(), "eq.v101")
        expected = {
            "b": ([10, 20, 30], [12, 24, 36]),
            "c": ([9, 21, 32], [13, 23, 34]),
            "k": ([10, 20, 32], [12, 24, 34]),
            "s": ([10, 21, 32], [12, 23, 34]),
        }
        self.assertEqual(len(world["primitives"]), 4)
        for p in world["primitives"]:
            for i in range(3):
                self.assertAlmostEqual(p["center"][i], [11, 22, 33][i])
                self.assertAlmostEqual(p["aabb"][0][i], expected[p["id"]][0][i])
                self.assertAlmostEqual(p["aabb"][1][i], expected[p["id"]][1][i])

    def test_zero_and_negative_dimensions_rejected(self):
        cases = [
            ({"type": "box", "size": [1, 2, 3]}, "size"),
            ({"type": "cylinder", "radius": 1, "height": 2}, "radius"),
            ({"type": "cylinder", "radius": 1, "height": 2}, "height"),
            ({"type": "cone", "bottom_radius": 1, "top_radius": 0, "height": 2}, "height"),
            ({"type": "sphere", "radius": 1}, "radius"),
        ]
        for shape, field in cases:
            for bad in (0, -1):
                with self.subTest(shape=shape["type"], field=field, bad=bad):
                    invalid = dict(shape)
                    invalid[field] = [1, bad, 1] if field == "size" else bad
                    self.rejected([self.place("eq.v101", [0, 0, 1], [invalid])], "INV-19.invalid_dimension")
            commit_events_locked([self.place("eq.v101", [0, 0, 1], [shape])])

        for field in ("bottom_radius", "top_radius"):
            invalid = {"type": "cone", "bottom_radius": 1, "top_radius": 1, "height": 2, field: -1}
            self.rejected([self.place("eq.v101", [0, 0, 1], [invalid])], "INV-19.invalid_dimension")
        self.rejected([self.place("eq.v101", [0, 0, 1], [
            {"type": "cone", "bottom_radius": 0, "top_radius": 0, "height": 2},
        ])], "INV-19.invalid_dimension")

        for bad in (0, -1):
            self.rejected([_ev("spatial.zone_defined", "zone.z", {
                "zone_type": "maintenance", "frame_id": "frame.root", "origin": [0, 5, 0], "unit": "m",
                "shapes": [{"type": "sphere", "radius": bad}],
            })], "INV-19.invalid_dimension")
            self.rejected([_ev("entity.revised", "eq.v101", {"data": {"spatial": {
                "frame_id": "frame.root", "origin": [0, 0, 1], "unit": "m",
                "shapes": [{"type": "sphere", "radius": bad}],
            }}})], "INV-19.invalid_dimension")
            arc = self.route()
            arc["payload"]["segments"] = [{
                "segment_id": "a1", "kind": "arc", "start": [0.5, 0, 1], "end": [4.5, 0, 1],
                "center": [2.5, 0, 1], "normal": [0, 0, 1], "radius": bad,
            }]
            self.rejected([arc], "INV-19.invalid_dimension")
            for eid in ("spec.cs150", "line.l101"):
                self.rejected([_ev("entity.revised", eid, {"data": {"od_m": bad}})], "INV-19.invalid_dimension")
            self.rejected([_ev("entity.created", "spec.bad", {
                "kind": "line_spec", "title": "bad", "data": {"class_code": "BAD", "outer_diameter": {"value": bad, "unit": "mm"}},
            })], "INV-19.invalid_dimension")
        self.rejected([_ev("entity.revised", "spec.cs150", {"data": {"insulation_m": -0.01}})], "INV-19.invalid_dimension")
        self.rejected([_ev("entity.revised", "line.l101", {"data": {"insulation_thickness": {"value": -1, "unit": "mm"}}})], "INV-19.invalid_dimension")

        commit_events_locked([
            self.route(),
            _ev("entity.revised", "spec.cs150", {"data": {"od_m": 0.2, "insulation_m": 0}}),
            _ev("spatial.zone_defined", "zone.z", {
                "zone_type": "maintenance", "frame_id": "frame.root", "origin": [0, 5, 0], "unit": "m",
                "shapes": [{"type": "sphere", "radius": 1}],
            }),
        ])
        st = cached_state()
        self.assertEqual(st["entities"]["spec.cs150"]["data"]["od_m"], 0.2)
        self.assertEqual(st["entities"]["spec.cs150"]["data"]["insulation_m"], 0)
        self.assertEqual(self.check()["status"], "pass")

    def test_mismatched_route_stored_and_reported_failed(self):
        conn = copy.deepcopy(cached_state()["v3_connections"])
        # Malformed or topologically unconnected port references are rejected at write time.
        self.rejected([self.route(start_port="NOPE")], "INV-20.unknown_port")
        self.rejected([self.route(start_port="N2")], "INV-20.route_endpoint_not_connected")
        self.assertEqual(cached_state()["v3_connections"], conn)

        # Geometric endpoint gaps on topologically connected ports are stored and reported failed by route_connection.
        cases = [
            (self.route(start=[0.7, 0, 1]), "endpoint_gap_exceeds_tolerance"),
            (self.route(end=[4.3, 0, 1]), "endpoint_gap_exceeds_tolerance"),
        ]
        for ev, reason in cases:
            with self.subTest(reason=reason):
                commit_events_locked([ev])
                st = cached_state()
                self.assertIn("route.l101", st["entities"])
                start = ev["payload"]["segments"][0]["start"]
                self.assertEqual(st["entities"]["route.l101"]["data"]["segments"][0]["start_m"], start)
                result = self.check()
                self.assertEqual(result["status"], "fail")
                self.assertEqual(result["reason"], reason)
                self.assertEqual(st["v3_connections"], conn)
            commit_events_locked([self.route()])
            self.assertEqual(self.check()["status"], "pass")

    def test_move_inside_tolerance_flags_every_attached_route_until_confirmed(self):
        commit_events_locked([
            self.route(),
            self.route(rid="route.second"),
            _ev("entity.created", "eq.other1", {"kind": "equipment", "title": "other1", "data": {"tag": "O-1", "nozzles": [{"port_id": "P"}]}}),
            _ev("entity.created", "eq.other2", {"kind": "equipment", "title": "other2", "data": {"tag": "O-2", "nozzles": [{"port_id": "P"}]}}),
            _ev("entity.created", "line.l_other", {"kind": "process_line", "title": "L-OTHER", "data": {"line_number": "L-OTHER", "line_spec_ref": "spec.cs150"}}),
            _ev("connectivity.linked", "conn.other1", {"conn_id": "conn.other1", "connection_type": "process", "from_object": "eq.other1", "from_port": "P", "to_object": "line.l_other", "to_port": "START"}),
            _ev("connectivity.linked", "conn.other2", {"conn_id": "conn.other2", "connection_type": "process", "from_object": "line.l_other", "from_port": "END", "to_object": "eq.other2", "to_port": "P"}),
            _ev("spatial.route_defined", "route.unrelated", {
                "line_id": "line.l_other", "frame_id": "frame.root", "unit": "m",
                "start_port": {"entity_id": "eq.other1", "port_id": "P"},
                "end_port": {"entity_id": "eq.other2", "port_id": "P"},
                "segments": [{"segment_id": "u1", "kind": "straight", "start": [0, 10, 0], "end": [1, 10, 0]}],
            }),
        ])
        # An identical placement is not a move.
        commit_events_locked([self.place("eq.p101", [5, 0, 1])])
        self.assertEqual(self.statuses(), ["ok", "ok"])

        # 1 mm is inside the default 10 mm endpoint tolerance, but still flags.
        commit_events_locked([self.place("eq.p101", [5.001, 0, 1])])
        for rid in ("route.l101", "route.second"):
            self.assertEqual(self.statuses(rid), ["needs_review", "needs_review"])
            self.assertEqual(self.check(rid)["status"], "fail")
            self.assertEqual(self.check(rid)["reason"], "segments_need_review")
        self.assertEqual(self.statuses("route.unrelated"), ["ok"])

        self.rejected([_ev("spatial.route_confirmed", "route.l101", {"segment_ids": ["missing"]})], "INV-20.invalid_route")
        self.rejected([_ev("spatial.route_confirmed", "route.missing", {})], "INV-20.unknown_entity")
        self.assertEqual(self.statuses(), ["needs_review", "needs_review"])

        commit_events_locked([_ev("spatial.route_confirmed", "route.l101", {"segment_ids": ["s1"]})])
        self.assertEqual(self.statuses(), ["ok", "needs_review"])
        commit_events_locked([_ev("spatial.route_confirmed", "route.l101", {})])
        self.assertEqual(self.statuses(), ["ok", "ok"])
        self.assertEqual(self.check()["status"], "pass")
        self.assertEqual(self.statuses("route.second"), ["needs_review", "needs_review"])

        # A tiny rotation is also a move, on the start equipment this time.
        commit_events_locked([self.place("eq.v101", [0, 0, 1], rotation={"euler_deg": [0, 0, 0.1]})])
        for rid in ("route.l101", "route.second"):
            self.assertEqual(self.statuses(rid), ["needs_review", "needs_review"])
        commit_events_locked([
            _ev("spatial.route_confirmed", "route.l101", {}),
            _ev("spatial.route_confirmed", "route.second", {}),
        ])
        for rid in ("route.l101", "route.second"):
            self.assertEqual(self.statuses(rid), ["ok", "ok"])
            self.assertEqual(self.check(rid)["status"], "pass")


if __name__ == "__main__":
    unittest.main()
