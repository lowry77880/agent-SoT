"""v1.2.0 regression tests: RWLock concurrency, thread-local stdio capture, SSE initial-connect auto-flush, query schema."""
import http.client
import json
import os
import re
import shutil
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import sot
from sot_pkg import mcp_http
from sot_pkg.mcp_http import _RWLock, _is_mutating_mcp_call, make_http_server
from sot_pkg.mcp_server import handle_mcp_message

ROOT = Path(__file__).resolve().parent.parent


def _post_json(port, body, sid=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    h = {"Content-Type": "application/json"}
    if sid:
        h["Mcp-Session-Id"] = sid
    c.request("POST", "/mcp", json.dumps(body), h)
    r = c.getresponse()
    raw = r.read()
    resp_sid = r.getheader("Mcp-Session-Id")
    c.close()
    return r.status, resp_sid, (json.loads(raw) if raw else None)


class TestV12ConcurrencyAndSSE(unittest.TestCase):
    def test_rwlock_concurrent_readers_and_exclusive_writer(self):
        rw = _RWLock()
        barrier = threading.Barrier(4, timeout=3.0)
        active_readers = []
        active_lock = threading.Lock()
        max_concurrent = [0]

        def reader():
            with rw.read_lock():
                with active_lock:
                    active_readers.append(1)
                    max_concurrent[0] = max(max_concurrent[0], len(active_readers))
                barrier.wait()  # only succeeds if all 4 readers hold read_lock simultaneously
                with active_lock:
                    active_readers.pop()

        threads = [threading.Thread(target=reader) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=5)
        self.assertEqual(max_concurrent[0], 4, "all 4 readers must hold read_lock concurrently")

        # Exclusive writer blocks readers until released
        order = []
        writer_entered = threading.Event()
        release_writer = threading.Event()

        def writer():
            with rw.write_lock():
                order.append("writer_start")
                writer_entered.set()
                release_writer.wait(timeout=3)
                order.append("writer_end")

        def late_reader():
            writer_entered.wait(timeout=3)
            with rw.read_lock():
                order.append("reader_after_writer")

        tw = threading.Thread(target=writer)
        tr = threading.Thread(target=late_reader)
        tw.start()
        tr.start()
        writer_entered.wait(timeout=3)
        time.sleep(0.05)
        self.assertEqual(order, ["writer_start"])
        release_writer.set()
        tw.join(timeout=5)
        tr.join(timeout=5)
        self.assertEqual(order, ["writer_start", "writer_end", "reader_after_writer"])

    def test_is_mutating_mcp_call_classification(self):
        def call(name, args=None):
            return {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args or {}}}

        for ro in ("read", "query", "delta", "discover", "schema", "validate", "check-stale", "lineage", "compare"):
            self.assertFalse(_is_mutating_mcp_call(call(ro)), ro)
        self.assertFalse(_is_mutating_mcp_call(call("simulate", {"commit": False})))
        self.assertTrue(_is_mutating_mcp_call(call("simulate", {"commit": True})))
        self.assertTrue(_is_mutating_mcp_call(call("simulate", {"patch": {"commit": True}})))
        self.assertFalse(_is_mutating_mcp_call(call("propose", {"dry_run": True})))
        self.assertTrue(_is_mutating_mcp_call(call("propose", {})))
        self.assertFalse(_is_mutating_mcp_call(call("lease", {"list": True})))
        self.assertTrue(_is_mutating_mcp_call(call("lease", {"subject": "x"})))
        self.assertTrue(_is_mutating_mcp_call(call("release", {"subject": "x"})))
        self.assertFalse(_is_mutating_mcp_call({"jsonrpc": "2.0", "id": 1, "method": "resources/read", "params": {"uri": "sot://index"}}))

    def test_concurrent_reads_and_rbac_probes_no_crosstalk_no_fanout(self):
        orig = sot.ROOT
        with tempfile.TemporaryDirectory() as td:
            mg = os.path.join(td, "mg")
            shutil.copytree(ROOT / "fixtures" / "microgrid", mg)
            sot.set_root(mg)
            srv = make_http_server("127.0.0.1", 0, poll_interval=60.0)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            port = srv.server_address[1]
            try:
                # Create a subscriber session so any accidental fanout would invoke check_external_updates
                _, sub_sid, _ = _post_json(port, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
                _post_json(port, {"jsonrpc": "2.0", "id": 2, "method": "resources/subscribe",
                                  "params": {"uri": "sot://index"}}, sub_sid)

                errors = []
                barrier = threading.Barrier(12, timeout=5.0)

                with mock.patch.object(mcp_http, "check_external_updates", wraps=mcp_http.check_external_updates) as spy_ext:
                    def worker(idx):
                        try:
                            st, sid, _ = _post_json(port, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
                            if st != 200 or not sid:
                                errors.append(f"w{idx}: init failed {st}")
                                return
                            barrier.wait()
                            for it in range(5):
                                mode = idx % 4
                                if mode == 0:
                                    # Distinct entity read
                                    st, _, r = _post_json(port, {
                                        "jsonrpc": "2.0", "id": 10 + it, "method": "tools/call",
                                        "params": {"name": "read", "arguments": {"target": "site.remote_outpost", "role": "architect", "purpose": f"t{idx}"}}
                                    }, sid)
                                    body = json.loads(r["result"]["content"][0]["text"])
                                    if st != 200 or r["result"]["isError"] or body["result"]["id"] != "site.remote_outpost":
                                        errors.append(f"w{idx} read mismatch: {body}")
                                elif mode == 1:
                                    # Query entities
                                    st, _, r = _post_json(port, {
                                        "jsonrpc": "2.0", "id": 10 + it, "method": "tools/call",
                                        "params": {"name": "query", "arguments": {"kind": "entity", "id_prefix": "site.", "role": "architect"}}
                                    }, sid)
                                    body = json.loads(r["result"]["content"][0]["text"])
                                    if st != 200 or r["result"]["isError"] or body.get("kind") != "entity":
                                        errors.append(f"w{idx} query mismatch: {body}")
                                elif mode == 2:
                                    # Discover
                                    st, _, r = _post_json(port, {
                                        "jsonrpc": "2.0", "id": 10 + it, "method": "tools/call",
                                        "params": {"name": "discover", "arguments": {"role": "architect"}}
                                    }, sid)
                                    body = json.loads(r["result"]["content"][0]["text"])
                                    if st != 200 or r["result"]["isError"] or body.get("acting_role") != "architect" or "permitted_ops" not in body:
                                        errors.append(f"w{idx} discover mismatch: {list(body.keys())}")
                                else:
                                    # Unauthorized RBAC write probe (must fail cleanly without triggering fanout)
                                    st, _, r = _post_json(port, {
                                        "jsonrpc": "2.0", "id": 10 + it, "method": "tools/call",
                                        "params": {"name": "propose", "arguments": {
                                            "type": "entity.revised", "subject": "site.remote_outpost",
                                            "role": "rogue_observer", "data": {"notes": f"bad-{idx}-{it}"},
                                            "rationale": "rbac probe", "evidence": ["statement:probe"]
                                        }}
                                    }, sid)
                                    body = json.loads(r["result"]["content"][0]["text"])
                                    if st != 200 or not r["result"]["isError"] or body.get("exit_code") != 2:
                                        errors.append(f"w{idx} rbac probe unexpected: {r}")
                        except Exception as e:
                            errors.append(f"w{idx} exception: {e!r}")

                    threads = [threading.Thread(target=worker, args=(i,)) for i in range(12)]
                    for t in threads:
                        t.start()
                    for t in threads:
                        t.join(timeout=15)

                    self.assertEqual(errors, [], f"Concurrent errors/cross-talk: {errors[:5]}")
                    self.assertEqual(spy_ext.call_count, 0,
                                     f"Read-only & failed RBAC calls must not trigger SSE fanout (called {spy_ext.call_count}x)")
            finally:
                srv.hub.stop.set()
                srv.shutdown()
                srv.server_close()
                sot.set_root(orig)

    def test_sse_auto_flush_on_initial_connect_without_duplicates(self):
        orig = sot.ROOT
        with tempfile.TemporaryDirectory() as td:
            mg = os.path.join(td, "mg")
            shutil.copytree(ROOT / "fixtures" / "microgrid", mg)
            sot.set_root(mg)
            srv = make_http_server("127.0.0.1", 0, poll_interval=60.0)
            srv.hub.keepalive = 0.2
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            port = srv.server_address[1]

            def open_sse(sid, last_id=None):
                sk = socket.create_connection(("127.0.0.1", port), timeout=5)
                extra = f"Last-Event-ID: {last_id}\r\n" if last_id is not None else ""
                sk.sendall(f"GET /mcp/events HTTP/1.1\r\nHost: x\r\nMcp-Session-Id: {sid}\r\n{extra}\r\n".encode())
                return sk

            def read_ids(sk, want, timeout=3.0):
                sk.settimeout(0.5)
                buf, t0 = b"", time.time()
                while time.time() - t0 < timeout:
                    ids = [int(x) for x in re.findall(r"^id: (\d+)$", buf.decode(errors="replace"), re.M)]
                    if len(ids) >= want:
                        return ids
                    try:
                        chunk = sk.recv(65536)
                    except socket.timeout:
                        continue
                    if not chunk:
                        break
                    buf += chunk
                return [int(x) for x in re.findall(r"^id: (\d+)$", buf.decode(errors="replace"), re.M)]

            def mutate(writer_sid, req_id, note):
                st, _, resp = _post_json(port, {
                    "jsonrpc": "2.0", "id": req_id, "method": "tools/call",
                    "params": {"name": "propose", "arguments": {
                        "type": "entity.revised", "subject": "site.remote_outpost",
                        "role": "architect", "data": {"notes": note},
                        "rationale": "sse test", "evidence": ["statement:sse test"]
                    }}
                }, writer_sid)
                self.assertEqual(st, 200)
                self.assertFalse(resp["result"]["isError"], resp)

            try:
                _, sub_sid, _ = _post_json(port, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
                _, writer_sid, _ = _post_json(port, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
                _post_json(port, {"jsonrpc": "2.0", "id": 2, "method": "resources/subscribe",
                                  "params": {"uri": "sot://entities/site.remote_outpost"}}, sub_sid)

                # Emit 3 events BEFORE initial GET /mcp/events connect
                for i in range(3):
                    mutate(writer_sid, 10 + i, f"pre-connect-{i}")

                # First GET /mcp/events WITHOUT Last-Event-ID must auto-flush [1, 2, 3]
                sk1 = open_sse(sub_sid, last_id=None)
                ids1 = read_ids(sk1, want=3)
                self.assertEqual(ids1, [1, 2, 3], f"Expected initial auto-flush [1, 2, 3], got {ids1}")

                # Live event 4 arrives on same open stream
                mutate(writer_sid, 20, "live-4")
                ids_live = read_ids(sk1, want=1)
                self.assertEqual(ids_live, [4])
                sk1.close()

                # Subsequent connect WITHOUT Last-Event-ID must NOT duplicate [1..4]
                sk2 = open_sse(sub_sid, last_id=None)
                time.sleep(0.1)
                mutate(writer_sid, 21, "live-5")
                ids2 = read_ids(sk2, want=1)
                self.assertEqual(ids2, [5], f"Reconnect without Last-Event-ID must not duplicate old events, got {ids2}")
                sk2.close()

                # Explicit Last-Event-ID reconnect still replays all missed events cleanly
                mutate(writer_sid, 22, "missed-6")
                sk3 = open_sse(sub_sid, last_id=4)
                ids3 = read_ids(sk3, want=2)
                self.assertEqual(ids3, [5, 6], f"Explicit Last-Event-ID: 4 must replay [5, 6], got {ids3}")
                sk3.close()
            finally:
                srv.hub.stop.set()
                srv.shutdown()
                srv.server_close()
                sot.set_root(orig)

    def test_query_mcp_schema_clarifies_object_class_vs_entity_kinds(self):
        resp = handle_mcp_message({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
        tools = {t["name"]: t for t in resp["result"]["tools"]}
        self.assertIn("query", tools)
        props = tools["query"]["inputSchema"]["properties"]
        kind_prop = props["kind"]
        self.assertEqual(kind_prop["enum"], ["entity", "binding", "issue", "input_set"])
        desc = kind_prop.get("description", "")
        self.assertIn("object class", desc.lower())
        self.assertIn("entity_kind", desc.lower())
        self.assertIn("where", props)


if __name__ == "__main__":
    unittest.main()
