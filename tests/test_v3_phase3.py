"""Tests for agent-SoT v3 Phase 3: lifecycle stages, asset continuity, findings, regulator approvals, handover & change orders."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "fixtures" / "v3" / "toy") not in sys.path:
    sys.path.insert(0, str(ROOT / "fixtures" / "v3" / "toy"))

from build_toy_phase3_store import init_toy_phase3_store, run_sot, sha256_text  # noqa: E402
from sot_pkg import core, mcp_server  # noqa: E402
from sot_pkg.commit_gate import commit_events_locked  # noqa: E402
from sot_pkg.core import SotError  # noqa: E402
from sot_pkg.gov_principals import clear_principal_context, set_principal_context  # noqa: E402
from sot_pkg.lifecycle_v3 import compute_as_built_deviations, current_project_stage  # noqa: E402
from sot_pkg.schema_check import validate  # noqa: E402


try:  # noqa: E402
    from tests.rejection_helpers import assertRejected, assert_rejected_result
except ModuleNotFoundError as _test_import_error:
    if _test_import_error.name not in ('tests', 'tests.rejection_helpers'):
        raise
    from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def _as_human(actor="alice.owner", role="admin", party="owner"):
    set_principal_context(principal_type="human", assurance="token_bound", party=party, actor=actor, role=role)


def _as_agent(actor="design-agent", role="contributor", party="contractor"):
    set_principal_context(principal_type="agent", assurance="token_bound", party=party, actor=actor, role=role)


class TestV3Phase3(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory(prefix="sot_p3_")
        self.store_dir, self.pfile, self.tokens, self.proj_id = init_toy_phase3_store(
            Path(self._td.name) / "store", initial_stage="concept"
        )
        core.set_root(str(self.store_dir))
        clear_principal_context()

    def tearDown(self):
        clear_principal_context()
        self._td.cleanup()

    def _commit(self, ev):
        ev = dict(ev)
        ev.setdefault("status", "Preliminary")
        return commit_events_locked([ev])

    # 1. Lifecycle stages, concept ranges, option_set down-selection, as-built deviations
    def test_concept_ranges_and_option_set_down_selection(self):
        _as_agent()
        # Concept range allowed in concept stage
        self._commit({
            "type": "entity.created",
            "subject": "equipment.p101",
            "actor": "design-agent",
            "role": "contributor",
            "rationale": "Concept pump sizing range",
            "evidence": [{"kind": "statement", "ref": "concept basis"}],
            "payload": {
                "kind": "equipment",
                "title": "Transfer Pump P-101",
                "data": {
                    "asset_id": "asset.00101",
                    "tag": "P-101",
                    "flow_rate": {"min": 80, "max": 120, "nominal": 100, "unit": "m3/h"},
                },
            },
        })
        # Create option_set with 3 competing options
        self._commit({
            "type": "entity.created",
            "subject": "option_set.pump_drive",
            "actor": "design-agent",
            "role": "contributor",
            "rationale": "Evaluate pump drive alternatives",
            "evidence": [{"kind": "statement", "ref": "concept study"}],
            "payload": {
                "kind": "option_set",
                "title": "Pump Drive Selection",
                "data": {
                    "state": "open",
                    "gate_target": "design",
                    "options": [
                        {"id": "opt_vfd", "summary": "Electric motor with VFD"},
                        {"id": "opt_fixed", "summary": "Fixed-speed electric motor"},
                        {"id": "opt_turbine", "summary": "Steam turbine drive"},
                    ],
                },
            },
        })
        # Gate transition to design blocked while option_set is open
        _as_human()
        with assertRejected(self, "INV-07.open_option_set_blocks_gate") as ctx:
            self._commit({
                "type": "stage.transitioned",
                "subject": self.proj_id,
                "actor": "alice.owner",
                "role": "admin",
                "rationale": "Attempt early FEED transition",
                "evidence": [],
                "payload": {"to_stage": "design"},
            })
        self.assertIn("INV-07.open_option_set_blocks_gate", str(ctx.exception))

        # Agent cannot down-select option_set
        _as_agent()
        with assertRejected(self, "FR-22.human_principal_required"):
            self._commit({
                "type": "option_set.down_selected",
                "subject": "option_set.pump_drive",
                "actor": "design-agent",
                "role": "contributor",
                "rationale": "Agent down-select attempt",
                "evidence": [],
                "payload": {
                    "selected_option": "opt_vfd",
                    "rejected_reasons": {"opt_fixed": "poor turndown", "opt_turbine": "no steam"},
                },
            })

        # Missing rejection reason for a losing option is rejected
        _as_human()
        with assertRejected(self, "INV-07.missing_rejection_rationale") as ctx:
            self._commit({
                "type": "option_set.down_selected",
                "subject": "option_set.pump_drive",
                "actor": "alice.owner",
                "role": "admin",
                "rationale": "Select VFD",
                "evidence": [],
                "payload": {"selected_option": "opt_vfd", "rejected_reasons": {"opt_fixed": "poor turndown"}},
            })
        self.assertIn("INV-07.missing_rejection_rationale", str(ctx.exception))

        # Human down-selection succeeds, retains losing options AND creates rejected_alternative records
        self._commit({
            "type": "option_set.down_selected",
            "subject": "option_set.pump_drive",
            "actor": "alice.owner",
            "role": "admin",
            "rationale": "Select VFD for turndown efficiency",
            "evidence": [],
            "payload": {
                "selected_option": "opt_vfd",
                "rejected_reasons": {"opt_fixed": "insufficient turndown", "opt_turbine": "no utility steam"},
            },
        })
        st = core.cached_state()
        oset = st["entities"]["option_set.pump_drive"]["data"]
        self.assertEqual(oset["state"], "down_selected")
        self.assertEqual(len(oset["options"]), 3)
        self.assertEqual(len(oset["rejected_alternative_ids"]), 2)
        for ra_id in oset["rejected_alternative_ids"]:
            self.assertEqual(st["entities"][ra_id]["kind"], "rejected_alternative")

        # Gate transition still blocked while unresolved concept range exists on P-101
        with assertRejected(self, "INV-07.unresolved_concept_ranges") as ctx:
            self._commit({
                "type": "stage.transitioned",
                "subject": self.proj_id,
                "actor": "alice.owner",
                "role": "admin",
                "rationale": "Advance to FEED",
                "evidence": [],
                "payload": {"to_stage": "design"},
            })
        self.assertIn("INV-07.unresolved_concept_ranges", str(ctx.exception))

        # Narrow concept range to point value in stage envelope (retaining concept history)
        _as_agent()
        self._commit({
            "type": "entity.revised",
            "subject": "equipment.p101",
            "actor": "design-agent",
            "role": "contributor",
            "rationale": "Narrow flow_rate to design point value",
            "evidence": [{"kind": "statement", "ref": "pump sizing"}],
            "payload": {
                "data": {
                    "flow_rate": {
                        "governing": "design",
                        "stages": {
                            "concept": {"value": {"min": 80, "max": 120, "unit": "m3/h"}},
                            "design": {"value": 105},
                        },
                    }
                }
            },
        })

        # Transition concept -> design now succeeds
        _as_human()
        self._commit({
            "type": "stage.transitioned",
            "subject": self.proj_id,
            "actor": "alice.owner",
            "role": "admin",
            "rationale": "Gate 2 approved: advance to design",
            "evidence": [],
            "payload": {"to_stage": "design"},
        })
        self.assertEqual(current_project_stage(core.cached_state()), "design")

        # Range values rejected after concept stage
        _as_agent()
        with assertRejected(self, "INV-07.range_not_allowed_post_concept") as ctx:
            self._commit({
                "type": "entity.revised",
                "subject": "equipment.p101",
                "actor": "design-agent",
                "role": "contributor",
                "rationale": "Attempt range in design stage",
                "evidence": [{"kind": "statement", "ref": "test"}],
                "payload": {"data": {"head_m": {"min": 20, "max": 40, "unit": "m"}}},
            })
        self.assertIn("INV-07.range_not_allowed_post_concept", str(ctx.exception))

        # Record as_built deviation and as_operated value without overwriting design
        self._commit({
            "type": "entity.revised",
            "subject": "equipment.p101",
            "actor": "design-agent",
            "role": "contributor",
            "rationale": "Record as-built and as-operated flow_rate",
            "evidence": [{"kind": "statement", "ref": "field survey"}],
            "payload": {
                "data": {
                    "flow_rate": {
                        "governing": "design",
                        "stages": {
                            "concept": {"value": {"min": 80, "max": 120, "unit": "m3/h"}},
                            "design": {"value": 105},
                            "as_built": {"value": 102},
                            "as_operated": {"value": 98},
                        },
                    }
                }
            },
        })
        ent = core.cached_state()["entities"]["equipment.p101"]
        self.assertEqual(ent["data"]["flow_rate"]["stages"]["design"]["value"], 105)
        self.assertEqual(ent["data"]["flow_rate"]["stages"]["as_operated"]["value"], 98)
        devs = compute_as_built_deviations(ent)
        self.assertEqual(len(devs), 1)
        self.assertEqual(devs[0]["design"], 105)
        self.assertEqual(devs[0]["as_built"], 102)

    # 2. Asset continuity: rename, replace, rerate, decommission
    def test_asset_rename_keeps_immutable_id_and_references(self):
        # Advance to design first
        _as_human()
        self._commit({
            "type": "stage.transitioned", "subject": self.proj_id,
            "actor": "alice.owner", "role": "admin", "rationale": "Enter design",
            "evidence": [], "payload": {"to_stage": "design"},
        })
        _as_agent()
        # Create two P&ID equipment nodes with asset_id, connect them, and persist layout hint
        self._commit({
            "type": "entity.created", "subject": "equipment.v101",
            "actor": "design-agent", "role": "contributor", "rationale": "Add vessel",
            "evidence": [],
            "payload": {
                "kind": "equipment", "title": "Vessel V-101",
                "data": {"asset_id": "asset.00042", "tag": "V-101", "sheet_id": "PID-001", "nozzles": [{"port_id": "N1"}]},
            },
        })
        self._commit({
            "type": "entity.created", "subject": "equipment.p101",
            "actor": "design-agent", "role": "contributor", "rationale": "Add pump",
            "evidence": [],
            "payload": {
                "kind": "equipment", "title": "Pump P-101",
                "data": {"asset_id": "asset.00043", "tag": "P-101", "sheet_id": "PID-001", "nozzles": [{"port_id": "SUCTION"}]},
            },
        })
        self._commit({
            "type": "connectivity.linked", "subject": "conn.v101_p101",
            "actor": "design-agent", "role": "contributor", "rationale": "Link vessel to pump",
            "evidence": [],
            "payload": {
                "connection_type": "process",
                "from_object": "equipment.v101", "from_port": "N1",
                "to_object": "equipment.p101", "to_port": "SUCTION",
            },
        })
        self._commit({
            "type": "layout.updated", "subject": "PID-001",
            "actor": "design-agent", "role": "contributor", "rationale": "Place V-101",
            "evidence": [],
            "payload": {"sheet_id": "PID-001", "objects": {"equipment.v101": {"x": 100, "y": 200}}},
        })

        # Mutating immutable asset_id via entity.revised is rejected
        with assertRejected(self, "INV-08.asset_id_immutable") as ctx:
            self._commit({
                "type": "entity.revised", "subject": "equipment.v101",
                "actor": "design-agent", "role": "contributor", "rationale": "Try changing asset_id",
                "evidence": [], "payload": {"data": {"asset_id": "asset.99999"}},
            })
        self.assertIn("INV-08.asset_id_immutable", str(ctx.exception))

        # Rename V-101 -> V-101A via asset.renamed
        self._commit({
            "type": "asset.renamed", "subject": "equipment.v101",
            "actor": "design-agent", "role": "contributor", "rationale": "Train A split",
            "evidence": [], "payload": {"new_tag": "V-101A"},
        })
        st = core.cached_state()
        ent = st["entities"]["equipment.v101"]
        self.assertEqual(ent["data"]["asset_id"], "asset.00042")
        self.assertEqual(ent["data"]["tag"], "V-101A")
        self.assertEqual(ent["data"]["aliases"][0]["tag"], "V-101")
        # P&ID connection and layout coordinates untouched
        self.assertEqual(st["v3_connections"]["conn.v101_p101"]["from_object"], "equipment.v101")
        self.assertEqual(st["v3_layout_hints"]["PID-001"]["objects"]["equipment.v101"], {"x": 100, "y": 200})

    def test_asset_replace_certs_stay_bound_to_old_serial(self):
        _as_human()
        self._commit({
            "type": "stage.transitioned", "subject": self.proj_id,
            "actor": "alice.owner", "role": "admin", "rationale": "Enter design",
            "evidence": [], "payload": {"to_stage": "design"},
        })
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.p201",
            "actor": "design-agent", "role": "contributor", "rationale": "Create pump with serial SN-1001",
            "evidence": [{"kind": "statement", "ref": "vendor PO"}],
            "payload": {
                "kind": "equipment", "title": "Pump P-201",
                "data": {"asset_id": "asset.00201", "tag": "P-201", "serial_number": "SN-1001"},
            },
        })
        self._commit({
            "type": "entity.created", "subject": "evidence.cert_sn1001",
            "actor": "design-agent", "role": "contributor", "rationale": "Register hydrotest cert for SN-1001",
            "evidence": [{"kind": "statement", "ref": "cert upload"}],
            "payload": {
                "kind": "evidence", "title": "Hydrotest Cert SN-1001",
                "data": {
                    "evidence_type": "vendor_test_cert",
                    "claim": "Hydrotest passed for SN-1001",
                    "artifact": {"sha256": sha256_text("cert-sn-1001"), "uri": "file://cert-1001.pdf"},
                    "bindings": [{"kind": "asset_serial", "asset_id": "asset.00201", "serial_number": "SN-1001"}],
                    "state": "active",
                },
            },
        })
        # Replace SN-1001 -> SN-2045
        self._commit({
            "type": "asset.replaced", "subject": "equipment.p201",
            "actor": "design-agent", "role": "contributor", "rationale": "Impeller failure; install spare unit",
            "evidence": [], "payload": {"old_serial": "SN-1001", "new_serial": "SN-2045"},
        })
        st = core.cached_state()
        # Certificate stays strictly bound to SN-1001 (never transferred to SN-2045!)
        cert_bind = st["entities"]["evidence.cert_sn1001"]["data"]["bindings"][0]
        self.assertEqual(cert_bind["serial_number"], "SN-1001")
        # Replacement unit flagged as missing its own vendor_test_cert
        p201 = st["entities"]["equipment.p201"]["data"]
        self.assertEqual(p201["serial_number"], "SN-2045")
        self.assertEqual(p201["retired_serials"][0]["serial_number"], "SN-1001")
        self.assertIn("vendor_test_cert", p201["missing_serial_certs"])

        # Handover freeze blocked while SN-2045 lacks its own certificate
        _as_human()
        with assertRejected(self, "INV-08.missing_replacement_certs_block_freeze") as ctx:
            self._commit({
                "type": "baseline.created", "subject": "baseline.ho1",
                "actor": "alice.owner", "role": "admin", "rationale": "Try handover",
                "evidence": [], "payload": {"freeze_kind": "handover_freeze", "required_parties": ["owner"]},
            })
        self.assertIn("INV-08.missing_replacement_certs_block_freeze", str(ctx.exception))

        # Registering new cert for SN-2045 clears missing_serial_certs
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "evidence.cert_sn2045",
            "actor": "design-agent", "role": "contributor", "rationale": "Register cert for SN-2045",
            "evidence": [{"kind": "statement", "ref": "new cert"}],
            "payload": {
                "kind": "evidence", "title": "Hydrotest Cert SN-2045",
                "data": {
                    "evidence_type": "vendor_test_cert",
                    "claim": "Hydrotest passed for SN-2045",
                    "artifact": {"sha256": sha256_text("cert-sn-2045"), "uri": "file://cert-2045.pdf"},
                    "bindings": [{"kind": "asset_serial", "asset_id": "asset.00201", "serial_number": "SN-2045"}],
                    "state": "active",
                },
            },
        })
        self.assertEqual(core.cached_state()["entities"]["equipment.p201"]["data"]["missing_serial_certs"], [])

    def test_asset_rerate_flags_dependent_calcs_and_proofs_suspect(self):
        _as_human()
        self._commit({
            "type": "stage.transitioned", "subject": self.proj_id,
            "actor": "alice.owner", "role": "admin", "rationale": "Enter design",
            "evidence": [], "payload": {"to_stage": "design"},
        })
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.v301",
            "actor": "design-agent", "role": "contributor", "rationale": "Create vessel",
            "evidence": [{"kind": "statement", "ref": "datasheet"}],
            "payload": {
                "kind": "equipment", "title": "Vessel V-301",
                "data": {
                    "asset_id": "asset.00301",
                    "tag": "V-301",
                    "design_pressure": {
                        "governing": "design",
                        "stages": {"design": {"value": 10}, "as_operated": {"value": 8}},
                    },
                },
            },
        })
        # Rerate without change_request rejected
        with assertRejected(self, "INV-08.change_request_required") as ctx:
            self._commit({
                "type": "asset.rerated", "subject": "equipment.v301",
                "actor": "design-agent", "role": "contributor", "rationale": "Increase MAWP",
                "evidence": [], "payload": {"design_updates": {"design_pressure": 14}},
            })
        self.assertIn("INV-08.change_request_required", str(ctx.exception))

        # Bind a calculation referencing equipment.v301 so we can verify suspect propagation
        self._commit({
            "type": "calc.bound", "subject": "calc.v301_wall", "input_set": "baseline-v1",
            "actor": "design-agent", "role": "contributor", "rationale": "Bind wall-thickness calc",
            "evidence": [{"kind": "statement", "ref": "ASME VIII"}],
            "payload": {
                "input_set": "baseline-v1", "engine": {"name": "asme-wall", "version": "1.0"},
                "inputs": [{"selector": "equipment.v301"}],
            },
        })
        # Register change_request entity first (Defect 5: rerate validates CR exists)
        self._commit({
            "type": "entity.created", "subject": "cr.042",
            "actor": "design-agent", "role": "contributor", "rationale": "Open MOC-042 for V-301 rerate",
            "evidence": [{"kind": "statement", "ref": "MOC-042"}],
            "payload": {"kind": "change_request", "title": "MOC-042 V-301 Rerate", "data": {"cr_status": "proposed", "targets": ["equipment.v301"]}},
        })
        # Governed rerate succeeds, archives prior design, keeps as_operated untouched, and flags dependent calc suspect
        self._commit({
            "type": "asset.rerated", "subject": "equipment.v301",
            "actor": "design-agent", "role": "contributor", "rationale": "MOC-042 pressure rerate",
            "change_request": "cr.042",
            "evidence": [],
            "payload": {"design_updates": {"design_pressure": 14}, "justification": "MOC-042 thickness verified", "change_request": "cr.042"},
        })
        st_after = core.cached_state()
        v301 = st_after["entities"]["equipment.v301"]["data"]
        self.assertEqual(v301["design_pressure"]["stages"]["design"]["value"], 14)
        self.assertEqual(v301["design_pressure"]["stages"]["as_operated"]["value"], 8)
        self.assertEqual(len(v301["rerate_history"]), 1)
        self.assertTrue(st_after["bindings"]["calc.v301_wall"].get("suspect"))

    def test_asset_decommissioned_and_decommissioning_freeze(self):
        _as_human()
        self._commit({
            "type": "stage.transitioned", "subject": self.proj_id,
            "actor": "alice.owner", "role": "admin", "rationale": "Enter design",
            "evidence": [], "payload": {"to_stage": "design"},
        })
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.pl401",
            "actor": "design-agent", "role": "contributor", "rationale": "Add buried line",
            "evidence": [{"kind": "statement", "ref": "plot plan"}],
            "payload": {"kind": "equipment", "title": "Buried Line PL-401", "data": {"asset_id": "asset.00401", "tag": "PL-401"}},
        })
        # Agent cannot decommission
        with assertRejected(self, "INV-08.human_decommission_required"):
            self._commit({
                "type": "asset.decommissioned", "subject": "equipment.pl401",
                "actor": "design-agent", "role": "contributor", "rationale": "Close line",
                "evidence": [], "payload": {"disposition": "left_in_place_buried"},
            })
        # Human records incomplete left-in-place -> blocks decommissioning_freeze
        _as_human()
        self._commit({
            "type": "asset.decommissioned", "subject": "equipment.pl401",
            "actor": "alice.owner", "role": "admin", "rationale": "Initial closure entry",
            "evidence": [], "payload": {"disposition": "left_in_place_buried"},
        })
        with assertRejected(self, "INV-08.incomplete_decommissioning_blocks_freeze") as ctx:
            self._commit({
                "type": "baseline.created", "subject": "baseline.decomm1",
                "actor": "alice.owner", "role": "admin", "rationale": "Try decomm freeze",
                "evidence": [], "payload": {"freeze_kind": "decommissioning_freeze", "required_parties": ["owner"]},
            })
        self.assertIn("INV-08.incomplete_decommissioning_blocks_freeze", str(ctx.exception))

        # Attach regulator sign-off evidence and complete left-in-place record
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "evidence.reg_closure",
            "actor": "design-agent", "role": "contributor", "rationale": "Register closure signoff",
            "evidence": [{"kind": "statement", "ref": "regulator letter"}],
            "payload": {
                "kind": "evidence", "title": "Regulator Closure Sign-off",
                "data": {
                    "evidence_type": "regulator_approval",
                    "claim": "Left-in-place buried closure approved",
                    "artifact": {"sha256": sha256_text("closure-ok"), "uri": "file://closure.pdf"},
                    "state": "active",
                },
            },
        })
        _as_human()
        self._commit({
            "type": "asset.decommissioned", "subject": "equipment.pl401",
            "actor": "alice.owner", "role": "admin", "rationale": "Complete left-in-place record",
            "evidence": [],
            "payload": {
                "disposition": "left_in_place_buried",
                "residual_inventory": "Nitrogen purged, 0 kg hydrocarbon",
                "isolation_points": ["BF-401-N", "BF-401-S"],
                "location_ref": "Corridor B, KP 0.0 to 1.2",
                "regulatory_signoff_evidence": "evidence.reg_closure",
            },
        })
        self._commit({
            "type": "baseline.created", "subject": "baseline.decomm1",
            "actor": "alice.owner", "role": "admin", "rationale": "Final decommissioning freeze",
            "evidence": [], "payload": {"freeze_kind": "decommissioning_freeze", "required_parties": ["owner"]},
        })
        self.assertEqual(core.cached_state()["baselines"]["baseline.decomm1"]["freeze_kind"], "decommissioning_freeze")

    # 3. Inspection finding lifecycle & SoD
    def test_finding_lifecycle_and_reviewer_sod(self):
        _as_human()
        self._commit({
            "type": "stage.transitioned", "subject": self.proj_id,
            "actor": "alice.owner", "role": "admin", "rationale": "Enter design",
            "evidence": [], "payload": {"to_stage": "design"},
        })
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.v501",
            "actor": "design-agent", "role": "contributor", "rationale": "Add vessel",
            "evidence": [{"kind": "statement", "ref": "dwg"}],
            "payload": {"kind": "equipment", "title": "Vessel V-501", "data": {"asset_id": "asset.00501", "tag": "V-501"}},
        })
        # Open finding with photo hash and claim
        self._commit({
            "type": "finding.opened", "subject": "finding.weld_01",
            "actor": "design-agent", "role": "contributor", "rationale": "Field weld undercut found",
            "evidence": [],
            "payload": {
                "target_entity": "equipment.v501",
                "claim": "Nozzle N1 weld undercut exceeds 1.0 mm",
                "evidence_artifact": {"sha256": sha256_text("photo-open-01"), "uri": "file://photo-open-01.jpg"},
            },
        })
        # Cannot accept without submitted fix evidence
        _as_human(actor="bob.reviewer", role="reviewer")
        with assertRejected(self, "INV-09.fix_evidence_required") as ctx:
            self._commit({
                "type": "finding.accepted", "subject": "finding.weld_01",
                "actor": "bob.reviewer", "role": "reviewer", "rationale": "Try closing early",
                "evidence": [], "payload": {},
            })
        self.assertIn("INV-09.fix_evidence_required", str(ctx.exception))

        # Cannot bypass via entity.revised
        with assertRejected(self, "INV-09.use_finding_accepted") as ctx:
            self._commit({
                "type": "entity.revised", "subject": "finding.weld_01",
                "actor": "bob.reviewer", "role": "reviewer", "rationale": "Try bypass",
                "evidence": [], "payload": {"data": {"state": "accepted"}},
            })
        self.assertIn("INV-09.use_finding_accepted", str(ctx.exception))

        # Human contractor submits fix evidence
        _as_human(actor="carol.contractor", role="contributor", party="contractor")
        self._commit({
            "type": "finding.fix_submitted", "subject": "finding.weld_01",
            "actor": "carol.contractor", "role": "contributor", "rationale": "Ground and re-welded; NDE passed",
            "evidence": [],
            "payload": {
                "fix_summary": "Weld repaired and 100% MT passed",
                "evidence_artifact": {"sha256": sha256_text("photo-fix-01"), "uri": "file://photo-fix-01.jpg"},
            },
        })

        # Submitter cannot accept their own fix (SoD)
        with assertRejected(self, "INV-09.sod_reviewer_is_submitter") as ctx:
            self._commit({
                "type": "finding.accepted", "subject": "finding.weld_01",
                "actor": "carol.contractor", "role": "contributor", "rationale": "Self-accept",
                "evidence": [], "payload": {},
            })
        self.assertIn("INV-09.sod_reviewer_is_submitter", str(ctx.exception))

        # Agent cannot accept fix
        _as_agent()
        with assertRejected(self, "FR-22.human_principal_required"):
            self._commit({
                "type": "finding.accepted", "subject": "finding.weld_01",
                "actor": "design-agent", "role": "contributor", "rationale": "Agent accept",
                "evidence": [], "payload": {},
            })

        # Independent human reviewer accepts fix -> both evidence items retained
        _as_human(actor="bob.reviewer", role="reviewer")
        self._commit({
            "type": "finding.accepted", "subject": "finding.weld_01",
            "actor": "bob.reviewer", "role": "reviewer", "rationale": "Verified repair photo and NDE",
            "evidence": [], "payload": {"acceptance_note": "Acceptable"},
        })
        fdata = core.cached_state()["entities"]["finding.weld_01"]["data"]
        self.assertEqual(fdata["state"], "accepted")
        self.assertEqual(fdata["opening_evidence"]["sha256"], sha256_text("photo-open-01"))
        self.assertEqual(fdata["fix_evidence"]["sha256"], sha256_text("photo-fix-01"))
        self.assertEqual(fdata["accepted_by"], "bob.reviewer")

    # 4. Regulator approvals: deterministic conditions, human disposition, pre-expiry alerts
    def test_approval_deterministic_conditions_and_human_disposition(self):
        _as_human()
        self._commit({
            "type": "stage.transitioned", "subject": self.proj_id,
            "actor": "alice.owner", "role": "admin", "rationale": "Enter design",
            "evidence": [], "payload": {"to_stage": "design"},
        })
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.v601",
            "actor": "design-agent", "role": "contributor", "rationale": "Create vessel",
            "evidence": [{"kind": "statement", "ref": "basis"}],
            "payload": {"kind": "equipment", "title": "Vessel V-601", "data": {"asset_id": "asset.00601", "tag": "V-601", "design_pressure": {"v": 10, "unit": "bar"}}},
        })
        self._commit({
            "type": "requirement.defined", "subject": "requirement.permit_max_p",
            "actor": "design-agent", "role": "contributor", "rationale": "Permit pressure ceiling",
            "evidence": [{"kind": "statement", "ref": "Permit Condition 1"}],
            "payload": {
                "title": "Permit Condition: Max Design Pressure <= 15 bar",
                "data": {
                    "authority_level": "regulation",
                    "verification_method": "analysis",
                    "target": "equipment.v601",
                    "constraints": [{"field": "design_pressure", "op": "<=", "value": {"v": 15, "unit": "bar"}}],
                },
            },
        })
        self._commit({
            "type": "entity.created", "subject": "approval.env_01",
            "actor": "design-agent", "role": "contributor", "rationale": "Register regulator permit",
            "evidence": [{"kind": "statement", "ref": "Permit ENV-01"}],
            "payload": {
                "kind": "approval",
                "title": "Environmental Permit ENV-01",
                "data": {
                    "regulator": "State Environmental Agency",
                    "permit_number": "ENV-2026-001",
                    "bound_entities": ["equipment.v601"],
                    "approval_conditions": ["requirement.permit_max_p"],
                    "expires_at": "2027-01-20",
                    "warn_before_days": 30,
                    "state": "active",
                },
            },
        })

        # Change within condition (10 -> 12 <= 15) keeps approval ACTIVE
        self._commit({
            "type": "entity.revised", "subject": "equipment.v601",
            "actor": "design-agent", "role": "contributor", "rationale": "Minor margin tweak",
            "evidence": [{"kind": "statement", "ref": "calc"}],
            "payload": {"data": {"design_pressure": {"v": 12, "unit": "bar"}}},
        })
        ad = core.cached_state()["entities"]["approval.env_01"]["data"]
        self.assertEqual(ad["state"], "active")
        self.assertFalse(ad.get("disposition_required"))

        # Change OUTSIDE condition (12 -> 18 > 15) flags approval SUSPECT
        self._commit({
            "type": "entity.revised", "subject": "equipment.v601",
            "actor": "design-agent", "role": "contributor", "rationale": "Higher pressure case",
            "evidence": [{"kind": "statement", "ref": "calc"}],
            "payload": {"data": {"design_pressure": {"v": 18, "unit": "bar"}}},
        })
        ad = core.cached_state()["entities"]["approval.env_01"]["data"]
        self.assertEqual(ad["state"], "suspect")
        self.assertTrue(ad["disposition_required"])
        self.assertIn("requirement.permit_max_p", ad["violated_conditions"])

        # Agent cannot disposition approval
        with assertRejected(self, "FR-22.human_principal_required"):
            self._commit({
                "type": "approval.dispositioned", "subject": "approval.env_01",
                "actor": "design-agent", "role": "contributor", "rationale": "Agent disposition",
                "evidence": [], "payload": {"disposition": "still_covered"},
            })

        # Human dispositions approval
        _as_human()
        self._commit({
            "type": "approval.dispositioned", "subject": "approval.env_01",
            "actor": "alice.owner", "role": "admin", "rationale": "Regulator confirmed amendment needed",
            "evidence": [], "payload": {"disposition": "amend"},
        })
        self.assertEqual(core.cached_state()["entities"]["approval.env_01"]["data"]["state"], "amend_required")

        # Pre-expiry and expired alerts via CLI status alerts
        res_warn = run_sot(self.store_dir, "status", "alerts", "--as-of", "2027-01-05")
        out_warn = json.loads(res_warn.stdout)
        self.assertEqual(len(out_warn["expiring_soon"]), 1)
        self.assertEqual(out_warn["expiring_soon"][0]["id"], "approval.env_01")

        res_exp = run_sot(self.store_dir, "status", "alerts", "--as-of", "2027-02-01")
        out_exp = json.loads(res_exp.stdout)
        self.assertEqual(len(out_exp["expired"]), 1)
        self.assertEqual(out_exp["expired"][0]["id"], "approval.env_01")

    # 5. Contractual handover freeze, post-freeze CO gate, and PCO flagging
    def test_handover_freeze_post_freeze_co_and_pco_flag(self):
        _as_human()
        self._commit({
            "type": "stage.transitioned", "subject": self.proj_id,
            "actor": "alice.owner", "role": "admin", "rationale": "Enter design",
            "evidence": [], "payload": {"to_stage": "design"},
        })
        # Register toy source Rev A and Rev B
        rev_a = ROOT / "fixtures" / "v3" / "toy" / "rev-a" / "toy-pdb-rev-a.txt"
        rev_b = ROOT / "fixtures" / "v3" / "toy" / "rev-b" / "toy-pdb-rev-b.txt"
        run_sot(self.store_dir, "source", "register", "document.toy_bod", "--file", str(rev_a), "--rev", "Rev A", "--role", "contributor")
        run_sot(self.store_dir, "source", "register", "document.toy_bod", "--file", str(rev_b), "--rev", "Rev B", "--role", "contributor")

        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.v701",
            "actor": "design-agent", "role": "contributor", "rationale": "Add vessel",
            "evidence": [{"kind": "statement", "ref": "basis"}],
            "payload": {"kind": "equipment", "title": "Vessel V-701", "data": {"asset_id": "asset.00701", "tag": "V-701", "design_pressure": 10}},
        })
        # Provisional item blocks handover_freeze
        self._commit({
            "type": "entity.revised", "subject": "equipment.v701",
            "actor": "design-agent", "role": "contributor", "rationale": "Provisional weight",
            "evidence": [{"kind": "assumption", "ref": "prelim weight"}],
            "payload": {"data": {"dry_weight_kg": 1500}, "field_provenance": {"dry_weight_kg": {"basis": "assumed", "rationale": "prelim weight"}}},
        })
        _as_human()
        with assertRejected(self, "INV-14.provisional_blocks_handover") as ctx:
            self._commit({
                "type": "baseline.created", "subject": "baseline.handover_1",
                "actor": "alice.owner", "role": "admin", "rationale": "Try handover with provisional",
                "evidence": [],
                "payload": {
                    "freeze_kind": "handover_freeze",
                    "required_parties": ["owner", "contractor"],
                    "bound_sources": [{"doc_id": "document.toy_bod", "revision": "Rev A"}],
                },
            })
        self.assertIn("INV-14", str(ctx.exception))

        # Clear provisional item, then create and two-party sign handover_freeze
        _as_agent()
        self._commit({
            "type": "entity.revised", "subject": "equipment.v701",
            "actor": "design-agent", "role": "contributor", "rationale": "Vendor confirmed weight",
            "evidence": [{"kind": "statement", "ref": "vendor datasheet"}],
            "payload": {"data": {"dry_weight_kg": 1520}, "field_provenance": {"dry_weight_kg": {"basis": "measured", "rationale": "vendor confirmed"}}},
        })
        _as_human()
        self._commit({
            "type": "baseline.created", "subject": "baseline.handover_1",
            "actor": "alice.owner", "role": "admin", "rationale": "Contractual handover freeze",
            "evidence": [],
            "payload": {
                "freeze_kind": "handover_freeze",
                "required_parties": ["owner", "contractor"],
                "bound_sources": [{"doc_id": "document.toy_bod", "revision": "Rev A"}],
            },
        })
        run_sot(
            self.store_dir, "baseline", "sign", "baseline.handover_1",
            "--party", "owner", "--role", "admin", "--rationale", "Owner signs handover",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        run_sot(
            self.store_dir, "baseline", "sign", "baseline.handover_1",
            "--party", "contractor", "--role", "contributor", "--rationale", "Contractor signs handover",
            principals_file=self.pfile, token=self.tokens["contractor"],
        )
        self.assertEqual(core.cached_state()["baselines"]["baseline.handover_1"]["freeze_state"], "frozen")

        # Client source revision Rev A -> Rev B flags potential_change_order!
        diff_res = run_sot(self.store_dir, "source", "diff", "document.toy_bod", "--from", "Rev A", "--to", "Rev B")
        diff_out = json.loads(diff_res.stdout)
        self.assertTrue(diff_out["contract_frozen"])
        self.assertGreater(len(diff_out["potential_change_orders"]), 0)

        # Post-freeze edit without approved change order is REJECTED
        _as_agent()
        with assertRejected(self, "INV-06.frozen_store_requires_change_order") as ctx:
            self._commit({
                "type": "entity.revised", "subject": "equipment.v701",
                "actor": "design-agent", "role": "contributor", "rationale": "Unapproved post-freeze edit",
                "evidence": [{"kind": "statement", "ref": "none"}],
                "payload": {"data": {"design_pressure": 11}},
            })
        self.assertIn("INV-06.frozen_store_requires_change_order", str(ctx.exception))

        # Open change order via CLI; agent cannot approve it; human approves it; then edit succeeds!
        run_sot(
            self.store_dir, "change-order", "open", "change_order.co_001",
            "--title", "Rev B pressure update", "--baseline", "baseline.handover_1",
            "--role", "contributor", "--rationale", "Flagged from Rev B diff",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        bad_app = run_sot(
            self.store_dir, "change-order", "approve", "change_order.co_001",
            "--role", "contributor", "--rationale", "Agent try approve",
            principals_file=self.pfile, token=self.tokens["agent"], check=False,
        )
        assert_rejected_result(self, bad_app, "FR-22.human_principal_required")

        run_sot(
            self.store_dir, "change-order", "approve", "change_order.co_001",
            "--role", "admin", "--rationale", "Owner approves CO-001",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        # Now post-freeze edit carrying approved change_order succeeds
        run_sot(
            self.store_dir, "asset", "rename", "equipment.v701",
            "--new-tag", "V-701R", "--change-order", "change_order.co_001",
            "--role", "contributor", "--rationale", "Rename under CO-001",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        self.assertEqual(core.cached_state()["entities"]["equipment.v701"]["data"]["tag"], "V-701R")

    # 6. CLI + MCP roundtrip & strict validation
    def test_phase3_cli_and_mcp_roundtrip_and_strict_validate(self):
        # Verify Phase 3 MCP tools are exposed on v3 store
        resp = mcp_server.handle_mcp_message({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
        tool_names = {t["name"] for t in resp["result"]["tools"]}
        for expected in (
            "stage_transition", "stage_status", "option_set_down_select",
            "asset_rename", "asset_replace", "asset_rerate", "asset_decommission",
            "finding_open", "finding_submit_fix", "finding_accept",
            "approval_disposition", "status_alerts", "change_order_open", "change_order_approve",
        ):
            self.assertIn(expected, tool_names)

        # Call stage_status and status_alerts through MCP
        r1 = mcp_server.handle_mcp_message({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "stage_status", "arguments": {}}})
        d1 = json.loads(r1["result"]["content"][0]["text"])
        self.assertEqual(d1["current_stage"], "concept")

        r2 = mcp_server.handle_mcp_message({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "status_alerts", "arguments": {}}})
        d2 = json.loads(r2["result"]["content"][0]["text"])
        self.assertIn("total_expiry_alerts", d2)

        # Strict validation via CLI passes cleanly with zero errors
        vres = run_sot(self.store_dir, "validate", "--strict")
        self.assertEqual(vres.returncode, 0)
        self.assertNotIn("missing evidence", (vres.stdout + vres.stderr).lower())


if __name__ == "__main__":
    unittest.main()
