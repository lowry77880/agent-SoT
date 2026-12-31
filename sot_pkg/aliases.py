"""Entity aliases and typo-tolerant canonical entity resolution (FR-05).

Entities may declare aliases in data["aliases"] (list of strings) or top-level "aliases".
When reading or resolving an entity target:
  1. Exact canonical entity ID match -> returned directly (resolved_from_alias = None).
  2. Case/whitespace-insensitive match against registered aliases[] -> resolved to canonical ID.
  3. Fuzzy typo match (Damerau-Levenshtein distance <= 2 for terms len >= 5, e.g. 'Bramston' -> 'Barmston')
     against registered aliases, entity IDs, slugs, and titles when unambiguous -> resolved to canonical ID.

Every alias/typo resolution returns metadata attached as `resolved_from_alias` on the read response.
"""

import re

_DIGITS_RE = re.compile(r"\d+")
_CANONICAL_ID_RE = re.compile(r"^[a-z][a-z0-9_]*\.[a-z0-9_.-]+$")

__all__ = [
    "normalize_alias_term",
    "entity_aliases",
    "damerau_levenshtein",
    "build_alias_index",
    "resolve_entity_alias",
]


def normalize_alias_term(term):
    if not isinstance(term, str):
        return ""
    return " ".join(term.strip().lower().split())


def entity_aliases(entity):
    """Return list of declared alias strings for an entity dict."""
    if not isinstance(entity, dict):
        return []
    out = []
    seen = set()
    sources = []
    if isinstance(entity.get("aliases"), list):
        sources.extend(entity["aliases"])
    data = entity.get("data")
    if isinstance(data, dict):
        if isinstance(data.get("aliases"), list):
            sources.extend(data["aliases"])
        for tag_key in ("equipment_tag", "line_number", "tag", "legacy_tag"):
            tv = data.get(tag_key)
            if isinstance(tv, str) and tv.strip():
                sources.append(tv)
    for raw in sources:
        if isinstance(raw, dict):
            raw = raw.get("tag") or raw.get("alias") or raw.get("name")
        if isinstance(raw, str) and raw.strip():
            norm = normalize_alias_term(raw)
            if norm not in seen:
                seen.add(norm)
                out.append(raw.strip())
    return out


def damerau_levenshtein(a, b):
    """Compute optimal string alignment (Damerau-Levenshtein) edit distance."""
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    d = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        d[i][0] = i
    for j in range(lb + 1):
        d[0][j] = j
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(
                d[i - 1][j] + 1,      # deletion
                d[i][j - 1] + 1,      # insertion
                d[i - 1][j - 1] + cost,  # substitution
            )
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)  # transposition
    return d[la][lb]


def build_alias_index(entities):
    """Build {normalized_alias: [(entity_id, original_alias), ...]} from entities dict."""
    idx = {}
    for eid, ent in sorted((entities or {}).items()):
        for alias in entity_aliases(ent):
            norm = normalize_alias_term(alias)
            if norm:
                idx.setdefault(norm, []).append((eid, alias))
    return idx


def _candidate_terms_for_entity(eid, ent):
    """Yield (term_str, source_kind) pairs for fuzzy typo matching."""
    for alias in entity_aliases(ent):
        yield alias, "alias"
    yield eid, "id"
    if "." in eid:
        slug = eid.split(".", 1)[1]
        yield slug, "slug"
        for tok in slug.replace("-", "_").split("_"):
            if len(tok) >= 5:
                yield tok, "slug_token"
    title = ent.get("title") if isinstance(ent, dict) else None
    if isinstance(title, str) and title.strip():
        yield title.strip(), "title"
        for tok in title.replace("-", " ").split():
            if len(tok) >= 5:
                yield tok, "title_token"


def resolve_entity_alias(st, target, snap_entities=None):
    """Resolve target to (canonical_entity_id, resolved_from_alias_meta_or_None).

    Returns (target, None) if target is already an exact entity/non-entity ID or cannot be resolved.
    """
    if not target or not isinstance(target, str):
        return target, None
    entities = snap_entities if snap_entities is not None else (st.get("entities") or {})
    if target in entities:
        return target, None
    # Do not shadow exact IDs of bindings, views, input_sets, issues, or events
    if (
        target in (st.get("bindings") or {})
        or target in (st.get("views") or {})
        or target in (st.get("input_sets") or {})
        or any(i.get("id") == target for i in (st.get("issues") or []))
    ):
        return target, None

    norm_target = normalize_alias_term(target)
    if not norm_target:
        return target, None

    # 1. Exact alias match (case/whitespace-insensitive)
    idx = build_alias_index(entities)
    if norm_target in idx:
        matches = idx[norm_target]
        if len(matches) == 1:
            eid, orig = matches[0]
            return eid, {
                "input": target,
                "canonical_id": eid,
                "matched_alias": orig,
                "match_type": "exact_alias",
            }
        # Multiple entities share exact alias: return explicit ambiguous metadata without silently guessing
        return target, {
            "input": target,
            "ambiguous": True,
            "candidates": sorted({m[0] for m in matches}),
            "match_type": "ambiguous_alias",
        }

    # 2. Case-insensitive exact entity ID or title match
    ci_matches = []
    for eid, ent in sorted(entities.items()):
        if normalize_alias_term(eid) == norm_target:
            ci_matches.append((eid, eid, "case_insensitive_id"))
        elif isinstance(ent.get("title"), str) and normalize_alias_term(ent["title"]) == norm_target:
            ci_matches.append((eid, ent["title"], "exact_title"))
    if len(ci_matches) == 1:
        eid, orig, mtype = ci_matches[0]
        return eid, {
            "input": target,
            "canonical_id": eid,
            "matched_alias": orig,
            "match_type": mtype,
        }
    if len(ci_matches) > 1:
        return target, {
            "input": target,
            "ambiguous": True,
            "candidates": sorted({m[0] for m in ci_matches}),
            "match_type": "ambiguous_title_or_id",
        }

    # Never fuzzy-match canonical kind.slug IDs onto a different entity (e.g. t212_23b vs t212_23a)
    if _CANONICAL_ID_RE.match(target.strip()):
        return target, None

    # 3. Typo-tolerant fuzzy match (Damerau-Levenshtein <= 2 for len >= 5, <= 1 for len == 4)
    max_dist = 2 if len(norm_target) >= 5 else (1 if len(norm_target) == 4 else 0)
    if max_dist == 0:
        return target, None

    best_by_entity = {}
    for eid, ent in sorted(entities.items()):
        best = None
        for term, src_kind in _candidate_terms_for_entity(eid, ent):
            nt = normalize_alias_term(term)
            if not nt or abs(len(nt) - len(norm_target)) > max_dist:
                continue
            # Never fuzzy-match across different numeric identifiers (e.g. P-101 vs P-102, true_p23 vs true_p24)
            if _DIGITS_RE.findall(norm_target) != _DIGITS_RE.findall(nt):
                continue
            dist = damerau_levenshtein(norm_target, nt)
            # Require relative similarity >= 0.70 to avoid false positives
            max_len = max(len(norm_target), len(nt))
            if dist <= max_dist and (1.0 - dist / max_len) >= 0.70:
                cand = (dist, 0 if src_kind == "alias" else 1, term, src_kind)
                if best is None or cand < best:
                    best = cand
        if best is not None:
            best_by_entity[eid] = best

    if not best_by_entity:
        return target, None
    ranked = sorted((info[0], info[1], eid, info[2], info[3]) for eid, info in best_by_entity.items())
    top = ranked[0]
    # Only resolve if top entity is strictly closer than runner-up (unambiguous)
    if len(ranked) > 1 and ranked[1][0] == top[0] and ranked[1][1] == top[1]:
        return target, {
            "input": target,
            "ambiguous": True,
            "candidates": sorted({r[2] for r in ranked if r[0] == top[0] and r[1] == top[1]}),
            "match_type": "ambiguous_fuzzy",
        }
    dist, _, eid, matched_term, src_kind = top
    return eid, {
        "input": target,
        "canonical_id": eid,
        "matched_alias": matched_term,
        "match_type": "typo_fuzzy",
        "matched_source": src_kind,
        "edit_distance": dist,
    }
