"""Toy-fixture tests for project-policy enforcement, final-state batches, and evidence rules."""
import ast
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sot_pkg import authority, core, governance  # noqa: E402
from sot_pkg.policy_actions import (  # noqa: E402
    ANY_PRINCIPAL_REASONS,
    AUXILIARY_POLICY_ACTIONS,
    EVENT_POLICY_ACTIONS,
)

REMOVAL_POLICY = {
    "mode": "enforce",
    "rules": [
        {"role": "contributor", "effect": "deny", "actions": ["remove"]},
        {"role": "*", "effect": "require", "actions": ["remove"], "principal": "token_bound_human"},
        {"role": "*", "effect": "allow", "actions": ["*"]},
    ],
}


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result, assert_legitimate_write  # noqa: E402

def registered_events(root=ROOT):
    found = {event for event, _scope in authority.AUTHORITY_TABLE}
    found.update(authority.SCHEMA_EVENT_TYPES)
    schema = json.loads((root / "schemas" / "event.schema.json").read_text(encoding="utf-8"))
    found.update(schema["properties"]["type"]["enum"])

    def literals(node):
        out = set()
        for child in ast.walk(node):
            if isinstance(child, ast.Constant) and isinstance(child.value, str):
                v = child.value
                parts = v.split(".")
                if len(parts) == 2 and all(p and p.replace("_", "").isalnum() for p in parts):
                    out.add(v)
        return out

    for path in [root / "sot.py", *sorted((root / "sot_pkg").rglob("*.py"))]:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            targets = []
            if isinstance(node, ast.Assign):
                targets = node.targets
            elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
                targets = [node.target]
            for target in targets:
                name = target.id if isinstance(target, ast.Name) else target.attr if isinstance(target, ast.Attribute) else ""
                upper = name.lstrip("_").upper()
                if name.lstrip("_").isupper() and (upper.endswith("EVENT_TYPES") or upper.endswith("_EVENTS")):
                    if node.value is not None:
                        found.update(literals(node.value))
    return found


def structural_problems(events, table, mapping, reasons):
    problems = []
    for event in sorted(set(events) | {e for e, _ in table} | set(AUXILIARY_POLICY_ACTIONS)):
        if not mapping.get(event):
            problems.append(f"{event}: missing policy action mapping")
    for (event, scope), rule in sorted(table.items()):
        if rule.get("principal") == "any" and not str(reasons.get(event) or "").strip():
            problems.append(f"{event} ({scope}): allowed for any principal without a documented reason")
    for event in sorted(AUXILIARY_POLICY_ACTIONS):
        if not str(reasons.get(event) or "").strip():
            problems.append(f"{event}: allowed for any principal without a documented reason")
    return sorted(set(problems))


class TestPolicyStructure(unittest.TestCase):
    def test_every_registered_event_has_policy_mapping_and_any_principal_reason(self):
        mapping = dict(EVENT_POLICY_ACTIONS)
        mapping.update(AUXILIARY_POLICY_ACTIONS)
        events = registered_events() | set(core.EVENT_TYPES)
        self.assertGreaterEqual(len(events), len(core.EVENT_TYPES))
        self.assertEqual(structural_problems(events, authority.AUTHORITY_TABLE, mapping, ANY_PRINCIPAL_REASONS), [])

    def test_structural_check_detects_new_unmapped_and_undocumented_events(self):
        table = dict(authority.AUTHORITY_TABLE)
        table[("future.created", "store")] = {"principal": "any"}
        mapping = dict(EVENT_POLICY_ACTIONS, **AUXILIARY_POLICY_ACTIONS)
        problems = structural_problems(registered_events(), table, mapping, ANY_PRINCIPAL_REASONS)
        self.assertIn("future.created: missing policy action mapping", problems)
        self.assertTrue(any("future.created" in p and "without a documented reason" in p for p in problems))

        # Discover a newly added registry from source as well.
        with tempfile.TemporaryDirectory(prefix="sot_registry_") as td:
            root = Path(td)
            (root / "schemas").mkdir()
            (root / "sot_pkg").mkdir()
            (root / "schemas" / "event.schema.json").write_text(json.dumps({"properties": {"type": {"enum": []}}}))
            (root / "sot.py").write_text("")
            (root / "sot_pkg" / "new_registry.py").write_text('FUTURE_EVENT_TYPES = ("future.created",)\n')
            self.assertIn("future.created", registered_events(root))

    def test_every_registered_event_is_enforced_by_project_policy(self):
        st = {"entities": {}}
        for event, action in sorted(EVENT_POLICY_ACTIONS.items()):
            with self.subTest(event=event):
                policy = {"mode": "enforce", "rules": [
                    {"role": "*", "effect": "deny", "actions": [event]},
                    {"role": "*", "actions": ["*"]},
                ]}
                st["policy"] = policy
                ev = {"type": event, "subject": "toy.x", "role": "admin", "actor": "alice",
                      "principal_type": "human", "actor_assurance": "token_bound", "payload": {}}
                if event == "policy.updated":
                    # Policy changes have their own identity; include a valid payload.
                    ev["payload"] = {"policy": {"mode": "enforce", "rules": []}}
                    ev["role"] = "admin"
                from sot_pkg.policy_actions import check_mapped_events
                errors = check_mapped_events(st, [ev], policy)
                self.assertTrue(errors, f"{event} ignored its policy denial")

                st["policy"] = {"mode": "enforce", "rules": [
                    {"role": "*", "effect": "require", "actions": [action], "principal": "token_bound_human"},
                    {"role": "*", "actions": ["*"]},
                ]}
                agent = dict(ev, principal_type="agent", actor="bot")
                errors = check_mapped_events(st, [agent], st["policy"])
                self.assertTrue(any("token_bound_human_required" in e["message"] for e in errors),
                                f"{event} ignored token-bound human requirement: {errors}")

        st["policy"] = {"mode": "enforce", "rules": [{"role": "*", "actions": ["*"]}]}
        errors, _ = governance.check_authority_events(
            st, [{"type": "future.created", "subject": "toy.x", "role": "admin", "payload": {}}])
        self.assertTrue(any("unmapped_event" in e["message"] for e in errors))


class TestSlice2PolicyBatchAndEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_tmp = tempfile.TemporaryDirectory(prefix="sot_s2_policy_base_")
        base = Path(cls.base_tmp.name)
        store = base / "store"
        r = subprocess.run([sys.executable, str(ROOT / "sot.py"), "--root", str(store),
                            "init", str(store), "--name", "toy", "--title", "Toy", "--actor", "alice", "--role", "admin"],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        mpath = store / "manifest.json"
        m = json.loads(mpath.read_text())
        m["schema_version"] = "3.0"
        m["v3_enabled"] = True
        mpath.write_text(json.dumps(m, indent=2))
        ops = [
            {"op": "add", "id": "equipment.a", "kind": "equipment", "tag": "A-1"},
            {"op": "add", "id": "equipment.b", "kind": "equipment", "tag": "B-1"},
            {"op": "add", "id": "equipment.c", "kind": "equipment", "tag": "C-1"},
            {"op": "add", "id": "process_line.x", "kind": "process_line", "tag": "X-1",
             "data": {"from_object": "equipment.c"}},
            {"op": "add", "id": "valve.x", "kind": "valve", "tag": "VX-1",
             "data": {"line_ref": "process_line.x"}},
            {"op": "connect", "conn_id": "conn.ab", "connection_type": "process",
             "from_object": "equipment.a", "to_object": "equipment.b"},
        ]
        f = base / "setup.json"
        f.write_text(json.dumps(ops))
        r = subprocess.run([sys.executable, str(ROOT / "sot.py"), "--root", str(store),
                            "pid", "batch", "--file", str(f), "--role", "contributor", "--actor", "pid-bot"],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        cls.base_store = store

    @classmethod
    def tearDownClass(cls):
        cls.base_tmp.cleanup()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="sot_s2_policy_")
        self.dir = Path(self.tmp.name)
        self.store = self.dir / "store"
        shutil.copytree(self.base_store, self.store)
        self.principals = self.dir / "principals.json"
        self.principals.write_text(json.dumps({
            "tok-owner": {"actor": "alice", "role": "admin", "principal_type": "human", "party": "owner"},
            "tok-agent": {"actor": "pid-bot", "role": "contributor", "principal_type": "agent", "party": "owner"},
            "tok-admin-agent": {"actor": "admin-bot", "role": "admin", "principal_type": "agent", "party": "owner"},
            "tok-reviewer": {"actor": "bob", "role": "reviewer", "principal_type": "human", "party": "owner"},
        }))

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self, *args, who=None):
        cmd = [sys.executable, str(ROOT / "sot.py"), "--root", str(self.store)]
        if who:
            cmd += ["--principals-file", str(self.principals), "--principal-token", f"tok-{who}"]
        args = list(args)
        if who and args[:2] in (["pid", "remove"], ["pid", "batch"], ["pid", "edit"]):
            identity = {
                "owner": ("admin", "alice"), "agent": ("contributor", "pid-bot"),
                "admin-agent": ("admin", "admin-bot"), "reviewer": ("reviewer", "bob"),
            }[who]
            if "--role" not in args:
                args += ["--role", identity[0]]
            if "--actor" not in args:
                args += ["--actor", identity[1]]
        return subprocess.run(cmd + args, capture_output=True, text=True)

    def ok(self, r):
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def rejected(self, r, text=None, *, code):
        assert_rejected_result(self, r, code)
        if text:
            self.assertIn(text, r.stdout + r.stderr)
        return r

    def batch(self, ops, who=None):
        f = self.dir / "ops.json"
        f.write_text(json.dumps(ops))
        args = ["pid", "batch", "--file", str(f)]
        if not who:
            args += ["--role", "contributor", "--actor", "pid-bot"]
        return self.cli(*args, who=who)

    def log(self):
        return (self.store / "events" / "events.jsonl").read_bytes()

    def events(self):
        return [json.loads(line) for line in self.log().decode().splitlines()]

    def set_policy(self, policy, *evidence):
        args = ["policy", "update", "--policy", json.dumps(policy), "--role", "admin",
                "--actor", "alice", "--rationale", "Set toy project procedure"]
        for e in evidence:
            args += ["--evidence", e]
        return self.cli(*args, who="owner")

    def strict(self):
        r = self.cli("validate", "--strict", "--json")
        data = json.loads(r.stdout)
        return r, data

    def test_end_to_end_removal_requires_token_bound_human(self):
        self.ok(self.set_policy(REMOVAL_POLICY, "document:PROJECT-PROCEDURE-1"))
        before = self.log()

        self.rejected(self.cli("pid", "remove", "equipment.a", "--unlink-connections",
                               "--reason", "De-scoped", who="agent"), "explicitly denied 'remove'", code="INV-17.token_bound_human_required")
        self.rejected(self.batch([
            {"op": "add", "id": "equipment.new", "kind": "equipment", "tag": "NEW-1"},
            {"op": "remove", "id": "valve.x"},
        ], who="agent"), "explicitly denied 'remove'", code="INV-17.token_bound_human_required")
        self.rejected(self.cli("pid", "remove", "valve.x", "--role", "admin", "--actor", "alice"),
                      "token_bound_human_required", code="INV-17.token_bound_human_required")
        self.rejected(self.cli("pid", "remove", "valve.x", "--role", "admin", "--actor", "admin-bot", who="admin-agent"), "token_bound_human_required", code="INV-17.token_bound_human_required")
        self.rejected(self.batch([{"op": "remove", "id": "valve.x", "role": "admin", "actor": "alice"}],
                                 who="agent"), "identity_binding", code="FR-22.identity_binding")
        self.rejected(self.cli("pid", "edit", "valve.x", "--data", '{"deleted": true}', who="agent"),
                      "explicitly denied 'remove'", code="INV-17.token_bound_human_required")
        self.rejected(self.cli("propose", "--type", "pid.removed", "--subject", "valve.x",
                               "--role", "contributor", "--actor", "pid-bot", "--rationale", "direct write",
                               "--payload", "{}", who="agent"), "explicitly denied 'remove'", code="INV-17.token_bound_human_required")
        self.assertEqual(self.log(), before)

        self.ok(self.cli("pid", "remove", "equipment.a", "--unlink-connections",
                         "--reason", "De-scoped by owner", who="owner"))
        self.ok(self.batch([
            {"op": "remove", "id": "process_line.x"},
            {"op": "remove", "id": "valve.x"},
        ], who="owner"))
        core.set_root(str(self.store))
        st = core.cached_state()
        for eid in ("equipment.a", "process_line.x", "valve.x"):
            self.assertTrue(st["entities"][eid]["data"]["deleted"])
        self.assertNotIn("conn.ab", st.get("v3_connections") or {})
        r, data = self.strict()
        self.ok(r)
        self.assertEqual(data["errors"], [])
        self.assertEqual(data["warnings"], [])

    def test_default_removal_remains_available_without_project_restriction(self):
        self.ok(self.cli("pid", "remove", "valve.x", "--role", "contributor", "--actor", "pid-bot"))

    def test_policy_restricts_other_v3_operations_and_batch(self):
        policy = {"mode": "enforce", "rules": [
            {"role": "contributor", "effect": "deny",
             "actions": ["layout", "connect", "source.register", "clarification_query", "milestone.labeled", "view.accessed"]},
            {"role": "*", "actions": ["*"]},
        ]}
        mpath = self.store / "manifest.json"
        m = json.loads(mpath.read_text())
        m["authority_policy"] = policy
        mpath.write_text(json.dumps(m))
        before = self.log()

        self.rejected(self.batch([
            {"op": "add", "id": "equipment.d", "kind": "equipment", "tag": "D-1"},
            {"op": "connect", "conn_id": "conn.bc", "connection_type": "process",
             "from_object": "equipment.b", "to_object": "equipment.c"},
        ], who="agent"), "explicitly denied 'connect'", code="RULE.role_explicitly_denied")
        self.rejected(self.batch([{"op": "layout_set", "sheet_id": "PID-001",
                                   "objects": {"equipment.a": {"x": 10, "y": 10}}}], who="agent"),
                      "explicitly denied 'layout'", code="RULE.role_explicitly_denied")
        self.rejected(self.cli("baseline", "milestone", "IFC", "--role", "contributor",
                               "--rationale", "Issue", who="agent"), "explicitly denied 'milestone.labeled'", code="RULE.role_explicitly_denied")
        self.rejected(self.cli("view", "mark-viewed", "PID-001", "--actor", "pid-bot", who="agent"),
                      "explicitly denied 'view.accessed'", code="RULE.role_explicitly_denied")
        self.assertFalse((self.store / "view_access.jsonl").exists())
        self.ok(self.cli("view", "mark-viewed", "PID-001", "--actor", "alice", who="owner"))

        for kind, data, action in (
            ("clarification_query", {"status": "open", "question": "Which material?"}, "clarification_query"),
            ("document", {"controlled_source": True}, "source.register"),
        ):
            self.rejected(self.cli("propose", "--type", "entity.created", "--subject", f"{kind}.toy",
                                   "--role", "contributor", "--actor", "pid-bot", "--rationale", "toy",
                                   "--payload", json.dumps({"kind": kind, "title": "Toy", "data": data}),
                                   who="agent"), f"explicitly denied '{action}'", code="RULE.role_explicitly_denied")
        self.assertEqual(self.log(), before)

        m["authority_policy"] = {"mode": "enforce", "rules": [
            {"role": "contributor", "effect": "deny", "actions": ["pid.batch"]},
            {"role": "*", "actions": ["*"]},
        ]}
        mpath.write_text(json.dumps(m))
        self.rejected(self.batch([{"op": "add", "id": "equipment.d", "kind": "equipment", "tag": "D-1"}],
                                 who="agent"), "explicitly denied 'pid.batch'", code="RULE.role_explicitly_denied")
        self.assertEqual(self.log(), before)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.principals, "tok-owner", "alice")

    def test_invalid_principal_policy_rule_is_rejected(self):
        before = self.log()
        self.rejected(self.set_policy({"mode": "enforce", "rules": [
            {"role": "*", "effect": "require", "actions": ["remove"], "principal": "anyone"}]}),
            "principal constraint", code="RULE.policy_rule_principal_constraint_requires_principal_token_bound_human")
        self.assertEqual(self.log(), before)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.principals, "tok-owner", "alice")

    def test_related_removals_succeed_in_either_order(self):
        orders = [
            [
                {"op": "remove", "id": "process_line.x"},
                {"op": "remove", "id": "valve.x"},
                {"op": "remove", "id": "equipment.c"},
            ],
            [
                {"op": "remove", "id": "equipment.c"},
                {"op": "remove", "id": "valve.x"},
                {"op": "remove", "id": "process_line.x"},
            ],
        ]
        for i, order in enumerate(orders):
            with self.subTest(order=i):
                if i:
                    shutil.rmtree(self.store)
                    shutil.copytree(self.base_store, self.store)
                r = self.ok(self.batch(order))
                evs = json.loads(r.stdout)["events"]
                self.assertEqual([e["subject"] for e in evs], [o["id"] for o in order])
                core.set_root(str(self.store))
                ents = core.cached_state()["entities"]
                for o in order:
                    self.assertTrue(ents[o["id"]]["data"]["deleted"])
                r, data = self.strict()
                self.ok(r)
                self.assertEqual(data["warnings"], [])

    def test_connected_removals_with_unlinking_in_either_order(self):
        for i, first in enumerate(("equipment.a", "equipment.b")):
            with self.subTest(first=first):
                if i:
                    shutil.rmtree(self.store)
                    shutil.copytree(self.base_store, self.store)
                second = "equipment.b" if first == "equipment.a" else "equipment.a"
                self.ok(self.batch([
                    {"op": "remove", "id": first},
                    {"op": "remove", "id": second, "unlink_connections": True},
                ]))
                core.set_root(str(self.store))
                self.assertNotIn("conn.ab", core.cached_state().get("v3_connections") or {})

    def test_batch_leaving_dangling_references_rolls_back_entirely(self):
        before = self.log()
        self.rejected(self.batch([
            {"op": "add", "id": "equipment.d", "kind": "equipment", "tag": "D-1"},
            {"op": "remove", "id": "equipment.c"},
        ]), "INV-05.object_in_use", code="INV-05.object_in_use")
        self.rejected(self.batch([
            {"op": "remove", "id": "equipment.a"},
            {"op": "remove", "id": "valve.x"},
        ]), "connections=", code="INV-05.object_in_use")
        self.rejected(self.batch([
            {"op": "remove", "id": "valve.x"},
            {"op": "layout_set", "sheet_id": "PID-001", "objects": {"valve.x": {"x": 10, "y": 10}}},
        ]), "INV-05.dangling_layout_object", code="INV-05.dangling_layout_object")
        self.assertEqual(self.log(), before)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.principals, "tok-owner", "alice")

    def test_batch_accepts_references_created_later_in_same_batch(self):
        self.ok(self.batch([
            {"op": "connect", "conn_id": "conn.bd", "connection_type": "process",
             "from_object": "equipment.b", "to_object": "equipment.d"},
            {"op": "add", "id": "equipment.d", "kind": "equipment", "tag": "D-1"},
        ]))

    def test_generated_layout_tasks_and_admin_policy_events_need_no_evidence(self):
        self.ok(self.cli("pid", "add", "equipment.d", "--kind", "equipment", "--tag", "D-1",
                         "--sheet", "PID-001", "--role", "contributor"))
        r = self.cli("view", "fit-check", "PID-001", "--raise-tasks",
                     "--role", "contributor", "--actor", "fit-checker")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)  # fit problems were found
        self.assertTrue(json.loads(r.stdout)["raised_tasks"])
        self.ok(self.set_policy(REMOVAL_POLICY))
        r, data = self.strict()
        self.ok(r)
        self.assertEqual(data["warnings"], [])

        # A manually raised issue still needs evidence.
        self.ok(self.cli("propose", "--type", "issue.raised", "--subject", "issue.manual",
                         "--role", "contributor", "--actor", "pid-bot", "--rationale", "Manual observation",
                         "--payload", json.dumps({"summary": "Manual observation", "affects": ["equipment.b"], "severity": "warning"}),
                         who="agent"))
        r, data = self.strict()
        manual = self.events()[-1]["event_id"]
        self.assertEqual(data["warnings"], [f"{manual}: no evidence recorded"])

    def test_policy_update_accepts_documented_evidence_forms(self):
        r = self.ok(self.set_policy(
            REMOVAL_POLICY,
            "document:PROJECT-PROCEDURE-1",
            "standard:ISO-10628",
            json.dumps({"kind": "approval", "ref": "APR-1", "note": "Owner decision"}),
            json.dumps([{"kind": "decision", "ref": "DEC-1"}]),
            "Agreed at kickoff",
        ))
        expected = [
            {"kind": "document", "ref": "PROJECT-PROCEDURE-1"},
            {"kind": "standard", "ref": "ISO-10628"},
            {"kind": "approval", "ref": "APR-1", "note": "Owner decision"},
            {"kind": "decision", "ref": "DEC-1"},
            {"kind": "statement", "ref": "Agreed at kickoff"},
        ]
        self.assertEqual(json.loads(r.stdout)["event"]["evidence"], expected)
        self.assertEqual(self.events()[-1]["evidence"], expected)
        r, data = self.strict()
        self.ok(r)
        self.assertEqual(data["warnings"], [])

    def test_policy_update_rejects_invalid_evidence(self):
        before = self.log()
        broken = self.set_policy(REMOVAL_POLICY, "{bad json")
        self.assertEqual(broken.returncode, 6, broken.stdout + broken.stderr)
        self.assertEqual(json.loads(broken.stderr)["error_class"], "infrastructure")
        self.assertEqual(json.loads(broken.stderr)["rule_code"], "INFRA.parse_error")
        expected_code = {
            "": "RULE.policy_evidence_must_not_empty",
            "document:": "RULE.policy_evidence_requires_reference_after",
            json.dumps({"kind": "document"}): "RULE.policy_evidence_object_requires_non_empty_string",
            '["text"]': "RULE.policy_evidence_json_array_must_contain_evidence",
        }
        for bad in expected_code:
            with self.subTest(evidence=bad):
                self.rejected(self.set_policy(REMOVAL_POLICY, bad), code=expected_code[bad])
        self.assertEqual(self.log(), before)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.principals, "tok-owner", "alice")


if __name__ == "__main__":
    unittest.main()
