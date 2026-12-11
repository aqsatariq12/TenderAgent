
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)
from xml.sax.saxutils import escape

from agent import agent


# CONFIGURATION
MAX_TENDER_CHARS = 12000


# GENERATE PROPOSAL USING AGNO
def generate_proposal(tender_text, tender_name):
    tender_text = tender_text[:MAX_TENDER_CHARS]

    prompt = f"""
You are TenderPilot, a professional industrial tender proposal writer.

First, search the connected Agno Knowledge Base for relevant
company information and identify the company from retrieved evidence.

Instructions:
1. Use relevant company profile, project, personnel and capability evidence.
2. Do not assume a company industry or identity.
3. Do not mix information from different companies.
4. Never invent experience, certificates, personnel or financial figures.
5. Clearly identify fictional, unverified or missing information.
6. Use [TO BE PROVIDED BY COMPANY] for missing information.
7. If no relevant company information is retrieved, clearly report this.

This is a fictional training demonstration.
Clearly label the document:
SIMULATED PROPOSAL DRAFT - NOT FOR REAL SUBMISSION.

Generate a complete, professional Markdown proposal with:

1. Cover Page
2. Executive Summary
3. Company Profile
4. Understanding of the Project
5. Proposed Technical Approach
6. Project Implementation Plan
7. Relevant Company Experience
8. Project Team and Management
9. Financial and Resource Approach
10. Risk Management and Quality Assurance
11. Tender Compliance and Supporting Documents
12. Conclusion
13. Annexures and Supporting Document Checklist

Writing requirements:
- Use professional procurement language.
- Explain each section meaningfully.
- Use tables and lists where useful.
- Preserve tender requirements and reference numbers.
- Do not make unsupported claims or commitments.
- Complete all sections; do not stop midway.
- This is a draft only, not authorization to submit.

TENDER NAME:
{tender_name}

TENDER CONTENT:
{tender_text}
"""

    response = agent.run(prompt)
    proposal = getattr(response, "content", None)

    if not proposal or not str(proposal).strip():
        raise RuntimeError("Agno returned an empty proposal.")

    return str(proposal)


# CONVERT PROPOSAL MARKDOWN TO PDF
def create_pdf(markdown_text, pdf_path):
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="CoverTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=19,
        leading=25,
        spaceAfter=20
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#17365D"),
        spaceBefore=14,
        spaceAfter=8
    ))

    styles.add(ParagraphStyle(
        name="CustomBody",
        parent=styles["BodyText"],
        fontSize=9,
        leading=14,
        spaceAfter=7
    ))

    story = []
    table_rows = []

    def add_table():
        if not table_rows:
            return

        # Make every row the same length.
        column_count = max(len(row) for row in table_rows)
        rows = [row + [""] * (column_count - len(row))
                for row in table_rows]

        data = [
            [Paragraph(cell, styles["CustomBody"]) for cell in row]
            for row in rows
        ]

        table = Table(data, repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]))

        story.append(table)
        story.append(Spacer(1, 10))
        table_rows.clear()

    for line in markdown_text.splitlines():
        line = line.strip()

        if not line:
            add_table()
            continue

        # Ignore Markdown table separator rows.
        if re.match(r"^\|[\s|:-]+\|$", line):
            continue

        # Markdown table.
        if line.startswith("|") and line.endswith("|"):
            cells = [
                escape(cell.strip().replace("**", ""))
                for cell in line.strip("|").split("|")
            ]
            table_rows.append(cells)
            continue

        add_table()

        if line.startswith("# "):
            story.append(Paragraph(
                escape(line[2:]), styles["CoverTitle"]
            ))

        elif line.startswith("## "):
            story.append(Paragraph(
                escape(line[3:]), styles["SectionHeading"]
            ))

        elif line.startswith("### "):
            story.append(Paragraph(
                f"<b>{escape(line[4:])}</b>", styles["CustomBody"]
            ))

        elif line.startswith(("- ", "* ")):
            story.append(Paragraph(
                "&#8226; " + escape(line[2:]), styles["CustomBody"]
            ))

        elif line.startswith("> "):
            story.append(Paragraph(
                f"<i>{escape(line[2:])}</i>", styles["CustomBody"]
            ))

        elif re.match(r"^[-*_]{3,}$", line):
            story.append(Spacer(1, 8))

        else:
            # Basic bold and italic Markdown.
            line = escape(line)
            line = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", line)
            line = re.sub(r"\*(.*?)\*", r"<i>\1</i>", line)
            line = line.replace("—", "-").replace("–", "-").replace("−", "-")

            story.append(Paragraph(line, styles["CustomBody"]))

    add_table()

    def add_page_number(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawString(
            0.7 * inch, 0.45 * inch,
            "TENDERPILOT | SIMULATED PROPOSAL DRAFT"
        )
        canvas.drawRightString(
            7.8 * inch, 0.45 * inch,
            f"Page {document.page}"
        )
        canvas.restoreState()

    document = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.75 * inch
    )

    document.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number
    )