"""H-1B transfer and C2C status, read from the posting text.

Status stays unknown unless the posting states that policy. The two policies
are detected separately, and a stated policy keeps the sentence that states it.
"""

import re

_H1B_NOT = (
    re.compile(r"\bno h-?\s?1b(?:\s+transfers?|\s+sponsorship|\s+visas?)?\b(?!\s+experience)", re.IGNORECASE),
    re.compile(r"\bh-?\s?1b transfers?\s+(?:are\s+|is\s+)?not\b", re.IGNORECASE),
    re.compile(r"\bnot accepting h-?\s?1b\b", re.IGNORECASE),
    re.compile(r"\b(?:will\s+|does\s+|do\s+)?not sponsor h-?\s?1b\b", re.IGNORECASE),
    re.compile(r"\bcannot sponsor h-?\s?1b\b", re.IGNORECASE),
    re.compile(r"\bno h-?\s?1b sponsorship\b", re.IGNORECASE),
    re.compile(r"\bh-?\s?1b sponsorship is not\b", re.IGNORECASE),
)
_H1B_YES = (
    re.compile(
        r"\bh-?\s?1b transfers?(?:\s+are|\s+is)?\s+(?:welcome|accepted|ok|okay|considered|available|encouraged|open)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bopen to h-?\s?1b transfers?\b", re.IGNORECASE),
    re.compile(r"\baccept(?:s|ing)? h-?\s?1b transfers?\b", re.IGNORECASE),
    re.compile(r"\bh-?\s?1b transfer candidates welcome\b", re.IGNORECASE),
)
_C2C_NOT = (
    re.compile(r"\bno c2c\b", re.IGNORECASE),
    re.compile(r"\bc2c\s+(?:is\s+|are\s+)?not\b", re.IGNORECASE),
    re.compile(r"\bnot (?:accepting|open to) c2c\b", re.IGNORECASE),
    re.compile(r"\bno corp(?:orate)?-to-corp", re.IGNORECASE),
    re.compile(r"\bno corp to corp\b", re.IGNORECASE),
    re.compile(r"\bw-?2 only\b", re.IGNORECASE),
)
_C2C_YES = (
    re.compile(
        r"\bc2c(?:\s+is|\s+are)?\s+(?:welcome|accepted|ok|okay|open|available|considered)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bopen to c2c\b", re.IGNORECASE),
    re.compile(r"\baccept(?:s|ing)? c2c\b", re.IGNORECASE),
    re.compile(r"\bc2c only\b", re.IGNORECASE),
    re.compile(r"\b(?:w-?2|1099)\s*/\s*c2c\b", re.IGNORECASE),
    re.compile(r"\bc2c\s*/\s*(?:w-?2|1099)\b", re.IGNORECASE),
    re.compile(r"\bopen to corp(?:orate)?[\s-]to[\s-]corp", re.IGNORECASE),
    re.compile(
        r"\bcorp(?:orate)?[\s-]to[\s-]corp(?:orate)?(?:\s+is|\s+are)?\s+(?:welcome|accepted|ok|okay|open|available)\b",
        re.IGNORECASE,
    ),
)


def annotate_work_authorization(job: dict) -> dict:
    text = f"{job.get('title') or ''}\n{job.get('description') or ''}"
    h1b_status, h1b_evidence = _detect(text, _H1B_NOT, _H1B_YES)
    c2c_status, c2c_evidence = _detect(text, _C2C_NOT, _C2C_YES)
    annotated = dict(job)
    annotated["h1b_transfer"] = h1b_status
    annotated["h1b_transfer_evidence"] = h1b_evidence
    annotated["c2c"] = c2c_status
    annotated["c2c_evidence"] = c2c_evidence
    return annotated


def _detect(
    text: str,
    negatives: tuple[re.Pattern[str], ...],
    positives: tuple[re.Pattern[str], ...],
) -> tuple[str, str | None]:
    evidence = _first_evidence(text, negatives)
    if evidence:
        return "not accepted", evidence
    evidence = _first_evidence(text, positives)
    if evidence:
        return "accepted", evidence
    return "unknown", None


def _first_evidence(text: str, patterns: tuple[re.Pattern[str], ...]) -> str | None:
    for pattern in patterns:
        match = pattern.search(text)
        if match:
            return _sentence_around(text, match.start(), match.end())
    return None


def _sentence_around(text: str, start: int, end: int) -> str:
    left_breaks = [text.rfind(mark, 0, start) for mark in (".", "!", "?", "\n")]
    left = max(left_breaks)
    right_breaks = [text.find(mark, end) for mark in (".", "!", "?", "\n")]
    right_breaks = [index for index in right_breaks if index != -1]
    right = min(right_breaks) + 1 if right_breaks else len(text)
    snippet = text[left + 1 : right] if left >= 0 else text[:right]
    return " ".join(snippet.split())
