"""
Environment loader — safely loads API keys from .env file.
"""

import os
import sys
from dotenv import load_dotenv


def load_settings():
    """
    Load environment variables from .env file and validate
    that all required API keys are present.

    Returns:
        dict with 'gemini_api_key' and 'apify_token'.

    Raises:
        SystemExit if any required key is missing.
    """
    # Load .env from the project root (one level up from config/)
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dotenv_path = os.path.join(project_root, ".env")

    if os.path.exists(dotenv_path):
        load_dotenv(dotenv_path)
        print(f"✅ Loaded environment from: {dotenv_path}")
    else:
        print(f"⚠️  No .env file found at: {dotenv_path}")
        print("   Create one from .env.example and add your API keys.")

    # --- Validate required keys ---
    gemini_key = os.getenv("GEMINI_API_KEY")
    apify_token = os.getenv("APIFY_TOKEN")

    missing = []
    if not gemini_key:
        missing.append("GEMINI_API_KEY")
    if not apify_token:
        missing.append("APIFY_TOKEN")

    if missing:
        print(f"\n❌ Missing required environment variables: {', '.join(missing)}")
        print("   Add them to your .env file and try again.")
        sys.exit(1)

    return {
        "gemini_api_key": gemini_key,
        "apify_token": apify_token,
    }
