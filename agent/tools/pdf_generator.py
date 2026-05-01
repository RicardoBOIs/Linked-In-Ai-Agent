"""
pdf_generator.py — ATS-friendly PDF resume generator.

Uses fpdf2 to create clean, single-column PDFs that parse well
through Applicant Tracking Systems (no tables, no graphics, no columns).

This is a TOOL, not a node. It knows nothing about LangGraph state.
"""

import re
from fpdf import FPDF


# ── ATS-Friendly Color Palette ──────────────────────────────────────────────
COLOR_BLACK = (33, 33, 33)
COLOR_DARK_GRAY = (68, 68, 68)
COLOR_ACCENT = (44, 62, 80)        # Dark navy for headings
COLOR_LINE = (180, 180, 180)

# ── Font Sizes ──────────────────────────────────────────────────────────────
FONT_NAME_SIZE = 18
FONT_CONTACT_SIZE = 9
FONT_SECTION_SIZE = 12
FONT_SUBTITLE_SIZE = 10.5
FONT_BODY_SIZE = 10
FONT_BULLET_SIZE = 10

# ── Margins ─────────────────────────────────────────────────────────────────
MARGIN_LEFT = 18
MARGIN_RIGHT = 18
MARGIN_TOP = 15


class ATSResumePDF(FPDF):
    """Custom FPDF subclass for ATS-friendly resume generation."""

    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=20)
        self.set_margins(MARGIN_LEFT, MARGIN_TOP, MARGIN_RIGHT)

    # ── Building blocks ─────────────────────────────────────────────────

    def add_name(self, name: str):
        """Large name header at the top."""
        self.set_text_color(*COLOR_ACCENT)
        self.set_font("Helvetica", "B", FONT_NAME_SIZE)
        self.cell(0, 10, _sanitize_text(name), new_x="LMARGIN", new_y="NEXT", align="C")
        self.ln(1)

    def add_contact_line(self, contact: str):
        """Single line of contact info (email | phone | location | LinkedIn)."""
        self.set_text_color(*COLOR_DARK_GRAY)
        self.set_font("Helvetica", "", FONT_CONTACT_SIZE)
        self.cell(0, 5, _sanitize_text(contact), new_x="LMARGIN", new_y="NEXT", align="C")
        self.ln(1)

    def add_section_header(self, title: str):
        """Section heading with a horizontal rule underneath."""
        self.ln(3)
        self.set_text_color(*COLOR_ACCENT)
        self.set_font("Helvetica", "B", FONT_SECTION_SIZE)
        self.cell(0, 7, _sanitize_text(title.upper()), new_x="LMARGIN", new_y="NEXT")

        # Draw a thin line under the heading
        y = self.get_y()
        self.set_draw_color(*COLOR_LINE)
        self.set_line_width(0.4)
        self.line(MARGIN_LEFT, y, self.w - MARGIN_RIGHT, y)
        self.ln(3)

    def add_subtitle(self, text: str):
        """Subtitle line (e.g. company | role | dates)."""
        self.set_text_color(*COLOR_BLACK)
        self.set_font("Helvetica", "B", FONT_SUBTITLE_SIZE)
        self.multi_cell(0, 5.5, _sanitize_text(text), new_x="LMARGIN", new_y="NEXT")
        self.ln(1)

    def add_body_text(self, text: str):
        """Regular paragraph text."""
        self.set_text_color(*COLOR_DARK_GRAY)
        self.set_font("Helvetica", "", FONT_BODY_SIZE)
        self.multi_cell(0, 5, _sanitize_text(text), new_x="LMARGIN", new_y="NEXT")
        self.ln(1)

    def add_bullet(self, text: str):
        """Single bullet point with hanging indent."""
        self.set_text_color(*COLOR_DARK_GRAY)
        self.set_font("Helvetica", "", FONT_BULLET_SIZE)
        bullet_char = "-"  # ASCII dash — ATS-safe, no Unicode issues

        # Indent for bullet
        indent = 5
        bullet_width = self.get_string_width(bullet_char + "  ")
        available_width = self.w - MARGIN_LEFT - MARGIN_RIGHT - indent

        x_start = self.get_x() + indent
        self.set_x(x_start)
        self.cell(bullet_width, 5, bullet_char + " ")
        self.multi_cell(available_width - bullet_width, 5, _sanitize_text(text),
                        new_x="LMARGIN", new_y="NEXT")
        self.ln(0.5)

    def add_skill_line(self, text: str):
        """A single line in the skills section."""
        self.set_text_color(*COLOR_DARK_GRAY)
        self.set_font("Helvetica", "", FONT_BODY_SIZE)
        self.multi_cell(0, 5, _sanitize_text(text), new_x="LMARGIN", new_y="NEXT")
        self.ln(0.5)


# ── Public API ──────────────────────────────────────────────────────────────

def _sanitize_text(text: str) -> str:
    """Replace Unicode characters with ASCII equivalents for Helvetica compatibility."""
    replacements = {
        "\u2022": "-",   # • bullet
        "\u2013": "-",   # – en dash
        "\u2014": "-",   # — em dash
        "\u2018": "'",   # ' left single quote
        "\u2019": "'",   # ' right single quote
        "\u201c": '"',   # " left double quote
        "\u201d": '"',   # " right double quote
        "\u2026": "...", # … ellipsis
        "\u00a0": " ",   # non-breaking space
        "\u200b": "",    # zero-width space
        "\u2010": "-",   # hyphen
        "\u2011": "-",   # non-breaking hyphen
        "\u2012": "-",   # figure dash
        "\u00b7": "-",   # middle dot
        "\u25cf": "-",   # black circle
        "\u25cb": "-",   # white circle
        "\u27a2": "-",   # arrow
    }
    for char, replacement in replacements.items():
        text = text.replace(char, replacement)
    # Final safety net: strip any remaining non-latin1 characters
    text = text.encode("latin-1", errors="replace").decode("latin-1")
    return text.strip()


def _strip_markdown(text: str) -> str:
    """Remove common markdown formatting from LLM output."""
    # Remove bold markers
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    # Remove italic markers
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    # Remove heading markers
    text = re.sub(r'^#{1,4}\s+', '', text, flags=re.MULTILINE)
    # Remove horizontal rules
    text = re.sub(r'^---+\s*$', '', text, flags=re.MULTILINE)
    return text.strip()


def _parse_sections(content: str) -> list[tuple[str, list[str]]]:
    """
    Parse LLM output into (section_title, lines[]) tuples.
    
    Expects the LLM to use markers like:
        [SECTION_NAME]
        content lines...
    
    Also handles markdown-style headers like:
        ## Section Name
        ### Section Name
    """
    content = _strip_markdown(content)
    sections = []
    current_title = ""
    current_lines = []

    for line in content.split("\n"):
        stripped = line.strip()
        if not stripped:
            if current_lines:
                current_lines.append("")  # preserve blank lines
            continue

        # Check for [SECTION] markers
        bracket_match = re.match(r'^\[([A-Z_ ]+)\]\s*$', stripped)
        if bracket_match:
            if current_title or current_lines:
                sections.append((current_title, current_lines))
            current_title = bracket_match.group(1).strip()
            current_lines = []
            continue

        # Check for ALL CAPS headers (like "PROFESSIONAL SUMMARY")
        if stripped.isupper() and len(stripped) > 3 and not stripped.startswith(("•", "-", "*")):
            if current_title or current_lines:
                sections.append((current_title, current_lines))
            current_title = stripped
            current_lines = []
            continue

        current_lines.append(stripped)

    # Don't forget the last section
    if current_title or current_lines:
        sections.append((current_title, current_lines))

    return sections


def generate_ats_pdf(
    tailored_content: str,
    candidate_name: str,
    contact_info: str,
    output_path: str,
) -> str:
    """
    Generate an ATS-friendly PDF resume from structured LLM output.

    Args:
        tailored_content: The full tailored CV text from the LLM.
        candidate_name: Candidate's full name for the header.
        contact_info: Contact line (email | phone | location).
        output_path: Where to save the PDF.

    Returns:
        The path to the generated PDF file.
    """
    pdf = ATSResumePDF()
    pdf.add_page()

    # ── Header ───────────────────────────────────────────────────────────
    pdf.add_name(candidate_name)
    if contact_info:
        pdf.add_contact_line(contact_info)
    pdf.ln(2)

    # ── Parse and render sections ────────────────────────────────────────
    sections = _parse_sections(tailored_content)

    for title, lines in sections:
        if title:
            pdf.add_section_header(title)

        for line in lines:
            if not line:
                continue

            # Bullet points (lines starting with •, -, or *)
            bullet_match = re.match(r'^[\u2022\-\*]\s*(.+)', line)
            if bullet_match:
                pdf.add_bullet(bullet_match.group(1))
                continue

            # Subtitle-like lines (contain | separator, e.g. "Company | Role | 2024")
            if "|" in line and len(line) < 120:
                pdf.add_subtitle(line)
                continue

            # Regular text
            pdf.add_body_text(line)

    # ── Save ─────────────────────────────────────────────────────────────
    pdf.output(output_path)
    return output_path
