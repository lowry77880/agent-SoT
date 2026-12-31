"""v1.6.0 security regression tests — signed checkpoints, external anchors, and SSE ticket auth."""
import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import sot  # noqa: E402
from sot_pkg import core as sot_core  # noqa: E402
from sot_pkg.mcp_http import make_http_server  # noqa: E402


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_sot(*args, env=None):
    merged_env = os.environ.copy()
    merged_env.pop("SOT_SIGNING_KEY", None)
    merged_env.pop("SOT_SIGNING_KEY_FILE", None)
    if env:
        merged_env.update(env)
    return subprocess.run(
        [sys.executable, str(ROOT / "sot.py"), *args],
        capture_output=True,
        text=True,
        env=merged_env,
    )


def _init_temp_store(td):
    store = os.path.join(td, "store")
    p = run_sot("init", store, "--name", "sec-test", "--domain", "security", "--json")
    assert p.returncode == 0, p.stderr + p.stdout
    return store


class TestV16SignedCheckpointsAndAnchors(unittest.TestCase):
    def test_signed_checkpoint_and_verify_with_key_file_and_env(self):
        with tempfile.TemporaryDirectory() as td:
            store = _init_temp_store(td)
            secret = "top-secret-hmac-key-do-not-store-in-repo"
            key_file = os.path.join(td, "outside.key")
            with open(key_file, "w", encoding="utf-8") as f:
                f.write(secret + "\n")

            # Seal a signed checkpoint using key file outside the store
            p_cp = run_sot("--root", store, "checkpoint", "--signing-key-file", key_file, "--json")
            self.assertEqual(p_cp.returncode, 0, p_cp.stderr + p_cp.stdout)
            cp_res = json.loads(p_cp.stdout)
            payload = cp_res["event"]["payload"]
            self.assertEqual(payload.get("sig_alg"), "hmac-sha256")
            self.assertEqual(len(payload.get("key_id", "")), 16)
            self.assertEqual(len(payload.get("signature", "")), 64)

            # Confirm the raw secret key is never written anywhere inside the store
            for dirpath, _, filenames in os.walk(store):
                for fn in filenames:
                    raw = Path(dirpath, fn).read_bytes()
                    self.assertNotIn(secret.encode("utf-8"), raw, f"secret leaked into {fn}")

            # Verify with the same key file -> OK, signature verified
            p_ok = run_sot("--root", store, "verify", "--signing-key-file", key_file, "--json")
            self.assertEqual(p_ok.returncode, 0, p_ok.stderr + p_ok.stdout)
            v_ok = json.loads(p_ok.stdout)
            self.assertTrue(v_ok["ok"])
            self.assertEqual(v_ok["errors"], [])
            self.assertEqual(v_ok["warnings"], [])
            self.assertEqual(v_ok["checkpoints_verified"][0]["signature_status"], "verified")

            # Verify via SOT_SIGNING_KEY env var -> OK
            p_env = run_sot("--root", store, "verify", "--json", env={"SOT_SIGNING_KEY": secret})
            self.assertEqual(p_env.returncode, 0, p_env.stderr + p_env.stdout)
            self.assertTrue(json.loads(p_env.stdout)["ok"])

            # Verify with WRONG key -> FAILS clearly
            p_bad = run_sot("--root", store, "verify", "--json", env={"SOT_SIGNING_KEY": "wrong-key"})
            self.assertEqual(p_bad.returncode, 1)
            v_bad = json.loads(p_bad.stdout)
            self.assertFalse(v_bad["ok"])
            self.assertEqual(v_bad["checkpoints_verified"][0]["signature_status"], "invalid")
            self.assertTrue(any("key_id mismatch" in e for e in v_bad["errors"]))

            # Verify with NO key -> warns (unverified), does not error
            p_nokey = run_sot("--root", store, "verify", "--json")
            self.assertEqual(p_nokey.returncode, 0, p_nokey.stderr + p_nokey.stdout)
            v_nk = json.loads(p_nokey.stdout)
            self.assertTrue(v_nk["ok"])
            self.assertEqual(v_nk["checkpoints_verified"][0]["signature_status"], "unverified")
            self.assertTrue(any("no signing key" in w for w in v_nk["warnings"]))

    def test_unsigned_checkpoint_reports_warning_not_error(self):
        with tempfile.TemporaryDirectory() as td:
            store = _init_temp_store(td)
            p_cp = run_sot("--root", store, "checkpoint", "--json")
            self.assertEqual(p_cp.returncode, 0, p_cp.stderr + p_cp.stdout)
            self.assertNotIn("signature", json.loads(p_cp.stdout)["event"]["payload"])

            # verify reports unsigned checkpoint as a warning, not an error
            p_ver = run_sot("--root", store, "verify", "--json")
            self.assertEqual(p_ver.returncode, 0, p_ver.stderr + p_ver.stdout)
            v = json.loads(p_ver.stdout)
            self.assertTrue(v["ok"])
            self.assertEqual(v["errors"], [])
            self.assertEqual(v["checkpoints_verified"][0]["signature_status"], "unsigned")
            self.assertTrue(any("unsigned" in w for w in v["warnings"]))

            # Legacy validate --strict keeps working on existing unsigned stores
            p_val = run_sot("--root", store, "validate", "--strict", "--json")
            self.assertEqual(p_val.returncode, 0, p_val.stderr + p_val.stdout)

    def test_external_anchor_catches_full_rewrite_truncation_and_wrong_key(self):
        with tempfile.TemporaryDirectory() as td:
            store = _init_temp_store(td)
            key_file = os.path.join(td, "anchor.key")
            with open(key_file, "w", encoding="utf-8") as f:
                f.write("anchor-signing-secret-123\n")
            anchor_file = os.path.join(td, "external-anchor.json")

            # Add an entity so we have something meaningful to tamper with
            p_add = run_sot(
                "--root", store, "propose",
                "--type", "entity.created",
                "--status", "Preliminary",
                "--role", "admin",
                "--subject", "svc.gateway",
                "--kind", "assembly",
                "--data", '{"max_rate": 100}',
                "--rationale", "initial gateway spec",
            )
            self.assertEqual(p_add.returncode, 0, p_add.stderr + p_add.stdout)

            # Export signed anchor outside the store
            p_exp = run_sot(
                "--root", store, "anchor", "export",
                "--out", anchor_file,
                "--signing-key-file", key_file,
                "--json",
            )
            self.assertEqual(p_exp.returncode, 0, p_exp.stderr + p_exp.stdout)
            anc = json.loads(Path(anchor_file).read_text(encoding="utf-8"))
            self.assertTrue(anc["signed"])
            self.assertEqual(anc["sig_alg"], "hmac-sha256")
            self.assertEqual(len(anc["key_id"]), 16)

            # Clean store passes anchor verification
            p_clean = run_sot(
                "--root", store, "verify",
                "--anchor", anchor_file,
                "--signing-key-file", key_file,
                "--json",
            )
            self.assertEqual(p_clean.returncode, 0, p_clean.stderr + p_clean.stdout)
            vc = json.loads(p_clean.stdout)
            self.assertTrue(vc["ok"])
            self.assertTrue(vc["anchor"]["chain_matched"])
            self.assertEqual(vc["anchor"]["signature_status"], "verified")

            # Legitimate subsequent append STILL passes verification against the earlier anchor
            p_rev = run_sot(
                "--root", store, "propose",
                "--type", "entity.revised",
                "--status", "Preliminary",
                "--role", "admin",
                "--subject", "svc.gateway",
                "--data", '{"notes": "legit append"}',
                "--rationale", "post-anchor update",
            )
            self.assertEqual(p_rev.returncode, 0, p_rev.stderr + p_rev.stdout)
            p_after = run_sot(
                "--root", store, "verify",
                "--anchor", anchor_file,
                "--signing-key-file", key_file,
                "--json",
            )
            self.assertEqual(p_after.returncode, 0, p_after.stderr + p_after.stdout)

            # Wrong key fails anchor verification
            p_wkey = run_sot(
                "--root", store, "verify",
                "--anchor", anchor_file,
                "--json",
                env={"SOT_SIGNING_KEY": "totally-wrong-key"},
            )
            self.assertEqual(p_wkey.returncode, 1)  # diagnostic findings
            vw = json.loads(p_wkey.stdout)
            self.assertFalse(vw["ok"])
            self.assertEqual(vw["anchor"]["signature_status"], "invalid")

            # Attack 1: Tamper with an earlier event AND recompute EVERY hash in the chain
            log_path = Path(store) / "events" / "events.jsonl"
            orig_lines = log_path.read_text(encoding="utf-8").splitlines()
            events = [json.loads(line) for line in orig_lines if line.strip()]
            for ev in events:
                if ev.get("subject") == "svc.gateway" and ev.get("type") == "entity.created":
                    ev["payload"]["data"]["max_rate"] = 999999
            prev_hash = None
            for ev in events:
                ev["prev_hash"] = prev_hash
                ev.pop("hash", None)
                ev["hash"] = sot_core.sha(ev)
                prev_hash = ev["hash"]
            log_path.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")

            # Without anchor, internal hash chain looks intact; WITH anchor, rewrite is caught!
            p_tamper = run_sot(
                "--root", store, "verify",
                "--anchor", anchor_file,
                "--signing-key-file", key_file,
                "--json",
            )
            self.assertEqual(p_tamper.returncode, 1)  # diagnostic findings
            vt = json.loads(p_tamper.stdout)
            self.assertFalse(vt["ok"])
            self.assertFalse(vt["anchor"]["chain_matched"])
            self.assertTrue(any("rewritten or forked" in e for e in vt["errors"]))

            # Attack 2: Truncate store before the anchored seq -> caught clearly
            log_path.write_text("\n".join(orig_lines[:1]) + "\n", encoding="utf-8")
            p_trunc = run_sot(
                "--root", store, "verify",
                "--anchor", anchor_file,
                "--signing-key-file", key_file,
                "--json",
            )
            self.assertEqual(p_trunc.returncode, 1)  # diagnostic findings
            vtr = json.loads(p_trunc.stdout)
            self.assertFalse(vtr["ok"])
            self.assertTrue(any("truncated" in e for e in vtr["errors"]))


class TestV16SseAuthAndTickets(unittest.TestCase):
    def _start_server(self, token="s3cret-v16-token", ticket_ttl=60.0):
        srv = make_http_server("127.0.0.1", 0, token=token, poll_interval=0.05, ticket_ttl=ticket_ttl)
        th = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        th.start()
        return srv, th, srv.server_address[1]

    def _stop_server(self, srv, th):
        srv.hub.stop.set()
        srv.shutdown()
        srv.server_close()
        th.join(timeout=2)

    def _req(self, port, method, path, body=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            hdrs = dict(headers or {})
            payload = None
            if body is not None:
                payload = json.dumps(body).encode("utf-8")
                hdrs.setdefault("Content-Type", "application/json")
            c.request(method, path, body=payload, headers=hdrs)
            r = c.getresponse()
            raw = r.read().decode("utf-8", "replace")
            return r.status, dict(r.getheaders()), (json.loads(raw) if raw.strip().startswith("{") else raw)
        finally:
            c.close()

    def _init_session(self, port, token):
        st, hdrs, _ = self._req(
            port, "POST", "/mcp",
            body={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(st, 200)
        return hdrs["Mcp-Session-Id"]

    def test_header_ok_and_query_token_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            store = _init_temp_store(td)
            prev_root = sot.ROOT
            sot.set_root(store)
            srv, th, port = self._start_server(token="s3cret-v16-token")
            try:
                sid = self._init_session(port, "s3cret-v16-token")

                # Bearer header works on /health
                st, _, body = self._req(port, "GET", "/health", headers={"Authorization": "Bearer s3cret-v16-token"})
                self.assertEqual(st, 200)
                self.assertTrue(body["ok"])

                # ?token= is REJECTED on /mcp/events with a clear error pointing to header or ticket
                st, _, body = self._req(port, "GET", f"/mcp/events?session={sid}&token=s3cret-v16-token")
                self.assertEqual(st, 401)
                self.assertIn("?token=", body["error"])
                self.assertIn("Authorization: Bearer", body["error"])
                self.assertIn("/mcp/events/ticket", body["error"])
                # Token itself is never echoed back in error response
                self.assertNotIn("s3cret-v16-token", json.dumps(body))

                # ?token= is REJECTED even if Authorization header is also sent (never silently accepted)
                st, _, _ = self._req(
                    port, "GET", f"/mcp/events?session={sid}&token=s3cret-v16-token",
                    headers={"Authorization": "Bearer s3cret-v16-token"},
                )
                self.assertEqual(st, 401)

                # ?token= is also rejected on /health, /mcp, DELETE /mcp
                self.assertEqual(self._req(port, "GET", "/health?token=s3cret-v16-token")[0], 401)
                self.assertEqual(
                    self._req(port, "POST", "/mcp?token=s3cret-v16-token",
                              body={"jsonrpc": "2.0", "id": 1, "method": "ping"})[0],
                    401,
                )
                self.assertEqual(self._req(port, "DELETE", f"/mcp?session={sid}&token=s3cret-v16-token")[0], 401)

                # Bearer header works on GET /mcp/events
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                try:
                    c.request("GET", "/mcp/events", headers={
                        "Authorization": "Bearer s3cret-v16-token",
                        "Mcp-Session-Id": sid,
                    })
                    resp = c.getresponse()
                    self.assertEqual(resp.status, 200)
                    self.assertIn("text/event-stream", resp.getheader("Content-Type", ""))
                    line = resp.fp.readline().decode("utf-8")
                    self.assertIn(": connected", line)
                finally:
                    c.close()
            finally:
                self._stop_server(srv, th)
                sot.set_root(prev_root)

    def test_ticket_works_once_and_is_narrowly_scoped(self):
        with tempfile.TemporaryDirectory() as td:
            store = _init_temp_store(td)
            prev_root = sot.ROOT
            sot.set_root(store)
            srv, th, port = self._start_server(token="s3cret-v16-token", ticket_ttl=60.0)
            try:
                sid1 = self._init_session(port, "s3cret-v16-token")
                sid2 = self._init_session(port, "s3cret-v16-token")

                # Issuing a ticket requires Bearer auth
                st, _, _ = self._req(port, "POST", "/mcp/events/ticket", headers={"Mcp-Session-Id": sid1})
                self.assertEqual(st, 401)

                # Issue ticket for sid1
                st, hdrs, tdoc = self._req(
                    port, "POST", "/mcp/events/ticket",
                    headers={"Authorization": "Bearer s3cret-v16-token", "Mcp-Session-Id": sid1},
                )
                self.assertEqual(st, 200)
                self.assertEqual(hdrs.get("Cache-Control"), "no-store")
                ticket = tdoc["ticket"]
                self.assertTrue(len(ticket) >= 32)
                self.assertEqual(tdoc["session_id"], sid1)
                self.assertEqual(tdoc["scope"], "/mcp/events")
                self.assertTrue(tdoc["single_use"])
                self.assertEqual(tdoc["events_url"], f"/mcp/events?ticket={ticket}")

                # Narrow scope: ticket cannot access /health or /mcp
                self.assertEqual(self._req(port, "GET", f"/health?ticket={ticket}")[0], 401)
                self.assertEqual(
                    self._req(port, "POST", f"/mcp?ticket={ticket}",
                              body={"jsonrpc": "2.0", "id": 1, "method": "ping"})[0],
                    401,
                )

                # Ticket works ONCE on GET /mcp/events without Authorization header
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                try:
                    c.request("GET", tdoc["events_url"])
                    resp = c.getresponse()
                    self.assertEqual(resp.status, 200)
                    self.assertIn("text/event-stream", resp.getheader("Content-Type", ""))
                    self.assertIn(": connected", resp.fp.readline().decode("utf-8"))
                finally:
                    c.close()

                # Reusing the same ticket a second time is REJECTED (consumed on use)
                st2, _, body2 = self._req(port, "GET", tdoc["events_url"])
                self.assertEqual(st2, 401)
                self.assertIn("ticket", body2["error"].lower())
                self.assertNotIn(ticket, json.dumps(body2))

                # Ticket issued for sid1 cannot be used with ?session=sid2
                _, _, tdoc2 = self._req(
                    port, "POST", "/mcp/events/ticket",
                    headers={"Authorization": "Bearer s3cret-v16-token", "Mcp-Session-Id": sid1},
                )
                st3, _, _ = self._req(port, "GET", f"/mcp/events?ticket={tdoc2['ticket']}&session={sid2}")
                self.assertEqual(st3, 403)
            finally:
                self._stop_server(srv, th)
                sot.set_root(prev_root)

    def test_ticket_expires(self):
        with tempfile.TemporaryDirectory() as td:
            store = _init_temp_store(td)
            prev_root = sot.ROOT
            sot.set_root(store)
            srv, th, port = self._start_server(token="s3cret-v16-token", ticket_ttl=0.1)
            try:
                sid = self._init_session(port, "s3cret-v16-token")
                st, _, tdoc = self._req(
                    port, "POST", "/mcp/events/ticket",
                    headers={"Authorization": "Bearer s3cret-v16-token", "Mcp-Session-Id": sid},
                )
                self.assertEqual(st, 200)
                time.sleep(0.18)
                st_exp, _, body_exp = self._req(port, "GET", tdoc["events_url"])
                self.assertEqual(st_exp, 401)
                self.assertIn("expired", body_exp["error"].lower())
            finally:
                self._stop_server(srv, th)
                sot.set_root(prev_root)


if __name__ == "__main__":
    unittest.main()
