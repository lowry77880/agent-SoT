"""Regression tests for White Rose Cycle 4 candidate ingestion gaps (P4-1 through P4-5)."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SOT_PY = str(REPO_ROOT / "sot.py")
PROCESS_PLUGIN = str((REPO_ROOT / "plugins" / "process_pid.py").resolve())


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_sot(root, args, check=True):
    p = subprocess.run(
        [sys.executable, SOT_PY, "--root", str(root), *args],
        capture_output=True, text=True, cwd=str(REPO_ROOT),
    )
    out = p.stdout.strip()
    if check and p.returncode != 0:
        raise AssertionError(f"sot.py {' '.join(args)} failed (rc={p.returncode}):\nSTDOUT: {out}\nSTDERR: {p.stderr}")
    try:
        parsed = json.loads(out) if out else {}
    except json.JSONDecodeError:
        parsed = {"raw": out}
    return p.returncode, parsed, p.stderr.strip()


def init_governed_store(tmp_dir, *, baseline=True, on_write_prov=True, protect_sourced=False, plugin=None):
    store = Path(tmp_dir) / "store"
    run_sot(store, ["init", str(store), "--name", "p4-test", "--role", "admin", "--actor", "lead"])
    mp = store / "manifest.json"
    m = json.loads(mp.read_text(encoding="utf-8"))
    if "transcriber" not in m["roles"]:
        m["roles"].append("transcriber")
    if "reviewer" not in m["roles"]:
        m["roles"].append("reviewer")
    m.setdefault("role_permissions", {"admin": ["discover", "read", "propose", "view", "verify", "promote", "calc"]})["transcriber"] = ["discover", "read", "propose", "view"]
    m["role_permissions"]["reviewer"] = ["discover", "read", "propose", "view", "verify"]
    # Note: transcriber has ONLY "assert" (NO "supersede"!)
    m["authority_policy"] = {
        "mode": "enforce",
        "separation_of_duties": {"change_approval": True, "conflict_resolution": True},
        "rules": [
            {"role": "admin", "actions": ["*"], "kinds": ["*"]},
            {"role": "transcriber", "actions": ["assert"], "kinds": ["*"]},
            {"role": "reviewer", "actions": ["assert", "supersede", "approve_change", "approve"], "kinds": ["*"]},
        ],
    }
    m["entity_kinds"] = ["equipment"]
    if on_write_prov:
        m["require_field_provenance"] = "on_write"
    if protect_sourced:
        m["protect_sourced_fields"] = "require_decision_ref"
    if plugin:
        m["plugins"] = [plugin]
    mp.write_text(json.dumps(m, indent=2), encoding="utf-8")
    run_sot(store, ["upgrade-schemas"])

    # Create a governing entity with sourced provenance
    run_sot(store, [
        "propose", "--type", "entity.created", "--subject", "equipment.fil32003",
        "--kind", "equipment", "--title", "Offshore CO2 Fine Filters",
        "--role", "admin", "--actor", "lead", "--status", "Verified",
        "--rationale", "Seed governing filter design pressure from D-19",
        "--evidence", "document:K05#p30",
        "--data", json.dumps({"design_pressure_barg": 235, "material": "DSS"}),
        "--field-provenance", json.dumps({
            "design_pressure_barg": {"kind": "sourced", "sources": [{"document": "K05", "page": 30}]},
            "material": {"kind": "sourced", "sources": [{"document": "K05", "page": 30}]},
        }),
    ])
    if baseline:
        run_sot(store, [
            "baseline", "create", "bl.feed_freeze",
            "--title", "FEED Freeze", "--role", "admin", "--actor", "lead",
            "--rationale", "Freeze FEED equipment baseline",
            "--change-control", "enforce", "--kinds", "equipment",
        ])
    return store


class TestP4CandidateGaps(unittest.TestCase):
    def test_p4_1_candidate_intake_on_baselined_entity_without_cr_or_supersede(self):
        with tempfile.TemporaryDirectory() as td:
            store = init_governed_store(td, baseline=True, on_write_prov=True, protect_sourced=True)
            # Transcriber (assert-only, NO supersede, NO CR) stages a candidate via propose --posture candidate
            rc, out, err = run_sot(store, [
                "propose", "--type", "entity.revised", "--subject", "equipment.fil32003",
                "--posture", "candidate",
                "--role", "transcriber", "--actor", "agent_transcriber",
                "--rationale", "Stage K31 p.49 200 barg candidate",
                "--evidence", "document:K31#p49",
                "--data", json.dumps({"design_pressure_barg": 200}),
                "--field-provenance", json.dumps({
                    "design_pressure_barg": {"basis": "cited", "sources": [{"document": "K31", "page": 49}]},
                }),
            ])
            self.assertEqual(rc, 0, err)
            self.assertTrue(out.get("appended"))

            # Verify governing value, status, and governing field_provenance are completely untouched
            _, ent_out, _ = run_sot(store, ["read", "equipment.fil32003", "--role", "admin", "--purpose", "check", "--json"])
            ent = ent_out.get("result") or ent_out.get("record") or ent_out
            self.assertEqual(ent["status"], "Verified")
            dp = ent["data"]["design_pressure_barg"]
            self.assertEqual(dp["governing_value"], 235)
            self.assertEqual(len(dp["candidates"]), 1)
            self.assertEqual(dp["candidates"][0]["value"], 200)
            self.assertEqual(ent["field_provenance"]["design_pressure_barg"]["sources"][0]["document"], "K05")

            # Store still validates cleanly
            rc_v, vout, _ = run_sot(store, ["validate", "--json"], check=False)
            self.assertEqual(rc_v, 0, json.dumps(vout))

    def test_p4_1_candidate_cannot_smuggle_governing_changes(self):
        with tempfile.TemporaryDirectory() as td:
            store = init_governed_store(td, baseline=True, on_write_prov=True)
            cand_obj = {
                "posture": "candidate",
                "value": 200,
                "author": {"role": "transcriber", "actor": "agent_transcriber"},
                "provenance": {"basis": "cited", "sources": [{"document": "K31", "page": 49}]},
            }

            # 1. Smuggling altered governing_value inside field_with_candidates -> BLOCKED
            rc1, _, err1 = run_sot(store, [
                "propose", "--type", "entity.revised", "--subject", "equipment.fil32003",
                "--role", "transcriber", "--actor", "agent_transcriber",
                "--rationale", "Smuggle governing_value change",
                "--payload", json.dumps({"data": {"design_pressure_barg": {"governing_value": 200, "candidates": [cand_obj]}}}),
            ], check=False)
            assert_rejected_result(self, err1, "RULE.role_not_authorized", returncode=rc1)

            # 2. Smuggling a bare governing field change alongside a candidate field -> BLOCKED
            rc2, _, err2 = run_sot(store, [
                "propose", "--type", "entity.revised", "--subject", "equipment.fil32003",
                "--role", "transcriber", "--actor", "agent_transcriber",
                "--rationale", "Smuggle material change alongside candidate",
                "--payload", json.dumps({
                    "data": {"design_pressure_barg": cand_obj, "material": "CS"},
                    "field_provenance": {"material": {"basis": "cited", "sources": [{"document": "K31"}]}},
                }),
            ], check=False)
            assert_rejected_result(self, err2, "RULE.role_not_authorized", returncode=rc2)

            # 3. Smuggling title metadata change alongside a candidate -> BLOCKED
            rc3, _, err3 = run_sot(store, [
                "propose", "--type", "entity.revised", "--subject", "equipment.fil32003",
                "--role", "transcriber", "--actor", "agent_transcriber",
                "--rationale", "Smuggle title change",
                "--payload", json.dumps({"title": "Hacked Title", "data": {"design_pressure_barg": cand_obj}}),
            ], check=False)
            assert_rejected_result(self, err3, "RULE.role_not_authorized", returncode=rc3)

            # 4. Smuggling top-level field_provenance overwrite on an existing governing field -> BLOCKED
            rc4, _, err4 = run_sot(store, [
                "propose", "--type", "entity.revised", "--subject", "equipment.fil32003",
                "--role", "transcriber", "--actor", "agent_transcriber",
                "--rationale", "Smuggle governing provenance overwrite",
                "--payload", json.dumps({
                    "data": {"design_pressure_barg": cand_obj},
                    "field_provenance": {"design_pressure_barg": {"basis": "assumed", "rationale": "overwritten"}},
                }),
            ], check=False)
            assert_rejected_result(self, err4, "RULE.role_not_authorized", returncode=rc4)

            # 5. Smuggling status downgrade/upgrade alongside a candidate -> BLOCKED
            rc5, _, err5 = run_sot(store, [
                "propose", "--type", "entity.revised", "--subject", "equipment.fil32003",
                "--role", "transcriber", "--actor", "agent_transcriber",
                "--status", "Preliminary",
                "--rationale", "Smuggle status downgrade",
                "--payload", json.dumps({"data": {"design_pressure_barg": cand_obj}}),
            ], check=False)
            assert_rejected_result(self, err5, "RULE.role_not_authorized", returncode=rc5)

            # Confirm governing value is still 235 after all smuggling attempts
            _, ent_out, _ = run_sot(store, ["read", "equipment.fil32003", "--role", "admin", "--purpose", "check", "--json"])
            ent = ent_out.get("result") or ent_out.get("record") or ent_out
            self.assertEqual(ent["data"]["design_pressure_barg"], 235)
            self.assertEqual(ent["data"]["material"], "DSS")

    def test_p4_1_and_p4_3_confirm_candidate_requires_sod_and_cr_and_accepts_basis_only(self):
        with tempfile.TemporaryDirectory() as td:
            store = init_governed_store(td, baseline=True, on_write_prov=True)
            # Stage a candidate with canonical v2 basis-only provenance (NO legacy "kind"!)
            run_sot(store, [
                "stage-write", "equipment.fil32003", "design_pressure_barg",
                "--posture", "candidate",
                "--value", "200",
                "--provenance", json.dumps({"basis": "cited", "sources": [{"document": "K31", "page": 49}]}),
                "--role", "transcriber", "--actor", "agent_transcriber",
                "--rationale", "Stage candidate with basis-only provenance",
                "--tx-id", "tx-cand-001",
            ])

            # Self-confirm blocked by SoD
            rc_sod, _, _ = run_sot(store, [
                "confirm-candidate", "equipment.fil32003", "design_pressure_barg",
                "--role", "transcriber", "--actor", "agent_transcriber",
                "--rationale", "Self confirm",
            ], check=False)
            self.assertNotEqual(rc_sod, 0)

            # Reviewer confirm WITHOUT CR blocked by change control
            rc_nocr, _, _ = run_sot(store, [
                "confirm-candidate", "equipment.fil32003", "design_pressure_barg",
                "--role", "reviewer", "--actor", "agent_reviewer",
                "--rationale", "Confirm without CR",
            ], check=False)
            self.assertNotEqual(rc_nocr, 0)

            # Create and approve CR (different approver for SoD)
            run_sot(store, [
                "cr", "create", "cr.fil_p", "--title", "Adopt 200 barg",
                "--targets", "equipment.fil32003", "--fields", "design_pressure_barg",
                "--role", "admin", "--actor", "lead", "--rationale", "CR for filter pressure",
            ])
            run_sot(store, [
                "cr", "transition", "cr.fil_p", "--to", "approved",
                "--role", "reviewer", "--actor", "agent_reviewer",
                "--rationale", "Approved CR",
            ])

            # Reviewer confirm WITH approved CR succeeds even with basis-only provenance (P4-3!)
            rc_ok, out_ok, err_ok = run_sot(store, [
                "confirm-candidate", "equipment.fil32003", "design_pressure_barg",
                "--change-request", "cr.fil_p",
                "--role", "reviewer", "--actor", "agent_reviewer",
                "--rationale", "Confirm with approved CR",
            ])
            self.assertEqual(rc_ok, 0, err_ok)
            self.assertTrue(out_ok.get("appended"))
            _, ent_out, _ = run_sot(store, ["read", "equipment.fil32003", "--role", "admin", "--purpose", "check", "--json"])
            ent = ent_out.get("result") or ent_out.get("record") or ent_out
            self.assertEqual(ent["data"]["design_pressure_barg"], 200)

            rc_v, vout, _ = run_sot(store, ["validate", "--json"], check=False)
            self.assertEqual(rc_v, 0, json.dumps(vout))

    def test_p4_2_upgrade_schemas_preserves_plugin_renderers(self):
        with tempfile.TemporaryDirectory() as td:
            store = init_governed_store(td, baseline=False, plugin=PROCESS_PLUGIN)
            vs = json.loads((store / "schemas" / "view-spec.schema.json").read_text(encoding="utf-8"))
            self.assertIn("process_review_queue", vs["properties"]["renderer"]["enum"])
            # validate passes immediately after upgrade-schemas without manual view-spec.schema.json patching
            rc_v, vout, _ = run_sot(store, ["validate", "--json"], check=False)
            self.assertEqual(rc_v, 0, json.dumps(vout))

    def test_p4_4_stage_write_tx_id_and_stage_ergonomics_and_on_write_embedded_prov(self):
        with tempfile.TemporaryDirectory() as td:
            store = init_governed_store(td, baseline=False, on_write_prov=True)
            # Governing stage-write without --stage gives a clear error
            rc_ns, _, err_ns = run_sot(store, [
                "stage-write", "equipment.fil32003", "design_pressure_barg",
                "--value", "240",
                "--role", "admin", "--actor", "lead", "--rationale", "Missing stage",
            ], check=False)
            self.assertNotEqual(rc_ns, 0)
            self.assertIn("--stage is required", err_ns + "")

            # Candidate stage-write WITHOUT --stage + WITH --tx-id succeeds and replays idempotently
            args = [
                "stage-write", "equipment.fil32003", "design_pressure_barg",
                "--posture", "candidate",
                "--value", "205",
                "--provenance", json.dumps({"basis": "cited", "sources": [{"document": "K31"}]}),
                "--role", "transcriber", "--actor", "agent_transcriber",
                "--rationale", "Candidate via stage-write without --stage",
                "--tx-id", "tx-sw-1",
            ]
            rc1, out1, _ = run_sot(store, args)
            self.assertEqual(rc1, 0)
            self.assertTrue(out1.get("appended"))
            rc2, out2, _ = run_sot(store, args)
            self.assertEqual(rc2, 0)
            self.assertFalse(out2.get("appended"))
            self.assertTrue(out2.get("idempotent_replay"))

            # Candidate missing embedded provenance is STILL rejected under require_field_provenance: on_write
            rc_noprov, _, _ = run_sot(store, [
                "stage-write", "equipment.fil32003", "design_pressure_barg",
                "--posture", "candidate",
                "--value", "210",
                "--role", "transcriber", "--actor", "agent_transcriber",
                "--rationale", "No provenance",
            ], check=False)
            self.assertNotEqual(rc_noprov, 0, "candidate without provenance must still fail on_write")

            # propose --type entity.created --posture candidate accepts embedded provenance without top-level field_provenance
            rc_c, out_c, err_c = run_sot(store, [
                "propose", "--type", "entity.created", "--subject", "equipment.new_cand",
                "--kind", "equipment", "--title", "Candidate Equipment",
                "--posture", "candidate",
                "--role", "transcriber", "--actor", "agent_transcriber",
                "--rationale", "Create candidate entity",
                "--data", json.dumps({"tag": "03-VE35002"}),
                "--field-provenance", json.dumps({"tag": {"basis": "cited", "sources": [{"document": "K31"}]}}),
            ])
            self.assertEqual(rc_c, 0, err_c)
            self.assertTrue(out_c.get("appended"))
            rc_v, vout, _ = run_sot(store, ["validate", "--json"], check=False)
            self.assertEqual(rc_v, 0, json.dumps(vout))

    def test_p4_5_dotted_plugin_entity_kinds(self):
        with tempfile.TemporaryDirectory() as td:
            plug = Path(td) / "dotted_plugin.py"
            plug.write_text('ENTITY_KINDS = ["process.equipment", "process.line"]\n', encoding="utf-8")
            store = init_governed_store(td, baseline=False, on_write_prov=False, plugin=str(plug))
            rc, out, err = run_sot(store, [
                "propose", "--type", "entity.created", "--subject", "process.equipment.v101",
                "--kind", "process.equipment", "--title", "Vessel V-101",
                "--role", "admin", "--actor", "lead", "--rationale", "Dotted kind test",
                "--data", json.dumps({"tag": "V-101"}),
            ])
            self.assertEqual(rc, 0, err)
            self.assertTrue(out.get("appended"))
            rc_v, vout, _ = run_sot(store, ["validate", "--json"], check=False)
            self.assertEqual(rc_v, 0, json.dumps(vout))


if __name__ == "__main__":
    unittest.main()
