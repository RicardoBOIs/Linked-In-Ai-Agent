from agent.state import JobState

def review_node(state: JobState):
    print("\n--- NODE: PROCESSING HUMAN REVIEW ---")

    if state.get("is_approved"):
        print("Human approved! Proceeding to Application.")
        return {}
    else:
        print("Human rejected. Halting workflow.")
        return {}