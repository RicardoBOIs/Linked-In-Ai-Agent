"""
apify_client.py — Pure utility for calling the Apify LinkedIn Jobs Scraper API.

This is a TOOL, not a node. It knows nothing about LangGraph state.
Nodes call this function and handle the state update themselves.
"""

import os
import requests


APIFY_ACTOR_URL = (
    "https://api.apify.com/v2/acts/freshdata~linkedin-jobs-scraper"
    "/run-sync-get-dataset-items"
)


def search_linkedin_jobs(
    title: str,
    location: str,
    limit: int = 3,
    published_at: str = "past-week",
) -> list[dict]:
    """
    Search LinkedIn for job listings via the Apify scraper.

    Args:
        title: Job title to search for (e.g. "Machine Learning Engineer").
        location: Location filter (e.g. "London, UK").
        limit: Max number of results to return (keep low to save credits).
        published_at: Freshness filter — "past-week", "past-month", etc.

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

    run_input = {
        "queries": [f"{title} {location}"],
        "publishedAt": published_at,
        "limit": limit,
    }

    url = f"{APIFY_ACTOR_URL}?token={token}"

    print("Waiting for Apify to scrape LinkedIn (this takes 10-30 seconds)...")
    response = requests.post(url, json=run_input)
    response.raise_for_status()
    raw_jobs = response.json()

    # Clean and truncate — keep descriptions under 2000 chars
    # to avoid blowing up the LLM context window
    cleaned = []
    for job in raw_jobs:
        description = job.get("description", "")
        if len(description) > 2000:
            description = description[:2000] + "..."

        cleaned.append({
            "company": job.get("companyName", "Unknown Company"),
            "title": job.get("title", "Unknown Title"),
            "description": description,
            "url": job.get("jobUrl", ""),
        })

    return cleaned
