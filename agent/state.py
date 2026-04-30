from typing import TypedDict, Annotated, List, Dict, Optional
import operator

class JobState(TypedDict):
    # --- 1. User Inputs ---
    job_title: str
    location: str
    cv_path: str
    
    # --- 2. Extracted Data ---
    raw_cv_text: str
    
    # --- 3. Agent Memory ---
    discovered_jobs: Annotated[List[Dict], operator.add] 
    
    # --- 4. Current Focus ---
    current_job_focus: Optional[Dict]  
    
    # --- 5. Outputs & Status ---
    tailored_cvs: Annotated[List[Dict], operator.add] 
    human_feedback: str   
    iterations: int  