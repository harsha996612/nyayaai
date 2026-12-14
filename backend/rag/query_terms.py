"""Small transparent query normalizer shared by retrieval and section matching."""

from __future__ import annotations

import re

TOKEN_RE = re.compile(r"[a-z0-9]+")

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "before", "between", "by", "can", "could",
    "did", "do", "does", "for", "from", "had", "has", "have", "how", "i", "in", "indian", "india",
    "is", "it", "its", "law", "legal", "may", "me", "my", "of", "on", "or", "our", "please", "should",
    "the", "their", "them", "then", "there", "these", "this", "those", "to", "under", "us", "was", "we",
    "without", "citizen", "citizens", "person", "persons",
    "access", "being", "cite", "denied", "explain", "facts", "fictional",
    "identify", "irac", "issues", "later", "only", "possible", "questioning",
    "remain", "retrieved", "sources", "taken", "told", "unknown",
    "were", "what", "when", "where", "which", "who", "why", "will", "with", "would", "you", "your",
}

SYNONYM_GROUPS = (
    frozenset({"arrest", "arrests", "arrested", "arresting", "detain", "detains", "detained", "detention", "custody"}),
    frozenset({"protect", "protects", "protected", "protecting", "protection"}),
    frozenset({"produce", "produces", "produced", "producing", "production"}),
    frozenset({"magistrate", "magistrates"}),
    frozenset({"indefinite", "indefinitely", "prolonged", "prolong", "extended", "incarceration"}),
    frozenset({"bail", "release", "released", "releaseable"}),
    frozenset({"privacy", "private"}),
    frozenset({"speech", "expression"}),
    frozenset({"theft", "steal", "stolen", "stealing"}),
    frozenset({"police", "policeman", "policewoman"}),
)
_GROUP_BY_TOKEN = {token: group for group in SYNONYM_GROUPS for token in group}


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.casefold())


def query_groups(query: str) -> list[frozenset[str]]:
    """Return distinct content-term groups, merging simple legal inflections."""
    groups: list[frozenset[str]] = []
    seen: set[frozenset[str]] = set()
    tokens = [token for token in tokenize(query) if token not in STOPWORDS]
    for token in tokens:
        group = _GROUP_BY_TOKEN.get(token, frozenset({token}))
        if group not in seen:
            groups.append(group)
            seen.add(group)

    has_detention = any(token in _GROUP_BY_TOKEN.get("detain", ()) for token in tokens)
    has_magistrate = any(token in _GROUP_BY_TOKEN.get("magistrate", ()) for token in tokens)
    has_production = any(token in _GROUP_BY_TOKEN.get("produce", ()) for token in tokens)
    if has_detention and has_magistrate and has_production:
        # Constitution Article 22 is indexed specifically for this procedural concept.
        article_22 = frozenset({"22"})
        if article_22 not in seen:
            groups.append(article_22)
    return groups


def expanded_query_weights(query: str) -> dict[str, float]:
    """Give original terms full weight and inflection/concept aliases lower weight."""
    weights: dict[str, float] = {}
    groups = query_groups(query)
    original = {token for token in tokenize(query) if token not in STOPWORDS}
    for group in groups:
        for token in group:
            weight = 1.0 if token in original else 0.65
            weights[token] = max(weights.get(token, 0.0), weight)

    tokens = set(tokenize(query))
    has_detention = bool(tokens & _GROUP_BY_TOKEN.get("detain", frozenset()))
    if has_detention and "magistrate" in tokens:
        for token in ("24", "hour", "production"):
            weights[token] = max(weights.get(token, 0.0), 0.7)
    return weights


def expanded_query_text(query: str) -> str:
    """Produce a compact lexical query for the offline dense encoder."""
    return " ".join(expanded_query_weights(query))
