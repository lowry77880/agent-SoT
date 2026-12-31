"""v1.8.1 hotfix regression tests (White Rose Cycle 3: F-20..F-23, F-27..F-29)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOT = os.path.join(REPO, "sot.py")


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_sot(root, *args, check=True):
    cmd = [sys.executable, SOT, "--root", root, *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if check and res.returncode != 0:
        raise AssertionError(
            f"command failed ({res.returncode}): {' '.join(cmd)}\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )
    return res


def _init_gov_store(td):
    root = os.path.join(td, "store")
    run_sot(root, "init", root, "--name", "test-v181", "--title", "v1.8.1 Test", "--domain", "engineering")
    mp = os.path.join(root, "manifest.json")
    with open(mp, encoding="utf-8") as f:
        m = json.load(f)
    m["roles"] = ["admin", "designer", "lead_eng"]
    m["role_permissions"] = {r: ["discover", "read", "propose", "bind-calc", "view", "verify", "promote"] for r in m["roles"]}
    m["authority_policy"] = {
        "mode": "enforce",
        "separation_of_duties": True,
        "rules": [
            {"role": "*", "actions": ["*"], "kinds": ["*"], "subjects": ["*"], "fields": ["*"]},
        ],
    }
    with open(mp, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2)
    return root


class TestV181Hotfix(unittest.TestCase):
    def test_f20_discover_schema_context_pack_governance(self):
        with tempfile.TemporaryDirectory() as td:
            root = _init_gov_store(td)
            run_sot(
                root, "propose", "--type", "entity.created", "--subject", "station.drax",
                "--kind", "system", "--title", "Drax", "--role", "designer", "--actor", "des.1",
                "--data", json.dumps({"maop_barg": 150}),
                "--rationale", "Seed station", "--evidence", "document:K01",
            )
            run_sot(
                root, "propose", "--type", "entity.created", "--subject", "assembly.misc",
                "--kind", "assembly", "--title", "Misc Note", "--role", "designer", "--actor", "des.1",
                "--data", json.dumps({"body": "ok"}),
                "--rationale", "Seed note", "--evidence", "statement:test",
            )
            run_sot(
                root, "baseline", "create", "baseline.feed_onshore", "--role", "lead_eng", "--actor", "lead.1",
                "--discipline", "onshore", "--change-control", "enforce", "--kinds", "system",
                "--rationale", "Freeze onshore stations",
            )

            disc = json.loads(run_sot(root, "discover", "--json").stdout)
            gov = disc["governance"]
            self.assertEqual(gov["authority_policy"], "enforce")
            self.assertEqual(gov["change_control"], "enforce")
            self.assertEqual(gov["require_field_provenance"], "off")
            self.assertTrue(gov.get("separation_of_duties"))
            self.assertEqual(len(gov["active_baselines"]), 1)
            self.assertEqual(gov["active_baselines"][0]["id"], "baseline.feed_onshore")
            self.assertEqual(gov["active_baselines"][0]["discipline"], "onshore")

            disc_txt = run_sot(root, "discover").stdout
            self.assertIn("governance: authority=enforce | change_control=enforce (baselines: baseline.feed_onshore)", disc_txt)

            sch = json.loads(run_sot(root, "schema").stdout)
            self.assertEqual(sch["store_capabilities"]["governance"]["change_control"], "enforce")

            cp_ctrl = json.loads(run_sot(root, "context-pack", "station.drax").stdout)
            self.assertTrue(cp_ctrl["subject_record"]["under_change_control"])
            self.assertEqual(cp_ctrl["subject_record"]["baselines"], ["baseline.feed_onshore"])

            cp_free = json.loads(run_sot(root, "context-pack", "assembly.misc").stdout)
            self.assertFalse(cp_free["subject_record"]["under_change_control"])
            self.assertNotIn("baselines", cp_free["subject_record"])

    def test_f21_f22_rejected_partial_cr_and_validate_strict(self):
        with tempfile.TemporaryDirectory() as td:
            root = _init_gov_store(td)
            run_sot(
                root, "propose", "--type", "entity.created", "--subject", "station.barm",
                "--kind", "system", "--title", "Barmston", "--role", "designer", "--actor", "des.1",
                "--data", json.dumps({"ambient_min_c": -5}),
                "--rationale", "Seed", "--evidence", "document:K01",
            )
            run_sot(
                root, "baseline", "create", "baseline.feed", "--role", "lead_eng", "--actor", "lead.1",
                "--change-control", "enforce", "--kinds", "system", "--rationale", "Freeze",
            )
            run_sot(
                root, "cr", "create", "cr.barm_01", "--targets", "station.barm", "--fields", "ambient_min_c",
                "--role", "designer", "--actor", "des.1", "--rationale", "Lower min temp",
            )
            run_sot(
                root, "cr", "transition", "cr.barm_01", "--to", "approved",
                "--role", "lead_eng", "--actor", "lead.1", "--rationale", "Approve",
            )
            run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "station.barm",
                "--role", "designer", "--actor", "des.1", "--change-request", "cr.barm_01",
                "--data", json.dumps({"ambient_min_c": -10}),
                "--rationale", "Apply partial CR", "--evidence", "change_request:cr.barm_01",
            )

            # F-22: rejecting a CR with linked events emits warning on stderr and in JSON
            rej = run_sot(
                root, "cr", "transition", "cr.barm_01", "--to", "rejected",
                "--role", "lead_eng", "--actor", "lead.1", "--rationale", "Reject after partial write",
            )
            rej_out = json.loads(rej.stdout)
            self.assertIn("warnings", rej_out)
            self.assertTrue(len(rej_out["linked_events"]) >= 1)
            self.assertIn("WARN:", rej.stderr)

            # F-21: validate --strict fails due to open cr_partial_implementation_rejected
            val = run_sot(root, "validate", "--strict", "--json", check=False)
            self.assertEqual(val.returncode, 1)
            vdata = json.loads(val.stdout)
            self.assertFalse(vdata["ok"])
            self.assertTrue(any("cr_partial_implementation_rejected" in w for w in vdata["warnings"]))

    def test_f23_on_write_provenance_strict_legacy_and_cutoff(self):
        with tempfile.TemporaryDirectory() as td:
            root = os.path.join(td, "store")
            run_sot(root, "init", root, "--name", "test-f23", "--title", "F23", "--domain", "engineering")
            run_sot(
                root, "propose", "--type", "entity.created", "--subject", "station.legacy",
                "--kind", "system", "--title", "Legacy", "--role", "admin",
                "--data", json.dumps({"maop_barg": 120}),
                "--rationale", "Legacy seed", "--evidence", "document:K01",
            )
            mp = os.path.join(root, "manifest.json")
            with open(mp, encoding="utf-8") as f:
                m = json.load(f)
            m["require_field_provenance"] = "on_write"
            with open(mp, "w", encoding="utf-8") as f:
                json.dump(m, f, indent=2)

            # Untouched legacy entity must NOT fail validate --strict in on_write mode
            val = run_sot(root, "validate", "--strict", "--json")
            vdata = json.loads(val.stdout)
            self.assertTrue(vdata["ok"], vdata)
            self.assertEqual(vdata["blocking_warnings_count"], 0)
            self.assertTrue(any("maop_barg" in x for x in vdata["info"]))

            # Text output shows INFO, not WARN
            val_txt = run_sot(root, "validate", "--strict").stdout
            self.assertIn("INFO ", val_txt)
            self.assertNotIn("WARN ", val_txt)

            # New unflagged write is STILL rejected at propose time
            bad = run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "station.legacy",
                "--role", "admin", "--data", json.dumps({"temp_c": 25}),
                "--rationale", "Missing prov", "--evidence", "statement:test", check=False,
            )
            assert_rejected_result(self, bad, "RULE.missing_field_provenance_entry_new_changed_field_require_field_provenance")

    def test_f27_f29_error_hints(self):
        with tempfile.TemporaryDirectory() as td:
            root = os.path.join(td, "store")
            run_sot(root, "init", root, "--name", "test-hints", "--title", "Hints", "--domain", "engineering")

            # F-27: field_provenance kind='calculated' suggests kind='derived', origin='calculated'
            bad_fp = run_sot(
                root, "propose", "--type", "entity.created", "--subject", "pipe.p1",
                "--kind", "assembly", "--title", "Pipe 1", "--role", "admin",
                "--data", json.dumps({"id_mm": 280}),
                "--field-provenance", json.dumps({"id_mm": {"kind": "calculated"}}),
                "--rationale", "Test wrong kind", "--evidence", "statement:test", check=False,
            )
            assert_rejected_result(self, bad_fp, "RULE.schemas_event_schema_json")
            self.assertIn("derived", bad_fp.stderr)
            self.assertIn("origin", bad_fp.stderr)

            # F-29: schema enum drift error includes upgrade-schemas hint
            vs_path = os.path.join(root, "schemas", "view-spec.schema.json")
            with open(vs_path, encoding="utf-8") as f:
                vs = json.load(f)
            vs["properties"]["renderer"]["enum"] = ["summary"]
            with open(vs_path, "w", encoding="utf-8") as f:
                json.dump(vs, f, indent=2)
            v_drift = run_sot(root, "validate", "--json", check=False)
            self.assertEqual(v_drift.returncode, 1)  # diagnostic findings
            vd = json.loads(v_drift.stdout)
            self.assertTrue(any("upgrade-schemas" in e for e in vd["errors"]), vd["errors"])

    def test_f28_cr_implemented_clears_overlap_and_propose_hint(self):
        with tempfile.TemporaryDirectory() as td:
            root = _init_gov_store(td)
            run_sot(
                root, "propose", "--type", "entity.created", "--subject", "pipe.main",
                "--kind", "assembly", "--title", "Main Pipe", "--role", "designer", "--actor", "des.1",
                "--data", json.dumps({"id_mm": 550}),
                "--rationale", "Seed", "--evidence", "document:K29",
            )
            run_sot(
                root, "baseline", "create", "baseline.feed", "--role", "lead_eng", "--actor", "lead.1",
                "--change-control", "enforce", "--kinds", "assembly", "--rationale", "Freeze",
            )
            run_sot(
                root, "cr", "create", "cr.pipe_1", "--targets", "pipe.main", "--fields", "id_mm",
                "--role", "designer", "--actor", "des.1", "--rationale", "First change",
            )
            run_sot(
                root, "cr", "transition", "cr.pipe_1", "--to", "approved",
                "--role", "lead_eng", "--actor", "lead.1", "--rationale", "Approve",
            )
            prop = json.loads(run_sot(
                root, "propose", "--type", "entity.revised", "--subject", "pipe.main",
                "--role", "designer", "--actor", "des.1", "--change-request", "cr.pipe_1",
                "--data", json.dumps({"id_mm": 552}),
                "--rationale", "Implement CR 1", "--evidence", "change_request:cr.pipe_1",
            ).stdout)
            self.assertIn("cr_hint", prop)
            self.assertIn("cr transition cr.pipe_1 --to implemented", prop["cr_hint"])

            # Create second CR while first is still 'approved' -> overlap warning with hint
            run_sot(
                root, "cr", "create", "cr.pipe_2", "--targets", "pipe.main", "--fields", "id_mm",
                "--role", "designer", "--actor", "des.2", "--rationale", "Corrective change",
            )
            v_ov = json.loads(run_sot(root, "validate", "--strict", "--json", check=False).stdout)
            self.assertFalse(v_ov["ok"])
            self.assertTrue(any("overlapping_change_request" in w and "cr transition cr.pipe_1" in w for w in v_ov["warnings"]), v_ov["warnings"])

            # Transition cr.pipe_1 to 'implemented' -> clears false-positive overlap warning
            run_sot(
                root, "cr", "transition", "cr.pipe_1", "--to", "implemented",
                "--role", "designer", "--actor", "des.1", "--rationale", "Mark implemented",
            )
            v_ok = run_sot(root, "validate", "--strict", "--json")
            self.assertTrue(json.loads(v_ok.stdout)["ok"])


if __name__ == "__main__":
    unittest.main()
