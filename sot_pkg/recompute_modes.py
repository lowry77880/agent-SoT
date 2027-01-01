"""Per-binding read-mode execution for recompute."""
from .core import resolve


class RecomputeModes:
    def __init__(self, st, snap, input_set, explicit_mode, run_level):
        from .governed_reads import is_governed_reads_active
        self.st = st
        self.initial_snap = snap
        self.input_set = input_set
        self.explicit = explicit_mode
        self.run_level = run_level
        self.governed = is_governed_reads_active(st)
        self.initial = True
        self.cache = {}

    def refresh(self, st):
        self.st = st
        self.initial = False
        self.cache = {}

    def view(self, b):
        from .governed_reads import parse_read_mode, resolve_store_state_for_mode
        pinned = b.get("read_mode")
        mode = self.explicit or pinned
        if not self.governed or not mode:
            return self.st, self.initial_snap
        if self.initial and self.explicit:
            # The initial explicit projection is the caller's requested override.
            return self.st, self.initial_snap
        key = str(mode)
        if key not in self.cache:
            normalized = parse_read_mode(mode, st=self.st)
            if self.st.get("_read_mode") == normalized:
                projected = self.st
                snap = self.initial_snap if self.initial else resolve(projected, self.input_set)
            else:
                projected = resolve_store_state_for_mode(self.st, read_mode=mode)
                snap = resolve(projected, self.input_set) if self.input_set in projected.get("input_sets", {}) else self.initial_snap
                if normalized.startswith("baseline:"):
                    projected = dict(projected, bindings=self.st["bindings"])
            self.cache[key] = (projected, snap)
        return self.cache[key]

    def run(self, runnable, max_workers=None):
        groups = {}
        for i, b in enumerate(runnable):
            projected, snap = self.view(b)
            groups.setdefault((id(projected), id(snap)), (projected, snap, []))[2].append((i, b))
        out = [None] * len(runnable)
        for projected, snap, members in groups.values():
            results = self.run_level(projected, snap, [b for _, b in members], max_workers=max_workers)
            for (i, _), result in zip(members, results):
                out[i] = result
        return out

    def hashes(self, b):
        from .calcs_dag import checked_select_inputs
        from .core import sha
        projected, snap = self.view(b)
        return snap["input_set_hash"], sha(checked_select_inputs(snap, b["inputs"], st=projected, exclude_binding_id=b["id"]))
