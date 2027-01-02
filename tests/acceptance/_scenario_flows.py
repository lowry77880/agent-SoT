"""Note: Older burned scenarios (multicase through multicaseg) are condensed here; Run 8 (multicaseh) is encoded in full in test_multicaseh.py. See tests/acceptance/README.md.

Parameterized end-to-end acceptance flow for burned multi-case scenarios (A-G).

Each scenario file (test_multicase.py .. test_multicaseg.py) supplies its own
domain stores, principals, calculators, entities, operating cases, expected
envelope values, and spec-deviation notes. Every step runs through the real
CLI and real stdio MCP server, checking exact rule codes, mutation deltas,
read-only checkpoints, replay equivalence, and validate --strict.
"""
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path

from tests.acceptance._harness import AcceptanceHarness


@dataclass
class ScenarioSpec:
    scenario_id: str
    domain_title: str
    store_prefix: str
    # Principals
    admin_actor: str
    approver_actor: str
    qualifier_actor: str
    reviewer_actor: str
    contractor_actor: str
    agent_contrib: str
    agent_approver: str
    agent_reviewer: str
    agent_qual_a: str
    agent_qual_b: str
    agent_admin: str
    # Entities & calculators
    entity_id: str
    entity_title: str
    base_data: dict
    locked_field: str
    calc_id: str
    calc_name: str
    calc_code: str
    calc_validity: dict
    calc_ref_case: dict
    rule_calc_id: str
    rule_calc_name: str
    rule_calc_code: str
    rule_calc_validity: dict
    rule_calc_ref_case: dict
    rule_field: str
    rule_unit: str
    downstream_calc_name: str
    downstream_calc_code: str
    mixed_calc_name: str
    mixed_calc_code: str
    # Cases & overrides: list of (cid, category, overrides_dict)
    initial_cases: list
    extra_case: tuple          # (cid, category, overrides_dict)
    oob_case: tuple            # (cid, category, overrides_dict) out of validity envelope
    edit_case_id: str
    edit_overrides: dict
    retire_case_id: str
    na_case_id: str
    # Envelope rules & expected numeric results
    envelope_rules: dict
    subset_field: str
    subset_rule: dict
    expected_env_initial: dict      # {field: (val_or_range, governing_cases)}
    expected_rule_initial: float
    expected_env_after_edit: dict   # {field: val}
    expected_rule_after_retire: float
    # Scenario-specific flags & notes
    evidence_ref: str = "note:basis"
    spec_deviations: list = field(default_factory=list)
    ambiguous_skips: list = field(default_factory=list)


def run_burned_scenario(tc, tmp_dir, spec: ScenarioSpec):
    """Execute the 30-event + 6-checkpoint acceptance lifecycle for spec."""
    h = AcceptanceHarness(tc, tmp_dir)
    try:
        return _execute(tc, h, spec)
    finally:
        h.close()


def _extract_num(val):
    if isinstance(val, dict):
        if "v" in val:
            return float(val["v"])
        if "value" in val:
            return float(val["value"])
        if len(val) == 1:
            return _extract_num(next(iter(val.values())))
    return float(val)


def _execute(tc, h: AcceptanceHarness, spec: ScenarioSpec):
    for step_id, reason in spec.ambiguous_skips:
        h.skip_step(step_id, reason)

    pf = h.write_principals({
        "tok-admin": {"actor": spec.admin_actor, "principal_type": "human", "role": "admin", "party": "owner",
                      "roles": ["admin", "approver", "reviewer", "qualifier", "contributor"]},
        "tok-approver": {"actor": spec.approver_actor, "principal_type": "human", "role": "approver",
                         "roles": ["approver", "reviewer"]},
        "tok-qualifier": {"actor": spec.qualifier_actor, "principal_type": "human", "role": "qualifier",
                          "roles": ["qualifier", "reviewer"]},
        "tok-reviewer": {"actor": spec.reviewer_actor, "principal_type": "human", "role": "reviewer",
                         "roles": ["reviewer"]},
        "tok-contractor": {"actor": spec.contractor_actor, "principal_type": "human", "role": "contributor",
                           "party": "contractor", "roles": ["contributor"]},
        "tok-agent-contrib": {"actor": spec.agent_contrib, "principal_type": "agent", "role": "contributor",
                              "roles": ["contributor"]},
        "tok-agent-approver": {"actor": spec.agent_approver, "principal_type": "agent", "role": "approver",
                               "roles": ["approver", "contributor"]},
        "tok-agent-reviewer": {"actor": spec.agent_reviewer, "principal_type": "agent", "role": "reviewer",
                               "roles": ["reviewer", "contributor"]},
        "tok-agent-qa": {"actor": spec.agent_qual_a, "principal_type": "agent", "role": "qualifier",
                         "roles": ["qualifier", "contributor"]},
        "tok-agent-qb": {"actor": spec.agent_qual_b, "principal_type": "agent", "role": "qualifier",
                         "roles": ["qualifier", "contributor"]},
        "tok-agent-admin": {"actor": spec.agent_admin, "principal_type": "agent", "role": "admin",
                            "roles": ["admin", "contributor"]},
    })
    assert pf

    s_lib = h.base / f"{spec.store_prefix}-lib"
    s_main = h.base / f"{spec.store_prefix}-main"
    s_gate = h.base / f"{spec.store_prefix}-gate"
    s_legacy = h.base / f"{spec.store_prefix}-legacy"
    s_train = h.base / f"{spec.store_prefix}-train"
    s_train_init = h.base / f"{spec.store_prefix}-train-init"

    # ------------------------------------------------------------------ Setup
    h.init_v3_store(s_lib, f"{spec.store_prefix}-LIB", admin_token="tok-admin", admin_actor=spec.admin_actor)
    h.init_v3_store(s_main, f"{spec.store_prefix}-MAIN", admin_token="tok-admin", admin_actor=spec.admin_actor)
    h.init_v3_store(s_gate, f"{spec.store_prefix}-GATE", admin_token="tok-admin", admin_actor=spec.admin_actor)
    h.init_v3_store(s_legacy, f"{spec.store_prefix}-LEGACY", admin_token="tok-admin", admin_actor=spec.admin_actor, with_cases=False)
    h.init_v3_store(s_train, f"{spec.store_prefix}-TRAIN", admin_token="tok-admin", admin_actor=spec.admin_actor)
    h.init_v3_store(s_train_init, f"{spec.store_prefix}-TRAIN-INIT", admin_token="tok-admin", admin_actor=spec.admin_actor, test_mode=True)

    # Register & qualify primary calc + op:"rule" calc + draft calc in s_lib
    _, calc_sha = h.write_calc(s_lib, spec.calc_name, spec.calc_code)
    _, rule_sha = h.write_calc(s_lib, spec.rule_calc_name, spec.rule_calc_code)
    _, down_sha = h.write_calc(s_main, spec.downstream_calc_name, spec.downstream_calc_code)
    _, mix_sha = h.write_calc(s_main, spec.mixed_calc_name, spec.mixed_calc_code)
    h.write_calc(s_main, spec.calc_name, spec.calc_code)
    h.write_calc(s_main, spec.rule_calc_name, spec.rule_calc_code)
    h.write_calc(s_train, spec.calc_name, spec.calc_code)
    h.write_calc(s_train, spec.rule_calc_name, spec.rule_calc_code)
    h.write_calc(s_legacy, spec.calc_name, spec.calc_code)

    for cid, ctitle, csha, venv, rcase in (
        (spec.calc_id, f"{spec.domain_title} primary", calc_sha, spec.calc_validity, spec.calc_ref_case),
        (spec.rule_calc_id, f"{spec.domain_title} rule", rule_sha, spec.rule_calc_validity, spec.rule_calc_ref_case),
    ):
        h.cli_ok(s_lib, "calc-qual", "register", cid, "--title", ctitle,
                 "--role", "contributor", "--actor", spec.agent_contrib, token="tok-agent-contrib")
        h.cli_ok(s_lib, "calc-qual", "publish", cid, "--version", "1.0.0", "--code-sha256", csha,
                 "--method-basis", f"{spec.domain_title} basis",
                 "--validity-envelope", json.dumps(venv),
                 "--reference-cases", json.dumps([rcase]),
                 "--role", "contributor", "--actor", spec.agent_contrib, token="tok-agent-contrib")
        h.cli_ok(s_lib, "calc-qual", "submit-review", cid, "--version", "1.0.0",
                 "--role", "contributor", "--actor", spec.agent_contrib, token="tok-agent-contrib")
        h.cli_ok(s_lib, "calc-qual", "qualify", cid, "--version", "1.0.0",
                 "--role", "qualifier", "--actor", spec.qualifier_actor, token="tok-qualifier")

    # Draft (unqualified) rule calc in s_lib
    draft_id = f"{spec.rule_calc_id}_draft"
    h.cli_ok(s_lib, "calc-qual", "register", draft_id, "--title", "Draft rule",
             "--role", "contributor", "--actor", spec.agent_contrib, token="tok-agent-contrib")
    h.cli_ok(s_lib, "calc-qual", "publish", draft_id, "--version", "1.0.0", "--code-sha256", rule_sha,
             "--method-basis", "draft", "--validity-envelope", json.dumps(spec.rule_calc_validity),
             "--reference-cases", json.dumps([spec.rule_calc_ref_case]),
             "--role", "contributor", "--actor", spec.agent_contrib, token="tok-agent-contrib")

    # Adopt qualified calculators into s_main
    for cid in (spec.calc_id, spec.rule_calc_id):
        h.cli_ok(s_main, "calc-qual", "adopt", cid, "--version", "1.0.0",
                 "--library-path", str(s_lib), "--library-store-id", f"{spec.store_prefix}-LIB", "--role", "approver", "--actor", spec.approver_actor,
                 "--rationale", f"adopt {cid}", token="tok-approver")

    # Configure policy-locked field for operating cases
    h.cli_ok(s_main, "policy", "update", "--policy", json.dumps({"operating_cases": {"locked_fields": [spec.locked_field]}}),
             "--role", "admin", "--actor", spec.admin_actor, "--rationale", "lock invariant field",
             "--evidence", spec.evidence_ref, token="tok-admin", delta=1)
    # Seed base entity + accepted governing fields + input_set in s_main
    h.cli_ok(s_main, "propose", "--type", "entity.created", "--subject", spec.entity_id,
             "--kind", "equipment", "--title", spec.entity_title, "--data", json.dumps(spec.base_data),
             "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "seed base entity",
             "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    for fk in spec.base_data:
        h.cli_ok(s_main, "governed-reads", "accept", spec.entity_id, "--field", fk,
                 "--role", "approver", "--actor", spec.approver_actor, "--rationale", f"accept {fk}",
                 "--evidence", spec.evidence_ref, token="tok-approver")
    h.cli_ok(s_main, "propose", "--type", "input_set.defined", "--subject", "set-main",
             "--payload", json.dumps({"members": {spec.entity_id: 1}}),
             "--role", "admin", "--actor", spec.admin_actor, "--rationale", "define main input set",
             "--evidence", spec.evidence_ref, token="tok-admin", delta=1)
    # Also seed a second input_set + legacy single-case binding for cross-input-set selector tests
    h.cli_ok(s_main, "propose", "--type", "input_set.defined", "--subject", "set-aux",
             "--payload", json.dumps({"extends": "set-main", "members": "*"}),
             "--role", "admin", "--actor", spec.admin_actor, "--rationale", "define aux input set",
             "--evidence", spec.evidence_ref, token="tok-admin", delta=1)
    h.cli_ok(s_main, "bind-calc", "--id", "calc.aux_ref", "--input-set", "set-aux",
             "--tool", spec.downstream_calc_name, "--tool-version", "1.0.0", "--code-sha256", down_sha,
             "--input", f"id:{spec.entity_id}", "--result", json.dumps({"aux_val": 10.0}),
             "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "aux ref binding",
             "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)

    # ------------------------------------------------------------------ E01: Case definition & guards
    for cid, cat, ov in spec.initial_cases:
        h.cli_ok(s_main, "case", "define", cid, "--category", cat, "--overrides", json.dumps(ov),
                 "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", f"define {cid}",
                 "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    # Forbidden locked field override rejected (MCP)
    h.mcp_reject(s_main, "propose", {
        "type": "case.defined", "subject": "case.bad_lock",
        "payload": {"category": spec.initial_cases[0][1], "overrides": {spec.entity_id: {spec.locked_field: "forged"}}},
        "role": "contributor", "actor": spec.agent_contrib, "rationale": "locked field probe",
    }, ("INV-25.override_forbidden_field",), token="tok-agent-contrib", msg="E01 locked field MCP")
    # Nonexistent target entity rejected (CLI)
    h.cli_reject(s_main, "case", "define", "case.bad_target", "--category", spec.initial_cases[0][1],
                 "--overrides", json.dumps({"eq.nonexistent": {"x": 1}}),
                 "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "missing target",
                 codes=("INV-25.override_target_missing",), token="tok-agent-contrib", msg="E01 missing target")

    # ------------------------------------------------------------------ E02: Inheritance cycles & unqualified adoption
    h.cli_reject(s_main, "case", "define", "case.cyc_self", "--category", spec.initial_cases[0][1],
                 "--extends", "case.cyc_self", "--role", "contributor", "--actor", spec.agent_contrib,
                 "--rationale", "self cycle", codes=("INV-25.inheritance_cycle", "INV-25.unknown_case"),
                 token="tok-agent-contrib", msg="E02 self cycle")
    h.cli_reject(s_main, "calc-qual", "adopt", draft_id, "--version", "1.0.0", "--library-path", str(s_lib), "--library-store-id", f"{spec.store_prefix}-LIB",
                 "--role", "approver", "--actor", spec.approver_actor, "--rationale", "adopt draft",
                 codes=("INV-24.cannot_adopt_unqualified",), token="tok-approver", msg="E02 draft adopt")

    # ------------------------------------------------------------------ E03: Case sets, explicit envelope rules & initial run
    # Spec deviation note (current spec vs pre-consolidation): agent contributor is permitted
    # to define/update case_set (event-family governance: non-signoff technical authoring).
    h.cli_ok(s_main, "case-set", "define", "cset.main", "--mode", "dynamic",
             "--categories", spec.initial_cases[0][1],
             "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "dynamic main set",
             "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    # Agent cannot activate case on ordinary store (MCP)
    h.mcp_reject(s_main, "propose", {
        "type": "case.activated", "subject": spec.initial_cases[0][0],
        "payload": {"reason": "agent activate probe"},
        "role": "approver", "actor": spec.agent_approver, "rationale": "agent probe",
    }, ("FR-22.human_principal_required",), token="tok-agent-approver", msg="E03 agent activate MCP")
    # Human approver activates all initial cases
    for cid, _, _ in spec.initial_cases:
        h.cli_ok(s_main, "case", "activate", cid, "--reason", "approved case basis",
                 "--role", "approver", "--actor", spec.approver_actor, "--evidence", spec.evidence_ref,
                 token="tok-approver", delta=1)
    # Current spec (935e203): missing / empty / op-less envelope_rules rejected with INV-25.envelope_rule_required
    h.cli_reject(s_main, "bind-calc", "--id", "calc.no_rules", "--input-set", "set-main",
                 "--case-set", "cset.main", "--tool", spec.calc_name, "--tool-version", "1.0.0",
                 "--calculator-id", spec.calc_id, "--calculator-version", "1.0.0", "--code-sha256", calc_sha,
                 "--input", f"id:{spec.entity_id}", "--role", "contributor", "--actor", spec.agent_contrib,
                 "--rationale", "no rules", codes=("INV-25.envelope_rule_required",),
                 token="tok-agent-contrib", msg="E03 missing envelope_rules")
    h.mcp_reject(s_main, "bind-calc", {
        "id": "calc.empty_rules", "input_set": "set-main", "case_set": "cset.main",
        "tool": spec.calc_name, "tool_version": "1.0.0", "calculator_id": spec.calc_id,
        "calculator_version": "1.0.0", "code_sha256": calc_sha, "input": [f"id:{spec.entity_id}"],
        "envelope_rules": {}, "role": "contributor", "actor": spec.agent_contrib, "rationale": "empty rules",
    }, ("INV-25.envelope_rule_required",), token="tok-agent-contrib", msg="E03 empty envelope_rules")
    # Draft rule calc rejected
    h.cli_reject(s_main, "bind-calc", "--id", "calc.draft_rule", "--input-set", "set-main",
                 "--case-set", "cset.main", "--tool", spec.calc_name, "--tool-version", "1.0.0",
                 "--calculator-id", spec.calc_id, "--calculator-version", "1.0.0", "--code-sha256", calc_sha,
                 "--input", f"id:{spec.entity_id}",
                 "--envelope-rules", json.dumps({spec.rule_field: {"op": "rule", "calculator_id": draft_id, "calculator_version": "1.0.0"}}),
                 "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "draft rule",
                 codes=("INV-24.unqualified_calculator",), token="tok-agent-contrib", msg="E03 draft rule")
    # Subset binding via MCP succeeds
    h.mcp_ok(s_main, "bind-calc", {
        "id": "calc.subset", "input_set": "set-main", "case_set": "cset.main",
        "tool": spec.calc_name, "tool_version": "1.0.0", "calculator_id": spec.calc_id,
        "calculator_version": "1.0.0", "code_sha256": calc_sha, "input": [f"id:{spec.entity_id}"],
        "envelope_rules": {spec.subset_field: spec.subset_rule},
        "role": "contributor", "actor": spec.agent_contrib, "rationale": "subset binding",
        "evidence": [spec.evidence_ref],
    }, token="tok-agent-contrib", delta=1)
    h.cli_ok(s_main, "cases", "run", "calc.subset",
             "--role", "contributor", "--actor", spec.agent_contrib,
             "--rationale", "run subset", "--evidence", spec.evidence_ref,
             token="tok-agent-contrib", delta=1)
    # Full primary binding with min/max/range/op:"rule"
    h.cli_ok(s_main, "bind-calc", "--id", "calc.main", "--input-set", "set-main",
             "--case-set", "cset.main", "--tool", spec.calc_name, "--tool-version", "1.0.0",
             "--calculator-id", spec.calc_id, "--calculator-version", "1.0.0", "--code-sha256", calc_sha,
             "--input", f"id:{spec.entity_id}", "--envelope-rules", json.dumps(spec.envelope_rules),
             "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "bind main multi-case",
             "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    run1 = h.cli_ok(s_main, "cases", "run", "calc.main", "--role", "contributor",
                    "--actor", spec.agent_contrib, "--rationale", "initial run",
                    "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    env1 = run1["envelope"]
    tc.assertTrue(env1["complete"], f"Initial envelope incomplete: {env1}")
    for fname, (exp_val, exp_gov) in spec.expected_env_initial.items():
        got = env1["outputs"][fname]
        tc.assertEqual(got["governing_cases"], exp_gov, f"{fname} governing cases mismatch: {got}")
        if isinstance(exp_val, tuple):
            tc.assertAlmostEqual(_extract_num(got["value"]["min"]), exp_val[0], places=3)
            tc.assertAlmostEqual(_extract_num(got["value"]["max"]), exp_val[1], places=3)
        else:
            tc.assertAlmostEqual(_extract_num(got["value"]), exp_val, places=3)
    rule_out = env1["outputs"][spec.rule_field]
    tc.assertTrue(rule_out["complete"], f"op:rule output incomplete: {rule_out}")
    tc.assertAlmostEqual(_extract_num(rule_out["value"]), spec.expected_rule_initial, places=3)

    # ------------------------------------------------------------------ E04-E07: Ordinary sign-off gate, protected keys, atomic batches (s_gate)
    h.cli_ok(s_gate, "propose", "--type", "entity.created", "--subject", "eq.gate_item",
             "--kind", "equipment", "--title", "Gate Item", "--data", json.dumps({"p": 10.0}),
             "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "seed gate item",
             "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    h.cli_ok(s_gate, "propose", "--type", "requirement.defined", "--subject", "req.gate_1",
             "--payload", json.dumps({"title": "Gate Req", "data": {
                 "statement": "Must hold", "verification_method": "inspection",
                 "acceptance_criterion": "Pass", "rationale": "Safety",
             }}), "--role", "admin", "--actor", spec.admin_actor, "--rationale", "seed gate req",
             "--evidence", spec.evidence_ref, token="tok-admin", delta=1)
    # Agent sign-offs denied (CLI & MCP)
    h.cli_reject(s_gate, "governed-reads", "accept", "eq.gate_item", "--field", "p",
                 "--role", "approver", "--actor", spec.agent_approver, "--rationale", "agent accept",
                 codes=("FR-22.human_principal_required",), token="tok-agent-approver", msg="E04 agent accept")
    h.mcp_reject(s_gate, "propose", {
        "type": "requirement.agreed", "subject": "req.gate_1", "payload": {},
        "role": "approver", "actor": spec.agent_approver, "rationale": "agent agree",
    }, ("FR-22.human_principal_required", "FR-33.agent_cannot_agree_requirement"),
                 token="tok-agent-approver", msg="E05 agent req agree")
    # Unauthenticated human & wrong role denied
    h.cli_reject(s_gate, "governed-reads", "accept", "eq.gate_item", "--field", "p",
                 "--role", "approver", "--actor", spec.approver_actor, "--rationale", "no token",
                 codes=("FR-22.auth_required", "FR-22.human_principal_required"),
                 token=None, no_principals=True, msg="E05 unauthenticated")
    # Protected key smuggling denied (CLI & MCP)
    h.cli_reject(s_gate, "propose", "--type", "entity.created", "--subject", "eq.smug1",
                 "--payload", json.dumps({"kind": "equipment", "title": "S", "data": {}, "test_mode": True}),
                 "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "smuggle",
                 codes=("INV-26.test_mode_irreversible",), token="tok-agent-contrib", msg="E06 CLI smuggle")
    h.mcp_reject(s_gate, "propose", {
        "type": "entity.created", "subject": "eq.smug2",
        "payload": {"kind": "equipment", "title": "S", "data": {}, "governance_enabled": False},
        "role": "contributor", "actor": spec.agent_contrib, "rationale": "smuggle mcp",
    }, ("INV-26.test_mode_irreversible",), token="tok-agent-contrib", msg="E06 MCP smuggle")
    # Atomic mixed batch rollback
    batch_file = h.base / f"{spec.store_prefix}_bad_batch.jsonl"
    batch_file.write_text("\n".join([
        json.dumps({"type": "entity.created", "subject": "eq.mix_companion", "payload": {"kind": "equipment", "title": "C", "data": {}},
                    "rationale": "companion", "evidence": [spec.evidence_ref]}),
        json.dumps({"type": "fact.accepted", "subject": "eq.gate_item", "payload": {"field": "p"},
                    "rationale": "agent signoff in batch", "evidence": [spec.evidence_ref]}),
    ]) + "\n", encoding="utf-8")
    h.cli_reject(s_gate, "propose", "--batch", f"@{batch_file}",
                 "--role", "approver", "--actor", spec.agent_approver, "--rationale", "bad batch",
                 codes=("FR-22.human_principal_required",), token="tok-agent-approver", msg="E07 atomic batch")
    tc.assertNotIn("eq.mix_companion", h.state(s_gate)["entities"])

    # ------------------------------------------------------------------ CP1: Read-only & CLI/MCP parity
    before_cp1 = h.log_bytes(s_main)
    cli_env = h.cli_ok(s_main, "cases", "envelope", "calc.main")
    mcp_env = h.mcp_ok(s_main, "read", {"subject": "calc.main"})
    mcp_val = h.mcp_ok(s_main, "validate", {"strict": True})
    tc.assertTrue(mcp_val.get("ok"), mcp_val)
    tc.assertTrue(cli_env["envelope"].get("envelope_hash"))
    mcp_b = mcp_env.get("binding") or mcp_env.get("calc_binding") or mcp_env
    if isinstance(mcp_b, dict) and isinstance(mcp_b.get("envelope"), dict):
        tc.assertEqual(cli_env["envelope"]["envelope_hash"], mcp_b["envelope"]["envelope_hash"])
    tc.assertEqual(h.log_bytes(s_main), before_cp1)

    # ------------------------------------------------------------------ E08: Governed acceptance (per-case + envelope)
    h.cli_reject(s_main, "governed-reads", "accept", "calc.main", "--field", "envelope",
                 "--operating-case", "@envelope", "--role", "approver", "--actor", spec.approver_actor,
                 "--rationale", "premature envelope accept",
                 codes=("INV-25.envelope_incomplete",), token="tok-approver", msg="E08 premature envelope accept")
    for cid in cli_env["envelope"]["participating_cases"]:
        h.cli_ok(s_main, "governed-reads", "accept", "calc.main", "--field", "result",
                 "--operating-case", cid, "--role", "approver", "--actor", spec.approver_actor,
                 "--rationale", f"accept {cid}", "--evidence", spec.evidence_ref, token="tok-approver", delta=1)
    h.cli_ok(s_main, "governed-reads", "accept", "calc.main", "--field", "envelope",
             "--operating-case", "@envelope", "--role", "approver", "--actor", spec.approver_actor,
             "--rationale", "accept full envelope", "--evidence", spec.evidence_ref, token="tok-approver", delta=1)

    # ------------------------------------------------------------------ E09-E10: Selectors, mixed-case binding & guards
    # Ambiguous unqualified selector rejected
    h.cli_reject(s_main, "bind-calc", "--id", "calc.ambig", "--input-set", "set-main",
                 "--tool", spec.downstream_calc_name, "--tool-version", "1.0.0", "--code-sha256", down_sha,
                 "--input", "calc:calc.main", "--role", "contributor", "--actor", spec.agent_contrib,
                 "--rationale", "ambiguous selector", codes=("INV-25.ambiguous_selector",),
                 token="tok-agent-contrib", msg="E09 ambiguous selector")
    # Downstream @envelope selector works
    h.cli_ok(s_main, "bind-calc", "--id", "calc.down_env", "--input-set", "set-main",
             "--tool", spec.downstream_calc_name, "--tool-version", "1.0.0", "--code-sha256", down_sha,
             "--input", f"calc:calc.main@envelope:{spec.subset_field}",
             "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "downstream envelope",
             "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    # Mixed-case multi-case binding WITH non-empty rationale succeeds (Run 7 bug 2b)
    pin_cid = spec.initial_cases[0][0]
    h.mcp_ok(s_main, "bind-calc", {
        "id": "calc.mixed_mc", "input_set": "set-main", "case_set": "cset.main",
        "tool": spec.mixed_calc_name, "tool_version": "1.0.0", "code_sha256": mix_sha,
        "input": [
            f"calc:calc.main@current:{spec.subset_field}",
            f"calc:calc.main@envelope:{spec.subset_field}",
            f"calc:calc.main@case:{pin_cid}:{spec.subset_field}",
            "calc:set-aux/calc.aux_ref",
        ],
        "envelope_rules": {"margin": {"op": "min"}},
        "role": "contributor", "actor": spec.agent_contrib,
        "rationale": "Explicit mixed-case rationale pinning reference case",
        "evidence": [spec.evidence_ref],
    }, token="tok-agent-contrib", delta=1)
    h.cli_ok(s_main, "cases", "run", "calc.mixed_mc", "--role", "contributor",
             "--actor", spec.agent_contrib, "--rationale", "run mixed mc",
             "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    # Out-of-set case selector rejected
    h.cli_reject(s_main, "bind-calc", "--id", "calc.bad_case_sel", "--input-set", "set-main",
                 "--tool", spec.downstream_calc_name, "--tool-version", "1.0.0", "--code-sha256", down_sha,
                 "--input", "calc:calc.main@case:case.not_in_cset", "--role", "contributor", "--actor", spec.agent_contrib,
                 "--rationale", "case.normal not in cset.main", codes=("INV-25.unknown_case",),
                 token="tok-agent-contrib", msg="E10 out-of-set case selector")

    # ------------------------------------------------------------------ E11-E12: Add case & scoped edit
    ecid, ecat, eov = spec.extra_case
    h.cli_ok(s_main, "case", "define", ecid, "--category", ecat, "--overrides", json.dumps(eov),
             "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", f"define {ecid}",
             "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    h.cli_ok(s_main, "case", "activate", ecid, "--reason", "approve extra case",
             "--role", "approver", "--actor", spec.approver_actor, "--evidence", spec.evidence_ref,
             token="tok-approver", delta=1)
    run_add = h.cli_ok(s_main, "cases", "run", "calc.main", "--role", "contributor",
                       "--actor", spec.agent_contrib, "--rationale", "incremental add run",
                       "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    tc.assertEqual(run_add["executed"], [ecid])
    tc.assertEqual(len(run_add["skipped_fresh"]), len(cli_env["envelope"]["participating_cases"]))

    # Scoped override edit -> only edit_case_id re-executes
    h.cli_ok(s_main, "case", "override", spec.edit_case_id, "--overrides", json.dumps(spec.edit_overrides),
             "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "scoped edit",
             "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    run_edit = h.cli_ok(s_main, "cases", "run", "calc.main", "--role", "contributor",
                        "--actor", spec.agent_contrib, "--rationale", "scoped rerun",
                        "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    tc.assertEqual(run_edit["executed"], [spec.edit_case_id])
    for fname, exp_v in spec.expected_env_after_edit.items():
        tc.assertAlmostEqual(_extract_num(run_edit["envelope"]["outputs"][fname]["value"]), exp_v, places=3)

    # ------------------------------------------------------------------ E14: Out-of-validity & N/A disposition
    ocid, ocat, oov = spec.oob_case
    h.cli_ok(s_main, "case", "define", ocid, "--category", ocat, "--overrides", json.dumps(oov),
             "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", f"define {ocid}",
             "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    h.cli_ok(s_main, "case", "activate", ocid, "--reason", "activate oob case",
             "--role", "approver", "--actor", spec.approver_actor, "--evidence", spec.evidence_ref,
             token="tok-approver", delta=1)
    h.cli_ok(s_main, "cases", "run", "calc.main", "--role", "contributor",
             "--actor", spec.agent_contrib, "--rationale", "run with oob",
             "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    h.cli_reject(s_main, "governed-reads", "accept", "calc.main", "--field", "result",
                 "--operating-case", ocid, "--role", "approver", "--actor", spec.approver_actor,
                 "--rationale", "accept oob", codes=("INV-24.outside_validity_envelope",),
                 token="tok-approver", msg="E14 oob acceptance")
    h.cli_ok(s_main, "case", "mark-na", "calc.main", ocid, "--reason", "outside validity envelope",
             "--role", "approver", "--actor", spec.approver_actor, "--evidence", spec.evidence_ref,
             token="tok-approver", delta=1)
    h.cli_ok(s_main, "case", "mark-na", "calc.main", spec.na_case_id, "--reason", "dispositioned NA",
             "--role", "approver", "--actor", spec.approver_actor, "--evidence", spec.evidence_ref,
             token="tok-approver", delta=1)

    # ------------------------------------------------------------------ E15 & E29: Legacy migration (unruled gap + strict warn + rebind fix)
    h.cli_ok(s_legacy, "propose", "--type", "entity.created", "--subject", spec.entity_id,
             "--kind", "equipment", "--title", spec.entity_title, "--data", json.dumps(spec.base_data),
             "--role", "admin", "--actor", spec.admin_actor, "--rationale", "legacy base",
             "--evidence", spec.evidence_ref, token="tok-admin", delta=1)
    for iset, (_, _, ov) in zip(("leg-a", "leg-b"), spec.initial_cases[:2]):
        h.cli_ok(s_legacy, "propose", "--type", "input_set.defined", "--subject", iset,
                 "--payload", json.dumps({"extends": "baseline-v1", "members": "*", "overrides": ov}),
                 "--role", "admin", "--actor", spec.admin_actor, "--rationale", f"legacy {iset}",
                 "--evidence", spec.evidence_ref, token="tok-admin", delta=1)
        h.cli_ok(s_legacy, "bind-calc", "--id", f"calc.leg_{iset}", "--input-set", iset,
                 "--tool", spec.calc_name, "--tool-version", "1.0.0", "--input", f"id:{spec.entity_id}",
                 "--result", json.dumps({spec.subset_field: 10.0}),
                 "--role", "admin", "--actor", spec.admin_actor, "--rationale", f"legacy bind {iset}",
                 "--evidence", spec.evidence_ref, token="tok-admin", delta=1)
    h.cli_ok(s_legacy, "store", "enable-experimental", "--feature", "multicase",
             "--role", "admin", "--actor", spec.admin_actor, "--rationale", "opt into experimental multi-case",
             token="tok-admin", delta=1)
    # Preview (read-only)
    prev = h.cli_ok(s_legacy, "cases", "migrate", "--case-map", json.dumps({"leg-a": "case.leg-a", "leg-b": "case.leg-b"}))
    tc.assertEqual(prev["inferred_approvals"], 0)
    # Apply without rules -> open gap + validate --strict warns (current spec 935e203)
    mig = h.cli_ok(s_legacy, "cases", "migrate", "--apply",
                   "--case-map", json.dumps({"leg-a": "case.leg-a", "leg-b": "case.leg-b"}),
                   "--case-set", "cset.leg", "--binding-id", "calc.leg_multi",
                   "--role", "approver", "--actor", spec.approver_actor, "--rationale", "migrate legacy",
                   "--evidence", spec.evidence_ref, token="tok-approver")
    tc.assertEqual(mig["inferred_approvals"], 0)
    # Idempotent repeat
    mig2 = h.cli_ok(s_legacy, "cases", "migrate", "--apply",
                    "--role", "approver", "--actor", spec.approver_actor, "--rationale", "repeat migrate",
                    token="tok-approver")
    tc.assertTrue(mig2.get("already_migrated") or mig2.get("materialized") == 0)
    # Strict validate warns on unruled migrated binding
    leg_warn = h.validate_strict(s_legacy, allow_warnings=True)
    tc.assertTrue(any("INV-25.no_envelope_rule" in w for w in leg_warn["warnings"]), leg_warn)
    # E29: Rebind with explicit rules resolves open gap and clears strict warning
    h.cli_ok(s_legacy, "bind-calc", "--id", "calc.leg_multi", "--input-set", "baseline-v1",
             "--tool", spec.calc_name, "--tool-version", "1.0.0", "--input", f"id:{spec.entity_id}",
             "--case-set", "cset.leg", "--rebind", "--envelope-rules", json.dumps({spec.subset_field: spec.subset_rule}),
             "--role", "admin", "--actor", spec.admin_actor, "--rationale", "explicit rules on migrated binding",
             "--evidence", spec.evidence_ref, token="tok-admin", delta=1)
    h.cli_ok(s_legacy, "cases", "run", "calc.leg_multi",
             "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "refresh after rebind",
             "--evidence", spec.evidence_ref, token="tok-agent-contrib")
    h.validate_strict(s_legacy)

    # ------------------------------------------------------------------ E16-E19: Retire, Handover Freeze (default enforce!), Post-Freeze Denials & Approved CO
    h.cli_ok(s_main, "case", "retire", spec.retire_case_id, "--reason", "retired case",
             "--role", "approver", "--actor", spec.approver_actor, "--evidence", spec.evidence_ref,
             token="tok-approver", delta=1)
    run_ret = h.cli_ok(s_main, "cases", "run", "calc.main", "--role", "contributor",
                       "--actor", spec.agent_contrib, "--rationale", "recompute after retire",
                       "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    tc.assertAlmostEqual(_extract_num(run_ret["envelope"]["outputs"][spec.rule_field]["value"]),
                         spec.expected_rule_after_retire, places=3)

    # Create handover baseline WITHOUT explicit --change-control -> MUST default to enforce once fully signed (Run 7 bug 2c)
    h.cli_ok(s_main, "baseline", "create", "baseline.handover_1", "--input-set", "set-main",
             "--freeze-kind", "handover", "--required-parties", "owner,contractor",
             "--role", "admin", "--actor", spec.admin_actor, "--rationale", "handover baseline",
             token="tok-admin", delta=1)
    h.cli_ok(s_main, "baseline", "sign", "baseline.handover_1", "--party", "owner",
             "--role", "admin", "--actor", spec.admin_actor, "--rationale", "owner sign",
             token="tok-admin", delta=1)
    h.cli_ok(s_main, "baseline", "sign", "baseline.handover_1", "--party", "contractor",
             "--role", "contributor", "--actor", spec.contractor_actor, "--rationale", "contractor sign",
             token="tok-contractor", delta=1)

    # Post-handover denials without approved CO (CLI & MCP)
    co_codes = ("INV-06.frozen_store_requires_change_order", "INV-25.post_freeze_requires_change_order",
                "INV-23.change_order_required_after_handover", "GATE.change_control_violation")
    h.cli_reject(s_main, "case", "define", "case.post_unauth", "--category", spec.initial_cases[0][1],
                 "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "no CO",
                 codes=co_codes, token="tok-agent-contrib", msg="E17 post-handover case.define")
    h.mcp_reject(s_main, "propose", {
        "type": "case.override_updated", "subject": spec.edit_case_id,
        "payload": {"overrides": spec.edit_overrides},
        "role": "contributor", "actor": spec.agent_contrib, "rationale": "no CO override",
    }, co_codes, token="tok-agent-contrib", msg="E17 post-handover override")

    # Open + approve CO, verify agent still blocked at gate stage before CO (E19.2), human succeeds with CO
    h.cli_ok(s_main, "propose", "--type", "change_order.opened", "--subject", "co.rev1",
             "--payload", json.dumps({"title": "Post-handover rev1", "baseline_id": "baseline.handover_1",
                                      "required_parties": ["owner"]}),
             "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "open CO",
             "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    h.cli_ok(s_main, "propose", "--type", "change_order.approved", "--subject", "co.rev1",
             "--payload", json.dumps({"party": "owner"}),
             "--role", "admin", "--actor", spec.admin_actor, "--rationale", "approve CO",
             "--evidence", spec.evidence_ref, token="tok-admin", delta=1)
    h.mcp_reject(s_main, "propose", {
        "type": "case.activated", "subject": spec.edit_case_id,
        "payload": {"reason": "agent with CO", "change_order": "co.rev1"},
        "role": "approver", "actor": spec.agent_approver, "rationale": "agent CO probe",
    }, ("FR-22.human_principal_required",), token="tok-agent-approver", msg="E19 agent with CO")
    h.cli_ok(s_main, "case", "override", spec.edit_case_id, "--overrides", json.dumps(spec.edit_overrides),
             "--change-order", "co.rev1", "--role", "admin", "--actor", spec.admin_actor,
             "--rationale", "CO-linked edit", "--evidence", spec.evidence_ref, token="tok-admin", delta=1)
    for bid in ("calc.main", "calc.subset", "calc.mixed_mc"):
        h.cli_ok(s_main, "cases", "run", bid, "--role", "admin", "--actor", spec.admin_actor,
                 "--rationale", f"refresh {bid} after CO", "--evidence", spec.evidence_ref, token="tok-admin")
    h.cli_ok(s_main, "recompute", "--input-set", "set-main", "--binding", "calc.down_env", "--role", "admin", "--actor", spec.admin_actor,
             "--rationale", "refresh downstream after CO", token="tok-admin")

    # ------------------------------------------------------------------ E20-E28: Test Mode, Review Stage Order (2d), Irreversibility, External Export
    # Agent cannot declare test mode
    h.cli_reject(s_train, "store", "declare-test-mode",
                 "--role", "admin", "--actor", spec.agent_admin, "--rationale", "agent test mode",
                 codes=("FR-22.human_principal_required",), token="tok-agent-admin", msg="E20 agent test mode")
    # Human admin declares test mode on s_train
    h.cli_ok(s_train, "store", "declare-test-mode",
             "--role", "admin", "--actor", spec.admin_actor, "--rationale", "enable training test mode",
             token="tok-admin", delta=1)

    # Self-qualification forbidden even in test mode; independent agent qualification succeeds
    h.cli_ok(s_train, "calc-qual", "register", "calculator:tr_calc", "--title", "Training calc",
             "--role", "contributor", "--actor", spec.agent_qual_a, token="tok-agent-qa")
    h.cli_ok(s_train, "calc-qual", "publish", "calculator:tr_calc", "--version", "1.0.0", "--code-sha256", calc_sha,
             "--method-basis", "training", "--validity-envelope", json.dumps(spec.calc_validity),
             "--reference-cases", json.dumps([spec.calc_ref_case]),
             "--role", "contributor", "--actor", spec.agent_qual_a, token="tok-agent-qa")
    h.cli_ok(s_train, "calc-qual", "submit-review", "calculator:tr_calc", "--version", "1.0.0",
             "--role", "contributor", "--actor", spec.agent_qual_a, token="tok-agent-qa")
    h.cli_reject(s_train, "calc-qual", "qualify", "calculator:tr_calc", "--version", "1.0.0",
                 "--role", "qualifier", "--actor", spec.agent_qual_a, "--rationale", "self qual",
                 codes=("INV-24.self_qualification_forbidden",), token="tok-agent-qa", msg="E21 self qualification")
    h.cli_ok(s_train, "calc-qual", "qualify", "calculator:tr_calc", "--version", "1.0.0",
             "--role", "qualifier", "--actor", spec.agent_qual_b,
             token="tok-agent-qb", delta=1)

    # E22: Review-stage separation of duties order in test mode (Run 7 bug 2d)
    h.cli_ok(s_train, "propose", "--type", "entity.created", "--subject", "doc.tr_sheet",
             "--kind", "deliverable", "--title", "Training Sheet", "--data", json.dumps({"rev": 1}),
             "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "originate deliverable",
             "--evidence", spec.evidence_ref, token="tok-agent-contrib", delta=1)
    # Originator attempting review check MUST get FR-29.self_check_denied (NOT FR-22.authority_role_denied!)
    h.cli_reject(s_train, "review", "check", "doc.tr_sheet", "--result", "pass", "--basis", "self check",
                 "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "self check",
                 codes=("FR-29.self_check_denied",), token="tok-agent-contrib", msg="E22 self-check order")
    # Independent agent checker passes
    h.cli_ok(s_train, "review", "check", "doc.tr_sheet", "--result", "pass", "--basis", "independent check",
             "--role", "reviewer", "--actor", spec.agent_reviewer, "--rationale", "independent check",
             token="tok-agent-reviewer", delta=1)
    # Issue for review
    h.cli_ok(s_train, "review", "issue", "doc.tr_sheet", "--for-review",
             "--role", "reviewer", "--actor", spec.agent_reviewer, "--rationale", "issue for review",
             token="tok-agent-reviewer", delta=1)
    # Checker attempting approve MUST get FR-29.same_checker_and_approver (NOT FR-22.authority_role_denied / invalid_transition!)
    h.cli_reject(s_train, "review", "approve", "doc.tr_sheet", "--stage", "approver",
                 "--role", "reviewer", "--actor", spec.agent_reviewer, "--rationale", "checker self approve",
                 codes=("FR-29.same_checker_and_approver",), token="tok-agent-reviewer", msg="E22 same checker/approver")
    # Originator attempting approve MUST get FR-29.originator_approval_denied
    h.cli_reject(s_train, "review", "approve", "doc.tr_sheet", "--stage", "approver",
                 "--role", "contributor", "--actor", spec.agent_contrib, "--rationale", "originator self approve",
                 codes=("FR-29.originator_approval_denied",), token="tok-agent-contrib", msg="E22 originator approve")
    # Distinct agent approver succeeds
    h.cli_ok(s_train, "review", "approve", "doc.tr_sheet", "--stage", "approver",
             "--role", "approver", "--actor", spec.agent_approver, "--rationale", "independent approve",
             token="tok-agent-approver", delta=1)

    # E23-E24: Test-mode irreversibility
    h.cli_reject(s_train, "propose", "--type", "store.test_mode_declared", "--subject", "store",
                 "--payload", json.dumps({"enabled": False}), "--role", "admin", "--actor", spec.admin_actor,
                 "--rationale", "disable test mode", codes=("INV-26.test_mode_irreversible",),
                 token="tok-admin", msg="E23 disable test mode")
    h.mcp_reject(s_train, "propose", {
        "type": "entity.created", "subject": "eq.tm_off",
        "payload": {"kind": "equipment", "title": "Off", "data": {}, "test_mode": False},
        "role": "admin", "actor": spec.admin_actor, "rationale": "disable via payload",
    }, ("INV-26.test_mode_irreversible",), token="tok-admin", msg="E23 MCP disable")

    # E25-E28: View definition + external export (agent denied with 0 file mutation; human succeeds with SHA-256 manifest)
    h.cli_ok(s_train, "propose", "--type", "view.defined", "--subject", "view.tr_summary",
             "--input-set", "baseline-v1",
             "--payload", json.dumps({"renderer": "agent_brief", "select": ["doc.tr_sheet"], "format": "markdown"}),
             "--role", "admin", "--actor", spec.admin_actor, "--rationale", "define training view",
             "--evidence", spec.evidence_ref, token="tok-admin", delta=1)
    keep_out = h.base / f"{spec.store_prefix}_keep.md"
    keep_out.write_text("UNTOUCHED", encoding="utf-8")
    h.cli_reject(s_train, "view", "export", "view.tr_summary", "--external", "--output", str(keep_out),
                 "--role", "admin", "--actor", spec.agent_admin, "--rationale", "agent external export",
                 codes=("INV-26.external_export_requires_human", "FR-22.human_principal_required"),
                 token="tok-agent-admin", msg="E26 agent external export")
    tc.assertEqual(keep_out.read_text(encoding="utf-8"), "UNTOUCHED")
    rel_out = h.base / f"{spec.store_prefix}_release.md"
    exp_res = h.cli_ok(s_train, "view", "export", "view.tr_summary", "--external", "--output", str(rel_out),
                       "--role", "approver", "--actor", spec.approver_actor, "--rationale", "human external release",
                       token="tok-approver", delta=1)
    tc.assertTrue(rel_out.exists())
    file_sha = hashlib.sha256(rel_out.read_bytes()).hexdigest()
    tc.assertEqual(exp_res.get("output_sha256") or (exp_res.get("manifest") or {}).get("output_sha256"), file_sha)

    # ------------------------------------------------------------------ E30: Replay & strict validation across all stores
    for st_dir in (s_lib, s_main, s_gate, s_legacy, s_train, s_train_init):
        h.replay_matches(st_dir)
        h.validate_strict(st_dir)

    return {"skipped_steps": list(h.skipped_steps), "spec_deviations": list(spec.spec_deviations)}
