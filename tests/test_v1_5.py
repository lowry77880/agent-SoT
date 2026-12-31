"""v1.5.0 regression tests — White Rose CCS Cycle 2 friction items F-10 through F-19."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOT = os.path.join(ROOT, "sot.py")


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_sot(*args, cwd=ROOT):
    return subprocess.run(
        [sys.executable, SOT, *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def _init_store(td, extra_manifest=None):
    dst = os.path.join(td, "st")
    p = run_sot("init", dst, "--name", "c2-test", "--domain", "ccs", "--json")
    assert p.returncode == 0, p.stderr
    mp = os.path.join(dst, "manifest.json")
    with open(mp, encoding="utf-8") as f:
        m = json.load(f)
    m["roles"] = ["admin", "process_capture", "pipeline_transport", "offshore_storage", "hse_controls", "reviewer"]
    m["role_permissions"] = {
        "admin": ["discover", "read", "propose", "bind-calc", "view", "verify", "promote", "lease"],
        "process_capture": ["discover", "read", "propose", "view", "lease"],
        "pipeline_transport": ["discover", "read", "propose", "view", "lease"],
        "offshore_storage": ["discover", "read", "propose", "view", "lease"],
        "hse_controls": ["discover", "read", "propose", "view", "lease"],
        "reviewer": ["discover", "read", "view"],
    }
    m["entity_kinds"] = ["project", "station", "pipeline_section", "equipment", "stream", "requirement", "decision", "conflict", "issue"]
    if extra_manifest:
        m.update(extra_manifest)
    with open(mp, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2)
    return dst


class TestV15Release(unittest.TestCase):
    # F-10 (P1): Canonical field_provenance schema & normalization with warnings
    def test_f10_canonical_field_provenance_schema_and_normalization(self):
        # Schema exposes canonical sources[] and competing[] shapes
        sch_op = json.loads(run_sot("schema", "--op", "propose", "--json").stdout)
        fp_props = sch_op["tool"]["inputSchema"]["properties"]["field_provenance"]["additionalProperties"]["properties"]
        self.assertIn("sources", fp_props)
        self.assertIn("competing", fp_props)
        sch_ev = json.loads(run_sot("schema", "--event", "entity.revised", "--json").stdout)
        self.assertIn("field_provenance", sch_ev["payload_schema"]["properties"])

        with tempfile.TemporaryDirectory() as td:
            dst = _init_store(td)
            # Legacy string forms in sources[] and competing[] are normalized + emit provenance_warnings
            p = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "pipeline_section.s1",
                "--kind", "pipeline_section", "--title", "S1", "--role", "pipeline_transport",
                "--data", json.dumps({"length_km": 68, "maop_barg": 152}),
                "--field-provenance", json.dumps({
                    "length_km": {"kind": "conflicted", "sources": ["K05 p.9"], "competing": ["60 km (K02)"]},
                    "maop_barg": {"kind": "sourced", "sources": [{"document": "K24", "page": 12, "table": "T3"}]},
                }),
                "--rationale", "Test legacy normalization", "--evidence", "document:K05", "--json",
            )
            self.assertEqual(p.returncode, 0, p.stderr)
            out = json.loads(p.stdout)
            self.assertTrue(len(out.get("provenance_warnings") or []) >= 2)
            # Read back normalized canonical shapes
            rd = json.loads(run_sot("--root", dst, "read", "pipeline_section.s1", "--role", "reviewer", "--purpose", "audit", "--json").stdout)
            fp = rd["result"]["field_provenance"]
            self.assertEqual(fp["length_km"]["sources"][0], {"document": "K05 p.9"})
            self.assertEqual(fp["length_km"]["competing"][0], {"value": "60 km (K02)", "source": "unspecified"})
            self.assertEqual(fp["maop_barg"]["sources"][0]["document"], "K24")

    # F-11 (P1): Compact attributed delta by default + --full-provenance
    def test_f11_compact_attributed_delta_and_full_provenance(self):
        with tempfile.TemporaryDirectory() as td:
            dst = _init_store(td)
            base = json.loads(run_sot("--root", dst, "discover", "--json").stdout)["head_event"]
            self.assertEqual(run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "stream.s01",
                "--kind", "stream", "--title", "S01", "--role", "process_capture", "--actor", "pc.agent",
                "--data", json.dumps({"pressure_barg": 152, "temp_c": 35}),
                "--field-provenance", json.dumps({
                    "pressure_barg": {"kind": "sourced", "sources": [{"document": "K24", "page": 5}]},
                    "temp_c": {"kind": "assumed", "rationale": "Ambient cooler outlet"},
                }),
                "--rationale", "Seed S01", "--evidence", "document:K24",
            ).returncode, 0)
            mid = json.loads(run_sot("--root", dst, "discover", "--json").stdout)["head_event"]
            self.assertEqual(run_sot(
                "--root", dst, "propose", "--type", "entity.revised", "--subject", "stream.s01",
                "--role", "process_capture", "--actor", "pc.agent",
                "--data", json.dumps({"temp_c": 40}),
                "--rationale", "Update cooler outlet temp", "--evidence", "calculation:cooler",
            ).returncode, 0)

            d_compact = json.loads(run_sot("--root", dst, "delta", "--since", mid, "--json").stdout)
            ce = d_compact["changed_entities"][0]
            self.assertEqual(ce["role"], "process_capture")
            self.assertEqual(ce["actor"], "pc.agent")
            self.assertEqual(ce["rationale"], "Update cooler outlet temp")
            self.assertTrue(ce["last_event_id"].startswith("evt-"))
            self.assertEqual(ce["changed_fields"]["temp_c"], {"old": 35, "new": 40})
            self.assertEqual(ce["provenance_kinds"]["temp_c"], "assumed")
            self.assertNotIn("field_provenance", ce)

            d_full = json.loads(run_sot("--root", dst, "delta", "--since", base, "--full-provenance", "--json").stdout)
            ce_full = d_full["changed_entities"][0]
            self.assertIn("field_provenance", ce_full)
            self.assertEqual(ce_full["field_provenance"]["pressure_barg"]["sources"][0]["document"], "K24")

    # F-15 (P1): require_field_provenance modes (on_write vs strict) + exempt keys/kinds
    def test_f15_require_field_provenance_on_write_and_exemptions(self):
        with tempfile.TemporaryDirectory() as td:
            dst = _init_store(td)
            # Seed legacy entity WITHOUT field_provenance before enabling guard
            self.assertEqual(run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "station.legacy",
                "--kind", "station", "--title", "Legacy", "--role", "admin",
                "--data", json.dumps({"from_station": "Drax", "legacy_bar": 100, "custom_tag": "A"}),
                "--rationale", "Legacy seed", "--evidence", "document:K01",
            ).returncode, 0)

            # Enable on_write mode + custom exempt key
            mp = os.path.join(dst, "manifest.json")
            with open(mp, encoding="utf-8") as f:
                m = json.load(f)
            m["require_field_provenance"] = "on_write"
            m["provenance_exempt_keys"] = ["custom_tag"]
            m["protect_sourced_fields"] = "require_decision_ref"
            with open(mp, "w", encoding="utf-8") as f:
                json.dump(m, f, indent=2)

            # validate passes with 0 errors and legacy gap as warning only (and exempt keys skipped!)
            v = json.loads(run_sot("--root", dst, "validate", "--json").stdout)
            self.assertTrue(v["ok"], v)
            self.assertEqual(v["errors"], [])
            self.assertTrue(any("legacy_bar" in w for w in v["warnings"]))
            self.assertFalse(any("from_station" in w or "custom_tag" in w for w in v["warnings"]))

            # New unflagged write is REJECTED in on_write mode
            p_bad = run_sot(
                "--root", dst, "propose", "--type", "entity.revised", "--subject", "station.legacy",
                "--role", "process_capture", "--data", json.dumps({"new_temp_c": 22}),
                "--rationale", "Unflagged", "--evidence", "statement:test",
            )
            assert_rejected_result(self, p_bad, "RULE.missing_field_provenance_entry_new_changed_field_require_field_provenance", expected_exit=2)

            # Writing an exempt key without field_provenance SUCCEEDS
            p_ex = run_sot(
                "--root", dst, "propose", "--type", "entity.revised", "--subject", "station.legacy",
                "--role", "process_capture", "--data", json.dumps({"custom_tag": "B"}),
                "--rationale", "Exempt key", "--evidence", "statement:test",
            )
            self.assertEqual(p_ex.returncode, 0, p_ex.stderr)

    # F-13 & F-14 (P1): view assumptions (@head & field provenance) + context-pack no silent drops
    def test_f13_f14_view_assumptions_and_context_pack_keys(self):
        with tempfile.TemporaryDirectory() as td:
            dst = _init_store(td)
            # 15 scalar keys (> old 12-key cap!)
            data15 = {f"param_{i:02d}": i * 10 for i in range(15)}
            fp15 = {
                "param_00": {"kind": "assumed", "rationale": "Estimated from vendor curve"},
                "param_01": {"kind": "conflicted", "competing": [{"value": 10, "source": "K02"}, {"value": 15, "source": "K05"}]},
            }
            self.assertEqual(run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "stream.s15",
                "--kind", "stream", "--title", "15-param stream", "--role", "process_capture",
                "--status", "Calculated",
                "--data", json.dumps(data15),
                "--field-provenance", json.dumps(fp15),
                "--rationale", "Seed 15 keys", "--evidence", "document:K24",
            ).returncode, 0)

            # F-13: view assumptions works without -s (defaults to default_input_set) AND with -s @head
            va_def = run_sot("--root", dst, "view", "assumptions", "--role", "hse_controls")
            self.assertEqual(va_def.returncode, 0, va_def.stderr)
            va_head = run_sot("--root", dst, "view", "assumptions", "-s", "@head", "--role", "hse_controls")
            self.assertEqual(va_head.returncode, 0, va_head.stderr)
            self.assertIn("stream.s15.param_00", va_head.stdout)
            self.assertIn("stream.s15.param_01", va_head.stdout)
            va_json = json.loads(run_sot("--root", dst, "view", "assumptions", "-s", "@head", "--format", "json", "--role", "hse_controls").stdout)
            self.assertEqual(len(va_json["field_assumptions"]), 1)
            self.assertEqual(len(va_json["field_conflicts"]), 1)

            # F-14: context-pack at budget 2000 keeps all 15 scalar keys without silent drop
            cp = json.loads(run_sot("--root", dst, "context-pack", "stream.s15", "--budget", "2000", "--json").stdout)
            self.assertEqual(len(cp["subject_record"]["data"]), 15)
            self.assertEqual(cp.get("truncated_fields", []), [])

    # F-12 (P1): --unset & null-tombstone deletion cleans orphaned field_provenance
    def test_f12_unset_and_orphaned_provenance_cleanup(self):
        with tempfile.TemporaryDirectory() as td:
            dst = _init_store(td)
            self.assertEqual(run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "equipment.e1",
                "--kind", "equipment", "--title", "E1", "--role", "pipeline_transport",
                "--data", json.dumps({"keep_bar": 100, "old_key": 1, "_provenance": {"old": "blob"}}),
                "--field-provenance", json.dumps({
                    "keep_bar": {"kind": "sourced", "sources": [{"document": "K24"}]},
                    "old_key": {"kind": "assumed", "rationale": "temp"},
                }),
                "--rationale", "Seed", "--evidence", "document:K24",
            ).returncode, 0)

            p_unset = run_sot(
                "--root", dst, "propose", "--type", "entity.revised", "--subject", "equipment.e1",
                "--role", "pipeline_transport", "--unset", "old_key,_provenance",
                "--rationale", "Clean up legacy keys", "--evidence", "statement:cleanup", "--json",
            )
            self.assertEqual(p_unset.returncode, 0, p_unset.stderr)
            rd = json.loads(run_sot("--root", dst, "read", "equipment.e1", "--role", "reviewer", "--purpose", "check", "--json").stdout)["result"]
            self.assertNotIn("old_key", rd["data"])
            self.assertNotIn("_provenance", rd["data"])
            self.assertNotIn("old_key", rd.get("field_provenance", {}))
            self.assertIn("keep_bar", rd["field_provenance"])

    # F-16..F-19 (P2): --role on validate/schema, issues & leases commands, issue evidence kind, provenance-only revise, upgrade-schemas
    def test_f16_to_f19_cli_polish_and_upgrade_schemas(self):
        with tempfile.TemporaryDirectory() as td:
            dst = _init_store(td)
            # F-16: --role on validate and schema
            self.assertEqual(run_sot("--root", dst, "validate", "--strict", "--role", "reviewer", "--json").returncode, 0)
            self.assertEqual(run_sot("--root", dst, "schema", "--role", "reviewer", "--json").returncode, 0)

            # Create entity + raise issue + cite issue as evidence (F-18)
            self.assertEqual(run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "equipment.pump1",
                "--kind", "equipment", "--title", "Pump 1", "--role", "pipeline_transport",
                "--data", json.dumps({"power_kw": 500}), "--rationale", "Seed", "--evidence", "document:K24",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", dst, "propose", "--type", "issue.raised", "--subject", "issue.hydrotest_gap",
                "--role", "offshore_storage", "--rationale", "Hydrotest spec open",
                "--data", json.dumps({"summary": "Hydrotest gap", "affects": ["equipment.pump1"], "severity": "warning"}),
                "--evidence", "document:K29",
            ).returncode, 0)

            # F-17: issues list/filter & leases alias
            iss = json.loads(run_sot("--root", dst, "issues", "--state", "open", "--affects", "equipment.pump1", "--role", "reviewer", "--json").stdout)
            self.assertEqual(iss["count"], 1)
            self.assertEqual(iss["issues"][0]["id"], "issue.hydrotest_gap")
            lss = run_sot("--root", dst, "leases", "--role", "reviewer", "--json")
            self.assertEqual(lss.returncode, 0, lss.stderr)

            # F-18 & F-19: provenance-only entity.revised (no --data) citing issue:<id> evidence
            p_prov_only = run_sot(
                "--root", dst, "propose", "--type", "entity.revised", "--subject", "equipment.pump1",
                "--role", "pipeline_transport",
                "--field-provenance", json.dumps({"power_kw": {"kind": "sourced", "sources": [{"document": "K24", "page": 8}]}}),
                "--rationale", "Attach provenance only", "--evidence", "issue:issue.hydrotest_gap", "--json",
            )
            self.assertEqual(p_prov_only.returncode, 0, p_prov_only.stderr)

            # F-19: upgrade-schemas refreshes a stale schema file
            ent_sp = os.path.join(dst, "schemas", "entity.schema.json")
            with open(ent_sp, "w", encoding="utf-8") as f:
                f.write("{}\n")
            ug_dry = json.loads(run_sot("--root", dst, "upgrade-schemas", "--dry-run", "--json").stdout)
            self.assertIn("entity.schema.json", ug_dry["updated"])
            ug_run = json.loads(run_sot("--root", dst, "upgrade-schemas", "--json").stdout)
            self.assertIn("entity.schema.json", ug_run["updated"])
            self.assertEqual(run_sot("--root", dst, "validate", "--strict", "--json").returncode, 0)


    def test_cold_start_context_pack_subject_flag_and_pipe_safety(self):
        with tempfile.TemporaryDirectory() as td:
            dst = _init_store(td)
            p_pos = run_sot("--root", dst, "context-pack", "project.c2_test", "--budget", "500", "--json")
            p_flag = run_sot("--root", dst, "context-pack", "--subject", "project.c2_test", "--budget", "500", "--json")
            self.assertEqual(p_pos.returncode, 0, p_pos.stderr)
            self.assertEqual(p_flag.returncode, 0, p_flag.stderr)
            self.assertEqual(json.loads(p_pos.stdout)["subject"], "project.c2_test")
            self.assertEqual(json.loads(p_flag.stdout)["subject"], "project.c2_test")
            p_missing = run_sot("--root", dst, "context-pack", "--budget", "500", "--json")
            assert_rejected_result(self, p_missing, "RULE.context_pack_requires_subject_positional_subject_id", expected_exit=2)


if __name__ == "__main__":
    unittest.main()
