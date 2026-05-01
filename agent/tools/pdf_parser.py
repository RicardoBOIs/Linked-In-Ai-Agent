"""
pdf_parser.py — Pure utility for extracting text from PDF files.

This is a TOOL, not a node. It knows nothing about LangGraph state.
Nodes call this function and handle the state update themselves.
"""

import PyPDF2


def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extract all text content from a PDF file.

    Args:
        pdf_path: Absolute or relative path to the PDF file.

    Returns:
        The extracted text as a single string, with pages separated by newlines.

    Raises:
        FileNotFoundError: If the PDF file doesn't exist.
        Exception: If PyPDF2 fails to read the file.
    """
    extracted_text = ""

    with open(pdf_path, "rb") as file:
        reader = PyPDF2.PdfReader(file)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                extracted_text += page_text + "\n"

    return extracted_text.strip()
