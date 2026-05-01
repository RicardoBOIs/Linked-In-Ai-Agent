"""
apify_client.py — Pure utility for calling the Apify LinkedIn Jobs Scraper API.

Uses the bebity/linkedin-jobs-scraper actor with the run-sync endpoint
(key-value store response).

This is a TOOL, not a node. It knows nothing about LangGraph state.
Nodes call this function and handle the state update themselves.
"""

import os
import requests


# bebity/linkedin-jobs-scraper — run synchronously and get key-value store record
APIFY_ACTOR_URL = (
    "https://api.apify.com/v2/acts/bebity~linkedin-jobs-scraper/run-sync"
)


def search_linkedin_jobs(
    title: str,
    location: str,
    rows: int = 3,
    published_at: str = "r604800",
    work_type: str = "3",
    contract_type: str = "F",
    experience_level: str = "2",
) -> list[dict]:
    """
    Search LinkedIn for job listings via the Apify bebity scraper.

    Args:
        title: Job title to search for (e.g. "Machine Learning Engineer").
        location: Location filter (e.g. "Kuala Lumpur").
        rows: Number of results to return (keep low to save credits).
        published_at: Freshness filter. "r604800" = past week.
        work_type: "1"=On-site, "2"=Remote, "3"=Hybrid.
        contract_type: "F"=Full-time, "P"=Part-time, "C"=Contract, etc.
        experience_level: "1"=Internship, "2"=Entry level, "3"=Associate,
                          "4"=Mid-Senior, "5"=Director, "6"=Executive.

    Returns:
        A list of cleaned job dicts, each with keys:
            company, title, description, url

    Raises:
        RuntimeError: If APIFY_TOKEN is not set.
        requests.HTTPError: If the API call fails.
    """
    token = os.getenv("APIFY_TOKEN")
    if not token:
        raise RuntimeError(
            "APIFY_TOKEN not found. Set it in your .env file."
        )

    # Build the actor input matching bebity's exact schema
    run_input = {
        "title": title,
        "location": location,
        "rows": rows,
        "publishedAt": published_at,
        "workType": work_type,
        "contractType": contract_type,
        "experienceLevel": experience_level,
        "proxy": {
            "useApifyProxy": True,
            "apifyProxyGroups": ["RESIDENTIAL"],
        },
    }

    url = f"{APIFY_ACTOR_URL}?token={token}"

    print("Waiting for Apify to scrape LinkedIn (this takes 10-30 seconds)...")
    response = requests.post(url, json=run_input)
    response.raise_for_status()
    raw_data = response.json()

    # The run-sync endpoint returns the key-value store OUTPUT record.
    # This may be a list directly, or a dict with a nested list.
    if isinstance(raw_data, list):
        raw_jobs = raw_data
    elif isinstance(raw_data, dict):
        # Common patterns: root-level list, or nested under a key
        raw_jobs = raw_data.get("data", raw_data.get("items", raw_data.get("results", [])))
        if not isinstance(raw_jobs, list):
            # If still not a list, wrap the whole dict as the result for debugging
            raw_jobs = [raw_data]
    else:
        raw_jobs = []

    # Clean and truncate — keep descriptions under 2000 chars
    # to avoid blowing up the LLM context window
    cleaned = []
    for job in raw_jobs:
        description = job.get("description", "")
        if len(description) > 2000:
            description = description[:2000] + "..."

        cleaned.append({
            "company": job.get("companyName", job.get("company", "Unknown Company")),
            "title": job.get("title", "Unknown Title"),
            "description": description,
            "url": job.get("jobUrl", job.get("url", job.get("link", ""))),
        })

    return cleaned
