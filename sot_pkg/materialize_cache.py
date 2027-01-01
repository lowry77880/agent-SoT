"""Preserve unchanged derived files during materialization."""
import os

from . import core


def prepare_directories():
    """Remove obsolete files later, after the desired derived files have been written."""
    existing = {}
    for sub in ("entities", "input-sets", "bindings", "views"):
        d = os.path.join(core.ROOT, sub)
        os.makedirs(d, exist_ok=True)
        existing[sub] = {
            os.path.join(d, fn)
            for fn in os.listdir(d)
            if fn.endswith(".json") and not (sub == "views" and fn == "index.json")
        }
    return existing


class MaterializedFiles:
    def __init__(self):
        self.existing = prepare_directories()

    def write(self, path, obj):
        data = core._JSON_WRITER.encode(obj) + "\n"
        parent = os.path.dirname(path)
        os.makedirs(parent, exist_ok=True)
        try:
            with open(path, "rb") as f:
                same = f.read() == data.encode("utf-8")
        except FileNotFoundError:
            same = False
        if not same:
            with open(path, "w", encoding="utf-8") as f:
                f.write(data)
        sub = os.path.basename(parent)
        if sub in self.existing:
            self.existing[sub].discard(path)

    def finish(self):
        for paths in self.existing.values():
            for path in paths:
                if os.path.exists(path):
                    os.remove(path)
