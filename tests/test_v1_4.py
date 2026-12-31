"""v1.4.0 regression tests — White Rose CCS testbed friction items F-01 through F-09."""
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


def _init_ccs_store(td, extra_manifest=None):
    dst = os.path.join(td, "ccs")
    p = run_sot("init", dst, "--name", "white-rose-test", "--domain", "ccs", "--json")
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
    m["requirement_layers"] = ["regulatory", "policy", "project_basis"]
    m["floor_layers"] = ["regulatory", "policy"]
    if extra_manifest:
        m.update(extra_manifest)
    with open(mp, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2)
    return dst


class TestV14Release(unittest.TestCase):
    # F-01 (P0): Multi-entity floor-requirement deadlock & co-signed simulate
    def test_f01_delta_violation_monotonic_repair_and_cosigned_simulate(self):
        with tempfile.TemporaryDirectory() as td:
            dst = _init_ccs_store(td)
            # Seed 3 legacy offshore entities (182, 182, 200 barg) + 1 unrelated onshore entity
            for sid, kind, dp in (
                ("pipeline_section.barm_land", "pipeline_section", 182),
                ("pipeline_section.land_plat", "pipeline_section", 182),
                ("equipment.endurance_filters_fil32003", "equipment", 200),
                ("equipment.opp_lox_storage", "equipment", 15),
            ):
                p = run_sot(
                    "--root", dst, "propose", "--type", "entity.created", "--subject", sid,
                    "--kind", kind, "--title", sid, "--role", "admin",
                    "--data", json.dumps({"design_pressure_barg": dp}),
                    "--rationale", "Seed legacy FEED value", "--evidence", "document:K29",
                )
                self.assertEqual(p.returncode, 0, p.stderr)

            # Add floor requirement requiring all 3 offshore entities == 235 barg
            p_req = run_sot(
                "--root", dst, "propose", "--type", "requirement.defined",
                "--subject", "requirement.offshore_pressure_regime", "--role", "admin",
                "--data", json.dumps({
                    "layer": "policy",
                    "target": [
                        "pipeline_section.barm_land",
                        "pipeline_section.land_plat",
                        "equipment.endurance_filters_fil32003",
                    ],
                    "constraints": [{"field": "design_pressure_barg", "op": "==", "value": 235}],
                }),
                "--rationale", "D-19 offshore pressure regime", "--evidence", "decision:D-19",
            )
            self.assertEqual(p_req.returncode, 0, p_req.stderr)

            # validate --strict MUST report the 3 existing floor violations
            v0 = json.loads(run_sot("--root", dst, "validate", "--strict", "--json").stdout)
            self.assertFalse(v0["ok"])
            self.assertEqual(len(v0["errors"]), 3)

            # 1. Unrelated write by process_capture MUST SUCCEED (no global write-lock!)
            p_unrel = run_sot(
                "--root", dst, "propose", "--type", "entity.revised",
                "--subject", "equipment.opp_lox_storage", "--role", "process_capture",
                "--data", json.dumps({"comah_tier": "lower"}),
                "--rationale", "Resolve WR-54 COMAH tier", "--evidence", "document:K40",
            )
            self.assertEqual(p_unrel.returncode, 0, p_unrel.stderr)

            # 2. Creating another unrelated requirement MUST SUCCEED
            p_req2 = run_sot(
                "--root", dst, "propose", "--type", "requirement.defined",
                "--subject", "requirement.assumed_policy", "--role", "admin",
                "--data", json.dumps({"layer": "policy", "target": ["equipment.opp_lox_storage"], "constraints": [{"field": "comah_tier", "op": "non_empty"}]}),
                "--rationale", "Add second requirement while violations exist", "--evidence", "statement:policy",
            )
            self.assertEqual(p_req2.returncode, 0, p_req2.stderr)

            # 3. Modifying violating field WITHOUT fixing it MUST BE REJECTED
            p_worsen = run_sot(
                "--root", dst, "propose", "--type", "entity.revised",
                "--subject", "pipeline_section.barm_land", "--role", "pipeline_transport",
                "--data", json.dumps({"design_pressure_barg": 190}),
                "--rationale", "Wrong pressure", "--evidence", "statement:test",
            )
            assert_rejected_result(self, p_worsen, "RULE.got_expected", expected_exit=2)
            self.assertEqual(json.loads(p_worsen.stderr)["error"], "requirement_violation")

            # 4. Partial repair (fixing barm_land to 235 while others remain 182/200) MUST SUCCEED
            p_fix1 = run_sot(
                "--root", dst, "propose", "--type", "entity.revised",
                "--subject", "pipeline_section.barm_land", "--role", "pipeline_transport",
                "--data", json.dumps({"design_pressure_barg": 235}),
                "--rationale", "Uprate barm_land to D-19", "--evidence", "decision:D-19",
            )
            self.assertEqual(p_fix1.returncode, 0, p_fix1.stderr)
            v1 = json.loads(run_sot("--root", dst, "validate", "--strict", "--json").stdout)
            self.assertFalse(v1["ok"])
            self.assertEqual(len(v1["errors"]), 2)

            # 5. Co-signed multi-role simulate respecting separate active leases
            self.assertEqual(run_sot(
                "--root", dst, "lease", "--subject", "pipeline_section.land_plat",
                "--role", "pipeline_transport", "--actor", "pt.agent", "--purpose", "D-19",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", dst, "lease", "--subject", "equipment.endurance_filters_fil32003",
                "--role", "offshore_storage", "--actor", "os.agent", "--purpose", "D-19",
            ).returncode, 0)
            patch = {
                "role": "pipeline_transport",
                "actor": "pt.agent",
                "rationale": "Co-signed D-19 offshore uprate",
                "respect_leases": True,
                "revisions": [
                    {"subject": "pipeline_section.land_plat", "role": "pipeline_transport", "actor": "pt.agent", "data": {"design_pressure_barg": 235}},
                    {"subject": "equipment.endurance_filters_fil32003", "role": "offshore_storage", "actor": "os.agent", "data": {"design_pressure_barg": 235}},
                ],
            }
            p_sim = run_sot("--root", dst, "simulate", "--patch", json.dumps(patch), "--commit", "--respect-leases", "--json")
            self.assertEqual(p_sim.returncode, 0, p_sim.stderr + p_sim.stdout)
            sim_out = json.loads(p_sim.stdout)
            self.assertTrue(sim_out["ok"])
            self.assertTrue(sim_out["committed"])

            # Verify distinct per-revision authorship was recorded
            r_fil = json.loads(run_sot("--root", dst, "read", "equipment.endurance_filters_fil32003", "--role", "reviewer", "--purpose", "audit", "--json").stdout)
            self.assertEqual(r_fil["result"]["provenance"]["role"], "offshore_storage")
            self.assertEqual(r_fil["result"]["provenance"]["actor"], "os.agent")

            # validate --strict now passes with 0 errors!
            v2 = json.loads(run_sot("--root", dst, "validate", "--strict", "--json").stdout)
            self.assertTrue(v2["ok"], v2)
            self.assertEqual(v2["errors"], [])

    # F-02 (P0): First-class field_provenance & opt-in manifest guards
    def test_f02_field_provenance_and_manifest_guards(self):
        with tempfile.TemporaryDirectory() as td:
            dst = _init_ccs_store(td, extra_manifest={
                "require_field_provenance": True,
                "protect_sourced_fields": "require_decision_ref",
            })
            base_head = json.loads(run_sot("--root", dst, "discover", "--json").stdout)["head_event"]

            # 1. Missing field_provenance on new field -> REJECTED
            p_miss = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "station.drax",
                "--kind", "station", "--title", "Drax", "--role", "process_capture",
                "--data", json.dumps({"ambient_temp_c": 10.0}),
                "--rationale", "Unflagged value", "--evidence", "statement:guess",
            )
            assert_rejected_result(self, p_miss, "RULE.missing_field_provenance_entry_new_changed_field_require_field_provenance", expected_exit=2)
            self.assertEqual(json.loads(p_miss.stderr)["error"], "field_provenance_violation")

            # 2. Assumed field without rationale -> REJECTED
            p_no_rat = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "station.drax",
                "--kind", "station", "--title", "Drax", "--role", "process_capture",
                "--data", json.dumps({"ambient_temp_c": 10.0}),
                "--field-provenance", json.dumps({"ambient_temp_c": {"kind": "assumed"}}),
                "--rationale", "Missing rationale", "--evidence", "statement:guess",
            )
            assert_rejected_result(self, p_no_rat, "RULE.field_provenance_kind_assumed_requires_non_empty_rationale", expected_exit=2)
            self.assertEqual(json.loads(p_no_rat.stderr)["error"], "field_provenance_violation")

            # 3. Valid sourced + assumed fields -> SUCCEEDS
            fp_init = {
                "design_pressure_barg": {"kind": "sourced", "sources": [{"document": "K24", "page": "12", "ref": "Table 3"}]},
                "roughness_mm": {"kind": "assumed", "rationale": "Standard commercial steel pipe roughness"},
            }
            p_ok = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "pipeline_section.camb_barm",
                "--kind", "pipeline_section", "--title", "Camblesforth-Barmston", "--role", "pipeline_transport",
                "--data", json.dumps({"design_pressure_barg": 152, "roughness_mm": 0.045}),
                "--field-provenance", json.dumps(fp_init),
                "--rationale", "Seed with field provenance", "--evidence", "document:K24",
            )
            self.assertEqual(p_ok.returncode, 0, p_ok.stderr)

            # 4. Surface in read, query, delta
            rd = json.loads(run_sot("--root", dst, "read", "pipeline_section.camb_barm", "--role", "reviewer", "--purpose", "check", "--json").stdout)
            self.assertEqual(rd["result"]["field_provenance"]["design_pressure_barg"]["kind"], "sourced")
            qr = json.loads(run_sot("--root", dst, "query", "--kind", "entity", "--id-prefix", "pipeline_section.", "--json").stdout)
            self.assertEqual(qr["items"][0]["field_provenance"]["roughness_mm"]["kind"], "assumed")
            dl = json.loads(run_sot("--root", dst, "delta", "--since", base_head, "--json").stdout)
            ce = [x for x in dl["changed_entities"] if x["id"] == "pipeline_section.camb_barm"][0]
            self.assertEqual(ce["provenance_kinds"]["design_pressure_barg"], "sourced")
            dl_full = json.loads(run_sot("--root", dst, "delta", "--since", base_head, "--full-provenance", "--json").stdout)
            ce_full = [x for x in dl_full["changed_entities"] if x["id"] == "pipeline_section.camb_barm"][0]
            self.assertEqual(ce_full["field_provenance"]["design_pressure_barg"]["kind"], "sourced")

            # 5. Overwriting sourced field WITHOUT decision_ref -> REJECTED in propose & simulate
            p_over_bad = run_sot(
                "--root", dst, "propose", "--type", "entity.revised", "--subject", "pipeline_section.camb_barm",
                "--role", "pipeline_transport",
                "--data", json.dumps({"design_pressure_barg": 160}),
                "--field-provenance", json.dumps({"design_pressure_barg": {"kind": "assumed", "rationale": "trying to overwrite"}}),
                "--rationale", "Unapproved overwrite", "--evidence", "statement:test",
            )
            assert_rejected_result(self, p_over_bad, "RULE.cannot_sourced_field_without_non_empty_decision_ref", expected_exit=2)
            self.assertEqual(json.loads(p_over_bad.stderr)["error"], "field_provenance_violation")

            sim_bad = json.loads(run_sot("--root", dst, "simulate", "--patch", json.dumps({
                "role": "pipeline_transport",
                "rationale": "Dry-run unapproved overwrite",
                "revisions": [{
                    "subject": "pipeline_section.camb_barm",
                    "data": {"design_pressure_barg": 160},
                    "field_provenance": {"design_pressure_barg": {"kind": "assumed", "rationale": "no decision ref"}},
                }],
            }), "--json").stdout)
            self.assertFalse(sim_bad["ok"])
            self.assertTrue(any("decision_ref" in e for e in sim_bad["validation_errors"]))

            # 6. Overwriting sourced field WITH existing decision_ref -> SUCCEEDS & validates strictly
            self.assertEqual(run_sot(
                "--root", dst, "propose", "--type", "decision.recorded", "--subject", "decision.wr17_maop_resolution",
                "--title", "MAOP update resolution", "--role", "pipeline_transport",
                "--data", json.dumps({"choice": "Update MAOP to 160 barg per K24-rev2"}),
                "--rationale", "Record formal MAOP decision", "--evidence", "document:K24-rev2",
            ).returncode, 0)
            p_over_ok = run_sot(
                "--root", dst, "propose", "--type", "entity.revised", "--subject", "pipeline_section.camb_barm",
                "--role", "pipeline_transport",
                "--data", json.dumps({"design_pressure_barg": 160}),
                "--field-provenance", json.dumps({
                    "design_pressure_barg": {
                        "kind": "sourced",
                        "sources": [{"document": "K24-rev2", "page": "14"}],
                        "decision_ref": "decision.wr17_maop_resolution",
                    }
                }),
                "--rationale", "Approved MAOP update", "--evidence", "decision:decision.wr17_maop_resolution",
            )
            self.assertEqual(p_over_ok.returncode, 0, p_over_ok.stderr)
            self.assertEqual(run_sot("--root", dst, "validate", "--strict", "--json").returncode, 0)

    # F-03 (P1): context-pack preserves provenance tags & emits truncated_fields
    def test_f03_context_pack_preserves_provenance_and_truncated_fields(self):
        with tempfile.TemporaryDirectory() as td:
            dst = _init_ccs_store(td)
            big_notes = {"section_" + str(i): "x" * 180 for i in range(12)}
            p = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "pipeline_section.land_plat",
                "--kind", "pipeline_section", "--title", "Landfall to Platform", "--role", "pipeline_transport",
                "--data", json.dumps({
                    "design_pressure_barg": 182,
                    "roughness_mm": 0.045,
                    "nested_specs": big_notes,
                }),
                "--field-provenance", json.dumps({
                    "design_pressure_barg": {"kind": "conflicted", "competing": [{"value": 182, "source": "K29"}, {"value": 235, "source": "D-19"}]},
                    "roughness_mm": {"kind": "assumed", "rationale": "Standard carbon steel"},
                }),
                "--rationale", "Seed entity with nested payload", "--evidence", "document:K29",
            )
            self.assertEqual(p.returncode, 0, p.stderr)

            cp = run_sot("--root", dst, "context-pack", "pipeline_section.land_plat", "--budget", "800", "--json")
            self.assertEqual(cp.returncode, 0, cp.stderr)
            pk = json.loads(cp.stdout)
            self.assertLessEqual(pk["estimated_tokens"], 800)
            sr = pk["subject_record"]
            self.assertEqual(sr["provenance_tags"]["design_pressure_barg"], "[conflicted]")
            self.assertEqual(sr["provenance_tags"]["roughness_mm"], "[assumed]")
            self.assertIn("nested_specs", pk["truncated_fields"])

    # F-04 (P1): New predicate operators (all_equal, eq_ref, target_kind, exists, non_empty)
    def test_f04_new_predicate_operators(self):
        with tempfile.TemporaryDirectory() as td:
            dst = _init_ccs_store(td)
            for sid, kind, data in (
                ("stream.s1", "stream", {"co2_mol_pct": 99.1, "label": "Capture outlet"}),
                ("stream.s2", "stream", {"co2_mol_pct": 99.1, "label": "Barmston inlet"}),
                ("pipeline_section.a", "pipeline_section", {"design_pressure_barg": 235}),
                ("pipeline_section.b", "pipeline_section", {"design_pressure_barg": 182}),
            ):
                self.assertEqual(run_sot(
                    "--root", dst, "propose", "--type", "entity.created", "--subject", sid,
                    "--kind", kind, "--title", sid, "--role", "admin",
                    "--data", json.dumps(data), "--rationale", "seed", "--evidence", "document:K24",
                ).returncode, 0)

            # target_kind + exists + non_empty
            self.assertEqual(run_sot(
                "--root", dst, "propose", "--type", "requirement.defined", "--subject", "requirement.stream_fields",
                "--role", "admin",
                "--data", json.dumps({
                    "layer": "policy",
                    "target_kind": "stream",
                    "constraints": [
                        {"field": "co2_mol_pct", "op": "exists", "value": True},
                        {"field": "label", "op": "non_empty"},
                    ],
                }),
                "--rationale", "All streams need co2_mol_pct & label", "--evidence", "statement:spec",
            ).returncode, 0)

            # Creating a stream with empty label -> REJECTED by target_kind + non_empty
            p_empty = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "stream.s3",
                "--kind", "stream", "--title", "S3", "--role", "admin",
                "--data", json.dumps({"co2_mol_pct": 99.0, "label": "   "}),
                "--rationale", "Empty label", "--evidence", "statement:test",
            )
            assert_rejected_result(self, p_empty, "RULE.requirement_violation", expected_exit=2)

            # all_equal across pipeline_section.* (currently 235 vs 182 -> violation reported in validate)
            self.assertEqual(run_sot(
                "--root", dst, "propose", "--type", "requirement.defined", "--subject", "requirement.equal_pressure",
                "--role", "admin",
                "--data", json.dumps({
                    "layer": "policy",
                    "target": "pipeline_section.*",
                    "constraints": [{"field": "design_pressure_barg", "op": "all_equal"}],
                }),
                "--rationale", "Consistent pressure regime", "--evidence", "statement:spec",
            ).returncode, 0)
            v_neq = json.loads(run_sot("--root", dst, "validate", "--strict", "--json").stdout)
            self.assertFalse(v_neq["ok"])
            self.assertTrue(any("all_equal" in e for e in v_neq["errors"]))

            # eq_ref: pipeline_section.b.design_pressure_barg == pipeline_section.a.design_pressure_barg
            self.assertEqual(run_sot(
                "--root", dst, "propose", "--type", "requirement.defined", "--subject", "requirement.eq_ref_pressure",
                "--role", "admin",
                "--data", json.dumps({
                    "layer": "policy",
                    "target": ["pipeline_section.b"],
                    "constraints": [{"field": "design_pressure_barg", "op": "eq_ref", "value": "pipeline_section.a.design_pressure_barg"}],
                }),
                "--rationale", "Match section a", "--evidence", "statement:spec",
            ).returncode, 0)

            # Repair pipeline_section.b -> 235 satisfies both all_equal and eq_ref
            self.assertEqual(run_sot(
                "--root", dst, "propose", "--type", "entity.revised", "--subject", "pipeline_section.b",
                "--role", "pipeline_transport", "--data", json.dumps({"design_pressure_barg": 235}),
                "--rationale", "Align pressure", "--evidence", "decision:D-19",
            ).returncode, 0)
            v_ok = json.loads(run_sot("--root", dst, "validate", "--strict", "--json").stdout)
            self.assertTrue(v_ok["ok"], v_ok)

    # F-05 (P1): Compact default schema (< 2 KB) + --full + discover hint
    def test_f05_compact_schema_default_and_discover_hint(self):
        p_def = run_sot("schema")
        self.assertEqual(p_def.returncode, 0, p_def.stderr)
        self.assertLess(len(p_def.stdout.encode("utf-8")), 2048)
        doc = json.loads(p_def.stdout)
        self.assertEqual(doc["mode"], "summary")
        self.assertIn("ops", doc)
        self.assertIn("events", doc)
        self.assertIn("issue.raised", doc["events"])
        self.assertNotIn("mcp_tools", doc)

        p_full = run_sot("schema", "--full")
        self.assertEqual(p_full.returncode, 0, p_full.stderr)
        full_doc = json.loads(p_full.stdout)
        self.assertEqual(full_doc["mode"], "full")
        self.assertIn("mcp_tools", full_doc)
        self.assertIn("event_payload_schemas", full_doc)

        disc = json.loads(run_sot("discover", "--json").stdout)
        self.assertTrue(any("schema --event" in x for x in disc["next_reads"]), disc["next_reads"])

    # F-06 to F-09 (P2): uniform --json, --evidence help/JSON, cyclic refs via simulate, issue.raised aliases
    def test_f06_to_f09_cli_ergonomics(self):
        # F-07: propose --help documents kind:ref
        p_help = run_sot("propose", "--help")
        self.assertEqual(p_help.returncode, 0)
        self.assertIn("kind:ref", p_help.stdout)

        with tempfile.TemporaryDirectory() as td:
            dst = _init_ccs_store(td)
            # F-07: --evidence accepts JSON object and JSON array as well as kind:ref
            p_ev = run_sot(
                "--root", dst, "propose", "--type", "entity.created", "--subject", "station.barm",
                "--kind", "station", "--title", "Barmston", "--role", "pipeline_transport",
                "--data", json.dumps({"elevation_m": 12}),
                "--rationale", "Test JSON evidence",
                "--evidence", json.dumps([{"kind": "document", "ref": "K24-p5"}]),
                "--evidence", "statement:verified",
                "--json",
            )
            self.assertEqual(p_ev.returncode, 0, p_ev.stderr)
            ev_list = json.loads(p_ev.stdout)["event"]["evidence"]
            self.assertEqual(len(ev_list), 2)

            # F-06: read --json and context-pack --json
            self.assertEqual(run_sot("--root", dst, "read", "station.barm", "--role", "reviewer", "--purpose", "test", "--json").returncode, 0)
            self.assertEqual(run_sot("--root", dst, "context-pack", "station.barm", "--budget", "800", "--json").returncode, 0)

            # F-09: issue.raised with entity.created-like shape (title/refs/data) AND legacy shape (summary/affects/severity)
            p_iss1 = run_sot(
                "--root", dst, "propose", "--type", "issue.raised", "--subject", "issue.alias_test",
                "--role", "hse_controls", "--rationale", "Alias test",
                "--data", json.dumps({"title": "COMAH clarification", "refs": ["station.barm"], "severity": "warning"}),
                "--evidence", "document:K40", "--json",
            )
            self.assertEqual(p_iss1.returncode, 0, p_iss1.stderr)
            rd_iss = json.loads(run_sot("--root", dst, "read", "issue.alias_test", "--role", "reviewer", "--purpose", "check", "--json").stdout)
            self.assertEqual(rd_iss["result"]["summary"], "COMAH clarification")
            self.assertEqual(rd_iss["result"]["affects"], ["station.barm"])

            # F-08: cyclic refs atomically via simulate --commit
            cyc = run_sot("--root", dst, "simulate", "--patch", json.dumps({
                "role": "pipeline_transport",
                "rationale": "Atomic cyclic refs",
                "entities": [
                    {"subject": "equipment.pump_a", "kind": "equipment", "title": "Pump A", "data": {"kw": 500}, "refs": ["conflict.c1"]},
                    {"subject": "conflict.c1", "kind": "conflict", "title": "Conflict 1", "data": {"open": True}, "refs": ["equipment.pump_a"]},
                ],
            }), "--commit", "--json")
            self.assertEqual(cyc.returncode, 0, cyc.stderr + cyc.stdout)
            self.assertTrue(json.loads(cyc.stdout)["ok"])
            self.assertEqual(run_sot("--root", dst, "validate", "--strict", "--json").returncode, 0)


    def test_v14_mcp_provenance_and_compact_schema(self):
        import sot
        orig = sot.core.ROOT
        with tempfile.TemporaryDirectory() as td:
            dst = _init_ccs_store(td, extra_manifest={"require_field_provenance": True})
            try:
                sot.set_root(dst)
                # MCP schema default returns summary < 2 KB
                r_sum = sot.handle_mcp_message({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "schema", "arguments": {}}})
                r_sum = r_sum[0] if isinstance(r_sum, tuple) else r_sum
                txt = r_sum["result"]["content"][0]["text"]
                self.assertLess(len(txt.encode("utf-8")), 2048)
                self.assertEqual(json.loads(txt)["mode"], "summary")

                # MCP propose with field_provenance succeeds & read returns it
                r_prop = sot.handle_mcp_message({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {
                    "name": "propose",
                    "arguments": {
                        "type": "entity.created",
                        "subject": "stream.co2_main",
                        "kind": "stream",
                        "title": "Main CO2 Stream",
                        "role": "process_capture",
                        "rationale": "MCP provenance test",
                        "data": {"pressure_barg": 152},
                        "field_provenance": {"pressure_barg": {"kind": "sourced", "sources": [{"document": "K24"}]}},
                        "evidence": ["document:K24"],
                    },
                }})
                r_prop = r_prop[0] if isinstance(r_prop, tuple) else r_prop
                self.assertFalse(r_prop["result"].get("isError"), r_prop)

                r_read = sot.handle_mcp_message({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
                    "name": "read",
                    "arguments": {"target": "stream.co2_main", "role": "reviewer", "purpose": "verify provenance"},
                }})
                r_read = r_read[0] if isinstance(r_read, tuple) else r_read
                body = json.loads(r_read["result"]["content"][0]["text"])
                self.assertEqual(body["result"]["field_provenance"]["pressure_barg"]["kind"], "sourced")
            finally:
                sot.set_root(orig)


if __name__ == "__main__":
    unittest.main()
