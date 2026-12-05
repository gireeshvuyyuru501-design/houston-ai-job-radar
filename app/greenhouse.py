"""Live Greenhouse board adapter.

Reads the public job board endpoint:

    https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true

The board token comes from GREENHOUSE_BOARD_TOKEN. It is the public board
slug, not a secret API key.
"""

import html
import re
from urllib.parse import quote

import httpx

GREENHOUSE_JOBS_URL = (
    "https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"
)


class GreenhouseFeedError(Exception):
    """The live Greenhouse board feed could not be imported."""


def board_jobs_url(token: str) -> str:
    return GREENHOUSE_JOBS_URL.format(token=quote(token, safe=""))


def fetch_greenhouse_jobs(token: str) -> list[dict]:
    """Download and normalize jobs for one Greenhouse board."""
    url = board_jobs_url(token)
    try:
        response = httpx.get(url, timeout=30.0)
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        raise GreenhouseFeedError(
            f"Live Greenhouse feed failed: the board returned HTTP {status}."
        ) from exc
    except httpx.HTTPError as exc:
        raise GreenhouseFeedError(
            "Live Greenhouse feed failed: the board could not be reached."
        ) from exc

    try:
        payload = response.json()
    except ValueError as exc:
        raise GreenhouseFeedError(
            "Live Greenhouse feed failed: the board response was not valid JSON."
        ) from exc

    jobs = payload.get("jobs") if isinstance(payload, dict) else None
    if not isinstance(jobs, list):
        raise GreenhouseFeedError(
            "Live Greenhouse feed failed: the board response did not include a jobs list."
        )

    return [_normalize_job(job, token) for job in jobs]


def _normalize_job(job: dict, token: str) -> dict:
    if not isinstance(job, dict) or job.get("id") is None:
        raise GreenhouseFeedError(
            "Live Greenhouse feed failed: a posting was missing its job ID."
        )
    updated_at = job.get("updated_at")
    return {
        "source": f"greenhouse:{token}",
        "posting_id": str(job["id"]),
        "title": str(job.get("title") or ""),
        "company": token,
        "location": _location_name(job.get("location")),
        "description": html_to_text(str(job.get("content") or "")),
        "url": str(job.get("absolute_url") or ""),
        "sample_label": "",
        "feed_kind": "live",
        "source_updated_at": None if updated_at is None else str(updated_at),
    }


def html_to_text(value: str) -> str:
    """Keep posting text so work-authorization evidence can be shown later."""
    text = re.sub(r"(?i)<\s*br\s*/?\s*>", "\n", value)
    text = re.sub(r"(?i)</\s*p\s*>", "\n", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return "\n".join(line for line in lines if line).strip()


def _location_name(location: object) -> str:
    if isinstance(location, dict):
        return str(location.get("name") or "")
    if isinstance(location, str):
        return location
    return ""
