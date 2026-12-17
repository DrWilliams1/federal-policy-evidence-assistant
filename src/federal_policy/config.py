"""Explicit, reviewable scope. Search membership is not a learned policy label."""

API_BASE = "https://www.federalregister.gov/api/v1"
USER_AGENT = "FederalPolicyEvidenceAssistant/0.1 (public-source policy research)"
TOPICS = [
    {"id": "ai_governance", "label": "AI governance", "query": '"artificial intelligence"'},
    {"id": "automated_decisions", "label": "Automated decisions", "query": '"automated decision"'},
    {"id": "ai_procurement", "label": "AI procurement", "query": '"artificial intelligence" AND (procurement OR acquisition)'},
]
FIELDS = [
    "document_number", "title", "abstract", "publication_date", "type", "agencies",
    "html_url", "pdf_url", "full_text_xml_url", "body_html_url", "raw_text_url",
    "effective_on", "comments_close_on", "action", "dates", "docket_ids",
    "regulation_id_numbers",
]

