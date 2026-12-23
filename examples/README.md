# Examples

`seed-permit-basis-v0.events.json` holds the unsealed event bodies that populate the
case-study store. They were appended with `python3 sot.py append`, which assigns seq,
event_id, prev_hash and hash. The calc binding's `input_set_hash`/`input_hash` were then
computed from the resolved `permit-basis-v0` snapshot and the chain resealed, so the
sealed log in `events/events.jsonl` is authoritative.

This is the populated case study (Washington County, TX house), not a blank template.
