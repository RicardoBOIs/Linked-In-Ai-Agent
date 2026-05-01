# agent/nodes/select_node.py
from agent.state import JobState


def select_job_node(state: JobState):
    """Node: presents discovered jobs and lets the user choose one to tailor for."""
    print("\n--- NODE: JOB SELECTION ---")

    jobs = state.get("discovered_jobs", [])

    if not jobs:
        print("❌ No jobs to choose from.")
        return {"current_job_focus": None}

    # Display all discovered jobs
    print(f"\n🔎 Found {len(jobs)} job(s):\n")
    for i, job in enumerate(jobs, 1):
        print(f"  [{i}] {job['title']} at {job['company']}")
        # Show a short snippet of the description
        desc_preview = job.get("description", "")[:150].replace("\n", " ")
        if desc_preview:
            print(f"      {desc_preview}...")
        url = job.get("url", "")
        if url:
            print(f"      🔗 {url}")
        print()

    # Prompt user for selection
    while True:
        choice = input(f"Select a job to tailor your CV for (1-{len(jobs)}), or 'all' for all jobs: ").strip()

        if choice.lower() == "all":
            print(f"✅ Selected ALL {len(jobs)} jobs for tailoring.")
            return {"current_job_focus": jobs}

        try:
            idx = int(choice)
            if 1 <= idx <= len(jobs):
                selected = jobs[idx - 1]
                print(f"✅ Selected: {selected['title']} at {selected['company']}")
                return {"current_job_focus": [selected]}
            else:
                print(f"⚠️  Please enter a number between 1 and {len(jobs)}.")
        except ValueError:
            print("⚠️  Invalid input. Enter a number or 'all'.")
