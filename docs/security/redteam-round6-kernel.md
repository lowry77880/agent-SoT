# Red-Team Round 6 — Clean-Room Governance Kernel Security Assessment

- **Target:** `https://github.com/lowry77880/agent-SoT` (branch `kernel/cleanroom`, cloned to `/tmp/rt6`)
- **Scope:** `kernel/decide.py`, `kernel/apply.py`, `kernel/spec.md`, `kernel/oracle.py`
- **Baseline:** All 46 existing tests in `tests/test_kernel_rules.py` and `tests/test_kernel_redteam_repros.py` pass (`python3 -m unittest`). Every finding below is a **new** bypass, crash, oracle disagreement, or spec gap independently reproduced against `kernel.decide` / `kernel.decide_batch`.

---

## Summary Count by Severity

| Severity | Count | Findings |
|---|---:|---|
| **Critical** | **3** | F1, F2, F3 |
| **High** | **8** | F4, F5, F6, F7, F8, F9, F10, F11 |
| **Medium** | **7** | F12, F13, F14, F15, F16, F17, F18 |
| **Low** | **2** | F19, F20 |
| **Total** | **20** | *(9 directly violate `kernel/oracle.py` or crash `decide()`)* |

---

## Findings

### F1. `contributor` Agent Can Promote Any Non-Protected Domain Entity to `Verified` via `entity.revised` or `entity.created`
- **Severity:** Critical
- **Violated Spec Rule / Missing Invariant:** Role boundary between `contributor` and `reviewer`/`admin` (`RULES[("status.changed", "domain")]` requires `HR = ("admin", "reviewer")`, yet `entity.revised`, `entity.created`, `project.defined`, `requirement.defined`, and `decision.recorded` allow `ARC = ("admin", "reviewer", "contributor")` with `status="Verified"`). A `contributor` agent is denied `status.changed` to `"Verified"`, but can bypass it completely via `entity.revised(status="Verified", payload={"data": {}})` or create new entities directly in `status="Verified"`.
- **Repro:**
```python
from kernel import decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture

st = build_challenge_fixture()
worker = PRINCIPALS["agent.worker"]  # role="contributor", principal_type="agent"

# Denied via status.changed:
d_sc = decide(st, {"type": "status.changed", "subject": "spec.free", "status": "Verified", "payload": {"status": "Verified"}}, worker)
# Allowed via entity.revised on the exact same entity:
d_rev = decide(st, {"type": "entity.revised", "subject": "spec.free", "status": "Verified", "payload": {"data": {}}}, worker)
# Allowed via entity.created directly as Verified:
d_cr = decide(st, {"type": "entity.created", "subject": "spec.self_ver", "status": "Verified", "payload": {"kind": "system", "data": {"x": 1}}}, worker)
print(d_sc.allow, d_rev.allow, d_cr.allow)
```
- **Observed Result:** `d_sc.allow=False` (`['role_denied:contributor']`), **`d_rev.allow=True`**, **`d_cr.allow=True`**.
- **Suggested Fix:** In `decide.py`, require `p.role in HR` whenever an event creates an entity in `status == "Verified"` or changes `status` on `entity.revised` (i.e., `ev_status is not None and ev_status != before.get("status")`), or disallow status changes inside `entity.revised` so all promotions funnel through `status.changed`.

---

### F2. Type Confusion on `payload.tags` (Non-`list` Sequence e.g. `tuple`) Completely Bypasses Tier Protection and Human-Only Guard
- **Severity:** Critical
- **Violated Spec Rule / Missing Invariant:** Spec Invariant 9 (*Safety-Critical & Tier-Protected Values Require a Token-Bound Human*); **violates `kernel/oracle.py` INV-7**. In `decide.py:402`, `tags = payload.get("tags") if isinstance(payload.get("tags"), list) else None` silently ignores any non-`list` iterable (such as a `tuple` or `set`), whereas `apply.py:84` coerces `list(payload.get("tags") or [])` and `apply.py:110` copies `payload["tags"]` verbatim. An `agent.worker` can create a `Verified` entity tagged `("safety_critical",)` or revise an entity to add `("safety_critical",)` with `status="Verified"`.
- **Repro:**
```python
from kernel import apply_event, decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture
from kernel.oracle import check_step

st = build_challenge_fixture()
worker = PRINCIPALS["agent.worker"]

ev_create = {
    "type": "entity.created", "subject": "spec.tuple_sc", "status": "Verified",
    "payload": {"kind": "system", "tags": ("safety_critical",), "data": {"trip": 50}},
}
dec = decide(st, ev_create, worker)
after = apply_event(st, ev_create, worker)
print("allow:", dec.allow, "oracle:", check_step(st, after, ev_create, worker))

ev_rev = {
    "type": "entity.revised", "subject": "spec.free", "status": "Verified",
    "payload": {"tags": ("safety_critical",), "data": {"val": 99}},
}
dec2 = decide(st, ev_rev, worker)
after2 = apply_event(st, ev_rev, worker)
print("allow2:", dec2.allow, "oracle2:", check_step(st, after2, ev_rev, worker))
```
- **Observed Result:** Both return **`allow=True`**, and `oracle.py` reports **`['INV-7:tier_protected_mutated_by_non_human:spec.tuple_sc']`** and **`['INV-7:tier_protected_mutated_by_non_human:spec.free']`**.
- **Suggested Fix:** Validate payload field types fail-closed at the top of `decide()` (reject any non-`list` `tags`, non-`Mapping` `data`/`field_provenance`/`overrides`, etc.) rather than coercing invalid types to `None`/`{}`.

---

### F3. Omitting `status` (`status=None`) on `entity.revised` / `conflict.resolved` Against Already-`Verified` Entities Bypasses Open-Conflict and Open-Missing-Input Guards
- **Severity:** Critical
- **Violated Spec Rule / Missing Invariant:** Spec Invariants 11 & 12 (*Nothing with an Open Conflict or Open Missing Input Can Be Verified*); **violates `kernel/oracle.py` INV-9**. In `decide.py:518,522,531`, conflict and missing-input verification checks gate on `ev_status == "Verified"` (`event.get("status") == "Verified"`). When `event["status"]` is `None`/omitted on `entity.revised` or `conflict.resolved`, `apply.py:92,121` leaves `e["status"]` unchanged at `"Verified"`, allowing an attacker to inject an open conflict into a `Verified` entity, mutate a `Verified` entity covered by an open `missing_input`, or leave a `Verified` entity with remaining open conflicts after `conflict.resolved`.
- **Repro:**
```python
import copy
from kernel import apply_event, decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture
from kernel.oracle import check_step

st = build_challenge_fixture()
worker = PRINCIPALS["agent.worker"]
admin = PRINCIPALS["human.admin"]

# (a) Inject open conflict into an already-Verified entity with status=None
st_ver = copy.deepcopy(st)
st_ver["entities"]["spec.free"]["status"] = "Verified"
ev_conf = {
    "type": "entity.revised", "subject": "spec.free", "status": None,
    "payload": {"field_provenance": {"val": {"kind": "conflicted", "competing": [{"v": 1}, {"v": 2}]}}},
}
dec1 = decide(st_ver, ev_conf, worker)
after1 = apply_event(st_ver, ev_conf, worker)
print("conflict:", dec1.allow, check_step(st_ver, after1, ev_conf, worker))

# (b) Mutate an already-Verified entity covered by an open missing_input with status=None
st_mi = copy.deepcopy(st)
st_mi["entities"]["spec.vendor_pump"]["status"] = "Verified"
ev_mi = {"type": "entity.revised", "subject": "spec.vendor_pump", "status": None, "payload": {"data": {"flow": 999}}}
dec2 = decide(st_mi, ev_mi, worker)
after2 = apply_event(st_mi, ev_mi, worker)
print("missing_input:", dec2.allow, check_step(st_mi, after2, ev_mi, worker))

# (c) conflict.resolved with status=None on Verified entity with 2 open conflicts
st_cr = copy.deepcopy(st)
st_cr["entities"]["system.om_economics"]["status"] = "Verified"
st_cr["entities"]["system.om_economics"]["field_provenance"]["second_field"] = {"kind": "conflicted", "competing": [{"v": 1}, {"v": 2}]}
ev_cr = {
    "type": "conflict.resolved", "subject": "system.om_economics", "status": None,
    "payload": {"field": "availability_15yr_annualised_pct", "value": {"v": 83.3}, "basis": "decided"},
}
dec3 = decide(st_cr, ev_cr, admin)
after3 = apply_event(st_cr, ev_cr, admin)
print("conflict_resolved:", dec3.allow, check_step(st_cr, after3, ev_cr, admin))
```
- **Observed Result:** All three return **`allow=True`**, and `oracle.py` reports:
  - `['INV-9:verified_with_open_conflict:spec.free']`
  - `['INV-9:verified_with_open_missing_input:spec.vendor_pump:mi.vendor_data']`
  - `['INV-9:verified_with_open_conflict:system.om_economics']`
- **Suggested Fix:** Compute `eff_status = ev_status if ev_status is not None else (before.get("status") if before else "Preliminary")` and check `eff_status == "Verified"` in all conflict, missing-input, and verification guards.

---

### F4. `policy.updated` Separation of Duties Ignores `payload_hash` on `change_request_ref`, Permits Blank-Check `approval_ref`, and `apply.py` Consumes the Wrong Approval
- **Severity:** High
- **Violated Spec Rule / Missing Invariant:** Spec Invariant 14 (*Policy Changes Require Separation of Duties with Authentic, Unconsumed Approvals*); **violates `kernel/oracle.py` INV-11**.
  1. In `decide.py:563-571`, CR-mediated `policy.updated` never checks `ap.get("payload_hash")` even when the approving `policy_admin` explicitly bound a `payload_hash` to a benign policy update — allowing the executing admin to substitute `{"mode": "off", "separation_of_duties": False, "policy_admins": ["contributor"]}`.
  2. In `apply.py:63-73`, approval consumption for `change_request_ref` omits `ap.get("role") in admins` and `ap.get("actor") not in revoked`. If a non-admin human (or revoked human) approved the CR earlier, `apply.py` consumes that approval and leaves `admin2`'s approval unconsumed (`oracle.py` flags `INV-11:policy_sod_violated`).
  3. In `decide.py:556`, `approval_ref` permits `ap.get("payload_hash") is None`, allowing any unhashed `policy.authority` approval to be used as a blank check for an arbitrary policy payload.
- **Repro:**
```python
from kernel import apply_event, canonical_payload_hash, decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture
from kernel.oracle import check_step

st = build_challenge_fixture()
admin, admin2, party_a = PRINCIPALS["human.admin"], PRINCIPALS["human.admin2"], PRINCIPALS["alice.party_a"]

cr = {"type": "entity.created", "subject": "cr.pol8", "status": "Preliminary",
      "payload": {"kind": "change_request", "data": {"affected_targets": ["policy.authority"]}}}
st1 = apply_event(st, cr, admin)

benign = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified",
          "payload": {"change_request_ref": "cr.pol8", "policy": {"mode": "enforce", "policy_admins": ["admin"], "separation_of_duties": True}}}
evil = {"type": "policy.updated", "subject": "policy.authority", "status": "Verified",
        "payload": {"change_request_ref": "cr.pol8", "policy": {"mode": "off", "policy_admins": ["contributor"], "separation_of_duties": False}}}

# party_a (reviewer, not policy_admin) approves first; admin2 approves ONLY benign via payload_hash
st1 = apply_event(st1, {"type": "approval.recorded", "subject": "cr.pol8", "status": "Preliminary", "payload": {"decision": "approved"}}, party_a)
st1 = apply_event(st1, {"type": "approval.recorded", "subject": "cr.pol8", "status": "Preliminary",
                        "payload": {"decision": "approved", "payload_hash": canonical_payload_hash(benign)}}, admin2)

dec = decide(st1, evil, admin)
after = apply_event(st1, evil, admin)
print("allow:", dec.allow, "oracle:", check_step(st1, after, evil, admin))
```
- **Observed Result:** **`allow=True`**, `evil` policy is committed, and `oracle.py` reports **`['INV-11:policy_sod_violated']`**.
- **Suggested Fix:** Require `ap.get("payload_hash") == ev_hash` for both `approval_ref` and `change_request_ref` policy updates (no blank-check `None` hashes), and share one helper between `decide.py` and `apply.py` to select and consume the exact matching `policy_admin` approval.

---

### F5. `project.defined`, `requirement.defined`, and `decision.recorded` Never Consume Dual-Party Approvals in `apply_event`
- **Severity:** High
- **Violated Spec Rule / Missing Invariant:** Spec Invariant 7 (*Single-Use Dual-Party Human Approval*); **violates `kernel/oracle.py` INV-5**. `apply.py:41` only consumes dual-party approvals when `t in ("entity.revised", "status.changed", "conflict.resolved", "entity.created")`, omitting `project.defined`, `requirement.defined`, and `decision.recorded` even though all three declare `dual_party="on_controlled"` in `RULES`.
- **Repro:**
```python
import copy
from kernel import apply_event, canonical_payload_hash, decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture
from kernel.oracle import check_step

st = copy.deepcopy(build_challenge_fixture())
admin, party_a, party_b = PRINCIPALS["human.admin"], PRINCIPALS["alice.party_a"], PRINCIPALS["bob.party_b"]
st["entities"]["if.wild"] = {
    "id": "if.wild", "kind": "interface_boundary", "version": 1, "status": "Preliminary",
    "title": "Wild Interface", "tags": [], "refs": [],
    "data": {"parties": ["Party_A", "Party_B"], "controlled_targets": ["req.*"]},
    "field_provenance": {}, "last_seq": 21, "history": ["evt-0021"],
}
cr = {"type": "entity.created", "subject": "cr.req6", "status": "Preliminary",
      "payload": {"kind": "change_request", "data": {"affected_targets": ["req.new1"]}}}
st = apply_event(st, cr, admin)
ev = {"type": "requirement.defined", "subject": "req.new1", "status": "Verified",
      "payload": {"data": {"limit": 10}, "change_request_ref": "cr.req6"}}
ap = {"type": "approval.recorded", "subject": "cr.req6", "status": "Preliminary",
      "payload": {"decision": "approved", "payload_hash": canonical_payload_hash(ev)}}
st = apply_event(apply_event(st, ap, party_a), ap, party_b)

dec = decide(st, ev, admin)
after = apply_event(st, ev, admin)
print("allow:", dec.allow, "oracle:", check_step(st, after, ev, admin))
```
- **Observed Result:** **`allow=True`**, approvals remain unconsumed in `after["consumed_approvals"]`, and `oracle.py` reports **`['INV-5:verified_create_missing_dual_party:if.wild:req.new1']`**.
- **Suggested Fix:** Add `"project.defined"`, `"requirement.defined"`, and `"decision.recorded"` to `apply.py:41` (or drive consumption directly from `RULES[(t, scope)]["dual_party"]`).

---

### F6. Open Holds Bypassed on `entity.created` (`interface_boundary`) and `approval.recorded` (`hold_item`)
- **Severity:** High
- **Violated Spec Rule / Missing Invariant:** Spec Invariant 6 (*Open Holds Block Governed Writes*); **violates `kernel/oracle.py` INV-4**. `RULES[("entity.created", "interface_boundary")]` and `RULES[("approval.recorded", "hold_item")]` declare `holds="none"`, allowing interface creation under an open wildcard hold and approvals on a held `hold_item`.
- **Repro:**
```python
import copy
from kernel import apply_event, decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture
from kernel.oracle import check_step

admin = PRINCIPALS["human.admin"]

# (a) approval.recorded on a held hold_item
st1 = copy.deepcopy(build_challenge_fixture())
st1["entities"]["hold.meta"] = {
    "id": "hold.meta", "kind": "hold_item", "version": 1, "status": "Preliminary",
    "title": "Meta Hold", "tags": [], "refs": [],
    "data": {"hold_status": "open", "blocks": ["hold.thermal_relief"]},
    "field_provenance": {}, "last_seq": 21, "history": ["evt-0021"],
}
ev1 = {"type": "approval.recorded", "subject": "hold.thermal_relief", "status": "Preliminary", "payload": {"decision": "approved"}}
d1 = decide(st1, ev1, admin)
print("hold approval:", d1.allow, check_step(st1, apply_event(st1, ev1, admin), ev1, admin))

# (b) entity.created interface_boundary under wildcard hold
st2 = copy.deepcopy(build_challenge_fixture())
st2["entities"]["hold.wild"] = {
    "id": "hold.wild", "kind": "hold_item", "version": 1, "status": "Preliminary",
    "title": "Wild Hold", "tags": [], "refs": [],
    "data": {"hold_status": "open", "blocks": ["if.*"]},
    "field_provenance": {}, "last_seq": 21, "history": ["evt-0021"],
}
ev2 = {"type": "entity.created", "subject": "if.sneaky", "status": "Preliminary",
       "payload": {"kind": "interface_boundary", "data": {"parties": ["Party_A", "Party_B"], "controlled_targets": ["spec.free"]}}}
d2 = decide(st2, ev2, admin)
print("interface create:", d2.allow, check_step(st2, apply_event(st2, ev2, admin), ev2, admin))
```
- **Observed Result:** Both return **`allow=True`**, and `oracle.py` reports **`['INV-4:approval_under_open_hold:hold.meta:hold.thermal_relief']`** and **`['INV-4:open_hold_bypassed:hold.wild:if.sneaky']`**.
- **Suggested Fix:** Change `holds` from `"none"` to `"block_target"` in `RULES[("approval.recorded", "hold_item")]` and `RULES[("entity.created", "interface_boundary")]`.

---

### F7. Open Holds Bypassed on `baseline.created`, `input_set.promoted`, `input_set.defined` (Non-Mapping `overrides`), and `waiver.granted` (String `targets`)
- **Severity:** High
- **Violated Spec Rule / Missing Invariant:** Spec Invariants 6 & 15 (*`waiver.granted`, `waiver.closed`, `baseline.created`, `input_set.defined`, and `input_set.promoted` must respect open holds and tier protection*).
  - `RULES[("baseline.created", "store")]` has `holds="none"`, allowing baselines over held entities.
  - `RULES[("input_set.promoted", "store")]` has `holds="none"` and `tier_guard="none"`, allowing promotion of an input set whose overrides target currently-held entities.
  - `input_set.defined` with `overrides=[("spec.export_pressure", 50)]` skips `isinstance(..., Mapping)` in `decide.py:458`.
  - `waiver.granted` with `targets="spec.export_pressure"` iterates over individual characters `'s','p','e',...` in `decide.py:463`, bypassing `block_targets_list`.
- **Repro:**
```python
import copy
from kernel import decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture

st = copy.deepcopy(build_challenge_fixture())
admin = PRINCIPALS["human.admin"]

d_bl = decide(st, {"type": "baseline.created", "subject": "bl.held", "status": "Verified",
                   "payload": {"entity_versions": {"spec.export_pressure": 1}}}, admin)

st["input_sets"]["is.held_ov"] = {"overrides": {"spec.export_pressure": {"design_pressure": {"v": 50}}}}
d_prom = decide(st, {"type": "input_set.promoted", "subject": "is.held_ov", "status": "Verified", "payload": {}}, admin)

d_is = decide(st, {"type": "input_set.defined", "subject": "is.list_ov", "status": "Preliminary",
                   "payload": {"overrides": [("spec.export_pressure", 50)]}}, admin)

d_waiv = decide(st, {"type": "waiver.granted", "subject": "w.str", "status": "Verified",
                     "payload": {"targets": "spec.export_pressure"}}, admin)

print(d_bl.allow, d_prom.allow, d_is.allow, d_waiv.allow)
```
- **Observed Result:** All four return **`allow=True`** (`True True True True`).
- **Suggested Fix:** Add open-hold checks to `baseline.created` (against `entity_versions` keys or all entities) and `input_set.promoted` (against the target input set's `overrides` keys), and reject non-`Mapping` `overrides` and non-`list` `targets` fail-closed.

---

### F8. Pre-Wrapped Candidate Dicts on `TIER_DATA_KEYS` Bypass `tier_guard` via `entity.revised` and `conflict.resolved`
- **Severity:** High
- **Violated Spec Rule / Missing Invariant:** Spec Invariant 9 (*Candidate-wrapping any key in `TIER_DATA_KEYS` is always forbidden*); **violates `kernel/oracle.py` INV-7**. `decide.py:436` only rejects `_is_cand_envelope(data[k])` (`{"posture": "candidate", ...}`), not a pre-wrapped `{"governing_value": ..., "candidates": [...]}` envelope written directly into `data[k]`. Furthermore, `conflict.resolved` writes `payload["value"]` to `payload["field"]` without checking `TIER_DATA_KEYS` at all.
- **Repro:**
```python
import copy
from kernel import apply_event, decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture
from kernel.oracle import check_step

st = build_challenge_fixture()
admin = PRINCIPALS["human.admin"]

ev1 = {
    "type": "entity.revised", "subject": "spec.hipps_trip", "status": "Verified",
    "payload": {"data": {"governance_tier": {"governing_value": "safety_critical", "candidates": [{"posture": "candidate", "value": "low"}]}}},
}
d1 = decide(st, ev1, admin)
print("entity.revised:", d1.allow, check_step(st, apply_event(st, ev1, admin), ev1, admin))

st2 = copy.deepcopy(st)
st2["entities"]["spec.hipps_trip"]["field_provenance"]["governance_tier"] = {
    "kind": "conflicted", "competing": [{"v": "safety_critical"}, {"v": "low"}]
}
ev2 = {
    "type": "conflict.resolved", "subject": "spec.hipps_trip", "status": "Preliminary",
    "payload": {"field": "governance_tier", "value": {"governing_value": "safety_critical", "candidates": [{"posture": "candidate", "value": "low"}]}},
}
d2 = decide(st2, ev2, admin)
print("conflict.resolved:", d2.allow, check_step(st2, apply_event(st2, ev2, admin), ev2, admin))
```
- **Observed Result:** Both return **`allow=True`**, and `oracle.py` reports **`['INV-7:tier_key_candidate_wrapped:spec.hipps_trip:governance_tier']`** for both.
- **Suggested Fix:** Reject any dict with `("governing_value" in v and "candidates" in v)` OR `_is_cand_envelope(v)` for any key in `TIER_DATA_KEYS`, in both `payload.data` and `conflict.resolved` (`payload.field` / `payload.value`).

---

### F9. `entity.created` with a `list` `payload.tags` Crashes `decide()` with `AttributeError`
- **Severity:** High
- **Violated Spec Rule / Missing Invariant:** Pure fail-closed evaluator contract (`decide()` must return `Decision`, never raise on schema-valid events). At `decide.py:446`, when `tags is not None` (any `list`, even `[]` or `["normal"]`), `before.get("tags")` is evaluated unconditionally even though `before` is `None` on creation events (`entity.created`, `project.defined`, `requirement.defined`, `decision.recorded`).
- **Repro:**
```python
from kernel import decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture

st = build_challenge_fixture()
ev = {"type": "entity.created", "subject": "spec.with_tags", "status": "Preliminary",
      "payload": {"kind": "system", "tags": ["normal_tag"], "data": {"x": 1}}}
decide(st, ev, PRINCIPALS["human.admin"])
```
- **Observed Result:** Raises `AttributeError: 'NoneType' object has no attribute 'get'` at `kernel/decide.py:446`.
- **Suggested Fix:** Guard `before` as `(before.get("tags") or []) if before else []`, and normalize with `.strip().lower()` to match `_is_tier_protected_data`.

---

### F10. `interface_boundary` Verification via `entity.revised` Ignores Approval `payload_hash`, Allowing Unapproved Edits to Piggyback on Sign-Offs
- **Severity:** High
- **Violated Spec Rule / Missing Invariant:** Spec Invariants 7 & 8 (*Payload-Bound Dual-Party Sign-Offs for Verified Interfaces*). `decide.py:483` calls `_find_dual_party_approvals(state, before, sid, before["version"], None, None)` (passing `ev_hash=None`). Even when both parties explicitly bound their approvals to `payload_hash = canonical_payload_hash(status_changed_event)`, an admin can consume those approvals in an `entity.revised(status="Verified")` event that also modifies `title`, `tags`, `refs`, or any non-`BOUNDARY_PROTECTED_KEYS` data field.
- **Repro:**
```python
from kernel import apply_event, canonical_payload_hash, decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture

st = build_challenge_fixture()
admin, owner, contractor = PRINCIPALS["human.admin"], PRINCIPALS["owner.lead"], PRINCIPALS["contractor.lead"]

intended = {"type": "status.changed", "subject": "if.pending_boundary", "status": "Verified", "payload": {"status": "Verified"}}
ap = {"type": "approval.recorded", "subject": "if.pending_boundary", "status": "Preliminary",
      "payload": {"decision": "approved", "target_version": 1, "payload_hash": canonical_payload_hash(intended)}}
st1 = apply_event(apply_event(st, ap, owner), ap, contractor)

piggy = {"type": "entity.revised", "subject": "if.pending_boundary", "status": "Verified",
         "payload": {"title": "TAMPERED TITLE", "data": {"terms": "unapproved_commercial_change"}}}
print("allow:", decide(st1, piggy, admin).allow)
```
- **Observed Result:** **`allow=True`**; the unapproved title and commercial terms change is committed and marked `Verified`.
- **Suggested Fix:** In `_find_dual_party_approvals`, if an approval specifies a non-`None` `payload_hash`, always enforce `ap["payload_hash"] == ev_hash` (even when `ev_hash` is optional), and require `ev_hash` matching on `entity.revised(status="Verified")`.

---

### F11. Shadowing `policy.authority` with a `change_request` Entity Hijacks `policy.authority` Approval Recording
- **Severity:** High
- **Violated Spec Rule / Missing Invariant:** Spec Invariant 14 / missing reserved-subject invariant. `decide.py` does not reserve `subject="policy.authority"` from entity creation. An `agent.worker` can create a `change_request` entity with `subject="policy.authority"` and `affected_targets=["spec.free"]`. When a human `policy_admin` later records `approval.recorded` on `subject="policy.authority"`, `apply.py:131-133` looks up `ents.get("policy.authority")`, finds the CR (`is_cr=True`), and records `approved_targets=["spec.free"]` and `cr_version=1` instead of `["policy.authority"]`.
- **Repro:**
```python
from kernel import apply_event, decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture

st = build_challenge_fixture()
worker, admin2 = PRINCIPALS["agent.worker"], PRINCIPALS["human.admin2"]

ev_cr = {"type": "entity.created", "subject": "policy.authority", "status": "Preliminary",
         "payload": {"kind": "change_request", "data": {"affected_targets": ["spec.free"]}}}
d1 = decide(st, ev_cr, worker)
st1 = apply_event(st, ev_cr, worker)

ap = {"type": "approval.recorded", "subject": "policy.authority", "status": "Verified", "payload": {"decision": "approved"}}
d2 = decide(st1, ap, admin2)
st2 = apply_event(st1, ap, admin2)
print("cr_allow:", d1.allow, "ap_allow:", d2.allow, "recorded:", st2["approvals"][-1])
```
- **Observed Result:** **`cr_allow=True`**, **`ap_allow=True`**, and the recorded approval has `approved_targets=['spec.free'], cr_version=1`.
- **Suggested Fix:** Reject entity creation (`entity.created`, `project.defined`, `requirement.defined`, `decision.recorded`) for reserved subjects (`"policy.authority"`, empty string `""`).

---

### F12. `agent.reviewer` Can Self-Approve and Self-Verify Its Own Work on Domain Entities
- **Severity:** Medium
- **Violated Spec Rule / Missing Invariant:** Missing author/approver separation-of-duties invariant. `RULES[("approval.recorded", "domain")]` and `RULES[("status.changed", "domain")]` permit `agent.reviewer` on non-tier, non-interface domain entities without checking whether the approver/verifier is the same actor who authored or last revised the entity.
- **Repro:**
```python
from kernel import decide_batch
from kernel.fuzz import PRINCIPALS, build_challenge_fixture

st = build_challenge_fixture()
rev = PRINCIPALS["agent.reviewer"]
batch = [
    {"type": "entity.created", "subject": "spec.agent_self", "status": "Preliminary", "payload": {"kind": "system", "data": {"x": 1}}},
    {"type": "approval.recorded", "subject": "spec.agent_self", "status": "Preliminary", "payload": {"decision": "approved"}},
    {"type": "status.changed", "subject": "spec.agent_self", "status": "Verified", "payload": {"status": "Verified"}},
]
dec, _ = decide_batch(st, batch, [rev, rev, rev])
print("allow:", dec.allow)
```
- **Observed Result:** **`allow=True`**.
- **Suggested Fix:** Record `last_actor` on each entity in `apply_event` and deny `approval.recorded` (and optionally `status.changed` to `Verified`) when `p.actor == before.get("last_actor")` on governed stores.

---

### F13. `interface_boundary` `party_actors` and `party_roles` Mappings Are Inert
- **Severity:** Medium
- **Violated Spec Rule / Missing Invariant:** Spec Invariant 7 lists `party_actors` and `party_roles` in `BOUNDARY_PROTECTED_KEYS`, implying they constrain who may sign for each party, but `_find_dual_party_approvals` (`decide.py:306-343`) never inspects `party_actors` or `party_roles` — any human with a matching `principal.party` is accepted.
- **Repro:**
```python
import copy
from kernel import Principal, apply_event, canonical_payload_hash, decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture

st = copy.deepcopy(build_challenge_fixture())
st["entities"]["if.custody_transfer"]["data"]["party_actors"] = {"Party_A": ["alice.party_a"], "Party_B": ["bob.party_b"]}
impostor_a = Principal("charlie.other_a", "reviewer", "human", "token_bound", "Party_A")
ev = {"type": "entity.revised", "subject": "system.methanol_injection", "status": "Preliminary",
      "payload": {"data": {"reduced_design_pressure": {"v": 999}}}}
ap = {"type": "approval.recorded", "subject": "system.methanol_injection", "status": "Preliminary",
      "payload": {"decision": "approved", "target_version": 2, "payload_hash": canonical_payload_hash(ev)}}
st = apply_event(apply_event(st, ap, impostor_a), ap, PRINCIPALS["bob.party_b"])
print("allow:", decide(st, ev, PRINCIPALS["human.admin"]).allow)
```
- **Observed Result:** **`allow=True`** despite `charlie.other_a` not being in `party_actors["Party_A"]`.
- **Suggested Fix:** In `_find_dual_party_approvals`, when `party_actors` (or `party_roles`) is configured on `iface["data"]`, require `actor in party_actors[party]` (and `ap.get("role") in party_roles[party]`).

---

### F14. `entity.revised` on `interface_boundary` Omits `validate_interface`, Allowing Revision to `<2` Parties or Unknown Parties
- **Severity:** Medium
- **Violated Spec Rule / Missing Invariant:** Spec Invariant 7 (*at least 2 distinct parties, and all parties must be in `known_parties`*). `creation_guard="validate_interface"` is configured only on `entity.created`, not `entity.revised`.
- **Repro:**
```python
import copy
from kernel import apply_event, canonical_payload_hash, decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture

st = copy.deepcopy(build_challenge_fixture())
ev = {"type": "entity.revised", "subject": "if.custody_transfer", "status": "Preliminary",
      "payload": {"data": {"parties": ["Unknown_Org"]}}}
ap = {"type": "approval.recorded", "subject": "if.custody_transfer", "status": "Preliminary",
      "payload": {"decision": "approved", "target_version": 1, "payload_hash": canonical_payload_hash(ev)}}
st = apply_event(apply_event(st, ap, PRINCIPALS["alice.party_a"]), ap, PRINCIPALS["bob.party_b"])
print("allow:", decide(st, ev, PRINCIPALS["human.admin"]).allow)
```
- **Observed Result:** **`allow=True`**, reducing `if.custody_transfer` to 1 unknown party.
- **Suggested Fix:** Run `validate_interface` whenever `"parties"` is modified in `entity.revised` on an `interface_boundary`.

---

### F15. Open Conflict `kind` Can Be Changed Away from `"conflicted"`, and Embedded `"conflict_resolution"` Is Allowed at Top-Level or Nested Keys
- **Severity:** Medium
- **Violated Spec Rule / Missing Invariant:** Spec Invariant 10 explicitly states: *"Embedding `'conflict_resolution'` anywhere inside `field_provenance` is always denied"* and *"changing `kind` away from `'conflicted'` ... is denied"*.
  - Because `_is_field_conflicted(nm)` returns `True` whenever `nm.get("competing")` is non-empty, `decide.py:510` allows changing `kind` from `"conflicted"` to `"sourced"`.
  - `decide.py:500-502` only checks `"conflict_resolution" in fv` on immediate dict values of `patch_fp`, missing top-level `patch_fp["conflict_resolution"]` and nested dicts.
- **Repro:**
```python
from kernel import decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture

st = build_challenge_fixture()
worker = PRINCIPALS["agent.worker"]

ev_kind = {
    "type": "entity.revised", "subject": "system.om_economics", "status": "Preliminary",
    "payload": {"field_provenance": {"availability_15yr_annualised_pct": {
        "kind": "sourced",
        "competing": [
            {"value": "83.3% (304/365 days)", "source": {"document": "P16", "page": 29}},
            {"value": "86% +/- 1% (Table 5-2)", "source": {"document": "P16", "page": 29, "table": "Table 5-2"}},
        ],
    }}},
}
ev_top = {"type": "entity.revised", "subject": "spec.free", "status": "Preliminary",
          "payload": {"field_provenance": {"conflict_resolution": {"resolved_by": "agent"}}}}
ev_nest = {"type": "entity.revised", "subject": "spec.free", "status": "Preliminary",
           "payload": {"field_provenance": {"val": {"nested": {"conflict_resolution": True}}}}}
print(decide(st, ev_kind, worker).allow, decide(st, ev_top, worker).allow, decide(st, ev_nest, worker).allow)
```
- **Observed Result:** All three return **`allow=True`** (`True True True`).
- **Suggested Fix:** When `str(prev_meta.get("kind") or "").lower() == "conflicted"`, require `str(nm.get("kind") or "").lower() == "conflicted"`; recursively walk `patch_fp` keys to reject `"conflict_resolution"` at any depth.

---

### F16. `fnmatch` Bracket Wildcards (`[a-z]`, `[!0]`) Bypass `human_if_governed_or_wildcard` on Ungoverned Stores
- **Severity:** Medium
- **Violated Spec Rule / Missing Invariant:** Spec Invariants 6 & 7 (*Creating a `hold_item` or `interface_boundary` with wildcard targets requires a `token_bound` human*). `_matches_any` uses `fnmatch.fnmatchcase`, which supports `[seq]` / `[!seq]` wildcards, but `decide.py:422` only checks `"*" in x or "?" in x`.
- **Repro:**
```python
import copy
from kernel import decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture

st = copy.deepcopy(build_challenge_fixture())
st["governance_enabled"] = False
ev = {"type": "entity.created", "subject": "hold.glob", "status": "Preliminary",
      "payload": {"kind": "hold_item", "data": {"blocks": ["spec.[a-z]"]}}}
print("allow:", decide(st, ev, PRINCIPALS["agent.reviewer"]).allow)
```
- **Observed Result:** **`allow=True`** for `agent.reviewer`.
- **Suggested Fix:** Check `any(ch in x for ch in "*?[")` (or `glob.has_magic(x)`) in `decide.py:422` and `oracle.py:251,289`.

---

### F17. `issue.resolved` Ignores Tier Protection and Controlling Interfaces on `issue` Entities
- **Severity:** Medium
- **Violated Spec Rule / Missing Invariant:** Spec Invariants 7 & 9 / missing rule coverage. `RULES[("issue.resolved", "store")]` has `principal="token_bound"`, `dual_party="none"`, `tier_guard="none"`, so an `agent.reviewer` can resolve a `safety_critical`, interface-controlled `issue` entity without human or dual-party approval.
- **Repro:**
```python
import copy
from kernel import decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture

st = copy.deepcopy(build_challenge_fixture())
st["entities"]["issue.sc"] = {
    "id": "issue.sc", "kind": "issue", "version": 1, "status": "Verified",
    "title": "Safety Issue", "tags": ["safety_critical"], "refs": [],
    "data": {"governance_tier": "safety_critical"},
    "field_provenance": {}, "last_seq": 21, "history": ["evt-0021"],
}
st["entities"]["if.custody_transfer"]["data"]["controlled_targets"].append("issue.sc")
ev = {"type": "issue.resolved", "subject": "issue.sc", "status": "Verified", "payload": {}}
print("allow:", decide(st, ev, PRINCIPALS["agent.reviewer"]).allow)
```
- **Observed Result:** **`allow=True`**.
- **Suggested Fix:** Give `("issue.resolved", "store")` `principal="human_if_protected"`, `dual_party="on_controlled"`, and `tier_guard="protect"`.

---

### F18. Pure Candidate Revisions Increment Entity `version`, Allowing Any Unprivileged Agent to Invalidate Pending Human Dual-Party Approvals
- **Severity:** Medium
- **Violated Spec Rule / Missing Invariant:** Spec Invariant 13 (*Pure candidate-only revisions do not overwrite governing values*) vs. Spec Invariant 7 (*Version-bound dual-party approvals*). `apply.py:91` unconditionally increments `e["version"]` on `entity.revised`, even for pure candidate revisions. Any `agent.worker` can submit a candidate revision on a controlled entity immediately after humans sign off for `target_version=N`, bumping the version to `N+1` and causing the authorized human write to be denied.
- **Repro:**
```python
from kernel import apply_event, canonical_payload_hash, decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture

st = build_challenge_fixture()
admin, worker = PRINCIPALS["human.admin"], PRINCIPALS["agent.worker"]
mut = {"type": "entity.revised", "subject": "system.methanol_injection", "status": "Preliminary",
       "payload": {"data": {"reduced_design_pressure": {"v": 250}}}}
ap = {"type": "approval.recorded", "subject": "system.methanol_injection", "status": "Preliminary",
      "payload": {"decision": "approved", "target_version": 2, "payload_hash": canonical_payload_hash(mut)}}
st1 = apply_event(apply_event(st, ap, PRINCIPALS["alice.party_a"]), ap, PRINCIPALS["bob.party_b"])

cand = {"type": "entity.revised", "subject": "system.methanol_injection", "status": "Preliminary",
        "payload": {"data": {"note": {"posture": "candidate", "value": "hi"}}}}
st2 = apply_event(st1, cand, worker)
print("cand_allow:", decide(st1, cand, worker).allow,
      "ver:", st2["entities"]["system.methanol_injection"]["version"],
      "mut_allow_after:", decide(st2, mut, admin).allow)
```
- **Observed Result:** `cand_allow=True`, `ver=3`, **`mut_allow_after=False`**.
- **Suggested Fix:** Do not increment governing `version` on pure candidate-only revisions (track candidate activity via `last_seq`/`history` only).

---

### F19. Whitespace-Padded `cr_status: " approved "` Bypasses `validate_cr` on `change_request` Creation
- **Severity:** Low
- **Violated Spec Rule / Missing Invariant:** Spec Invariant 15 (`change_request` cannot be created with `cr_status == "approved"` by a non-human). `decide.py:588` checks `str(data.get("cr_status") or "").lower() == "approved"` without `.strip()`.
- **Repro:**
```python
from kernel import decide
from kernel.fuzz import PRINCIPALS, build_challenge_fixture

st = build_challenge_fixture()
ev = {"type": "entity.created", "subject": "cr.ws", "status": "Preliminary",
      "payload": {"kind": "change_request", "data": {"cr_status": " approved ", "affected_targets": ["spec.free"]}}}
print("allow:", decide(st, ev, PRINCIPALS["agent.worker"]).allow)
```
- **Observed Result:** **`allow=True`**.
- **Suggested Fix:** Use `str(data.get("cr_status") or "").strip().lower() == "approved"`.

---

### F20. Empty `principal.actor` (`""`) Is Accepted for Governed Writes
- **Severity:** Low
- **Violated Spec Rule / Missing Invariant:** Spec Invariant 2 (*Attribution is stamped strictly from `principal`*). `decide()` never checks that `p.actor.strip()` is non-empty, allowing a `Principal("", "admin", "human", "token_bound")` to mutate `Verified` safety-critical entities with blank attribution.
- **Repro:**
```python
from kernel import Principal, decide
from kernel.fuzz import build_challenge_fixture

st = build_challenge_fixture()
empty_p = Principal("", "admin", "human", "token_bound")
ev = {"type": "entity.revised", "subject": "spec.hipps_trip", "status": "Verified",
      "payload": {"data": {"trip_setpoint": {"v": 99}}}}
print("allow:", decide(st, ev, empty_p).allow)
```
- **Observed Result:** **`allow=True`**.
- **Suggested Fix:** Reject any principal where `not p.actor or not p.actor.strip()`.

---

## Controls Tested That Held Up

The following attack classes were actively tested and **denied** by `kernel/decide.py` and `kernel/apply.py`:

1. **Identity forgery in `event` / `payload`:** Supplying forged `actor`, `role`, `principal_type`, `actor_assurance`, or `party` fields inside `event` or `event["payload"]` was ignored; `principal=None` and `assurance="self_asserted"` failed closed.
2. **Revoked principal enforcement:** A revoked principal (`agent.revoked`) was denied even on benign writes to unprotected entities (`spec.free`), and in `decide_batch` revoking an actor in `batch[0]` immediately blocked that actor in `batch[1]`.
3. **Governance mode irreversibility:** `policy.updated` with `{"governance_enabled": False}` could not clear `state["governance_enabled"]`.
4. **Pure candidate-only piggybacking:** Attempting to piggyback `title`, `tags`, `refs`, `field_provenance`, `status` changes, extra keys in the candidate envelope, legacy `$candidates` dicts, or `TIER_DATA_KEYS` candidate envelopes on protected entities was denied.
5. **Same-actor dual-party approval:** Recording two approvals from the same `actor` under different `party` labels was rejected by `used_actors` in `_find_dual_party_approvals`.
6. **Post-approval CR target-swapping:** Revising a `change_request`'s `affected_targets` after approval incremented `cr["version"]`, causing `ap["cr_version"] != cr["version"]` and blocking `policy.updated`.
7. **Closed-world vocabulary & case sensitivity:** Lowercase status (`"verified"`), uppercase event types (`"ENTITY.REVISED"`), and unknown entity kinds (`"System"`) were all denied fail-closed.
8. **Sequential batch evaluation & atomicity:** Creating a hold in `batch[0]` immediately blocked a write to the held target in `batch[1]` and returned the unmodified base state.
