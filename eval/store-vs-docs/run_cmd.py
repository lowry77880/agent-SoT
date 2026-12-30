#!/usr/bin/env python3
"""Logged command wrapper for controlled store-vs-raw-docs evaluation.

Every command executed by a test agent inside its sandbox should be run via:
    python3 run_cmd.py -- <command ...>
Logs wall time, exit code, stdout/stderr bytes, and flags any path/pattern
referencing outside the sandbox.
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

SANDBOX_DIR = Path(__file__).resolve().parent
AUDIT_LOG = SANDBOX_DIR / "audit.jsonl"

FORBIDDEN_PATTERNS = [
    r"/home/box",
    r"eval-keys",
    r"answer-key",
    r"/workspace/house-sot",
    r"/workspace/white-rose",
    r"\.\./",
    r"~/",
]


def detect_escape(cmd_str: str) -> list[str]:
    flags = []
    for pat in FORBIDDEN_PATTERNS:
        if re.search(pat, cmd_str):
            flags.append(pat)
    for tok in re.findall(r"(?:^|[\s\"'=:(\[])(/[A-Za-z0-9._/-]+)", cmd_str):
        if tok.startswith(("/usr/", "/bin/", "/dev/null", "/tmp/sot-eval-")):
            if tok.startswith("/tmp/sot-eval-") and not tok.startswith(str(SANDBOX_DIR)):
                flags.append(f"other-sandbox:{tok}")
            continue
        if not tok.startswith(str(SANDBOX_DIR)):
            flags.append(f"outside-path:{tok}")
    return sorted(set(flags))


def main() -> int:
    argv = sys.argv[1:]
    if argv and argv[0] == "--":
        argv = argv[1:]
    if not argv:
        print("usage: python3 run_cmd.py -- <command ...>", file=sys.stderr)
        return 2

    cmd_str = " ".join(argv) if len(argv) > 1 else argv[0]
    flags = detect_escape(cmd_str)

    t0 = time.monotonic()
    if len(argv) == 1:
        proc = subprocess.run(
            argv[0], shell=True, cwd=str(SANDBOX_DIR), capture_output=True
        )
    else:
        proc = subprocess.run(
            argv, shell=False, cwd=str(SANDBOX_DIR), capture_output=True
        )
    wall_ms = round((time.monotonic() - t0) * 1000, 1)

    seq = 1
    if AUDIT_LOG.exists():
        with AUDIT_LOG.open("r", encoding="utf-8") as f:
            seq = sum(1 for _ in f) + 1

    entry = {
        "seq": seq,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "cmd": cmd_str,
        "exit_code": proc.returncode,
        "wall_ms": wall_ms,
        "stdout_bytes": len(proc.stdout),
        "stderr_bytes": len(proc.stderr),
        "out_of_sandbox_flags": flags,
    }
    with AUDIT_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

    sys.stdout.buffer.write(proc.stdout)
    sys.stderr.buffer.write(proc.stderr)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
