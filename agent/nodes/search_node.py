from agent.state import JobState
from agent.tools.apify_client import search_linkedin_jobs

def search_linkedin_node(state: JobState):
    """Node: pulls search params from state, delegates to apify_client tool."""
    print("\n--- NODE: SEARCHING LINKEDIN ---")
    
    title = state.get("job_title", "")
    location = state.get("location", "")
    print(f"Target: {title} | Location: {location}")
    
    try:
        jobs = search_linkedin_jobs(title=title, location=location)
        print(f"Found {len(jobs)} viable jobs.")
    except Exception as e:
        print(f"Failed to fetch jobs: {e}")
        jobs = []
    
    return {"discovered_jobs": jobs}