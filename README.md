# Houston AI Job Radar

A local FastAPI app that stores a **sample feed** of three fictional Greater Houston AI job postings in SQLite.

The feed is labeled sample data. The employers, openings, and links are not real.

## What it does

- `POST /refresh` imports the bundled sample feed and returns how many jobs were new, updated, or unchanged.
- When `GREENHOUSE_BOARD_TOKEN` is set, the same refresh also imports that public Greenhouse board. Sample and live rows stay in one database and are deduplicated by `source` and `posting_id`.
- `GET /jobs` lists stored jobs. `feed_kind` is `sample` or `live`. Live rows include the Greenhouse job ID as `posting_id`, plus `title`, `location`, `url` (the application URL), and `source_updated_at`.
- A failed live request returns HTTP 502 with a message that starts with `Live Greenhouse feed failed`, and that refresh is not written.

## Setup (Windows PowerShell)

From this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If activation is blocked by execution policy, run this once for your user, then activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## Run the API

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

Then open `http://127.0.0.1:8000/docs`.

Import the sample jobs:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/refresh
```

List stored jobs:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/jobs
```

The SQLite file is `jobs.db` in this folder unless `JOB_RADAR_DB` points somewhere else.

## Enable the live Greenhouse feed (PowerShell)

Set the public board token in the same window, then start the API. The token is the board slug from a URL such as `https://boards.greenhouse.io/your-board-token`. Restart uvicorn after you change the variable, because the running process keeps the environment it started with.

```powershell
$env:GREENHOUSE_BOARD_TOKEN = "your-board-token"
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/refresh
Invoke-RestMethod -Uri http://127.0.0.1:8000/jobs
```

Refresh then requests:

```text
https://boards-api.greenhouse.io/v1/boards/your-board-token/jobs?content=true
```

To go back to the sample feed only, clear the variable and start uvicorn again:

```powershell
Remove-Item Env:GREENHOUSE_BOARD_TOKEN
uvicorn app.main:app --reload
```

## Test

```powershell
.\.venv\Scripts\Activate.ps1
pytest
```

`pytest` checks that a second sample refresh adds zero new jobs. It also mocks the Greenhouse HTTP call to check a repeated live refresh, a changed posting, and a failed request.

## Tools

Python, FastAPI, SQLite, Greenhouse Job Board API, Swagger UI, pytest, and Cursor.

## Demo and screenshots

[Demo video](demo/houston-ai-job-radar-demo.mp4) | [All screenshots](screenshots/README.md)

| Live Greenhouse refresh | Greater Houston sample filter |
| --- | --- |
| ![Live Greenhouse feed refresh](screenshots/greenhouse-live-refresh.webp) | ![Fictional Houston listings and work authorization fields](screenshots/greater-houston-sample-filter.webp) |

The live demo imported 539 records from one employer board. That is a board-wide count.
The sample filter demonstrates the query against fictional jobs. The live title-query
screenshot shows a known limitation of location-only filtering when a feed uses
a work model such as Hybrid as the location field.

## License

[MIT](LICENSE)


## Match and review demos

### Dify match explainer

In a saved Dify preview, a fictional job matched Python and FastAPI, flagged Kubernetes as a gap, and reported H-1B transfer support as unknown.

![Dify match explainer preview](https://github.com/user-attachments/assets/4cb79abd-6cae-4f2e-87b4-b75a374ede44)


### Make review log

A manual run of Make’s Google Sheets module added the fictional record `DEMO-001` as row 2, with separate H-1B transfer and C2C fields and a Pending review status. The Make schedule is inactive.

![Make Google Sheets review log](https://github.com/user-attachments/assets/979cc9e3-dbee-4162-9cb9-4985d3fa4997)

### CrewAI match endpoint

Swagger shows the `POST /match` response with skill evidence, a Kubernetes gap, and a recruiter draft for manual review.

![CrewAI match endpoint response](https://github.com/user-attachments/assets/2b3b540d-7ab0-41c2-91c5-b33f03654817)

### n8n refresh workflow

The workflow canvas shows a manual trigger connected to an HTTP request for `POST /refresh`.

![n8n manual refresh workflow](https://github.com/user-attachments/assets/10b9be04-ba0f-402b-b53b-a0f29976c603)


## Neon workflow cover

Six demo steps from manual refresh to human review, alongside the live Greenhouse import and CrewAI match screenshots.

<img width="1680" height="1150" alt="clipboard" src="https://github.com/user-attachments/assets/54444009-6d29-4ae2-a3f9-577e29a95685" />
