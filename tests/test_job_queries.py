"""GET /jobs filters, Greater Houston locations, and work-authorization status."""

import httpx
from fastapi.testclient import TestClient

from app.main import app

BOARD = "exampleboard"


def _client(tmp_path, monkeypatch):
    monkeypatch.setenv("JOB_RADAR_DB", str(tmp_path / "jobs.db"))
    monkeypatch.setenv("GREENHOUSE_BOARD_TOKEN", BOARD)
    return TestClient(app)


def _posting(posting_id, **overrides):
    job = {
        "id": posting_id,
        "title": "Software Engineer",
        "updated_at": "2026-03-01T15:00:00Z",
        "absolute_url": f"https://boards.greenhouse.io/exampleboard/jobs/{posting_id}",
        "location": {"name": "Austin, TX"},
        "content": "<p>Build software.</p>",
    }
    job.update(overrides)
    return job


def _mock_board(monkeypatch, jobs):
    def fake_get(url, timeout=None):
        response = httpx.Response(200, json={"jobs": jobs})
        response.request = httpx.Request("GET", url)
        return response

    monkeypatch.setattr("app.greenhouse.httpx.get", fake_get)


def _refresh(tmp_path, monkeypatch, jobs):
    _mock_board(monkeypatch, jobs)
    client = _client(tmp_path, monkeypatch)
    client.__enter__()
    response = client.post("/refresh")
    assert response.status_code == 200
    return client


def test_live_only_filter(tmp_path, monkeypatch):
    client = _refresh(
        tmp_path,
        monkeypatch,
        [
            _posting(501, title="AI Platform Engineer", location={"name": "Dallas, TX"}),
            _posting(502, title="Recruiter", location={"name": "Austin, TX"}),
        ],
    )
    try:
        everyone = client.get("/jobs")
        assert everyone.status_code == 200
        assert len(everyone.json()) == 5
        assert [job["feed_kind"] for job in everyone.json()].count("sample") == 3
        assert [job["feed_kind"] for job in everyone.json()].count("live") == 2

        live = client.get("/jobs", params={"feed_kind": "LiVe"})
        assert live.status_code == 200
        body = live.json()
        assert [job["posting_id"] for job in body] == ["501", "502"]
        assert {job["feed_kind"] for job in body} == {"live"}

        page = client.get("/jobs", params={"feed_kind": "live", "limit": 1, "offset": 1})
        assert [job["posting_id"] for job in page.json()] == ["502"]

        titled = client.get("/jobs", params={"feed_kind": "live", "title": "PLATFORM"})
        assert [job["posting_id"] for job in titled.json()] == ["501"]

        untouched = client.get("/jobs", params={"offset": 0})
        assert untouched.json() == everyone.json()
    finally:
        client.__exit__(None, None, None)


def test_houston_location_variants(tmp_path, monkeypatch):
    places = [
        (1, "Sugar Land, TX"),
        (2, "Katy, Texas"),
        (3, "The Woodlands, TX"),
        (4, "Spring, TX"),
        (5, "Houston, TX"),
        (6, "Dallas, TX"),
        (7, "Springfield, IL"),
    ]
    client = _refresh(
        tmp_path,
        monkeypatch,
        [
            _posting(posting_id, location={"name": name}, title="Data Analyst")
            for posting_id, name in places
        ],
    )
    try:
        houston = client.get(
            "/jobs",
            params={"feed_kind": "live", "location": "houston"},
        )
        assert houston.status_code == 200
        assert [job["posting_id"] for job in houston.json()] == ["1", "2", "3", "4", "5"]

        upper = client.get(
            "/jobs",
            params={"feed_kind": "live", "location": "SuGaR lAnD"},
        )
        assert [job["posting_id"] for job in upper.json()] == ["1", "2", "3", "4", "5"]

        spring = client.get("/jobs", params={"feed_kind": "live", "location": "Spring"})
        ids = [job["posting_id"] for job in spring.json()]
        assert "4" in ids
        assert "7" not in ids

        dallas = client.get("/jobs", params={"feed_kind": "live", "location": "dallas"})
        assert [job["posting_id"] for job in dallas.json()] == ["6"]
    finally:
        client.__exit__(None, None, None)


def test_unstated_work_authorization(tmp_path, monkeypatch):
    client = _refresh(
        tmp_path,
        monkeypatch,
        [
            _posting(
                801,
                title="Machine Learning Engineer",
                location={"name": "Houston, TX"},
                content=(
                    "<p>Must be authorized to work in the United States. "
                    "Five years of Python required.</p>"
                ),
            )
        ],
    )
    try:
        listed = client.get("/jobs").json()
        live = next(job for job in listed if job["posting_id"] == "801")
        assert live["h1b_transfer"] == "unknown"
        assert live["h1b_transfer_evidence"] is None
        assert live["c2c"] == "unknown"
        assert live["c2c_evidence"] is None
        for job in listed:
            if job["feed_kind"] == "sample":
                assert job["h1b_transfer"] == "unknown"
                assert job["h1b_transfer_evidence"] is None
                assert job["c2c"] == "unknown"
                assert job["c2c_evidence"] is None
    finally:
        client.__exit__(None, None, None)


def test_stated_work_authorization_is_separate(tmp_path, monkeypatch):
    client = _refresh(
        tmp_path,
        monkeypatch,
        [
            _posting(
                802,
                title="Applied AI Engineer",
                content=(
                    "<p>Build routing models for freight.</p>"
                    "<p>H-1B transfers are welcome.</p>"
                    "<p>C2C is not accepted.</p>"
                ),
            )
        ],
    )
    try:
        live = next(
            job for job in client.get("/jobs").json() if job["posting_id"] == "802"
        )
        assert live["h1b_transfer"] == "accepted"
        assert live["h1b_transfer_evidence"] == "H-1B transfers are welcome."
        assert live["c2c"] == "not accepted"
        assert live["c2c_evidence"] == "C2C is not accepted."
    finally:
        client.__exit__(None, None, None)


def test_target_role_filter(tmp_path, monkeypatch):
    titles = [
        (1, "AI/ML Engineer"),
        (2, "Applied AI Engineer"),
        (3, "GenAI Engineer"),
        (4, "Agentic AI Engineer"),
        (5, "AI Platform Engineer"),
        (6, "Accountant"),
    ]
    client = _refresh(
        tmp_path,
        monkeypatch,
        [_posting(posting_id, title=title) for posting_id, title in titles],
    )
    try:
        genai = client.get("/jobs", params={"feed_kind": "live", "role": "genai engineer"})
        assert genai.status_code == 200
        assert [job["posting_id"] for job in genai.json()] == ["3"]

        platform = client.get(
            "/jobs",
            params={"role": "AI Platform Engineer", "feed_kind": "LIVE"},
        )
        assert [job["title"] for job in platform.json()] == ["AI Platform Engineer"]
    finally:
        client.__exit__(None, None, None)
