#!/usr/bin/env python3
"""Build a small generic v3 Phase 3 toy store (concept -> handover -> operations -> decommissioning)."""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SOT = str(REPO_ROOT / "sot.py")


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def run_sot(store_dir, *args, principals_file=None, token=None, check=True):
    cmd = [sys.executable, SOT, "--root", str(store_dir)]
    if principals_file:
        cmd += ["--principals-file", str(principals_file)]
    if token:
        cmd += ["--principal-token", token]
    cmd += list(args)
    p = subprocess.run(cmd, capture_output=True, text=True)
    if check and p.returncode != 0:
        raise RuntimeError(f"sot.py {' '.join(args)} failed ({p.returncode}):\n{p.stdout}\n{p.stderr}")
    return p


def write_toy_principals(store_dir):
    """Create a small token-bound principals.json for toy Phase 3 exercises (owner, reviewer, contractor, agent)."""
    pfile = Path(store_dir) / "principals.json"
    tokens = {
        "owner": "tok-owner-phase3",
        "reviewer": "tok-reviewer-phase3",
        "contractor": "tok-contractor-phase3",
        "agent": "tok-agent-phase3",
    }
    doc = {
        "tokens": {
            tokens["owner"]: {"actor": "alice.owner", "role": "admin", "principal_type": "human", "party": "owner"},
            tokens["reviewer"]: {"actor": "bob.reviewer", "role": "reviewer", "principal_type": "human", "party": "owner"},
            tokens["contractor"]: {"actor": "carol.contractor", "role": "contributor", "principal_type": "human", "party": "contractor"},
            tokens["agent"]: {"actor": "design-agent", "role": "contributor", "principal_type": "agent", "party": "contractor"},
        }
    }
    pfile.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    return pfile, tokens


def init_toy_phase3_store(store_dir, initial_stage="concept"):
    """Initialize a clean v3 store in concept (or specified) stage with toy principals."""
    store_dir = Path(store_dir)
    if store_dir.exists():
        shutil.rmtree(store_dir)
    store_dir.mkdir(parents=True, exist_ok=True)

    run_sot(
        store_dir, "init", str(store_dir),
        "--name", "toy-phase3-v3",
        "--title", "Toy Physical Engineering Lifecycle Store (v3 Phase 3)",
        "--actor", "builder", "--role", "admin",
    )
    mpath = store_dir / "manifest.json"
    m = json.loads(mpath.read_text(encoding="utf-8"))
    m["schema_version"] = "3.0"
    m["v3_enabled"] = True
    mpath.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")

    # Set initial stage on project entity
    sys.path.insert(0, str(REPO_ROOT))
    from sot_pkg import core
    from sot_pkg.commit_gate import commit_events_locked

    core.set_root(str(store_dir))
    st = core.cached_state()
    proj_id = next((eid for eid, e in st["entities"].items() if e.get("kind") == "project"), "project.toy_phase3_v3")
    commit_events_locked([{
        "type": "entity.revised",
        "subject": proj_id,
        "actor": "builder",
        "role": "admin",
        "rationale": f"Set initial lifecycle stage to {initial_stage}",
        "status": "Preliminary",
        "evidence": [{"kind": "statement", "ref": "initial toy stage"}],
        "payload": {"data": {"lifecycle_stage": initial_stage}},
    }])
    pfile, tokens = write_toy_principals(store_dir)
    return store_dir, pfile, tokens, proj_id


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "phase3-store"
    sdir, pfile, _toks, pid = init_toy_phase3_store(out)
    print(json.dumps({"store": str(sdir), "principals": str(pfile), "project_id": pid}, indent=2))
