from agent.state import JobState

def review_node(state: JobState):
    print("\n--- NODE: PROCESSING HUMAN REVIEW ---")
    
    # 1. Grab the feedback the human just typed
    feedback = state.get("human_feedback", "").strip()
    
    # 2. Check the decision
    if feedback.upper() == "APPROVED":
        print(" Resume Approved! Wrapping up process.")
    else:
        print(f"Resume Rejected. Feedback received: '{feedback}'")
        print("Sending feedback back to the Tailor Node for a rewrite...")
        
    # 3. Increment the loop counter
    current_iterations = state.get("iterations", 0)
    
    # Return updates to the state
    return {"iterations": current_iterations + 1}