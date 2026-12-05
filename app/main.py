"""Houston AI Job Radar API."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from app.db import import_jobs, init_db, list_jobs
from app.filters import TARGET_ROLES, apply_job_filters, canonical_role
from app.greenhouse import GreenhouseFeedError, fetch_greenhouse_jobs
from app.sample_feed import FEED_LABEL, SAMPLE_JOBS
from app.work_auth import annotate_work_authorization


class RefreshResult(BaseModel):
    feed_label: str
    new: int
    updated: int
    unchanged: int


class Job(BaseModel):
    source: str
    posting_id: str
    title: str
    company: str
    location: str
    description: str
    url: str
    sample_label: str
    feed_kind: str
    source_updated_at: str | None = None
    h1b_transfer: str = Field(
        description="H-1B transfer policy: accepted, not accepted, or unknown."
    )
    h1b_transfer_evidence: str | None = Field(
        default=None,
        description="Sentence that states the H-1B transfer policy, when the posting states one.",
    )
    c2c: str = Field(description="C2C policy: accepted, not accepted, or unknown.")
    c2c_evidence: str | None = Field(
        default=None,
        description="Sentence that states the C2C policy, when the posting states one.",
    )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Houston AI Job Radar", lifespan=lifespan)


@app.post("/refresh", response_model=RefreshResult)
def refresh() -> RefreshResult:
    """Import the sample feed, and the live Greenhouse board when configured.

    Jobs are deduplicated by source and posting ID. A failed live request
    returns an error and does not write that refresh.
    """
    jobs = list(SAMPLE_JOBS)
    label = FEED_LABEL
    token = os.environ.get("GREENHOUSE_BOARD_TOKEN", "").strip()
    if token:
        try:
            jobs.extend(fetch_greenhouse_jobs(token))
        except GreenhouseFeedError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        label = f"{FEED_LABEL} | LIVE FEED — Greenhouse board '{token}'"
    counts = import_jobs(jobs)
    return RefreshResult(feed_label=label, **counts)


@app.get("/jobs", response_model=list[Job])
def jobs(
    feed_kind: str | None = Query(
        default=None,
        description="sample or live. Omit to return both. Matching ignores case.",
    ),
    location: str | None = Query(
        default=None,
        description=(
            "Case-insensitive place name. Houston, Sugar Land, Katy, "
            "The Woodlands, and Spring each match the Greater Houston metro. "
            "Springfield is not treated as Spring."
        ),
    ),
    title: str | None = Query(
        default=None,
        description="Case-insensitive substring of the job title.",
    ),
    role: str | None = Query(
        default=None,
        description=(
            "Target role. One of: "
            + ", ".join(TARGET_ROLES)
            + ". Matching ignores case."
        ),
        examples=["AI/ML Engineer"],
    ),
    limit: int | None = Query(
        default=None,
        ge=0,
        description="Maximum number of jobs to return after the other filters.",
    ),
    offset: int | None = Query(
        default=None,
        ge=0,
        description="Number of matching jobs to skip.",
    ),
) -> list[dict]:
    """List stored jobs.

    With no query parameters, every stored job is returned in the existing
    order. Filters narrow that list. The full board is still imported by
    POST /refresh. H-1B transfer and C2C are separate and stay unknown
    unless the posting states that policy.
    """
    selected_feed = _optional_text(feed_kind)
    if selected_feed and selected_feed.casefold() not in {"sample", "live"}:
        raise HTTPException(status_code=400, detail="feed_kind must be sample or live.")
    selected_role = _optional_text(role)
    if selected_role is not None:
        matched_role = canonical_role(selected_role)
        if matched_role is None:
            raise HTTPException(
                status_code=400,
                detail="role must be one of: " + ", ".join(TARGET_ROLES) + ".",
            )
        selected_role = matched_role
    selected = apply_job_filters(
        list_jobs(),
        feed_kind=selected_feed,
        location=_optional_text(location),
        title=_optional_text(title),
        role=selected_role,
        limit=limit,
        offset=offset,
    )
    return [annotate_work_authorization(job) for job in selected]


def _optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
