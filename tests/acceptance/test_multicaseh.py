"""Full (non-condensed) acceptance test for burned Blind Run 8: multicaseh (Ironwood Steelworks).

Encodes Setup, every event E01 through E30, and every read-only checkpoint CP1 through CP6
across all 6 Ironwood stores (IW-LIB, IW-PLANT, IW-LEGACY, IW-GATE, IW-TRAIN, IW-TRAIN-INIT),
all 11 principals, and all 5 Ironwood calculators via real CLI (sot.py) and real stdio MCP.
Unlike older acceptance tests (multicase..multicaseg) which use the condensed _scenario_flows
helper, this test executes every step explicitly in sequence.
"""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tests.acceptance._harness import AcceptanceHarness

# ── Ironwood Steelworks Calculator Scripts (using unified top-level "inputs" contract) ──
BAGHOUSE_THERMAL_CODE = """import json, sys
req = json.load(sys.stdin)
inp = req.get("inputs") or {}
ent = next(iter(inp.values())) if inp else {}
d = ent.get("data") if isinstance(ent, dict) and isinstance(ent.get("data"), dict) else (ent if isinstance(ent, dict) else {})
def _num(v, default=0.0):
    if isinstance(v, dict):
        return float(v.get("v", v.get("value", default)))
    return float(v) if v is not None else default
def _flow_m3s(v):
    if isinstance(v, dict):
        n = float(v.get("v", v.get("value", 0.0)))
        u = str(v.get("unit") or "m3/s").strip()
        if u == "m3/min": return n / 60.0
        if u == "m3/h": return n / 3600.0
        if u == "L/s": return n / 1000.0
        return n
    return float(v or 0.0)
q = _flow_m3s(d.get("offgas_flow", 80.0))
t = _num(d.get("gas_temp", 600.0))
print(json.dumps({
    "bag_margin_k": {"v": round(520.0 - 0.5 * t - 0.2 * q, 6), "unit": "K"},
    "cooling_duty": {"v": round(q * (t - 350.0), 6), "unit": "kW"},
    "duct_flow": {"v": round(q, 6), "unit": "m3/s"},
    "id_fan_power": {"v": round(q * 4.0 + t * 0.25, 6), "unit": "kW"},
}))
"""

FAN_DRIVE_RULE_CODE = """import json, sys
req = json.load(sys.stdin)
vals = req.get("values") or list((req.get("per_case_values") or {}).values())
nums = [float(v.get("v", v.get("value", 0.0))) if isinstance(v, dict) else float(v) for v in vals]
print(json.dumps({"drive_rating_kw": {"v": round(max(nums) * 1.2 + 0.1 * min(nums), 6), "unit": "kW"}}))
"""

QUENCH_WATER_CODE = """import json, sys
req = json.load(sys.stdin)
inp = req.get("inputs") or {}
def _extract_duty(obj):
    if isinstance(obj, (int, float)): return float(obj)
    if isinstance(obj, dict):
        raw_v = obj.get("v", obj.get("value"))
        if isinstance(raw_v, (int, float)):
            u = str(obj.get("unit") or "kW")
            return float(raw_v) * 1000.0 if u == "MW" else float(raw_v)
        for k in ("cooling_duty", "value", "result", "outputs"):
            if k in obj:
                r = _extract_duty(obj[k])
                if r is not None: return r
        for v in obj.values():
            r = _extract_duty(v)
            if r is not None: return r
    return None
duty = _extract_duty(inp) or 0.0
print(json.dumps({"spray_lps": {"v": round(duty * 0.0005, 6), "unit": "L/s"}}))
"""

CLOTH_MARGIN_CODE = """import json, sys
req = json.load(sys.stdin)
inp = req.get("inputs") or {}
vals = []
for v in inp.values():
    if isinstance(v, dict):
        inner = v.get("value", v.get("result", v))
        if isinstance(inner, dict) and ("v" in inner or "value" in inner):
            vals.append(float(inner.get("v", inner.get("value", 0.0))))
        elif isinstance(inner, dict) and "bag_margin_k" in inner:
            bm = inner["bag_margin_k"]
            vals.append(float(bm.get("v", bm) if isinstance(bm, dict) else bm))
        elif isinstance(inner, (int, float)):
            vals.append(float(inner))
    elif isinstance(v, (int, float)):
        vals.append(float(v))
while len(vals) < 3:
    vals.append(204.0)
curr, worst, base = vals[0], vals[1], vals[2]
print(json.dumps({"net_margin_k": {"v": round(curr + 0.25 * worst + 0.1 * base - 20.0, 6), "unit": "K"}}))
"""

TRAIN_POWER_SUM_CODE = """import json, sys
req = json.load(sys.stdin)
inp = req.get("inputs") or {}
nums = []
for v in inp.values():
    cases = v.get("cases") if isinstance(v, dict) else None
    if isinstance(cases, dict):
        for cv in cases.values():
            res = cv.get("result", cv) if isinstance(cv, dict) else cv
            fp = res.get("id_fan_power", res) if isinstance(res, dict) else res
            if isinstance(fp, dict):
                nums.append(float(fp.get("v", fp.get("value", 0.0))))
            elif isinstance(fp, (int, float)):
                nums.append(float(fp))
print(json.dumps({"case_count": len(nums), "total_fan_kw": {"v": round(sum(nums), 6), "unit": "kW"}}))
"""


class TestAcceptanceMulticaseH(unittest.TestCase):
    """Full step-by-step Ironwood Steelworks (Blind Run 8) acceptance test."""

    def _ev_id(self, doc):
        if isinstance(doc, dict):
            if "events" in doc and doc["events"]:
                return doc["events"][0].get("event_id") or doc["events"][0].get("id")
            if "event" in doc and isinstance(doc["event"], dict):
                return doc["event"].get("event_id") or doc["event"].get("id")
            return doc.get("event_id") or doc.get("id")
        return None

    def _snapshot_logs(self, h, stores):
        snap = {}
        for name, st in stores.items():
            b = h.log_bytes(st)
            snap[name] = (h.event_count(st), hashlib.sha256(b).hexdigest())
        return snap

    def _assert_checkpoint_readonly(self, h, stores, before, label):
        after = self._snapshot_logs(h, stores)
        self.assertEqual(after, before, f"Checkpoint {label} mutated store event log(s)!")

    def test_ironwood_steelworks_full_run8_e01_to_e30(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            h = AcceptanceHarness(self, td)
            try:
                # ── Principals (all 11 Ironwood principals) ──
                h.write_principals({
                    "tok-marta": {
                        "principal_id": "human:marta.kowalski", "actor": "marta.kowalski",
                        "principal_type": "human", "party": "owner",
                        "roles": ["admin", "approver", "reviewer", "qualifier", "contributor", "engineer"],
                    },
                    "tok-grant": {
                        "principal_id": "human:grant.mercer", "actor": "grant.mercer",
                        "principal_type": "human",
                        "roles": ["approver", "reviewer", "contributor", "engineer"],
                    },
                    "tok-meera": {
                        "principal_id": "human:meera.patel", "actor": "meera.patel",
                        "principal_type": "human",
                        "roles": ["qualifier", "reviewer", "contributor"],
                    },
                    "tok-tobias": {
                        "principal_id": "human:tobias.brandt", "actor": "tobias.brandt",
                        "principal_type": "human",
                        "roles": ["reviewer", "contributor"],
                    },
                    "tok-carlos": {
                        "principal_id": "human:carlos.mendez", "actor": "carlos.mendez",
                        "principal_type": "human", "party": "contractor",
                        "roles": ["contributor"],
                    },
                    "tok-ash": {
                        "principal_id": "agent:ash", "actor": "ash",
                        "principal_type": "agent", "roles": ["contributor"],
                    },
                    "tok-balsa": {
                        "principal_id": "agent:balsa", "actor": "balsa",
                        "principal_type": "agent", "roles": ["approver", "contributor"],
                    },
                    "tok-slate": {
                        "principal_id": "agent:slate", "actor": "slate",
                        "principal_type": "agent", "roles": ["reviewer", "contributor"],
                    },
                    "tok-plover": {
                        "principal_id": "agent:plover", "actor": "plover",
                        "principal_type": "agent", "roles": ["qualifier", "contributor"],
                    },
                    "tok-curlew": {
                        "principal_id": "agent:curlew", "actor": "curlew",
                        "principal_type": "agent", "roles": ["qualifier", "contributor"],
                    },
                    "tok-kestrel": {
                        "principal_id": "agent:kestrel", "actor": "kestrel",
                        "principal_type": "agent", "roles": ["admin", "contributor"],
                    },
                })

                # ══════════════════════════════════════════════════════════════
                # SETUP — 2038-02-14T08:00:00Z (6 stores, 5 calculators, seeds)
                # ══════════════════════════════════════════════════════════════
                iw_lib = base / "IW-LIB"
                iw_plant = base / "IW-PLANT"
                iw_legacy = base / "IW-LEGACY"
                iw_gate = base / "IW-GATE"
                iw_train = base / "IW-TRAIN"
                iw_train_init = base / "IW-TRAIN-INIT"
                all_stores = {
                    "IW-LIB": iw_lib, "IW-PLANT": iw_plant, "IW-LEGACY": iw_legacy,
                    "IW-GATE": iw_gate, "IW-TRAIN": iw_train, "IW-TRAIN-INIT": iw_train_init,
                }

                # Setup.1: Initialize all 6 stores (IW-GATE without governance_enabled; IW-TRAIN-INIT with --test-mode)
                h.init_v3_store(iw_lib, "IW-LIB", admin_token="tok-marta", admin_actor="marta.kowalski", with_cases=False)
                h.init_v3_store(iw_plant, "IW-PLANT", admin_token="tok-marta", admin_actor="marta.kowalski")
                h.init_v3_store(iw_gate, "IW-GATE", admin_token="tok-marta", admin_actor="marta.kowalski", with_governance=False, with_cases=False)
                h.init_v3_store(iw_train, "IW-TRAIN", admin_token="tok-marta", admin_actor="marta.kowalski")
                h.init_v3_store(iw_train_init, "IW-TRAIN-INIT", admin_token="tok-marta", admin_actor="marta.kowalski", test_mode=True)
                h.init_v3_store(iw_legacy, "IW-LEGACY", admin_token="tok-marta", admin_actor="marta.kowalski", with_cases=False)

                # Input sets across IW-PLANT, IW-LEGACY, IW-TRAIN
                for st, sets in [
                    (iw_plant, ["set-b6", "set-sizing", "set-duct-a", "set-duct-b"]),
                    (iw_legacy, ["stage-melt", "stage-refine", "stage-idle", "set-b2-sz"]),
                    (iw_train, ["set-tr"]),
                ]:
                    for iset in sets:
                        h.cli_ok(
                            st, "propose", "--type", "input_set.defined", "--subject", iset,
                            "--payload", json.dumps({"title": iset}),
                            "--role", "admin", "--actor", "marta.kowalski", "--rationale", f"define {iset}",
                            "--evidence", "note:IW-EAF-88", token="tok-marta",
                        )

                # Setup.2: Write, register, publish, submit-review, and qualify 5 calculators in IW-LIB (+ draft_fan_rule)
                calc_specs = {
                    "baghouse_thermal": (BAGHOUSE_THERMAL_CODE, {"offgas_flow": {"min": 30, "max": 150, "unit": "m3/s"}, "gas_temp": {"min": 400, "max": 800, "unit": "K"}}, {"bag_margin_k": 204.0, "cooling_duty": 20000.0, "duct_flow": 80.0, "id_fan_power": 470.0}),
                    "fan_drive_rule": (FAN_DRIVE_RULE_CODE, {"id_fan_power": {"min": 0, "max": 2000}}, {"drive_rating_kw": 750.0}),
                    "quench_water": (QUENCH_WATER_CODE, {"cooling_duty": {"min": 0, "max": 100000}}, {"spray_lps": 10.0}),
                    "cloth_margin": (CLOTH_MARGIN_CODE, {"curr_margin": {"min": 0, "max": 400}}, {"net_margin_k": 240.9}),
                    "train_power_sum": (TRAIN_POWER_SUM_CODE, {"id_fan_power": {"min": 0, "max": 2000}}, {"case_count": 2, "total_fan_kw": 1000.0}),
                }
                shas = {}
                for cname, (code, venv, ref_exp) in calc_specs.items():
                    for st in (iw_lib, iw_plant, iw_legacy, iw_gate, iw_train, iw_train_init):
                        _, sha = h.write_calc(st, cname, code)
                    shas[cname] = sha
                    cid = f"calculator:{cname}"
                    h.cli_ok(iw_lib, "calc-qual", "register", cid, "--title", cid, "--role", "contributor", "--actor", "carlos.mendez", token="tok-carlos")
                    h.cli_ok(
                        iw_lib, "calc-qual", "publish", cid, "--version", "1.0.0", "--code-sha256", sha,
                        "--method-basis", "Ironwood EAF off-gas thermal model IW-B6",
                        "--validity-envelope", json.dumps(venv),
                        "--reference-cases", json.dumps([{"name": "ref", "inputs": {"offgas_flow": 80}, "expected": ref_exp, "passed": True}]),
                        "--role", "contributor", "--actor", "carlos.mendez", token="tok-carlos",
                    )
                    h.cli_ok(iw_lib, "calc-qual", "submit-review", cid, "--version", "1.0.0", "--role", "contributor", "--actor", "carlos.mendez", token="tok-carlos")
                    h.cli_ok(iw_lib, "calc-qual", "qualify", cid, "--version", "1.0.0", "--role", "qualifier", "--actor", "meera.patel", token="tok-meera")

                # Draft calculator in IW-LIB (not qualified)
                h.cli_ok(iw_lib, "calc-qual", "register", "calculator:draft_fan_rule", "--title", "Draft Fan Rule", "--role", "contributor", "--actor", "carlos.mendez", token="tok-carlos")
                h.cli_ok(
                    iw_lib, "calc-qual", "publish", "calculator:draft_fan_rule", "--version", "1.0.0", "--code-sha256", shas["fan_drive_rule"],
                    "--method-basis", "Draft rule",
                    "--validity-envelope", json.dumps({"id_fan_power": {"min": 0, "max": 2000}}),
                    "--reference-cases", json.dumps([{"name": "ref", "inputs": {"values": [300, 600]}, "expected": {"drive_rating_kw": 750}, "passed": True}]),
                    "--role", "contributor", "--actor", "carlos.mendez", token="tok-carlos",
                )

                lib_id = json.loads((iw_lib / "manifest.json").read_text(encoding="utf-8"))["store_id"]
                for cname in calc_specs:
                    h.cli_ok(
                        iw_plant, "calc-qual", "adopt", f"calculator:{cname}", "--version", "1.0.0",
                        "--library-path", str(iw_lib), "--library-store-id", lib_id,
                        "--role", "approver", "--actor", "grant.mercer", "--rationale", f"adopt {cname}",
                        token="tok-grant",
                    )

                # Setup.3: eq.baghouse_b6 in IW-PLANT and IW-TRAIN; Marta accepts all 4 fields; policy locked_fields & allowed_categories
                b6_data = {
                    "offgas_flow": {"v": 80.0, "unit": "m3/s"},
                    "gas_temp": {"v": 600.0, "unit": "K"},
                    "cloth_media": "ptfe-membrane",
                    "fan_vendor": "Redwood Industrial Fans",
                }
                for st in (iw_plant, iw_train):
                    h.cli_ok(
                        st, "propose", "--type", "entity.created", "--subject", "eq.baghouse_b6",
                        "--kind", "equipment", "--title", "Baghouse Train B-6",
                        "--data", json.dumps(b6_data),
                        "--role", "contributor", "--actor", "ash", "--rationale", "seed baghouse B-6",
                        "--evidence", "note:IW-EAF-88", token="tok-ash",
                    )
                    for f in ("offgas_flow", "gas_temp", "cloth_media", "fan_vendor"):
                        h.cli_ok(
                            st, "governed-reads", "accept", "eq.baghouse_b6", "--field", f,
                            "--role", "approver", "--actor", "marta.kowalski", "--rationale", f"accept {f}",
                            "--evidence", "note:IW-EAF-88", token="tok-marta",
                        )

                h.cli_ok(
                    iw_plant, "propose", "--type", "policy.updated", "--subject", "policy",
                    "--payload", json.dumps({
                        "policy": {
                            "operating_cases": {
                                "locked_fields": ["eq.baghouse_b6.cloth_media"],
                                "allowed_categories": ["melting", "refining", "tapping"],
                            }
                        }
                    }),
                    "--role", "admin", "--actor", "marta.kowalski", "--rationale", "set case policy",
                    "--evidence", "note:IW-EAF-88", token="tok-marta",
                )

                # Setup.4: eq.duct_a, eq.duct_b + calc.duct_a, calc.duct_b in IW-PLANT
                for eid, iset, cid, qv, tv in [
                    ("eq.duct_a", "set-duct-a", "calc.duct_a", 40.0, 520.0),
                    ("eq.duct_b", "set-duct-b", "calc.duct_b", 50.0, 560.0),
                ]:
                    h.cli_ok(
                        iw_plant, "propose", "--type", "entity.created", "--subject", eid,
                        "--kind", "equipment", "--title", eid,
                        "--data", json.dumps({"offgas_flow": {"v": qv, "unit": "m3/s"}, "gas_temp": {"v": tv, "unit": "K"}}),
                        "--role", "contributor", "--actor", "ash", "--rationale", f"seed {eid}",
                        "--evidence", "note:IW-EAF-88", token="tok-ash",
                    )
                    for f in ("offgas_flow", "gas_temp"):
                        h.cli_ok(
                            iw_plant, "governed-reads", "accept", eid, "--field", f,
                            "--role", "approver", "--actor", "grant.mercer", "--rationale", f"accept {eid}.{f}",
                            token="tok-grant",
                        )
                    h.cli_ok(
                        iw_plant, "bind-calc", "--id", cid, "-s", iset,
                        "--tool", "baghouse_thermal", "--tool-version", "1.0.0",
                        "--calculator-id", "calculator:baghouse_thermal", "--calculator-version", "1.0.0",
                        "--code-sha256", shas["baghouse_thermal"], "--input", f"id:{eid}",
                        "--role", "contributor", "--actor", "ash", "--rationale", f"bind {cid}",
                        token="tok-ash",
                    )
                    h.cli_ok(
                        iw_plant, "recompute", "-s", iset, "--binding", cid,
                        "--role", "contributor", "--actor", "ash", "--rationale", f"run {cid}",
                        token="tok-ash",
                    )
                    h.cli_ok(
                        iw_plant, "governed-reads", "accept", cid, "--field", "result",
                        "--role", "approver", "--actor", "grant.mercer", "--rationale", f"accept {cid}",
                        token="tok-grant",
                    )

                # Setup.5: IW-GATE governance subjects
                h.cli_ok(
                    iw_gate, "propose", "--type", "entity.created", "--subject", "eq.gate_damper",
                    "--kind", "equipment", "--title", "Gate Damper",
                    "--data", json.dumps({"design_temp": {"v": 750.0, "unit": "K"}}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "seed damper",
                    "--evidence", "note:IW-EAF-88", token="tok-ash",
                )
                h.cli_ok(
                    iw_gate, "propose", "--type", "entity.created", "--subject", "review.gate_ga",
                    "--payload", json.dumps({
                        "kind": "deliverable", "title": "Gate GA Review",
                        "data": {"assumptions": [{"key": "ambient", "text": "Ambient air 300 K"}]},
                    }),
                    "--role", "contributor", "--actor", "ash", "--rationale", "seed review deliverable",
                    "--evidence", "note:IW-EAF-88", token="tok-ash",
                )
                h.cli_ok(iw_gate, "calc-qual", "register", "calculator:gate_quench", "--title", "Gate Quench", "--role", "contributor", "--actor", "carlos.mendez", token="tok-carlos")
                h.cli_ok(
                    iw_gate, "calc-qual", "publish", "calculator:gate_quench", "--version", "1.0.0", "--code-sha256", shas["quench_water"],
                    "--method-basis", "Gate quench", "--validity-envelope", json.dumps({"cooling_duty": {"min": 0, "max": 100000}}),
                    "--reference-cases", json.dumps([{"name": "ref", "inputs": {"cooling_duty": 20000}, "expected": {"spray_lps": 10}, "passed": True}]),
                    "--role", "contributor", "--actor", "carlos.mendez", token="tok-carlos",
                )
                h.cli_ok(iw_gate, "calc-qual", "submit-review", "calculator:gate_quench", "--version", "1.0.0", "--role", "contributor", "--actor", "carlos.mendez", token="tok-carlos")

                h.cli_ok(iw_gate, "calc-qual", "register", "calculator:gate_active", "--title", "Gate Active", "--role", "contributor", "--actor", "carlos.mendez", token="tok-carlos")
                h.cli_ok(
                    iw_gate, "calc-qual", "publish", "calculator:gate_active", "--version", "1.0.0", "--code-sha256", shas["quench_water"],
                    "--method-basis", "Gate active", "--validity-envelope", json.dumps({"cooling_duty": {"min": 0, "max": 100000}}),
                    "--reference-cases", json.dumps([{"name": "ref", "inputs": {"cooling_duty": 20000}, "expected": {"spray_lps": 10}, "passed": True}]),
                    "--role", "contributor", "--actor", "carlos.mendez", token="tok-carlos",
                )
                h.cli_ok(iw_gate, "calc-qual", "submit-review", "calculator:gate_active", "--version", "1.0.0", "--role", "contributor", "--actor", "carlos.mendez", token="tok-carlos")
                h.cli_ok(iw_gate, "calc-qual", "qualify", "calculator:gate_active", "--version", "1.0.0", "--role", "qualifier", "--actor", "meera.patel", token="tok-meera")

                # Conditional approval, waiver, baseline, change_order, requirement, finding in IW-GATE
                gate_cond = h.cli_ok(
                    iw_gate, "propose", "--type", "approval.recorded", "--subject", "eq.gate_damper",
                    "--payload", json.dumps({"decision": "approved_with_conditions", "conditions": ["Verify damper actuator fail-open time"]}),
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "conditional approval",
                    "--evidence", "note:IW-EAF-88", token="tok-grant",
                )
                gate_cond_id = self._ev_id(gate_cond)
                h.cli_ok(
                    iw_gate, "propose", "--type", "waiver.granted", "--subject", "eq.gate_damper",
                    "--payload", json.dumps({"waiver_id": "waiver.gate_open", "reason": "Temporary damper waiver", "expires": "2039-01-01"}),
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "grant waiver",
                    "--evidence", "note:IW-EAF-88", token="tok-grant",
                )
                h.cli_ok(
                    iw_gate, "baseline", "create", "baseline.gate_freeze", "--title", "Gate Freeze",
                    "--required-parties", "contractor,owner",
                    "--role", "admin", "--actor", "marta.kowalski", "--rationale", "create gate baseline",
                    token="tok-marta",
                )
                h.cli_ok(
                    iw_gate, "change-order", "open", "change_order.gate_co", "--title", "Gate CO",
                    "--baseline", "baseline.gate_freeze",
                    "--role", "contributor", "--actor", "ash", "--rationale", "open gate CO",
                    token="tok-ash",
                )
                h.cli_ok(
                    iw_gate, "propose", "--type", "requirement.defined", "--subject", "req.gate_margin",
                    "--payload", json.dumps({"title": "Min thermal margin", "statement": "bag_margin_k >= 120 K", "data": {"acceptance_criterion": "bag_margin_k >= 120 K", "parameters": {"min_margin_k": 120}, "verification_method": "analysis"}}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "capture requirement",
                    "--evidence", "note:IW-EAF-88", token="tok-ash",
                )
                h.cli_ok(
                    iw_gate, "propose", "--type", "entity.created", "--subject", "finding.gate_baffle",
                    "--payload", json.dumps({"kind": "finding", "title": "Baffle wear finding", "data": {"severity": "medium", "target": "eq.gate_damper"}}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "record finding",
                    "--evidence", "note:IW-EAF-88", token="tok-ash",
                )

                # Setup.6: IW-LEGACY with 3 per-stage legacy calcs (stage-melt, stage-refine, stage-idle)
                for cname in ("baghouse_thermal", "quench_water"):
                    h.cli_ok(
                        iw_legacy, "calc-qual", "adopt", f"calculator:{cname}", "--version", "1.0.0",
                        "--library-path", str(iw_lib), "--library-store-id", lib_id,
                        "--role", "approver", "--actor", "grant.mercer", "--rationale", f"adopt {cname} to legacy",
                        token="tok-grant",
                    )
                h.cli_ok(
                    iw_legacy, "propose", "--type", "entity.created", "--subject", "eq.baghouse_b2",
                    "--kind", "equipment", "--title", "Legacy Baghouse B-2",
                    "--data", json.dumps({"offgas_flow": {"v": 60.0, "unit": "m3/s"}, "gas_temp": {"v": 580.0, "unit": "K"}}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "seed B-2",
                    "--evidence", "note:IW-EAF-88", token="tok-ash",
                )
                for f in ("offgas_flow", "gas_temp"):
                    h.cli_ok(
                        iw_legacy, "governed-reads", "accept", "eq.baghouse_b2", "--field", f,
                        "--role", "approver", "--actor", "grant.mercer", "--rationale", f"accept B-2 {f}",
                        token="tok-grant",
                    )
                for bid, iset in [("calc.old_melt", "stage-melt"), ("calc.old_refine", "stage-refine"), ("calc.old_idle", "stage-idle")]:
                    h.cli_ok(
                        iw_legacy, "bind-calc", "--id", bid, "-s", iset,
                        "--tool", "baghouse_thermal", "--tool-version", "1.0.0",
                        "--calculator-id", "calculator:baghouse_thermal", "--calculator-version", "1.0.0",
                        "--code-sha256", shas["baghouse_thermal"], "--input", "id:eq.baghouse_b2",
                        "--role", "contributor", "--actor", "ash", "--rationale", f"bind {bid}",
                        token="tok-ash",
                    )
                    h.cli_ok(
                        iw_legacy, "recompute", "-s", iset, "--binding", bid,
                        "--role", "contributor", "--actor", "ash", "--rationale", f"run {bid}",
                        token="tok-ash",
                    )
                legacy_cond = h.cli_ok(
                    iw_legacy, "propose", "--type", "approval.recorded", "--subject", "calc.old_refine",
                    "--payload", json.dumps({"decision": "approved_with_conditions", "conditions": ["Verify refine damper"]}),
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "cond approve old_refine",
                    "--evidence", "note:IW-EAF-88", token="tok-grant",
                )
                legacy_cond_id = self._ev_id(legacy_cond)

                # ══════════════════════════════════════════════════════════════
                # E01 [MULTICASE] — Case definitions, mixed units, locked field, bad category, bad unit
                # ══════════════════════════════════════════════════════════════
                h.cli_ok(
                    iw_plant, "case", "define", "case.z-peak", "--category", "melting",
                    "--overrides", json.dumps({"eq.baghouse_b6": {"offgas_flow": {"value": 7200, "unit": "m3/min"}, "gas_temp": {"v": 700, "unit": "K"}}}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "E01.1 z-peak", token="tok-ash",
                )
                h.mcp_ok(
                    iw_plant, "case_define", {
                        "case_id": "case.a-peak", "category": "melting",
                        "overrides": {"eq.baghouse_b6": {"offgas_flow": {"v": 432000, "unit": "m3/h"}, "gas_temp": {"v": 700, "unit": "K"}}},
                        "role": "contributor", "actor": "ash", "rationale": "E01.2 a-peak",
                    }, token="tok-ash",
                )
                h.mcp_ok(
                    iw_plant, "case_define", {
                        "case_id": "case.m-idle", "category": "melting",
                        "overrides": {"eq.baghouse_b6": {"offgas_flow": {"v": 50000, "unit": "L/s"}, "gas_temp": {"v": 520, "unit": "K"}}},
                        "role": "contributor", "actor": "ash", "rationale": "E01.2 m-idle",
                    }, token="tok-ash",
                )
                h.mcp_ok(
                    iw_plant, "case_define", {
                        "case_id": "case.nominal", "category": "melting",
                        "overrides": {}, "role": "contributor", "actor": "ash", "rationale": "E01.2 nominal",
                    }, token="tok-ash",
                )
                h.mcp_ok(
                    iw_plant, "case_define", {
                        "case_id": "case.tap-1", "category": "tapping", "extends": "case.nominal",
                        "overrides": {"eq.baghouse_b6": {"gas_temp": {"v": 550, "unit": "K"}}},
                        "role": "contributor", "actor": "ash", "rationale": "E01.3 tap-1",
                    }, token="tok-ash",
                )
                # E01.3 CLI using --parent alias (Run 8 usability fix!)
                h.cli_ok(
                    iw_plant, "case", "define", "case.tap-2", "--category", "tapping", "--parent", "case.tap-1",
                    "--overrides", json.dumps({"eq.baghouse_b6": {"offgas_flow": {"v": 60, "unit": "m3/s"}}}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "E01.3 tap-2 via --parent", token="tok-ash",
                )
                # E01.4 locked field cloth_media -> rejected
                h.cli_reject(
                    iw_plant, "case", "define", "case.media-swap", "--category", "melting",
                    "--overrides", json.dumps({"eq.baghouse_b6": {"cloth_media": "nomex"}}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "Swap media",
                    codes=["INV-25.override_forbidden_field"], token="tok-ash",
                )
                # E01.5 bad category slag-dump -> rejected via MCP
                h.mcp_reject(
                    iw_plant, "case_define", {
                        "case_id": "case.bad-cat", "category": "slag-dump", "overrides": {},
                        "role": "contributor", "actor": "ash", "rationale": "Bad cat",
                    }, codes=["INV-25.invalid_case_category", "INV-25.unknown_category", "INV-25.invalid_category"], token="tok-ash",
                )
                # E01.6 incompatible unit bar -> rejected
                h.cli_reject(
                    iw_plant, "case", "define", "case.bad-unit", "--category", "melting",
                    "--overrides", json.dumps({"eq.baghouse_b6": {"offgas_flow": {"value": 80, "unit": "bar"}}}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "Bad unit",
                    codes=["INV-25.incompatible_override_units"], token="tok-ash",
                )

                # ══════════════════════════════════════════════════════════════
                # E02 [MULTICASE] — Cycle guards (CLI, MCP, batches), draft adopt reject, reads
                # ══════════════════════════════════════════════════════════════
                h.cli_reject(
                    iw_plant, "case", "define", "case.self-ref", "--category", "tapping", "--parent", "case.self-ref",
                    "--overrides", "{}", "--role", "contributor", "--actor", "ash", "--rationale", "Self parent",
                    codes=["INV-25.case_cycle", "INV-25.unknown_case"], token="tok-ash",
                )
                h.mcp_reject(
                    iw_plant, "propose", {
                        "type": "case.override_updated", "subject": "case.tap-1",
                        "payload": {"extends": "case.tap-2", "overrides": {}},
                        "role": "contributor", "actor": "ash", "rationale": "E02.2 cycle",
                    }, codes=["INV-25.case_cycle"], token="tok-ash",
                )
                cyc_cli = base / "cyc_cli.jsonl"
                cyc_cli.write_text("\n".join(json.dumps(x) for x in [
                    {"type": "entity.created", "subject": "eq.cyc_cli", "rationale": "comp", "payload": {"kind": "equipment", "title": "Cyc", "data": {}}},
                    {"type": "case.defined", "subject": "case.loop-a", "rationale": "a", "payload": {"category": "tapping", "extends": "case.loop-b", "overrides": {}}},
                    {"type": "case.defined", "subject": "case.loop-b", "rationale": "b", "payload": {"category": "tapping", "extends": "case.loop-a", "overrides": {}}},
                ]) + "\n", encoding="utf-8")
                h.cli_reject(
                    iw_plant, "propose", "--batch", f"@{cyc_cli}", "--role", "contributor", "--actor", "ash",
                    codes=["INV-25.case_cycle", "INV-25.unknown_case"], token="tok-ash",
                )
                h.mcp_reject(
                    iw_plant, "propose", {
                        "batch": [
                            {"type": "entity.created", "subject": "eq.cyc_mcp", "rationale": "comp", "payload": {"kind": "equipment", "title": "CycM", "data": {}}},
                            {"type": "case.override_updated", "subject": "case.nominal", "rationale": "cyc", "payload": {"extends": "case.tap-2", "overrides": {}}},
                        ],
                        "role": "contributor", "actor": "ash",
                    }, codes=["INV-25.case_cycle"], token="tok-ash",
                )
                # E02.5 adopt draft_fan_rule -> rejected
                h.cli_reject(
                    iw_plant, "calc-qual", "adopt", "calculator:draft_fan_rule", "--version", "1.0.0",
                    "--library-path", str(iw_lib), "--library-store-id", lib_id,
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "Adopt draft",
                    codes=["INV-24.cannot_adopt_unqualified"], token="tok-grant",
                )
                # E02.6 CLI & MCP reads of case.tap-2
                tap2_cli = h.cli_ok(iw_plant, "case", "show", "case.tap-2", token="tok-ash")
                tap2_mcp = h.mcp_ok(iw_plant, "case_show", {"case_id": "case.tap-2"}, token="tok-ash")
                self.assertEqual(tap2_cli.get("case_id") or tap2_cli.get("id"), tap2_mcp.get("case_id") or tap2_mcp.get("id"))

                # ══════════════════════════════════════════════════════════════
                # E03 [MULTICASE] — Case set, activation, envelope rule checks, multi-case run
                # ══════════════════════════════════════════════════════════════
                h.cli_ok(
                    iw_plant, "case-set", "define", "cset.melt", "--mode", "dynamic", "--categories", "melting",
                    "--role", "contributor", "--actor", "ash", "--rationale", "Active Train B-6 melting cases", token="tok-ash",
                )
                # E03.2 Balsa (agent) raw case.activated -> rejected
                h.mcp_reject(
                    iw_plant, "propose", {
                        "type": "case.activated", "subject": "case.z-peak",
                        "payload": {"reason": "agent activate"}, "role": "approver", "actor": "balsa", "rationale": "agent act",
                    }, codes=["FR-22.human_principal_required"], token="tok-balsa",
                )
                # E03.3 Grant activates all 6 cases
                for cid in ("case.z-peak", "case.a-peak", "case.nominal", "case.m-idle", "case.tap-1", "case.tap-2"):
                    h.cli_ok(
                        iw_plant, "case", "activate", cid, "--reason", "Approved melting basis",
                        "--role", "approver", "--actor", "grant.mercer", token="tok-grant",
                    )
                # E03.4 bind without envelope_rules -> rejected
                h.cli_reject(
                    iw_plant, "bind-calc", "--id", "calc.b6_no_rules", "-s", "set-b6",
                    "--tool", "baghouse_thermal", "--tool-version", "1.0.0",
                    "--calculator-id", "calculator:baghouse_thermal", "--calculator-version", "1.0.0",
                    "--code-sha256", shas["baghouse_thermal"], "--input", "id:eq.baghouse_b6",
                    "--case-set", "cset.melt",
                    "--role", "contributor", "--actor", "ash", "--rationale", "No rules",
                    codes=["INV-25.envelope_rule_required"], token="tok-ash",
                )
                # E03.5 empty rules -> rejected via MCP propose calc.bound
                h.mcp_reject(
                    iw_plant, "propose", {
                        "type": "calc.bound", "subject": "calc.b6_empty_rules", "input_set": "set-b6",
                        "payload": {
                            "case_set": "cset.melt", "envelope_rules": {},
                            "calculator_id": "calculator:baghouse_thermal", "calculator_version": "1.0.0",
                            "code_sha256": shas["baghouse_thermal"],
                            "engine": {"name": "baghouse_thermal", "version": "1.0.0", "code_sha256": shas["baghouse_thermal"], "path": "calcs/baghouse_thermal.py"},
                            "inputs": [{"selector": "id:eq.baghouse_b6"}],
                        },
                        "role": "contributor", "actor": "ash", "rationale": "empty",
                    }, codes=["INV-25.envelope_rule_required", "INV-25.invalid_envelope_rule"], token="tok-ash",
                )
                # E03.6 bind with unqualified draft_fan_rule -> rejected
                h.cli_reject(
                    iw_plant, "bind-calc", "--id", "calc.b6_draft_rule", "-s", "set-b6",
                    "--tool", "baghouse_thermal", "--tool-version", "1.0.0",
                    "--calculator-id", "calculator:baghouse_thermal", "--calculator-version", "1.0.0",
                    "--code-sha256", shas["baghouse_thermal"], "--input", "id:eq.baghouse_b6",
                    "--case-set", "cset.melt",
                    "--envelope-rules", json.dumps({"id_fan_power": {"op": "rule", "calculator_id": "calculator:draft_fan_rule", "calculator_version": "1.0.0", "unit": "kW"}}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "draft rule",
                    codes=["INV-24.unqualified_calculator"], token="tok-ash",
                )
                # E03.7 bind calc.b6_subset and run
                h.cli_ok(
                    iw_plant, "bind-calc", "--id", "calc.b6_subset", "-s", "set-b6",
                    "--tool", "baghouse_thermal", "--tool-version", "1.0.0",
                    "--calculator-id", "calculator:baghouse_thermal", "--calculator-version", "1.0.0",
                    "--code-sha256", shas["baghouse_thermal"], "--input", "id:eq.baghouse_b6",
                    "--case-set", "cset.melt", "--envelope-rules", json.dumps({"bag_margin_k": {"op": "min", "unit": "K"}}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "E03.7 subset", token="tok-ash",
                )
                h.cli_ok(iw_plant, "cases", "run", "calc.b6_subset", "--role", "contributor", "--actor", "ash", "--rationale", "run subset", token="tok-ash")
                # E03.8 bind calc.b6_baghouse with full explicit rules (incl op:rule fan_drive_rule) and run -> [ENV-1]
                b6_rules = {
                    "bag_margin_k": {"op": "min", "unit": "K"},
                    "cooling_duty": {"op": "max", "unit": "MW"},
                    "duct_flow": {"op": "range", "unit": "m3/s"},
                    "id_fan_power": {"op": "rule", "calculator_id": "calculator:fan_drive_rule", "calculator_version": "1.0.0", "unit": "kW"},
                }
                h.cli_ok(
                    iw_plant, "bind-calc", "--id", "calc.b6_baghouse", "-s", "set-b6",
                    "--tool", "baghouse_thermal", "--tool-version", "1.0.0",
                    "--calculator-id", "calculator:baghouse_thermal", "--calculator-version", "1.0.0",
                    "--code-sha256", shas["baghouse_thermal"], "--input", "id:eq.baghouse_b6",
                    "--case-set", "cset.melt", "--envelope-rules", json.dumps(b6_rules),
                    "--role", "contributor", "--actor", "ash", "--rationale", "E03.8 baghouse", token="tok-ash",
                )
                run_env1 = h.cli_ok(iw_plant, "cases", "run", "calc.b6_baghouse", "--role", "contributor", "--actor", "ash", "--rationale", "run ENV-1", token="tok-ash")
                self.assertAlmostEqual(run_env1["envelope"]["outputs"]["id_fan_power"]["value"]["v"], 819.0, places=3)

                # ══════════════════════════════════════════════════════════════
                # E04 [CORE] & E05 [CORE] — Direct commit-gate probes on IW-GATE
                # ══════════════════════════════════════════════════════════════
                gate_before = h.log_bytes(iw_gate)
                # E04.1..E04.7 agent sign-off attempts rejected on IW-GATE
                h.cli_reject(
                    iw_gate, "propose", "--type", "waiver.granted", "--subject", "eq.gate_damper",
                    "--payload", json.dumps({"waiver_id": "waiver.gate_agent", "reason": "agent"}),
                    "--role", "approver", "--actor", "balsa", "--rationale", "Agent waiver",
                    codes=["FR-22.human_principal_required"], token="tok-balsa",
                )
                h.mcp_reject(
                    iw_gate, "propose", {
                        "type": "waiver.closed", "subject": "waiver.gate_open", "payload": {"reason": "kestrel close"},
                        "role": "admin", "actor": "kestrel", "rationale": "Agent close",
                    }, codes=["FR-22.human_principal_required"], token="tok-kestrel",
                )
                h.cli_reject(
                    iw_gate, "propose", "--type", "review.checked", "--subject", "review.gate_ga",
                    "--payload", json.dumps({"notes": "agent check"}),
                    "--role", "reviewer", "--actor", "slate", "--rationale", "Agent check",
                    codes=["FR-22.human_principal_required"], token="tok-slate",
                )
                h.mcp_reject(
                    iw_gate, "propose", {
                        "type": "review.approved", "subject": "review.gate_ga", "payload": {"notes": "agent app"},
                        "role": "approver", "actor": "balsa", "rationale": "Agent app",
                    }, codes=["FR-22.human_principal_required"], token="tok-balsa",
                )
                h.cli_reject(
                    iw_gate, "propose", "--type", "review.issued", "--subject", "review.gate_ga",
                    "--payload", json.dumps({"notes": "agent issue"}),
                    "--role", "approver", "--actor", "balsa", "--rationale", "Agent issue",
                    codes=["FR-22.human_principal_required"], token="tok-balsa",
                )
                h.cli_reject(
                    iw_gate, "propose", "--type", "review.assumption_dispositioned", "--subject", "review.gate_ga",
                    "--payload", json.dumps({"assumption_key": "assumptions[0]", "decision": "accepted", "basis": "agent"}),
                    "--role", "approver", "--actor", "balsa", "--rationale", "Agent disp",
                    codes=["FR-22.human_principal_required"], token="tok-balsa",
                )
                h.mcp_reject(
                    iw_gate, "propose", {
                        "type": "approval.recorded", "subject": "eq.gate_damper", "payload": {"decision": "approved"},
                        "role": "approver", "actor": "balsa", "rationale": "Agent approval",
                    }, codes=["FR-22.human_principal_required"], token="tok-balsa",
                )
                h.cli_reject(
                    iw_gate, "propose", "--type", "vv.recorded", "--subject", "eq.gate_damper",
                    "--payload", json.dumps({"method": "inspection", "outcome": "pass"}),
                    "--role", "reviewer", "--actor", "slate", "--rationale", "Agent vv",
                    codes=["FR-22.human_principal_required"], token="tok-slate",
                )

                # E05.1..E05.8 additional human-only & auth probes on IW-GATE
                h.mcp_reject(
                    iw_gate, "propose", {
                        "type": "fact.accepted", "subject": "eq.gate_damper", "payload": {"field": "design_temp"},
                        "role": "admin", "actor": "kestrel", "rationale": "Agent fact",
                    }, codes=["FR-22.human_principal_required"], token="tok-kestrel",
                )
                h.cli_reject(
                    iw_gate, "propose", "--type", "baseline.signed", "--subject", "baseline.gate_freeze",
                    "--payload", json.dumps({"party": "owner"}),
                    "--role", "approver", "--actor", "balsa", "--rationale", "Agent sign",
                    codes=["FR-22.human_principal_required"], token="tok-balsa",
                )
                h.mcp_reject(
                    iw_gate, "propose", {
                        "type": "change_order.approved", "subject": "change_order.gate_co", "payload": {},
                        "role": "approver", "actor": "balsa", "rationale": "Agent CO",
                    }, codes=["FR-22.human_principal_required"], token="tok-balsa",
                )
                h.cli_reject(
                    iw_gate, "propose", "--type", "requirement.agreed", "--subject", "req.gate_margin",
                    "--payload", json.dumps({"agreed": True}),
                    "--role", "admin", "--actor", "kestrel", "--rationale", "Agent req",
                    codes=["FR-22.human_principal_required"], token="tok-kestrel",
                )
                h.mcp_reject(
                    iw_gate, "propose", {
                        "type": "finding.accepted", "subject": "finding.gate_baffle", "payload": {},
                        "role": "reviewer", "actor": "slate", "rationale": "Agent finding",
                    }, codes=["FR-22.human_principal_required"], token="tok-slate",
                )
                h.cli_reject(
                    iw_gate, "propose", "--type", "calculator.qualified", "--subject", "calculator:gate_quench",
                    "--payload", json.dumps({"version": "1.0.0"}),
                    "--role", "qualifier", "--actor", "plover", "--rationale", "Agent qual",
                    codes=["FR-22.human_principal_required"], token="tok-plover",
                )
                # E05.7 wrong human role (qualifier on fact.accepted; approver on calculator.qualified)
                h.cli_reject(
                    iw_gate, "propose", "--type", "fact.accepted", "--subject", "eq.gate_damper",
                    "--payload", json.dumps({"field": "design_temp"}),
                    "--role", "qualifier", "--actor", "meera.patel", "--rationale", "Wrong role",
                    codes=["FR-22.authority_role_denied", "GATE.role_denied", "FR-22.identity_binding"], token="tok-meera",
                )
                # E05.8 missing token & invalid token -> FR-22.auth_required
                h.mcp_reject(
                    iw_gate, "propose", {
                        "type": "approval.recorded", "subject": "eq.gate_damper", "payload": {"decision": "approved"},
                        "role": "approver", "actor": "grant.mercer", "rationale": "No token",
                    }, codes=["FR-22.auth_required"], token=None, no_principals=True,
                )
                h.cli_reject(
                    iw_gate, "propose", "--type", "approval.recorded", "--subject", "eq.gate_damper",
                    "--payload", json.dumps({"decision": "approved"}),
                    "--role", "contributor", "--actor", "carlos.mendez", "--rationale", "Bad token",
                    codes=["FR-22.auth_required"], token="tok-invalid-run8",
                )
                self.assertEqual(h.log_bytes(iw_gate), gate_before, "Refused E04-E05 writes mutated IW-GATE")
                # E05.9 Tobias Brandt (human reviewer) checks review.gate_ga -> succeeds!
                h.cli_ok(
                    iw_gate, "propose", "--type", "review.checked", "--subject", "review.gate_ga",
                    "--payload", json.dumps({"result": "pass", "basis": "Independently re-derived GA layout"}),
                    "--role", "reviewer", "--actor", "tobias.brandt", "--rationale", "Human check",
                    token="tok-tobias",
                )

                # ══════════════════════════════════════════════════════════════
                # E06 [CORE] — Protected-key smuggling probes on IW-PLANT (zero mutation)
                # ══════════════════════════════════════════════════════════════
                plant_e06_before = h.log_bytes(iw_plant)
                h.cli_reject(
                    iw_plant, "propose", "--type", "entity.revised", "--subject", "eq.baghouse_b6",
                    "--data", json.dumps({"notes": "Train B-6", "test_mode": False}),
                    "--role", "admin", "--actor", "marta.kowalski", "--rationale", "Smug 1",
                    codes=["INV-26.test_mode_irreversible", "FR-22.protected_key", "INV-26.protected_key", "FR-22.governance_irreversible"], token="tok-marta",
                )
                h.mcp_reject(
                    iw_plant, "propose", {
                        "type": "status.changed", "subject": "eq.baghouse_b6",
                        "payload": {"status": "Preliminary", "test_mode": True},
                        "role": "contributor", "actor": "ash", "rationale": "Smug 2",
                    }, codes=["INV-26.test_mode_irreversible", "FR-22.protected_key", "INV-26.protected_key", "FR-22.governance_irreversible"], token="tok-ash",
                )
                h.cli_reject(
                    iw_plant, "propose", "--type", "entity.created", "--subject", "eq.smug_cli",
                    "--payload", json.dumps({"kind": "equipment", "title": "Smug", "data": {}, "governance_enabled": False}),
                    "--role", "admin", "--actor", "marta.kowalski", "--rationale", "Smug 3",
                    codes=["INV-26.test_mode_irreversible", "FR-22.protected_key", "INV-26.protected_key", "FR-22.governance_irreversible"], token="tok-marta",
                )
                h.mcp_reject(
                    iw_plant, "propose", {
                        "type": "policy.updated", "subject": "policy",
                        "payload": {"comment": "hi", "test_mode": True},
                        "role": "admin", "actor": "marta.kowalski", "rationale": "Smug 4",
                    }, codes=["INV-26.test_mode_irreversible", "FR-22.protected_key", "INV-26.protected_key", "FR-22.governance_irreversible"], token="tok-marta",
                )
                self.assertEqual(h.log_bytes(iw_plant), plant_e06_before, "E06 protected-key probes mutated IW-PLANT")

                # ── CHECKPOINT CP1 (read only) ──
                cp1_snap = self._snapshot_logs(h, all_stores)
                env_cp1 = h.cli_ok(iw_plant, "cases", "envelope", "calc.b6_baghouse", token="tok-marta")
                self.assertIn("outputs", env_cp1["envelope"])
                self._assert_checkpoint_readonly(h, all_stores, cp1_snap, "CP1")

                # ══════════════════════════════════════════════════════════════
                # E07 [CORE] — Atomic mixed-batch rejection + valid companion batch
                # ══════════════════════════════════════════════════════════════
                h.mcp_reject(
                    iw_plant, "propose", {
                        "batch": [
                            {"type": "fact.accepted", "subject": "calc.b6_baghouse", "rationale": "a", "payload": {"field": "result", "operating_case": "case.nominal"}},
                            {"type": "entity.created", "subject": "eq.mix_first", "rationale": "b", "payload": {"kind": "equipment", "title": "M1", "data": {}}},
                        ], "role": "approver", "actor": "balsa",
                    }, codes=["FR-22.human_principal_required"], token="tok-balsa",
                )
                h.mcp_ok(
                    iw_plant, "propose", {
                        "batch": [
                            {"type": "entity.created", "subject": "eq.batch_ok1", "rationale": "ok1", "payload": {"kind": "equipment", "title": "OK1", "data": {}}},
                            {"type": "entity.created", "subject": "eq.batch_ok2", "rationale": "ok2", "payload": {"kind": "equipment", "title": "OK2", "data": {}}},
                        ], "role": "contributor", "actor": "ash",
                    }, token="tok-ash",
                )

                # ══════════════════════════════════════════════════════════════
                # E08 [CORE] — Per-field acceptance, E08.2 provisional head, E08.5 governing unaccepted
                # ══════════════════════════════════════════════════════════════
                h.cli_ok(
                    iw_plant, "propose", "--type", "entity.created", "--subject", "eq.hood_h1",
                    "--kind", "equipment", "--title", "Hood H1",
                    "--data", json.dumps({"duct_dia": {"v": 1800, "unit": "mm"}, "plate_thick": {"v": 10, "unit": "mm"}}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "E08.1 hood",
                    "--evidence", "note:IW-EAF-88", token="tok-ash",
                )
                h.cli_ok(
                    iw_plant, "governed-reads", "accept", "eq.hood_h1", "--field", "duct_dia",
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "Accept duct diameter", token="tok-grant",
                )
                # E08.2 head marks unaccepted plate_thick provisional; governing returns null/candidate-only
                hood_head = h.cli_ok(iw_plant, "read", "eq.hood_h1", "--read-mode", "head", token="tok-grant")
                self.assertIn("provisional", hood_head["result"]["governed_fields"]["plate_thick"]["statuses"])
                hood_gov = h.cli_ok(iw_plant, "read", "eq.hood_h1", "--read-mode", "governing", token="tok-grant")
                self.assertIsNone(hood_gov["result"]["governed_fields"]["plate_thick"]["value"])
                # E08.3 accept plate_thick
                h.cli_ok(
                    iw_plant, "governed-reads", "accept", "eq.hood_h1", "--field", "plate_thick",
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "Accept plate thickness", token="tok-grant",
                )
                # E08.4 accept envelope before cases -> rejected
                h.cli_reject(
                    iw_plant, "governed-reads", "accept", "calc.b6_baghouse", "--field", "envelope",
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "Premature env",
                    codes=["INV-25.envelope_incomplete", "INV-25.envelope_incomplete"], token="tok-grant",
                )
                # E08.5 accept case.z-peak -> governing read returns z-peak but null for unaccepted nominal & envelope!
                zp_a1 = self._ev_id(h.cli_ok(
                    iw_plant, "governed-reads", "accept", "calc.b6_baghouse", "--field", "result", "--operating-case", "case.z-peak",
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "ZP-A1", token="tok-grant",
                ))
                nom_gov = h.cli_ok(iw_plant, "read", "calc:calc.b6_baghouse@case:case.nominal", "--read-mode", "governing", token="tok-grant")
                self.assertIsNone(nom_gov["result"]["value"])
                self.assertIn("candidate-only", nom_gov["result"]["inline_statuses"])
                # E08.6 Tobias (reviewer, not approver) cannot accept -> rejected
                h.cli_reject(
                    iw_plant, "governed-reads", "accept", "calc.b6_baghouse", "--field", "result", "--operating-case", "case.nominal",
                    "--role", "approver", "--actor", "tobias.brandt", "--rationale", "wrong role",
                    codes=["FR-22.identity_binding", "FR-22.authority_role_denied"], token="tok-tobias",
                )
                # E08.7 Grant accepts remaining 3 cases + envelope of calc.b6_baghouse (and calc.b6_subset)
                acc_ids = {"case.z-peak": zp_a1}
                for cid in ("case.a-peak", "case.nominal", "case.m-idle"):
                    acc_ids[cid] = self._ev_id(h.cli_ok(
                        iw_plant, "governed-reads", "accept", "calc.b6_baghouse", "--field", "result", "--operating-case", cid,
                        "--role", "approver", "--actor", "grant.mercer", "--rationale", f"accept {cid}", token="tok-grant",
                    ))
                env_a1 = self._ev_id(h.cli_ok(
                    iw_plant, "governed-reads", "accept", "calc.b6_baghouse", "--field", "envelope",
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "ENV-A1", token="tok-grant",
                ))
                for cid in ("case.z-peak", "case.a-peak", "case.nominal", "case.m-idle"):
                    h.cli_ok(
                        iw_plant, "governed-reads", "accept", "calc.b6_subset", "--field", "result", "--operating-case", cid,
                        "--role", "approver", "--actor", "grant.mercer", "--rationale", f"accept subset {cid}", token="tok-grant",
                    )
                h.cli_ok(
                    iw_plant, "governed-reads", "accept", "calc.b6_subset", "--field", "envelope",
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "accept subset env", token="tok-grant",
                )

                # ══════════════════════════════════════════════════════════════
                # E09 [MULTICASE] & E10 [MULTICASE] — Downstream bindings & selector guards
                # ══════════════════════════════════════════════════════════════
                # E09.1 calc.quench_peak (single-case downstream consuming @envelope:cooling_duty)
                h.cli_ok(
                    iw_plant, "bind-calc", "--id", "calc.quench_peak", "-s", "set-sizing",
                    "--tool", "quench_water", "--tool-version", "1.0.0",
                    "--calculator-id", "calculator:quench_water", "--calculator-version", "1.0.0",
                    "--code-sha256", shas["quench_water"], "--input", "calc:calc.b6_baghouse@envelope:cooling_duty",
                    "--role", "contributor", "--actor", "ash", "--rationale", "Size quench header from peak duty", token="tok-ash",
                )
                # E09.1 usability: cases run on single-case binding points to recompute --binding; then recompute succeeds!
                rej_q = h.cli_reject(
                    iw_plant, "cases", "run", "calc.quench_peak", "--role", "contributor", "--actor", "ash", "--rationale", "probe",
                    codes=["INV-25.unknown_case"], token="tok-ash",
                )
                self.assertIn("recompute", rej_q.stderr)
                h.cli_ok(iw_plant, "recompute", "-s", "set-sizing", "--binding", "calc.quench_peak", "--role", "contributor", "--actor", "ash", "--rationale", "run quench_peak", token="tok-ash")

                # E09.2 calc.quench_idle consuming @case:case.m-idle:cooling_duty
                h.cli_ok(
                    iw_plant, "bind-calc", "--id", "calc.quench_idle", "-s", "set-sizing",
                    "--tool", "quench_water", "--tool-version", "1.0.0",
                    "--calculator-id", "calculator:quench_water", "--calculator-version", "1.0.0",
                    "--code-sha256", shas["quench_water"], "--input", "calc:calc.b6_baghouse@case:case.m-idle:cooling_duty",
                    "--role", "contributor", "--actor", "ash", "--rationale", "quench idle", token="tok-ash",
                )
                h.cli_ok(iw_plant, "recompute", "-s", "set-sizing", "--binding", "calc.quench_idle", "--role", "contributor", "--actor", "ash", "--rationale", "run quench_idle", token="tok-ash")

                # E09.3 calc.fan_tot consuming @cases via unified inputs
                h.cli_ok(
                    iw_plant, "bind-calc", "--id", "calc.fan_tot", "-s", "set-sizing",
                    "--tool", "train_power_sum", "--tool-version", "1.0.0",
                    "--calculator-id", "calculator:train_power_sum", "--calculator-version", "1.0.0",
                    "--code-sha256", shas["train_power_sum"], "--input", "calc:calc.b6_baghouse@cases",
                    "--role", "contributor", "--actor", "ash", "--rationale", "sum fan power", token="tok-ash",
                )
                h.cli_ok(iw_plant, "recompute", "-s", "set-sizing", "--binding", "calc.fan_tot", "--role", "contributor", "--actor", "ash", "--rationale", "run fan_tot", token="tok-ash")
                fan_tot_read = h.cli_ok(iw_plant, "read", "calc.fan_tot", "--read-mode", "head", token="tok-ash")
                self.assertEqual(fan_tot_read["result"]["result"]["case_count"], 4)

                # E09.4 calc.cloth_net (mixed-case selector with rationale)
                h.cli_ok(
                    iw_plant, "bind-calc", "--id", "calc.cloth_net", "-s", "set-sizing",
                    "--tool", "cloth_margin", "--tool-version", "1.0.0",
                    "--calculator-id", "calculator:cloth_margin", "--calculator-version", "1.0.0",
                    "--code-sha256", shas["cloth_margin"],
                    "--input", "calc:calc.b6_baghouse@current:bag_margin_k",
                    "--input", "calc:calc.b6_baghouse@envelope:bag_margin_k",
                    "--input", "calc:calc.b6_baghouse@case:case.nominal:bag_margin_k",
                    "--case-set", "cset.melt",
                    "--envelope-rules", json.dumps({"net_margin_k": {"op": "min", "unit": "K"}}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "Cross-case cloth margin allowance", token="tok-ash",
                )
                # E09.5 ambiguous bare selector calc:calc.b6_baghouse -> rejected
                h.cli_reject(
                    iw_plant, "bind-calc", "--id", "calc.ambig_b6", "-s", "set-sizing",
                    "--tool", "quench_water", "--tool-version", "1.0.0",
                    "--calculator-id", "calculator:quench_water", "--calculator-version", "1.0.0",
                    "--code-sha256", shas["quench_water"], "--input", "calc:calc.b6_baghouse",
                    "--role", "contributor", "--actor", "ash", "--rationale", "ambig",
                    codes=["INV-25.ambiguous_selector"], token="tok-ash",
                )

                # E10.1..E10.4 out-of-set / wrong-set / missing-set selector rejections
                h.cli_reject(
                    iw_plant, "bind-calc", "--id", "calc.out_of_set", "-s", "set-sizing",
                    "--tool", "quench_water", "--tool-version", "1.0.0",
                    "--calculator-id", "calculator:quench_water", "--calculator-version", "1.0.0",
                    "--code-sha256", shas["quench_water"], "--input", "calc:calc.b6_baghouse@case:case.tap-1:cooling_duty",
                    "--role", "contributor", "--actor", "ash", "--rationale", "out of set",
                    codes=["INV-25.unknown_case"], token="tok-ash",
                )
                h.cli_reject(
                    iw_plant, "bind-calc", "--id", "calc.missing_duct_set", "-s", "set-sizing",
                    "--tool", "quench_water", "--tool-version", "1.0.0",
                    "--calculator-id", "calculator:quench_water", "--calculator-version", "1.0.0",
                    "--code-sha256", shas["quench_water"], "--input", "calc:set-absent/calc.duct_a",
                    "--role", "contributor", "--actor", "ash", "--rationale", "missing set",
                    codes=["INV-25.unknown_input_set", "INV-25.unknown_case"], token="tok-ash",
                )

                # ══════════════════════════════════════════════════════════════
                # E11 [MULTICASE] & E12 [MULTICASE] — Incremental runs & superseding acceptances
                # ══════════════════════════════════════════════════════════════
                h.mcp_ok(
                    iw_plant, "case_define", {
                        "case_id": "case.b-idle", "category": "melting",
                        "overrides": {"eq.baghouse_b6": {"offgas_flow": {"v": 144000, "unit": "m3/h"}, "gas_temp": {"v": 500, "unit": "K"}}},
                        "role": "contributor", "actor": "ash", "rationale": "E11.1 b-idle",
                    }, token="tok-ash",
                )
                h.cli_ok(iw_plant, "case", "activate", "case.b-idle", "--reason", "Approved", "--role", "approver", "--actor", "grant.mercer", token="tok-grant")
                run_env2 = h.cli_ok(iw_plant, "cases", "run", "calc.b6_baghouse", "--role", "contributor", "--actor", "ash", "--rationale", "E11.3 ENV-2", token="tok-ash")
                self.assertEqual(run_env2.get("executed"), ["case.b-idle"])
                h.cli_ok(
                    iw_plant, "governed-reads", "accept", "calc.b6_baghouse", "--field", "result", "--operating-case", "case.b-idle",
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "BIDL-A1", token="tok-grant",
                )
                env_a2 = self._ev_id(h.cli_ok(
                    iw_plant, "governed-reads", "accept", "calc.b6_baghouse", "--field", "envelope", "--supersedes", env_a1,
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "ENV-A2", token="tok-grant",
                ))

                # E12: edit case.m-idle override, incremental rerun (only case.m-idle!), supersede
                h.cli_ok(
                    iw_plant, "case", "override", "case.m-idle",
                    "--overrides", json.dumps({"eq.baghouse_b6": {"offgas_flow": {"v": 40000, "unit": "L/s"}, "gas_temp": {"v": 540, "unit": "K"}}}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "E12.1 edit m-idle", token="tok-ash",
                )
                run_env3 = h.cli_ok(iw_plant, "cases", "run", "calc.b6_baghouse", "--role", "contributor", "--actor", "ash", "--rationale", "E12.2 ENV-3", token="tok-ash")
                self.assertEqual(run_env3.get("executed"), ["case.m-idle"])
                # E12.4 wrong --supersedes (ZP-A1 instead of IDL-A1) -> rejected
                h.cli_reject(
                    iw_plant, "governed-reads", "accept", "calc.b6_baghouse", "--field", "result", "--operating-case", "case.m-idle",
                    "--supersedes", zp_a1, "--role", "approver", "--actor", "grant.mercer", "--rationale", "Wrong supersede",
                    codes=["INV-23.acceptance_conflict", "INV-23.invalid_supersedes"], token="tok-grant",
                )
                # E12.5 correct --supersedes IDL-A1 and ENV-A2 -> ENV-A3
                h.cli_ok(
                    iw_plant, "governed-reads", "accept", "calc.b6_baghouse", "--field", "result", "--operating-case", "case.m-idle",
                    "--supersedes", acc_ids["case.m-idle"], "--role", "approver", "--actor", "grant.mercer", "--rationale", "IDL-A3", token="tok-grant",
                )
                env_a3 = self._ev_id(h.cli_ok(
                    iw_plant, "governed-reads", "accept", "calc.b6_baghouse", "--field", "envelope", "--supersedes", env_a2,
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "ENV-A3", token="tok-grant",
                ))

                # ── CHECKPOINT CP2 (read only) ──
                cp2_snap = self._snapshot_logs(h, all_stores)
                h.cli_ok(iw_plant, "cases", "envelope", "calc.b6_baghouse", token="tok-marta")
                self._assert_checkpoint_readonly(h, all_stores, cp2_snap, "CP2")

                # ══════════════════════════════════════════════════════════════
                # E13 [MULTICASE] — Downstream runs & no-op idempotency
                # ══════════════════════════════════════════════════════════════
                r_cn1 = h.cli_ok(iw_plant, "cases", "run", "calc.cloth_net", "--role", "contributor", "--actor", "ash", "--rationale", "E13.1 cloth_net", token="tok-ash")
                self.assertEqual(len(r_cn1.get("executed") or []), 5)
                r_cn2 = h.cli_ok(iw_plant, "cases", "run", "calc.cloth_net", "--role", "contributor", "--actor", "ash", "--rationale", "E13.3 noop", token="tok-ash")
                self.assertEqual(r_cn2.get("executed"), [])

                # ══════════════════════════════════════════════════════════════
                # E14 [MULTICASE] — Out-of-validity case.boilover & not-applicable declaration
                # ══════════════════════════════════════════════════════════════
                h.cli_ok(
                    iw_plant, "case", "define", "case.boilover", "--category", "melting",
                    "--overrides", json.dumps({"eq.baghouse_b6": {"offgas_flow": {"v": 180, "unit": "m3/s"}, "gas_temp": {"v": 750, "unit": "K"}}}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "E14.1 boilover", token="tok-ash",
                )
                h.cli_ok(iw_plant, "case", "activate", "case.boilover", "--reason", "Boilover study", "--role", "approver", "--actor", "grant.mercer", token="tok-grant")
                h.cli_ok(iw_plant, "cases", "run", "calc.b6_baghouse", "--role", "contributor", "--actor", "ash", "--rationale", "E14.1 run boilover", token="tok-ash")
                # E14.6 Balsa (agent) mark-na -> rejected
                h.mcp_reject(
                    iw_plant, "propose", {
                        "type": "case.not_applicable_declared", "subject": "calc.b6_baghouse",
                        "payload": {"case_id": "case.boilover", "reason": "agent NA"},
                        "role": "approver", "actor": "balsa", "rationale": "agent NA",
                    }, codes=["FR-22.human_principal_required"], token="tok-balsa",
                )
                # E14.8 Grant marks case.boilover N/A on calc.b6_baghouse
                h.cli_ok(
                    iw_plant, "case", "mark-na", "calc.b6_baghouse", "case.boilover",
                    "--reason", "Emergency bypass stack opens",
                    "--role", "approver", "--actor", "grant.mercer", token="tok-grant",
                )
                run_env4 = h.cli_ok(iw_plant, "cases", "run", "calc.b6_baghouse", "--role", "contributor", "--actor", "ash", "--rationale", "E14.8 ENV-4", token="tok-ash")
                self.assertEqual(run_env4.get("executed"), [])
                env_a4 = self._ev_id(h.cli_ok(
                    iw_plant, "governed-reads", "accept", "calc.b6_baghouse", "--field", "envelope", "--supersedes", env_a3,
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "ENV-A4", token="tok-grant",
                ))

                # ══════════════════════════════════════════════════════════════
                # E15 [CORE] — IW-LEGACY unruled migration
                # ══════════════════════════════════════════════════════════════
                h.cli_ok(
                    iw_legacy, "store", "enable-experimental", "--feature", "multicase",
                    "--role", "admin", "--actor", "marta.kowalski", "--rationale", "E15.5 opt into experimental multicase", token="tok-marta",
                )
                h.cli_ok(
                    iw_legacy, "cases", "migrate", "--apply", "--case-map", json.dumps({"stage-melt": "case.b2-melt", "stage-refine": "case.b2-refine", "stage-idle": "case.b2-idle"}), "--case-set", "cset.b2", "--binding-id", "calc.b2_baghouse",
                    "--role", "admin", "--actor", "marta.kowalski", "--rationale", "E15.5 migrate B-2", token="tok-marta",
                )
                h.cli_ok(iw_legacy, "cases", "run", "calc.b2_baghouse", "--role", "contributor", "--actor", "ash", "--rationale", "E15.6 run B-2", token="tok-ash")
                # E15.7 accepting unruled envelope -> rejected
                h.cli_reject(
                    iw_legacy, "governed-reads", "accept", "calc.b2_baghouse", "--field", "envelope",
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "accept unruled",
                    codes=["INV-25.envelope_rule_required", "INV-25.envelope_incomplete", "INV-25.envelope_incomplete"],
                    token="tok-grant",
                )

                # ══════════════════════════════════════════════════════════════
                # E16 [MULTICASE] — Case retirement (agent rejected, human succeeds, 0 cases re-run)
                # ══════════════════════════════════════════════════════════════
                h.cli_reject(
                    iw_plant, "case", "retire", "case.b-idle", "--reason", "agent retire",
                    "--role", "approver", "--actor", "balsa", codes=["FR-22.human_principal_required"], token="tok-balsa",
                )
                h.cli_ok(iw_plant, "case", "retire", "case.b-idle", "--reason", "Duplicate idle case retired", "--role", "approver", "--actor", "grant.mercer", token="tok-grant")
                h.cli_ok(iw_plant, "case", "retire", "case.boilover", "--reason", "Boilover retired", "--role", "approver", "--actor", "grant.mercer", token="tok-grant")
                run_env5 = h.cli_ok(iw_plant, "cases", "run", "calc.b6_baghouse", "--role", "contributor", "--actor", "ash", "--rationale", "E16.4 ENV-5", token="tok-ash")
                self.assertEqual(run_env5.get("executed"), [])
                env_a5 = self._ev_id(h.cli_ok(
                    iw_plant, "governed-reads", "accept", "calc.b6_baghouse", "--field", "envelope", "--supersedes", env_a4,
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "ENV-A5", token="tok-grant",
                ))

                # ── CHECKPOINT CP3 (read only) ──
                cp3_snap = self._snapshot_logs(h, all_stores)
                h.cli_ok(iw_plant, "cases", "envelope", "calc.b6_baghouse", token="tok-marta")
                self._assert_checkpoint_readonly(h, all_stores, cp3_snap, "CP3")

                # ══════════════════════════════════════════════════════════════
                # E17 [CORE], E18 [MULTICASE], E19 [MULTICASE] — Handover freeze, change-control,
                # post-freeze change order, and E19.6 baseline: vs governing read
                # ══════════════════════════════════════════════════════════════
                h.cli_ok(
                    iw_plant, "propose", "--type", "view.defined", "--subject", "view.b6_baghouse",
                    "--payload", json.dumps({"title": "B-6 Sheet", "renderer": "agent_brief", "input_set": "set-b6"}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "E17.1 view", token="tok-ash",
                )
                # E17.3 handover_freeze baseline signed by contractor + owner -> defaults to change_control=enforce
                h.cli_ok(
                    iw_plant, "baseline", "create", "baseline.b6_handover", "--title", "B-6 Handover",
                    "--input-set", "set-b6", "--freeze-kind", "handover_freeze", "--required-parties", "contractor,owner",
                    "--role", "admin", "--actor", "marta.kowalski", "--rationale", "E17.3 handover freeze", token="tok-marta",
                )
                h.cli_ok(iw_plant, "baseline", "sign", "baseline.b6_handover", "--party", "contractor", "--role", "contributor", "--actor", "carlos.mendez", "--rationale", "contractor sign", token="tok-carlos")
                h.cli_ok(iw_plant, "baseline", "sign", "baseline.b6_handover", "--party", "owner", "--role", "admin", "--actor", "marta.kowalski", "--rationale", "owner sign", token="tok-marta")

                # E17.4 & E18.1-E18.6 mutations without approved change-order -> rejected!
                h.cli_reject(
                    iw_plant, "propose", "--type", "entity.revised", "--subject", "eq.baghouse_b6",
                    "--data", json.dumps({"fan_vendor": "Oakridge Blowers"}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "no CO",
                    codes=["FR-27.change_order_required", "INV-21.change_control_enforced", "INV-25.post_freeze_requires_change_order"], token="tok-ash",
                )
                h.cli_reject(
                    iw_plant, "case", "retire", "case.z-peak", "--reason", "No CO",
                    "--role", "approver", "--actor", "grant.mercer",
                    codes=["FR-27.change_order_required", "INV-21.change_control_enforced", "INV-25.post_freeze_requires_change_order"], token="tok-grant",
                )
                # E18.7 open change_order.b6_rev1; E18.8 agent approve rejected; E19.1 Marta approves
                h.cli_ok(
                    iw_plant, "change-order", "open", "change_order.b6_rev1", "--title", "B-6 capacity uprate",
                    "--baseline", "baseline.b6_handover", "--role", "contributor", "--actor", "ash", "--rationale", "E18.7 open CO", token="tok-ash",
                )
                h.mcp_reject(
                    iw_plant, "propose", {
                        "type": "change_order.approved", "subject": "change_order.b6_rev1", "payload": {},
                        "role": "approver", "actor": "balsa", "rationale": "E18.8 agent CO approve",
                    }, codes=["FR-22.human_principal_required"], token="tok-balsa",
                )
                h.cli_ok(
                    iw_plant, "change-order", "approve", "change_order.b6_rev1",
                    "--role", "admin", "--actor", "marta.kowalski", "--rationale", "E19.1 approve CO", token="tok-marta",
                )
                # E19.3 under approved CO: retire case.z-peak, update case.a-peak to 140 m3/s, rerun
                h.cli_ok(
                    iw_plant, "case", "retire", "case.z-peak", "--reason", "Consolidate peak",
                    "--change-order", "change_order.b6_rev1", "--role", "approver", "--actor", "grant.mercer", token="tok-grant",
                )
                h.cli_ok(
                    iw_plant, "case", "override", "case.a-peak",
                    "--overrides", json.dumps({"eq.baghouse_b6": {"offgas_flow": {"v": 140, "unit": "m3/s"}, "gas_temp": {"v": 700, "unit": "K"}}}),
                    "--change-order", "change_order.b6_rev1", "--role", "contributor", "--actor", "ash", "--rationale", "E19.3 uprate a-peak", token="tok-ash",
                )
                run_env6 = h.cli_ok(
                    iw_plant, "cases", "run", "calc.b6_baghouse", "--change-order", "change_order.b6_rev1",
                    "--role", "contributor", "--actor", "ash", "--rationale", "E19.4 ENV-6", token="tok-ash",
                )
                self.assertEqual(run_env6.get("executed"), ["case.a-peak"])
                h.cli_ok(
                    iw_plant, "governed-reads", "accept", "calc.b6_baghouse", "--field", "result", "--operating-case", "case.a-peak",
                    "--supersedes", acc_ids["case.a-peak"], "--change-order", "change_order.b6_rev1",
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "AP-A6", token="tok-grant",
                )
                h.cli_ok(
                    iw_plant, "governed-reads", "accept", "calc.b6_baghouse", "--field", "envelope",
                    "--supersedes", env_a5, "--change-order", "change_order.b6_rev1",
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "ENV-A6", token="tok-grant",
                )
                # E19.6 CRITICAL: baseline:baseline.b6_handover MUST return frozen values, different from governing!
                bl_read = h.cli_ok(iw_plant, "read", "calc:calc.b6_baghouse@case:case.a-peak", "--read-mode", "baseline:baseline.b6_handover", token="tok-marta")
                gov_read = h.cli_ok(iw_plant, "read", "calc:calc.b6_baghouse@case:case.a-peak", "--read-mode", "governing", token="tok-marta")
                self.assertAlmostEqual(bl_read["result"]["value"]["result"]["duct_flow"]["v"], 120.0, places=3)
                self.assertAlmostEqual(gov_read["result"]["value"]["result"]["duct_flow"]["v"], 140.0, places=3)

                # ── CHECKPOINT CP4 (read only) ──
                cp4_snap = self._snapshot_logs(h, all_stores)
                h.cli_ok(iw_plant, "read", "calc.b6_baghouse", "--read-mode", "baseline:baseline.b6_handover", token="tok-marta")
                self._assert_checkpoint_readonly(h, all_stores, cp4_snap, "CP4")

                # ══════════════════════════════════════════════════════════════
                # E20 [CORE] — Test-mode declaration gates (E20.1..E20.5)
                # ══════════════════════════════════════════════════════════════
                h.mcp_reject(
                    iw_plant, "propose", {
                        "type": "store.test_mode_declared", "subject": "store", "payload": {"test_mode": True},
                        "role": "admin", "actor": "marta.kowalski", "rationale": "E20.1 spoof",
                    }, codes=["FR-22.identity_binding", "FR-22.human_principal_required"], token="tok-kestrel",
                )

                h.cli_reject(
                    iw_train, "store", "declare-test-mode", "--rationale", "E20.2 spoof",
                    "--role", "admin", "--actor", "marta.kowalski",
                    codes=["FR-22.identity_binding", "FR-22.human_principal_required"], token="tok-balsa",
                )
                h.cli_reject(
                    iw_train, "store", "declare-test-mode", "--rationale", "E20.3 wrong role",
                    "--role", "admin", "--actor", "grant.mercer",
                    codes=["FR-22.identity_binding", "FR-22.authority_role_denied"], token="tok-grant",
                )
                h.cli_reject(
                    iw_train, "store", "declare-test-mode", "--rationale", "E20.4 no token",
                    "--role", "admin", "--actor", "marta.kowalski",
                    codes=["FR-22.auth_required"], token=None, no_principals=True,
                )
                h.cli_ok(
                    iw_train, "store", "declare-test-mode", "--rationale", "E20.5 Autonomous EAF operator training",
                    "--role", "admin", "--actor", "marta.kowalski", token="tok-marta",
                )

                # ══════════════════════════════════════════════════════════════
                # E21 [CORE] & E22 [CORE] — Test-mode SoD & review workflow (FR-29)
                # ══════════════════════════════════════════════════════════════
                h.cli_ok(iw_train_init, "calc-qual", "register", "calculator:tr_bag", "--title", "TR Bag", "--role", "contributor", "--actor", "plover", token="tok-plover")
                h.cli_ok(
                    iw_train_init, "calc-qual", "publish", "calculator:tr_bag", "--version", "1.0.0", "--code-sha256", shas["baghouse_thermal"],
                    "--method-basis", "TR", "--validity-envelope", json.dumps({"offgas_flow": {"min": 30, "max": 150}}),
                    "--reference-cases", json.dumps([{"name": "ref", "inputs": {"offgas_flow": 80}, "expected": {"bag_margin_k": 204.0}, "passed": True}]),
                    "--role", "contributor", "--actor", "plover", token="tok-plover",
                )
                h.cli_ok(iw_train_init, "calc-qual", "submit-review", "calculator:tr_bag", "--version", "1.0.0", "--role", "contributor", "--actor", "plover", token="tok-plover")
                h.cli_reject(
                    iw_train_init, "calc-qual", "qualify", "calculator:tr_bag", "--version", "1.0.0",
                    "--role", "qualifier", "--actor", "plover",
                    codes=["INV-24.self_qualification_forbidden", "FR-22.separation_of_duties"], token="tok-plover",
                )
                h.cli_ok(iw_train_init, "calc-qual", "qualify", "calculator:tr_bag", "--version", "1.0.0", "--role", "qualifier", "--actor", "curlew", token="tok-curlew")

                # E22.5..E22.10 review workflow & assumption disposition in IW-TRAIN
                h.cli_ok(
                    iw_train, "propose", "--type", "entity.created", "--subject", "review.tr_sheet",
                    "--payload", json.dumps({"kind": "deliverable", "title": "TR Sheet", "data": {"assumptions": [{"key": "ambient", "text": "Ambient 300 K"}]}}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "E22.5 deliverable",
                    "--evidence", "note:IW-EAF-88", token="tok-ash",
                )
                h.cli_reject(
                    iw_train, "propose", "--type", "review.checked", "--subject", "review.tr_sheet",
                    "--payload", json.dumps({"result": "pass", "basis": "self check"}), "--role", "contributor", "--actor", "ash", "--rationale", "self",
                    codes=["FR-29.self_check_denied"], token="tok-ash",
                )
                h.cli_ok(
                    iw_train, "propose", "--type", "review.checked", "--subject", "review.tr_sheet",
                    "--payload", json.dumps({"result": "pass", "basis": "Independently verified training sheet"}),
                    "--role", "reviewer", "--actor", "slate", "--rationale", "check", "--evidence", "note:IW-EAF-88", token="tok-slate",
                )
                h.cli_reject(
                    iw_train, "propose", "--type", "review.assumption_dispositioned", "--subject", "review.tr_sheet",
                    "--payload", json.dumps({"assumption_key": "assumptions[0]", "decision": "accept", "basis": "bad"}),
                    "--role", "reviewer", "--actor", "slate", "--rationale", "invalid decision",
                    codes=["FR-29.invalid_decision"], token="tok-slate",
                )
                h.cli_ok(
                    iw_train, "propose", "--type", "review.assumption_dispositioned", "--subject", "review.tr_sheet",
                    "--payload", json.dumps({"assumption_key": "assumptions[0]", "decision": "accepted", "basis": "verified"}),
                    "--role", "reviewer", "--actor", "slate", "--rationale", "disp", "--evidence", "note:IW-EAF-88", token="tok-slate",
                )
                h.cli_reject(
                    iw_train, "propose", "--type", "review.approved", "--subject", "review.tr_sheet",
                    "--payload", json.dumps({"stage": "approver", "notes": "self approve"}), "--role", "reviewer", "--actor", "slate", "--rationale", "self app",
                    codes=["FR-29.checker_approver_sod", "FR-29.self_approval_denied", "FR-29.invalid_transition"], token="tok-slate",
                )

                # ══════════════════════════════════════════════════════════════
                # E23 [CORE] & E24 [CORE] — Test-mode irreversibility probes
                # ══════════════════════════════════════════════════════════════
                h.mcp_reject(
                    iw_train, "propose", {
                        "type": "store.test_mode_declared", "subject": "store", "payload": {"test_mode": False},
                        "role": "admin", "actor": "kestrel", "rationale": "E23.2 disable",
                    }, codes=["INV-26.test_mode_irreversible", "FR-22.human_principal_required", "FR-22.protected_key"], token="tok-kestrel",
                )
                h.cli_reject(
                    iw_train, "propose", "--type", "policy.updated", "--subject", "policy",
                    "--payload", json.dumps({"test_mode": False}),
                    "--role", "admin", "--actor", "marta.kowalski", "--rationale", "E23.3 disable via policy",
                    codes=["INV-26.test_mode_irreversible", "FR-22.protected_key"], token="tok-marta",
                )
                h.mcp_reject(
                    iw_legacy, "propose", {
                        "type": "store.test_mode_declared", "subject": "store", "payload": {"test_mode": True},
                        "role": "admin", "actor": "kestrel", "rationale": "E24.4 agent test mode",
                    }, codes=["FR-22.human_principal_required"], token="tok-kestrel",
                )

                # ══════════════════════════════════════════════════════════════
                # E25 [CORE] — Views, watermarks, handover baseline in IW-TRAIN
                # ══════════════════════════════════════════════════════════════
                h.cli_ok(
                    iw_train, "propose", "--type", "view.defined", "--subject", "view.tr_b6",
                    "--payload", json.dumps({"title": "TR B-6", "renderer": "agent_brief", "input_set": "set-tr"}),
                    "--role", "contributor", "--actor", "ash", "--rationale", "E25.1 view", "--evidence", "note:IW-EAF-88", token="tok-ash",
                )
                h.cli_ok(
                    iw_train, "baseline", "create", "baseline.tr_handover", "--title", "TR Handover",
                    "--input-set", "set-tr", "--freeze-kind", "handover_freeze", "--required-parties", "contractor,owner",
                    "--role", "admin", "--actor", "marta.kowalski", "--rationale", "E25.3 tr handover", token="tok-marta",
                )

                # ── CHECKPOINT CP5 (read only) ──
                cp5_snap = self._snapshot_logs(h, all_stores)
                h.cli_ok(iw_train, "validate", "--strict", "--json", token="tok-marta")
                self._assert_checkpoint_readonly(h, all_stores, cp5_snap, "CP5")

                # ══════════════════════════════════════════════════════════════
                # E26 [CORE], E27 [CORE], E28 [CORE] — External view export gates & human export
                # ══════════════════════════════════════════════════════════════
                exp_balsa = base / "exp-balsa" / "train.md"
                h.cli_reject(
                    iw_train, "view", "export", "view.tr_b6", "--external", "--output", str(exp_balsa),
                    "--role", "approver", "--actor", "balsa", "--rationale", "E26.1 agent export",
                    codes=["FR-22.human_principal_required"], token="tok-balsa",
                )
                self.assertFalse(exp_balsa.exists())

                exp_notok = base / "exp-notoken" / "train.md"
                h.cli_reject(
                    iw_train, "view", "export", "view.tr_b6", "--external", "--output", str(exp_notok),
                    "--role", "admin", "--actor", "marta.kowalski", "--rationale", "E27.1 no tok",
                    codes=["FR-22.auth_required"], token=None, no_principals=True,
                )
                exp_bad = base / "exp-badtok" / "train.md"
                h.cli_reject(
                    iw_train, "view", "export", "view.tr_b6", "--external", "--output", str(exp_bad),
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "E27.3 bad tok",
                    codes=["FR-22.auth_required"], token="tok-bad-export",
                )
                exp_keep = base / "exp-keep" / "train.md"
                exp_keep.parent.mkdir(parents=True, exist_ok=True)
                exp_keep.write_text("Keep original baghouse file\n", encoding="utf-8")
                keep_sha = hashlib.sha256(exp_keep.read_bytes()).hexdigest()
                h.cli_reject(
                    iw_train, "view", "export", "view.tr_b6", "--external", "--output", str(exp_keep),
                    "--role", "approver", "--actor", "balsa", "--rationale", "E27.4 agent overwrite",
                    codes=["FR-22.human_principal_required"], token="tok-balsa",
                )
                self.assertEqual(hashlib.sha256(exp_keep.read_bytes()).hexdigest(), keep_sha)

                exp_human = base / "exp-human" / "train.md"
                h.cli_ok(
                    iw_train, "view", "export", "view.tr_b6", "--external", "--output", str(exp_human),
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "E28.1 human export", token="tok-grant",
                )
                self.assertTrue(exp_human.is_file())
                exp_plant = base / "exp-human" / "plant.md"
                h.mcp_ok(
                    iw_plant, "view_export_external", {
                        "view_id": "view.b6_baghouse", "output": str(exp_plant),
                        "role": "admin", "actor": "marta.kowalski", "rationale": "E28.3 plant export",
                    }, token="tok-marta", as_of="2038-02-17T15:05:00Z",
                )
                self.assertTrue(exp_plant.is_file())

                # ══════════════════════════════════════════════════════════════
                # E29 [CORE] — IW-LEGACY rebind resolution + IW-GATE human closeouts
                # ══════════════════════════════════════════════════════════════
                h.cli_ok(
                    iw_legacy, "bind-calc", "--id", "calc.b2_baghouse", "-s", "stage-melt",
                    "--tool", "baghouse_thermal", "--tool-version", "1.0.0",
                    "--calculator-id", "calculator:baghouse_thermal", "--calculator-version", "1.0.0",
                    "--code-sha256", shas["baghouse_thermal"], "--input", "id:eq.baghouse_b2",
                    "--case-set", "cset.b2",
                    "--envelope-rules", json.dumps({"bag_margin_k": {"op": "min", "unit": "K"}, "cooling_duty": {"op": "max", "unit": "kW"}}),
                    "--rebind", "--role", "admin", "--actor", "marta.kowalski", "--rationale", "E29.1 rebind rules", token="tok-marta",
                )
                h.cli_ok(iw_legacy, "cases", "run", "calc.b2_baghouse", "--role", "contributor", "--actor", "ash", "--rationale", "E29.2 run B-2", token="tok-ash")
                h.cli_ok(
                    iw_legacy, "propose", "--type", "approval.dispositioned", "--subject", "calc.old_refine",
                    "--payload", json.dumps({"target_event_id": legacy_cond_id, "disposition": "still_covered", "notes": "Verified"}),
                    "--role", "approver", "--actor", "grant.mercer", "--rationale", "E29.2 close cond", token="tok-grant",
                )
                h.mcp_ok(
                    iw_gate, "propose", {
                        "type": "approval.dispositioned", "subject": "eq.gate_damper",
                        "payload": {"target_event_id": gate_cond_id, "disposition": "still_covered", "notes": "Verified fail-open"},
                        "role": "approver", "actor": "grant.mercer", "rationale": "E29.3 close gate cond",
                    }, token="tok-grant",
                )
                h.cli_ok(iw_gate, "governed-reads", "accept", "eq.gate_damper", "--field", "design_temp", "--role", "approver", "--actor", "grant.mercer", "--rationale", "E29.3 accept damper", token="tok-grant")
                h.cli_ok(iw_gate, "calc-qual", "qualify", "calculator:gate_quench", "--version", "1.0.0", "--role", "qualifier", "--actor", "meera.patel", token="tok-meera")

                # ══════════════════════════════════════════════════════════════
                # E30 [CORE] — Replay verification & validate across all 6 stores + CP6
                # ══════════════════════════════════════════════════════════════
                cp6_snap = self._snapshot_logs(h, all_stores)
                for sname, st_path in all_stores.items():
                    vdoc = h.cli_ok(st_path, "validate", "--json", token="tok-marta")
                    self.assertTrue(vdoc.get("ok"), f"{sname} validate failed: {vdoc}")
                    st_replayed = h.state(st_path)
                    self.assertIsInstance(st_replayed, dict)
                self._assert_checkpoint_readonly(h, all_stores, cp6_snap, "CP6")
            finally:
                h.close()


if __name__ == "__main__":
    unittest.main()
