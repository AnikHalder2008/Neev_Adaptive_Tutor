"""Generate syllabus-aligned Revision Topic PDFs using fpdf2."""

from __future__ import annotations

from fpdf import FPDF

from app.curriculum import RevisionTopic


def _ascii_safe(text: str) -> str:
    """Ensure clean Latin-1/ASCII rendering for built-in PDF fonts."""
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00b0": " deg ",
        "\u221a": "sqrt",
    }
    out = text
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out.encode("latin-1", "replace").decode("latin-1")


def build_revision_pdf(topic: RevisionTopic, student_class: str, board: str) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Title Banner
    pdf.set_fill_color(30, 64, 175)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(
        0,
        12,
        _ascii_safe(f"Neev Revision Sheet | {board} Class {student_class}"),
        new_x="LMARGIN",
        new_y="NEXT",
        fill=True,
    )

    pdf.ln(4)
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 9, _ascii_safe(f"{topic.subject}: {topic.topic}"), new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(pdf.epw, 6, _ascii_safe(topic.summary))
    pdf.ln(4)

    # Key Formulas & Rules
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(15, 118, 110)
    pdf.cell(pdf.epw, 8, "Key Formulas & Rules", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "", 11)
    for formula in topic.key_formulas:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, 6, _ascii_safe(f"- {formula}"))
    pdf.ln(3)

    # Common Mistakes to Avoid
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(185, 28, 28)
    pdf.cell(pdf.epw, 8, "Common Mistakes (Why Students Lose Marks)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "", 11)
    for mistake in topic.common_mistakes:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, 6, _ascii_safe(f"! {mistake}"))
    pdf.ln(3)

    # Worked Example
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(30, 64, 175)
    pdf.cell(pdf.epw, 8, "Worked Example", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "", 11)
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(pdf.epw, 6, _ascii_safe(topic.worked_example))

    return bytes(pdf.output())
