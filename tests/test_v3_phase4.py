"""Tests for v3 Phase 4: external-system role registry (INV-04/INV-17), external model bindings (INV-18),
Role (b) 3D CAD / plot-plan adapter, temporary import_debt, roundtrip diff scorer, MCP/CLI, and structural invariants."""
import ast
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fixtures.v3.toy.build_toy_phase3_store import init_toy_phase3_store, run_sot  # noqa: E402
from sot_pkg import authority, core, mcp_server  # noqa: E402
from sot_pkg.commit_gate import commit_events_locked  # noqa: E402
from sot_pkg.external_models_v3 import FakeProcessSimulator  # noqa: E402
from sot_pkg.gov_principals import clear_principal_context, set_principal_context  # noqa: E402
from sot_pkg.policy_actions import ANY_PRINCIPAL_REASONS, EVENT_POLICY_ACTIONS  # noqa: E402

SOT = str(ROOT / "sot.py")


def _cli(store_dir, *args, principals_file=None, token=None):
    cmd = [sys.executable, SOT, "--root", str(store_dir)]
    if principals_file:
        cmd += ["--principals-file", str(principals_file)]
    if token:
        cmd += ["--principal-token", token]
    cmd += list(args)
    return subprocess.run(cmd, capture_output=True, text=True)


def _as_agent():
    set_principal_context(principal_type="agent", assurance="token_bound", party="contractor", actor="design-agent", role="contributor")


class TestV3Phase4(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.store_dir, self.pfile, self.tokens, self.proj_id = init_toy_phase3_store(
            Path(self.td.name) / "store", initial_stage="design"
        )
        core.set_root(str(self.store_dir))

    def tearDown(self):
        clear_principal_context()
        self.td.cleanup()

    def _commit(self, ev):
        core.set_root(str(self.store_dir))
        ev.setdefault("status", "Preliminary")
        return commit_events_locked([ev])

    def test_external_system_role_registry_and_inv04_enforcement(self):
        """INV-04/INV-17: missing role & undeclared writes rejected; Role (a) read-only; Role (c) pointer-only; project deliverable policy enforced."""
        # Registering without a role is rejected
        bad_reg = _cli(
            self.store_dir, "ext-system", "register", "sys.norole",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Missing role",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        self.assertNotEqual(bad_reg.returncode, 0)

        # Register Role (a) view, Role (b) CAD/sim, Role (c) historian
        run_sot(
            self.store_dir, "ext-system", "register", "docctrl.transmittal", "--system-role", "a",
            "--name", "Document Control Portal", "--role", "admin", "--actor", "alice.owner",
            "--rationale", "Register Role (a) view system",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        run_sot(
            self.store_dir, "ext-system", "register", "sim.prosim", "--system-role", "b",
            "--bound-external-model", "--deliverable-classes", "process_simulation,client_cad_drawing",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Register Role (b) bound simulator",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        run_sot(
            self.store_dir, "ext-system", "register", "hist.pi", "--system-role", "c",
            "--name", "Plant Historian", "--role", "admin", "--actor", "alice.owner",
            "--rationale", "Register Role (c) historian SoR",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        # Manifest contains all 3 systems
        mdoc = json.loads((self.store_dir / "manifest.json").read_text(encoding="utf-8"))
        by_id = {x["id"]: x for x in mdoc.get("external_systems", [])}
        self.assertEqual(by_id["docctrl.transmittal"]["role"], "a")
        self.assertEqual(by_id["sim.prosim"]["role"], "b")
        self.assertEqual(by_id["hist.pi"]["role"], "c")

        # Undeclared system (no registered role) is treated as read-only: write rejected
        _as_agent()
        with self.assertRaises(core.SotError) as ctx_u:
            self._commit({
                "type": "entity.created", "subject": "equipment.e1",
                "actor": "design-agent", "role": "contributor", "rationale": "Undeclared write",
                "external_system": "rogue.tool", "evidence": [],
                "payload": {"kind": "equipment", "title": "E-1", "data": {"tag": "E-1"}},
            })
        self.assertIn("INV-04.undeclared_external_system", str(ctx_u.exception))

        # Role (a) write rejected
        with self.assertRaises(core.SotError) as ctx_a:
            self._commit({
                "type": "entity.created", "subject": "equipment.e1",
                "actor": "design-agent", "role": "contributor", "rationale": "Role (a) write",
                "external_system": "docctrl.transmittal", "evidence": [],
                "payload": {"kind": "equipment", "title": "E-1", "data": {"tag": "E-1"}},
            })
        self.assertIn("INV-04.role_a_read_only", str(ctx_a.exception))

        # Create equipment legitimately
        self._commit({
            "type": "entity.created", "subject": "equipment.e1",
            "actor": "design-agent", "role": "contributor", "rationale": "Add E-1",
            "evidence": [], "payload": {"kind": "equipment", "title": "E-1", "data": {"tag": "E-1"}},
        })

        # Role (c) direct engineering mutation rejected
        with self.assertRaises(core.SotError) as ctx_c1:
            self._commit({
                "type": "entity.revised", "subject": "equipment.e1",
                "actor": "design-agent", "role": "contributor", "rationale": "Direct design edit from historian",
                "external_system": "hist.pi", "evidence": [],
                "payload": {"data": {"design_pressure": 25}, "source_pointer": {"system_id": "hist.pi", "record_ref": "TAG-1"}},
            })
        self.assertIn("INV-04.role_c_pointer_only", str(ctx_c1.exception))

        # Role (c) as_operated write WITHOUT source_pointer rejected
        with self.assertRaises(core.SotError) as ctx_c2:
            self._commit({
                "type": "entity.revised", "subject": "equipment.e1",
                "actor": "design-agent", "role": "contributor", "rationale": "Missing pointer",
                "external_system": "hist.pi", "evidence": [],
                "payload": {"data": {"operating_temp": {"governing": "as_operated", "stages": {"as_operated": {"value": 82.5}}}}},
            })
        self.assertIn("INV-04.role_c_pointer_required", str(ctx_c2.exception))

        # Role (c) as_operated write WITH source_pointer succeeds
        self._commit({
            "type": "entity.revised", "subject": "equipment.e1",
            "actor": "design-agent", "role": "contributor", "rationale": "Derived operating temp from historian",
            "external_system": "hist.pi", "evidence": [],
            "payload": {
                "data": {"operating_temp": {"governing": "as_operated", "stages": {"as_operated": {"value": 82.5}}}},
                "source_pointer": {"system_id": "hist.pi", "record_ref": "PI:TI-101@2026-12-31T00:00Z"},
            },
        })

        # INV-17 per-project deliverable policy: disallowing client_cad_drawing rejects registration
        mdoc = json.loads((self.store_dir / "manifest.json").read_text(encoding="utf-8"))
        mdoc.setdefault("authority_policy", {})["external_deliverables"] = {"client_cad_drawing": "store_rendered_only"}
        (self.store_dir / "manifest.json").write_text(json.dumps(mdoc, indent=2) + "\n", encoding="utf-8")
        bad_deliv = _cli(
            self.store_dir, "ext-model", "register", "external_model.cad1",
            "--system", "sim.prosim", "--model-sha256", "a" * 64,
            "--deliverable-class", "client_cad_drawing",
            "--input-map", '{"tag":{"entity":"equipment.e1","field":"tag"}}',
            "--output-map", '{"tag":{"entity":"equipment.e1","field":"tag"}}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Try disallowed external deliverable",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        self.assertNotEqual(bad_deliv.returncode, 0)
        self.assertIn("INV-17.external_deliverable_disallowed", bad_deliv.stderr + bad_deliv.stdout)

    def test_external_model_binding_drift_suspect_and_model_hash_reregistration(self):
        """INV-18: push/pull drift reject & provisional, mapped-input suspect, and model-file hash re-registration suspect."""
        run_sot(
            self.store_dir, "ext-system", "register", "sim.hx", "--system-role", "b",
            "--bound-external-model", "--deliverable-classes", "process_simulation",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Register simulator",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.hx101",
            "actor": "design-agent", "role": "contributor", "rationale": "Create HX-101",
            "evidence": [],
            "payload": {"kind": "equipment", "title": "HX-101", "data": {
                "tag": "HX-101", "mass_flow_kg_s": 10.0, "t_in_c": 20.0, "t_out_c": 80.0, "p_in_bar": 12.0,
            }},
        })
        sim_v1 = FakeProcessSimulator(case_name="hx101_v1", thermo_package="Peng-Robinson", cp_kj_kg_k=2.4)
        imap = {
            "mass_flow_kg_s": {"entity": "equipment.hx101", "field": "mass_flow_kg_s"},
            "t_in_c": {"entity": "equipment.hx101", "field": "t_in_c"},
            "t_out_c": {"entity": "equipment.hx101", "field": "t_out_c"},
            "p_in_bar": {"entity": "equipment.hx101", "field": "p_in_bar"},
        }
        omap = {
            "duty_kw": {"entity": "equipment.hx101", "field": "duty_kw"},
            "p_out_bar": {"entity": "equipment.hx101", "field": "p_out_bar"},
        }
        run_sot(
            self.store_dir, "ext-model", "register", "external_model.hx101",
            "--system", "sim.hx", "--model-sha256", sim_v1.model_sha256(),
            "--deliverable-class", "process_simulation",
            "--input-map", json.dumps(imap), "--output-map", json.dumps(omap),
            "--metadata", '{"thermo_package":"Peng-Robinson"}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Bind HX-101 simulator",
            principals_file=self.pfile, token=self.tokens["agent"],
        )

        # Push stamped inputs (manual_sheet transport writes stamped sheet)
        sheet_path = Path(self.td.name) / "hx101_sheet.json"
        push_out = json.loads(run_sot(
            self.store_dir, "ext-model", "push", "external_model.hx101",
            "--transport", "manual_sheet", "--out-sheet", str(sheet_path),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Push inputs",
            principals_file=self.pfile, token=self.tokens["agent"],
        ).stdout)
        self.assertTrue(sheet_path.exists())
        stamp = push_out["stamp"]

        # Drifted run (someone hand-edited mass_flow_kg_s in simulator) -> REJECTED in default reject mode
        drifted = sim_v1.run(push_out["pushed_inputs"], override_inputs={"mass_flow_kg_s": 14.0})
        rej = _cli(
            self.store_dir, "ext-model", "pull", "external_model.hx101",
            "--stamp", json.dumps(stamp), "--model-sha256", drifted["model_sha256"],
            "--readback", json.dumps(drifted["readback_inputs"]), "--outputs", json.dumps(drifted["outputs"]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Pull drifted run",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        self.assertNotEqual(rej.returncode, 0)
        self.assertIn("INV-18.input_drift_detected", rej.stderr + rej.stdout)

        # Same drifted run in provisional mode -> commits with drift_detected=True & provisional=True
        run_sot(
            self.store_dir, "ext-model", "pull", "external_model.hx101",
            "--stamp", json.dumps(stamp), "--model-sha256", drifted["model_sha256"],
            "--readback", json.dumps(drifted["readback_inputs"]), "--outputs", json.dumps(drifted["outputs"]),
            "--drift-mode", "provisional",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Pull provisional drifted run",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        st1 = json.loads(run_sot(self.store_dir, "ext-model", "status", "external_model.hx101").stdout)["data"]
        self.assertTrue(st1["drift_detected"])
        self.assertTrue(st1["provisional"])
        self.assertEqual(st1["drift_diffs"][0]["input"], "mass_flow_kg_s")

        # Clean run -> commits outputs and clears provisional
        clean = sim_v1.run(push_out["pushed_inputs"])
        run_sot(
            self.store_dir, "ext-model", "pull", "external_model.hx101",
            "--stamp", json.dumps(stamp), "--model-sha256", clean["model_sha256"],
            "--readback", json.dumps(clean["readback_inputs"]), "--outputs", json.dumps(clean["outputs"]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Pull clean run",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        st2 = json.loads(run_sot(self.store_dir, "ext-model", "status", "external_model.hx101").stdout)["data"]
        self.assertFalse(st2["provisional"])
        self.assertFalse(st2["suspect"])

        # Changing a mapped store input flips binding & target output to suspect
        self._commit({
            "type": "entity.revised", "subject": "equipment.hx101",
            "actor": "design-agent", "role": "contributor", "rationale": "Increase feed flow to 12 kg/s",
            "evidence": [], "payload": {"data": {"mass_flow_kg_s": 12.0}},
        })
        st3 = json.loads(run_sot(self.store_dir, "ext-model", "status", "external_model.hx101").stdout)["data"]
        self.assertTrue(st3["suspect"])
        self.assertIn("mass_flow_kg_s", st3["suspect_reason"])

        # Re-push and clean re-pull clears suspect
        push2 = json.loads(run_sot(
            self.store_dir, "ext-model", "push", "external_model.hx101",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Re-push after flow update",
            principals_file=self.pfile, token=self.tokens["agent"],
        ).stdout)
        clean2 = sim_v1.run(push2["pushed_inputs"])
        run_sot(
            self.store_dir, "ext-model", "pull", "external_model.hx101",
            "--stamp", json.dumps(push2["stamp"]), "--model-sha256", clean2["model_sha256"],
            "--readback", json.dumps(clean2["readback_inputs"]), "--outputs", json.dumps(clean2["outputs"]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Clean re-pull",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        st4 = json.loads(run_sot(self.store_dir, "ext-model", "status", "external_model.hx101").stdout)["data"]
        self.assertFalse(st4["suspect"])

        # Spec clarification (1): re-registering model file with a NEW hash flips prior pulled results to suspect!
        sim_v2 = FakeProcessSimulator(case_name="hx101_v2", thermo_package="SRK", cp_kj_kg_k=2.5)
        run_sot(
            self.store_dir, "ext-model", "register", "external_model.hx101",
            "--system", "sim.hx", "--model-sha256", sim_v2.model_sha256(),
            "--deliverable-class", "process_simulation",
            "--input-map", json.dumps(imap), "--output-map", json.dumps(omap),
            "--metadata", '{"thermo_package":"SRK"}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Upgrade model file to SRK thermo",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        st5 = json.loads(run_sot(self.store_dir, "ext-model", "status", "external_model.hx101").stdout)["data"]
        self.assertTrue(st5["suspect"])
        self.assertIn("re-registered with new hash", st5["suspect_reason"])
        # Re-run under new hash clears suspect
        push3 = json.loads(run_sot(
            self.store_dir, "ext-model", "push", "external_model.hx101",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Push for SRK model",
            principals_file=self.pfile, token=self.tokens["agent"],
        ).stdout)
        clean3 = sim_v2.run(push3["pushed_inputs"])
        run_sot(
            self.store_dir, "ext-model", "pull", "external_model.hx101",
            "--stamp", json.dumps(push3["stamp"]), "--model-sha256", clean3["model_sha256"],
            "--readback", json.dumps(clean3["readback_inputs"]), "--outputs", json.dumps(clean3["outputs"]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Pull SRK model run",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        st6 = json.loads(run_sot(self.store_dir, "ext-model", "status", "external_model.hx101").stdout)["data"]
        self.assertFalse(st6["suspect"])

    def test_role_b_3d_cad_plot_plan_adapter_store_owned_geometry(self):
        """Role (b) 3D CAD / plot-plan adapter writes attributes & store-owned 3D geometry through gate with no private copy."""
        run_sot(
            self.store_dir, "ext-system", "register", "cad.plot3d", "--system-role", "b",
            "--name", "3D Plot Plan Adapter", "--role", "admin", "--actor", "alice.owner",
            "--rationale", "Register Role (b) 3D CAD adapter",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        run_sot(
            self.store_dir, "ext-system", "register", "view.portal", "--system-role", "a",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Register Role (a) portal",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        geom = {
            "origin": [12.5, 8.0, 0.0],
            "bounds": {"min": [10.0, 6.5, 0.0], "max": [15.0, 9.5, 4.2]},
            "nozzles": [{"id": "N1", "pos": [10.0, 8.0, 2.1], "dn": 150}],
            "unit": "m",
            "sheet": "PLOT-001",
        }
        # Role (a) cannot write CAD geometry
        bad_cad = _cli(
            self.store_dir, "cad", "write", "plot_object.skid_a",
            "--external-system", "view.portal", "--kind", "plot_object",
            "--geometry", json.dumps(geom),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Role (a) CAD write",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        self.assertNotEqual(bad_cad.returncode, 0)
        self.assertIn("INV-04.role_a_read_only", bad_cad.stderr + bad_cad.stdout)

        # Role (b) writes store-owned geometry & attributes through gate
        run_sot(
            self.store_dir, "cad", "write", "plot_object.skid_a",
            "--external-system", "cad.plot3d", "--kind", "plot_object", "--title", "Pump Skid A",
            "--geometry", json.dumps(geom), "--attributes", '{"tag":"SKID-A","elevation_m":0.0}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Place Pump Skid A on PLOT-001",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        shown = json.loads(run_sot(self.store_dir, "cad", "show", "plot_object.skid_a").stdout)
        self.assertEqual(shown["geometry_3d"]["origin"], [12.5, 8.0, 0.0])
        self.assertEqual(shown["geometry_3d"]["authored_by_system"], "cad.plot3d")
        self.assertEqual(shown["data"]["tag"], "SKID-A")

        # Private copy attempt rejected
        _as_agent()
        with self.assertRaises(core.SotError) as ctx_pc:
            self._commit({
                "type": "cad.geometry_updated", "subject": "plot_object.skid_a",
                "actor": "design-agent", "role": "contributor", "rationale": "Attempt private copy",
                "evidence": [],
                "payload": {"external_system": "cad.plot3d", "geometry": geom, "private_copy_path": "/local/skid.dwg"},
            })
        self.assertIn("INV-04.no_private_copy", str(ctx_pc.exception))

    def test_import_debt_and_roundtrip_diff_modeled_debt_held_lost(self):
        """§3.5 + clarification (2): roundtrip diff separates modeled, debt-held, and lost; open debt blocks freeze until reconciled."""
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.v201",
            "actor": "design-agent", "role": "contributor", "rationale": "Import V-201",
            "evidence": [], "payload": {"kind": "equipment", "title": "V-201", "data": {"tag": "V-201", "design_pressure_bar": 18}},
        })
        src_doc = Path(self.td.name) / "brownfield_v201.md"
        reg_doc = Path(self.td.name) / "regenerated_v201.md"
        src_doc.write_text(
            "# Datasheet V-201\n"
            "tag: V-201\n"
            "design_pressure_bar: 18\n"
            "legacy_paint_spec: Epoxy-9000\n"
            "missing_vendor_note: Special lifting lug\n",
            encoding="utf-8",
        )
        reg_doc.write_text(
            "# Datasheet V-201\n"
            "tag: V-201\n"
            "design_pressure_bar: 18\n",
            encoding="utf-8",
        )
        # Open import_debt for legacy_paint_spec (leaving missing_vendor_note truly lost)
        run_sot(
            self.store_dir, "import-debt", "open", "import_debt.v201_paint",
            "--doc-id", "doc.brownfield_v201", "--rev", "Rev 0", "--page", "1",
            "--field", "legacy_paint_spec", "--span-text", "legacy_paint_spec: Epoxy-9000",
            "--reason", "Paint spec schema field not yet added",
            "--target-schema-item", "legacy_paint_spec", "--affected-entities", "equipment.v201",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Track paint spec as import_debt",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        diff1 = json.loads(run_sot(self.store_dir, "roundtrip", "diff", str(src_doc), str(reg_doc)).stdout)
        self.assertEqual(diff1["source_field_count"], 4)
        self.assertEqual(diff1["modeled_count"], 2)
        self.assertEqual(diff1["debt_held_count"], 1)
        self.assertEqual(diff1["lost_count"], 1)
        self.assertAlmostEqual(diff1["recovery_rate"], 0.5)
        self.assertFalse(diff1["all_lossless"])

        # Open import_debt marks affected entity provisional & blocks handover_freeze
        st = core.cached_state()
        self.assertTrue(st["entities"]["equipment.v201"]["data"]["provisional"])
        with self.assertRaises(core.SotError) as ctx_frz:
            set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="alice.owner", role="admin")
            self._commit({
                "type": "baseline.created", "subject": "bl.handover",
                "actor": "alice.owner", "role": "admin", "rationale": "Try freeze with open import_debt",
                "evidence": [],
                "payload": {"input_set": "baseline-v1", "freeze_kind": "handover_freeze", "required_parties": ["owner"]},
            })
        self.assertIn("open import_debt", str(ctx_frz.exception))

        # Reconcile debt -> clears provisional on equipment.v201
        run_sot(
            self.store_dir, "import-debt", "reconcile", "import_debt.v201_paint",
            "--status", "modeled", "--resolution-note", "Modeled legacy_paint_spec on equipment.v201",
            "--modeled-in", "equipment.v201.legacy_paint_spec",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Pay down import debt",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        core.set_root(str(self.store_dir))
        self.assertFalse(core.cached_state()["entities"]["equipment.v201"]["data"]["provisional"])

    def test_structural_phase4_policy_mapping_gate_only_writes_and_history_immutability(self):
        """Structural: all Phase 4 events mapped in policy_actions; no Phase 4 module bypasses commit_events_locked; version history stays immutable."""
        p4_events = [
            "external_system.registered", "external_model.registered", "external_model.pushed",
            "external_model.pulled", "cad.geometry_updated", "import_debt.opened", "import_debt.reconciled",
        ]
        ev_schema = json.loads((ROOT / "schemas" / "event.schema.json").read_text(encoding="utf-8"))
        for et in p4_events:
            self.assertIn(et, ev_schema["properties"]["type"]["enum"])
            self.assertIn(et, EVENT_POLICY_ACTIONS)
            rule = authority.AUTHORITY_TABLE.get((et, "store"))
            self.assertIsNotNone(rule, f"missing authority rule for {et}")
            if rule.get("principal") == "any":
                self.assertTrue(str(ANY_PRINCIPAL_REASONS.get(et) or "").strip(), f"missing reason for {et}")

        # AST gate-only check: Phase 4 modules never open events.jsonl or entities/ directly for writing
        for rel in ("sot_pkg/external_systems_v3.py", "sot_pkg/external_models_v3.py", "sot_pkg/roundtrip_v3.py", "sot_pkg/cli_phase4.py"):
            src = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("events.jsonl", src, f"{rel} must not touch events.jsonl directly")
            tree = ast.parse(src)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open":
                    # Only manifest.json sync (in external_systems_v3), out_sheet export (cli_phase4), or read-only diff (roundtrip_v3)
                    self.assertNotIn("entities", ast.unparse(node))

        # History immutability check across CAD write updates
        run_sot(
            self.store_dir, "ext-system", "register", "cad.immut", "--system-role", "b",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Register CAD",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        run_sot(
            self.store_dir, "cad", "write", "plot_object.p1", "--external-system", "cad.immut",
            "--kind", "plot_object", "--geometry", '{"origin":[1,2,0]}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "v1 geometry",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        core.set_root(str(self.store_dir))
        v1_before = copy.deepcopy(core.cached_state()["entities"]["plot_object.p1"]["versions"]["1"])
        run_sot(
            self.store_dir, "cad", "write", "plot_object.p1", "--external-system", "cad.immut",
            "--geometry", '{"origin":[9,9,1]}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "v2 geometry",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        v1_after = core.cached_state()["entities"]["plot_object.p1"]["versions"]["1"]
        self.assertEqual(v1_before, v1_after)

    def test_e2e_phase4_binding_lifecycle_cad_brownfield_and_strict_validate(self):
        """E2E toy test: MCP + CLI binding lifecycle (register/push/pull/drift-reject/suspect/rerun), CAD write, brownfield debt reconciled, validate --strict clean."""
        # Verify MCP tool discovery includes Phase 4 tools
        core.set_root(str(self.store_dir))
        resp = mcp_server.handle_mcp_message({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
        tnames = {t["name"] for t in resp["result"]["tools"]}
        for expected in ("ext_system_register", "ext_model_register", "ext_model_push", "ext_model_pull", "cad_write", "import_debt_open", "import_debt_reconcile", "roundtrip_diff"):
            self.assertIn(expected, tnames)

        # Register Role (b) simulator + Role (b) CAD
        run_sot(
            self.store_dir, "ext-system", "register", "sim.e2e", "--system-role", "b",
            "--bound-external-model", "--deliverable-classes", "process_simulation",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Register E2E simulator",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        run_sot(
            self.store_dir, "ext-system", "register", "cad.e2e", "--system-role", "b",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Register E2E CAD",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        # Create equipment via Role (b) CAD adapter
        run_sot(
            self.store_dir, "cad", "write", "equipment.e201", "--external-system", "cad.e2e",
            "--kind", "equipment", "--title", "E-201 Cooler",
            "--geometry", '{"origin":[20.0,10.0,0.0],"bounds":{"min":[18,9,0],"max":[22,11,3]},"unit":"m"}',
            "--attributes", '{"tag":"E-201","mass_flow_kg_s":8.0,"t_in_c":90.0,"t_out_c":40.0,"p_in_bar":10.0}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Author E-201 in 3D plot plan",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        # Bind simulator -> push -> drift reject -> clean pull -> input change -> suspect -> rerun clears
        sim = FakeProcessSimulator(case_name="e201_case", cp_kj_kg_k=2.0)
        imap = {k: {"entity": "equipment.e201", "field": k} for k in ("mass_flow_kg_s", "t_in_c", "t_out_c", "p_in_bar")}
        omap = {"duty_kw": {"entity": "equipment.e201", "field": "duty_kw"}, "p_out_bar": {"entity": "equipment.e201", "field": "p_out_bar"}}
        run_sot(
            self.store_dir, "ext-model", "register", "external_model.e201",
            "--system", "sim.e2e", "--model-sha256", sim.model_sha256(),
            "--input-map", json.dumps(imap), "--output-map", json.dumps(omap),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Bind E-201 simulator",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        p1 = json.loads(run_sot(
            self.store_dir, "ext-model", "push", "external_model.e201",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Push E-201 inputs",
            principals_file=self.pfile, token=self.tokens["agent"],
        ).stdout)
        drift_run = sim.run(p1["pushed_inputs"], override_inputs={"t_in_c": 99.0})
        self.assertNotEqual(_cli(
            self.store_dir, "ext-model", "pull", "external_model.e201",
            "--stamp", json.dumps(p1["stamp"]), "--model-sha256", drift_run["model_sha256"],
            "--readback", json.dumps(drift_run["readback_inputs"]), "--outputs", json.dumps(drift_run["outputs"]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Drifted pull",
            principals_file=self.pfile, token=self.tokens["agent"],
        ).returncode, 0)
        ok_run = sim.run(p1["pushed_inputs"])
        run_sot(
            self.store_dir, "ext-model", "pull", "external_model.e201",
            "--stamp", json.dumps(p1["stamp"]), "--model-sha256", ok_run["model_sha256"],
            "--readback", json.dumps(ok_run["readback_inputs"]), "--outputs", json.dumps(ok_run["outputs"]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Clean pull",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        # Input change via CAD attribute update -> flips simulator binding suspect
        run_sot(
            self.store_dir, "cad", "write", "equipment.e201", "--external-system", "cad.e2e",
            "--geometry", '{"origin":[20.0,10.0,0.0],"bounds":{"min":[18,9,0],"max":[22,11,3]},"unit":"m"}',
            "--attributes", '{"mass_flow_kg_s":10.0}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Revise flow to 10 kg/s",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        self.assertTrue(json.loads(run_sot(self.store_dir, "ext-model", "status", "external_model.e201").stdout)["data"]["suspect"])
        # Re-push + re-pull clears suspect
        p2 = json.loads(run_sot(
            self.store_dir, "ext-model", "push", "external_model.e201",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Re-push E-201",
            principals_file=self.pfile, token=self.tokens["agent"],
        ).stdout)
        ok_run2 = sim.run(p2["pushed_inputs"])
        run_sot(
            self.store_dir, "ext-model", "pull", "external_model.e201",
            "--stamp", json.dumps(p2["stamp"]), "--model-sha256", ok_run2["model_sha256"],
            "--readback", json.dumps(ok_run2["readback_inputs"]), "--outputs", json.dumps(ok_run2["outputs"]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Clean re-pull",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        self.assertFalse(json.loads(run_sot(self.store_dir, "ext-model", "status", "external_model.e201").stdout)["data"]["suspect"])

        # Brownfield import + debt + reconciliation + 100% lossless roundtrip diff
        src_bf = Path(self.td.name) / "bf_e201.json"
        reg_bf = Path(self.td.name) / "reg_e201.json"
        src_bf.write_text(json.dumps({"tag": "E-201", "duty_kw": -1000.0, "insulation_class": "PP-50"}), encoding="utf-8")
        reg_bf.write_text(json.dumps({"tag": "E-201", "duty_kw": -1000.0}), encoding="utf-8")
        run_sot(
            self.store_dir, "import-debt", "open", "import_debt.e201_insul",
            "--doc-id", "doc.bf_e201", "--field", "insulation_class",
            "--span-text", "insulation_class: PP-50", "--reason", "Pending insulation field modeling",
            "--target-schema-item", "insulation_class", "--affected-entities", "equipment.e201",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Open brownfield debt",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        d_mid = json.loads(run_sot(self.store_dir, "roundtrip", "diff", str(src_bf), str(reg_bf)).stdout)
        self.assertEqual((d_mid["modeled_count"], d_mid["debt_held_count"], d_mid["lost_count"]), (2, 1, 0))
        # Model the field, reconcile debt, regenerate 100% lossless doc
        run_sot(
            self.store_dir, "import-debt", "reconcile", "import_debt.e201_insul",
            "--status", "modeled", "--resolution-note", "Added insulation_class to equipment.e201",
            "--modeled-in", "equipment.e201.insulation_class",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Reconcile brownfield debt",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        reg_bf.write_text(json.dumps({"tag": "E-201", "duty_kw": -1000.0, "insulation_class": "PP-50"}), encoding="utf-8")