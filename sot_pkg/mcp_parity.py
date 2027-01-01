"""Derive MCP write-tool parameters from the CLI parser so the two interfaces stay aligned."""
import argparse
import contextlib
import contextvars
import json
import os

_CAPTURE = contextvars.ContextVar("sot_mcp_parity_capture", default=False)

# Presentation-only output control and local signing credentials remain CLI-specific.
CLI_ONLY = frozenset({"json", "help", "signing_key_file"})
READ_ONLY_TOOLS = frozenset({
    "discover", "delta", "read", "query", "compare", "view", "validate", "check-stale",
    "export-delta", "lineage", "export-bundle", "impact", "schema", "may-write",
})

ALIASES = {
    ("bind-calc", "inputs"): "input",
    ("bind-calc", "expects"): "expect",
    ("propose", "change_request"): "change_request_ref",
    ("governed_classify", "fmt"): "format",
    ("governed_accept", "as_working_basis"): "working_basis",
    ("governed_accept", "change_order"): "change_order_ref",
    ("review", "comment"): "comments",
    ("pid_layout", "remove_object"): "remove_objects",
    ("pid_layout", "remove_route"): "remove_routes",
}

# Flags fixed by specialized MCP tools cannot be overridden by the caller.
FIXED = frozenset({("view_export_external", "external")})

_PARSER_CACHE = {}


def _cache():
    from . import core
    root = str(core.ROOT)
    try:
        st = os.stat(os.path.join(root, "manifest.json"))
        stamp = (st.st_mtime_ns, st.st_size, st.st_ino)
    except OSError:
        stamp = None
    key = (root, stamp)
    if key not in _PARSER_CACHE:
        if len(_PARSER_CACHE) >= 8:
            _PARSER_CACHE.pop(next(iter(_PARSER_CACHE)))
        _PARSER_CACHE[key] = {}
    return _PARSER_CACHE[key]


class _Captured(BaseException):
    def __init__(self, parser):
        self.parser = parser


_CONTEXT = contextvars.ContextVar("sot_mcp_parity_session", default=None)


def parse_cli(parser, argv):
    if _CAPTURE.get():
        raise _Captured(parser)
    return parser.parse_args(argv)


@contextlib.contextmanager
def capture_session():
    """Reuse discovered parsers only within one discovery/translation operation."""
    existing = _CONTEXT.get()
    if existing is not None:
        yield existing
        return
    cache = _cache()
    token = _CONTEXT.set(cache)
    try:
        yield cache
    finally:
        _CONTEXT.reset(token)


def cli_parser(argv):
    """Resolve the actual CLI parser without executing a command."""
    if not argv:
        return None, ()
    session = _CONTEXT.get()
    if session is None:
        with capture_session():
            return cli_parser(argv)
    from . import cli, cli_v3
    argv = [str(x) for x in argv]
    _, _, _, rest = cli_v3._strip_global_opts(argv)
    key = tuple(rest[:2])
    v3_keys = session.get("__keys__")
    if v3_keys is None:
        v3_keys = set(
            (("source", "register"), ("source", "diff"), ("source", "disposition"),
             ("source", "disposition-change"), ("view", "render-v3"),
             ("view", "verify-stamp"), ("baseline", "sign"))
            + tuple(cli_v3.SLICE2_VERB_SUBS) + tuple(cli_v3.PHASE3_VERB_SUBS)
            + tuple(cli_v3.PHASE4_VERB_SUBS) + tuple(cli_v3.PHASE5_VERB_SUBS)
            + tuple(cli_v3.GOVERNED_READS_VERB_SUBS) + tuple(cli_v3.CASES_VERB_SUBS)
        )
        session["__keys__"] = v3_keys
    is_v3 = key in v3_keys
    cache_key = key if is_v3 else ("__main__",)
    p = session.get(cache_key)
    if p is None:
        from . import core, gov_principals
        previous_principal = getattr(gov_principals._PRINCIPAL_LOCAL, "ctx", None)
        previous_assurance = core.get_actor_assurance()
        token = _CAPTURE.set(True)
        try:
            cli.main(list(key) if is_v3 else ["discover"])
        except _Captured as exc:
            p = exc.parser
            session[cache_key] = p
        finally:
            _CAPTURE.reset(token)
            # Parser discovery is observational; preserve the caller's authenticated identity.
            gov_principals._PRINCIPAL_LOCAL.ctx = previous_principal
            core.set_actor_assurance(previous_assurance)
    if p is None:
        return None, ()
    path = []
    if is_v3:
        path = list(key)
    else:
        i = 0
        while i < len(rest):
            sa = next((a for a in p._actions if isinstance(a, argparse._SubParsersAction)), None)
            if sa is None:
                break
            if rest[i] in sa.choices:
                path.append(rest[i])
                p = sa.choices[rest[i]]
                i += 1
                continue
            # Skip global options preceding the subcommand.
            if rest[i] in ("--root", "--store", "--as-of"):
                i += 2
                continue
            if rest[i].startswith(("--root=", "--store=", "--as-of=")):
                i += 1
                continue
            # Some translators place options before nested subcommands.
            opt = rest[i].split("=", 1)[0]
            action = p._option_string_actions.get(opt)
            if action is not None:
                i += 1 if "=" in rest[i] or action.nargs == 0 else 2
                continue
            break
    return p, tuple(path)


def sample(spec):
    if not isinstance(spec, dict):
        return "sample_value"
    if spec.get("enum"):
        return spec["enum"][0]
    for k in ("oneOf", "anyOf"):
        if spec.get(k):
            return sample(spec[k][0])
    t = spec.get("type")
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), "string")
    if t == "boolean":
        return True
    if t == "integer":
        return max(1, spec.get("minimum", 1))
    if t == "number":
        return 1.5
    if t == "array":
        return [sample(spec.get("items") or {"type": "string"})]
    if t == "object":
        return {k: sample(v) for k, v in (spec.get("properties") or {}).items() if k in (spec.get("required") or [])}
    if spec.get("default") not in (None, "", [], {}):
        return spec["default"]
    return "sample_value"


def sample_tool_args(tool, overrides=None):
    props = (tool.get("inputSchema") or {}).get("properties") or {}
    required = (tool.get("inputSchema") or {}).get("required") or []
    args = {}
    for k, spec in props.items():
        # Action selectors determine which CLI subcommand a tool invokes.
        if k in required or k in ("action", "subcommand", "operation", "mode") and isinstance(spec, dict) and spec.get("enum"):
            args[k] = sample(spec)
    args.update(overrides or {})
    return args


def write_command(tool, parser):
    if parser is None or tool["name"] in READ_ONLY_TOOLS:
        return False
    dests = {a.dest for a in parser._actions}
    return bool(dests & {"dry_run", "rationale"}) or tool["name"] in {
        "lease", "release", "import-delta", "import-bundle", "checkpoint", "snapshot",
    }


def _variants(tool):
    props = (tool.get("inputSchema") or {}).get("properties") or {}
    variants = [sample_tool_args(tool)]
    for k in ("action", "subcommand", "operation"):
        spec = props.get(k)
        if isinstance(spec, dict) and spec.get("enum"):
            for value in spec["enum"]:
                v = sample_tool_args(tool, {k: value})
                if v not in variants:
                    variants.append(v)
    return variants


def mapped_name(tool, action, argv=None):
    """Return the existing MCP property corresponding to a CLI action, if any."""
    props = (tool.get("inputSchema") or {}).get("properties") or {}
    name = tool["name"]
    alias = ALIASES.get((name, action.dest))
    if alias and alias in props:
        return alias
    candidates = [action.dest]
    candidates += [o[2:].replace("-", "_") for o in action.option_strings if o.startswith("--")]
    for c in candidates:
        if c in props:
            return c
    return None


def action_schema(name, action):
    desc = action.help if isinstance(action.help, str) and action.help != argparse.SUPPRESS else ""
    if name == "bind-calc" and action.dest == "envelope_rules":
        return {"type": "object", "description": "Envelope aggregation rules for a multi-case binding."}
    if name == "bind-calc" and action.dest in ("input_contracts", "output_contract"):
        return {"type": "object", "description": desc}
    if isinstance(action, (argparse._StoreTrueAction, argparse._StoreFalseAction)):
        s = {"type": "boolean"}
    else:
        if action.type is int:
            base = {"type": "integer"}
        elif action.type is float:
            base = {"type": "number"}
        else:
            base = {"type": "string"}
        if action.choices is not None:
            base["enum"] = list(action.choices)
        if isinstance(action, (argparse._AppendAction, argparse._ExtendAction)) or action.nargs in ("+", "*", 2, 3, 4):
            s = {"type": "array", "items": base}
        else:
            s = base
    flag = next((o for o in action.option_strings if o.startswith("--")), action.dest)
    s["description"] = (desc + " " if desc else "") + "CLI: " + flag
    return s


def excluded(action):
    from .signoff_registry import PROTECTED_PAYLOAD_KEYS
    return (isinstance(action, (argparse._HelpAction, argparse._SubParsersAction))
            or action.dest in CLI_ONLY or action.dest in PROTECTED_PAYLOAD_KEYS)


def extend_tools(tools):
    with capture_session():
        return _extend_tools(tools)


def _extend_tools(tools):
    from .mcp_server import _tool_args_to_argv
    _original_tool_args_to_argv = _tool_args_to_argv.__wrapped__
    out = []
    for tool in tools:
        added = {}
        for args in _variants(tool):
            try:
                argv = _original_tool_args_to_argv(tool["name"], args)
            except (KeyError, TypeError, ValueError, AttributeError, IndexError):
                continue
            if not argv:
                continue
            parser, path = cli_parser(argv)
            if not write_command(tool, parser):
                continue
            for action in parser._actions:
                if excluded(action) or not action.option_strings:
                    continue
                if (tool["name"], action.dest) in FIXED:
                    continue
                if mapped_name(tool, action) is None:
                    added.setdefault(action.dest, action_schema(tool["name"], action))
        if not added:
            out.append(tool)
            continue
        t = dict(tool)
        schema = dict(tool.get("inputSchema") or {})
        props = dict(schema.get("properties") or {})
        props.update(added)
        schema["properties"] = props
        t["inputSchema"] = schema
        out.append(t)
    return out


def _encode(v):
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    return str(v)


def forward_generated(name, args, argv):
    if not argv or not isinstance(args, dict) or not args or name in READ_ONLY_TOOLS:
        return argv

    from .contract import build_mcp_tools
    _build_base_mcp_tools = build_mcp_tools.__wrapped__

    with capture_session():
        parser, _ = cli_parser(argv)
        tool = {"name": name, "inputSchema": {"properties": {}}}
        if not write_command(tool, parser):
            return argv
        by_dest = {a.dest: a for a in parser._actions if a.option_strings and not excluded(a) and (name, a.dest) not in FIXED}
        candidates = []
        for k in args:
            action = by_dest.get(k)
            if action is None or args[k] is None:
                continue
            if isinstance(action, argparse._StoreTrueAction) and args[k] is False:
                continue
            if isinstance(action, argparse._StoreFalseAction) and args[k] is True:
                continue
            if isinstance(args[k], (list, tuple)) and not args[k]:
                continue
            flag = next((o for o in action.option_strings if o.startswith("--")), action.option_strings[0])
            if any(str(x) == opt or str(x).startswith(opt + "=") for x in argv for opt in action.option_strings):
                continue
            # Forward advertised parameters too when a specialized translator omitted them.
            candidates.append(k)
        if not candidates:
            return argv
        base = next((t for t in _build_base_mcp_tools() if t["name"] == name), None)
        if base is None:
            return argv
        argv = list(argv)
        insert_at = argv.index("--") if "--" in argv else len(argv)
        extra = []
        for k in candidates:
            action = by_dest[k]
            mapped = mapped_name(base, action)
            if mapped is not None and mapped != k:
                continue
            # Preserve precedence of preferred MCP aliases already handled by the base translator.
            if isinstance(args[k], (list, tuple)) and not args[k]:
                continue
            val = args[k]
            flag = next((o for o in action.option_strings if o.startswith("--")), action.option_strings[0])
            if isinstance(action, (argparse._StoreTrueAction, argparse._StoreFalseAction)):
                if not isinstance(val, bool):
                    raise ValueError(f"[GATE.invalid_arguments] '{k}' must be a boolean")
                if (isinstance(action, argparse._StoreTrueAction) and val) or (
                    isinstance(action, argparse._StoreFalseAction) and not val
                ):
                    extra.append(flag)
            elif isinstance(action, (argparse._AppendAction, argparse._ExtendAction)):
                vals = val if isinstance(val, list) else [val]
                for v in vals:
                    extra.append(flag + "=" + _encode(v))
            elif isinstance(action.nargs, int) or action.nargs in ("+", "*"):
                extra.append(flag)
                extra.extend(_encode(v) for v in (val if isinstance(val, list) else [val]))
            else:
                extra.append(flag + "=" + _encode(val))
        argv[insert_at:insert_at] = extra
        return argv


def translating(fn):
    """Add generated CLI options to an existing MCP translation function."""
    import functools

    @functools.wraps(fn)
    def wrapped(name, args):
        return forward_generated(name, args, fn(name, args))
    return wrapped


def building_tools(fn):
    import functools

    @functools.wraps(fn)
    def wrapped():
        return extend_tools(fn())
    return wrapped
