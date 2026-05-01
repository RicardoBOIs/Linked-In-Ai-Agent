
from agent.state import JobState
from agent.tools.pdf_parser import extract_text_from_pdf

def ingest_cv_node(state: JobState):
    """Node: reads the CV path from state, delegates to pdf_parser tool."""
    print("--- NODE: INGESTING CV ---")
    cv_path = state.get("cv_path")
    
    if not cv_path:
        print("No CV path provided in state.")
        return {"raw_cv_text": "No CV provided."}
    
    try:
        extracted_text = extract_text_from_pdf(cv_path)
        print(f"Successfully extracted {len(extracted_text)} characters from CV.")
    except Exception as e:
        print(f"Error reading CV: {e}")
        extracted_text = f"Error reading CV: {e}"
        
    return {"raw_cv_text": extracted_text}