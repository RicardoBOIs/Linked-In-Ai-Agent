"""
main.py — The Ignition Switch 🚀

Run this to start the LinkedIn Job Hunting Agent FastAPI server.

Usage:
    python main.py

Make sure your .env file has GEMINI_API_KEY and APIFY_TOKEN set.
"""

import os
import sys
import uvicorn

# Ensure the project root is on the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    print("🚀 Starting LinkedIn AI Agent API Server...")
    # Run the FastAPI application using uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    main()

