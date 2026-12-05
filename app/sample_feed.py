"""Bundled sample feed of fictional Greater Houston AI job postings.

Nothing in this module is a real opening, employer, or application link.
"""

FEED_LABEL = (
    "SAMPLE FEED — fictional Greater Houston AI job postings. "
    "Not real employers, openings, or application links."
)

SAMPLE_SOURCE = "sample-greater-houston-ai-feed"

SAMPLE_JOBS = [
    {
        "source": SAMPLE_SOURCE,
        "posting_id": "SAMPLE-HOU-001",
        "title": "Applied Machine Learning Engineer",
        "company": "Bayou Signal Labs (fictional)",
        "location": "Houston, TX — Midtown",
        "description": (
            "Fictional posting. Build sample forecasting models for a made-up "
            "energy-trading desk in Greater Houston. This is not a real job."
        ),
        "url": "https://example.invalid/sample/hou-001",
        "sample_label": FEED_LABEL,
        "feed_kind": "sample",
        "source_updated_at": None,
    },
    {
        "source": SAMPLE_SOURCE,
        "posting_id": "SAMPLE-HOU-002",
        "title": "AI Product Analyst",
        "company": "Ship Channel Insights (fictional)",
        "location": "Pasadena, TX — Greater Houston",
        "description": (
            "Fictional posting. Summarize sample logistics data for a made-up "
            "Pasadena analytics team. This is not a real job."
        ),
        "url": "https://example.invalid/sample/hou-002",
        "sample_label": FEED_LABEL,
        "feed_kind": "sample",
        "source_updated_at": None,
    },
    {
        "source": SAMPLE_SOURCE,
        "posting_id": "SAMPLE-HOU-003",
        "title": "Computer Vision Engineer",
        "company": "Medical Center Imaging Co-op (fictional)",
        "location": "Houston, TX — Texas Medical Center",
        "description": (
            "Fictional posting. Prototype sample image-labeling tools for a "
            "made-up research co-op. This is not a real job."
        ),
        "url": "https://example.invalid/sample/hou-003",
        "sample_label": FEED_LABEL,
        "feed_kind": "sample",
        "source_updated_at": None,
    },
]
