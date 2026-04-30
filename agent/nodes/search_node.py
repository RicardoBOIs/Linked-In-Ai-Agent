import os
import requests
from agent.state import JobState

def search_linkedin_node(state: JobState):
    print("\n--- NODE: SEARCHING LINKEDIN ---")
    
    # 1. Pull target parameters from the State
    title = state.get("job_title", "")
    location = state.get("location", "")
    print(f"Target: {title} | Location: {location}")
    
    # 2. Securely load the API key
    apify_token = os.getenv("APIFY_TOKEN") 
    if not apify_token:
        print("Error: APIFY_TOKEN not found. Did you set it in your .env file?")
        return {"discovered_jobs": []}
    
    # 3. Configure the Apify Actor (LinkedIn Job Scraper)
    run_input = {
        "queries": [f"{title} {location}"],
        "publishedAt": "past-week",  # Only fresh jobs
        "limit": 3                   # Keep it small (3) for testing to save credits!
    }
    
    url = f"https://api.apify.com/v2/acts/freshdata~linkedin-jobs-scraper/run-sync-get-dataset-items?token={apify_token}"
    
    # 4. Execute the Search
    try:
        print("Waiting for Apify to scrape LinkedIn (this takes 10-30 seconds)...")
        response = requests.post(url, json=run_input)
        response.raise_for_status() # Throws an error if the API call fails
        raw_jobs = response.json()
    except Exception as e:
        print(f"Failed to fetch jobs: {e}")
        return {"discovered_jobs": []}
        
    cleaned_jobs = []
    
    # 5. Clean and Truncate the Data (Crucial Step!)
    for job in raw_jobs:
        description = job.get("description", "")
        
        truncated_desc = description[:2000] + "..." if len(description) > 2000 else description
        
        cleaned_jobs.append({
            "company": job.get("companyName", "Unknown Company"),
            "title": job.get("title", "Unknown Title"),
            "description": truncated_desc,
            "url": job.get("jobUrl", "")
        })
        
    print(f"Found {len(cleaned_jobs)} viable jobs.")
    
    return {"discovered_jobs": cleaned_jobs}