"""
main.py — The Ignition Switch 🚀

Run this to start the LinkedIn Job Hunting Agent.

Usage:
    python main.py

Make sure your .env file has GEMINI_API_KEY and APIFY_TOKEN set.
Place your resume PDF in the data/inputs/ folder.
"""

import os
import sys

# Ensure the project root is on the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings import load_settings
from agent.graphBuilder import JobHuntingAgent
from langchain_google_genai import ChatGoogleGenerativeAI


def main():
    # ── 1. Load environment ──────────────────────────────────────────────
    settings = load_settings()

    # ── 2. Initialize the LLM ────────────────────────────────────────────
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=settings["gemini_api_key"],
        temperature=0.4,
    )
    print("✅ Gemini LLM initialized.")

    # ── 3. Set up data directories ───────────────────────────────────────
    project_root = os.path.dirname(os.path.abspath(__file__))
    inputs_dir = os.path.join(project_root, "data", "inputs")
    outputs_dir = os.path.join(project_root, "data", "outputs")
    os.makedirs(inputs_dir, exist_ok=True)
    os.makedirs(outputs_dir, exist_ok=True)

    # ── 4. Find the resume PDF ───────────────────────────────────────────
    pdf_files = [f for f in os.listdir(inputs_dir) if f.lower().endswith(".pdf")]

    if not pdf_files:
        print(f"\n❌ No PDF resume found in: {inputs_dir}")
        print("   Drop your resume PDF there and run again.")
        sys.exit(1)

    # Use the first PDF found
    cv_path = os.path.join(inputs_dir, pdf_files[0])
    print(f"📄 Using resume: {pdf_files[0]}")

    # ── 5. Get search parameters from the user ───────────────────────────
    print("\n" + "=" * 50)
    print("🔍 JOB SEARCH CONFIGURATION")
    print("=" * 50)

    job_title = input("Enter the job title to search for (e.g. 'Machine Learning Engineer'): ").strip()
    if not job_title:
        job_title = "Software Engineer"
        print(f"   Using default: {job_title}")

    location = input("Enter the location (e.g. 'London, UK'): ").strip()
    if not location:
        location = "Remote"
        print(f"   Using default: {location}")

    # ── 6. Build the initial state ───────────────────────────────────────
    initial_inputs = {
        "job_title": job_title,
        "location": location,
        "cv_path": cv_path,
        "raw_cv_text": "",
        "discovered_jobs": [],
        "current_job_focus": None,
        "tailored_cvs": [],
        "human_feedback": "",
        "iterations": 0,
    }

    # ── 7. Instantiate the Agent and Run ─────────────────────────────────
    print("\n" + "=" * 50)
    agent = JobHuntingAgent(
        llm_model=llm,
        apify_key=settings["apify_token"],
    )

    final_state = agent.run(initial_inputs)

    # ── 8. Save tailored CVs as ATS-friendly PDFs ────────────────────────
    print("\n" + "=" * 50)
    print("📊 FINAL RESULTS")
    print("=" * 50)

    tailored_cvs = final_state.get("tailored_cvs", [])
    if tailored_cvs:
        import re
        from datetime import datetime
        from agent.tools.pdf_generator import generate_ats_pdf

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Extract candidate name from the input PDF filename
        # e.g. "Lee Yen Han CV.pdf" → "Lee Yen Han"
        pdf_basename = os.path.splitext(pdf_files[0])[0]
        candidate_name = re.sub(r'\b(CV|Resume|resume|cv)\b', '', pdf_basename).strip(" -_")
        if not candidate_name:
            candidate_name = "Candidate"

        # Extract contact info from raw CV text (first few lines often have it)
        raw_cv = final_state.get("raw_cv_text", "")
        contact_lines = []
        for line in raw_cv.split("\n")[:8]:
            line = line.strip()
            # Look for lines with email, phone, or common contact patterns
            if any(pattern in line.lower() for pattern in ["@", "+6", "linkedin", "github", "phone", "email"]):
                contact_lines.append(line)
        contact_info = " | ".join(contact_lines) if contact_lines else ""

        for i, cv in enumerate(tailored_cvs, 1):
            print(f"\n--- CV #{i}: {cv['job_title']} at {cv['company']} ---")

            safe_title = re.sub(r'[^\w\s-]', '', cv['job_title']).strip().replace(' ', '_')
            safe_company = re.sub(r'[^\w\s-]', '', cv['company']).strip().replace(' ', '_')
            base_name = f"CV_{safe_title}_at_{safe_company}_{timestamp}"

            # ── Generate ATS-friendly PDF ────────────────────────────────
            pdf_path = os.path.join(outputs_dir, f"{base_name}.pdf")
            try:
                generate_ats_pdf(
                    tailored_content=cv["tailored_content"],
                    candidate_name=candidate_name,
                    contact_info=contact_info,
                    output_path=pdf_path,
                )
                print(f"   📄 PDF saved to: {pdf_path}")
            except Exception as e:
                print(f"   ⚠️  PDF generation failed: {e}")

            # ── Also save markdown for reference ─────────────────────────
            md_path = os.path.join(outputs_dir, f"{base_name}.md")
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(f"# Tailored CV — {cv['job_title']} at {cv['company']}\n\n")
                f.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write("---\n\n")
                f.write(cv["tailored_content"])
                f.write("\n")

            print(f"   📝 Markdown saved to: {md_path}")
    else:
        print("No tailored CVs were generated.")

    print(f"\n✅ Total iterations: {final_state.get('iterations', 0)}")
    print("🎉 Done!")


if __name__ == "__main__":
    main()

