import os
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel

from agent.graphBuilder import JobHuntingAgent
from config.settings import load_settings
from langchain_google_genai import ChatGoogleGenerativeAI
from api.models import SearchRequest, SelectJobRequest, FeedbackRequest, StatusResponse
from agent.tools.pdf_generator import generate_ats_pdf
import re
from datetime import datetime

app = FastAPI(title="LinkedIn AI Agent API")

# Global Agent Instance
settings = load_settings()
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    google_api_key=settings["gemini_api_key"],
    temperature=0.4,
)
agent = JobHuntingAgent(llm_model=llm, apify_key=settings["apify_token"])

# Ensure data directories exist
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
inputs_dir = os.path.join(project_root, "data", "inputs")
outputs_dir = os.path.join(project_root, "data", "outputs")
os.makedirs(inputs_dir, exist_ok=True)
os.makedirs(outputs_dir, exist_ok=True)


@app.post("/api/upload-cv")
async def upload_cv(file: UploadFile = File(...)):
    """Uploads a CV PDF and returns its saved path."""
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    
    file_path = os.path.join(inputs_dir, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    return {"message": "File uploaded successfully", "cv_path": file_path}


@app.post("/api/jobs/search", response_model=StatusResponse)
async def start_search(req: SearchRequest):
    """Starts the job search phase and pauses at job selection."""
    initial_inputs = {
        "job_title": req.job_title,
        "location": req.location,
        "cv_path": req.cv_path,
        "raw_cv_text": "",
        "discovered_jobs": [],
        "current_job_focus": None,
        "tailored_cvs": [],
        "human_feedback": "",
        "iterations": 0,
    }
    
    config = {"configurable": {"thread_id": req.session_id}}
    
    # Run the graph until the first interrupt (select_job)
    for _ in agent.graph.stream(initial_inputs, config=config):
        pass
        
    snapshot = agent.graph.get_state(config)
    next_action = snapshot.next[0] if snapshot.next else None
    
    return StatusResponse(
        session_id=req.session_id,
        status="paused" if next_action else "completed",
        next_action=next_action,
        data={"discovered_jobs": snapshot.values.get("discovered_jobs", [])}
    )


@app.post("/api/jobs/select", response_model=StatusResponse)
async def select_jobs(req: SelectJobRequest):
    """Submits the selected jobs and resumes graph until the review phase."""
    config = {"configurable": {"thread_id": req.session_id}}
    
    # Update the state with the user's selected jobs
    agent.graph.update_state(config, {"current_job_focus": req.selected_jobs})
    
    # Resume the graph
    for _ in agent.graph.stream(None, config=config):
        pass
        
    snapshot = agent.graph.get_state(config)
    next_action = snapshot.next[0] if snapshot.next else None
    
    return StatusResponse(
        session_id=req.session_id,
        status="paused" if next_action else "completed",
        next_action=next_action,
        data={"tailored_cvs": snapshot.values.get("tailored_cvs", [])}
    )


@app.post("/api/cv/feedback", response_model=StatusResponse)
async def submit_feedback(req: FeedbackRequest):
    """Submits HITL feedback (or 'APPROVED') and resumes graph."""
    config = {"configurable": {"thread_id": req.session_id}}
    
    # Update the state with the user's feedback
    agent.graph.update_state(config, {"human_feedback": req.feedback})
    
    # Resume the graph
    for _ in agent.graph.stream(None, config=config):
        pass
        
    snapshot = agent.graph.get_state(config)
    next_action = snapshot.next[0] if snapshot.next else None
    
    # If the process is fully completed (APPROVED or max iterations)
    if not next_action:
        _generate_final_pdfs(snapshot.values)
        
    return StatusResponse(
        session_id=req.session_id,
        status="paused" if next_action else "completed",
        next_action=next_action,
        data={"tailored_cvs": snapshot.values.get("tailored_cvs", [])}
    )


@app.get("/api/status/{session_id}", response_model=StatusResponse)
async def get_status(session_id: str):
    """Gets the current status of the agent for a given session."""
    config = {"configurable": {"thread_id": session_id}}
    snapshot = agent.graph.get_state(config)
    
    # If no snapshot values, the session hasn't started or is invalid
    if not snapshot.values:
        raise HTTPException(status_code=404, detail="Session not found.")
        
    next_action = snapshot.next[0] if snapshot.next else None
    return StatusResponse(
        session_id=session_id,
        status="paused" if next_action else "completed",
        next_action=next_action,
        data=snapshot.values
    )


def _generate_final_pdfs(state_values: dict):
    """Helper method to generate final PDFs once the graph completes."""
    tailored_cvs = state_values.get("tailored_cvs", [])
    if not tailored_cvs:
        return
        
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_path_used = state_values.get("cv_path", "")
    pdf_basename = os.path.splitext(os.path.basename(pdf_path_used))[0]
    candidate_name = re.sub(r'\b(CV|Resume|resume|cv)\b', '', pdf_basename).strip(" -_")
    if not candidate_name:
        candidate_name = "Candidate"
        
    raw_cv = state_values.get("raw_cv_text", "")
    contact_lines = []
    for line in raw_cv.split("\n")[:8]:
        line = line.strip()
        if any(pattern in line.lower() for pattern in ["@", "+6", "linkedin", "github", "phone", "email"]):
            contact_lines.append(line)
    contact_info = " | ".join(contact_lines) if contact_lines else ""

    for cv in tailored_cvs:
        safe_title = re.sub(r'[^\w\s-]', '', cv['job_title']).strip().replace(' ', '_')
        safe_company = re.sub(r'[^\w\s-]', '', cv['company']).strip().replace(' ', '_')
        base_name = f"CV_{safe_title}_at_{safe_company}_{timestamp}"
        pdf_path = os.path.join(outputs_dir, f"{base_name}.pdf")
        
        try:
            generate_ats_pdf(
                tailored_content=cv["tailored_content"],
                candidate_name=candidate_name,
                contact_info=contact_info,
                output_path=pdf_path,
            )
            # We can mutate the state dictionary directly here since it's an in-memory ref
            cv["final_pdf_path"] = pdf_path 
        except Exception as e:
            print(f"Failed to generate PDF for API: {e}")
