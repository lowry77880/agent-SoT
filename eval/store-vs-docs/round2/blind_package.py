#!/usr/bin/env python3
"""Blind completed Round 2 arm submissions with citation separation & entity-ID normalization."""
import argparse
import json
import os
import random
import re
from pathlib import Path

ENTITY_ID_RE = re.compile(
    r"\b(?:pipe|equip|well|req|decision|issue|cr|baseline|waiver)\.[a-z0-9_]+\b"
)
ARM_PHRASES = [
    (re.compile(r"\bevt-\d+\b|\bcand-\d+\b"), "[event]"),
    (re.compile(r"\b(?:docs|notes)/[A-Za-z0-9_./-]+"), "[record]"),
    (re.compile(r"\b(?:TR|CR|MEMO)-\d+[A-Za-z0-9_.-]*\.txt\b"), "[record]"),
    (re.compile(r"\bstore/[A-Za-z0-9_./-]+"), "[record]"),
    (re.compile(r"--(?:posture|tx-id)\b(?:\s+candidate\b)?"), "[operation]"),
    (re.compile(r"\b(?:idempotent_replay|subject_conflict)\b"), "[operation result]"),
    (re.compile(r"\bin the governed store\b", re.I), "in the project records"),
    (re.compile(r"\bthe governed store\b", re.I), "the project records"),
    (re.compile(r"\bthe store\b", re.I), "the project records"),
    (re.compile(r"\bsot\.py\b", re.I), "the project tool"),
    (re.compile(r"\braw (?:source )?(?:docs|documents|files)\b", re.I), "the project records"),
    (re.compile(r"\bshared notes/?\b", re.I), "project notes"),
]

def normalize_for_blinding(text: str) -> str:
    out = ENTITY_ID_RE.sub("[record]", text)
    for rx, rep in ARM_PHRASES:
        out = rx.sub(rep, out)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out-packet", type=Path, required=True)
    ap.add_argument("--out-map", type=Path, default=Path("/home/box/eval-keys/round2-blind-map.json"))
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    items = []
    for r in args.runs:
        rdir = Path(r)
        meta = json.loads((rdir / "meta.json").read_text(encoding="utf-8"))
        ans = json.loads((rdir / "answers.json").read_text(encoding="utf-8"))
        items.append((rdir, meta, ans))

    rng.shuffle(items)
    labels = [f"submission-{chr(65 + i)}" for i in range(len(items))]

    blind_map = {}
    citations = {}
    submissions = {}
    for label, (rdir, meta, ans) in zip(labels, items):
        blind_map[label] = {
            "run_id": meta["run_id"],
            "arm": meta["arm"],
            "sandbox": str(rdir),
        }
        cleaned = {}
        raw_answers = ans.get("answers", ans)
        entries = raw_answers if isinstance(raw_answers, list) else [
            {"id": k, **(v if isinstance(v, dict) else {"answer": str(v)})}
            for k, v in raw_answers.items()
        ]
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
    citation_path.write_text(json.dumps({"submissions": citations}, indent=2) + '\n', encoding="utf-8")
    args.out_packet.write_text(json.dumps({"submissions": submissions}, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(submissions)} blinded submissions to {args.out_packet}")
    print(f"Wrote separate citation packet to {citation_path}")
    print(f"Saved unblinding map to {args.out_map}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
