"""Scoped memoization of store-wide read diagnostics, keyed by state and head hash."""
import contextvars
import copy
import functools
import os

_ACTIVE = contextvars.ContextVar("sot_read_diagnostics_cache", default=None)


def diagnostic_scope(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if _ACTIVE.get() is not None:
            return fn(*args, **kwargs)
        token = _ACTIVE.set({})
        try:
            return fn(*args, **kwargs)
        finally:
            _ACTIVE.reset(token)
    return wrapper


def cached_diagnostic(fn, st):
    cache = _ACTIVE.get()
    if cache is None:
        return fn(st)
    from . import core
    events = st.get("events")
    key = (
        fn.__module__, fn.__qualname__, id(st), core.ROOT,
        st.get("head_hash"), st.get("event_count"),
        len(events) if isinstance(events, list) else None,
        st.get("_read_mode"), os.environ.get("SOT_AS_OF"),
    )
    entry = cache.get(key)
    if entry is not None and entry[0] is st:
        return entry[1]
    value = fn(st)
    # Retain the state itself so its identity cannot be reused during this scope.
    cache[key] = (st, value)
    return value

def lazy_copy(value):
    if isinstance(value, LazyDict):
        return LazyDict(value.plain())
    if isinstance(value, dict):
        return LazyDict(value)
    return fast_copy(value)


def fast_copy(value, memo=None):
    """Independent copy of JSON-like store data, preserving shared references."""
    t = type(value)
    if t is dict:
        if memo is None:
            memo = {}
        ident = id(value)
        if ident in memo:
            return memo[ident]
        out = {}
        memo[ident] = out
        for k, v in value.items():
            tv = type(v)
            if tv is str or tv is int or tv is float or tv is bool or v is None:
                out[k] = v
            else:
                out[k] = fast_copy(v, memo)
        return out
    if t is list:
        if memo is None:
            memo = {}
        ident = id(value)
        if ident in memo:
            return memo[ident]
        out_list = []
        memo[ident] = out_list
        for v in value:
            tv = type(v)
            if tv is str or tv is int or tv is float or tv is bool or v is None:
                out_list.append(v)
            else:
                out_list.append(fast_copy(v, memo))
        return out_list
    if t is str or t is int or t is float or t is bool or value is None:
        return value
    if t in (LazyDict, LazyList):
        return fast_copy(value._plain(), memo)
    return copy.deepcopy(value, memo)


_SCALARS = (str, int, float, bool, type(None))


class LazyDict(dict):
    """Isolated dictionary whose nested containers are copied only when accessed."""

    def __init__(self, source):
        dict.__init__(self)
        self._pending = set()
        for k, v in source.items():
            dict.__setitem__(self, k, v)
            if type(v) not in _SCALARS:
                self._pending.add(k)

    def _own(self, key):
        value = dict.__getitem__(self, key)
        if key in self._pending:
            if type(value) is dict:
                value = LazyDict(value)
            elif isinstance(value, LazyDict):
                value = fast_copy(value)
            else:
                value = fast_copy(value)
            self._pending.discard(key)
            dict.__setitem__(self, key, value)
        return value

    def __getitem__(self, key):
        return self._own(key)

    def get(self, key, default=None):
        return self._own(key) if dict.__contains__(self, key) else default

    def __setitem__(self, key, value):
        self._pending.discard(key)
        dict.__setitem__(self, key, value)

    def __delitem__(self, key):
        dict.__delitem__(self, key)
        self._pending.discard(key)

    def setdefault(self, key, default=None):
        if dict.__contains__(self, key):
            return self._own(key)
        self[key] = default
        return default

    def pop(self, key, *default):
        if not dict.__contains__(self, key):
            return dict.pop(self, key, *default)
        value = self._own(key)
        del self[key]
        return value

    def popitem(self):
        if not self:
            raise KeyError("popitem(): dictionary is empty")
        key = next(reversed(self))
        return key, self.pop(key)

    def update(self, *args, **kwargs):
        for k, v in dict(*args, **kwargs).items():
            self[k] = v

    def clear(self):
        dict.clear(self)
        self._pending.clear()

    def items(self):
        return [(k, self._own(k)) for k in self]

    def values(self):
        return [self._own(k) for k in self]

    def plain(self):
        return {k: self._own(k) for k in self}

    def _plain(self):
        return self.plain()

    def copy(self):
        return self.plain()

    def __copy__(self):
        return self.plain()

    def __deepcopy__(self, memo):
        return copy.deepcopy(self.plain(), memo)

    def __or__(self, other):
        return self.plain() | other

    def __ror__(self, other):
        return other | self.plain()

    def __ior__(self, other):
        self.update(other)
        return self


class LazyList(list):
    pass

import threading

_REPLAY_LOCK = threading.RLock()
_REPLAY = {"root": None, "events": None, "state": None}


def replay_cached(events):
    """Replay an event list using a cached prefix keyed on its head hash.

    Returns an independent state so callers can mutate it as with core.replay().
    """
    from . import core
    events = list(events)
    if not events:
        return core.replay(events)
    with _REPLAY_LOCK:
        cached = _REPLAY["state"]
        previous = _REPLAY["events"]
        usable = False
        if cached is not None and previous is not None and _REPLAY["root"] == core.ROOT and len(previous) <= len(events):
            boundary = events[len(previous) - 1]
            usable = (
                bool(boundary.get("hash"))
                and boundary.get("hash") == cached.get("head_hash")
                and boundary.get("seq") == cached.get("head_seq")
                and events[0].get("hash") == previous[0].get("hash")
            )
        if usable:
            delta = events[len(previous):]
            expected_prev = cached.get("head_hash")
            for ev in delta:
                if ev.get("prev_hash") != expected_prev:
                    usable = False
                    break
                expected_prev = ev.get("hash")
        if usable:
            if delta:
                core.replay(delta, base_state=cached)
                previous.extend(delta)
        else:
            cached = core.replay(events)
            _REPLAY.update(root=core.ROOT, events=list(events), state=cached)
        return fast_copy(cached)
