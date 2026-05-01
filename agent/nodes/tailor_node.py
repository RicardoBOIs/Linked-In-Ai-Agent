# agent/nodes/tailor_node.py
from langchain_core.prompts import ChatPromptTemplate
from agent.state import JobState

def tailor_resume_node(state: JobState, llm):
    print("--- NODE: TAILORING RESUME ---")
    cv_text = state.get("raw_cv_text", "")
    selected_jobs = state.get("current_job_focus", [])
    
    # 1. Safety Checks
    if not cv_text or cv_text == "No CV provided.":
        print("❌ Error: No CV text found. Skipping tailoring.")
        return {}
        
    if not selected_jobs:
        print("❌ Error: No jobs selected. Skipping tailoring.")
        return {}
    
    # 2. Define the Prompt — generates a FULL structured CV for PDF rendering
    prompt = ChatPromptTemplate.from_template(
        "You are an expert executive recruiter and professional CV writer.\n\n"
        "I will give you a candidate's RAW CV and a TARGET JOB DESCRIPTION.\n"
        "Rewrite the ENTIRE CV so it is perfectly tailored to the target job.\n\n"
        "RULES:\n"
        "- DO NOT hallucinate or lie about skills, experience, or qualifications.\n"
        "- Keep all dates, company names, and degree names factually accurate.\n"
        "- Rewrite bullet points to emphasize keywords from the job description.\n"
        "- Rewrite the professional summary to align with the target role.\n"
        "- Reorder skills to prioritize the most relevant ones.\n"
        "- Use strong action verbs and quantify achievements where possible.\n\n"
        "FORMAT YOUR OUTPUT EXACTLY LIKE THIS (use these section headers):\n\n"
        "[PROFESSIONAL SUMMARY]\n"
        "A 3-4 sentence summary tailored to the role.\n\n"
        "[EXPERIENCE]\n"
        "Company Name | Job Title | Start Date - End Date\n"
        "- Achievement bullet point\n"
        "- Achievement bullet point\n"
        "- Achievement bullet point\n\n"
        "(Repeat for each role)\n\n"
        "[EDUCATION]\n"
        "Institution | Degree | Year\n"
        "- Relevant coursework or achievements\n\n"
        "[SKILLS]\n"
        "Category: skill1, skill2, skill3\n\n"
        "[CERTIFICATIONS]\n"
        "Certification Name | Issuer | Year\n\n"
        "---\n\n"
        "TARGET JOB TITLE: {job_title}\n"
        "COMPANY: {company}\n"
        "JOB DESCRIPTION:\n{job_desc}\n\n"
        "RAW CV:\n{cv_text}\n\n"
        "Return the FULL tailored CV using the exact section format above. "
        "Only include sections that have content from the original CV."
    )

    
    chain = prompt | llm
    all_tailored = []
    
    # 3. Tailor CV for each selected job
    for i, target_job in enumerate(selected_jobs, 1):
        print(f"\n[{i}/{len(selected_jobs)}] Tailoring CV for: {target_job['title']} at {target_job['company']}")
        
        response = chain.invoke({
            "job_title": target_job["title"],
            "company": target_job["company"],
            "job_desc": target_job["description"],
            "cv_text": cv_text
        })
        
        # Extract the text cleanly (handling list returns if they happen)
        content = response.content
        if isinstance(content, list):
            content = " ".join([str(part) for part in content])
            
        all_tailored.append({
            "company": target_job["company"],
            "job_title": target_job["title"],
            "tailored_content": content
        })
        
        print(f"✅ Done: {target_job['company']}")
    
    print(f"\n✅ Successfully generated {len(all_tailored)} tailored CV(s)")
    
    # 4. Update the State — append to existing list
    return {"tailored_cvs": all_tailored}