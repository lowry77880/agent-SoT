"""Shared loader for inline JSON and @file CLI arguments."""
import json


def load_json_arg(raw):
    """Decode inline JSON or read JSON from an @file argument; pass decoded values through."""
    if not isinstance(raw, str):
        return raw
    if raw.startswith("@"):
        with open(raw[1:], encoding="utf-8") as f:
            raw = f.read()
    return json.loads(raw)
