"""Shared CLI + MCP harness for burned-scenario acceptance tests.

Runs every command through the real CLI (sot.py) and real stdio MCP server
(sot.py mcp), verifying rule codes via tests.rejection_helpers and asserting
zero-mutation deltas on every rejected write.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SOT = str(ROOT / "sot.py")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sot_pkg import core  # noqa: E402
from tests.rejection_helpers import assert_rejected_result  # noqa: E402


class AcceptanceHarness:
    """Reusable CLI/MCP runner with mutation-delta and strict-validation checks."""

    def __init__(self, tc, tmp_dir):
        self.tc = tc
        self.base = Path(tmp_dir)
        self.pfile = self.base / "principals.json"
        self.tokens = {}
        self.skipped_steps = []
        self._mcp_procs = {}

    def close(self):
        for proc in self._mcp_procs.values():
            try:
                for stream in (proc.stdin, proc.stdout, proc.stderr):
                    if stream:
                        try:
                            stream.close()
                        except Exception:
                            pass
                proc.wait(timeout=3)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        self._mcp_procs.clear()

    def write_principals(self, principals_by_token):
        self.tokens = dict(principals_by_token)
        self.pfile.write_text(json.dumps(principals_by_token, indent=2), encoding="utf-8")
        return str(self.pfile)

    def event_log_path(self, store):
        return Path(store) / "events" / "events.jsonl"

    def log_bytes(self, store):
        p = self.event_log_path(store)
        return p.read_bytes() if p.exists() else b""

    def event_count(self, store):
        p = self.event_log_path(store)
        if not p.exists():
            return 0
        return sum(1 for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip())

    def state(self, store):
        return core.replay(core.load_events(str(self.event_log_path(store))))

    def write_calc(self, store, name, code):
        cdir = Path(store) / "calcs"
        cdir.mkdir(parents=True, exist_ok=True)
        fname = name if name.endswith(".py") else f"{name}.py"
        sp = cdir / fname
        sp.write_text(code, encoding="utf-8")
        return str(sp), hashlib.sha256(code.encode("utf-8")).hexdigest()

    def cli(self, store, *args, token=None, as_of=None, no_principals=False):
        cmd = [sys.executable, SOT]
        if args and args[0] != "init":
            cmd += ["--root", str(store)]
        if not no_principals and self.pfile.exists() and token is not None:
            cmd += ["--principals-file", str(self.pfile), "--principal-token", str(token)]
        cmd += list(args)
        env = dict(os.environ)
        if as_of:
            env["SOT_AS_OF"] = str(as_of)
        return subprocess.run(cmd, cwd=str(ROOT), env=env, text=True, capture_output=True)

    def cli_ok(self, store, *args, token=None, as_of=None, delta=None, expect_json=True):
        before = self.event_count(store) if delta is not None else None
        p = self.cli(store, *args, token=token, as_of=as_of)
        self.tc.assertEqual(
            p.returncode, 0,
            f"CLI failed ({args}):\nSTDOUT: {p.stdout}\nSTDERR: {p.stderr}",
        )
        if delta is not None:
            after = self.event_count(store)
            self.tc.assertEqual(after - before, delta, f"Unexpected event delta for {args}: {before} -> {after}")
        if not expect_json:
            return p.stdout
        return json.loads(p.stdout)

    def cli_reject(self, store, *args, codes, token=None, as_of=None, msg=None, no_principals=False):
        before = self.log_bytes(store)
        p = self.cli(store, *args, token=token, as_of=as_of, no_principals=no_principals)
        assert_rejected_result(self.tc, p, codes, msg=msg)
        self.tc.assertEqual(
            self.log_bytes(store), before,
            f"Rejected CLI call mutated events.jsonl ({args})",
        )
        return p

    def _get_mcp_proc(self, store, token, no_principals):
        key = (str(store), token, bool(no_principals))
        proc = self._mcp_procs.get(key)
        if proc is not None and proc.poll() is None:
            return proc
        cmd = [sys.executable, SOT, "--root", str(store)]
        if not no_principals and self.pfile.exists() and token is not None:
            cmd += ["--principals-file", str(self.pfile), "--principal-token", str(token)]
        cmd += ["mcp"]
        proc = subprocess.Popen(
            cmd, cwd=str(ROOT), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True,
        )
        init_req = {"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}}
        proc.stdin.write(json.dumps(init_req) + "\n")
        proc.stdin.flush()
        proc.stdout.readline()
        self._mcp_procs[key] = proc
        return proc

    def mcp(self, store, tool, arguments, token=None, as_of=None, no_principals=False):
        if as_of:
            # One-shot subprocess when SOT_AS_OF differs
            cmd = [sys.executable, SOT, "--root", str(store)]
            if not no_principals and self.pfile.exists() and token is not None:
                cmd += ["--principals-file", str(self.pfile), "--principal-token", str(token)]
            cmd += ["mcp"]
            env = dict(os.environ, SOT_AS_OF=str(as_of))
            reqs = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool, "arguments": arguments}},
            ]
            p = subprocess.run(
                cmd, cwd=str(ROOT), env=env,
                input="\n".join(json.dumps(r) for r in reqs) + "\n",
                text=True, capture_output=True,
            )
            lines = [ln for ln in p.stdout.splitlines() if ln.strip()]
            raw = json.loads(lines[-1]) if lines else {"error": p.stderr.strip()}
        else:
            proc = self._get_mcp_proc(store, token, no_principals)
            req = {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool, "arguments": arguments}}
            proc.stdin.write(json.dumps(req) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            raw = json.loads(line) if line.strip() else {"error": "empty MCP response"}

        if "error" in raw:
            return True, raw["error"], raw
        res = raw.get("result") or {}
        txt = ((res.get("content") or [{}])[0]).get("text", "")
        try:
            parsed = json.loads(txt)
        except Exception:
            parsed = {"text": txt}
        return bool(res.get("isError")), parsed, raw

    def mcp_ok(self, store, tool, arguments, token=None, as_of=None, delta=None):
        before = self.event_count(store) if delta is not None else None
        is_err, parsed, raw = self.mcp(store, tool, arguments, token=token, as_of=as_of)
        self.tc.assertFalse(is_err, f"MCP {tool} failed: {raw}")
        if delta is not None:
            after = self.event_count(store)
            self.tc.assertEqual(after - before, delta, f"Unexpected MCP event delta for {tool}: {before} -> {after}")
        return parsed

    def mcp_reject(self, store, tool, arguments, codes, token=None, as_of=None, msg=None, no_principals=False):
        before = self.log_bytes(store)
        _, parsed, raw = self.mcp(store, tool, arguments, token=token, as_of=as_of, no_principals=no_principals)
        assert_rejected_result(self.tc, raw, codes, msg=f"{msg} :: raw={str(raw)[:400]}" if msg else None)
        self.tc.assertEqual(
            self.log_bytes(store), before,
            f"Rejected MCP {tool} mutated events.jsonl",
        )
        return parsed

    def init_v3_store(
        self, store, name, *, admin_token, admin_actor,
        test_mode=False, with_governance=True, with_gr=True, with_cq=True, with_cases=True,
    ):
        args = ["init", str(store), "--name", name, "--v3", "--role", "admin", "--actor", admin_actor]
        if test_mode:
            args.append("--test-mode")
        p = self.cli(store, *args, token=admin_token)
        self.tc.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        if with_governance:
            self.cli_ok(
                store, "propose", "--type", "store.governance_enabled", "--subject", "store",
                "--role", "admin", "--actor", admin_actor, "--rationale", "enable governance",
                "--evidence", "note:init",
                "--payload", json.dumps({"mode": "enforce"}), token=admin_token,
            )
        if with_gr:
            self.cli_ok(
                store, "governed-reads", "migrate", "--apply",
                "--role", "admin", "--actor", admin_actor, "--rationale", "enable governed reads",
                token=admin_token,
            )
        if with_cq:
            self.cli_ok(
                store, "calc-qual", "migrate", "--apply",
                "--role", "admin", "--actor", admin_actor, "--rationale", "enable calc qualification",
                token=admin_token,
            )
        if with_cases:
            self.cli_ok(
                store, "store", "enable-experimental", "--feature", "multicase",
                "--role", "admin", "--actor", admin_actor, "--rationale", "opt into experimental multi-case",
                token=admin_token,
            )
            self.cli_ok(
                store, "cases", "migrate", "--apply",
                "--role", "admin", "--actor", admin_actor, "--rationale", "enable multi-case",
                token=admin_token,
            )

    def validate_strict(self, store, *, allow_warnings=False):
        p = self.cli(store, "validate", "--strict", "--json")
        doc = json.loads(p.stdout)
        self.tc.assertEqual(doc.get("errors"), [], f"validate errors in {store}: {doc}")
        if not allow_warnings:
            self.tc.assertEqual(p.returncode, 0, f"validate --strict failed in {store}: {doc}")
            self.tc.assertEqual(doc.get("warnings"), [], f"validate warnings in {store}: {doc}")
        return doc

    def replay_matches(self, store):
        store = Path(store)
        rdir = self.base / f"replay_{store.name}"
        if rdir.exists():
            shutil.rmtree(rdir)
        (rdir / "events").mkdir(parents=True, exist_ok=True)
        shutil.copy2(store / "manifest.json", rdir / "manifest.json")
        shutil.copy2(store / "events" / "events.jsonl", rdir / "events" / "events.jsonl")
        if (store / "calcs").is_dir():
            shutil.copytree(store / "calcs", rdir / "calcs")
        orig = self.state(store)
        rep = self.state(rdir)
        self.tc.assertEqual(orig["entities"], rep["entities"])
        self.tc.assertEqual(orig["bindings"], rep["bindings"])
        self.tc.assertEqual(orig.get("v3_cases"), rep.get("v3_cases"))
        self.tc.assertEqual(orig.get("baselines"), rep.get("baselines"))
        return rep

    def skip_step(self, step_id, reason):
        self.skipped_steps.append((step_id, reason))
