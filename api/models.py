from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class SearchRequest(BaseModel):
    session_id: str
    job_title: str
    location: str
    cv_path: str

class SelectJobRequest(BaseModel):
    session_id: str
    selected_jobs: List[Dict[str, Any]]  # Expected to be job dictionaries

class FeedbackRequest(BaseModel):
    session_id: str
    feedback: str  # e.g., "APPROVED" or specific instructions for rewrite

class StatusResponse(BaseModel):
    session_id: str
    status: str
    next_action: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
