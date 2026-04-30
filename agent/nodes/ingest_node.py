
import PyPDF2
from agent.state import JobState

def ingest_cv_node(state: JobState):
    print("--- NODE: INGESTING CV ---")
    cv_path = state.get("cv_path")
    
    if not cv_path:
        print("No CV path provided in state.")
        return {"raw_cv_text": "No CV provided."}
    
    extracted_text = ""
    try:
        with open(cv_path, "rb") as file:
            reader = PyPDF2.PdfReader(file)
            for page in reader.pages:
                extracted_text += page.extract_text() + "\n"
                
        print(f"Successfully extracted {len(extracted_text)} characters from CV.")
    except Exception as e:
        print(f"Error reading CV: {e}")
        extracted_text = f"Error reading CV: {e}"
        
    # Return the dictionary to update the State
    return {"raw_cv_text": extracted_text}