"""
Gemini-based structured extraction.

Sends the raw RFP text to Gemini with a strict JSON response schema so the
model is constrained to return exactly the fields the risk engine expects.
Falls back to the offline heuristic extractor (mock_extractor.py) on any
error -- missing API key, network failure, quota, or malformed response --
so the product never hard-fails a demo.
"""
import json
import logging
from typing import Any, Dict

from app.config import settings
from app.services.mock_extractor import mock_extract

logger = logging.getLogger("rfp_auditor.gemini")

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "description": "A short descriptive title for this RFP/project"},
        "summary": {"type": "string", "description": "2-3 sentence executive summary of the RFP"},
        "budget_constraints": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "detail": {"type": "string"},
                    "value": {"type": "string", "description": "The figure/range as written, e.g. '$250,000' or '$1.2M - $1.5M'"},
                    "is_ambiguous": {"type": "boolean", "description": "true if the budget is vague, unstated, or contradictory"},
                },
                "required": ["title", "value", "is_ambiguous"],
            },
        },
        "delivery_timelines": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "detail": {"type": "string"},
                    "value": {"type": "string", "description": "The duration or date as written, e.g. '45 days' or 'March 1, 2027'"},
                    "is_tight": {"type": "boolean", "description": "true if the timeline is unusually aggressive for the scope described"},
                },
                "required": ["title", "value", "is_tight"],
            },
        },
        "penalty_clauses": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "detail": {"type": "string"},
                    "severity": {"type": "string", "enum": ["low", "medium", "high"]},
                },
                "required": ["title", "severity"],
            },
        },
        "tech_skills": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Name of the required technology/skill/certification"},
                    "detail": {"type": "string"},
                    "is_hard_to_source": {"type": "boolean", "description": "true if this skill is niche or hard to staff"},
                },
                "required": ["title", "is_hard_to_source"],
            },
        },
    },
    "required": ["summary", "budget_constraints", "delivery_timelines", "penalty_clauses", "tech_skills"],
}

SYSTEM_PROMPT = """You are a senior bid/proposal compliance analyst at a consulting firm.
You will be given the raw text of a government or enterprise RFP (Request for Proposal).

Extract EXACTLY the following, and ONLY output valid JSON matching the provided schema:
1. budget_constraints - every stated cost cap, budget figure, pricing model, or funding constraint.
2. delivery_timelines - every milestone, deadline, or duration commitment.
3. penalty_clauses - every liquidated damages clause, SLA credit, breach/termination-for-cause
   provision, or other financial/legal penalty for non-performance. Rate each clause's severity.
4. tech_skills - every required technology, platform, certification, or specialist skill.

If a category has nothing explicit in the text, return a single item explaining that no such
requirement was found, and mark it appropriately (is_ambiguous/is_tight = true, severity = "low").
Be conservative and only extract what is actually supported by the text. Do not invent figures.
"""


def _get_client():
    from google import genai
    return genai.Client(api_key=settings.gemini_api_key)


def extract_rfp_fields(text: str) -> Dict[str, Any]:
    """Returns a dict matching RESPONSE_SCHEMA. Falls back to mock_extract on any failure."""
    if settings.use_mock_llm:
        logger.info("GEMINI_API_KEY not set -- using offline heuristic extractor.")
        return mock_extract(text)

    try:
        client = _get_client()
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=[SYSTEM_PROMPT, "\n\nRFP TEXT:\n" + text[:120_000]],
            config={
                "response_mime_type": "application/json",
                "response_schema": RESPONSE_SCHEMA,
                "temperature": 0.1,
            },
        )
        parsed = json.loads(response.text)
        # Basic shape validation -- fall back if the model returned something unusable.
        required_keys = ["budget_constraints", "delivery_timelines", "penalty_clauses", "tech_skills"]
        if not all(k in parsed for k in required_keys):
            raise ValueError("Gemini response missing required keys")
        return parsed
    except Exception:
        logger.exception("Gemini extraction failed -- falling back to offline heuristic extractor.")
        return mock_extract(text)
