"""Comprehensive Phase 3 defect regression tests, structural invariant tests, and full E2E toy facility lifecycle test."""
import copy
import json
import os
import subprocess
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
from sot_pkg import aliases, core, views  # noqa: E402
from sot_pkg.commit_gate import commit_events_locked  # noqa: E402
from sot_pkg.core import SotError  # noqa: E402
from sot_pkg.gov_principals import clear_principal_context, set_principal_context  # noqa: E402
from sot_pkg.schema_check import validate  # noqa: E402

REQUIRED_SNAP_KEYS = ("version", "title", "status", "data", "refs", "tags", "provenance", "event_id")

PHASE3_EVENT_TYPES = (
    "stage.transitioned",
    "option_set.down_selected",
    "asset.renamed",
    "asset.replaced",
    "asset.rerated",
    "asset.decommissioned",
    "finding.opened",
    "finding.fix_submitted",
    "finding.accepted",
    "approval.dispositioned",
    "change_order.opened",
    "change_order.approved",
)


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


def _cli(store_dir, *args, principals_file=None, token=None):
    cmd = [sys.executable, str(ROOT / "sot.py"), "--root", str(store_dir)]
    if principals_file:
        cmd.extend(["--principals-file", str(principals_file)])
    if token:
        cmd.extend(["--principal-token", str(token)])
    cmd.extend(args)
    return subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, check=False)


class _Phase3Base(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="sot_p3_fix_")
        self.store_dir, self.pfile, self.tokens, self.proj_id = init_toy_phase3_store(
            Path(self.td.name) / "store", initial_stage="concept"
        )
        core.set_root(self.store_dir)
        clear_principal_context()

    def tearDown(self):
        clear_principal_context()
        core.set_root(str(ROOT / "fixtures" / "house"))
        self.td.cleanup()

    def _commit(self, ev):
        ev = dict(ev)
        ev.setdefault("status", "Preliminary")
        return commit_events_locked([ev])

    def _snapshot_versions(self, st):
        return copy.deepcopy({
            eid: ent.get("versions", {})
            for eid, ent in (st.get("entities") or {}).items()
        })

    def _assert_versions_complete_and_immutable(self, before_snaps, st, label=""):
        ents = st.get("entities") or {}
        # 1. No existing version snapshot was altered (Defect 2 structural check)
        for eid, old_vers in before_snaps.items():
            self.assertIn(eid, ents, f"{label}: entity {eid} vanished")
            cur_vers = ents[eid].get("versions") or {}
            for vkey, old_snap in old_vers.items():
                self.assertIn(vkey, cur_vers, f"{label}: {eid} version {vkey} vanished")
                self.assertEqual(
                    cur_vers[vkey], old_snap,
                    f"{label}: historical snapshot {eid}@v{vkey} was mutated!",
                )
        # 2. Every entity and every version snapshot is complete and readable (Defect 1 structural check)
        for eid, ent in ents.items():
            vers = ent.get("versions") or {}
            self.assertTrue(vers, f"{label}: entity {eid} has no versions")
            for vkey, snap in vers.items():
                for req_k in REQUIRED_SNAP_KEYS:
                    self.assertIn(req_k, snap, f"{label}: {eid}@v{vkey} missing '{req_k}'")
                resolved = core._entity_at(ent, vkey)
                self.assertEqual(resolved["id"], eid)
        head = core.resolve_head(st)
        self.assertEqual(set(head["entities"].keys()), set(ents.keys()), f"{label}: resolve_head mismatch")
        qr = views.query_records(st, kind="entity")
        self.assertGreaterEqual(len(qr.get("items", qr.get("entities", []))), len(ents))


class TestV3Phase3FixesAndE2E(_Phase3Base):
    def test_structural_complete_version_snapshots_and_immutability_across_all_phase3_events(self):
        """Defects 1 & 2 structural test: every Phase 3 event writes complete snapshots and never mutates prior versions."""
        st = core.cached_state()
        snaps = self._snapshot_versions(st)

        def step(label, fn):
            nonlocal snaps
            fn()
            st_now = core.cached_state()
            self._assert_versions_complete_and_immutable(snaps, st_now, label=label)
            snaps = self._snapshot_versions(st_now)

        # option_set.down_selected (creates rejected_alternative)
        _as_agent()
        step("create option_set", lambda: self._commit({
            "type": "entity.created", "subject": "option_set.pump_type",
            "actor": "design-agent", "role": "contributor", "rationale": "Concept options",
            "evidence": [{"kind": "statement", "ref": "study"}],
            "payload": {
                "kind": "option_set", "title": "Pump Type Options",
                "data": {"state": "open", "options": [{"id": "opt_a", "name": "Centrifugal"}, {"id": "opt_b", "name": "PD"}]},
            },
        }))
        _as_human()
        step("option_set.down_selected", lambda: self._commit({
            "type": "option_set.down_selected", "subject": "option_set.pump_type",
            "actor": "alice.owner", "role": "admin", "rationale": "Select centrifugal",
            "evidence": [], "payload": {"selected_option": "opt_a", "rejected_reasons": {"opt_b": "Pulsation risk"}},
        }))
        step("stage.transitioned", lambda: self._commit({
            "type": "stage.transitioned", "subject": "project.toy_phase3_v3",
            "actor": "alice.owner", "role": "admin", "rationale": "Enter design",
            "evidence": [], "payload": {"to_stage": "design"},
        }))

        # asset.renamed, asset.replaced, asset.rerated
        _as_agent()
        step("create equipment", lambda: self._commit({
            "type": "entity.created", "subject": "equipment.p101",
            "actor": "design-agent", "role": "contributor", "rationale": "Add pump",
            "evidence": [],
            "payload": {
                "kind": "equipment", "title": "Feed Pump P-101",
                "data": {"asset_id": "asset.p101", "tag": "P-101", "serial_number": "SN-100", "design_pressure": {"v": 10, "unit": "bar"}},
            },
        }))
        step("asset.renamed", lambda: self._commit({
            "type": "asset.renamed", "subject": "equipment.p101",
            "actor": "design-agent", "role": "contributor", "rationale": "Train A rename",
            "evidence": [], "payload": {"new_tag": "P-101A"},
        }))
        step("asset.replaced", lambda: self._commit({
            "type": "asset.replaced", "subject": "equipment.p101",
            "actor": "design-agent", "role": "contributor", "rationale": "Install spare",
            "evidence": [], "payload": {"old_serial": "SN-100", "new_serial": "SN-200"},
        }))
        step("create cr", lambda: self._commit({
            "type": "entity.created", "subject": "cr.rerate1",
            "actor": "design-agent", "role": "contributor", "rationale": "Open CR",
            "evidence": [{"kind": "statement", "ref": "MOC-1"}],
            "payload": {"kind": "change_request", "title": "MOC-1", "data": {"cr_status": "proposed", "targets": ["equipment.p101"]}},
        }))
        step("asset.rerated", lambda: self._commit({
            "type": "asset.rerated", "subject": "equipment.p101",
            "actor": "design-agent", "role": "contributor", "rationale": "Rerate pressure",
            "change_request": "cr.rerate1", "evidence": [],
            "payload": {"design_updates": {"design_pressure": {"v": 12, "unit": "bar"}}, "change_request": "cr.rerate1"},
        }))

        # finding.opened, finding.fix_submitted, finding.accepted
        step("finding.opened", lambda: self._commit({
            "type": "finding.opened", "subject": "finding.f1",
            "actor": "design-agent", "role": "contributor", "rationale": "Walkdown",
            "evidence": [],
            "payload": {"target_entity": "equipment.p101", "claim": "Minor leak", "evidence_artifact": {"sha256": sha256_text("leak")}},
        }))
        _as_agent("carol.contractor", "contributor")
        step("finding.fix_submitted", lambda: self._commit({
            "type": "finding.fix_submitted", "subject": "finding.f1",
            "actor": "carol.contractor", "role": "contributor", "rationale": "Tightened flange",
            "evidence": [], "payload": {"fix_summary": "Retorqued", "evidence_artifact": {"sha256": sha256_text("fix")}},
        }))
        _as_human("bob.reviewer", "reviewer")
        step("finding.accepted", lambda: self._commit({
            "type": "finding.accepted", "subject": "finding.f1",
            "actor": "bob.reviewer", "role": "reviewer", "rationale": "Verified dry",
            "evidence": [], "payload": {"acceptance_note": "Dry under test"},
        }))

        # approval + approval.dispositioned
        _as_agent()
        step("create approval", lambda: self._commit({
            "type": "entity.created", "subject": "approval.p1",
            "actor": "design-agent", "role": "contributor", "rationale": "Permit",
            "evidence": [{"kind": "statement", "ref": "permit-1"}],
            "payload": {"kind": "approval", "title": "Permit 1", "data": {"bound_entities": ["equipment.p101"], "state": "active"}},
        }))
        _as_human()
        step("approval.dispositioned", lambda: self._commit({
            "type": "approval.dispositioned", "subject": "approval.p1",
            "actor": "alice.owner", "role": "admin", "rationale": "Confirmed covered",
            "evidence": [], "payload": {"disposition": "still_covered", "rationale": "Within permit"},
        }))

        # change_order.opened, change_order.approved, asset.decommissioned
        _as_agent()
        step("change_order.opened", lambda: self._commit({
            "type": "change_order.opened", "subject": "change_order.co1",
            "actor": "design-agent", "role": "contributor", "rationale": "Draft CO",
            "evidence": [], "payload": {"title": "CO-1"},
        }))
        _as_human()
        step("change_order.approved", lambda: self._commit({
            "type": "change_order.approved", "subject": "change_order.co1",
            "actor": "alice.owner", "role": "admin", "rationale": "Approve CO",
            "evidence": [], "payload": {"approval_note": "Approved"},
        }))
        step("asset.decommissioned", lambda: self._commit({
            "type": "asset.decommissioned", "subject": "equipment.p101",
            "actor": "alice.owner", "role": "admin", "rationale": "Retire pump",
            "evidence": [], "payload": {"disposition": "removed"},
        }))

    def test_asset_rename_preserves_history_and_exact_alias_resolution(self):
        """Defect 2: rename never mutates v1 tag and alias resolve <old_tag> returns exact asset (no fuzzy mismatch)."""
        _as_human()
        self._commit({
            "type": "stage.transitioned", "subject": "project.toy_phase3_v3",
            "actor": "alice.owner", "role": "admin", "rationale": "Enter design",
            "evidence": [], "payload": {"to_stage": "design"},
        })
        _as_agent()
        for eid, tag in (("equipment.p101", "P-101"), ("equipment.p102", "P-102")):
            self._commit({
                "type": "entity.created", "subject": eid,
                "actor": "design-agent", "role": "contributor", "rationale": f"Add {tag}",
                "evidence": [],
                "payload": {"kind": "equipment", "title": f"Pump {tag}", "data": {"asset_id": f"asset.{tag}", "tag": tag}},
            })
        run_sot(
            self.store_dir, "asset", "rename", "equipment.p101", "--new-tag", "P-101A",
            "--role", "contributor", "--rationale", "Train A split",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        st = core.cached_state()
        p101 = st["entities"]["equipment.p101"]
        self.assertEqual(p101["versions"]["1"]["data"]["tag"], "P-101")
        self.assertEqual(p101["versions"]["2"]["data"]["tag"], "P-101A")
        resolved_id, meta = aliases.resolve_entity_alias(st, "P-101")
        self.assertEqual(resolved_id, "equipment.p101")
        self.assertEqual(meta["match_type"], "exact_alias")

    def test_frozen_handover_approved_co_edits_and_additive_operational_source_records(self):
        """Defect 3: post-freeze approved CO edits work & record linkage; as_operated & source revisions allowed without CO."""
        _as_human()
        self._commit({
            "type": "stage.transitioned", "subject": "project.toy_phase3_v3",
            "actor": "alice.owner", "role": "admin", "rationale": "Enter design",
            "evidence": [], "payload": {"to_stage": "design"},
        })
        # Register initial controlled source Rev A before freeze
        src_a = os.path.join(self.td.name, "basis_revA.md")
        src_b = os.path.join(self.td.name, "basis_revB.md")
        Path(src_a).write_text("# 1. Process Basis\nDesign pressure shall be 10 bar.\n", encoding="utf-8")
        Path(src_b).write_text("# 1. Process Basis\nDesign pressure shall be 14 bar.\n", encoding="utf-8")
        run_sot(
            self.store_dir, "source", "register", "doc.basis", "--file", src_a, "--rev", "A",
            "--role", "contributor", "--rationale", "Register Rev A",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        run_sot(
            self.store_dir, "pid", "add", "equipment.v101", "--kind", "equipment", "--tag", "V-101", "--sheet", "PID-001",
            "--data", json.dumps({
                "asset_id": "asset.v101",
                "operating_pressure": {"governing": "design", "stages": {"design": {"value": 10}}},
            }),
            "--role", "contributor", "--actor", "design-agent",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        # Create and two-party sign handover_freeze via CLI baseline create options (Defect 7)
        run_sot(
            self.store_dir, "baseline", "create", "baseline.ho1",
            "--freeze-kind", "handover_freeze", "--required-parties", "contractor,owner",
            "--bound-sources", "doc.basis@A",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Handover freeze",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        run_sot(
            self.store_dir, "baseline", "sign", "baseline.ho1", "--party", "contractor",
            "--role", "contributor", "--actor", "carol.contractor", "--rationale", "Contractor sign",
            principals_file=self.pfile, token=self.tokens["contractor"],
        )
        run_sot(
            self.store_dir, "baseline", "sign", "baseline.ho1", "--party", "owner",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Owner sign",
            principals_file=self.pfile, token=self.tokens["owner"],
        )

        # (a) Engineering edit without CO is blocked
        r_block = _cli(
            self.store_dir, "pid", "edit", "equipment.v101", "--data", '{"notes":"no co"}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Unapproved",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        assert_rejected_result(self, r_block, "INV-06.frozen_store_requires_change_order")
        self.assertIn("frozen_store_requires_change_order", r_block.stderr + r_block.stdout)

        # (b) Additive operational reading (as_operated only) allowed WITHOUT CO
        _as_agent()
        self._commit({
            "type": "entity.revised", "subject": "equipment.v101",
            "actor": "design-agent", "role": "contributor", "rationale": "Record field operating pressure",
            "evidence": [{"kind": "statement", "ref": "DCS-tag-PT101"}],
            "payload": {
                "data": {
                    "operating_pressure": {
                        "governing": "design",
                        "stages": {"design": {"value": 10}, "as_operated": {"value": 8.4}},
                    },
                },
            },
        })

        # (c) Registering client Rev B source revision allowed WITHOUT CO so source diff can flag PCO
        run_sot(
            self.store_dir, "source", "register", "doc.basis", "--file", src_b, "--rev", "B",
            "--role", "contributor", "--rationale", "Register client Rev B for comparison",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        diff_out = run_sot(
            self.store_dir, "source", "diff", "doc.basis", "--from", "A", "--to", "B",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        self.assertTrue(diff_out)

        # (d) Open and approve change order, then run pid edit, propose entity.revised, and requirement edit WITH CO
        run_sot(
            self.store_dir, "change-order", "open", "change_order.co_001",
            "--title", "Rev B pressure update", "--baseline", "baseline.ho1",
            "--role", "contributor", "--rationale", "PCO from Rev B diff",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        run_sot(
            self.store_dir, "change-order", "approve", "change_order.co_001",
            "--role", "admin", "--rationale", "Owner approves CO-001",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        run_sot(
            self.store_dir, "pid", "edit", "equipment.v101", "--data", '{"design_notes":"Updated under CO-001"}',
            "--change-request", "change_order.co_001",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Apply CO-001 via pid edit",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        run_sot(
            self.store_dir, "propose", "--type", "entity.revised", "--subject", "equipment.v101",
            "--data", '{"material":"316L"}', "--change-order", "change_order.co_001",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Apply CO-001 via propose",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        # Requirement created + agreed under CO
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "requirement.co_p1",
            "actor": "design-agent", "role": "contributor", "rationale": "Add CO requirement",
            "evidence": [{"kind": "statement", "ref": "CO-001"}],
            "payload": {
                "kind": "requirement", "title": "CO Pressure Limit",
                "change_order": "change_order.co_001",
                "data": {"statement": "Vessel V-101 shall withstand 14 bar.", "req_level": "L2", "req_status": "draft", "verification_method": "analysis", "acceptance_criterion": "MAWP >= 14 bar", "target": "equipment.v101"},
            },
        })
        run_sot(
            self.store_dir, "req", "agree", "requirement.co_p1",
            "--change-order", "change_order.co_001",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Owner agrees CO requirement",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        st = core.cached_state()
        co_data = st["entities"]["change_order.co_001"]["data"]
        self.assertGreaterEqual(len(co_data.get("applied_events") or []), 3)
        self.assertIn("equipment.v101", co_data.get("affected_entities") or [])
        v101 = st["entities"]["equipment.v101"]
        self.assertEqual(v101["versions"][str(v101["version"])].get("change_order"), "change_order.co_001")

    def test_serial_bound_certificate_hash_reuse_rejected_and_new_cert_clears_alert(self):
        """Defect 4: retired-serial cert hash cannot be reused on replacement serial; genuinely new cert clears alert."""
        _as_human()
        self._commit({
            "type": "stage.transitioned", "subject": "project.toy_phase3_v3",
            "actor": "alice.owner", "role": "admin", "rationale": "Enter design",
            "evidence": [], "payload": {"to_stage": "design"},
        })
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.p201",
            "actor": "design-agent", "role": "contributor", "rationale": "Add pump",
            "evidence": [],
            "payload": {"kind": "equipment", "title": "Pump P-201", "data": {"asset_id": "asset.p201", "tag": "P-201", "serial_number": "SN-OLD"}},
        })
        old_hash = sha256_text("cert-sn-old-pdf")
        self._commit({
            "type": "entity.created", "subject": "evidence.cert_old",
            "actor": "design-agent", "role": "contributor", "rationale": "Bind old cert",
            "evidence": [{"kind": "statement", "ref": "FAT-OLD"}],
            "payload": {
                "kind": "evidence", "title": "FAT Cert SN-OLD",
                "data": {
                    "evidence_type": "vendor_test_cert", "claim": "Passed FAT",
                    "artifact": {"sha256": old_hash, "uri": "file://fat-old.pdf"},
                    "bindings": [{"kind": "asset_serial", "asset_id": "asset.p201", "serial_number": "SN-OLD"}],
                    "state": "active",
                },
            },
        })
        self._commit({
            "type": "asset.replaced", "subject": "equipment.p201",
            "actor": "design-agent", "role": "contributor", "rationale": "Replace pump",
            "evidence": [], "payload": {"old_serial": "SN-OLD", "new_serial": "SN-NEW", "required_cert_types": ["vendor_test_cert"]},
        })
        # Attempting to reuse old_hash for SN-NEW is rejected!
        with assertRejected(self, "INV-08.certificate_hash_reused") as ctx:
            self._commit({
                "type": "entity.created", "subject": "evidence.cert_reused",
                "actor": "design-agent", "role": "contributor", "rationale": "Try reusing old cert",
                "evidence": [{"kind": "statement", "ref": "FAT-REUSE"}],
                "payload": {
                    "kind": "evidence", "title": "Reused Cert",
                    "data": {
                        "evidence_type": "vendor_test_cert", "claim": "Passed FAT",
                        "artifact": {"sha256": old_hash, "uri": "file://fat-old-copy.pdf"},
                        "bindings": [{"kind": "asset_serial", "asset_id": "asset.p201", "serial_number": "SN-NEW"}],
                        "state": "active",
                    },
                },
            })
        self.assertIn("INV-08.certificate_hash_reused", str(ctx.exception))

        # Genuinely new cert clears missing_replacement_certs alert and validate warning
        new_hash = sha256_text("cert-sn-new-pdf")
        self._commit({
            "type": "entity.created", "subject": "evidence.cert_new",
            "actor": "design-agent", "role": "contributor", "rationale": "Bind new cert",
            "evidence": [{"kind": "statement", "ref": "FAT-NEW"}],
            "payload": {
                "kind": "evidence", "title": "FAT Cert SN-NEW",
                "data": {
                    "evidence_type": "vendor_test_cert", "claim": "Passed FAT",
                    "artifact": {"sha256": new_hash, "uri": "file://fat-new.pdf"},
                    "bindings": [{"kind": "asset_serial", "asset_id": "asset.p201", "serial_number": "SN-NEW"}],
                    "state": "active",
                },
            },
        })
        alerts = json.loads(run_sot(self.store_dir, "status", "alerts").stdout)
        self.assertEqual(alerts["missing_replacement_certs"], [])
        vdoc = json.loads(_cli(self.store_dir, "validate", "--strict", "--json").stdout); warns = vdoc.get("warnings", [])
        self.assertFalse(any("missing_replacement_cert" in w for w in warns))

    def test_asset_rerate_validates_cr_and_unit_aware_approval_condition_breach(self):
        """Defect 5: rerate validates CR exists and re-evaluates approval conditions with unit-aware comparison."""
        _as_human()
        self._commit({
            "type": "stage.transitioned", "subject": "project.toy_phase3_v3",
            "actor": "alice.owner", "role": "admin", "rationale": "Enter design",
            "evidence": [], "payload": {"to_stage": "design"},
        })
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.v201",
            "actor": "design-agent", "role": "contributor", "rationale": "Add vessel",
            "evidence": [],
            "payload": {
                "kind": "equipment", "title": "Vessel V-201",
                "data": {"asset_id": "asset.v201", "tag": "V-201", "design_pressure": {"v": 10, "unit": "bar"}},
            },
        })
        self._commit({
            "type": "entity.created", "subject": "requirement.permit_p",
            "actor": "design-agent", "role": "contributor", "rationale": "Permit max pressure 15 bar",
            "evidence": [{"kind": "statement", "ref": "Permit-Cond-1"}],
            "payload": {
                "kind": "requirement", "title": "Permit Max Pressure 15 bar",
                "data": {
                    "statement": "Vessel V-201 design pressure shall not exceed 15 bar.",
                    "req_level": "L1", "req_status": "draft", "verification_method": "analysis",
                    "target": "equipment.v201",
                    "constraints": [{"field": "design_pressure", "op": "<=", "value": 15, "unit": "bar"}],
                },
            },
        })
        self._commit({
            "type": "entity.created", "subject": "approval.env_p1",
            "actor": "design-agent", "role": "contributor", "rationale": "Register permit",
            "evidence": [{"kind": "statement", "ref": "EPA-101"}],
            "payload": {
                "kind": "approval", "title": "Environmental Permit",
                "data": {
                    "bound_entities": ["equipment.v201"],
                    "approval_conditions": ["requirement.permit_p"],
                    "state": "active",
                },
            },
        })
        # Nonexistent CR rejected
        with assertRejected(self, "INV-08.unknown_change_request") as ctx:
            self._commit({
                "type": "asset.rerated", "subject": "equipment.v201",
                "actor": "design-agent", "role": "contributor", "rationale": "Fake CR",
                "change_request": "cr.nonexistent", "evidence": [],
                "payload": {"design_updates": {"design_pressure": {"v": 12, "unit": "bar"}}, "change_request": "cr.nonexistent"},
            })
        self.assertIn("INV-08.unknown_change_request", str(ctx.exception))

        # Register real CR
        self._commit({
            "type": "entity.created", "subject": "cr.p201",
            "actor": "design-agent", "role": "contributor", "rationale": "Open CR for rerate",
            "evidence": [{"kind": "statement", "ref": "MOC-201"}],
            "payload": {"kind": "change_request", "title": "MOC-201", "data": {"cr_status": "proposed", "targets": ["equipment.v201"]}},
        })
        # Rerate within condition in DIFFERENT unit: 200 psi (~13.79 bar <= 15 bar) -> approval stays active
        self._commit({
            "type": "asset.rerated", "subject": "equipment.v201",
            "actor": "design-agent", "role": "contributor", "rationale": "Rerate to 200 psi",
            "change_request": "cr.p201", "evidence": [],
            "payload": {"design_updates": {"design_pressure": {"value": 200, "unit": "psi"}}, "change_request": "cr.p201"},
        })
        st_ok = core.cached_state()
        self.assertEqual(st_ok["entities"]["approval.env_p1"]["data"]["state"], "active")

        # Rerate BREACHING condition in DIFFERENT unit: 250 psi (~17.24 bar > 15 bar) -> approval flips suspect & blocks freeze!
        self._commit({
            "type": "asset.rerated", "subject": "equipment.v201",
            "actor": "design-agent", "role": "contributor", "rationale": "Rerate to 250 psi",
            "change_request": "cr.p201", "evidence": [],
            "payload": {"design_updates": {"design_pressure": {"value": 250, "unit": "psi"}}, "change_request": "cr.p201"},
        })
        st_bad = core.cached_state()
        self.assertEqual(st_bad["entities"]["approval.env_p1"]["data"]["state"], "suspect")
        alerts = json.loads(run_sot(self.store_dir, "status", "alerts").stdout)
        self.assertTrue(any(a["approval_id"] == "approval.env_p1" for a in alerts["unsettled_approvals"]))
        _as_human()
        with assertRejected(self, "INV-09.unsettled_approvals_block_freeze") as ctx2:
            self._commit({
                "type": "baseline.created", "subject": "baseline.ho_blocked",
                "actor": "alice.owner", "role": "admin", "rationale": "Try handover freeze",
                "evidence": [], "payload": {"freeze_kind": "handover_freeze", "required_parties": ["owner"]},
            })
        self.assertIn("INV-09.unsettled_approvals_block_freeze", str(ctx2.exception))

    def test_decommission_authority_governed_by_project_policy_inv17(self):
        """Defect 6: default requires human, but project policy allowing contributor under CO works."""
        _as_human()
        self._commit({
            "type": "stage.transitioned", "subject": "project.toy_phase3_v3",
            "actor": "alice.owner", "role": "admin", "rationale": "Enter design",
            "evidence": [], "payload": {"to_stage": "design"},
        })
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.d101",
            "actor": "design-agent", "role": "contributor", "rationale": "Add pump",
            "evidence": [], "payload": {"kind": "equipment", "title": "Pump D-101", "data": {"asset_id": "asset.d101", "tag": "D-101"}},
        })
        # Default policy: contributor agent cannot decommission
        with assertRejected(self, "INV-08.human_decommission_required"):
            self._commit({
                "type": "asset.decommissioned", "subject": "equipment.d101",
                "actor": "design-agent", "role": "contributor", "rationale": "Retire",
                "evidence": [], "payload": {"disposition": "removed"},
            })
        # Install project policy explicitly allowing contributor to run asset.decommissioned
        pol_path = os.path.join(self.td.name, "decomm-policy.json")
        Path(pol_path).write_text(json.dumps({
            "mode": "enforce",
            "rules": [
                {"role": "contributor", "effect": "allow", "actions": ["asset.decommissioned"]},
                {"role": "*", "effect": "allow", "actions": ["*"]},
            ],
        }), encoding="utf-8")
        run_sot(
            self.store_dir, "policy", "update", "--policy", f"@{pol_path}",
            "--role", "admin", "--actor", "alice.owner",
            "--rationale", "Delegate decommissioning execution to contributor under project procedure",
            "--evidence", "document:DECOMM-PROC-1",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        # Now contributor agent CAN decommission!
        run_sot(
            self.store_dir, "asset", "decommission", "equipment.d101", "--disposition", "removed",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Removed per DECOMM-PROC-1",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        st = core.cached_state()
        self.assertEqual(st["entities"]["equipment.d101"]["data"]["lifecycle_stage"], "decommissioned")

    def test_phase3_operability_help_schema_baseline_multi_artifact_and_stage_aliases(self):
        """Defect 7: --help, group help, schema --event, baseline freeze options, multi-artifact fix, stage aliases."""
        # 1. Top-level --help and group --help
        top_help = _cli(self.store_dir, "--help")
        self.assertEqual(top_help.returncode, 0)
        for grp in ("stage", "option-set", "asset", "finding", "approval", "change-order", "status"):
            self.assertIn(grp, top_help.stdout)
            gh = _cli(self.store_dir, grp, "--help")
            self.assertEqual(gh.returncode, 0, f"{grp} --help failed: {gh.stderr}")

        # 2. schema --event <type> returns real payload schema for all 12 Phase 3 events
        for ev_t in PHASE3_EVENT_TYPES:
            sc = _cli(self.store_dir, "schema", "--event", ev_t)
            self.assertEqual(sc.returncode, 0, f"schema --event {ev_t} failed: {sc.stderr}")
            doc = json.loads(sc.stdout)
            ps = doc.get("payload_schema") or (doc.get("event_payload_schemas") or {}).get(ev_t) or {}
            self.assertTrue(ps.get("properties"), f"schema --event {ev_t} missing payload properties: {doc}")

        # 3. Stage aliases (feed -> design, construction -> as_built) and stage status phase map
        run_sot(
            self.store_dir, "stage", "transition", "project.toy_phase3_v3", "--to", "feed",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Enter FEED",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        st_out = json.loads(run_sot(self.store_dir, "stage", "status").stdout)
        self.assertEqual(st_out["current_stage"], "design")
        self.assertIn("stage_phase_map", st_out)

        # 4. finding submit-fix accepts multiple --evidence-artifact flags
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.e1",
            "actor": "design-agent", "role": "contributor", "rationale": "Add heat exchanger",
            "evidence": [], "payload": {"kind": "equipment", "title": "E-1", "data": {"asset_id": "asset.e1", "tag": "E-1"}},
        })
        run_sot(
            self.store_dir, "finding", "open", "finding.multi1", "--target", "equipment.e1",
            "--claim", "Gasket leak", "--evidence-artifact", json.dumps({"sha256": sha256_text("open1"), "uri": "file://open1.jpg"}),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Walkdown",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        run_sot(
            self.store_dir, "finding", "submit-fix", "finding.multi1", "--summary", "Replaced gasket & hydrotested",
            "--evidence-artifact", json.dumps({"sha256": sha256_text("fix1"), "uri": "file://gasket.jpg"}),
            "--evidence-artifact", json.dumps({"sha256": sha256_text("fix2"), "uri": "file://hydro.pdf"}),
            "--role", "contributor", "--actor", "carol.contractor", "--rationale", "Fix complete",
            principals_file=self.pfile, token=self.tokens["contractor"],
        )
        st = core.cached_state()
        arts = st["entities"]["finding.multi1"]["data"]["fix_evidence_artifacts"]
        self.assertEqual(len(arts), 2)

    def test_full_e2e_toy_facility_lifecycle_with_strict_validation(self):
        """Full generic E2E lifecycle: concept -> down-select -> design -> as-built -> handover freeze -> CO -> as-operated -> finding -> rerate -> replacement -> decommission + validate --strict clean."""
        st = core.cached_state()
        snaps = self._snapshot_versions(st)

        def check_step(label):
            nonlocal snaps
            st_now = core.cached_state()
            self._assert_versions_complete_and_immutable(snaps, st_now, label=label)
            snaps = self._snapshot_versions(st_now)

        # 1. Concept stage: option set + concept range
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "option_set.cooling",
            "actor": "design-agent", "role": "contributor", "rationale": "Evaluate cooling options",
            "evidence": [{"kind": "statement", "ref": "concept-study-1"}],
            "payload": {
                "kind": "option_set", "title": "Cooling Architecture",
                "data": {"state": "open", "options": [{"id": "air_cooled", "name": "Air Fin"}, {"id": "water_cooled", "name": "Cooling Water"}]},
            },
        })
        self._commit({
            "type": "entity.created", "subject": "equipment.e101",
            "actor": "design-agent", "role": "contributor", "rationale": "Concept exchanger",
            "evidence": [],
            "payload": {
                "kind": "equipment", "title": "Cooler E-101",
                "data": {
                    "asset_id": "asset.e101", "tag": "E-101", "serial_number": "SN-E101-A",
                    "design_pressure": {"governing": "concept", "stages": {"concept": {"value": {"min": 8, "max": 12, "unit": "bar"}}}},
                },
            },
        })
        check_step("1_concept")

        # 2. Down-selection
        run_sot(
            self.store_dir, "option-set", "down-select", "option_set.cooling",
            "--selected", "air_cooled", "--rejected", json.dumps({"water_cooled": "Water scarcity at site"}),
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Gate 1 down-selection",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        check_step("2_down_select")

        # 3. Design stage (FEED): narrow concept range, bind calc, register source Rev A, add requirement & approval
        _as_human()
        self._commit({
            "type": "entity.revised", "subject": "equipment.e101",
            "actor": "alice.owner", "role": "admin", "rationale": "Fix design pressure at 10 bar",
            "evidence": [],
            "payload": {
                "data": {
                    "design_pressure": {
                        "governing": "design",
                        "stages": {
                            "concept": {"value": {"min": 8, "max": 12, "unit": "bar"}},
                            "design": {"value": {"v": 10, "unit": "bar"}},
                        },
                    },
                },
            },
        })
        run_sot(
            self.store_dir, "stage", "transition", "project.toy_phase3_v3", "--to", "feed",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Gate 2 approved",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        src_a = os.path.join(self.td.name, "e2e_revA.md")
        src_b = os.path.join(self.td.name, "e2e_revB.md")
        Path(src_a).write_text("# 1. Basis\nCooler E-101 design pressure shall be 10 bar.\n", encoding="utf-8")
        Path(src_b).write_text("# 1. Basis\nCooler E-101 design pressure shall be 14 bar.\n", encoding="utf-8")
        run_sot(
            self.store_dir, "source", "register", "doc.e2e_basis", "--file", src_a, "--rev", "A",
            "--role", "contributor", "--rationale", "Register Rev A",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        _as_agent()
        self._commit({
            "type": "calc.bound", "subject": "calc.e101_wall", "input_set": "baseline-v1",
            "actor": "design-agent", "role": "contributor", "rationale": "Bind wall thickness calc",
            "evidence": [{"kind": "statement", "ref": "ASME-VIII"}],
            "payload": {
                "input_set": "baseline-v1", "engine": {"name": "wall-calc", "version": "1.0"},
                "inputs": [{"selector": "equipment.e101"}],
            },
        })
        self._commit({
            "type": "entity.created", "subject": "requirement.e101_permit_p",
            "actor": "design-agent", "role": "contributor", "rationale": "Permit pressure ceiling",
            "evidence": [{"kind": "statement", "ref": "Permit-1"}],
            "payload": {
                "kind": "requirement", "title": "Permit Max Pressure 15 bar",
                "data": {
                    "statement": "Cooler E-101 design pressure shall not exceed 15 bar.",
                    "req_level": "L1", "req_status": "draft", "verification_method": "analysis",
                    "target": "equipment.e101",
                    "constraints": [{"field": "design_pressure", "op": "<=", "value": 15, "unit": "bar"}],
                },
            },
        })
        self._commit({
            "type": "entity.created", "subject": "approval.e101_permit",
            "actor": "design-agent", "role": "contributor", "rationale": "Register operating permit",
            "evidence": [{"kind": "statement", "ref": "Permit-Doc-1"}],
            "payload": {
                "kind": "approval", "title": "E-101 Pressure Permit",
                "data": {"bound_entities": ["equipment.e101"], "approval_conditions": ["requirement.e101_permit_p"], "state": "active"},
            },
        })
        check_step("3_design")

        # 4. As-built stage: record as_built value & serial cert
        run_sot(
            self.store_dir, "stage", "transition", "project.toy_phase3_v3", "--to", "construction",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Mechanical completion",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        _as_agent()
        self._commit({
            "type": "entity.revised", "subject": "equipment.e101",
            "actor": "design-agent", "role": "contributor", "rationale": "Record as-built hydrostatic rating",
            "evidence": [],
            "payload": {
                "data": {
                    "design_pressure": {
                        "governing": "design",
                        "stages": {
                            "concept": {"value": {"min": 8, "max": 12, "unit": "bar"}},
                            "design": {"value": {"v": 10, "unit": "bar"}},
                            "as_built": {"value": {"v": 10.5, "unit": "bar"}},
                        },
                    },
                },
            },
        })
        old_cert_hash = sha256_text("e101-sn-a-cert")