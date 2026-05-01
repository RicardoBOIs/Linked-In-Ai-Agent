# agent/nodes/select_node.py
from agent.state import JobState


def select_job_node(state: JobState):
    """Node: presents discovered jobs and lets the user choose one to tailor for."""
    print("\n--- NODE: JOB SELECTION ---")

    jobs = state.get("discovered_jobs", [])

    if not jobs:
        print("❌ No jobs to choose from.")
        return {"current_job_focus": None}

    # In API mode, the selection is injected into the state before resuming this node.
    selected = state.get("current_job_focus")
    if not selected:
        print("⚠️  No jobs selected. Graph resumed without selection.")
        return {"current_job_focus": []}

    print(f"✅ API injected selection: {len(selected)} job(s) for tailoring.")
    return {"current_job_focus": selected}
