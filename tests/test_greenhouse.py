"""Live Greenhouse refresh, using mocked HTTP responses."""

import httpx
from fastapi.testclient import TestClient

from app.greenhouse import board_jobs_url
from app.main import app

BOARD = "exampleboard"
JOB_URL = board_jobs_url(BOARD)


def _client(tmp_path, monkeypatch):
    monkeypatch.setenv("JOB_RADAR_DB", str(tmp_path / "jobs.db"))
    monkeypatch.setenv("GREENHOUSE_BOARD_TOKEN", BOARD)
    return TestClient(app)


def _posting(**overrides):
    job = {
        "id": 424242,
        "title": "Machine Learning Engineer",
        "updated_at": "2026-03-01T15:00:00Z",
        "absolute_url": "https://boards.greenhouse.io/exampleboard/jobs/424242",
        "location": {"name": "Houston, TX"},
        "content": "<p>ignored</p>",
    }
    job.update(overrides)
    return job


def _mock_get(monkeypatch, responses):
    calls = []

    def fake_get(url, timeout=None):
        calls.append({"url": url, "timeout": timeout})
        response = responses.pop(0)
        if isinstance(response, Exception):
            raise response
        response.request = httpx.Request("GET", url)
        return response

    monkeypatch.setattr("app.greenhouse.httpx.get", fake_get)
    return calls


def test_repeated_live_refresh_adds_zero_new_jobs(tmp_path, monkeypatch):
    payload = {"jobs": [_posting()]}
    calls = _mock_get(
        monkeypatch,
        [
            httpx.Response(200, json=payload),
            httpx.Response(200, json=payload),
        ],
    )

    with _client(tmp_path, monkeypatch) as client:
        first = client.post("/refresh")
        assert first.status_code == 200
        assert first.json()["new"] == 4

        second = client.post("/refresh")
        assert second.status_code == 200
        body = second.json()
        assert body["new"] == 0
        assert body["updated"] == 0
        assert body["unchanged"] == 4

        listed = client.get("/jobs").json()
        live = [job for job in listed if job["feed_kind"] == "live"]
        sample = [job for job in listed if job["feed_kind"] == "sample"]
        assert len(sample) == 3
        assert len(live) == 1
        assert live[0]["posting_id"] == "424242"
        assert live[0]["title"] == "Machine Learning Engineer"
        assert live[0]["location"] == "Houston, TX"
        assert live[0]["url"] == payload["jobs"][0]["absolute_url"]
        assert live[0]["source_updated_at"] == "2026-03-01T15:00:00Z"
        assert live[0]["source"] == f"greenhouse:{BOARD}"
        assert sample[0]["sample_label"].startswith("SAMPLE FEED")
        assert live[0]["sample_label"] == ""

    assert [call["url"] for call in calls] == [JOB_URL, JOB_URL]


def test_changed_live_posting_counts_as_updated(tmp_path, monkeypatch):
    _mock_get(
        monkeypatch,
        [
            httpx.Response(200, json={"jobs": [_posting()]}),
            httpx.Response(
                200,
                json={
                    "jobs": [
                        _posting(
                            title="Senior Machine Learning Engineer",
                            updated_at="2026-04-02T18:30:00Z",
                            location={"name": "Houston, TX — Hybrid"},
                        )
                    ]
                },
            ),
        ],
    )

    with _client(tmp_path, monkeypatch) as client:
        assert client.post("/refresh").json()["new"] == 4

        second = client.post("/refresh")
        assert second.status_code == 200
        assert second.json()["new"] == 0
        assert second.json()["updated"] == 1
        assert second.json()["unchanged"] == 3

        live = [
            job
            for job in client.get("/jobs").json()
            if job["feed_kind"] == "live"
        ]
        assert len(live) == 1
        assert live[0]["title"] == "Senior Machine Learning Engineer"
        assert live[0]["location"] == "Houston, TX — Hybrid"
        assert live[0]["source_updated_at"] == "2026-04-02T18:30:00Z"
        assert live[0]["posting_id"] == "424242"


def test_failed_live_request_returns_an_error(tmp_path, monkeypatch):
    request = httpx.Request("GET", JOB_URL)
    _mock_get(
        monkeypatch,
        [httpx.Response(503, request=request, text="unavailable")],
    )

    with _client(tmp_path, monkeypatch) as client:
        response = client.post("/refresh")
        assert response.status_code == 502
        assert response.json()["detail"] == (
            "Live Greenhouse feed failed: the board returned HTTP 503."
        )
        assert client.get("/jobs").json() == []
