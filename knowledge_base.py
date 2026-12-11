
from pathlib import Path

from agno.knowledge.knowledge import Knowledge
from agno.knowledge.embedder.ollama import OllamaEmbedder
from agno.vectordb.qdrant import Qdrant
from agno.db.sqlite import SqliteDb

from read_documents import _docx_to_text


# =====================================
# CONFIGURATION
# =====================================

BASE_DIR = Path(__file__).resolve().parent
KB_DIR = BASE_DIR / "company_knowledge_base"

STORAGE_DIR = BASE_DIR / "storage"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)


# =====================================
# KNOWLEDGE BASE
# =====================================

knowledge = Knowledge(
    name="TenderPilot Company Knowledge Base",

    content_db=SqliteDb(
        db_file=str(STORAGE_DIR / "knowledge_contents_v3.db")
    ),

    vector_db=Qdrant(
        collection="tender_agent_company_kb_v3",
        url="http://localhost:6335",

        embedder=OllamaEmbedder(
            id="nomic-embed-text",
            dimensions=768,
            host="http://localhost:11434"
        )
    )
)


# =====================================
# DOCUMENT-SPECIFIC METADATA
# =====================================

DOCUMENT_METADATA = {

    "Company_Profile_FICTIONAL": {
        "document_type": "company_document",
        "category": "company_information",
        "requirement_area": "company_profile",
        "primary_geography": "Karachi and Sindh"
    },

    "Business_Interests_and_Search_Profile_FICTIONAL": {
        "document_type": "business_profile",
        "category": "business_strategy",
        "requirement_area": "opportunity_preferences",
        "primary_geography": "Karachi and Sindh",
        "secondary_geography": "Other major cities in Pakistan"
    },

    "Project_01_Residential_Apartments_FICTIONAL": {
        "document_type": "project_document",
        "category": "project_experience",
        "requirement_area": "past_project_experience",
        "project_type": "residential_apartments",
        "location": "Karachi, Sindh",
        "project_status": "completed_fictional",
        "evidence_note": "No genuine work order or completion certificate exists"
    },

    "Project_02_Commercial_Centre_FICTIONAL": {
        "document_type": "project_document",
        "category": "project_experience",
        "requirement_area": "past_project_experience",
        "project_type": "commercial_retail_development",
        "location": "Hyderabad, Sindh",
        "project_status": "completed_fictional",
        "evidence_note": "No genuine client reference, work order or completion certificate exists"
    },

    "Project_03_Mixed_Use_Feasibility_FICTIONAL": {
        "document_type": "project_document",
        "category": "project_experience",
        "requirement_area": "past_project_experience",
        "project_type": "mixed_use_development",
        "location": "Karachi, Sindh",
        "project_status": "feasibility_study_completed",
        "evidence_note": "Internal sample feasibility exercise; not a completed construction project"
    },

    "Financial_Capability_Summary_FICTIONAL": {
        "document_type": "financial_document",
        "category": "financial_information",
        "requirement_area": "financial_capacity",
        "evidence_note": "Illustrative figures only; audited statements and proof of funds not provided"
    },

    "Team_and_Key_Personnel_FICTIONAL": {
        "document_type": "personnel_document",
        "category": "human_resources",
        "requirement_area": "key_personnel",
        "evidence_note": "No verified CVs, qualifications or professional registrations provided"
    },

    "Legal_Compliance_Register_FICTIONAL": {
        "document_type": "legal_document",
        "category": "legal_compliance",
        "requirement_area": "legal_requirements",
        "evidence_note": "Register of missing documents; not a legal certificate or declaration"
    },

    "Company_Capabilities_and_Policies_FICTIONAL": {
        "document_type": "capability_document",
        "category": "company_capabilities",
        "requirement_area": "technical_capability",
        "evidence_note": "Describes illustrative internal capabilities and external specialist support"
    }
}


# =====================================
# INSERT DOCUMENTS
# =====================================

def main():

    files = list(KB_DIR.rglob("*.docx"))

    for file in files:

        # Find metadata for this document
        specific_metadata = DOCUMENT_METADATA.get(file.stem)

        if specific_metadata is None:
            print(f"Skipped: Metadata not defined for {file.name}")
            continue

        # Read Word document
        text = _docx_to_text(file)

        if not text or not text.strip():
            print(f"Skipped: Empty document - {file.name}")
            continue

        # Common metadata
        metadata = {
            "document_name": file.stem,
            "file_name": file.name,
            "company_name": "Crescent Property Developers (Pvt.) Ltd.",
            "country": "Pakistan",
            "source_type": "internal_document",
            "verification_status": "unverified",
            "evidence_status": "fictional_training_data",
            "is_verified_evidence": False,
            "document_version": "1.0"
        }

        # Add document-specific metadata
        metadata.update(specific_metadata)

        # Insert into Knowledge Base
        knowledge.insert(
            name=file.stem,
            text_content=text,
            metadata=metadata
        )

        print(f"Inserted: {file.name}")

    print("\nKnowledge Base insertion completed.")


if __name__ == "__main__":
    main()