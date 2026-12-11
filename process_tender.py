
from pathlib import Path
from datetime import datetime

import pymupdf
from agent import agent
from generate_proposal import generate_proposal, create_pdf


# CONFIGURATION
BASE_DIR = Path(__file__).resolve().parent
TENDER_DIR = BASE_DIR / "tenders_documents"
OUTPUT_DIR = BASE_DIR / "outputs" / "processed_tenders"
PROPOSAL_DIR = BASE_DIR / "outputs" / "proposals"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
PROPOSAL_DIR.mkdir(parents=True, exist_ok=True)

MAX_TENDER_CHARS = 12000


# EXTRACT PDF TEXT (THE ONLY EXTRACTION FUNCTION)
def extract_tender_text(pdf_path):
    pages = []

    with pymupdf.open(pdf_path) as pdf:
        for number, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()
            if text:
                pages.append(f"\n--- PAGE {number} ---\n{text}")

    return "\n".join(pages)


# ASSESS TENDER USING AGNO
def assess_tender(tender_text, tender_name):
    tender_text = tender_text[:MAX_TENDER_CHARS]

    prompt = f"""
You are TenderPilot, an industrial tender assessment agent.

Compare this tender with relevant company evidence retrieved
from the connected Agno Knowledge Base.

Instructions:
1. Identify the company using retrieved evidence.
2. Extract mandatory and optional tender requirements.
3. Compare technical, financial, legal, personnel and experience requirements.
4. Identify relevant company capabilities and projects.
5. Classify evidence as verified, unverified, partial or missing.
6. Never invent experience, certificates or financial figures.
7. Do not treat fictional data as verified.
8. Do not mix information from different companies.
9. Do not declare eligibility when mandatory evidence is missing.
10. Preserve tender clause references.

Generate a Markdown report with these sections:

# Industrial Tender Assessment Report
## 1. Tender Overview
## 2. Company Information
## 3. Tender Requirements
## 4. Company vs Tender Comparison
Use a table: Requirement | Tender Requirement | Company Evidence | Status | Gap
## 5. Relevant Company Experience
## 6. Missing Documents and Evidence
## 7. Eligibility Assessment
Choose: Eligible, Not Eligible or Cannot Confirm.
## 8. Final Recommendation
Choose: Proceed, Proceed with Conditions or Do Not Proceed.

Use only tender content and retrieved Knowledge Base evidence.
Clearly state when evidence is unavailable.

TENDER NAME:
{tender_name}

TENDER CONTENT:
{tender_text}
"""

    response = agent.run(prompt)
    report = getattr(response, "content", None)

    if not report or not str(report).strip():
        raise RuntimeError("Agno returned an empty assessment.")

    return str(report)


# MAIN WORKFLOW
def main():
    print("\nTENDERPILOT - TENDER PROCESSING")
    print("=" * 45)

    if not TENDER_DIR.exists():
        print(f"Tender folder not found: {TENDER_DIR}")
        return

    files = sorted(TENDER_DIR.glob("*.pdf"))

    if not files:
        print("No tender PDFs found.")
        return

    print("\nAvailable Tenders:")
    for i, file in enumerate(files, start=1):
        print(f"{i}. {file.name}")

    try:
        choice = int(input("\nSelect tender number: "))
        if choice < 1 or choice > len(files):
            print("Invalid selection.")
            return
    except ValueError:
        print("Enter a valid number.")
        return

    tender_file = files[choice - 1]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # STEP 1: EXTRACT
    print(f"\nExtracting: {tender_file.name}")

    try:
        tender_text = extract_tender_text(tender_file)

        if not tender_text.strip():
            print("No text extracted. This PDF may require OCR.")
            return

        text_path = OUTPUT_DIR / f"tender_text_{timestamp}.md"
        text_path.write_text(
            f"# Extracted Tender Text\n\nSource: {tender_file.name}\n\n{tender_text}",
            encoding="utf-8"
        )
        print(f"Extracted text saved: {text_path}")

    except Exception as error:
        print(f"PDF extraction failed: {error}")
        return

    # STEP 2: ASSESS
    try:
        print("\nAgno is assessing the tender against the Knowledge Base...")
        report = assess_tender(tender_text, tender_file.name)

        report_path = OUTPUT_DIR / f"assessment_{timestamp}.md"
        report_path.write_text(report, encoding="utf-8")

        print(f"\nAssessment saved: {report_path}")

    except Exception as error:
        print(f"\nAssessment failed: {error}")
        print(f"Extracted text is available: {text_path}")
        return

    # STEP 3: ADMIN APPROVAL
    print("\nADMIN REVIEW REQUIRED")
    approval = input(
        "Approve proposal generation? (yes/no): "
    ).strip().lower()

    if approval not in ("yes", "y"):
        print("Proposal generation not approved.")
        return

    # STEP 4: GENERATE PROPOSAL
    try:
        print("\nGenerating proposal with Agno...")

        proposal = generate_proposal(tender_text, tender_file.name)

        md_path = PROPOSAL_DIR / f"proposal_{timestamp}.md"
        pdf_path = PROPOSAL_DIR / f"proposal_{timestamp}.pdf"

        md_path.write_text(proposal, encoding="utf-8")
        create_pdf(proposal, pdf_path)

        print("\nPROPOSAL GENERATED SUCCESSFULLY")
        print(f"Assessment: {report_path}")
        print(f"Proposal Markdown: {md_path}")
        print(f"Proposal PDF: {pdf_path}")

    except Exception as error:
        print(f"\nProposal generation failed: {error}")
        print("The assessment report is still saved.")


if __name__ == "__main__":
    main()