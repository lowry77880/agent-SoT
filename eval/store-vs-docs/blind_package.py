#!/usr/bin/env python3
"""Blind completed arm submissions for an independent grader."""
import argparse
import json
import random
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True, help="Paths to completed sandbox directories")
    ap.add_argument("--out-packet", type=Path, required=True, help="Output blinded packet JSON")
    ap.add_argument("--out-map", type=Path, default=Path("/home/box/eval-keys/blind-map.json"))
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
    submissions = {}
    for label, (rdir, meta, ans) in zip(labels, items):
        blind_map[label] = {
            "run_id": meta["run_id"],
            "arm": meta["arm"],
            "sandbox": str(rdir),
        }
        cleaned = {}
        raw_answers = ans.get("answers", ans)
        if isinstance(raw_answers, list):
            for entry in raw_answers:
                qid = entry["id"]
                cleaned[qid] = {
                    "answer": entry.get("answer", ""),
                    "citations": entry.get("citations", []),
                }
        elif isinstance(raw_answers, dict):
            for qid, entry in raw_answers.items():
                if isinstance(entry, dict):
                    cleaned[qid] = {
                        "answer": entry.get("answer", ""),
                        "citations": entry.get("citations", []),
                    }
                else:
                    cleaned[qid] = {"answer": str(entry), "citations": []}
        submissions[label] = cleaned

    args.out_map.parent.mkdir(parents=True, exist_ok=True)
    args.out_map.write_text(json.dumps(blind_map, indent=2) + "\n", encoding="utf-8")
    args.out_packet.write_text(
        json.dumps({"submissions": submissions}, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote {len(submissions)} blinded submissions to {args.out_packet}")
    print(f"Saved unblinding map to {args.out_map}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
