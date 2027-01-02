"""Syntax checks for calculation input selectors; does not read or replay the store."""
import json

from .core import SotError

VALID_FORMS = "'*', 'id:<entity_id>', 'kind:<kind>', 'tag:<tag>', 'requirements', 'calc:<binding_id>', 'set:<kind>', or a legacy bare entity or binding id"


def bad_selector(value):
    raise SotError(
        f"[RULE.bad_selector] malformed or unknown bind-calc --input selector {value!r}. "
        f"Hint: use {VALID_FORMS}."
    )


def validate_selector_syntax(inputs):
    if inputs is None:
        return
    try:
        if isinstance(inputs, list):
            selectors = []
            for item in inputs:
                if not isinstance(item, str):
                    if isinstance(item, dict):
                        selectors.append(item)
                        continue
                    bad_selector(item)
                s = item.strip()
                if s.startswith("["):
                    selectors.extend(json.loads(s))
                elif s.startswith("{"):
                    selectors.append(json.loads(s))
                else:
                    selectors.append({"selector": s})
        elif isinstance(inputs, str):
            selectors = json.loads(inputs)
        else:
            bad_selector(inputs)
    except (json.JSONDecodeError, TypeError):
        selectors = None
    if selectors is None:
        bad_selector(inputs)

    if not isinstance(selectors, list):
        bad_selector(selectors)

    for sel in selectors:
        if isinstance(sel, str):
            value = sel
        elif isinstance(sel, dict):
            fields = sel.get("fields")
            if fields is not None and (not isinstance(fields, list) or any(not isinstance(f, str) for f in fields)):
                bad_selector(sel)
            if isinstance(sel.get("set_query"), dict) or isinstance(sel.get("where"), dict):
                nested = sel.get("set_query") if isinstance(sel.get("set_query"), dict) else sel
                value = nested.get("selector") or sel.get("selector") or ""
                where = nested.get("where")
                if where is not None and not isinstance(where, dict):
                    bad_selector(sel)
                if value == "":
                    continue
            else:
                value = sel.get("selector") or sel.get("id") or sel.get("entity")
                if value is None or value == "":
                    bad_selector(sel)
        else:
            bad_selector(sel)

        if not isinstance(value, str) or not value.strip():
            bad_selector(sel)
        value = value.strip()
        if value in ("*", "requirements"):
            continue
        if ":" in value:
            prefix, _, target = value.partition(":")
            if prefix not in ("id", "kind", "tag", "calc", "set") or not target.strip():
                bad_selector(value)
            if prefix == "calc" and "@" in target:
                from .cases import parse_calc_selector
                if parse_calc_selector(value) is None:
                    bad_selector(value)
            elif prefix == "calc" and "/" in target:
                iset_p, _, b_p = target.partition("/")
                if not iset_p.strip() or not b_p.strip() or "/" in b_p:
                    bad_selector(value)
