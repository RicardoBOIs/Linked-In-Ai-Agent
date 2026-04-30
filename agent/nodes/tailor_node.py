# agent/nodes/tailor_node.py
from langchain_core.prompts import ChatPromptTemplate
from agent.state import JobState

def tailor_resume_node(state: JobState, llm):
    print("--- NODE: TAILORING RESUME ---")
    cv_text = state.get("raw_cv_text", "")
    jobs = state.get("discovered_jobs", [])
    
    # 1. Safety Checks
    if not cv_text or cv_text == "No CV provided.":
        print("❌ Error: No CV text found. Skipping tailoring.")
        return {}
        
    if not jobs:
        print("❌ Error: No jobs found. Skipping tailoring.")
        return {}
        
    # 2. Pick the Target Job
    # For this prototype, we will just tailor a CV for the FIRST job in the list.
    target_job = jobs[0]
    print(f"Tailoring CV for: {target_job['title']} at {target_job['company']}")
    
    # 3. Define the Prompt
    prompt = ChatPromptTemplate.from_template(
        "You are an expert executive recruiter. I will give you a candidate's RAW CV "
        "and a TARGET JOB DESCRIPTION. \n\n"
        "Rewrite the candidate's professional summary and top 3 experience bullet points "
        "so they perfectly align with the target job's keywords. DO NOT hallucinate or lie about skills.\n\n"
        "TARGET JOB TITLE: {job_title}\n"
        "COMPANY: {company}\n"
        "JOB DESCRIPTION: {job_desc}\n\n"
        "RAW CV:\n{cv_text}\n\n"
        "Return ONLY the tailored summary and bullet points."
    )
    
    # 4. Chain and Invoke
    chain = prompt | llm
    response = chain.invoke({
        "job_title": target_job["title"],
        "company": target_job["company"],
        "job_desc": target_job["description"],
        "cv_text": cv_text
    })
    
    # 5. Format the Result
    # Extract the text cleanly (handling list returns if they happen)
    content = response.content
    if isinstance(content, list):
        content = " ".join([str(part) for part in content])
        
    tailored_result = {
        "company": target_job["company"],
        "job_title": target_job["title"],
        "tailored_content": content
    }
    
    print(f"✅ Successfully generated tailored CV for {target_job['company']}")
    
    # 6. Update the State
    # Because we used Annotated[List, operator.add], returning this as a list
    # will APPEND it to the state's existing list of tailored_cvs.
    return {"tailored_cvs": [tailored_result]}