"""Refresh imports the sample feed once and does not insert duplicates."""

from fastapi.testclient import TestClient

from app.main import app


def test_second_refresh_adds_zero_new_jobs(tmp_path, monkeypatch):
    monkeypatch.setenv("JOB_RADAR_DB", str(tmp_path / "jobs.db"))
    monkeypatch.delenv("GREENHOUSE_BOARD_TOKEN", raising=False)

    with TestClient(app) as client:
        first = client.post("/refresh")
        assert first.status_code == 200
        assert first.json()["new"] == 3

        second = client.post("/refresh")
        assert second.status_code == 200
        body = second.json()
        assert body["new"] == 0
        assert body["updated"] == 0
        assert body["unchanged"] == 3

        listed = client.get("/jobs")
        assert listed.status_code == 200
        assert len(listed.json()) == 3
