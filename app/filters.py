"""Optional GET /jobs filters. Import still stores the full board."""

import re

TARGET_ROLES = (
    "AI/ML Engineer",
    "Applied AI Engineer",
    "GenAI Engineer",
    "Agentic AI Engineer",
    "AI Platform Engineer",
)

_ROLE_PATTERNS = {
    "AI/ML Engineer": re.compile(
        r"ai\s*/\s*ml|ai\s+ml|\bml engineer\b|machine learning engineer",
        re.IGNORECASE,
    ),
    "Applied AI Engineer": re.compile(
        r"applied\s+(?:ai|artificial intelligence)",
        re.IGNORECASE,
    ),
    "GenAI Engineer": re.compile(
        r"gen\s*ai|generative\s+ai",
        re.IGNORECASE,
    ),
    "Agentic AI Engineer": re.compile(r"agentic", re.IGNORECASE),
    "AI Platform Engineer": re.compile(
        r"(?:ai|ml|machine learning)\s+platform",
        re.IGNORECASE,
    ),
}

# Houston, Sugar Land, Katy, The Woodlands, and Spring are one metro for filtering.
_GREATER_HOUSTON = (
    re.compile(r"\bhouston\b", re.IGNORECASE),
    re.compile(r"\bsugar\s*land\b", re.IGNORECASE),
    re.compile(r"\bkaty\b", re.IGNORECASE),
    re.compile(r"\b(?:the\s+)?woodlands\b", re.IGNORECASE),
    re.compile(r"\bspring\b", re.IGNORECASE),
)


def canonical_role(value: str) -> str | None:
    folded = value.strip().casefold()
    for name in TARGET_ROLES:
        if name.casefold() == folded:
            return name
    return None


def location_matches(location: str, query: str) -> bool:
    """Match a place name. Greater Houston names include the whole metro."""
    if any(pattern.search(query) for pattern in _GREATER_HOUSTON):
        return any(pattern.search(location or "") for pattern in _GREATER_HOUSTON)
    return query.casefold() in (location or "").casefold()


def title_matches(title: str, query: str) -> bool:
    return query.casefold() in (title or "").casefold()


def role_matches(title: str, role: str) -> bool:
    return _ROLE_PATTERNS[role].search(title or "") is not None


def apply_job_filters(
    jobs: list[dict],
    *,
    feed_kind: str | None = None,
    location: str | None = None,
    title: str | None = None,
    role: str | None = None,
    limit: int | None = None,
    offset: int | None = None,
) -> list[dict]:
    selected = []
    for job in jobs:
        if feed_kind and job["feed_kind"].casefold() != feed_kind.casefold():
            continue
        if location and not location_matches(job.get("location") or "", location):
            continue
        if title and not title_matches(job.get("title") or "", title):
            continue
        if role and not role_matches(job.get("title") or "", role):
            continue
        selected.append(job)
    start = 0 if offset is None else offset
    if limit is None:
        return selected[start:]
    return selected[start : start + limit]
