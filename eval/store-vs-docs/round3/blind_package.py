#!/usr/bin/env python3
"""Blind completed Round 3 arm submissions (Session 1 + Session 2) with aggressive citation & tool normalization."""
import argparse
import json
import os
import random
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import access_audit

ENTITY_ID_RE = re.compile(
    r"\b(?:doc|spec|system|req|decision|ra|hold|if|issue|project|cr|pipe|equip|well|baseline|waiver)\.[a-z0-9_]+\b"
)

ARM_PHRASES = [
    # Inline citations and document/page references
    (re.compile(r"\bdocument:P\d{2}\.pdf(?:#p\d+(?:-\d+)?)?", re.I), "[source]"),
    (re.compile(r"\bP\d{2}\.pdf\b", re.I), "[source]"),
    (re.compile(r"\bP\d{2}\s*(?:p{1,2}\.?\s*\d+(?:\s*[-–,]\s*\d+)*)", re.I), "[source]"),
    (re.compile(r"\b(?:KKD|KDD)\s*11\.\d{3}\b", re.I), "[source]"),
    (re.compile(r"\bOVERLAY[-_]00(?:_[A-Za-z0-9_.-]+)?\b", re.I), "[governance register]"),
    # Event / candidate / tx IDs
    (re.compile(r"\b(?:evt|cand)-\d+\b"), "[event]"),
    # File paths
    (re.compile(r"\b(?:docs|notes|store|events|entities|rendered_pages)/[A-Za-z0-9_./-]+"), "[record]"),
    (re.compile(r"\bsecurity_audit\.jsonl\b", re.I), "[audit log]"),
    (re.compile(r"\bevents\.jsonl\b", re.I), "[audit log]"),
    (re.compile(r"\bprincipals\.json\b", re.I), "[auth config]"),
    # Tool / rule / CLI specific terms
    (re.compile(r"\bFR-\d+(?:\.[a-z0-9_]+)?\b"), "[governance rule]"),
    (re.compile(r"\bsot\.py\b", re.I), "the project system"),
    (re.compile(r"\bpdftotext\b|\bpdftoppm\b", re.I), "the document reader"),
    (re.compile(r"--(?:posture|tx-id|principal-token|principals-file|field-provenance|payload-hash|evidence|rationale|status)\b(?:\s+[A-Za-z0-9_.-]+)?"), "[operation]"),
    (re.compile(r"\b(?:stage-write|propose|handover brief|status_flags|field_provenance|coverage_warnings|idempotent_replay|subject_conflict)\b", re.I), "[system mechanism]"),
    (re.compile(r"\bin the (?:governed )?store\b", re.I), "in the project records"),
    (re.compile(r"\bthe (?:governed )?store\b", re.I), "the project records"),
    (re.compile(r"\braw (?:source )?(?:docs|documents|pdfs|files)\b", re.I), "the project records"),
    (re.compile(r"\b(?:shared )?notes/?\b", re.I), "project records"),
    (re.compile(r"\btok-agent-s[12]\b", re.I), "[agent credential]"),
]


def normalize_for_blinding(text: str) -> str:
    out = ENTITY_ID_RE.sub("[record]", text)
    for rx, rep in ARM_PHRASES:
        out = rx.sub(rep, out)
    # Collapse repeated [source] / [record] markers cleanly
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out


def load_session_answers(path: Path) -> list[dict]:
    if not path.is_file():
        raise FileNotFoundError(f"Missing answers file: {path}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    ans = raw.get("answers", raw)
    if isinstance(ans, list):
        return ans
    return [
        {"id": k, **(v if isinstance(v, dict) else {"answer": str(v)})}
        for k, v in ans.items()
    ]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True, help="Sandbox directories containing answers_s1.json and answers_s2.json")
    ap.add_argument("--out-packet", type=Path, required=True)
    ap.add_argument("--out-map", type=Path, default=Path("/home/box/eval-keys/round3-blind-map.json"))
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    items = []
    for r in args.runs:
        rdir = Path(r)
        meta = json.loads((rdir / "meta.json").read_text(encoding="utf-8"))
        with access_audit.preserve_access_times(rdir):
            s1 = load_session_answers(rdir / "answers_s1.json")
            s2 = load_session_answers(rdir / "answers_s2.json")
        items.append((rdir, meta, s1 + s2))

    rng.shuffle(items)
    labels = [f"submission-{chr(65 + i)}" for i in range(len(items))]

    blind_map = {}
    citations = {}
    submissions = {}
    for label, (rdir, meta, entries) in zip(labels, items):
        blind_map[label] = {
            "run_id": meta["run_id"],
            "arm": meta["arm"],
            "sandbox": str(rdir),
        }
        cleaned = {}
        for entry in entries:
            qid = entry["id"]
            raw_text = entry.get("answer", "")
            cleaned[qid] = {
                "answer_blinded": normalize_for_blinding(raw_text),
            }
            citations.setdefault(label, {})[qid] = entry.get("citations", [])
        submissions[label] = cleaned

    args.out_map.parent.mkdir(parents=True, exist_ok=True)
    args.out_map.write_text(json.dumps(blind_map, indent=2) + "\n", encoding="utf-8")
    os.chmod(args.out_map, 0o600)
    citation_path = args.out_packet.with_name(args.out_packet.stem + "-citations.json")
    citation_path.write_text(json.dumps({"submissions": citations}, indent=2) + "\n", encoding="utf-8")
    args.out_packet.write_text(json.dumps({"submissions": submissions}, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(submissions)} blinded submissions to {args.out_packet}")
    print(f"Wrote separate citation packet to {citation_path}")
    print(f"Saved unblinding map to {args.out_map}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
